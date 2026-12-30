"""The SDP offers and answers of a call, paired, and what the answer changed."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from sonare.diagnostics import export
from sonare.diagnostics.compare import Row
from sonare.diagnostics.findings import AUTH_CODES
from sonare.i18n import t
from sonare.tools.sip import parse_message

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import SipMsg
    from sonare.tools.sdp import Media, Sdp


@dataclass(frozen=True)
class Exchange:
    offer: SipMsg
    answer: SipMsg | None  # `None`: refused, or the call ended before it


def exchanges(messages: Sequence[SipMsg]) -> list[Exchange]:
    """One per INVITE, UPDATE or PRACK that carried SDP. With early media and a 200 the last answer
    counts; an INVITE without SDP takes the offer from the 200 and the answer from the ACK."""
    repeated = export.retransmissions(messages)
    groups: dict[tuple[str, bool], list[SipMsg]] = {}
    challenged = set()
    for i, m in enumerate(messages):
        # both sides count their own CSeq, so the side that asked is part of the key
        key = (m.cseq.split(' ')[0], m.outgoing if m.method is not None else not m.outgoing)
        if m.code in AUTH_CODES:
            challenged.add(key)
        if m.has_sdp and i not in repeated:
            groups.setdefault(key, []).append(m)
    found = []
    for key, group in groups.items():
        pair = _pair(group, key in challenged)
        if pair is not None:
            found.append(pair)
    return found


def _pair(group: list[SipMsg], challenged: bool) -> Exchange | None:
    """One exchange of the group: first offer, last answer from the other side. `None` when a
    401 made the same offer go again: only the repeated one counts."""
    offer = group[0]
    answers = [m for m in group if m.outgoing != offer.outgoing]
    if not answers and challenged:
        return None
    return Exchange(offer, answers[-1] if answers else None)


def _values(message: SipMsg | None) -> tuple[str, ...]:
    """Codecs, packet time, direction, address, port and protocol of the audio."""
    empty = ('',) * 6
    try:
        sdp = parse_message(message.raw).sdp if message is not None else None
    except ValueError:
        return empty
    if sdp is None:
        return empty
    audio = next((m for m in sdp.media if m.kind == 'audio'), None)
    return empty if audio is None else _audio(sdp, audio)


def _audio(sdp: Sdp, m: Media) -> tuple[str, ...]:
    return (
        ', '.join(f.name or f.payload for f in m.formats),
        f'{m.ptime} ms' if m.ptime is not None else '',
        m.direction or sdp.direction or 'sendrecv',
        m.connection or sdp.connection or '',
        str(m.port),
        m.proto,
    )


def rows(exchange: Exchange) -> list[Row]:
    names = (t('Codecs'), t('Packet time'), t('Direction'), t('Address'), t('Port'), t('Protocol'))
    offered, answered = _values(exchange.offer), _values(exchange.answer)
    return [Row(*values) for values in zip(names, offered, answered, strict=True)]
