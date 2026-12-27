"""The Trace tab: SIP from outside, pasted or opened as a .pcap. Messages get the tabs a call
has in History, an SDP on its own is checked, and a second trace stands beside the first."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from ardor import Button, Element, Spacer, Tabs, Text, TextArea

from sonare.diagnostics import compare, details, export, trace
from sonare.diagnostics import views as diag
from sonare.diagnostics.findings import findings
from sonare.fmt import secs
from sonare.i18n import t
from sonare.literal import Alert
from sonare.tools.inspectors import check_sdp
from sonare.tools.state import ToolsState

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from ardor import Field, Node

    from sonare.diagnostics.streams import Stream
    from sonare.state import Sonare
    from sonare.telephony.models import SipMsg

PLACEHOLDER = (
    '2026/12/22 10:00:00.100000 10.0.0.2:5060 -> 203.0.113.9:5060\n'
    'INVITE sip:1002@pbx.example.com SIP/2.0\n...'
)
NAMES = (t('Left side'), t('Right side'))


class Source(NamedTuple):
    key: str
    open: Callable[[ToolsState], None]
    clear: Callable[[ToolsState], None]


FIRST = Source('trace', ToolsState.open_trace, ToolsState.clear_trace)
SECOND = Source('other', ToolsState.open_other, ToolsState.clear_other)


def trace_tab(s: Sonare):
    ts = s.tools
    messages = ts.trace_file or trace.parse(ts.trace.value)
    if ts.comparing:
        yield from compare_traces(s, messages)
        return
    label = t('Trace, message or SDP')
    beside = Button(
        icon='columns-2', tooltip=t('Compare'), variant='ghost', size='sm', key='trace-compare',
        on_click=ToolsState.toggle_compare,
    )  # fmt: skip
    yield from source(FIRST, ts.trace, ts.trace_name, label, lasted(messages), beside)
    if not messages:
        yield from without_messages(s, ts.trace.value.strip())
        return
    with Element('div', classes='trace-tabs'):
        yield Tabs(value=ToolsState.trace_tab, tabs=details.TABS, key='tool-trace-tab')
    yield from trace_details(s, messages)


def without_messages(s: Sonare, text: str):
    if text.startswith('v='):
        yield from check_sdp(s, text)
        return
    if text:
        yield Alert(t('No SIP message or SDP in this text'), tone='warning', key='trace-none')
    yield Text(
        t(
            'Paste a trace from sngrep, ngrep or an Asterisk log, one SIP message or an SDP, '
            'or open a .pcap. Nothing leaves this machine.'
        ),
        size='sm',
        muted=True,
    )


def trace_details(s: Sonare, messages: Sequence[SipMsg]):
    tab = s.tools.trace_tab
    chosen = s.diag.message if 0 <= s.diag.message < len(messages) else 0
    if tab != 'ladder':
        yield from details.tab_view(tab, _side(messages, s.tools.trace_rtp), chosen)
    else:
        # a message on its own is not a call without an answer
        for n, found in enumerate(findings(messages) if len(messages) > 1 else ()):
            yield Alert(found.text, tone=found.tone, key=f'trace-finding-{n}')
        yield from trace_panes(s, messages, NAMES)


def trace_panes(
    s: Sonare, messages: Sequence[SipMsg], names: tuple[str, str], cls: str = 'in-tools'
):
    """The trace of a call, for these messages. `names`: this side and the other."""
    chosen = s.diag.message if 0 <= s.diag.message < len(messages) else 0
    yield from diag.trace_view(
        s, chosen, diag.trace_lines(messages), messages, _sides(messages, names), cls
    )


def _sides(messages: Sequence[SipMsg], names: tuple[str, str] = NAMES):
    return (names[0], export.local_address(messages)), (names[1], '')


def _side(messages: Sequence[SipMsg], found: Sequence[Stream]) -> details.Side:
    return details.Side(messages, _sides(messages), partial(details.streams_tab, found))


def compare_traces(s: Sonare, messages: Sequence[SipMsg]):
    """Two traces, each pasted or from a file; the table comes once both have SIP."""
    ts = s.tools
    others = ts.other_file or trace.parse(ts.other.value)
    close = Button(
        icon='x', variant='ghost', size='sm', tooltip=t('Close the comparison'),
        key='trace-compare', on_click=ToolsState.toggle_compare,
    )  # fmt: skip
    with Element('div', classes='two-sides'):
        yield from source(FIRST, ts.trace, ts.trace_name, t('First trace'))
        yield from source(SECOND, ts.other, ts.other_name, t('Second trace'), action=close)
    hint = t('Put SIP messages on both sides to compare them.')
    if not messages and not others:
        yield Text(hint, size='sm', muted=True)
        return
    yield from details.side_by_side(
        s,
        compare.rows(messages, others) if messages and others else (),
        (t('First trace'), t('Second trace')),
        _side(messages, ts.trace_rtp),
        _side(others, ts.other_rtp),
        hint,
    )


def lasted(messages: Sequence[SipMsg]) -> str:
    if len(messages) < 2 or not trace.timed(messages[0].at):
        return ''
    took = secs(messages[-1].at - messages[0].at)
    return t('{n} messages in {time}', n=len(messages), time=took)


def source(
    side: Source, text: Field, file: str, label: str, note: str = '', action: Node | None = None
):
    """Where a trace comes from: the text, or the file opened in its place. `action`: one more
    button, at the end of its bar."""
    with Element('div', classes='trace-pane source', key=f'{side.key}-source'):
        with Element('div', classes='trace-head'):
            yield Text(file or label, size='sm', weight='medium', mono=bool(file), truncate=True)
            if note:
                yield Text(note, size='sm', muted=True, key=f'{side.key}-count')
            yield Spacer()
            yield Button(
                icon='folder-open', tooltip=t('Open a .pcap...'), variant='ghost', size='sm',
                key=f'{side.key}-open', on_click=side.open,
            )  # fmt: skip
            if file or text.value:
                yield Button(
                    icon='trash-2', variant='ghost', size='sm', tooltip=t('Clear'),
                    key=f'{side.key}-clear', on_click=side.clear,
                )  # fmt: skip
            if action is not None:
                yield action
        if not file:
            yield TextArea(
                text, rows=8, key=f'{side.key}-input', placeholder=PLACEHOLDER, aria_label=label
            )
