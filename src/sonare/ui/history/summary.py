"""A call's summary as plain text, to paste into a ticket or a conversation."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from sonare.diagnostics import timing
from sonare.fmt import clock, measured, party
from sonare.i18n import t

if TYPE_CHECKING:
    from sonare.state import Sonare
    from sonare.telephony.models import CallInfo, CallRecord, RtpSample
    from sonare.ui.history.detail import Shown

    Facts = tuple[CallRecord | CallInfo, str, float, str, str | None, float | None]


def summary_text(s: Sonare, x: Shown) -> str:
    """Who, account, direction, start, duration, result and quality; unmeasured is omitted."""
    facts = summary_facts(s, x)
    if facts is None:
        return ''
    base, account, seconds, result, codec, mos = facts
    last = x.rtp[-1] if x.rtp else None
    started = time.strftime('%d/%m/%Y %H:%M:%S', time.localtime(base.started_at))
    lines = [
        (t('From') if base.incoming else t('To'), party(x.remote)),
        (t('Account'), account),
        (t('Direction'), t('Received') if base.incoming else t('Outgoing')),
        (t('Home'), started),
        (t('Duration'), clock(seconds)),
        (t('Result'), result),
        ('Codec', codec or ''),
        ('MOS', measured(mos, digits=2)),
        ('Jitter', measured(last.rx_jitter_ms if last else None, ' ms')),
        (t('Loss'), measured(last.rx_loss_pct if last else None, ' %')),
        ('PDD', measured(timing.pdd(x.sip, x.record), ' s', digits=2)),
        (t('Ended by'), timing.ended_by(x.sip, x.record)),
        ('Call-ID', base.call_id),
    ]
    return '\n'.join(f'{name}: {value}' for name, value in lines if value not in ('', '—'))


def summary_facts(s: Sonare, x: Shown) -> Facts | None:
    """The call behind the summary: it, its account, seconds, result, codec and MOS."""
    last = x.rtp[-1] if x.rtp else None
    if x.record is not None:
        return record_facts(x.record, last)
    if x.call is not None:
        return call_facts(s, x.call, last)
    return None


def record_facts(r: CallRecord, last: RtpSample | None) -> Facts:
    """An ended call; its quality comes from the last RTP report, else from what was stored."""
    result = f'{r.code} {r.reason}'.strip() if r.code is not None else ''
    return (
        r,
        r.account_label,
        r.duration,
        result,
        last.codec if last else r.codec,
        last.mos if last else r.mos,
    )


def call_facts(s: Sonare, call: CallInfo, last: RtpSample | None) -> Facts:
    """A call in progress; its quality is only what the RTP reports measured so far."""
    seconds = s.now - call.answered_at if call.answered_at is not None else 0.0
    result = f'{call.code} {call.reason}'.strip() if call.code else call.state
    return (
        call,
        s.label_of(call.account_id),
        seconds,
        result,
        last.codec if last else None,
        last.mos if last else None,
    )
