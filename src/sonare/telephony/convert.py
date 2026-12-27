"""What simple-phone reports, as the domain types the application reads."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from simple_phone import Call, PhoneError, redact

from sonare.i18n import t
from sonare.settings.variables.variables import expand
from sonare.telephony.models import CallRecord, Digit, RtpSample, SipMsg
from sonare.tools.body import readable, wire_size

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from simple_phone import Body

PASSWORD_REF = re.compile(r'\$\{[A-Za-z_][\w.-]*\}')
_CONTROL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]')
MAX_INFO_TEXT = 2000  # characters of a received INFO text body kept in the log line


def real_password(stored: str | None, variables: Mapping[str, str]) -> str | None:
    """A stored password that is exactly one `${NAME}` becomes that variable's value; any other
    text is the password itself, even with `${` inside."""
    if stored is not None and PASSWORD_REF.fullmatch(stored):
        return expand(stored, variables)
    return stored


def sip(message: Any) -> SipMsg:
    cseq = f'{message.cseq_number or ""} {message.cseq_method or ""}'.strip()
    text = readable(message.raw.encode('utf-8', 'surrogateescape'))  # it may not be UTF-8
    return SipMsg(
        at=message.at,
        outgoing=message.direction == 'TX',
        peer=message.peer,
        transport=message.transport,
        first_line=text.partition('\n')[0].strip(),
        method=message.method,
        code=message.code,
        cseq=cseq,
        call_id=message.call_id,
        raw=redact(text),  # no secret reaches the journal or the database
        size=wire_size(message.raw, by_header=True),  # the text of a big one is cut short
    )


def info(bodies: Sequence[Body]) -> str:
    """A received INFO for the log: each body's type and text, or type and size."""
    if not bodies:
        return t('INFO received without a body')
    parts = []
    for body in bodies:
        kind = body.content_type.strip() or 'application/octet-stream'
        if kind.lower().startswith('text/'):
            text = _CONTROL.sub('', redact(body.data.decode('utf-8', 'replace')))
            text = ' '.join(text.split())[:MAX_INFO_TEXT]
            parts.append(f'{kind}: {text}')
        else:
            size = t('{n} bytes', n=len(body.data))
            parts.append(f'{kind} ({size})')
    return f'{t("INFO received")} — {"; ".join(parts)}'


def not_sent(exc: PhoneError) -> str:
    """Why a request never left this machine."""
    unknown = 'PJ_ERESOLVE' in str(exc)
    return t('Server name not found in DNS') if unknown else str(exc)


def rtp(at: float, stats: Any) -> RtpSample:
    tx = stats.raw.get('tx') or {}
    return RtpSample(
        at=at,
        codec=stats.codec,
        rx_packets=stats.rx_packets,
        rx_lost=stats.rx_lost,
        rx_loss_pct=stats.rx_loss_percent,
        rx_jitter_ms=stats.jitter_ms,
        tx_packets=stats.tx_packets,
        tx_lost=tx.get('lost_packets'),
        tx_jitter_ms=(tx.get('jitter_ms') or {}).get('mean'),
        rtt_ms=stats.rtt_ms,
        mos=stats.mos,
    )


def digit(event: Call.Dtmf | Call.DtmfSent) -> Digit:
    if isinstance(event, Call.DtmfSent):
        return Digit(event.at, event.digit, True, event.method, event.duration_ms)
    return Digit(event.at, event.digit, False, event.method)


def presence(event: Any) -> str:
    if event.online is None:
        return 'unknown'
    if not event.online:
        return 'offline'
    return 'busy' if 'busy' in f'{event.status} {event.note}'.lower() else 'available'


def record(call: Call, event: Any, started: float, recording: str, script: str) -> CallRecord:
    """The history entry of a call that ended."""
    report = event.report
    return CallRecord(
        ref=call.ref,
        account_id=call.phone.account_id,
        incoming=call.incoming,
        remote=call.remote_uri or call.destination or '',
        started_at=started,
        answered_at=call.answered_at,
        ended_at=event.at,
        duration=report.connected_seconds,
        code=report.code,
        reason=report.reason or '',
        call_id=call.call_id or '',
        codec=report.stats.codec if report.stats else None,
        mos=report.mos,
        answer_time=report.answer_time_seconds,
        recording=recording,
        script=script,
        pdd=report.pdd_seconds,
        ended_by=report.ended_by or '',
        end_reason=report.end_reason or '',
    )
