"""The import and export side panel: formats, examples and the action buttons."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Button, Row, Text

from sonare.desk.panes import side_sheet
from sonare.i18n import t
from sonare.literal import Alert
from sonare.transfers.state import EXPORT_FORMATS, IMPORT_FORMATS, TransferState

if TYPE_CHECKING:
    from collections.abc import Iterator

    from sonare.state import Sonare

IMPORT_LABELS = {
    'json': t('JSON file...'),
    'jsonl': t('JSON Lines file...'),
    'csv': t('CSV file...'),
    'vcf': t('vCard file...'),
    'toml': t('TOML file...'),
}
EXAMPLE_LABELS = {
    'json': t('JSON example'),
    'jsonl': t('JSON Lines example'),
    'csv': t('CSV example'),
    'vcf': t('vCard example'),
    'toml': t('TOML example'),
}
EXPORT_LABELS = {
    'json': t('Export JSON'),
    'jsonl': t('Export JSON Lines'),
    'csv': t('Export CSV'),
    'vcf': t('Export vCard'),
    'toml': t('Export TOML'),
}


def transfer_dialog(s: Sonare):
    from sonare.state import Sonare as Root

    tr = s.transfer_panel
    with side_sheet(
        _title(tr.page, tr.mode),
        open=tr.open,
        on_change=TransferState.close,
        key='transfer-dialog',
    ):
        if tr.error:
            yield Alert(t('Import refused'), tr.error, tone='destructive')
        if tr.mode == 'import':
            yield from import_form(s, Root)
        else:
            yield from export_form(s, Root)


def _title(page: str, mode: str) -> str:
    import_mode = mode == 'import'
    match page:
        case 'contacts':
            return t('Import contacts') if import_mode else t('Export contacts')
        case 'messages':
            return t('Import messages') if import_mode else t('Export messages')
        case 'history':
            return t('Import history') if import_mode else t('Export history')
        case 'scripts':
            return t('Import scripts') if import_mode else t('Export script')
        case 'logs':
            return t('Export logs')
        case _:
            return t('Import') if import_mode else t('Export')


def _description(page: str, mode: str) -> str:
    if mode == 'export':
        if page == 'logs':
            return t('The lines that pass the filters, without credentials.')
        if page == 'history':
            return t('The calls that pass the filters.')
        if page == 'scripts':
            return t('The open script as JSON.')
        return t('Choose a format.')
    match page:
        case 'contacts':
            return t('From a vCard, CSV or JSON file.')
        case 'messages' | 'history':
            return t('From a JSON or JSON Lines file.')
        case 'scripts':
            return t('From a Sonare script JSON file.')
        case _:
            return ''


def _format_label(fmt: str, role: str) -> str:
    labels = {'file': IMPORT_LABELS, 'example': EXAMPLE_LABELS, 'export': EXPORT_LABELS}[role]
    return labels[fmt]


def _ready(s: Sonare, page: str) -> bool:
    if page == 'contacts':
        return bool(s.contacts.items)
    if page == 'messages':
        return bool(s.messages.conversations)
    if page == 'scripts':
        return s.automation.work is not None
    if page == 'logs':
        return bool(s.logs.shown())
    if page == 'history':
        from sonare.ui.history.filter import matching

        return bool(matching(s))
    return False


def import_form(s: Sonare, app: type[Sonare]) -> Iterator[object]:
    tr = s.transfer_panel
    description = _description(tr.page, 'import')
    if description:
        yield Text(description)
    for fmt in IMPORT_FORMATS.get(tr.page, ()):
        yield Button(
            _format_label(fmt, 'file'),
            icon='upload',
            variant='outline',
            on_click=app.transfer_pick,
            value=f'{tr.page}:{fmt}',
            key=f'transfer-import-{fmt}',
        )
    yield Text(t('Examples'), size='sm', muted=True)
    with Row(gap=2, wrap=True):
        for fmt in IMPORT_FORMATS.get(tr.page, ()):
            yield Button(
                _format_label(fmt, 'example'),
                icon='download',
                variant='ghost',
                size='sm',
                on_click=app.transfer_save,
                value=f'example:{tr.page}:{fmt}',
                key=f'transfer-example-{fmt}',
            )
    yield Row(
        Button(
            t('Cancel'),
            variant='ghost',
            on_click=TransferState.close,
            key='transfer-cancel',
        ),
        justify='end',
    )


def export_form(s: Sonare, app: type[Sonare]) -> Iterator[object]:
    tr = s.transfer_panel
    description = _description(tr.page, 'export')
    if description:
        yield Text(description)
    ready = _ready(s, tr.page)
    for fmt in EXPORT_FORMATS.get(tr.page, ()):
        yield Button(
            _format_label(fmt, 'export'),
            icon='download',
            variant='outline',
            disabled=not ready,
            on_click=app.transfer_save,
            value=f'export:{tr.page}:{fmt}',
            key=f'transfer-export-{fmt}',
        )
    if not ready and tr.page == 'scripts':
        yield Text(t('Open a script to export it.'), size='sm', muted=True)
    yield Row(
        Button(
            t('Cancel'),
            variant='ghost',
            on_click=TransferState.close,
            key='transfer-cancel',
        ),
        justify='end',
    )
