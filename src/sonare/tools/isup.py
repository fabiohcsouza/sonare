"""ISUP inside SIP (SIP-I and SIP-T): the message, its numbers, category and cause.

Read by ITU-T Q.763, whose 1992, 1997 and later versions keep the same layout; ANSI ISUP has
another one, so only its message is named. In SIP it starts at the message type (RFC 3204, 3.1).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

from sonare.i18n import t
from sonare.tools import body

CALLED, CALLING, CAUSE, SUBSEQUENT, GENERIC = 0x04, 0x0A, 0x12, 0x05, 0xC0
HOPS = 0x3D
LAYOUT = {  # name, size of the fixed part, parameters of the variable part
    0x01: ('IAM', 5, (CALLED,)),
    0x02: ('SAM', 0, (SUBSEQUENT,)),
    0x06: ('ACM', 2, ()),
    0x07: ('CON', 2, ()),
    0x09: ('ANM', 0, ()),
    0x0C: ('REL', 0, (CAUSE,)),
    0x0D: ('SUS', 1, ()),
    0x0E: ('RES', 1, ()),
    0x10: ('RLC', 0, ()),
    0x2C: ('CPG', 1, ()),
}
OTHERS = {  # named only
    0x03: 'INR', 0x04: 'INF', 0x05: 'COT', 0x08: 'FOT', 0x1F: 'FAR', 0x20: 'FAA', 0x21: 'FRJ',
    0x2D: 'USR', 0x2F: 'CFN', 0x32: 'NRM', 0x33: 'FAC', 0x36: 'IDR', 0x37: 'IRS', 0x38: 'SGM',
    0x40: 'LOP', 0x41: 'APM', 0x42: 'PRI',
}  # fmt: skip
NUMBERS = {
    CALLED: t('Called number'),
    SUBSEQUENT: t('Subsequent number'),
    CALLING: t('Calling number'),
    0x0B: t('Redirecting number'),
    0x0C: t('Redirection number'),
    0x21: t('Connected number'),
    0x28: t('Original called number'),
    0x3F: t('Location number'),
    GENERIC: t('Generic number'),
}
NO_PRESENTATION = (CALLED, SUBSEQUENT, 0x0C)
NO_SCREENING = (*NO_PRESENTATION, 0x0B, 0x28)  # those bits are spare
NATURE = {
    1: t('subscriber'),
    2: t('unknown nature'),
    3: t('national'),
    4: t('international'),
    5: t('network-specific'),
}
PRESENTATION = {1: t('presentation restricted'), 2: t('address not available')}
SCREENING = {
    0: t('user provided, not verified'),
    1: t('user provided, verified'),
    2: t('user provided, verification failed'),
    3: t('network provided'),
}
CATEGORY = {
    0x00: t('unknown'),
    0x09: t('national operator'),
    0x0A: t('ordinary subscriber'),
    0x0B: t('priority subscriber'),
    0x0C: t('data call'),
    0x0D: t('test call'),
    0x0F: t('payphone'),
}
NATIONAL_CATEGORY = range(0xE0, 0xFF)
MEDIUM = {0: t('speech'), 2: t('64 kbit/s unrestricted'), 3: t('3.1 kHz audio')}
CHARGE = {0: t('no indication'), 1: t('no charge'), 2: t('charge')}
CALLED_STATUS = {0: t('no indication'), 1: t('subscriber free'), 2: t('connect when free')}
EVENT = {
    1: t('alerting'),
    2: t('progress'),
    3: t('in-band information available'),
    4: t('forwarded on busy'),
    5: t('forwarded on no reply'),
    6: t('forwarded always'),
}
LOCATION = {
    0: t('user'),
    1: t('private network, local user'),
    2: t('public network, local user'),
    3: t('transit network'),
    4: t('public network, remote user'),
    5: t('private network, remote user'),
    7: t('international network'),
    10: t('beyond an interworking point'),
}
CAUSES = {  # Q.850
    1: t('unallocated number'),
    2: t('no route to the transit network'),
    3: t('no route to the destination'),
    16: t('normal clearing'),
    17: t('user busy'),
    18: t('no user responding'),
    19: t('no answer from the user'),
    20: t('subscriber absent'),
    21: t('call rejected'),
    22: t('number changed'),
    27: t('destination out of order'),
    28: t('incomplete or invalid number'),
    31: t('normal, unspecified'),
    34: t('no circuit available'),
    38: t('network out of order'),
    41: t('temporary failure'),
    42: t('equipment congestion'),
    47: t('resource unavailable'),
    50: t('facility not subscribed'),
    57: t('bearer capability not authorized'),
    58: t('bearer capability not available now'),
    63: t('service not available'),
    65: t('bearer capability not implemented'),
    79: t('service not implemented'),
    88: t('incompatible destination'),
    102: t('timer expired'),
    111: t('protocol error'),
    127: t('interworking, unspecified'),
}
# ISUP cause (Q.850) to the SIP statuses it becomes (RFC 3398, table 2): checked against a REL
# here, and read the other way round to build one (isup_encode)
RFC3398 = {
    1: (404,), 2: (404,), 3: (404,), 17: (486,), 18: (408,), 19: (480,), 20: (480,),
    21: (403, 603), 22: (410, 301), 23: (410,), 26: (404,), 27: (502,), 28: (484,), 29: (501,),
    31: (480,), 34: (503,), 38: (503,), 41: (503,), 42: (503,), 47: (503,), 55: (403,),
    57: (403,), 58: (503,), 65: (488,), 70: (488,), 79: (501,), 87: (403,), 88: (503,),
    102: (504,),
}  # fmt: skip


@dataclass(frozen=True)
class Isup:
    name: str  # IAM, ACM, REL…
    rows: tuple[tuple[str, str], ...] = ()
    called: str = ''
    calling: str = ''
    cause: int | None = None
    cut: bool = False  # ended before what it announced


class Found(NamedTuple):
    line: int  # of the message
    type: str
    isup: Isup | None  # `None`: the bytes were lost, as in text copied from a screen

    @property
    def name(self) -> str:
        return self.isup.name if self.isup else 'ISUP'


@lru_cache(maxsize=512)
def of(raw: str) -> tuple[Found, ...]:
    """Each ISUP a SIP message carries."""
    if 'application/isup' not in raw.lower():
        return ()
    found: list[Found] = []
    for part in body.parts(raw):
        if part.type.startswith('application/isup'):
            data = body.from_hex(part.text)
            isup = decode(data, ansi='ansi' in part.type) if data is not None else None
            found.append(Found(part.line, part.type, isup))
    return tuple(found)


def cause_text(cause: int) -> str:
    return f'{cause} · {CAUSES[cause]}' if cause in CAUSES else str(cause)


def decode(data: bytes, *, ansi: bool = False) -> Isup:
    """A message from its type code on. What it can read of a cut one comes with `cut`."""
    if not data:
        return Isup('ISUP', cut=True)
    kind = data[0]
    if ansi or kind not in LAYOUT:
        return Isup(LAYOUT.get(kind, ('',))[0] or OTHERS.get(kind, f'ISUP 0x{kind:02X}'))
    name, fixed, _ = LAYOUT[kind]
    rows = _fixed(name, data[1 : 1 + fixed])
    found, cut = _parameters(data, kind)
    values = {}
    for code, value in found:
        label, text = _parameter(code, value)
        rows.append((label, text))
        values.setdefault(code, value)
    cause = _cause(values.get(CAUSE, b''))
    return Isup(
        name,
        tuple(rows),
        called=_digits(values.get(CALLED, b'')),
        calling=_digits(values.get(CALLING, b'')),
        cause=cause[0] if cause else None,
        cut=cut or len(data) < 1 + fixed,
    )


def _parameters(data: bytes, kind: int) -> tuple[list[tuple[int, bytes]], bool]:
    """Code and value of each parameter, and if the message ended before one did."""
    _, fixed, variable = LAYOUT[kind]
    at = 1 + fixed
    found: list[tuple[int, bytes]] = []
    for code in variable:
        start = at + data[at] if at < len(data) else len(data)
        if (value := _value(data, start)) is None:
            return found, True
        found.append((code, value))
        at += 1
    if at >= len(data):
        return found, True
    if not data[at]:
        return found, False
    optional, cut = _optional(data, at + data[at])
    found.extend(optional)
    return found, cut


def _value(data: bytes, start: int) -> bytes | None:
    """The parameter at `start`: its length octet and value; `None` when the message is cut."""
    if start >= len(data) or start + 1 + data[start] > len(data):
        return None
    return data[start + 1 : start + 1 + data[start]]


def _optional(data: bytes, at: int) -> tuple[list[tuple[int, bytes]], bool]:
    """The optional parameters and if the message ended before one did."""
    found: list[tuple[int, bytes]] = []
    while at < len(data) and data[at]:
        value = _value(data, at + 1)
        if value is None:
            return found, True
        found.append((data[at], value))
        step = 2 + int(data[at + 1])
        at += step
    return found, at >= len(data)


def _named(names: dict[int, str], value: int) -> str:
    return names.get(value, f'0x{value:02X}')


def _fixed(name: str, data: bytes) -> list[tuple[str, str]]:
    if name == 'IAM' and len(data) == LAYOUT[0x01][1]:
        category = _named(CATEGORY, data[3])
        if data[3] in NATIONAL_CATEGORY:
            category = t('national use ({code})', code=category)
        return [(t('Category'), category), (t('Medium'), _named(MEDIUM, data[4]))]
    if name in ('ACM', 'CON') and data:
        return [
            (t('Charge'), _named(CHARGE, data[0] & 3)),
            (t('Called party'), _named(CALLED_STATUS, data[0] >> 2 & 3)),
        ]
    if name == 'CPG' and data:
        return [(t('Event'), _named(EVENT, data[0] & 0x7F))]
    return []


def _parameter(code: int, value: bytes) -> tuple[str, str]:
    if code in NUMBERS:
        return NUMBERS[code], _number(code, value)
    if code == CAUSE and (cause := _cause(value)):
        return t('Cause'), f'{cause_text(cause[0])} · {_named(LOCATION, cause[1])}'
    if code == HOPS and value:
        return t('Hop counter'), str(value[0] & 0x1F)
    return t('Parameter 0x{code:02X}', code=code), value.hex(' ')


def _digits(value: bytes) -> str:
    """The digits after the two octets that describe them; the ST signal (F) stays out."""
    pairs = ''.join(f'{x & 15:X}{x >> 4:X}' for x in value[2:])
    if value and value[0] & 0x80:  # odd: the last half is filler
        pairs = pairs[:-1]
    return pairs.rstrip('F')


def _number(code: int, value: bytes) -> str:
    if code == GENERIC:
        value = value[1:]  # its first octet says what the number is for
    if code == SUBSEQUENT:
        value = value[:1] + b'\0' + value[1:]  # it has no numbering plan octet
    if len(value) < 2:
        return value.hex(' ')
    notes = [_digits(value)]
    if code != SUBSEQUENT:
        notes.append(_named(NATURE, value[0] & 0x7F))
    if code not in NO_PRESENTATION:
        notes.append(PRESENTATION.get(value[1] >> 2 & 3, ''))
    if code not in NO_SCREENING:
        notes.append(SCREENING[value[1] & 3])
    return ' · '.join(x for x in notes if x)


def _cause(value: bytes) -> tuple[int, int] | None:
    """Cause and location."""
    if len(value) < 2:
        return None
    at = 1 if value[0] & 0x80 else 2  # without the extension bit a "recommendation" octet follows
    return (value[at] & 0x7F, value[0] & 15) if at < len(value) else None
