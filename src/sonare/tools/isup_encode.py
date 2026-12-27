"""Encode ISUP messages as bytes, from the message type on (RFC 3204, 3.1).

The layout follows ITU-T Q.763 (1997), which shares its structure with 1992
and later versions. No MTP routing label or CIC: the result is the ISUP body
as carried inside SIP (SIP-I).
"""

from __future__ import annotations

from sonare.tools.isup import CALLING, HOPS, RFC3398

# -- the IAM's fixed part (Q.763, 3.2): nature of connection, forward call indicators, category,
# transmission medium --

_NCI_PLAIN = 0x00  # no satellite, no continuity check, no interworking
_FCI_NATIONAL = (0x00, 0x00)  # national call, no end-to-end signalling, ISUP not all the way
CAT_ORDINARY = 0x0A
MED_3KHZ = 0x03

_EVENT_ALERTING = 1
_CAUSE_NORMAL = 16
_LOCATION_REMOTE = 4  # public network, remote user: what the project's REL vectors carry
_LOCATION_USER = 0
_PLAN_ISDN = 0x01  # E.164


# -- BCD and number encoding (matching the decoder's nibble-swap) --


def _bcd_encode(digits: str) -> bytes:
    """Digits as BCD bytes, lower nibble first, odd count padded with 0."""
    if not digits or not digits.isdecimal():
        raise ValueError('digits must be a decimal string')
    odd = len(digits) % 2
    padded = digits + ('0' if odd else '')  # filler, Q.763 3.9
    return bytes(
        (int(padded[i], 16) & 0xF) | ((int(padded[i + 1], 16) & 0xF) << 4)
        for i in range(0, len(padded), 2)
    )


def _number_param(
    nature: int, digits: str, *, plan: int = 0, presentation: int = 0, screening: int = 0
) -> bytes:
    """The value of a called (numbering plan) or calling (presentation, screening) number."""
    odd = len(digits) % 2
    nature_byte = (nature & 0x7F) | (0x80 if odd else 0x00)
    second_byte = ((plan & 7) << 4) | ((presentation & 3) << 2) | (screening & 3)
    return bytes((nature_byte, second_byte)) + _bcd_encode(digits)


# -- message building --


def _message(
    mtype: int,
    fixed: bytes,
    mandatory: list[bytes],
    optional: list[tuple[int, bytes]] | None = None,
) -> bytes:
    """A complete ISUP message: type + fixed + mandatory variable + optional."""
    # Each mandatory variable parameter gets a 1-byte length prefix; the
    # pointer targets that length byte (Q.763, 1.2).
    np = len(mandatory)
    ptr_base = 1 + len(fixed)  # where the first pointer byte is
    values_start = ptr_base + np + 1  # after all pointers + optional-pointer
    pointers = bytearray()
    at = values_start
    for val in mandatory:
        pointers.append(at - (ptr_base + len(pointers)))
        at += 1 + len(val)  # length byte + value
    if optional is not None:
        pointers.append(at - (ptr_base + len(pointers)))
    else:
        pointers.append(0)
    variable = bytes(pointers)
    for val in mandatory:
        variable += bytes((len(val),)) + val

    # optional part: code, length, value; terminated by 0x00.
    opt_bytes = bytearray()
    if optional is not None:
        for code, value in optional:
            opt_bytes.append(code)
            opt_bytes.append(len(value))
            opt_bytes += value
        opt_bytes.append(0)

    return bytes((mtype,)) + fixed + variable + bytes(opt_bytes)


# -- message constructors --


def iam(
    called: str,
    calling: str = '',
    *,
    category: int = CAT_ORDINARY,
    medium: int = MED_3KHZ,
    nature_called: int = 3,  # national
    nature_calling: int = 3,
    presentation: int = 0,  # allowed
    screening: int = 0,  # user provided, not verified
    hop: int | None = None,
) -> bytes:
    """IAM, with the called number (mandatory) and calling (optional)."""
    fixed = bytes((_NCI_PLAIN, *_FCI_NATIONAL, category, medium))
    called_val = _number_param(nature_called, called, plan=_PLAN_ISDN)
    optional: list[tuple[int, bytes]] = []
    if calling:
        calling_val = _number_param(
            nature_calling, calling, plan=_PLAN_ISDN, presentation=presentation, screening=screening
        )
        optional.append((CALLING, calling_val))
    if hop is not None:
        optional.append((HOPS, bytes((hop & 0x1F,))))
    return _message(0x01, fixed, [called_val], optional or None)


def acm(
    *,
    charge: int = 0,
    called_status: int = 1,  # subscriber free
) -> bytes:
    """ACM: charge and called party status."""
    fixed = bytes(((called_status & 3) << 2 | (charge & 3), 0x00))
    return _message(0x06, fixed, [])


def anm() -> bytes:
    """ANM (answer)."""
    return _message(0x09, b'', [])


def cpg(event: int = _EVENT_ALERTING) -> bytes:
    """CPG: event 1 (alerting), 2 (progress), etc."""
    return _message(0x2C, bytes((event & 0x7F,)), [])


def rel(cause: int = _CAUSE_NORMAL, location: int = _LOCATION_REMOTE) -> bytes:
    """REL with a cause value and location."""
    cause_val = bytes((0x80 | (location & 0x0F), cause & 0x7F))
    return _message(0x0C, b'', [cause_val])


def rlc() -> bytes:
    """RLC (release complete)."""
    return _message(0x10, b'', [])


# -- SIP-I headers of the body (RFC 3204, 4) --

CONTENT_TYPE = 'application/ISUP;version=itu-t92+'  # Q.763 of 1992 and later, 1997 included
CONTENT_DISPOSITION = 'signal;handling=optional'  # a side without ISUP still takes the call


# -- SIP status to ISUP cause: RFC 3398 the other way round --

# The first cause of each SIP code is the one sent (as a table read from the top); 400, 500 and
# 487 have no line of their own.
_CAUSE_OF = {487: 16}
for _cause, _codes in RFC3398.items():
    for _code in _codes:
        _CAUSE_OF.setdefault(_code, _cause)
_CAUSE_OF |= {400: 41, 500: 41}


def sip_to_isup_cause(sip_code: int) -> int:
    """The ISUP cause a SIP status becomes; 31 (normal, unspecified) when none is listed."""
    return _CAUSE_OF.get(sip_code, 31)
