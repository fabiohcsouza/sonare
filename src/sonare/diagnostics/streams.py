"""The RTP streams of a capture file: what was lost, the jitter and the longest gap."""

from __future__ import annotations

import re
import struct
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import SipMsg

HEAD = 12
MIN_PACKETS = 5  # fewer with the same SSRC is something else that looks like RTP
RTCP_TYPES = range(72, 77)  # 200 to 204 without the marker bit (RFC 5761)
STATIC = {
    0: 'PCMU/8000', 3: 'GSM/8000', 4: 'G723/8000', 8: 'PCMA/8000', 9: 'G722/8000',
    13: 'CN/8000', 18: 'G729/8000',
}  # fmt: skip
NOT_AUDIO = ('telephone-event', 'cn')  # their timestamps do not follow the clock
CLOCK = 8000
SEQ_SPAN, STAMP_SPAN = 1 << 16, 1 << 32
_RTPMAP = re.compile(r'^a=rtpmap:(\d+)\s+(\S+)', re.M)

Key = tuple[str, str, int]  # source, target, SSRC
Packet = tuple[float, int, int, int]  # when, sequence, timestamp, payload type


@dataclass(frozen=True)
class Stream:
    source: str
    target: str
    ssrc: int
    codec: str
    packets: int
    lost: int
    jitter_ms: float
    gap_ms: float  # the longest wait between two packets
    seconds: float

    @property
    def loss_pct(self) -> float:
        return 100 * self.lost / (self.packets + self.lost)


class Collector:
    """Takes every UDP payload of the capture and keeps what may be RTP."""

    def __init__(self) -> None:
        self._found: dict[Key, list[Packet]] = {}

    def add(self, at: float, source: str, target: str, payload: bytes) -> None:
        if len(payload) < HEAD or payload[0] >> 6 != 2:
            return
        kind, seq, stamp, ssrc = struct.unpack_from('!xBHII', payload)
        if kind & 0x7F not in RTCP_TYPES:
            self._found.setdefault((source, target, ssrc), []).append((at, seq, stamp, kind & 0x7F))

    def streams(self, messages: Sequence[SipMsg]) -> tuple[Stream, ...]:
        names = dict(STATIC)
        for m in messages:
            names |= {int(n): name for n, name in _RTPMAP.findall(m.raw.replace('\r', ''))}
        return tuple(
            _measure(key, packets, names)
            for key, packets in self._found.items()
            if len(packets) >= MIN_PACKETS
        )


def _measure(key: Key, packets: Sequence[Packet], names: dict[int, str]) -> Stream:
    audio = _audio(packets, names)
    kind = Counter(p[3] for p in audio).most_common(1)[0][0]
    codec = names.get(kind, '')
    times = [p[0] for p in packets]
    return Stream(
        *key,
        codec=codec or str(kind),
        packets=len(packets),
        lost=_lost(packets),
        jitter_ms=_jitter(audio, _clock(codec)),
        gap_ms=1000 * max(b - a for a, b in pairwise(times)),
        seconds=times[-1] - times[0],
    )


def _audio(packets: Sequence[Packet], names: dict[int, str]) -> list[Packet]:
    """The packets of a codec that follows the clock; without one, every packet."""
    sound = [p for p in packets if names.get(p[3], '').partition('/')[0].lower() not in NOT_AUDIO]
    return sound or list(packets)


def _clock(codec: str) -> int:
    """The clock the codec names ("PCMA/8000"); 8000 when it names none."""
    rate = codec.partition('/')[2].partition('/')[0]
    return int(rate) if rate.isdigit() and int(rate) else CLOCK


def _lost(packets: Sequence[Packet]) -> int:
    """The packets that never came; the sequence starts over at 65536."""
    top = packets[0][1]
    seen = {top}
    for _, seq, _, _ in packets[1:]:
        full = top + (seq - top + SEQ_SPAN // 2) % SEQ_SPAN - SEQ_SPAN // 2
        seen.add(full)
        top = max(top, full)
    return top - min(seen) + 1 - len(seen)


def _jitter(packets: Sequence[Packet], clock: int) -> float:
    """The interarrival jitter of RFC 3550, 6.4.1, at the end of the stream, in ms."""
    jitter = 0.0
    for (at, _, stamp, _), (at2, _, stamp2, _) in pairwise(packets):
        apart = (stamp2 - stamp + STAMP_SPAN // 2) % STAMP_SPAN - STAMP_SPAN // 2
        jitter += (abs((at2 - at) * clock - apart) - jitter) / 16
    return 1000 * jitter / clock
