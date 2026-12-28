"""What the logs screen shows: filter, search, account, follow or pause and the chosen line."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ardor import Field, State, copy, toast
from simple_phone import redact

from sonare.diagnostics.export import stamp
from sonare.i18n import t
from sonare.logs import causes
from sonare.logs.feed import Tag, feed
from sonare.runtime import rt
from sonare.telephony.models import (
    DIRECT,
    AccountFailed,
    CallChanged,
    CallEnded,
    DtmfSeen,
    LogSeen,
    RegistrationChanged,
    RtpSeen,
    SipSeen,
    TransferProgress,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ardor import ScrollEvent

    from sonare.journal import LogLine
    from sonare.telephony.models import Event

ERROR_CODE = 400
LINE_COUNTS = ('200', '500', '2000')  # lines drawn at once; the default is the middle one
# filter -> label; AMD and raw PJSIP are left out: Sonare's engine does not deliver them
FILTERS = {
    'all': t('All', ctx='masc'),
    'error': t('Errors'),
    'sip': 'SIP',
    'rtp': 'RTP',
    'dtmf': 'DTMF',
}


def is_error(line: LogLine) -> bool:
    """An engine error, or a refused registration (which the root state notes as information)."""
    if line.level == 'error':
        return True
    return line.source == 'register' and (causes.code_of(line.text) or 0) >= ERROR_CODE


def kept(line: LogLine, kind: str) -> bool:
    if kind == 'all':
        return True
    if kind == 'error':
        return is_error(line)
    return line.source == kind


def searchable(line: LogLine, tag: Tag | None) -> str:
    raw = tag.sip.raw if tag and tag.sip else ''
    return redact(f'{line.text}\n{raw}').lower()


class LogsState(State):
    kind: str = 'all'
    search: Field = Field()
    account: str = ''  # '' = all accounts
    paused_at: float = 0.0  # 0: follows; otherwise shows only what arrived up to that instant
    selected: LogLine | None = None
    cleared: int = (
        0  # changes on clear: the lines live outside the state and the screen must redraw
    )
    view_open: bool = False  # the side panel with what to show
    view_time: bool = True
    view_source: bool = True
    view_account: bool = True
    view_wrap: bool = False  # the whole text of a long line, not one truncated line
    view_lines: str = '500'  # one of LINE_COUNTS

    def boot(self) -> None:
        """Restores the view; the lines themselves live in the journal (`rt().journal`)."""
        saved = json.loads(rt().store.get('log_view', '{}'))
        self.view_time = bool(saved.get('time', True))
        self.view_source = bool(saved.get('source', True))
        self.view_account = bool(saved.get('account', True))
        self.view_wrap = bool(saved.get('wrap', False))
        self.view_lines = saved['lines'] if saved.get('lines') in LINE_COUNTS else '500'

    def on_event(self, event: Event) -> None:
        """Tags the line the root state just wrote with the account and the Call-ID."""
        journal = rt().journal
        f = feed(journal)
        match event:
            case SipSeen():
                m = event.message
                f.tag_last(journal, 'sip', Tag(event.account_id, m.call_id, m))
            case CallChanged():
                f.calls[event.call.ref] = event.call
                f.tag_last(journal, 'call', f.of_call(event.call.ref))
            case CallEnded():
                r = event.record
                f.tag_last(journal, 'call', Tag(r.account_id, r.call_id))
                f.calls.pop(r.ref, None)
                f.media.pop(r.ref, None)
            case DtmfSeen():
                f.tag_last(journal, 'dtmf', f.of_call(event.ref))
            case LogSeen(ref=ref) if ref:
                f.tag_last(journal, 'call', f.of_call(ref))
            case TransferProgress():
                f.tag_last(journal, 'call', f.of_call(event.ref))
            case RegistrationChanged() | AccountFailed():
                f.tag_last(journal, 'register', Tag(event.account_id))
            case RtpSeen():
                f.rtp(journal, event.ref, event.sample)
            case _:
                return

    def shown(self) -> list[LogLine]:
        """The lines that pass the filters, oldest to newest (read only)."""
        journal = rt().journal
        tags = feed(journal).tags
        needle = self.search.value.strip().lower()
        out = []
        for line in journal.logs:
            if self.paused_at and line.at > self.paused_at:
                break
            tag = tags.get(line)
            if not kept(line, self.kind):
                continue
            if self.account and (tag is None or tag.account_id != self.account):
                continue
            if needle and needle not in searchable(line, tag):
                continue
            out.append(line)
        return out

    def pick(self, line: LogLine) -> None:
        self.selected = None if line == self.selected else line

    def toggle_follow(self) -> None:
        self.follow(bool(self.paused_at))

    def follow(self, on: bool) -> None:
        """Follow the new lines; pausing freezes the list at what has already arrived."""
        logs = rt().journal.logs
        self.paused_at = 0.0 if on else (logs[-1].at if logs else 1.0)

    def scrolled(self, event: ScrollEvent) -> None:
        """Scrolling the list up pauses following; going back to the end follows again."""
        if bool(self.paused_at) == event.at_bottom:
            self.follow(event.at_bottom)

    def copy_lines(self) -> None:
        lines = self.shown()
        if not lines:
            toast(t('No line to copy'))
            return
        copy(text_of(lines, labels()))
        toast(t('{n} lines copied, without credentials', n=len(lines)))

    def copy_line(self) -> None:
        if self.selected is None:
            return
        tag = feed(rt().journal).tags.get(self.selected)
        copy(redact(tag.sip.raw if tag and tag.sip else self.selected.text))
        toast(t('Line copied, without credentials'))

    def clear(self) -> None:
        journal = rt().journal
        journal.logs.clear()
        feed(journal).clear()
        self.selected, self.paused_at = None, 0.0
        self.cleared += 1

    def show_view(self) -> None:
        self.view_open = True

    def hide_view(self) -> None:
        self.view_open = False

    def set_view_time(self, on: bool) -> None:
        self.view_time = on
        self._save_view()

    def set_view_source(self, on: bool) -> None:
        self.view_source = on
        self._save_view()

    def set_view_account(self, on: bool) -> None:
        self.view_account = on
        self._save_view()

    def set_view_wrap(self, on: bool) -> None:
        self.view_wrap = on
        self._save_view()

    def set_view_lines(self, lines: str) -> None:
        self.view_lines = lines
        self._save_view()

    def _save_view(self) -> None:
        view = {
            'time': self.view_time,
            'source': self.view_source,
            'account': self.view_account,
            'wrap': self.view_wrap,
            'lines': self.view_lines,
        }
        rt().store.set('log_view', json.dumps(view))


def labels() -> dict[str, str]:
    return {DIRECT: t('Direct')} | {a.id: a.label for a in rt().store.accounts()}


def text_of(lines: Iterable[LogLine], accounts: dict[str, str]) -> str:
    """The lines as text, one per line, with the account when known; no credentials."""
    tags = feed(rt().journal).tags
    out = []
    for line in lines:
        tag = tags.get(line)
        where = accounts.get(tag.account_id, tag.account_id) if tag and tag.account_id else ''
        out.append(f'{stamp(line.at)}  {line.source.upper():<8} {where:<14} {redact(line.text)}')
    return '\n'.join(out) + '\n'
