"""The export and import side panels: the passphrase of the passwords in the .zip."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Button, Input, Switch, Text

from sonare.desk.panes import form_end, side_sheet
from sonare.i18n import t
from sonare.literal import Alert
from sonare.settings.state import SettingsState
from sonare.state import Sonare

if TYPE_CHECKING:
    from collections.abc import Iterator


def pack_dialog(p: SettingsState):
    exporting = p.pack != 'import'
    with side_sheet(
        t('Export the configuration') if exporting else t('Import the configuration?'),
        open=bool(p.pack),
        on_change=SettingsState.close_pack,
        key='pack-dialog',
    ):
        if p.pack_error:
            yield Alert(p.pack_error, tone='destructive')
        yield from export_form(p) if exporting else import_form(p)
        go = Button(
            t('Export') if exporting else t('Import'),
            variant='primary',
            on_click=Sonare.confirm_export if exporting else Sonare.apply_locked,
            key='pack-go',
        )
        yield form_end(SettingsState.close_pack, go)


def export_form(p: SettingsState) -> Iterator[object]:
    yield Switch(
        SettingsState.pack_secrets,
        t('Take the passwords along'),
        description=t('Encrypted with a passphrase. Without it, nobody recovers them.'),
        key='pack-secrets',
    )
    if p.pack_secrets:
        yield passphrase(p.pack_pass, t('Passphrase'), 'pack-pass')
        yield passphrase(p.pack_again, t('Repeat the passphrase'), 'pack-again')


def import_form(p: SettingsState) -> Iterator[object]:
    for line in filter(None, p.pack_text.splitlines()):
        yield Text(line)
    yield passphrase(
        p.pack_pass,
        t('Passphrase'),
        'pack-pass',
        t('The file has encrypted passwords. Empty imports the rest without them.'),
    )


def passphrase(target: object, label: str, key: str, description: str | None = None):
    return Input(
        target,
        label=label,
        type='password',
        autocomplete='off',
        description=description,
        key=key,
    )
