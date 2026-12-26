"""History > Compare: the open call beside another one, with what differs."""

from __future__ import annotations

import time
from functools import partial
from typing import TYPE_CHECKING

from ardor import Button, Row, Select

from sonare.diagnostics import compare, export
from sonare.diagnostics.details import Side, side_by_side
from sonare.diagnostics.state import DiagState
from sonare.diagnostics.views import rtp
from sonare.fmt import party
from sonare.i18n import t

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.state import Sonare
    from sonare.telephony.models import CallRecord, RtpSample, SipMsg

CHOICES = 200  # calls offered to compare with: the most recent ones


def _name(r: CallRecord) -> str:
    when = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r.started_at))
    return f'{when} · {"←" if r.incoming else "→"} {party(r.remote)} · {r.code or ""} {r.reason}'


def _side(record: CallRecord, messages: Sequence[SipMsg], samples: Sequence[RtpSample]) -> Side:
    here = (record.account_label, export.local_address(messages))
    return Side(messages, (here, (party(record.remote), '')), partial(rtp, samples), record)


def compare_view(
    s: Sonare, record: CallRecord, messages: Sequence[SipMsg], samples: Sequence[RtpSample]
):
    """Takes the place of the tabs until it is closed."""
    d = s.diag
    others = [(str(r.id), _name(r)) for r in s.history[:CHOICES] if r.id != record.id]
    with Row(gap=2, align='center'):
        yield Select(
            d.other, others, placeholder=t('Choose a call to compare with'),
            on_change=DiagState.compare_with, key='compare-with', grow=True,
        )  # fmt: skip
        yield Button(
            icon='x', variant='ghost', size='sm', tooltip=t('Close the comparison'),
            on_click=DiagState.toggle_compare, key='compare-close',
        )  # fmt: skip
    other = d.other_record
    rows = () if other is None else compare.rows(messages, d.other_sip, record, other)
    yield from side_by_side(
        s,
        rows,
        (t('This call'), t('The other call')),
        _side(record, messages, samples),
        _side(other or record, d.other_sip, d.other_rtp),
        t('Choose a call to compare with') if other is None else '',
    )
