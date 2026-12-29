"""The config.toml section of Settings: the whole configuration as text, checked while typing."""

from __future__ import annotations

import tomllib
from typing import TYPE_CHECKING

from ardor import Button, CodeDiagnostic, CodeEditor, Text

from sonare.desk.panes import save_bar
from sonare.i18n import t
from sonare.literal import Alert
from sonare.runtime import rt
from sonare.settings import bundle
from sonare.state import Sonare

if TYPE_CHECKING:
    from sonare.settings.state import SettingsState


def problem(text: str) -> CodeDiagnostic | None:
    """Where the TOML breaks, if it does."""
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return CodeDiagnostic(exc.lineno, exc.colno, message=exc.msg)
    return None


def config_actions(p: SettingsState):
    if p.config_opened:
        yield Button(
            icon='refresh-cw',
            variant='outline',
            size='sm',
            tooltip=f'{t("Reload config.toml")}: '
            + t('Reads the file back, asking before anything changes'),
            on_click=Sonare.reload_config_toml,
            key='reload-config',
        )
    yield Button(
        icon='external-link',
        variant='outline',
        size='sm',
        tooltip=f'{t("Open in another app")}: '
        + t('Writes the settings, without passwords, and opens the file in your editor'),
        on_click=Sonare.open_config_toml,
        key='open-config',
    )


def config(s: Sonare):
    p = s.prefs
    current = bundle.config_text(rt().store)
    text = current if p.config_draft is None else p.config_draft
    wrong = problem(text)
    stale = p.config_draft is not None and p.config_base != current
    yield Text(
        t(
            'Saving works like an import: it asks first and keeps a copy. Turn accounts on and '
            'delete items on their own pages.'
        ),
        size='sm',
        muted=True,
    )
    yield CodeEditor(
        value=text,
        on_change=Sonare.edit_config_text,
        on_save=Sonare.save_config_text,
        on_complete=Sonare.complete_config_text,
        language='config.toml',
        diagnostics=[wrong] if wrong else [],
        cls='st-config',
        label='config.toml',
        key='config-text',
    )
    above = []
    if stale:
        above.append(
            Alert(
                t('The settings changed after you started editing'),
                t('Discard to load them again; saving this text would undo that change.'),
                tone='warning',
                key='config-stale',
            )
        )
    yield from config_bar(p, wrong, stale, above)


def config_bar(p: SettingsState, wrong: CodeDiagnostic | None, stale: bool, above: list[Alert]):
    changed = p.config_draft is not None
    discard = Button(
        icon='undo-2',
        tooltip=t('Discard'),
        variant='ghost',
        size='sm',
        on_click=Sonare.discard_config_text,
        disabled=not changed,
        key='config-discard',
    )
    save = Button(
        t('Save'),
        icon='save',
        variant='primary',
        size='sm',
        on_click=Sonare.save_config_text,
        disabled=not changed or wrong is not None or stale,
        key='config-save',
    )
    status = t('Line {line}: {message}', line=wrong.line, message=wrong.message) if wrong else None
    yield from save_bar(
        *above,
        changed=changed,
        discard=discard,
        save=save,
        key='config-bar',
        status=status,
        icon='circle-alert' if wrong else None,
    )
