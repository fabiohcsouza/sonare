"""A call's detail in History: header, metrics, buttons and tabs."""

from __future__ import annotations

import time
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

from ardor import (
    Avatar,
    Badge,
    Button,
    Column,
    DropdownMenu,
    Element,
    Grid,
    Html,
    MenuItem,
    Popover,
    Row,
    Spacer,
    Tabs,
    Text,
    navigate,
)

from sonare.contacts import bridge
from sonare.contacts import store as contact_store
from sonare.desk.state import DeskState
from sonare.diagnostics import details, export
from sonare.diagnostics import views as diag
from sonare.diagnostics.state import CLOSED, RECORD, DiagState
from sonare.fmt import clock, party
from sonare.i18n import t
from sonare.icons import HANG_UP
from sonare.runtime import rt
from sonare.settings.views import gains
from sonare.state import LEVEL_SECONDS, Sonare
from sonare.ui.history.compare import compare_view
from sonare.ui.history.notes import notes_tab
from sonare.ui.history.stats import metrics_row
from sonare.ui.history.summary import summary_text
from sonare.ui.history.text import text_tab
from sonare.ui.history.wave import wave
from sonare.ui.keys import hint
from sonare.ui.player import player_bar
from sonare.ui.views import KEYPAD, call_state

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ardor.components.content import Tone

    from sonare.journal import TextLine
    from sonare.telephony.models import CallInfo, CallRecord, Digit, RtpSample, SipMsg

TABS = [
    ('ladder', 'Ladder SIP'),
    ('sdp', 'SDP'),
    ('dialog', t('Dialog', ctx='sip')),
    ('timing', t('Timing')),
    ('rtp', t('RTP report')),
    ('notes', t('Notes')),
]
LOG = ('log', t('Log'))  # always the last
TEXT = ('text', t('Text'))  # real-time text: only with an account that offers it, or some text


@dataclass(frozen=True)
class Shown:
    """The call open on the right: one in progress, one from history, or both."""

    call: CallInfo | None
    record: CallRecord | None
    sip: Sequence[SipMsg]
    rtp: Sequence[RtpSample]
    dtmf: Sequence[Digit] = ()

    @property
    def remote(self) -> str:
        return self.call.remote if self.call else (self.record.remote if self.record else '')


def shown(s: Sonare) -> Shown | None:
    d, journal = s.diag, rt().journal
    if d.selected == CLOSED:
        return None
    if d.selected == RECORD and d.record is not None:
        return Shown(None, d.record, d.sip, d.rtp, journal.dtmf.get(d.record.ref, ()))
    call = next((c for c in s.calls if c.call_id and c.call_id == d.selected), None)
    call = call or (s.calls[0] if s.calls and not d.selected else None)
    if call is not None:
        sip, rtp = journal.sip.get(call.call_id, ()), journal.rtp.get(call.ref, ())
        return Shown(call, None, sip, rtp, journal.dtmf.get(call.ref, ()))
    record = next((r for r in s.history if r.call_id and r.call_id == d.selected), None)
    if record is not None:
        rtp = d.rtp if d.record is not None and d.record.id == record.id else ()
        sip, dtmf = journal.sip.get(record.call_id, ()), journal.dtmf.get(record.ref, ())
        return Shown(None, record, sip, rtp, dtmf)
    return None


# ---------------------------------------------------------------- header


def status(s: Sonare, x: Shown) -> tuple[str, Tone]:
    """The call badge and its color: the state, or how it ended, with the code."""
    if x.call is not None:
        return call_state(s, x.call), 'secondary'
    r = x.record
    if r is None:
        return '', 'outline'
    if r.answered_at is not None:
        return t('Ended'), 'secondary'
    if r.incoming:
        return t('Missed'), 'destructive'
    return (
        t('Failed {code}', code=r.code) if r.code is not None else t('Not completed')
    ), 'destructive'


def call_card(s: Sonare, x: Shown):
    label, tone = status(s, x)
    with Element('div', classes='chead'):
        yield Avatar(name=party(x.remote), size=10)
        with Element('div', classes='grow'), Column(gap=1):
            with Row(gap=2, align='center'):
                yield Text(party(x.remote), size='lg', weight='semibold', truncate=True)
                yield Badge(label, tone=tone)
                if x.call is not None and x.call.recording:
                    yield Badge(t('Recording', ctx='verb'), tone='outline', dot='destructive')
            yield Text(subtitle(s, x), size='xs', muted=True, truncate=True)
        yield Html(t'<span class="big-timer">{timer(s, x)}</span>', key='timer')
        if not s.diag.comparing:  # the comparison always hides the list
            yield Button(
                icon='panel-left-open' if s.desk.history_wide else 'panel-left-close',
                variant='ghost',
                size='sm',
                tooltip=t('Show the list') if s.desk.history_wide else t('Hide the list'),
                on_click=DeskState.toggle_history_list,
                cls='list-toggle',
                key='history-list-toggle',
            )
        yield Button(
            icon='x',
            variant='ghost',
            size='sm',
            tooltip=t('Close'),
            on_click=DiagState.close,
            key='close-call',
        )
    yield metrics_row(x)
    if x.call is not None and x.call.answered_at is not None:
        yield levels(s, x.call, x.rtp[-1].codec if x.rtp else '')
    if x.record is not None and x.record.recording:
        yield player_bar(x.record.recording)
    yield Element('div', *buttons(s, x), classes='actions', key='call-actions')
    if x.call is not None and s.desk.keypad:
        yield Grid(
            *(
                Button(
                    digit,
                    variant='outline',
                    on_click=Sonare.press,
                    value=digit,
                    key=f'dtmf-{digit}',
                )
                for digit in KEYPAD
            ),
            cols=6,
            gap=2,
            key='dtmf-pad',
        )


def levels(s: Sonare, call: CallInfo, codec: str) -> Row:
    """The sound of both sides."""
    seen = [x for x in s.levels if x.ref == call.ref]
    return Row(wave(seen, codec, held=call.held, tick=LEVEL_SECONDS))


def volume(s: Sonare) -> Popover:
    """The volume applies to the call at once."""
    return Popover(
        Element('div', *gains(s), classes='gains'),
        trigger_icon='volume-2',
        tooltip=t('Volume'),
        align='end',
        key='call-volume',
    )


def subtitle(s: Sonare, x: Shown) -> str:
    if x.call is not None:
        way = t('Received on') if x.call.incoming else t('Going out through')
        return f'{way} {s.label_of(x.call.account_id)} · Call-ID {x.call.call_id or "—"}'
    r = x.record
    if r is None:
        return ''
    way = t('Received on') if r.incoming else t('Made by')
    when = time.strftime('%d/%m/%Y %H:%M:%S', time.localtime(r.started_at))
    return f'{way} {r.account_label} · {when} · Call-ID {r.call_id or "—"}'


def timer(s: Sonare, x: Shown) -> str:
    if x.call is not None:
        return clock(s.now - x.call.answered_at) if x.call.answered_at is not None else '00:00'
    return clock(x.record.duration) if x.record is not None else '00:00'


# ---------------------------------------------------------------- buttons


def buttons(s: Sonare, x: Shown):
    call, r = x.call, x.record
    menu = DropdownMenu(
        trigger_icon='ellipsis',
        tooltip=t('More'),
        key=f'more-{call.ref if call else (r.id if r else 0)}',
        items=list(more_items(s, x)),
    )
    if call is None:  # ended call: only what works
        yield menu
        yield Spacer()
        if r is not None:
            yield from ended_buttons(s, x, r)
        return
    # one row that never wraps: the controls, the volume, "…" and, at the end, Hang up
    live = [*live_buttons(s, call), volume(s), menu]
    yield Element('div', *live, Spacer(), *call_end_buttons(call), classes='actions live grow')


def toggle(label: str, icon: str, on: bool, **props) -> Button:
    """A call control: on is a neutral fill, another icon and the tooltip says what a click does."""
    cls = 'is-on' if on else ''
    variant = 'secondary' if on else 'outline'
    return Button(icon=icon, tooltip=label, variant=variant, cls=cls, **props)


def with_key(label: str, name: str) -> str:
    return f'{label} ({hint(name)})'


def live_buttons(s: Sonare, call: CallInfo):
    ref = call.ref
    live = call.answered_at is not None
    yield toggle(
        with_key(t('Unmute') if call.muted else t('Mute'), 'mute'),
        'mic-off' if call.muted else 'mic',
        call.muted,
        on_click=Sonare.toggle_mute,
        value=ref,
        disabled=not live,
        key=f'mute-{ref}',
    )
    yield toggle(
        with_key(t('Resume') if call.held else t('Hold'), 'hold'),
        'play' if call.held else 'pause',
        call.held,
        on_click=Sonare.toggle_hold,
        value=ref,
        disabled=not live,
        key=f'hold-{ref}',
    )
    keypad = live and s.desk.keypad
    yield toggle(
        t('Hide the keypad') if keypad else t('Keypad'),
        'keyboard-off' if keypad else 'grip',
        keypad,
        on_click=DeskState.toggle_keypad,
        disabled=not live,
        key='keypad',
    )
    yield Button(
        icon='arrow-left-right',
        tooltip=with_key(t('Transfer'), 'transfer'),
        variant='outline',
        on_click=Sonare.ask_transfer,
        value=ref,
        disabled=not live,
        key=f'transfer-{ref}',
    )
    if live:
        yield toggle(
            t('Stop recording') if call.recording else t('Record'),
            'circle-stop' if call.recording else 'circle-dot',
            bool(call.recording),
            on_click=Sonare.toggle_record,
            value=ref,
            key=f'record-{ref}',
        )
        label = t('Stop audio') if call.playing else t('Play audio')
        what = Path(call.playing).name if call.playing else t('Sends a WAV to the other side')
        yield toggle(
            f'{label}: {what}',
            'square' if call.playing else 'music',
            bool(call.playing),
            on_click=Sonare.toggle_play,
            value=ref,
            key=f'play-{ref}',
        )


def ended_buttons(s: Sonare, x: Shown, r: CallRecord):
    yield Button(
        icon='columns-2',
        tooltip=t('Compare'),
        variant='secondary' if s.diag.comparing else 'outline',
        on_click=DiagState.toggle_compare,
        key='compare-toggle',
    )
    yield DropdownMenu(
        trigger_icon='download',
        tooltip=t('Export'),
        cls='with-arrow',
        key='export',
        items=list(export_items(s, x, r)),
    )
    yield Button(
        icon='phone',
        tooltip=t('Call again'),
        variant='primary',
        on_click=Sonare.dial_typed,
        value=r.remote,
        key=f'redial-{r.id}',
    )


def export_items(s: Sonare, x: Shown, r: CallRecord):
    quiet = not x.sip
    yield MenuItem(
        t('Export all in a .zip'),
        DiagState.export_package,
        value=summary_text(s, x),
        icon='package',
    )
    yield MenuItem(
        t('Export as PCAP (SIP only)'), DiagState.export_pcap, icon='network', disabled=quiet
    )
    if r.ref in rt().engine.captures:
        yield MenuItem(
            t('Export as PCAP (with audio)'), DiagState.export_capture, icon='audio-lines'
        )
    yield MenuItem(
        t('Export the ladder'), DiagState.export_ladder, icon='file-text', disabled=quiet
    )
    yield MenuItem(
        t('Export the SIP messages'), DiagState.export_sip, icon='file-code', disabled=quiet
    )
    yield MenuItem(
        t('Export as a SIPp scenario'), DiagState.export_sipp, icon='repeat', disabled=quiet
    )
    yield MenuItem(t('Export the report'), DiagState.export_report, icon='file-json')


def call_end_buttons(call: CallInfo):
    ref = call.ref
    if call.ringing:
        yield Button(
            icon='phone',
            tooltip=with_key(t('Answer'), 'answer'),
            variant='primary',
            on_click=Sonare.answer,
            value=ref,
            key=f'card-answer-{ref}',
        )
    yield Button(
        icon=HANG_UP,
        tooltip=with_key(t('Hang up'), 'hangup'),
        variant='destructive',
        on_click=Sonare.reject if call.ringing else Sonare.hangup,
        value=ref,
        key=f'hangup-{ref}',
    )


def contact_of(s: Sonare, number: str) -> None:
    """Opens the contact that owns the number, or the form of a new one already filled in."""
    owner = contact_store.owner_of((number,), s.contacts.items)
    navigate('contacts')
    if owner is not None:
        bridge.open_contact(s, owner.id)
    else:
        s.contacts.new_with(number)


def more_items(s: Sonare, x: Shown):
    """The "…": copy, contact and message; then the live call's or the ended call's."""
    owner = contact_store.owner_of((x.remote,), s.contacts.items)
    call_id = x.call.call_id if x.call else (x.record.call_id if x.record else '')
    yield MenuItem(t('Copy the number'), DiagState.copy_text, value=party(x.remote), icon='copy')
    yield MenuItem(
        t('Copy the Call-ID'), DiagState.copy_text, value=call_id, icon='copy', disabled=not call_id
    )
    yield MenuItem(
        t('Copy summary'),
        DiagState.copy_text,
        value=summary_text(s, x),
        icon='clipboard-list',
    )
    label = t('Open the contact') if owner else t('Save as contact')
    yield MenuItem(label, contact_of, value=x.remote, icon='user-plus')
    yield MenuItem(t('Send a message'), bridge.chat_with, value=x.remote, icon='message-square')
    if x.call is not None:
        yield from call_items(s, x.call)
        return
    if x.record is not None:
        yield MenuItem(
            t('Remove from history'),
            Sonare.delete_call,
            value=x.record.id,
            icon='x',
            destructive=True,
        )


def call_items(s: Sonare, call: CallInfo):
    answered = [c for c in s.calls if c.answered_at is not None]
    if len(answered) == 2 and call.answered_at is not None:
        yield MenuItem(
            t('Attended transfer'),
            Sonare.attended_transfer,
            value=call.ref,
            icon='phone-forwarded',
        )
    if len(answered) > 1 and s.conference:
        yield MenuItem(t('Split the conference'), Sonare.split_calls, icon='split')
    elif len(answered) > 1:
        yield MenuItem(t('Conference'), Sonare.merge_calls, icon='merge')


# ---------------------------------------------------------------- tabs


def parties(s: Sonare, x: Shown) -> tuple[tuple[str, str], tuple[str, str]]:
    """Both sides of the ladder: name and address."""
    account = x.call.account_id if x.call else (x.record.account_id if x.record else '')
    name = x.record.account_label if x.record else s.label_of(account)
    return (name, export.local_address(x.sip)), (party(x.remote), '')


def text_of(x: Shown) -> Sequence[TextLine]:
    owner = x.call or x.record
    return rt().journal.texts.get(owner.ref, ()) if owner else ()


def has_text(s: Sonare, x: Shown) -> bool:
    call = x.call
    offers = call is not None and any(
        v.account.id == call.account_id and v.account.rtt for v in s.accounts
    )
    return offers or bool(text_of(x))


def detail(s: Sonare, x: Shown):
    d = s.diag
    if d.comparing and x.record is not None:
        yield from compare_view(s, x.record, x.sip, x.rtp)
        return
    with Element('div', classes='trace-tabs'):
        tabs = [*TABS, TEXT, LOG] if has_text(s, x) else [*TABS, LOG]
        yield Tabs(value=DiagState.tab, tabs=tabs, key='trace-tab')
        if d.tab == 'ladder':
            yield Html(
                t'<span class="legend"><span><i class="lg"></i>SIP</span>'
                t'<span><i class="lg lg-rtp"></i>RTP</span>'
                t'<span><i class="lg lg-dtmf"></i>DTMF</span></span>'
            )
    yield from tab_body(s, x)


def tab_body(s: Sonare, x: Shown):
    d = s.diag
    chosen = d.message if 0 <= d.message < len(x.sip) else len(x.sip) - 1
    if d.tab == 'notes':
        yield from notes_tab(s, x.record)
    elif d.tab == 'text' and has_text(s, x):
        yield from text_tab(s, x.call, text_of(x))
    elif d.tab not in {'ladder', 'text'}:
        side = details.Side(x.sip, parties(s, x), partial(diag.rtp, x.rtp), x.record)
        yield from details.tab_view(d.tab, side, chosen)
    elif not x.sip:
        yield Text(t('No SIP messages for this call.'), size='sm', muted=True)
    else:
        lines = diag.trace_lines(x.sip, x.rtp, x.dtmf, ended=x.record is not None)
        yield from diag.trace_view(s, chosen, lines, x.sip, parties(s, x))
