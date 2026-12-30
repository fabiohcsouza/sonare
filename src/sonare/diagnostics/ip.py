"""The IP packets of a capture, with their fragments put together again."""

from __future__ import annotations

import ipaddress
import struct
from dataclasses import dataclass, field
from typing import NamedTuple

IPV4_MIN, IPV6_HEAD = 20, 40
FRAGMENT, FRAGMENT_HEAD = 44, 8  # the IPv6 extension header of a fragment
MORE = 0x2000
GIVE_UP_S = 60  # RFC 8200, 4.5: after it, the same number is another packet


class Piece(NamedTuple):
    ident: int
    offset: int
    more: bool


class Packet(NamedTuple):
    protocol: int
    source: str
    target: str
    body: bytes
    piece: Piece | None = None  # `None`: a whole packet


class Joined(NamedTuple):
    at: float
    packet: Packet
    fragments: int = 0
    whole: bool = True


def read(packet: bytes) -> Packet | None:
    """`None` for anything that is not IP."""
    version = packet[0] >> 4 if packet else 0
    if version == 4:
        return _ipv4(packet)
    if version == 6:
        return _ipv6(packet)
    return None


def _ipv4(packet: bytes) -> Packet | None:
    if len(packet) < IPV4_MIN:
        return None
    size = (packet[0] & 0x0F) * 4
    total, ident, flags = struct.unpack_from('!HHH', packet, 2)
    source, target = '.'.join(map(str, packet[12:16])), '.'.join(map(str, packet[16:20]))
    offset, more = (flags & 0x1FFF) * 8, bool(flags & MORE)
    piece = Piece(ident, offset, more) if offset or more else None
    return Packet(packet[9], source, target, packet[size : total or len(packet)], piece)


def _ipv6(packet: bytes) -> Packet | None:
    if len(packet) < IPV6_HEAD:
        return None
    source = f'[{ipaddress.IPv6Address(packet[8:24])}]'
    target = f'[{ipaddress.IPv6Address(packet[24:40])}]'
    size = struct.unpack_from('!H', packet, 4)[0]
    body = packet[IPV6_HEAD : IPV6_HEAD + size if size else len(packet)]
    if packet[6] != FRAGMENT or len(body) < FRAGMENT_HEAD:
        return Packet(packet[6], source, target, body)
    place, ident = struct.unpack_from('!HI', body, 2)
    piece = Piece(ident, place & 0xFFF8, bool(place & 1))
    whole = piece.offset == 0 and not piece.more
    return Packet(body[0], source, target, body[FRAGMENT_HEAD:], None if whole else piece)


@dataclass
class _Parts:
    at: float
    packet: Packet
    pieces: dict[int, bytes] = field(default_factory=dict)
    held: int = 0
    total: int | None = None

    def add(self, piece: Piece, body: bytes) -> None:
        if piece.offset not in self.pieces:
            self.pieces[piece.offset] = body
            self.held += len(body)
        if not piece.more:
            self.total = piece.offset + len(body)

    def start(self) -> bytes:
        """The bytes from the first one to the first gap."""
        out = bytearray()
        while body := self.pieces.get(len(out), b''):
            out += body
        return bytes(out)

    def joined(self, at: float, *, whole: bool) -> Joined:
        packet = self.packet._replace(body=self.start(), piece=None)
        return Joined(at, packet, len(self.pieces), whole)


class Joiner:
    def __init__(self) -> None:
        self._waiting: dict[tuple[str, str, int, int], _Parts] = {}
        self._late: list[_Parts] = []
        self._done: dict[tuple[str, str, int, int], _Parts] = {}  # the last of each number

    def add(self, at: float, packet: Packet) -> Joined | None:
        """The packet, or `None` while pieces of it are missing."""
        piece = packet.piece
        if piece is None:
            return Joined(at, packet)
        key = (packet.source, packet.target, packet.protocol, piece.ident)
        parts = self._waiting.get(key)
        if parts is not None and at - parts.at > GIVE_UP_S:
            self._late.append(parts)
            parts = None
        if parts is None:
            parts = self._waiting[key] = _Parts(at, packet)
        parts.add(piece, packet.body)
        if parts.total is None or parts.held < parts.total or len(parts.start()) != parts.total:
            return None
        self._done[key] = self._waiting.pop(key)
        return parts.joined(at, whole=True)

    def incomplete(self) -> list[Joined]:
        """What never got all its pieces, as far as its start goes. A piece captured twice, the
        second time after its packet was whole, is not one."""
        again = {
            key
            for key, x in self._waiting.items()
            if key in self._done and x.pieces.items() <= self._done[key].pieces.items()
        }
        waiting = [x for key, x in self._waiting.items() if key not in again]
        return [x.joined(x.at, whole=False) for x in (*self._late, *waiting)]
