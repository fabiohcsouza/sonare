"""Account handlers. `Sonare` inherits from here: they touch `Sonare.accounts`, the root state.

A plain class (not `State`): Ardor runs the inherited methods at the root.
"""

from __future__ import annotations

import json
import time
from dataclasses import MISSING, asdict, dataclass, fields, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from ardor import Field, confirm, navigate, open_file, save_file, toast

from sonare.accounts.form import (
    AccountForm,
    build,
    dirty,
    form_of,
    rule_form,
    rule_of,
    touched,
)
from sonare.i18n import t
from sonare.runtime import rt
from sonare.settings import secrets as secrets_mod
from sonare.settings.variables import variables as vars_mod
from sonare.storage import account_from
from sonare.telephony.audio import is_wav
from sonare.telephony.models import (
    DIRECT,
    DTMF_METHODS,
    RING_SILENT,
    Account,
    DialRule,
    RequestResult,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from sonare.accounts.transfer import AccountTransfer
    from sonare.settings.state import SettingsState

IMPORT_LIMIT = 1_000_000  # bytes of an imported accounts file
IMPORT_DEPTH = 16  # an account has lists of rules inside: 4 levels
ACCOUNT_KEY = 'account:'  # key prefix of an account's test OPTIONS
MONITOR_KEY = 'monitor:'  # key prefix of the periodic OPTIONS (keep alive)
PING_KEY = 'ping:'  # key prefix of the manual keep alive OPTIONS (no toast)
PING_HISTORY = 30  # results stored per account
DOWN = 500  # OPTIONS with a code below this: the server is up (401, 404 and 405 count)


@dataclass(frozen=True)
class Ping:
    at: float
    code: int | None
    reason: str
    latency_ms: float | None
    ok: bool


@dataclass(frozen=True)
class AccountView:
    account: Account
    status: str = 'off'  # off, connecting, registered, ready (no registration), failed
    detail: str = ''
    options: str = ''  # result of the last OPTIONS (test or keep alive)
    reachable: bool | None = None  # did the server answer the OPTIONS? None: not tested
    latency_ms: float | None = None  # of the last answered OPTIONS; None: no measurement
    checked_at: float = 0.0  # when the last keep alive OPTIONS went out
    pings: tuple[Ping, ...] = ()  # the latest OPTIONS (keep alive and manual), oldest first
    local: str = ''  # where the account listens for SIP (host:port), when open


def initial_status(account: Account) -> str:
    if not account.enabled:
        return 'off'
    return 'connecting' if account.register else 'ready'


def _options_target(account: Account) -> str:
    return f'sip:{account.server}:{account.port}'


def _options_text(event: RequestResult) -> tuple[str, float | None]:
    """The line for the view and the latency measured; no answer, no measurement."""
    ms = event.elapsed_ms
    if event.code is None:
        return t('OPTIONS without response'), None
    took = t(' in {ms:.0f} ms', ms=ms) if ms is not None else ''
    return (
        t('OPTIONS: {code} {reason}{took}', code=event.code, reason=event.reason, took=took),
        ms,
    )


class AccountsMixin:
    if TYPE_CHECKING:
        accounts: tuple[AccountView, ...]
        form: AccountForm
        outgoing: str
        engine: str
        passwords: tuple[str, ...]
        account_search: Field
        account_tab: str
        account_kind: str
        account_view: str
        accounts_io: AccountTransfer
        prefs: SettingsState

        def choose_outgoing(self, account_id: str) -> None: ...
        def label_of(self, account_id: str) -> str: ...

    # ------------------------------------------------------------ account state

    def _status(self, account_id: str, status: str, detail: str = '') -> None:
        self.accounts = tuple(
            replace(v, status=status, detail=detail) if v.account.id == account_id else v
            for v in self.accounts
        )

    def _view(self, account_id: str) -> AccountView:
        return next(v for v in self.accounts if v.account.id == account_id)

    def _put(self, view: AccountView) -> None:
        ids = [v.account.id for v in self.accounts]
        if view.account.id in ids:
            self.accounts = tuple(
                view if v.account.id == view.account.id else v for v in self.accounts
            )
        else:
            self.accounts = (*self.accounts, view)

    def _store(self, account: Account) -> None:
        """Saves and redraws the account, without touching the registration state."""
        rt().store.save_account(account)
        self._follow(account)
        self._put(replace(self._view(account.id), account=account))

    def _follow(self, account: Account) -> None:
        """The open editor takes what the list just changed, so that Save does not undo it."""
        if not self.form.open or self.form.id != account.id:
            return
        old, new = form_of(self._view(account.id).account), form_of(account)
        for name in AccountForm.__annotations__.keys() - {'rules'}:  # the list has no rules
            before, after = getattr(old, name), getattr(new, name)
            if isinstance(after, Field):
                before, after = before.value, after.value
            if before != after:
                setattr(self.form, name, getattr(new, name))

    def _reopen(self, account: Account) -> None:
        services = rt()
        services.store.save_account(account)
        self._follow(account)
        self._put(AccountView(account, initial_status(account)))
        if account.enabled:
            services.engine.open_account(account, services.vault.get(account.id))
        else:
            services.engine.close_account(account.id)
            if self.outgoing == account.id:
                self.choose_outgoing(DIRECT)

    # ------------------------------------------------------------ editor

    def new_account(self) -> None:
        self._leave_form('')

    def edit_account(self, account_id: str) -> None:
        if self.form.open and self.form.id == account_id:
            navigate('accounts')  # the list stays in sight: a click on the open one keeps it
        else:
            self._leave_form(account_id)

    def show_account(self, account_id: str) -> None:
        """A click on the list: the account's page. The one being edited stays as it is."""
        if self.form.open and self.form.id == account_id:
            navigate('accounts')
        else:
            self._leave_form(account_id, type(self).open_view)

    def open_view(self, account_id: str) -> None:
        self.form, self.account_view = AccountForm(), account_id
        navigate('accounts')

    def close_account(self) -> None:
        self.account_view = ''

    def _leave_form(self, account_id: str, then: Callable[..., None] | None = None) -> None:
        """Opens an account ('' is a new one), asking first if another has unsaved changes."""
        then = then or type(self).open_form
        if self._unsaved():
            confirm(
                t("This account's changes are not saved yet."),
                then,
                value=account_id,
                title=t('Discard changes?'),
                yes=t('Discard'),
                no=t('Cancel'),
                destructive=True,
            )
        else:
            then(self, account_id)

    def _unsaved(self) -> bool:
        f = self.form
        if not f.open:
            return False
        saved = next((v.account for v in self.accounts if v.account.id == f.id), None)
        return touched(f) if saved is None else dirty(f, saved)

    def open_form(self, account_id: str) -> None:
        if account_id:
            self.form = form_of(self._view(account_id).account)
        else:
            self.form = AccountForm(open=True)
        self.account_view = account_id  # closing the form comes back to the account's page
        navigate('accounts')

    def cancel_form(self) -> None:
        self.form = AccountForm()

    def discard_form(self) -> None:
        if self.form.id:
            self.open_form(self.form.id)
        else:
            self.form = AccountForm()

    def save_account(self) -> None:
        f = self.form
        saved = next((v.account for v in self.accounts if v.account.id == f.id), None)
        try:
            account = build(f, saved)
        except ValueError as exc:
            f.error, f.advanced = str(exc), True  # the field to fix is almost always in there
            return
        self._keep_password(account)
        self._reopen(account)
        self.form, self.account_view = AccountForm(), account.id
        toast(t('Saved · reconnecting') if saved else t('Account created'), tone='success')

    def _has_password(self, account_id: str, on: bool) -> None:
        others = tuple(i for i in self.passwords if i != account_id)
        self.passwords = (*others, account_id) if on else others

    def clear_account_filter(self) -> None:
        self.account_search, self.account_tab, self.account_kind = Field(), 'all', 'all'

    def _keep_password(self, account: Account) -> None:
        f, vault = self.form, rt().vault
        self._has_password(account.id, bool(f.password.value) or account.id in self.passwords)
        if f.clear_password or account.kind != 'register':
            self._has_password(account.id, False)
            vault.delete(account.id)
        elif f.password.value:  # blank on an edit: the stored password stays
            kept = vault.set(account.id, f.password.value, remember=f.remember)
            if f.remember and not kept:
                toast(
                    t('No system vault: the password is valid only in this session'), tone='warning'
                )
        elif not f.remember and (old := vault.get(account.id)) is not None:
            vault.set(
                account.id, old, remember=False
            )  # leaves the vault, stays only in the session

    def choose_ringtone(self, choice: str) -> None:
        if choice == 'file':
            open_file(AccountsMixin.picked_ringtone, types=(t('WAV audio (*.wav)'),))
        else:
            self.form.ringtone = '' if choice == 'default' else RING_SILENT

    def picked_ringtone(self, paths: str | tuple[str, ...]) -> None:
        path = paths if isinstance(paths, str) else paths[0]
        if is_wav(Path(path)):
            self.form.ringtone = path
        else:
            toast(t('Not a WAV that Sonare can play'), description=path, tone='warning')

    def toggle_clear_password(self) -> None:
        self.form.clear_password = not self.form.clear_password
        self.form.password = Field()

    # ------------------------------------------------------------ dialing rules

    def add_rule(self) -> None:
        self.form.rules = (*self.form.rules, rule_form(DialRule()))

    def remove_rule(self, index: int) -> None:
        self.form.rules = tuple(r for i, r in enumerate(self.form.rules) if i != index)

    def duplicate_rule(self, index: int) -> None:
        rules = list(self.form.rules)
        rules.insert(index + 1, rule_form(rule_of(rules[index])))
        self.form.rules = tuple(rules)

    def set_rule_action(self, index: int, action: str) -> None:
        self.form.rules = tuple(
            r.set(action=action) if i == index else r for i, r in enumerate(self.form.rules)
        )

    def order_rules(self, order: tuple[str, ...]) -> None:
        """The sortable list: the chosen ones, in order, become active; the chips are the disabled
        ones."""
        rules = self.form.rules
        chosen = [int(i) for i in order if i.isdigit() and int(i) < len(rules)]
        rest = [i for i in range(len(rules)) if i not in chosen]
        on = [rules[i].set(enabled=True) for i in chosen]
        self.form.rules = (*on, *(rules[i].set(enabled=False) for i in rest))

    # ------------------------------------------------------------ list

    def toggle_account(self, account_id: str) -> None:
        view = self._view(account_id)
        self._reopen(replace(view.account, enabled=not view.account.enabled))

    def toggle_dnd(self, account_id: str) -> None:
        account = self._view(account_id).account
        self._store(replace(account, dnd=not account.dnd))
        label = account.label
        if account.dnd:
            toast(t('{label} receives calls again', label=label))
        else:
            toast(t('Do not disturb on {label}', label=label))

    def dnd_all(self, on: bool) -> None:
        for view in self.accounts:
            if view.account.dnd != on:
                self._store(replace(view.account, dnd=on))
        if on:
            toast(t('Do not disturb on all accounts'))
        else:
            toast(t('All accounts receive calls again'))

    def duplicate_account(self, account_id: str) -> None:
        source = self._view(account_id).account
        label = t('{label} (copy)', label=source.label)
        copy = replace(source, id=uuid4().hex[:8], label=label, enabled=False)
        rt().store.save_account(copy)
        self.accounts = (*self.accounts, AccountView(copy))
        toast(
            t('Account duplicated (disabled): adjust and enable'),
            description=t('The copy has no password.'),
        )

    def ask_delete_account(self, account_id: str) -> None:
        label = self.label_of(account_id)
        confirm(
            t(
                (
                    '{label} leaves the list and stops registering. The stored '
                    'password is deleted. The history stays.'
                ),
                label=label,
            ),
            AccountsMixin.delete_account,
            value=account_id,
            title=t('Delete account?'),
            yes=t('Delete'),
            no=t('Cancel'),
            destructive=True,
        )

    def delete_account(self, account_id: str) -> None:
        services = rt()
        label = self.label_of(account_id)
        services.engine.close_account(account_id)
        services.store.delete_account(account_id)
        services.vault.delete(account_id)
        self._has_password(account_id, False)
        self.accounts = tuple(v for v in self.accounts if v.account.id != account_id)
        if self.form.id == account_id:
            self.form = AccountForm()  # Save would bring it back
        if self.account_view == account_id:
            self.close_account()
        if self.outgoing == account_id:
            self.choose_outgoing(DIRECT)
        toast(t('{label} deleted', label=label))

    def register(self, account_id: str) -> None:
        self._status(account_id, 'connecting')
        rt().engine.register(account_id)

    def unregister(self, account_id: str) -> None:
        rt().engine.unregister(account_id)

    # ------------------------------------------------------------ OPTIONS: test and keep alive

    def test_account(self, account_id: str) -> None:
        """REGISTER again (Registration account) and an OPTIONS to the server."""
        a = self._view(account_id).account
        if not a.enabled:
            toast(t('Enable and save the account before testing'), tone='warning')
            return
        if a.register:
            self.register(account_id)
        self._set_options(account_id, t('Testing...'), None)
        rt().engine.options(account_id, _options_target(a), f'{ACCOUNT_KEY}{account_id}')

    def ping_account(self, account_id: str) -> None:
        """An OPTIONS now, without registering again and without a toast."""
        a = self._view(account_id).account
        if a.enabled and self.engine == 'running':
            rt().engine.options(a.id, _options_target(a), f'{PING_KEY}{a.id}')

    def toggle_monitor(self, account_id: str, on: bool) -> None:
        self._store(replace(self._view(account_id).account, monitor=on))

    def monitor_tick(self) -> None:
        """Keep alive: OPTIONS to the server of each monitored account, at the Settings interval."""
        if self.engine != 'running':
            return
        now, interval = time.time(), self.prefs.monitor_interval
        for view in self.accounts:
            a = view.account
            if a.enabled and a.monitor and now - view.checked_at >= interval:
                self._put(replace(view, checked_at=now))
                rt().engine.options(a.id, _options_target(a), f'{MONITOR_KEY}{a.id}')

    def _find(self, account_id: str) -> AccountView | None:
        return next((v for v in self.accounts if v.account.id == account_id), None)

    def _options_result(self, event: RequestResult) -> None:
        monitor = event.key.startswith(MONITOR_KEY)
        quiet = monitor or event.key.startswith(PING_KEY)
        prefix = MONITOR_KEY if monitor else PING_KEY if quiet else ACCOUNT_KEY
        view = self._find(event.key.removeprefix(prefix))
        if view is None:
            return
        up = event.code is not None and (event.code < DOWN or not quiet)
        text, latency = _options_text(event)
        ping = Ping(time.time(), event.code, event.reason, latency, up)
        pings = (*view.pings, ping)[-PING_HISTORY:]
        self._put(replace(view, options=text, reachable=up, latency_ms=latency, pings=pings))
        if monitor:
            self._trunk_changed(view, up, event)
        elif not quiet:
            label = view.account.label
            toast(f'{label}: {text}', tone='success' if up else 'warning')

    def _trunk_changed(self, before: AccountView, up: bool, event: RequestResult) -> None:
        if before.reachable is up or (before.reachable is None and up):
            return
        label, journal = before.account.label, rt().journal
        if up:
            journal.log('info', 'register', f'{label}: server answering again ({event.code})')
        else:
            journal.log('warning', 'register', f'{label}: no OPTIONS answer from {event.target}')
        data = {'account': before.account.id, 'code': event.code, 'reason': event.reason}
        self.prefs.fire('trunk.up' if up else 'trunk.down', data)

    def _set_options(self, account_id: str, text: str, reachable: bool | None) -> None:
        self.accounts = tuple(
            replace(v, options=text, reachable=reachable) if v.account.id == account_id else v
            for v in self.accounts
        )

    # ------------------------------------------------------------ export and import

    def export_accounts(self) -> None:
        from sonare.accounts.importing import account_passwords  # late: it imports this module
        from sonare.accounts.transfer import AccountTransfer

        services = rt()
        saved = len(
            account_passwords(services.vault, (v.account for v in self.accounts), services.store)
        )
        self.accounts_io = AccountTransfer(
            open=True, mode='export', saved=saved, take_passwords=bool(saved)
        )

    def confirm_export_accounts(self) -> None:
        tr = self.accounts_io
        if tr.take_passwords and tr.saved:
            if len(tr.password.value) < secrets_mod.MIN_PASSPHRASE:
                tr.error = t(
                    'Use a passphrase of at least {n} characters', n=secrets_mod.MIN_PASSPHRASE
                )
                return
            if tr.password.value != tr.again.value:
                tr.error = t('The two passphrases differ')
                return
        tr.error = ''
        save_file(
            AccountsMixin.write_accounts,
            name='sonare-accounts.json',
            types=(t('JSON (*.json)'),),
        )

    def write_accounts(self, path: str | tuple[str, ...]) -> None:
        from sonare.accounts.importing import account_passwords, dump_accounts  # late
        from sonare.accounts.transfer import AccountTransfer

        target = Path(path[0] if isinstance(path, tuple) else path)
        rows = [asdict(v.account) for v in self.accounts]
        tr = self.accounts_io
        pairs: tuple[tuple[str, str], ...] = ()
        try:
            if tr.take_passwords and tr.saved:
                services = rt()
                pairs = account_passwords(
                    services.vault, (v.account for v in self.accounts), services.store
                )
            text = (
                dump_accounts(rows, pairs, tr.password.value)
                if pairs
                else json.dumps(rows, ensure_ascii=False, indent=2)
            )
            target.write_text(text, encoding='utf-8')
        except (OSError, ValueError) as exc:
            toast(t('Could not export'), description=str(exc), tone='destructive')
            return
        message = (
            t('{n} accounts exported, with encrypted passwords', n=len(rows))
            if pairs
            else t('{n} accounts exported, without passwords', n=len(rows))
        )
        toast(message, tone='success')
        self.accounts_io = AccountTransfer()

    def import_accounts(self) -> None:
        from sonare.accounts.transfer import AccountTransfer

        self.accounts_io = AccountTransfer(open=True, mode='import')

    def choose_accounts_file(self, fmt: str) -> None:
        self.accounts_io.error = ''
        types = (t('TOML (*.toml)'),) if fmt == 'toml' else (t('JSON (*.json)'),)
        open_file(AccountsMixin.read_accounts, types=types)

    def choose_microsip_file(self) -> None:
        self.accounts_io.error = ''
        open_file(AccountsMixin.read_microsip_accounts, types=(t('MicroSIP settings (*.ini)'),))

    def read_accounts(self, paths: tuple[str, ...]) -> None:
        from sonare.accounts.importing import (  # late: it imports this module
            read_accounts_json,
            read_toml_accounts,
        )

        source = Path(paths[0])
        try:
            if source.suffix.lower() == '.toml':
                rows, sealed = read_toml_accounts(source), None
            else:
                rows, sealed = read_accounts_json(source)
        except (OSError, ValueError, RecursionError) as exc:
            self.accounts_io.error = str(exc)
            return
        if sealed is not None:
            tr = self.accounts_io
            tr.mode, tr.path, tr.file, tr.error = 'unlock', str(source), source.name, ''
            tr.password = Field()
            return
        self._import_accounts_data(rows)

    def read_microsip_accounts(self, paths: tuple[str, ...]) -> None:
        from sonare.accounts.importing import read_microsip_accounts  # late

        try:
            data = read_microsip_accounts(Path(paths[0]))
        except (OSError, ValueError, RecursionError) as exc:
            self.accounts_io.error = str(exc)
            return
        self._import_accounts_data(data)

    def confirm_import_accounts(self) -> None:
        from sonare.accounts.importing import open_accounts_rows, read_accounts_json  # late

        tr = self.accounts_io
        try:
            rows, sealed = read_accounts_json(Path(tr.path))
            if sealed is not None and tr.password.value:
                rows = open_accounts_rows(rows, sealed, tr.password.value)
        except (OSError, ValueError, RecursionError) as exc:
            tr.error = str(exc)
            return
        self._import_accounts_data(rows)

    def _import_accounts_data(self, data: list[Any]) -> None:
        from sonare.accounts.importing import import_rows  # late: it imports this module
        from sonare.accounts.transfer import AccountTransfer

        added, waiting = import_rows(data)
        self.accounts_io = AccountTransfer()
        self.accounts = (*self.accounts, *(AccountView(a) for a in added))
        for account in added:
            self._has_password(account.id, account.register)
        self.prefs.variables = vars_mod.load(rt().store)
        toast(
            t('{n} accounts imported', n=len(added)),
            description=_import_notes(data, added, waiting),
            tone='success' if added else 'warning',
        )


def _import_notes(data: list[Any], added: list[Account], waiting: int) -> str:
    """What the toast says after an import, beside the count."""
    skipped = len(data) - len(added)
    notes = [t('{n} ignored for invalid data.', n=skipped)] if skipped else []
    proxied = [a.label for a in added if a.proxy]
    if proxied:
        names = ', '.join(proxied)
        notes.append(t('Check the outbound proxy of: {names}.', names=names))
    if any(a.register for a in added):
        notes.append(t('They come in disabled and without answering on their own.'))
    else:
        notes.append(
            t('They come in disabled, without a password and without answering on their own.')
        )
    if waiting:
        notes.append(
            t('{n} wait for a password variable: fill it in Settings > Variables.', n=waiting)
        )
    return ' '.join(notes)


_TYPES = {f.name: str if f.default is MISSING else type(f.default) for f in fields(Account)}


def _typed(name: str, value: Any) -> bool:
    expected = _TYPES.get(name)
    if expected is float:
        return type(value) in (int, float)
    if expected is tuple:
        return isinstance(value, list)
    return expected is None or type(value) is expected  # bool does not pass as int, nor the reverse


def _known_choices(values: dict[str, Any]) -> None:
    """An unknown DTMF goes back to the default and a ring that is not a readable WAV goes back to
    the app ring."""
    if values.get('dtmf') not in DTMF_METHODS:
        values.pop('dtmf', None)
    ring = values.get('ringtone', '')
    if ring not in ('', RING_SILENT) and not is_wav(Path(ring)):
        values.pop('ringtone')


def imported_accounts(data: list[Any]) -> list[Account]:
    """The valid accounts from a file: disabled, with no password and no auto-answer."""
    known = {f.name for f in fields(Account)} - {'id', 'enabled', 'auto_answer'}
    added = []
    for item in data:
        if not isinstance(item, dict):
            continue
        values = {k: v for k, v in item.items() if k in known}
        if not all(_typed(k, v) for k, v in values.items()):
            continue
        values.setdefault('label', f'{values.get("user")}@{values.get("server")}')
        _known_choices(values)
        try:
            added.append(account_from({**values, 'id': uuid4().hex[:8], 'enabled': False}))
        except AttributeError, TypeError, ValueError:
            continue
    return added
