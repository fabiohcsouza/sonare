"""The pieces of a call's diagnostics: the signaling ladder and the RTP report.

History uses them both for the call in progress and the ended one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ardor import (
    Alert,
    Badge,
    Button,
    Card,
    Column,
    DescriptionList,
    Element,
    Empty,
    Html,
    LineChart,
    Row,
    Spacer,
    Tabs,
    Text,
)
from simple_phone import redact

from sonare.desk.panes import info, panes
from sonare.diagnostics import check, export, highlight, media, rules_view, size
from sonare.diagnostics.state import DiagState
from sonare.diagnostics.trace import timed
from sonare.fmt import measured
from sonare.i18n import t
from sonare.paths import ASSETS
from sonare.tools import isup
from sonare.tools.body import parts
from sonare.tools.inspectors import check_message
from sonare.tools.sip import valid_header_name

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Sequence
    from string.templatelib import Template

    from sonare.state import Sonare
    from sonare.telephony.models import Digit, RtpSample, SipMsg

LADDER_CSS = (ASSETS / 'css' / 'ladder.css').read_text(encoding='utf-8')
CHART_POINTS = 120
TRACE_STACK_BELOW = '60rem'  # side by side only when each pane has the width for what it shows
METHODS = {'rfc4733': 'RFC 4733', 'info': 'SIP INFO', 'inband': 'in-band'}
LEVELS = {'all': (), 'warning': ('warning', 'error'), 'error': ('error',)}


def tone_of(message: SipMsg) -> str:
    """The arrow color: request, provisional, ringing, success or failure."""
    if message.code is None:
        return 'request'
    if message.code in (180, 183):
        return 'ringing'
    return {1: 'info', 2: 'success', 3: 'warning'}.get(message.code // 100, 'destructive')


@dataclass(frozen=True)
class Line:
    """A ladder row: a SIP message (with `index`), the RTP or a DTMF."""

    at: float
    label: str
    outgoing: bool
    kind: str  # sip, rtp or dtmf
    tone: str
    index: int | None = None
    here: str = ''  # where each side wants the audio, from the SDP
    there: str = ''
    codecs: str = ''


def digit_label(x: Digit) -> str:
    lasted = '' if x.duration_ms is None else f' · {x.duration_ms} ms'
    return f'DTMF {x.digit} · {METHODS.get(x.method, x.method)}{lasted}'


def media_address(messages: Sequence[SipMsg], when: float, *, outgoing: bool) -> str:
    flow = media.at(messages, when, outgoing=outgoing)
    return flow.address if flow else ''


def message_line(m: SipMsg, index: int) -> Line:
    flow = media.of(m) or media.Flow()
    here, there = (flow.address, '') if m.outgoing else ('', flow.address)
    label = m.label + export.carried(m)
    return Line(m.at, label, m.outgoing, 'sip', tone_of(m), index, here, there, flow.text)


def media_row(line: Line) -> list[Template]:
    """Under the arrow, between the lanes: where the audio goes and the codecs."""
    way = '→ ' if line.outgoing else '← '
    there = way + line.there if line.here and line.there else line.there
    texts = [t'<span>{x}</span>' for x in (line.here, there, line.codecs) if x]
    if not texts:
        return []
    tip = t('Media address and codecs, from the SDP')
    return [t'<div class="ladder-media" title={tip}>{texts}</div>']


def trace_lines(
    messages: Sequence[SipMsg],
    samples: Sequence[RtpSample] = (),
    digits: Sequence[Digit] = (),
    *,
    ended: bool = False,
) -> list[Line]:
    """The call trace in time order: SIP, the RTP (start and end) and the DTMFs, whatever exists."""
    lines = [message_line(m, i) for i, m in enumerate(messages)]
    flowing = (
        (t('RTP sent'), True, next((x for x in samples if x.tx_packets), None)),
        (t('RTP received'), False, next((x for x in samples if x.rx_packets), None)),
    )
    lines += [
        Line(
            x.at,
            f'{label} · {x.codec}',
            out,
            'rtp',
            'rtp',
            here=media_address(messages, x.at, outgoing=True),
            there=media_address(messages, x.at, outgoing=False),
        )
        for label, out, x in flowing
        if x
    ]
    if ended and len(samples) > 1:
        lines.append(Line(samples[-1].at, t('RTP end'), False, 'rtp', 'rtp'))
    lines += [Line(x.at, digit_label(x), x.sent, 'dtmf', 'dtmf') for x in digits]
    return sorted(lines, key=lambda line: line.at)


def ladder(
    selected: int,
    lines: Sequence[Line],
    messages: Sequence[SipMsg],
    parties: tuple[tuple[str, str], tuple[str, str]],
    prefix: str = '',  # a second ladder on the same screen needs its own keys
    warned: Collection[int] = (),  # the messages the check found something wrong in
    on_select: Callable[[DiagState, int], None] = DiagState.select_message,
):
    # two lanes, as in a softphone: this side and the other (first pair; the rest go in the label)
    peers = list(dict.fromkeys(m.peer for m in messages))
    center = ['25%', '75%']
    ends = list(parties)
    ends[1] = (ends[1][0], ends[1][1] or peers[0] + (f' +{len(peers) - 1}' if peers[1:] else ''))
    over = ', '.join(dict.fromkeys(m.transport.upper() for m in messages if m.transport))
    ends = [(name, ' · '.join(x for x in (addr, over) if x)) for name, addr in ends]
    marks = [t'<i class="ladder-line" style={ {"left": c} }></i>' for c in center]
    heads = [
        t'<span class="ladder-who" style={ {"left": c} }><b>{name}</b><small>{addr}</small></span>'
        for c, (name, addr) in zip(center, ends, strict=True)
    ]
    with Column(gap=0, key=f'{prefix}ladder'):
        yield Html(
            t'<div class="trace-head ladder-head"><span></span>'
            t'<div class="ladder-lanes">{heads}</div></div>'
        )
        repeated = export.retransmissions(messages)
        for n, line in enumerate(lines):
            m = messages[line.index] if line.index is not None else None
            classes = [
                'ladder-row',
                line.index is not None and line.index == selected and 'is-selected',
                line.index in repeated and 'is-repeat',
                line.index is None and 'is-info',
                bool(line.here or line.there or line.codecs) and 'has-media',
            ]
            # the first row shows the time; the others, the interval since the previous one
            when = ''
            if timed(line.at):
                since = line.at - lines[n - 1].at
                when = f'+{measured(since, digits=3)}' if n else export.stamp(line.at)
            arrow = ['ladder-arrow', 'is-out' if line.outgoing else 'is-in', f'tone-{line.tone}']
            arrow.append(f'kind-{line.kind}')
            notes = ' · '.join(
                x
                for x in (
                    t('retransmission') if line.index in repeated else '',
                    m.peer if m and len(peers) > 1 else '',
                )
                if x
            )
            title = t('The check found a problem')
            sign = (
                [t'<i class="ladder-mark" role="img" aria-label={title} title={title}>!</i>']
                if line.index in warned
                else []
            )
            place = {'left': center[0], 'width': '50%'}
            inner = (
                t'<span class="ladder-time">{when}</span>'
                t'<div class="ladder-lanes">{marks}<div class={arrow} style={place}>'
                t'<span class="ladder-label">{sign}{line.label}<small>{notes}</small></span>'
                t'</div>{media_row(line)}</div>'
            )
            key = f'{prefix}sip-{line.index}' if m else f'{prefix}line-{n}'
            if line.index is None:
                row = Html(t'<div class={classes}>{inner}</div>', key=key)
            else:
                row = Html(
                    t'<div class={classes} onclick={on_select}>{inner}</div>',
                    key=key,
                )
            if line.index is not None:
                for name in list(row.events):  # the click carries the message index
                    row.on(name, on_select, line.index)
            yield row


def message_title(m: SipMsg) -> str:
    """ "200 OK · CANCEL": the response and the request it answers."""
    method = m.cseq.split()[-1] if m.cseq else ''
    return f'{m.label} · {method}' if m.code is not None and method else m.label


def _fold_headers(lines: list[str], end: int) -> list[tuple[int, str, str]]:
    headers: list[tuple[int, str, str]] = []
    for n, line in enumerate(lines[1:end], 1):
        if not line.strip():
            continue
        if line[0] in ' \t' and headers:
            at, name, value = headers[-1]
            headers[-1] = (at, name, f'{value} {line.strip()}')
            continue
        name, colon, value = line.partition(':')
        name, value = name.strip(), value.strip()
        if colon and valid_header_name(name):
            headers.append((n, name, value))
        elif colon and headers:
            # a long header wrapped by a terminal or a log: it belongs to the one before
            at, previous, before = headers[-1]
            headers[-1] = (at, previous, f'{before} {line.strip()}')
    return headers


def _sdp_rows(part, add, blocks) -> None:
    blocks.append(t'<div class="kv-title">SDP</div>')
    for n, line in enumerate(part.text.split('\n'), part.line):
        name, _, value = (x.strip() for x in line.partition('='))
        if not name or not value:
            continue
        if name == 'a' and ':' in value:
            attr, _, attr_value = value.partition(':')
            if attr and attr_value:
                add(n, f'a={attr}', attr_value.strip())
                continue
        add(n, name, value)


def _body_rows(raw: str, add, blocks) -> None:
    carried = {x.line: x for x in isup.of(raw)}
    for part in parts(raw):
        if found := carried.get(part.line):
            title = f'ISUP {found.name}' if found.isup else 'ISUP'
            blocks.append(t'<div class="kv-title">{title}</div>')
            add(part.line, t('Type'), found.type)
            for name, value in found.isup.rows if found.isup else ():
                blocks.append(t'<div class="kv"><span>{name}</span><b>{value}</b></div>')
        elif '=' in part.text:
            _sdp_rows(part, add, blocks)


def table_rows(raw: str, tone: str, marked: int = -1):
    """The message as a table: the first line, the headers and each part of the body.
    `marked`: the line to point out."""
    lines = raw.split('\n')
    start = [
        t'<span class={c}>{text}</span>' for c, text in highlight.spans(lines[0], tone, body=False)
    ]
    blocks = []

    def add(n: int, name: str, value: str, kind: str = '') -> None:
        row = ['kv', n == marked and 'is-marked']
        blocks.append(
            t'<div class={row} data-key={f"sip-line-{n}"}>'
            t'<span>{name}</span><b class={kind}>{value}</b></div>'
        )

    end = next((n for n, line in enumerate(lines) if n and not line), len(lines))
    for n, name, value in _fold_headers(lines, end):
        add(n, name, value, 'kv-id' if name.lower() == 'call-id' else '')
    _body_rows(raw, add, blocks)
    head = ['kv-first', marked == 0 and 'is-marked']
    return Html(
        t'<div class="kvs"><p class={head} data-key="sip-line-0">{start}</p>{blocks}</div>',
        key='sip-table',
    )


def trace_view(
    s: Sonare,
    chosen: int,
    lines: Sequence[Line],
    messages: Sequence[SipMsg],
    parties: tuple[tuple[str, str], tuple[str, str]],
    cls: str = '',
):
    """The ladder and the chosen message, side by side, or one above the other without room;
    below them, what the check of that message found."""
    m = messages[chosen]
    found = check.check(tuple(messages), tuple(s.codecs), s.diag.rules, frozenset(s.diag.muted))
    warned = {n for n, x in enumerate(found) if check.flagged(x)}
    with Element('div', classes=f'trace {cls}'.strip()):
        with panes(s, 'trace', 'trace-grid', stack_below=TRACE_STACK_BELOW):
            with Element('div', classes='trace-pane', key='trace-ladder'):
                yield ladder(chosen, lines, messages, parties, warned=warned)
            yield from message_detail(s, m, chosen)
        with Element('div', classes='trace-pane', key='sip-check'):
            with Element('div', classes='trace-head'):
                yield Text(t('Check'), size='sm', weight='medium')
                yield info(
                    t(
                        'Reads each SIP message and points out common problems '
                        'and what your own rules match.'
                    )
                )
                yield Button(icon='sliders-horizontal', variant='ghost', size='sm',
                             tooltip=t('Check rules'), on_click=DiagState.open_rules,
                             key='check-rules')  # fmt: skip
            with Element('div', classes='msg-body'):
                yield from check_message(redact(m.raw), found[chosen], chosen)
    if s.diag.rules_open:
        yield from rules_view.sheet(s.diag)


def message_detail(s: Sonare, m: SipMsg, chosen: int, prefix: str = ''):
    at, _, line = s.diag.mark.partition(':')
    marked = int(line) if line and int(at) == chosen and not prefix else -1
    mode = s.diag.detail
    raw = redact(m.raw).replace('\r\n', '\n')
    with Element('div', classes='trace-pane msg-pane', key=f'{prefix}sip-detail'):
        with Element('div', classes='trace-head msg-head'):
            yield Text(message_title(m), size='sm', weight='medium', truncate=True)
            yield Spacer()
            yield Tabs(
                value=DiagState.detail,
                tabs=[('table', t('Table')), ('raw', 'Raw')],
                key=f'{prefix}sip-view',
            )
            yield Button(icon='copy', variant='ghost', size='sm', tooltip=t('Copy the message'),
                         on_click=DiagState.copy_message, value=raw,
                         key=f'{prefix}sip-copy')  # fmt: skip
        # its own key: another message starts at the top
        with Element('div', classes='msg-body', key=f'{prefix}sip-body-{chosen}'):
            way = t('Sent') if m.outgoing else t('Received')
            when = export.stamp(m.at) if timed(m.at) else ''
            yield Text(
                ' · '.join(x for x in (way, when, m.peer, m.transport, size.text(m)) if x),
                size='xs',
                muted=True,
                mono=True,
            )
            draw = highlight.render if mode == 'raw' else table_rows
            yield draw(raw, tone_of(m), marked)


# ---------------------------------------------------------------- RTP


def rtp(samples: Sequence[RtpSample]):
    if not samples:
        yield Empty(
            icon='audio-lines',
            title=t('No RTP samples'),
            description=t('Statistics arrive once per second after the media starts.'),
        )
        return
    last = samples[-1]
    flowing = len(samples) > 1 and last.rx_packets > samples[-2].rx_packets
    with Row(align='center', gap=2):
        yield Badge(last.codec or t('unknown codec'), tone='outline')
        yield Badge(t('Audio arriving') if flowing else t('No new audio'), tone='outline',
                    dot='success' if flowing else 'warning')  # fmt: skip
        yield Text(
            t(
                '{n} samples · {seconds:.0f} s of media',
                n=len(samples),
                seconds=samples[-1].at - samples[0].at,
            ),
            size='xs',
            muted=True,
        )
    if last.tx_packets and not last.rx_packets:
        yield Alert(
            t(
                'RTP goes out but nothing comes back. On Windows, allow Sonare through '
                'Windows Defender Firewall; on a network, check NAT or firewall rules.'
            ),
            tone='warning',
            key='rtp-one-way',
        )
    with Element('div', classes='auto-grid'):
        with Card(title=t('Received (RX)'), icon='arrow-down-to-line', pad=3):
            yield DescriptionList({
                t('Packets'): last.rx_packets,
                t('Lost'): last.rx_lost,
                t('Loss'): measured(last.rx_loss_pct, ' %', 2),
                'Jitter': measured(last.rx_jitter_ms, ' ms'),
            })  # fmt: skip
        with Card(title=t('Sent (TX)'), icon='arrow-up-from-line', pad=3):
            yield DescriptionList({
                t('Packets'): last.tx_packets,
                t('Lost (RTCP)'): '—' if last.tx_lost is None else last.tx_lost,
                'Jitter (RTCP)': measured(last.tx_jitter_ms, ' ms'),
            })  # fmt: skip
        with Card(title=t('Quality'), icon='gauge', pad=3):
            yield DescriptionList({
                t('Estimated MOS'): measured(last.mos, digits=2),
                'RTT': measured(last.rtt_ms, ' ms'),
            })  # fmt: skip
    step = max(len(samples) // CHART_POINTS, 1)
    points = samples[::step]
    labels = [f'{p.at - samples[0].at:.0f}s' for p in points]
    with Element('div', classes='auto-grid wide'):
        yield chart(t('Received jitter (ms)'), labels, [p.rx_jitter_ms for p in points])
        yield chart(t('Received loss (%)'), labels, [p.rx_loss_pct for p in points])
        yield chart(t('Estimated MOS'), labels, [p.mos for p in points])
        yield chart('RTT (ms)', labels, [p.rtt_ms for p in points])


def chart(title: str, labels: Sequence[str], values: Sequence[float | None]):
    """A chart of only what was measured; with no measurement, says so instead of drawing zeros."""
    known = [
        (label, value) for label, value in zip(labels, values, strict=True) if value is not None
    ]
    with Card(title=title, pad=3):
        if len(known) < 2:
            yield Text(t('Not measured yet.'), size='sm', muted=True)
            return
        yield LineChart(
            {title: [v for _, v in known]}, labels=[x for x, _ in known], aspect=3, label=title
        )
