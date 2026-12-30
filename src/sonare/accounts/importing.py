"""Accounts import from the Accounts page, forgiving so many accounts come in at once.

A Register account comes in with its password as a `${NAME}` reference: the one in the file, or
`${<LABEL>_PASSWORD}`. The reference (not a secret) goes where passwords live, in the vault; the
variable is created empty as a secret when missing, for the user to fill in Settings > Variables.
The engine expands the reference when it opens the account.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import tomllib
import unicodedata
from typing import TYPE_CHECKING, Any

from sonare.accounts.handlers import IMPORT_DEPTH, IMPORT_LIMIT, imported_accounts
from sonare.i18n import t
from sonare.runtime import rt
from sonare.settings import secrets as secrets_mod
from sonare.settings.variables import variables
from sonare.telephony.convert import real_password

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from pathlib import Path

    from sonare.runtime import Runtime
    from sonare.storage import Store
    from sonare.telephony.models import Account
    from sonare.vault import Vault

REFERENCE = re.compile(rf'\$\{{({variables.NAME.pattern})\}}')
_JSON_STRING = re.compile(r'"(?:\\.|[^"\\])*"')
ACCOUNTS_FORMAT, ACCOUNTS_VERSION = 'sonare-accounts', 1


def _check_depth(text: str) -> None:
    depth = 0
    for char in _JSON_STRING.sub('', text):  # how deep a parser recurses depends on the build
        depth += (char in '[{') - (char in ']}')
        if depth > IMPORT_DEPTH:
            raise ValueError(t('The file is nested too deep for a list of accounts'))


def _encrypted_file(data: object) -> tuple[list[Any], str | None]:
    if not isinstance(data, dict) or data.get('format') != ACCOUNTS_FORMAT:
        raise ValueError(t('The file is not a list of accounts'))
    version = data.get('version')
    if type(version) is not int or version < 1:
        raise ValueError(t('The file is not a list of accounts'))
    if version > ACCOUNTS_VERSION:
        raise ValueError(t('Unknown format {version}: update Sonare to import it', version=version))
    rows = data.get('accounts')
    if not isinstance(rows, list):
        raise ValueError(t('The file is not a list of accounts'))
    raw = data.get('secrets')
    if raw is not None and not isinstance(raw, str):
        raise ValueError(t('The passwords in the file are in an unknown format'))
    return rows, raw


def _unseal_base64(raw: str) -> bytes:
    try:
        return base64.b64decode(raw, validate=True)
    except ValueError, binascii.Error:
        raise ValueError(t('The passwords in the file are in an unknown format')) from None


def read_accounts_json(source: Path) -> tuple[list[Any], bytes | None]:
    """A Sonare accounts file: the JSON list, or the object with encrypted passwords."""
    if source.stat().st_size > IMPORT_LIMIT:
        raise ValueError(t('The file is too large for a list of accounts'))
    text = source.read_text(encoding='utf-8')
    _check_depth(text)
    data = json.loads(text)
    if isinstance(data, list):
        return data, None
    rows, raw = _encrypted_file(data)
    return rows, _unseal_base64(raw) if raw is not None else None


def _canonical(rows: Sequence[Any]) -> bytes:
    return json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def dump_accounts(
    rows: Sequence[Any], passwords: Sequence[tuple[str, str]], passphrase: str
) -> str:
    """The accounts file with their passwords encrypted by `passphrase`."""
    sealed = secrets_mod.seal(
        secrets_mod.Secrets(accounts=tuple(passwords)),
        passphrase,
        {'accounts.json': _canonical(rows)},
    )
    return json.dumps(
        {
            'format': ACCOUNTS_FORMAT,
            'version': ACCOUNTS_VERSION,
            'accounts': rows,
            'secrets': base64.b64encode(sealed).decode('ascii'),
        },
        ensure_ascii=False,
        indent=2,
    )


def open_accounts_rows(rows: list[Any], sealed: bytes, passphrase: str) -> list[Any]:
    """The rows with each saved password back in its `password` field."""
    found = secrets_mod.unseal(
        sealed,
        passphrase,
        {'accounts.json': _canonical(rows)},
        changed=t('The accounts changed after the export: the passwords stay locked'),
    )
    passwords = dict(found.accounts)
    opened: list[Any] = []
    for row in rows:
        key = row.get('id') if isinstance(row, dict) else None
        password = passwords.get(key) if isinstance(key, str) else None
        opened.append({**row, 'password': password} if password is not None else row)
    return opened


def account_passwords(
    vault: Vault, accounts: Iterable[Account], store: Store
) -> tuple[tuple[str, str], ...]:
    """The saved account passwords, with `${NAME}` references already resolved."""
    values = variables.resolve(store, vault)
    found: list[tuple[str, str]] = []
    for account in accounts:
        if not (account.register and account.remember_password):
            continue
        stored = vault.get(account.id)
        if stored is None:
            continue
        try:
            value = real_password(stored, values)
        except ValueError:
            continue  # a missing variable: nothing to export for this account
        if value is not None and value != '':
            found.append((account.id, value))
    return tuple(found)


def read_toml_accounts(source: Path) -> list[Any]:
    """Accounts from a TOML file: `[[accounts]]`, `[accounts.<name>]`, or one account at the
    top level, with the fields that are there (the rest gets the default)."""
    if source.stat().st_size > IMPORT_LIMIT:
        raise ValueError(t('The file is too large for a list of accounts'))
    try:
        data = tomllib.loads(source.read_text(encoding='utf-8-sig'))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(str(exc)) from exc
    return _toml_rows(data)


def _toml_rows(data: dict[str, Any]) -> list[Any]:
    """The accounts of a parsed TOML file: under `accounts`, `account`, or the top level."""
    if 'accounts' in data:
        rows = data['accounts']
        if isinstance(rows, dict):
            rows = [
                {**row, 'label': row.get('label') or str(key)} if isinstance(row, dict) else row
                for key, row in rows.items()
            ]
        if isinstance(rows, list):
            return rows
        raise ValueError(t('The file is not a list of accounts'))
    if isinstance(data.get('account'), dict):
        return [data['account']]
    if any(name in data for name in ('server', 'user')):
        return [data]
    raise ValueError(t('The file is not a list of accounts'))


def read_microsip_accounts(source: Path) -> list[Any]:
    """Accounts from MicroSIP's microsip.ini."""
    from sonare.accounts.microsip import microsip_accounts

    if source.stat().st_size > IMPORT_LIMIT:
        raise ValueError(t('The file is too large for a list of accounts'))
    raw = source.read_bytes()
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = raw.decode('utf-16')
    else:
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('cp1252', errors='replace')
    return microsip_accounts(text)


def variable_for(label: str) -> str:
    """'Alfa Support' -> 'ALFA_SUPPORT_PASSWORD': upper case, anything else becomes `_`."""
    plain = unicodedata.normalize('NFKD', label).encode('ascii', 'ignore').decode()
    base = re.sub(r'[^A-Z0-9]+', '_', plain.upper()).strip('_')
    name = f'{base}_PASSWORD' if base else 'PASSWORD'
    return f'_{name}' if name[0].isdigit() else name


def reference_of(text: Any) -> str | None:
    """The variable name when the text is exactly one `${NAME}`."""
    found = REFERENCE.fullmatch(text) if isinstance(text, str) else None
    return None if found is None else str(found[1])


def ensure_secret(name: str) -> None:
    """Creates `name` as an empty secret variable; an existing one stays as it is."""
    store = rt().store
    if all(v.name != name for v in variables.load(store)):
        variables.save(store, variables.Variable(name, 'secret'))


def free_name(base: str, taken: set[str]) -> str:
    """`base`, or `base_2`, `base_3`... when the name is already used, so imports never share or
    overwrite a variable."""
    name, suffix = base, 2
    while name in taken:
        name = f'{base}_{suffix}'
        suffix += 1
    taken.add(name)
    return name


def publish_variables() -> None:
    services = rt()
    services.engine.set_variables(variables.resolve(services.store, services.vault))


def import_rows(data: list[Any]) -> tuple[list[Account], int]:
    """Saves the valid accounts (disabled) with their password references. Returns them and how
    many wait for a value in their password variable."""
    services = rt()
    added: list[Account] = []
    names: list[str] = []
    taken = {v.name for v in variables.load(services.store)}
    for item in data:
        found = imported_accounts([item])
        if not found:
            continue
        account = found[0]
        text = item.get('password')
        if text is not None and not isinstance(text, str):
            continue
        services.store.save_account(account)
        added.append(account)
        if account.register:
            names.append(_store_password(services, account, text, taken))
    values = variables.resolve(services.store, services.vault)
    publish_variables()
    return added, sum(1 for name in names if not values.get(name, ''))


def _store_password(services: Runtime, account: Account, text: str | None, taken: set[str]) -> str:
    """Keeps the account's password in the vault as a `${NAME}` reference. Returns the variable's
    name."""
    reference = reference_of(text)
    if reference is not None:
        name = reference
        taken.add(name)
    else:
        name = free_name(variable_for(account.label), taken)
    ensure_secret(name)
    if reference is None and bool(text):
        services.vault.set(
            variables.secret_key(variables.DEFAULT_ENV, name),
            text,
            remember=account.remember_password,
        )
    services.vault.set(account.id, f'${{{name}}}', remember=account.remember_password)
    return name
