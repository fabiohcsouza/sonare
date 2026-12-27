"""The numbers strip of the call detail: codec, quality, times and who ended it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Element

from sonare.desk.panes import info
from sonare.diagnostics import timing
from sonare.fmt import measured
from sonare.i18n import t

if TYPE_CHECKING:
    from sonare.ui.history.detail import Shown


def metrics_row(x: Shown):
    last = x.rtp[-1] if x.rtp else None
    r = x.record
    digits = ''.join(d.digit for d in x.dtmf)
    mos_tip = t('Voice quality score from 1 to 5. From 4 up sounds good.')
    cells = [
        ('Codec', (last.codec if last else (r.codec if r else None)) or '—', ''),
        ('MOS', measured(last.mos if last else (r.mos if r else None), digits=2), mos_tip),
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
        ('DTMF', digits or '—', ''),
    ]
    if r is not None:
        cells.append(('SIP', f'{r.code} {r.reason}' if r.code is not None else '—', ''))
        cells.append((t('Answered in'), measured(r.answer_time, ' s'), ''))
    pdd_tip = t('Post-dial delay: from the INVITE until the other side rings.')
    cells.append(('PDD', measured(timing.pdd(x.sip, r), ' s', digits=2), pdd_tip))
    items = [metric(name, value, tip) for name, value, tip in cells]
    ended = timing.ended_by(x.sip, r) or '—'  # the longest: two columns
    items.append(metric(t('Ended by'), ended, cls='metric wide'))
    return Element('div', *items, classes='hmetrics', key='metrics')


def metric(name: str, value: str, tip: str = '', cls: str = 'metric') -> Element:
    title = [Element('span', text=name)]
    if tip:
        title.append(info(tip))
    return Element('div', Element('small', *title), Element('b', text=value), classes=cls)
