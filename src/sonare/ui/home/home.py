"""Home: the day, accounts, pinned scripts, recent calls and contacts."""

from __future__ import annotations

import time
from functools import partial
from typing import TYPE_CHECKING, Any

from ardor import (
    Avatar,
    Button,
    Card,
    CardAction,
    Column,
    DropdownMenu,
    Grid,
    Icon,
    Input,
    MenuItem,
    Row,
    Stat,
    Text,
    ToggleGroup,
)

from sonare.automation import views as automation
from sonare.desk import layout
from sonare.desk.panes import page_top, side_sheet
from sonare.desk.state import DeskState
from sonare.fmt import clock, measured
from sonare.i18n import t
from sonare.state import Sonare
from sonare.tools import metrics
from sonare.tools.state import PERIODS, ToolsState
from sonare.ui.home.cards import alerts_card, mode_card, quality_card
from sonare.ui.home.lists import RECENT, accounts_card, outcome, recent_card
from sonare.ui.home.stats import STATS

if TYPE_CHECKING:
    from sonare.telephony.models import CallRecord

__all__ = ('home', 'outcome')  # history.py reads outcome from here

WEEKDAYS = (
    t('Monday'),
    t('Tuesday'),
    t('Wednesday'),
    t('Thursday'),
    t('Friday'),
    t('Saturday'),
    t('Sunday'),
)
MONTHS = (
    t('January'),
    t('February'),
    t('March'),
    t('April'),
    t('May'),
    t('June'),
    t('July'),
    t('August'),
    t('September'),
    t('October'),
    t('November'),
    t('December'),
)
GOOD_MOS = 4.0
COLUMN_OPTIONS = (('2:1', '2:1'), ('3:2', '3:2'), ('1:1', '1:1'), ('single', t('Single')))
SIZE_OPTIONS = (('normal', t('Normal')), ('compact', t('Compact')), ('wide', t('Wide')))


def today(now: float) -> str:
    day = time.localtime(now)
    return t(
        '{weekday}, {month} {day}',
        weekday=WEEKDAYS[day.tm_wday],
        day=day.tm_mday,
        month=MONTHS[day.tm_mon - 1],
    )


def titles() -> dict[str, str]:
    return {
        'today': t('Today'),
        'pinned': t('Pinned scripts'),
        'recent': t('Recent'),
        'accounts': t('Accounts'),
        'contacts': t('Contacts'),
        'alerts': t('Alerts'),
        'quality': t('Quality'),
        'mode': t('Mode'),
        'rates': t('Success and quality'),
        'codes': t('Final SIP codes'),
        'mos_day': t('MOS by day'),
        'mos_account': t('MOS by account'),
        'mos_target': t('MOS by destination'),
    }


def home(s: Sonare):
    d = s.desk
    editing = 'home-editing' if d.home_editing else ''
    yield from page_top(
        t('Home'),
        *(edit_bar(s) if editing else home_actions()),
        description=t('Drag a card to move it, or its edges and corners to resize it.')
        if editing
        else '',
        subtitle='' if editing else today(s.now or time.time()),
    )
    cards = {
        'today': day_card,
        'pinned': scripts_card,
        'recent': recent_card,
        'accounts': accounts_card,
        'contacts': contacts_card,
        'alerts': alerts_card,
        'quality': quality_card,
        'mode': mode_card,
    }
    summary = metrics.summarize(metrics.in_period(s.history, s.tools.period, time.time()))
    for name, card in STATS.items():
        cards[name] = partial(card, summary=summary)
    if d.home_editing:
        yield from editable_cards(s, cards, editing)
    else:
        yield from placed_cards(s, cards)
    yield from home_options_sheet(s)


def editable_cards(s: Sonare, cards: dict[str, Any], editing: str):
    d = s.desk
    view = d.home_view
    if view.columns == 'single':
        # one column leaves no side to drag to: keep the two stored columns while editing
        grid = Grid(cols='2fr 1fr', gap=4, align='start', cls=editing, key='home-grid', narrow=1)
        with grid.on('arrange', DeskState.arrange).on('sizing', DeskState.size_card):
            for index, column in enumerate(d.home_cols):
                with Column(gap=4, key=f'home-col-{index}', cls=f'home-col home-col-{index}'):
                    for card in column:
                        yield from show_card(s, card, cards, view.size(card))
        return
    ratio = layout.COLUMN_RATIOS[view.columns]
    sides = {card: side for side, column in enumerate(d.home_cols) for card in column}
    grid = Column(gap=4, key='home-grid', cls=f'home-bands {editing}')
    with grid.on('arrange', DeskState.arrange).on('sizing', DeskState.size_card):
        for index, band in enumerate(layout.bands(d.home_cols, view)):
            if isinstance(band, str):
                yield from show_card(s, band, cards, 'wide', side=sides[band])
                continue
            with Grid(cols=ratio, gap=4, align='start', narrow=1, key=f'home-band-{index}'):
                for side, column in enumerate(band):
                    key = f'home-band-{index}-{side}'
                    with Column(gap=4, key=key, cls=f'home-col home-col-{side}'):
                        for card in column:
                            yield from show_card(s, card, cards, view.size(card))


def placed_cards(s: Sonare, cards: dict[str, Any]):
    d = s.desk
    view = d.home_view
    if view.columns == 'single':
        with Column(gap=4, key='home-grid', cls='home-bands'):
            for card in (*d.home_cols[0], *d.home_cols[1]):
                yield from show_card(s, card, cards, view.size(card))
        return
    ratio = layout.COLUMN_RATIOS[view.columns]
    with Column(gap=4, key='home-grid', cls='home-bands'):
        for index, band in enumerate(layout.bands(d.home_cols, view)):
            if isinstance(band, str):
                yield from show_card(s, band, cards, 'wide')
                continue
            with Grid(cols=ratio, gap=4, align='start', narrow=1, key=f'home-band-{index}'):
                for side, column in enumerate(band):
                    with Column(gap=4, key=f'home-band-{index}-{side}'):
                        for card in column:
                            yield from show_card(s, card, cards, view.size(card))


def show_card(s: Sonare, card: str, cards: dict[str, Any], size: str, side: int | None = None):
    height = s.desk.home_view.height(card)
    sized = {'height': f'{height}px'} if height is not None else {}
    edge = f' home-side-{side}' if side is not None else ''
    cls = f'home-card {size}{" sized" if height is not None else ""}{edge}'
    with Column(key=f'home-card-{card}', cls=cls, **sized):
        yield from cards[card](s, corner(s))


def home_actions():
    yield ToggleGroup(
        ToolsState.period, list(PERIODS.items()), required=True, size='sm',
        on_change=ToolsState.set_period, tooltip=t('Period of the statistics cards'), key='period',
    )  # fmt: skip
    yield Button(
        icon='settings-2',
        tooltip=t('View options'),
        variant='outline',
        size='sm',
        on_click=DeskState.show_home_options,
        key='home-options',
    )
    yield Button(
        icon='layout-grid',
        tooltip=t('Customize'),
        variant='outline',
        size='sm',
        on_click=DeskState.edit_home,
        key='home-customize',
    )


def home_options_sheet(s: Sonare):
    """The side panel of Home: the column ratio and each visible card's size."""
    d = s.desk
    names = titles()
    with side_sheet(
        t('View options'),
        open=d.home_options,
        on_change=DeskState.hide_home_options,
        description=t('How the Home cards show on this page.'),
        size='sm',
        key='home-view',
    ):
        yield ToggleGroup(
            d.home_view.columns,
            COLUMN_OPTIONS,
            label=t('Columns'),
            required=True,
            on_change=DeskState.set_home_columns,
            key='home-columns',
        )
        for card in (c for column in d.home_cols for c in column):
            sizes = ToggleGroup(
                d.home_view.size(card),
                SIZE_OPTIONS,
                label=names[card],
                required=True,
                key=f'home-size-{card}',
            )
            sizes.on('change', DeskState.set_home_size, card)
            yield sizes


def edit_bar(s: Sonare):
    d = s.desk
    names = titles()
    left = layout.hidden(d.home_cols)
    if left:
        yield DropdownMenu(
            t('Add'),
            trigger_icon='plus',
            items=[MenuItem(names[c], DeskState.add_card, value=c) for c in left],
            align='end',
            size='sm',
            key='home-add',
        )
    yield Button(
        icon='rotate-ccw',
        tooltip=t('Restore default'),
        variant='ghost',
        size='sm',
        on_click=DeskState.reset_home,
        key='home-reset',
    )
    yield Button(
        t('Discard'),
        variant='outline',
        size='sm',
        on_click=DeskState.discard_home,
        key='home-discard',
    )
    yield Button(
        t('Done'),
        icon='check',
        variant='primary',
        size='sm',
        on_click=DeskState.finish_home,
        key='home-done',
    )


def corner(s: Sonare):
    """A card's header corner: the usual link, or the handle and X of Customize."""

    def action(card: str, *normal):
        if not s.desk.home_editing:
            return CardAction(*normal)
        return CardAction(
            Icon('grip-vertical', cls='home-grip'),
            Button(
                icon='x',
                variant='ghost',
                size='sm',
                tooltip=t('Hide'),
                on_click=DeskState.hide_card,
                value=card,
                key=f'home-hide-{card}',
            ),
        )

    return action


def day_card(s: Sonare, action):
    calls = metrics.in_period(s.history, 'today', s.now or time.time())
    tallies = day_tallies(calls)
    mos = metrics.mean(r.mos for r in calls)
    with Card(title=t('Today'), icon='activity', key='today'):
        yield action('today')
        with Grid(cols=6, gap=2, cls='today-stats'):
            yield Stat(t('Calls'), len(calls), size='sm')
            yield Stat(t('Answered'), tallies['answered'], size='sm')
            yield Stat(
                t('Missed', ctx='plural'),
                tallies['missed'],
                size='sm',
                dot='destructive' if tallies['missed'] else None,
            )
            yield Stat(
                t('Failed'),
                tallies['failed'],
                size='sm',
                dot='destructive' if tallies['failed'] else None,
            )
            yield Stat(t('On line'), clock(sum(r.duration for r in calls)), size='sm')
            tone = None if mos is None else ('success' if mos >= GOOD_MOS else 'warning')
            yield Stat(t('Average MOS'), measured(mos, digits=2), size='sm', dot=tone)


def day_tallies(calls: tuple[CallRecord, ...]) -> dict[str, int]:
    """How many of the day's calls were answered, missed and failed."""
    return {
        'answered': sum(r.answered_at is not None for r in calls),
        'missed': sum(r.incoming and r.answered_at is None for r in calls),
        'failed': sum(not r.incoming and r.answered_at is None for r in calls),
    }


def scripts_card(s: Sonare, action):
    meta = t('{n} pinned', n=sum(sc.pinned for sc in s.automation.scripts))
    with Card(title=t('Pinned scripts'), icon='scroll-text', meta=meta, key='pinned'):
        yield action(
            'pinned',
            Button(t('Scripts'), icon='chevron-right', variant='ghost', size='sm', to='automation'),
        )
        yield from automation.pinned(s)


def contacts_card(s: Sonare, action):
    d = s.desk
    with Card(title=t('Contacts'), icon='user', key='home-contacts'):
        yield action(
            'contacts',
            Button(t('Contacts'), icon='chevron-right', variant='ghost', size='sm', to='contacts'),
        )
        yield Input(
            d.contact_search,
            placeholder=t('Search contact'),
            type='search',
            icon='search',
            key='contact-search',
        )
        needle = d.contact_search.value.strip().lower()
        people = [
            c for c in s.contacts.items if needle in f'{c.name} {" ".join(c.numbers)}'.lower()
        ]
        if not people:
            yield Text(
                t('No contacts.') if not s.contacts.items else t('Nothing with this name.'),
                size='sm',
                muted=True,
            )
        for person in people[:RECENT]:
            number = person.numbers[0] if person.numbers else ''
            yield Row(
                Avatar(name=person.name, size=8),
                Column(
                    Text(person.name, weight='medium', truncate=True),
                    Text(number or t('no number'), size='xs', muted=True, mono=True),
                    gap=0,
                    grow=True,
                ),
                Button(
                    icon='phone',
                    variant='ghost',
                    size='sm',
                    tooltip=t('Call {name}', name=person.name),
                    on_click=Sonare.dial_typed,
                    value=number,
                    disabled=not number,
                    key=f'home-call-{person.id}',
                ),
                gap=3,
                align='center',
                key=f'home-contact-{person.id}',
            )
