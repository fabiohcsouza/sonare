"""The ISUP of a SIP-I message against the SIP around it."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from sonare.diagnostics.findings import Finding
from sonare.i18n import t
from sonare.tools import isup
from sonare.tools.sip import parse_uri

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from sonare.tools.isup import Found
    from sonare.tools.sip import SipMessage

ERROR, CANCELLED, NORMAL = 400, 487, 16
UNLISTED = 500  # what both standards give to a cause without a line of its own
Q1912 = {
    1: (404,), 5: (404,), 17: (486,), 18: (480,), 19: (480,), 20: (480,), 21: (480,), 22: (410,),
    25: (480,), 27: (502,), 28: (484,), 31: (480,), 34: (480, 486), 91: (404,), 102: (480,),
}  # fmt: skip
RFC3398 = {
    1: (404,), 2: (404,), 3: (404,), 17: (486,), 18: (408,), 19: (480,), 20: (480,),
    21: (403, 603), 22: (410, 301), 23: (410,), 26: (404,), 27: (502,), 28: (484,), 29: (501,),
    31: (480,), 34: (503,), 38: (503,), 41: (503,), 42: (503,), 47: (503,), 55: (403,),
    57: (403,), 58: (503,), 65: (488,), 70: (488,), 79: (501,), 87: (403,), 88: (503,),
    102: (504,),
}  # fmt: skip
_REASON = re.compile(r'Q\.850\s*;[^,]*?cause\s*=\s*(\d+)', re.I)


def expected(cause: int) -> list[int]:
    """The SIP codes a cause may become, by ITU-T Q.1912.5 and RFC 3398."""
    return sorted({*Q1912.get(cause, (UNLISTED,)), *RFC3398.get(cause, (UNLISTED,))})


def check(msg: SipMessage, raw: str, line_of: Callable[[str], int]) -> Iterator[Finding]:
    for found in isup.of(raw):
        if found.isup is None:
            yield Finding(
                'info',
                t('The ISUP cannot be read here'),
                t('It is binary, and copied text loses it. Open the .pcap.'),
                found.line,
                'isup-unreadable',
            )
            continue
        if found.isup.cut:
            yield Finding(
                'warning',
                t('The {name} ends before it should', name=found.name),
                t('Something cut the ISUP, or its version is not the ITU-T one.'),
                found.line,
                'isup-cut',
            )
        yield from _cause(msg, found, line_of)
        if msg.method == 'INVITE' and found.name == 'IAM':
            yield from _numbers(msg, found, line_of)


def _cause(msg: SipMessage, found: Found, line_of: Callable[[str], int]) -> Iterator[Finding]:
    cause = found.isup.cause if found.isup else None
    if cause is None or found.name != 'REL':
        return
    code = msg.code or 0
    if code >= ERROR and code != CANCELLED and cause != NORMAL and code not in expected(cause):
        yield Finding(
            'warning',
            t('The REL has cause {cause}, but the answer is {code}',
              cause=isup.cause_text(cause), code=code),
            t('Expected {codes} (Q.1912.5 and RFC 3398). The caller hears or logs another reason.',
              codes=t(' or ').join(map(str, expected(cause)))),
            found.line,
            'isup-cause',
        )  # fmt: skip
    said = _REASON.search(', '.join(v for n, v in msg.headers if n.lower() == 'reason'))
    if said and int(said[1]) != cause:
        yield Finding(
            'warning',
            t('The Reason says cause {said}, the REL says {cause}', said=said[1], cause=cause),
            t('Each side of the gateway will log a different reason.'),
            line_of('Reason'),
            'isup-reason',
        )


def _user(address: str | None) -> str:
    """The digits of the user of a URI; empty for a name."""
    try:
        user = (parse_uri(address or '').user or '').partition(';')[0]
    except ValueError:
        return ''
    digits = re.sub(r'[+().\- ]', '', user)
    return digits if digits.isdecimal() else ''


def _same(one: str, other: str) -> bool:
    """Equal, or one is the other with a country, area or carrier code before it."""
    return one.endswith(other) or other.endswith(one)


def _numbers(msg: SipMessage, found: Found, line_of: Callable[[str], int]) -> Iterator[Finding]:
    iam = found.isup
    if iam is None:
        return
    uri = _user(msg.uri)
    if uri and iam.called and not _same(uri, iam.called):
        yield Finding(
            'warning',
            t('The IAM calls {isup}, the URI {sip}', isup=iam.called, sip=uri),
            t('The switch routes by the IAM: the call may reach another number.'),
            0,
            'isup-called',
        )
    header = 'From' if msg.header('P-Asserted-Identity') is None else 'P-Asserted-Identity'
    caller = _user(msg.header(header))
    if caller and iam.calling and not _same(caller, iam.calling):
        yield Finding(
            'warning',
            t('The caller is {isup} in the IAM and {sip} in the {header}',
              isup=iam.calling, sip=caller, header=header),
            t('In SIP-I the caller of the IAM is usually the one that counts.'),
            line_of(header),
            'isup-caller',
        )  # fmt: skip
