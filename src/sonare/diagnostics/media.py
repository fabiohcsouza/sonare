"""Where a message asks for the audio: address, port, codecs and direction from its SDP."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from sonare.tools.sdp import NOT_CODECS, Media, Sdp
from sonare.tools.sip import parse_message

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import SipMsg

SHOWN = 3  # codecs named on the ladder; the others are a number


@dataclass(frozen=True)
class Flow:
    host: str = ''
    port: int | None = None  # None: the SDP has no audio
    formats: tuple[str, ...] = ()  # "PCMA/8000", or the payload number without a name
    direction: str = ''
    crypto: bool = False

    @property
    def address(self) -> str:
        if not self.host or self.port is None:
            return ''
        host = f'[{self.host}]' if ':' in self.host else self.host
        return f'{host}:{self.port}'

    @property
    def codecs(self) -> tuple[str, ...]:
        names = (x.partition('/')[0] for x in self.formats)
        return tuple(x for x in names if x.lower() not in NOT_CODECS)

    @property
    def text(self) -> str:
        """ "PCMA · PCMU · G722 +2 · SRTP · sendonly": what differs from the usual is said."""
        rest = len(self.codecs) - SHOWN
        names = ' · '.join(self.codecs[:SHOWN]) + (f' +{rest}' if rest > 0 else '')
        way = '' if self.direction == 'sendrecv' else self.direction
        return ' · '.join(x for x in (names, 'SRTP' if self.crypto else '', way) if x)


@lru_cache(maxsize=512)
def _read(raw: str) -> Flow | None:
    try:
        sdp = parse_message(raw).sdp
    except ValueError:  # a pasted trace may have a first line that is not SIP
        return None
    return _flow(sdp) if sdp is not None else None


def _flow(sdp: Sdp) -> Flow:
    """What the SDP asks for: the audio when it has one, otherwise only the session's address."""
    audio = next((m for m in sdp.media if m.kind == 'audio'), None)
    if audio is None:
        return Flow(sdp.connection or '', direction=sdp.direction or '')
    return _audio_flow(sdp, audio)


def _audio_flow(sdp: Sdp, audio: Media) -> Flow:
    """The audio stream; what it leaves unsaid comes from the session."""
    return Flow(
        audio.connection or sdp.connection or '',
        audio.port,
        tuple(f.name or f.payload for f in audio.formats),
        audio.direction or sdp.direction or 'sendrecv',
        audio.crypto,
    )


def of(m: SipMsg) -> Flow | None:
    return _read(m.raw) if m.has_sdp else None


def at(messages: Sequence[SipMsg], when: float, *, outgoing: bool) -> Flow | None:
    """What this side (or the other) had asked for at that moment."""
    said = [m for m in messages if m.outgoing == outgoing and m.at <= when and m.has_sdp]
    return of(said[-1]) if said else None
