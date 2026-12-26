"""The tabs beside the ladder, for a call in History and for a trace in Tools: SDP, Dialog, Timing
and Log; and two of them side by side, in Compare."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from ardor import Card, Column, DescriptionList, Element, Empty, Html, Log, Tabs, Text

from sonare.diagnostics import compare, dialog, export, negotiation, timing
from sonare.diagnostics import views as diag
from sonare.diagnostics.findings import findings
from sonare.diagnostics.state import DiagState
from sonare.diagnostics.trace import timed
from sonare.fmt import measured, secs
from sonare.i18n import t
from sonare.literal import Alert

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from ardor import Node

    from sonare.diagnostics.compare import Row
    from sonare.diagnostics.streams import Stream
    from sonare.state import Sonare
    from sonare.telephony.models import CallRecord, SipMsg

    type Sides = tuple[tuple[str, str], tuple[str, str]]  # name and address of each

TABS = [
    ('ladder', 'Ladder SIP'),
    ('sdp', 'SDP'),
    ('dialog', t('Dialog', ctx='sip')),
    ('timing', t('Timing')),
    ('rtp', 'RTP'),
    ('log', t('Log')),
]
SHORT_S = 1.0  # below it a time reads better in ms


class Side(NamedTuple):
    """A call or a trace, as the tabs read it."""

    messages: Sequence[SipMsg]
    parties: Sides
    audio: Callable[[], Iterator[Node]]  # draws its RTP: samples of a call, streams of a file
    record: CallRecord | None = None


def tab_view(tab: str, side: Side, chosen: int, prefix: str = ''):
    """Any tab but the ladder. `prefix` keeps two on one screen apart."""
    if tab == 'sdp':
        yield from sdp_tab(side.messages, prefix)
    elif tab == 'dialog':
        (here, _), (there, _) = side.parties
        yield from dialog_tab(side.messages, chosen, (here, there), prefix)
    elif tab == 'timing':
        yield from timing_tab(side.messages, side.record, prefix)
    elif tab == 'rtp':
        with Element('div', classes='rtp-pane', key=f'{prefix}rtp'):
            yield from side.audio()
    else:
        yield from log_tab(side.messages, side.record, prefix)


def took(seconds: float) -> str:
    return measured(1000 * seconds, ' ms', 0) if abs(seconds) < SHORT_S else secs(seconds)


def sdp_tab(messages: Sequence[SipMsg], prefix: str = ''):
    """Each offer beside its answer."""
    found = negotiation.exchanges(messages)
    if not found:
        yield Empty(icon='file-text', title=t('No SDP in this call'))
        return
    for n, x in enumerate(found):
        way = t('Sent offer') if x.offer.outgoing else t('Received offer')
        when = export.stamp(x.offer.at) if timed(x.offer.at) else ''
        caption = ' · '.join(part for part in (when, x.offer.label, way) if part)
        answer = x.answer.label if x.answer else t('no answer')
        yield Text(caption, size='sm', muted=True)
        yield compare.table(
            negotiation.rows(x),
            t('Offer', ctx='sdp'),
            f'{t("Answer", ctx="sdp")} ({answer})',
            f'{prefix}sdp-{n}',
            marked=x.answer is not None,
        )


def dialog_tab(messages: Sequence[SipMsg], chosen: int, names: tuple[str, str], prefix: str = ''):
    """Who each side is: program, addresses, tags and what it supports."""
    if not messages:
        yield Empty(icon='users', title=t('No SIP messages for this call.'))
        return
    m = messages[chosen]
    yield Text(f'Call-ID {m.call_id or "—"} · {m.transport}', size='sm', muted=True)
    found = dialog.rows(dialog.of(messages, m.call_id))
    yield compare.table(found, *names, f'{prefix}dialog-rows', marked=False)


def timing_tab(messages: Sequence[SipMsg], record: CallRecord | None = None, prefix: str = ''):
    """How long each step took, and each request with its answers."""
    found = timing.transactions(messages)
    if not found:
        yield Empty(icon='timer', title=t('No SIP requests to time'))
        return
    clocked = timed(messages[0].at)
    steps = timing.steps(messages, record) if clocked else []
    if steps:
        with Card(pad=3, title=t('Steps of the call'), key=f'{prefix}timing-steps'):
            yield DescriptionList(
                [(name, t('never came') if s is None else took(s)) for name, s in steps]
            )

    def answer(m: SipMsg | None, request: SipMsg) -> str:
        if m is None:
            return t('no answer')
        return f'{m.label} · {took(m.at - request.at)}' if clocked else m.label

    def asked(m: SipMsg) -> str:
        return f'{m.method} · CSeq {m.cseq.partition(" ")[0]}'

    rows = [
        t'<tr class={x.final is None and "is-different"}>'
        t'<td>{export.stamp(x.request.at) if clocked else "—"}</td>'
        t'<td>{"→" if x.request.outgoing else "←"} {asked(x.request)}</td>'
        t'<td>{answer(x.first, x.request)}</td><td>{answer(x.final, x.request)}</td>'
        t'<td class="num">{x.repeats}</td></tr>'
        for x in found
    ]
    heads = (t('Time'), t('Request'), t('First answer'), t('Final answer'), t('Sent again'))
    yield _table(heads, rows, 4, f'{prefix}timing-rows')


def streams_tab(found: Sequence[Stream]):
    """The RTP of a capture file, one row per direction."""
    if not found:
        yield Empty(
            icon='audio-lines',
            title=t('No RTP here'),
            description=t('Open a .pcap that has the audio of the call.'),
        )
        return
    rows = [
        t'<tr><td>{x.source} → {x.target}</td><td>{x.codec}</td><td class="num">{x.packets}</td>'
        t'<td class="num">{x.lost} ({measured(x.loss_pct, " %")})</td>'
        t'<td class="num">{measured(x.jitter_ms, " ms")}</td>'
        t'<td class="num">{measured(x.gap_ms, " ms", 0)}</td>'
        t'<td class="num">{secs(x.seconds)}</td></tr>'
        for x in found
    ]
    heads = (
        t('From and to'), 'Codec', t('Packets'), t('Lost'), 'Jitter', t('Longest gap'),
        t('Duration'),
    )  # fmt: skip
    yield _table(heads, rows, 2, 'rtp-streams')


def _table(heads: Sequence[str], rows: Sequence[object], words: int, key: str) -> Html:
    """The first `words` columns are text; the others are numbers, on the right."""
    cells = [t'<th class={n >= words and "num"}>{h}</th>' for n, h in enumerate(heads)]
    return Html(
        t'<div class="wide-table"><table class="scr-table"><thead><tr>{cells}</tr></thead>'
        t'<tbody>{rows}</tbody></table></div>',
        key=key,
    )


def log_tab(messages: Sequence[SipMsg], record: CallRecord | None = None, prefix: str = ''):
    if not messages:
        yield Empty(icon='scroll-text', title=t('No events for this call'))
        return
    # a message on its own is not a call without an answer
    for n, found in enumerate(findings(messages, record) if len(messages) > 1 else ()):
        yield Alert(found.text, tone=found.tone, key=f'{prefix}finding-{n}')
    repeated = export.retransmissions(messages)
    lines = [
        f'{export.stamp(m.at) + " " if timed(m.at) else ""}{"→" if m.outgoing else "←"} '
        f'{m.peer:<21} {m.label}'
        f'{" (SDP)" if m.has_sdp else ""}{" (retransmission)" if i in repeated else ""}'
        for i, m in enumerate(messages)
    ]
    yield Log(
        lines, follow=False, height='max(16rem, calc(100vh - 26rem))', key=f'{prefix}call-log'
    )


# ---------------------------------------------------------------- compare


def side_by_side(
    s: Sonare,
    rows: Sequence[Row],
    heads: tuple[str, str],
    here: Side,
    there: Side,
    missing: str = '',
):
    """What differs, then the same tab of each side. A side without SIP marks nothing and shows
    `missing`; without `rows` there is no table yet."""
    with Column(gap=3, key='compare'):
        if rows:
            marked = bool(here.messages and there.messages)
            yield compare.table(rows, *heads, 'compare-rows', marked=marked)
        yield Tabs(value=DiagState.compare_tab, tabs=TABS, key='compare-tab')
        with Element('div', classes='two-sides'):
            yield from compared(s, 'here-', here, missing)
            yield from compared(s, 'there-', there, missing)


def compared(s: Sonare, prefix: str, side: Side, missing: str):
    """One side of a comparison: the ladder with its chosen message below, or another tab."""
    d, messages = s.diag, side.messages
    ladder = d.compare_tab == 'ladder'
    if not messages and (missing or ladder):
        with Element('div', classes='trace-pane', key=f'{prefix}pane'):
            title = missing or t('No SIP messages for this call.')
            yield Empty(icon='activity', title=title)
        return
    first = prefix == 'here-'
    index = d.message if first else d.other_message
    chosen = index if 0 <= index < len(messages) else 0
    if not ladder:
        with Element('div', classes='side-tab', key=f'{prefix}{d.compare_tab}'):
            yield from tab_view(d.compare_tab, side, chosen, prefix)
        return
    lines = diag.trace_lines(messages, ended=True)
    select = DiagState.select_message if first else DiagState.select_other_message
    with Element('div', classes='trace-grid stacked', key=f'{prefix}side'):
        with Element('div', classes='trace-pane', key=f'{prefix}pane'):
            yield diag.ladder(chosen, lines, messages, side.parties, prefix, on_select=select)
        yield from diag.message_detail(s, messages[chosen], chosen, prefix)
