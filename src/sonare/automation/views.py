"""Scripts: the list, the page dialogs and the pinned cards on Home.

The editor lives in `editor_view`, the run in `runs`, the flow in `flow` (CSS: `FLOW_CSS`).
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from ardor import (
    Avatar,
    Badge,
    Button,
    Card,
    Column,
    DropdownMenu,
    Element,
    Empty,
    Grid,
    Html,
    Icon,
    Input,
    MenuItem,
    MenuSeparator,
    Row,
    Scroll,
    Tabs,
    Text,
)

from sonare.automation.catalog import summary
from sonare.automation.dialogs_view import (
    ask_dialog,
    destinations_dialog,
    new_dialog,
)
from sonare.automation.editor_view import editor
from sonare.automation.flow import FLOW_CSS
from sonare.automation.model import AUTOMATIC
from sonare.automation.running import running
from sonare.automation.state import AutomationState
from sonare.desk.panes import (
    list_top,
    page_top,
    panes,
    rail_tip,
)
from sonare.i18n import t
from sonare.literal import Item

if TYPE_CHECKING:
    from sonare.automation.model import Script
    from sonare.state import Sonare

__all__ = ['FLOW_CSS', 'automation', 'pinned']
FILTERS = [('all', t('All', ctx='masc')), ('pinned', t('Pinned')), ('auto', t('Automatic'))]
RUN_LABEL = {'running': t('running…'), 'passed': t('passed'), 'failed': t('failed')}


def automation(s: Sonare):
    a = s.automation
    draft = a.work if a.current else None
    yield from page_top(
        t('Scripts'),
        *list_actions(),
        description=t('Call scripts: run from the button or on their own, by trigger.'),
    )
    if not a.scripts:
        yield Empty(
            new_button('empty-new'),
            icon='scroll-text',
            title=t('No scripts yet'),
            description=t('Create a blank one or from a template, or import a file.'),
        )
    else:
        with panes(s, 'scripts', 'split open' if draft else 'split'):
            with (
                Card(pad=0, key='scr-table'),
                Column(gap=0, css={'height': '100%', 'min-height': '0'}),
            ):
                yield list_top(s, 'scripts')
                yield from script_list(s, a)
            if draft is None:
                yield Empty(
                    icon='scroll-text',
                    title=t('No script selected'),
                    description=t('Choose a script from the list.'),
                )
            else:
                with Card(pad=0, key='scr-card'):
                    yield from editor(s, a, draft)
    yield from dialogs(a)


def dialogs(a: AutomationState):
    if a.dialog == 'new':
        yield from new_dialog()
    elif a.dialog == 'destinations':
        yield from destinations_dialog(a)
    elif a.dialog == 'ask':
        yield from ask_dialog(a)


# ---------------------------------------------------------------- list


def asks_text(script: Script) -> str:
    return ' · '.join(i.label or i.name for i in script.inputs)


def last_text(a: AutomationState, script: Script) -> tuple[str, str]:
    run = a.last_run(script.id)
    if run is None:
        return t('never ran'), ''
    when = time.strftime('%H:%M', time.localtime(run.started_at))
    if run.status == 'running':
        return RUN_LABEL['running'], 'running'
    return f'{RUN_LABEL[run.status]} · {when}', run.status


def script_list(s: Sonare, a: AutomationState):
    yield Element(
        'div',
        Input(
            a.query,
            placeholder=t('Search script'),
            icon='search',
            type='search',
            key='scr-search',
        ),
        Tabs(value=AutomationState.filter, tabs=FILTERS, key='scr-filter'),
        classes='pane-head',
    )
    rows = [list_row(s, a, sc) for sc in a.scripts if _shown(a, sc)]
    if not rows:
        text = t('No script matches this filter.')
        yield Element('div', Text(text, size='sm', muted=True), classes='pane-head')
        return
    yield Scroll(Element('div', *rows, classes='list pane-body'))


def new_button(key: str) -> Button:
    return Button(
        t('New script'),
        icon='plus',
        variant='default',
        size='sm',
        on_click=AutomationState.open_new,
        key=key,
    )


def list_actions():
    yield Button(
        icon='upload',
        tooltip=t('Import'),
        variant='outline',
        size='sm',
        on_click=AutomationState.ask_import,
        key='scr-import',
    )
    yield Button(
        icon='shield-check',
        tooltip=t('Authorized destinations'),
        variant='outline',
        size='sm',
        on_click=AutomationState.show_dialog,
        value='destinations',
        key='scr-destinations',
    )
    yield new_button('scr-new')


def _shown(a: AutomationState, sc: Script) -> bool:
    needle = a.query.value.strip().lower()
    if a.filter == 'pinned' and not sc.pinned:
        return False
    if a.filter == 'auto' and sc.mode not in AUTOMATIC:
        return False
    return not needle or needle in f'{sc.name} {sc.description} {summary(sc.trigger)}'.lower()


def list_row(s: Sonare, a: AutomationState, sc: Script):
    asks = asks_text(sc)
    text, status = last_text(a, sc)
    current = a.current == sc.id
    parts = [summary(sc.trigger) or t('manual'), text]
    if current and a.dirty():
        parts.append(t('unsaved'))
    if sc.description:
        parts.append(sc.description)
    tip = rail_tip(s, 'scripts', sc.name)
    # the closed list shows the letters of the name, as Contacts does
    face = (
        {'media': Avatar(name=sc.name, size=7)}
        if tip
        else {'icon': 'pin' if sc.pinned else 'scroll-text'}
    )
    item = Item(
        title=sc.name,
        description=' · '.join(parts),
        **face,
        size='sm',
        variant='muted' if current else 'default',
        actions=[
            *([_active_badge(sc)] if sc.mode in AUTOMATIC else []),
            *row_actions(sc, asks, status == 'running' and running()),
        ],
        on_click=AutomationState.open,
        value=sc.id,
        key=f'scr-{sc.id}',
        **tip,
    )
    return Element('div', item, classes='row-bad') if status == 'failed' else item


def _active_badge(sc: Script):
    return Badge(
        t('active') if sc.active else t('off'), tone='secondary' if sc.active else 'outline'
    )


def row_actions(sc: Script, asks: str, live: bool):
    if live:
        yield Button(
            icon='square',
            variant='destructive',
            size='sm',
            tooltip=t('Stop'),
            on_click=AutomationState.cancel,
            key=f'scr-stop-{sc.id}',
        )
    else:
        yield Button(
            icon='play',
            variant='outline',
            size='sm',
            disabled=running(),
            tooltip=t('Run (asks {asks})', asks=asks) if asks else t('Run'),
            on_click=AutomationState.request_run,
            value=sc.id,
            key=f'scr-run-{sc.id}',
        )
    yield DropdownMenu(
        trigger_icon='ellipsis',
        tooltip=t('More'),
        size='sm',
        align='end',
        key=f'scr-menu-{sc.id}',
        items=[
            MenuItem(t('Open'), AutomationState.open, sc.id, icon='pencil'),
            MenuItem(t('Duplicate'), AutomationState.duplicate_script, sc.id, icon='files'),
            MenuItem(
                t('Remove from Home') if sc.pinned else t('Pin to Home'),
                AutomationState.toggle_pin,
                sc.id,
                icon='pin-off' if sc.pinned else 'pin',
            ),
            MenuSeparator(),
            MenuItem(
                t('Delete…'),
                AutomationState.ask_delete,
                sc.id,
                icon='trash',
                destructive=True,
            ),
        ],
    )


# ---------------------------------------------------------------- Home


def pinned(s: Sonare):
    """The cards of the pinned scripts, with the run button (asks for the inputs, if any)."""
    a = s.automation
    shown = [sc for sc in a.scripts if sc.pinned]
    if not shown:
        yield Text(t('No script pinned. Pin one on the Scripts page.'), size='sm', muted=True)
    with Grid(cols=2, gap=2):
        for sc in shown:
            text, status = last_text(a, sc)
            with Card(pad=3, key=f'pinned-{sc.id}'), Row(gap=3, align='center'):
                yield Html(t'<i class={["scr-dot", status and f"is-{status}"]}></i>')
                with Column(gap=0, grow=True):
                    yield Text(sc.name, weight='medium', truncate=True)
                    with Row(gap=1, align='center'):
                        if sc.inputs:
                            yield Icon('text-cursor-input', size=12, tooltip=asks_text(sc))
                        yield Text(text, size='xs', muted=True)
                yield Button(
                    icon='play',
                    variant='outline',
                    size='sm',
                    disabled=running(),
                    tooltip=t('Run'),
                    on_click=AutomationState.request_run,
                    value=sc.id,
                    key=f'pinned-run-{sc.id}',
                )
    if a.dialog == 'ask':
        yield from ask_dialog(a)
