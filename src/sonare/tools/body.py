"""The body of a SIP message by its parts: one, or several in a multipart (SDP and ISUP in SIP-I).

ISUP is binary. `readable` turns a message from the network into text with the ISUP in hexadecimal,
which is how the rest of Sonare keeps it; `packed` goes back to the bytes.
"""

from __future__ import annotations

import re
from typing import NamedTuple

_TYPE = re.compile(r'^(?:content-type|c)[ \t]*:[ \t]*(.*)$', re.I | re.M)
_FOLD = re.compile(r'\n[ \t]+')
_BOUNDARY = re.compile(r'boundary\s*=\s*(?:"([^"]+)"|([^\s;]+))', re.I)
_BOUNDARY_BYTES = re.compile(rb'boundary\s*=\s*(?:"([^"\r\n]+)"|([^\s;]+))', re.I)
_LENGTH = re.compile(r'^(?:content-length|l)[ \t]*:[ \t]*(\d+)[ \t]*$', re.I | re.M)
_HEX = re.compile(r'\s*(?:[0-9a-f]{2}[\s:]*)+', re.I)
_ISUP = rb'^((?:content-type|c)[ \t]*:[ \t]*application/isup\b.*?\r?\n\r?\n)(.*?)(?=\r?\n--%s|\Z)'


class Part(NamedTuple):
    type: str  # the whole Content-Type, in lower case
    text: str
    line: int  # where it starts, counted from the first line of the message


def boundary_of(text: str) -> str:
    found = _BOUNDARY.search(text)
    return str(found[1] or found[2]) if found else ''


def _content_type(head: list[str]) -> str:
    found = _TYPE.search(_FOLD.sub(' ', '\n'.join(head)))
    return str(found[1]).strip() if found else ''


def _blank(lines: list[str], start: int, end: int) -> int:
    """The first blank line; `end` without one."""
    return next((n for n in range(start, end) if not lines[n].strip()), end)


def parts(raw: str) -> list[Part]:
    """The parts of a message's body. Empty when it has none."""
    lines = raw.replace('\r\n', '\n').split('\n')
    start = _blank(lines, 1, len(lines)) + 1
    if not ''.join(lines[start:]).strip():
        return []
    kind = _content_type(lines[1:start])
    boundary = boundary_of(kind) if kind.lower().startswith('multipart/') else ''
    if not boundary:
        return [Part(kind.lower(), '\n'.join(lines[start:]), start)]
    mark = f'--{boundary}'
    cuts = [n for n in range(start, len(lines)) if lines[n].rstrip() in (mark, f'{mark}--')]
    found: list[Part] = []
    for n, cut in enumerate(cuts):
        if lines[cut].rstrip() != mark:
            break
        end = cuts[n + 1] if n + 1 < len(cuts) else len(lines)
        body = _blank(lines, cut + 1, end) + 1
        inner = _content_type(lines[cut + 1 : body]).lower()
        found.append(Part(inner, '\n'.join(lines[body:end]), body))
    return found


def from_hex(text: str) -> bytes | None:
    """The bytes written in hexadecimal; `None` when the text is something else."""
    return bytes.fromhex(re.sub(r'[\s:]', '', text)) if _HEX.fullmatch(text) else None


def _isup(message: bytes) -> re.Pattern[bytes]:
    found = _BOUNDARY_BYTES.search(message)
    mark = re.escape(found[1] or found[2]) if found else b'(?!)'  # none: only the end closes it
    return re.compile(_ISUP % mark, re.I | re.M | re.S)


def readable(message: bytes) -> str:
    """The text of a message from the network, with each ISUP body in hexadecimal."""
    if b'application/isup' in message.lower():
        message = _isup(message).sub(lambda m: m[1] + m[2].hex(' ').encode(), message)
    return message.decode('utf-8', 'replace')


def packed(raw: str) -> bytes:
    """The bytes of a message whose ISUP bodies are in hexadecimal."""

    def back(m: re.Match[bytes]) -> bytes:
        data = from_hex(m[2].decode('utf-8', 'replace'))
        return bytes(m[0] if data is None else m[1] + data)

    message = raw.encode('utf-8', 'surrogateescape')
    return _isup(message).sub(back, message) if b'application/isup' in message.lower() else message


def wire_size(raw: str, *, by_header: bool = False) -> int:
    """The bytes a message takes on the network, from its text. `by_header`: the body has what the
    Content-Length says, even if the text of it was cut."""
    head, _, body = raw.replace('\r\n', '\n').partition('\n\n')
    start = head.strip('\n') + '\n\n'
    said = _LENGTH.search(head) if by_header else None
    text = start if said else start + body
    size = len(packed(text.replace('\n', '\r\n')))
    return size + int(said[1]) if said else size
