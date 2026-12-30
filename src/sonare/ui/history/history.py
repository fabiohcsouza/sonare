"""History: the list on the left and, on the right, the chosen call (in progress or ended)."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from ardor import (
    Avatar,
    Badge,
    Button,
    Card,
    DatePicker,
    Element,
    Empty,
    Input,
    Popover,
    Row,
    Scroll,
    Select,
    Spacer,
    Tabs,
    Text,
    toast,
)

from sonare.contacts.store import name_of, number_key
from sonare.desk.panes import (
    list_top,
    page_top,
    panes,
    rail_tip,
)
from sonare.desk.state import DeskState
from sonare.diagnostics.state import DiagState
from sonare.fmt import clock, num, party
from sonare.i18n import t
from sonare.literal import Item
from sonare.runtime import rt
from sonare.state import Sonare
from sonare.ui.history.clear import clear_dialog
from sonare.ui.history.detail import Shown, call_card, detail, shown
from sonare.ui.history.filter import RANGES, matching
from sonare.ui.history.notes import tags_of
from sonare.ui.home.home import outcome
from sonare.ui.views import call_state

if TYPE_CHECKING:
    from sonare.telephony.models import CallInfo, CallRecord

FILTERS = [
    ('all', t('All')),
    ('missed', t('Missed', ctx='plural')),
    ('failed', t('Failures')),
    ('scripts', t('Scripts')),
]
MAX_TAG_BADGES = 3
WAYS = [('all', t('Both')), ('in', t('Received', ctx='plural')), ('out', t('Made'))]


def history(s: Sonare):
    current = shown(s)
    yield clear_dialog(s)
    yield from page_top(
        t('History'), description=t('Calls made and received, with the SIP exchange and quality.')
    )
    # two calls side by side need the room of the list, which is of no use there
    comparing = s.diag.comparing and current is not None and current.record is not None
    wide = ' compare' if comparing else ''
    with panes(s, 'history', f'split open{wide}' if current else 'split'):
        yield Card(
            list_top(s, 'history'),
            Element('div', *filters(s), classes='pane-head'),
            *rows(s, current),
            pad=0,
            gap=0,
            key='history-list',
        )
        if current is None:
            yield Empty(
                icon='phone',
                title=t('No call selected'),
                description=t('Choose a call from the list, or call from the phone in the corner.'),
            )
        else:
            with Card(key='call-card'):
                yield from call_card(s, current)
                yield from detail(s, current)


# ---------------------------------------------------------------- list


def filters(s: Sonare):
    d = s.desk
    used = sum(v != 'all' for v in (d.history_account, d.history_range, d.history_way))
    yield Row(
        Input(
            d.history_search,
            placeholder=t('Number, note or tag'),
            type='search',
            icon='search',
            clearable=True,
            key='search',
            grow=True,
        ),
        Popover(
            Element('div', *more_filters(s, used), classes='history-filters'),
            trigger_text=t('Filters · {n}', n=used) if used else t('Filters'),
            trigger_icon='list-filter',
            variant='secondary' if used else 'outline',
            align='end',
            key='history-more',
        ),
        gap=2,
        align='center',
    )
    yield Tabs(value=DeskState.history_filter, tabs=FILTERS, key='history-filter')


def more_filters(s: Sonare, used: int):
    """What the Filters button opens: account, direction and period."""
    accounts = [
        ('all', t('All accounts')),
        *((v.account.id, v.account.label) for v in s.accounts),
    ]
    yield Select(DeskState.history_account, accounts, label=t('Account'), key='history-account')
    yield Select(DeskState.history_way, WAYS, label=t('Direction'), key='history-way')
    yield Select(DeskState.history_range, RANGES, label=t('Period'), key='history-range')
    if s.desk.history_range == 'custom':
        yield DatePicker(
            DeskState.history_dates,
            mode='range',
            placeholder=t('Pick the period'),
            key='history-dates',
        )
    yield Button(
        icon='x',
        tooltip=t('Clear filters'),
        variant='ghost',
        size='sm',
        on_click=DeskState.reset_filters,
        disabled=not used,
        key='history-reset',
    )


def refresh(s: Sonare) -> None:
    s.history = rt().store.calls()
    toast(t('History refreshed'))


def count(n: int) -> str:
    return t('1 call') if n == 1 else t('{n} calls', n=n)


def rows(s: Sonare, current: Shown | None):
    records = matching(s)
    active = current.call if current is not None else None
    live = [live_row(s, call, call is active) for call in s.calls]
    yield from list_bar(s, len(live) + len(records), records)
    chosen = current.record.id if current is not None and current.record is not None else None
    ended = [record_row(s, r, r.id == chosen) for r in drawn(s, records, chosen)]
    if not live and not ended:
        text = t('No calls yet.') if not s.history else t('Nothing matches this filter.')
        yield Element('div', Text(text, size='sm', muted=True), classes='pane-head')
        return
    yield Scroll(
        Element('div', *live, *ended, classes='list pane-body'),
        on_scroll=DeskState.history_scrolled,
    )


def list_bar(s: Sonare, total: int, records: list[CallRecord]):
    """Above the list: how many calls are listed, then refresh, import, export and clear."""
    yield Element(
        'div',
        Text(count(total), size='xs', muted=True),
        Spacer(),
        Button(
            icon='refresh-cw',
            variant='ghost',
            size='sm',
            tooltip=t('Refresh'),
            on_click=refresh,
            key='refresh-history',
        ),
        Button(
            icon='upload',
            variant='ghost',
            size='sm',
            tooltip=t('Import calls'),
            on_click=Sonare.open_transfer,
            value='history:import',
            key='import-history',
        ),
        Button(
            icon='download',
            variant='ghost',
            size='sm',
            tooltip=t('Export these calls'),
            on_click=Sonare.open_transfer,
            value='history:export',
            disabled=not records,
            key='export-history',
        ),
        Button(
            icon='trash-2',
            variant='ghost',
            size='sm',
            tooltip=t('Clear the history'),
            on_click=DeskState.ask_clear,
            disabled=not s.history,
            key='clear-history',
        ),
        classes='pane-bar',
    )


def drawn(s: Sonare, records: list[CallRecord], chosen: int | None) -> list[CallRecord]:
    """The ended calls in the list: from the open one (so it shows, even when old), and a few more
    after it, so the end of the list can still add more."""
    last = next((n for n, r in enumerate(records, 1) if r.id == chosen), 0)
    return records[: last + s.desk.history_rows]


def dotted(*parts: str) -> str:
    """Joins with ' · ' only what has text: a deleted account leaves no stray dot."""
    return ' · '.join(p for p in parts if p.strip())


def _face(s: Sonare, peer: str, icon: str, extra: str = '') -> dict[str, Any]:
    """A row's picture. In the closed list, someone in the contacts shows as in Contacts."""
    name = name_of(number_key(peer), s.contacts.items)
    tip = rail_tip(s, 'history', dotted(name or party(peer), extra))
    if tip and name:
        return {'media': Avatar(name=name, size=7), **tip}
    return {'icon': icon, **tip}


def live_row(s: Sonare, call: CallInfo, active: bool):
    state = call_state(s, call)
    time_ = clock(s.now - call.answered_at) if call.answered_at is not None else ''
    return Item(
        title=party(call.remote),
        description=dotted(s.label_of(call.account_id), time_),
        size='sm',
        variant='muted' if active else 'default',
        actions=[Badge(state)],
        on_click=DiagState.choose,
        value=call.call_id,
        key=f'live-{call.ref}',
        **_face(s, call.remote, 'phone-incoming' if call.incoming else 'phone-outgoing'),
    )


def record_row(s: Sonare, r: CallRecord, active: bool):
    icon, result, bad = outcome(r)
    when = time.strftime('%d/%m %H:%M', time.localtime(r.started_at))
    extra = f' · MOS {num(r.mos)}' if r.mos is not None else ''
    actions: list[Any] = []
    if r.script:
        actions.append(Badge(t('script'), tone='outline'))
    actions.append(Text(when, size='xs', muted=True, mono=True))
    item = Item(
        title=party(r.remote),
        description=dotted(r.account_label, f'{result}{extra}'),
        size='sm',
        variant='muted' if active else 'default',
        actions=actions,
        on_click=DiagState.open_record,
        value=r.id,
        key=f'record-{r.id}',
        **_face(s, r.remote, icon, when),
    )
    marks = badges(r)
    if not marks and not bad:
        return item
    below = [Element('div', *marks, classes='row-tags').on('click', DiagState.open_record, r.id)]
    return Element('div', item, *(below if marks else []), classes='row-bad' if bad else None)


def badges(r: CallRecord) -> list[Badge | Text]:
    """The tags (the first ones; the rest becomes "+n") under the row."""
    tags = tags_of(r)
    found: list[Badge | Text] = [Badge(tag, tone='outline') for tag in tags[:MAX_TAG_BADGES]]
    if len(tags) > MAX_TAG_BADGES:
        found.append(Text(f'+{len(tags) - MAX_TAG_BADGES}', size='xs', muted=True))
    return found
