"""The side-panel state and the import/export handlers shared by the pages."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import TYPE_CHECKING, cast

from ardor import State, open_file, save_file, toast

from sonare.i18n import t
from sonare.runtime import rt
from sonare.transfers import calls as calls_mod
from sonare.transfers import people as people_mod
from sonare.transfers.common import read_text, write_text

if TYPE_CHECKING:
    from sonare.automation.state import AutomationState
    from sonare.contacts.state import ContactsState, MessagesState
    from sonare.journal import LogLine
    from sonare.logs.state import LogsState
    from sonare.state import Sonare
    from sonare.telephony.models import CallRecord

EMPTY = ''

FILTERS = {
    'json': t('JSON (*.json)'),
    'jsonl': t('JSON Lines (*.jsonl)'),
    'csv': t('CSV (*.csv)'),
    'vcf': t('vCard (*.vcf)'),
    'toml': t('TOML (*.toml)'),
}
FILTERS_BY_NAME = {value: key for key, value in FILTERS.items()}
IMPORT_FORMATS = {
    'contacts': ('vcf', 'csv', 'json'),
    'messages': ('json', 'jsonl'),
    'history': ('json', 'jsonl'),
    'scripts': ('json',),
}
EXPORT_FORMATS = {
    'contacts': ('vcf', 'csv', 'json'),
    'messages': ('json', 'jsonl'),
    'history': ('json', 'jsonl', 'csv'),
    'scripts': ('json',),
    'logs': ('json', 'jsonl', 'csv'),
}
EXT = {'json': 'json', 'jsonl': 'jsonl', 'csv': 'csv', 'vcf': 'vcf', 'toml': 'toml'}
EXAMPLES = {
    ('accounts', 'json'): ('sonare-accounts-example.json', 'json'),
    ('accounts', 'toml'): ('sonare-accounts-example.toml', 'toml'),
    ('contacts', 'vcf'): ('sonare-contacts-example.vcf', 'vcf'),
    ('contacts', 'csv'): ('sonare-contacts-example.csv', 'csv'),
    ('contacts', 'json'): ('sonare-contacts-example.json', 'json'),
    ('messages', 'json'): ('sonare-messages-example.json', 'json'),
    ('messages', 'jsonl'): ('sonare-messages-example.jsonl', 'jsonl'),
    ('history', 'json'): ('sonare-history-example.json', 'json'),
    ('history', 'jsonl'): ('sonare-history-example.jsonl', 'jsonl'),
    ('scripts', 'json'): ('sonare-script-example.json', 'json'),
}


class TransferState(State):
    open: bool = False
    page: str = ''  # accounts, contacts, messages, history, scripts, logs
    mode: str = 'import'  # import or export
    kind: str = ''  # the format waiting for the file dialog: page:fmt or role:page:fmt
    error: str = ''

    def close(self) -> None:
        self.open, self.page, self.mode, self.kind, self.error = False, '', 'import', '', ''


def _pick(paths: str | tuple[str, ...] | list[str]) -> str:
    return paths if isinstance(paths, str) else paths[0]


def _today() -> str:
    return time.strftime('%Y-%m-%d')


def _save_name(page: str, fmt: str, script_name: str = '') -> str:
    if page == 'scripts':
        return f'{script_name}.{EXT[fmt]}'
    return f'sonare-{page}-{_today()}.{EXT[fmt]}'


def _example_text(page: str, fmt: str) -> str:
    if page == 'accounts':
        return _account_sample(fmt)
    if page == 'contacts':
        return people_mod.contacts_example(fmt)
    if page == 'messages':
        return people_mod.messages_example(fmt)
    if page == 'history':
        return calls_mod.history_example(fmt)
    if page == 'scripts':
        return _script_sample()
    raise ValueError(page)


def _account_sample(fmt: str) -> str:
    import json

    from sonare.settings.tomlfile import dumps

    row = {
        'label': 'Example',
        'server': 'pbx.example.com',
        'user': '1001',
        'port': 5060,
        'register': True,
    }
    row['password'] = EMPTY
    if fmt == 'toml':
        return dumps({'accounts': [row]})
    return json.dumps([row], ensure_ascii=False, indent=2) + '\n'


def _script_sample() -> str:
    from sonare.automation.catalog import new_step
    from sonare.automation.check import dump
    from sonare.automation.model import Script

    return dump(Script('Example script', (new_step('trigger'),)))


def _slug(name: str) -> str:
    kept = ''.join(c if c.isalnum() else '-' for c in name.lower()).strip('-')
    return kept[:40] or 'script'


class TransferMixin:
    if TYPE_CHECKING:
        transfer_panel: TransferState
        contacts: ContactsState
        messages: MessagesState
        automation: AutomationState
        logs: LogsState
        history: tuple[CallRecord, ...]

    # ------------------------------------------------------------ panel actions

    def open_transfer(self, spec: str) -> None:
        page, _, mode = spec.partition(':')
        tr = self.transfer_panel
        tr.open, tr.page, tr.mode, tr.kind, tr.error = True, page, mode, '', ''

    def transfer_pick(self, spec: str) -> None:
        page, _, fmt = spec.partition(':')
        tr = self.transfer_panel
        tr.kind, tr.error = f'{page}:{fmt}', ''
        open_file(TransferMixin.transfer_import, types=(FILTERS[fmt],))

    def transfer_save(self, spec: str) -> None:
        role, page, fmt = spec.split(':', 2)
        tr = self.transfer_panel
        if role == 'export' and not self._export_ready(page):
            return
        tr.kind, tr.error = spec, ''
        name = _save_name(page, fmt, self._script_slug() if page == 'scripts' else '')
        save_file(TransferMixin.transfer_write, name=name, types=(FILTERS[fmt],))

    def _script_slug(self) -> str:
        work = self.automation.work
        return _slug(work.name) if work is not None else 'script'

    def _export_ready(self, page: str) -> bool:
        match page:
            case 'contacts':
                return bool(self.contacts.items)
            case 'messages':
                return bool(self.messages.conversations)
            case 'history':
                from sonare.ui.history.filter import matching

                return bool(matching(cast('Sonare', self)))
            case 'scripts':
                return self.automation.work is not None
            case 'logs':
                return bool(self.logs.shown())
            case _:
                return False

    # ------------------------------------------------------------ import

    def transfer_import(self, paths: str | tuple[str, ...]) -> None:
        page, _, fmt = self.transfer_panel.kind.partition(':')
        try:
            self._import(page, fmt, _pick(paths))
        except (OSError, ValueError, UnicodeDecodeError, sqlite3.Error, RecursionError) as exc:
            self.transfer_panel.error = str(exc)

    def _import(self, page: str, fmt: str, path: str) -> None:
        match page:
            case 'contacts':
                self._import_contacts(fmt, path)
            case 'messages':
                self._import_messages(fmt, path)
            case 'history':
                self._import_history(fmt, path)
            case 'scripts':
                self._import_script(path)
            case _:
                raise ValueError(page)

    def _import_contacts(self, fmt: str, path: str) -> None:
        from sonare.contacts import store as contacts_store

        found, invalid = people_mod.contacts_import(path, fmt)
        taken = {contacts_store.number_key(n) for c in self.contacts.items for n in c.numbers}
        fresh = []
        for contact in found:
            keys = {contacts_store.number_key(n) for n in contact.numbers}
            if not keys & taken:
                fresh.append(contact)
                taken |= keys
        db = rt().store.db
        contacts_store.add_contacts(db, fresh)
        self.contacts.items = contacts_store.contacts(db)
        duplicates = len(found) - len(fresh)
        toast(
            t('{n} contacts imported', n=len(fresh)),
            description=t(
                '{ignored} ignored: {duplicates} duplicates, {invalid} invalid',
                ignored=invalid + duplicates,
                duplicates=duplicates,
                invalid=invalid,
            ),
            tone='success' if fresh else 'warning',
        )
        self.transfer_panel.close()

    def _import_messages(self, fmt: str, path: str) -> None:
        from sonare.contacts import store as contacts_store

        found, invalid = people_mod.parse_messages(read_text(path), fmt)
        db = rt().store.db
        added, duplicates = people_mod.import_messages(db, found)
        self.messages.conversations = contacts_store.conversations(db)
        if self.messages.current:
            self.messages.thread = contacts_store.thread(db, self.messages.current)
        toast(
            t('{n} messages imported', n=added),
            description=t(
                '{ignored} ignored: {duplicates} duplicates, {invalid} invalid',
                ignored=invalid + duplicates,
                duplicates=duplicates,
                invalid=invalid,
            ),
            tone='success' if added else 'warning',
        )
        self.transfer_panel.close()

    def _import_history(self, fmt: str, path: str) -> None:
        found, invalid = calls_mod.parse_calls(read_text(path), fmt)
        added, duplicates = calls_mod.import_calls(rt().store, found)
        self.history = rt().store.calls()
        toast(
            t('{n} calls imported', n=added),
            description=t(
                '{ignored} ignored: {duplicates} duplicates, {invalid} invalid',
                ignored=invalid + duplicates,
                duplicates=duplicates,
                invalid=invalid,
            ),
            tone='success' if added else 'warning',
        )
        self.transfer_panel.close()

    def _import_script(self, path: str) -> None:
        from sonare.automation.check import read_file

        script, cleared = read_file(path)
        self.automation._add(script)
        audio = t(' Choose {n} audio file(s) again.', n=cleared) if cleared else ''
        toast(
            t('Script imported'),
            description=t('Check the steps before running.{audio}', audio=audio),
        )
        self.transfer_panel.close()

    # ------------------------------------------------------------ export and examples

    def transfer_write(self, path: str | tuple[str, ...]) -> None:
        role, page, fmt = self.transfer_panel.kind.split(':', 2)
        target = Path(_pick(path))
        try:
            if role == 'example':
                _name, file_fmt = EXAMPLES[(page, fmt)]
                write_text(target, _example_text(page, file_fmt), bom=(fmt == 'csv'))
                toast(t('Saved to {name}', name=target.name), tone='success')
                return
            text, bom = self._export_text(page, fmt)
            write_text(target, text, bom=bom)
        except (OSError, ValueError) as exc:
            toast(t('Could not save'), description=str(exc), tone='destructive')
            return
        toast(t('Saved to {name}', name=target.name), tone='success')
        self.transfer_panel.close()

    def _export_text(self, page: str, fmt: str) -> tuple[str, bool]:
        if page == 'contacts':
            return people_mod.contacts_text(self.contacts.items, fmt), fmt == 'csv'
        if page == 'messages':
            return (
                people_mod.messages_jsonl(people_mod.all_messages(rt().store.db))
                if fmt == 'jsonl'
                else people_mod.messages_json(people_mod.all_messages(rt().store.db))
            ), False
        if page == 'history':
            from sonare.ui.history.filter import matching, to_csv

            records = matching(cast('Sonare', self))
            if fmt == 'csv':
                return to_csv(records), True
            return (
                calls_mod.calls_jsonl(records) if fmt == 'jsonl' else calls_mod.calls_json(records)
            ), False
        if page == 'scripts':
            from sonare.automation.check import dump

            work = self.automation.work
            if work is None:
                raise ValueError(t('No script to export'))
            return dump(work), False
        if page == 'logs':
            from sonare.transfers.logs import logs_text

            lines: list[LogLine] = self.logs.shown()
            return logs_text(lines, fmt), fmt == 'csv'
        raise ValueError(page)


__all__ = ['FILTERS_BY_NAME', 'TransferMixin', 'TransferState']
