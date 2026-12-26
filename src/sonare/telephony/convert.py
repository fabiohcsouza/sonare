"""What simple-phone reports, as the domain types the application reads."""

from __future__ import annotations

from typing import Any

from simple_phone import Call, PhoneError, redact

from sonare.i18n import t
from sonare.telephony.models import Digit, RtpSample, SipMsg
from sonare.tools.body import readable, wire_size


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
