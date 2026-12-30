"""The numbers strip of the call detail: codec, quality, times and who ended it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Element

from sonare.desk.panes import info
from sonare.diagnostics import timing
from sonare.fmt import measured
from sonare.i18n import t

if TYPE_CHECKING:
    from sonare.telephony.models import CallRecord, RtpSample
    from sonare.ui.history.detail import Shown


def metrics_row(x: Shown):
    items = [metric(name, value, tip) for name, value, tip in cells(x)]
    ended = timing.ended_by(x.sip, x.record) or '—'  # the longest: two columns
    items.append(metric(t('Ended by'), ended, cls='metric wide'))
    return Element('div', *items, classes='hmetrics', key='metrics')


def cells(x: Shown) -> list[tuple[str, str, str]]:
    """Every metric: name, value and tip. Codec and MOS come from the latest RTP report, else from
    what the record stored."""
    last = x.rtp[-1] if x.rtp else None
    r = x.record
    stored = last or r
    mos_tip = t('Voice quality score from 1 to 5. From 4 up sounds good.')
    found = [
        ('Codec', (stored.codec if stored else None) or '—', ''),
        ('MOS', measured(stored.mos if stored else None, digits=2), mos_tip),
        *rtp_cells(last),
        ('DTMF', ''.join(d.digit for d in x.dtmf) or '—', ''),
    ]
    if r is not None:
        found.extend(record_cells(r))
    pdd_tip = t('Post-dial delay: from the INVITE until the other side rings.')
    found.append(('PDD', measured(timing.pdd(x.sip, r), ' s', digits=2), pdd_tip))
    return found


def rtp_cells(last: RtpSample | None) -> list[tuple[str, str, str]]:
    """Jitter, round trip and loss of the latest RTP report."""
    return [
        (
            'Jitter',
            measured(last.rx_jitter_ms if last else None, ' ms'),
            t('How much the arrival time of the audio packets varies.'),
        ),
        (
            'RTT',
            measured(last.rtt_ms if last else None, ' ms'),
            t('Time for a packet to reach the other side and come back.'),
        ),
        (
            t('Loss'),
            measured(last.rx_loss_pct if last else None, ' %'),
            t('Received audio packets that never arrived.'),
        ),
    ]


def record_cells(r: CallRecord) -> list[tuple[str, str, str]]:
    """The SIP result and how long the answer took: only for a call that ended."""
    return [
        ('SIP', f'{r.code} {r.reason}' if r.code is not None else '—', ''),
        (t('Answered in'), measured(r.answer_time, ' s'), ''),
    ]


def metric(name: str, value: str, tip: str = '', cls: str = 'metric') -> Element:
    title = [Element('span', text=name)]
    if tip:
        title.append(info(tip))
    return Element('div', Element('small', *title), Element('b', text=value), classes=cls)
