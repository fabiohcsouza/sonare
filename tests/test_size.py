"""The size of a message on the wire, the MTU check and the IP fragments of a capture."""

from __future__ import annotations

import socket
import struct
from dataclasses import replace

import pytest

from sonare.diagnostics import capture, export, pcap, size
from sonare.telephony import convert
from sonare.tools.body import wire_size
from test_check import OK, msg, sdp, texts
from test_diagnostics import _pcapng
from test_sipi import IAM, INVITE, captured, sipi

LEFT, RIGHT = ('10.0.0.1', 5060), ('10.0.0.2', 5060)


def padded(total: int, first: str = INVITE) -> bytes:
    """A SIP-I INVITE of exactly `total` bytes."""
    empty = len(sipi(first, IAM, sdp=True, more='X-Pad: \r\n'))
    return sipi(first, IAM, sdp=True, more=f'X-Pad: {"x" * (total - empty)}\r\n')


def fragments(payload: bytes, step: int = 1480, ident: int = 7) -> list[bytes]:
    """The IPv4 packets of a UDP datagram, cut every `step` bytes."""
    whole = pcap._packet(LEFT, RIGHT, payload)
    head, body = whole[:20], whole[20:]
    out = []
    for at in range(0, len(body), step):
        part = body[at : at + step]
        flags = (0x2000 if at + step < len(body) else 0) | at // 8
        sizes = struct.pack('!HHH', 20 + len(part), ident, flags)
        out.append(head[:2] + sizes + head[8:] + part)
    return out


def fragments6(payload: bytes, step: int = 1448) -> list[bytes]:
    body = struct.pack('!HHHH', 5060, 5060, 8 + len(payload), 0) + payload
    ends = b''.join(socket.inet_pton(socket.AF_INET6, x) for x in ('2001:db8::1', '2001:db8::2'))
    out = []
    for at in range(0, len(body), step):
        part = body[at : at + step]
        extra = struct.pack('!BBHI', 17, 0, at | (at + step < len(body)), 9)
        out.append(struct.pack('!IHBB', 6 << 28, 8 + len(part), 44, 64) + ends + extra + part)
    return out


def read(packets: list[bytes]):
    return capture.parse_pcap(_pcapng(packets))[0]


def test_the_size_counts_the_isup_in_bytes() -> None:
    wire = sipi(INVITE, IAM, sdp=True)

    (seen,), _ = capture.parse_pcap(captured((wire, True)))

    assert seen.size == len(wire) < len(seen.raw.replace('\n', '\r\n'))
    assert wire_size(seen.raw) == len(wire)  # a pasted copy gives the same
    assert size.text(seen) == f'{len(wire)} bytes'
    assert size.text(replace(seen, size=0)) == f'~{len(wire)} bytes'


def test_the_size_of_a_live_message_is_from_before_the_password_left() -> None:
    from simple_phone.core.sip import SipMessage

    head = 'REGISTER sip:pbx.test SIP/2.0\r\nAuthorization: Digest response="0123456789abcdef"\r\n'
    raw = f'{head}Content-Length: 5000\r\n\r\ncut short'

    seen = convert.sip(SipMessage('TX', 'UDP', '10.0.0.2:5060', raw, truncated=True))

    assert '0123456789abcdef' not in seen.raw
    assert seen.size == raw.index('\r\n\r\n') + 4 + 5000


@pytest.mark.parametrize('cut', [fragments, fragments6])
def test_fragments_are_joined_in_any_order(cut) -> None:
    wire = padded(4000)
    packets = cut(wire)

    (seen,) = read([*reversed(packets), packets[0]])  # and one of them captured twice

    assert (seen.size, seen.fragments, seen.whole) == (4000, 3, True)
    assert wire_size(seen.raw) == 4000
    assert '4000 bytes em UDP, em 3 fragmentos IP' in texts(seen)


def test_a_message_with_a_lost_fragment_still_shows_and_says_so() -> None:
    first, _, last = fragments(padded(4000))
    after = pcap._packet(RIGHT, LEFT, sipi('SIP/2.0 100 Trying', b''))

    seen, trying = read([first, last, after])

    assert (seen.method, trying.code) == ('INVITE', 100)
    assert (seen.size, seen.fragments, seen.whole) == (4000, 2, False)
    assert 'destructive: Falta parte desta mensagem' in texts(seen)


def test_a_number_used_again_much_later_is_another_message() -> None:
    first, second = fragments(padded(2000))
    filler = [pcap._packet(RIGHT, LEFT, b'\r\n')] * 70  # one packet a second

    assert [m.whole for m in read([first, *filler, second])] == [False]


@pytest.mark.parametrize(
    ('total', 'peer', 'transport', 'expected'),
    [
        (1300, '8.8.8.8:5060', 'udp', ''),
        (1301, '8.8.8.8:5060', 'udp', 'pode ser fragmentada'),
        (1472, '8.8.8.8:5060', 'udp', 'pode ser fragmentada'),
        (1473, '8.8.8.8:5060', 'udp', 'não cabe em um pacote de 1500'),
        (1452, '[2001:db8::2]:5060', 'udp', 'pode ser fragmentada'),
        (1453, '[2001:db8::2]:5060', 'udp', 'não cabe em um pacote de 1500'),
        (9000, '8.8.8.8:5060', 'tcp', ''),
        (9000, '127.0.0.1:5060', 'udp', ''),
    ],
)
def test_the_mtu_check(total: int, peer: str, transport: str, expected: str) -> None:
    found = texts(replace(msg(OK, sdp(), peer=peer, transport=transport), size=total))

    assert expected in found if expected else 'bytes' not in found


def test_a_live_message_with_bytes_that_are_not_utf8_is_read() -> None:
    from simple_phone.core.sip import SipMessage

    wire = sipi(INVITE, IAM, sdp=True, more='Subject: ').replace(
        b'Subject: ', b'Subject: Jo\xe3o\r\n'
    )
    raw = wire.decode('utf-8', 'surrogateescape')  # how simple-phone gives it

    seen = convert.sip(SipMessage('RX', 'UDP', '10.0.0.2:5060', raw))

    assert seen.size == len(wire)
    assert 'Subject: Jo\ufffdo' in seen.raw
    assert export.carried(seen) == ' (SDP, IAM)'
    assert pcap.sip_pcap([seen])
