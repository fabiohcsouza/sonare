"""How big a message is on the wire, and whether it fits in one IP packet."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sonare.diagnostics.findings import Finding
from sonare.i18n import t
from sonare.tools.body import wire_size

if TYPE_CHECKING:
    from collections.abc import Iterator

    from sonare.telephony.models import SipMsg

MTU = 1500
UDP_HEAD, IPV4_HEAD, IPV6_HEAD = 8, 20, 40
SAFE = 1300  # RFC 3261, 18.1.1: above it, TCP, when the MTU of the path is not known
LOOPBACK = ('127.', '[::1]', 'localhost')  # its MTU is far above any SIP message


def size_of(m: SipMsg) -> int:
    return m.size or wire_size(m.raw)


def text(m: SipMsg) -> str:
    """`~` when it comes from the text: a copy may have lost bytes."""
    shown = t('{n} bytes', n=size_of(m))
    parts = [shown if m.size else f'~{shown}']
    if m.fragments:
        parts.append(t('{n} IP fragments', n=m.fragments))
    return ' · '.join(parts)


def check(m: SipMsg) -> Iterator[Finding]:
    if m.transport.lower() != 'udp' or m.peer.startswith(LOOPBACK):
        return
    size = size_of(m)
    limit = MTU - UDP_HEAD - (IPV6_HEAD if m.peer.startswith('[') else IPV4_HEAD)
    advice = t('Use TCP, or offer fewer codecs to make it smaller.')
    if m.fragments and not m.whole:
        yield Finding(
            'destructive',
            t('Part of this message is missing: an IP fragment is not in the capture'),
            t('A firewall or router often drops fragments.') + f' {advice}',
            rule='fragment-missing',
        )
    elif m.fragments:
        yield Finding(
            'warning',
            t('{size} bytes over UDP, in {n} IP fragments', size=size, n=m.fragments),
            t('If one is lost, the whole message is lost.') + f' {advice}',
            rule='ip-fragments',
        )
    elif size > limit:
        yield Finding(
            'warning',
            t('{size} bytes over UDP: more than one packet of {mtu} holds', size=size, mtu=MTU),
            t('It goes in IP fragments, which some firewalls drop.') + f' {advice}',
            rule='udp-over-mtu',
        )
    elif size > SAFE:
        yield Finding(
            'warning',
            t('{size} bytes over UDP: it may be fragmented on the way', size=size),
            t('Above {safe} bytes, RFC 3261 asks for TCP.', safe=SAFE) + f' {advice}',
            rule='udp-large',
        )
