"""The Accounts import and export side panel: the file, and the passphrase of the passwords."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Button, Field, Input, Row, State, Switch, Text

from sonare.desk.panes import form_end, side_sheet
from sonare.i18n import t
from sonare.literal import Alert

if TYPE_CHECKING:
    from sonare.state import Sonare


class AccountTransfer(State):
    open: bool = False
    mode: str = 'import'  # import, unlock, export
    saved: int = 0  # saved passwords the export can take along
    take_passwords: bool = True
    password: Field = Field()
    again: Field = Field()
    path: str = ''  # the file waiting for its passphrase
    file: str = ''
    error: str = ''

    def close(self) -> None:
        self.open, self.mode, self.error = False, 'import', ''
        self.password, self.again = Field(), Field()
        self.path, self.file = '', ''


def accounts_io_dialog(s: Sonare):
    from sonare.state import Sonare as Root  # late: state imports AccountTransfer

    tr = s.accounts_io
    exporting = tr.mode == 'export'
    title = t('Export accounts') if exporting else t('Import accounts')
    with side_sheet(
        title,
        open=tr.open,
        on_change=AccountTransfer.close,
        key='accounts-io-dialog',
    ):
        if tr.error:
            yield Alert(
                t('Not saved') if exporting else t('Import refused'),
                tr.error,
                tone='destructive',
            )
        if exporting:
            yield from export_form(s, Root)
        elif tr.mode == 'unlock':
            yield from unlock_form(s, Root)
        else:
            yield from import_form(Root)


def export_form(s: Sonare, app: type[Sonare]):
    tr = s.accounts_io
    if not tr.saved:
        yield Text(t('No saved passwords to include.'), size='sm', muted=True)
    else:
        yield Switch(
            AccountTransfer.take_passwords,
            t('Take the passwords along'),
            description=t('Encrypted with a passphrase. Without it, nobody recovers them.'),
            key='accounts-export-secrets',
        )
        if tr.take_passwords:
            yield passphrase(tr.password, t('Passphrase'), 'accounts-export-pass')
            yield passphrase(tr.again, t('Repeat the passphrase'), 'accounts-export-again')
    go = Button(
        t('Export'),
        variant='primary',
        on_click=app.confirm_export_accounts,
        key='accounts-export-go',
    )
    yield form_end(AccountTransfer.close, go, cancel_key='accounts-export-cancel')


def unlock_form(s: Sonare, app: type[Sonare]):
    tr = s.accounts_io
    yield Text(
        t(
            '{file} has encrypted passwords. Enter the passphrase, or leave it empty to '
            'import the accounts without them.',
            file=tr.file,
        )
    )
    yield passphrase(tr.password, t('Passphrase'), 'accounts-import-pass')
    go = Button(
        t('Import'),
        variant='primary',
        on_click=app.confirm_import_accounts,
        key='accounts-import-go',
    )
    yield form_end(AccountTransfer.close, go, cancel_key='accounts-import-cancel')


def import_form(app: type[Sonare]):
    yield Text(t('From a Sonare file (JSON or TOML), or from another softphone such as MicroSIP.'))
    yield Button(
        t('JSON file...'),
        icon='upload',
        variant='outline',
        on_click=app.choose_accounts_file,
        value='json',
        key='accounts-import-json',
    )
    yield Button(
        t('TOML file...'),
        icon='upload',
        variant='outline',
        on_click=app.choose_accounts_file,
        value='toml',
        key='accounts-import-toml',
    )
    yield Button(
        t('From MicroSIP...'),
        icon='upload',
        variant='outline',
        on_click=app.choose_microsip_file,
        key='accounts-import-microsip',
    )
    yield Text(t('Examples'), size='sm', muted=True)
    with Row(gap=2, wrap=True):
        yield Button(
            t('JSON example'),
            icon='download',
            variant='ghost',
            size='sm',
            on_click=app.transfer_save,
            value='example:accounts:json',
            key='accounts-example-json',
        )
        yield Button(
            t('TOML example'),
            icon='download',
            variant='ghost',
            size='sm',
            on_click=app.transfer_save,
            value='example:accounts:toml',
            key='accounts-example-toml',
        )
    yield Row(
        Button(
            t('Cancel'),
            variant='ghost',
            on_click=AccountTransfer.close,
            key='accounts-import-cancel',
        ),
        justify='end',
    )


def passphrase(target: object, label: str, key: str):
    return Input(target, label=label, type='password', autocomplete='off', key=key)
