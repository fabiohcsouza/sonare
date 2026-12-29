"""Accounts import from the Accounts page, forgiving so many accounts come in at once.

A Register account comes in with its password as a `${NAME}` reference: the one in the file, or
`${<LABEL>_PASSWORD}`. The reference (not a secret) goes where passwords live, in the vault; the
variable is created empty as a secret when missing, for the user to fill in Settings > Variables.
The engine expands the reference when it opens the account.
"""

from __future__ import annotations

import re
import tomllib
import unicodedata
from typing import TYPE_CHECKING, Any

from sonare.accounts.handlers import IMPORT_LIMIT, imported_accounts
from sonare.i18n import t
from sonare.runtime import rt
from sonare.settings.variables import variables

if TYPE_CHECKING:
    from pathlib import Path

    from sonare.telephony.models import Account

REFERENCE = re.compile(rf'\$\{{({variables.NAME.pattern})\}}')


def read_toml_accounts(source: Path) -> list[Any]:
    """Accounts from a TOML file: `[[accounts]]`, `[accounts.<name>]`, or one account at the
    top level, with the fields that are there (the rest gets the default)."""
    if source.stat().st_size > IMPORT_LIMIT:
        raise ValueError(t('The file is too large for a list of accounts'))
    try:
        data = tomllib.loads(source.read_text(encoding='utf-8-sig'))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(str(exc)) from exc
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
            reference = reference_of(text)
            if reference is not None:
                name = reference
                taken.add(name)
            else:
                name = free_name(variable_for(account.label), taken)
            ensure_secret(name)
            if reference is None and text:
                services.vault.set(
                    variables.secret_key(variables.DEFAULT_ENV, name),
                    text,
                    remember=account.remember_password,
                )
            services.vault.set(account.id, f'${{{name}}}', remember=account.remember_password)
            names.append(name)
    values = variables.resolve(services.store, services.vault)
    publish_variables()
    return added, sum(1 for name in names if not values.get(name, ''))
