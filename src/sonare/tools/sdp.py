"""SDP parser (RFC 4566) and the common problems it points out. Pure functions."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from sonare.i18n import t

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

DIRECTIONS = ('sendrecv', 'sendonly', 'recvonly', 'inactive')
# static payloads (RFC 3551) that usually come without rtpmap
STATIC = {
    '0': 'PCMU/8000',
    '3': 'GSM/8000',
    '4': 'G723/8000',
    '8': 'PCMA/8000',
    '9': 'G722/8000',
    '13': 'CN/8000',
    '18': 'G729/8000',
}
ORIGIN_FIELDS, MEDIA_FIELDS, CONNECTION_FIELDS = 6, 3, 3  # o=, m= (minimum) and c=
MAX_PORT = 65535
NOT_CODECS = ('telephone-event', 'cn', 'red', 'ulpfec', 'rtx')


@dataclass(frozen=True)
class Origin:
    user: str
    session_id: str
    version: str
    address: str


@dataclass(frozen=True)
class Format:
    payload: str
    name: str  # "PCMA/8000"; empty when dynamic and without rtpmap
    fmtp: str = ''


@dataclass(frozen=True)
class Media:
    kind: str  # audio, video, application...
    port: int
    proto: str  # RTP/AVP, RTP/SAVP, UDP/TLS/RTP/SAVPF...
    formats: tuple[Format, ...]
    connection: str | None = None  # the media's c=; None: the session's applies
    direction: str | None = None  # None: inherits from the session (default sendrecv)
    ptime: str | None = None
    candidates: tuple[str, ...] = ()  # a=candidate, without the prefix
    crypto: bool = False  # a=crypto (SDES) or a=fingerprint (DTLS-SRTP)


@dataclass(frozen=True)
class Sdp:
    origin: Origin | None
    session: str  # s=
    connection: str | None  # the session's c=
    direction: str | None
    media: tuple[Media, ...]
    errors: tuple[str, ...]  # lines that could not be understood
    crypto: bool = False  # a=fingerprint in the session applies to every media


def parse_sdp(text: str) -> Sdp:
    """Structures an SDP. A bad line goes to `errors`; text without `v=` raises `ValueError`."""
    lines = [line.strip() for line in text.replace('\r\n', '\n').split('\n') if line.strip()]
    if not lines or not lines[0].startswith('v='):
        raise ValueError(t('Does not look like SDP: the first line must be "v=0"'))
    head = Sdp(None, '', None, None, (), ())
    media: list[Media] = []
    errors: list[str] = []
    for line in lines[1:]:
        head, error = _line(head, media, line)
        if error:
            errors.append(error)
    secured = tuple(replace(m, crypto=m.crypto or head.crypto) for m in media)
    return replace(head, media=secured, errors=tuple(errors))


def _line(head: Sdp, media: list[Media], text: str) -> tuple[Sdp, str]:
    """Applies one line below `v=`; the second value is the problem with it, if any."""
    kind, eq, value = text.partition('=')
    if not eq or len(kind) != 1:
        return head, t('Invalid line: {line}', line=text[:60])
    try:
        if kind == 'm':
            media.append(_media(value))
        elif media:
            media[-1] = _media_line(media[-1], kind, value)
        else:
            head = _session_line(head, kind, value)
    except ValueError as exc:
        return head, t('{line}: {error}', line=text[:60], error=exc)
    return head, ''


def _session_line(head: Sdp, kind: str, value: str) -> Sdp:
    if kind == 'o':
        parts = value.split()
        if len(parts) != ORIGIN_FIELDS:
            raise ValueError(t('o= has six fields'))
        return replace(head, origin=Origin(parts[0], parts[1], parts[2], parts[5]))
    if kind == 's':
        return replace(head, session=value)
    if kind == 'c':
        return replace(head, connection=_connection(value))
    if kind == 'a' and value in DIRECTIONS:
        return replace(head, direction=value)
    if kind == 'a' and value.startswith('fingerprint:'):
        return replace(head, crypto=True)
    return head


def _media(value: str) -> Media:
    parts = value.split()
    if len(parts) < MEDIA_FIELDS:
        raise ValueError(t('m= needs a type, port and protocol'))
    port = parts[1].split('/', 1)[0]
    if not port.isdigit() or int(port) > MAX_PORT:
        raise ValueError(t('invalid port: {port}', port=parts[1]))
    formats = tuple(Format(pt, STATIC.get(pt, '')) for pt in parts[3:])
    return Media(parts[0], int(port), parts[2], formats)


def _media_line(m: Media, kind: str, value: str) -> Media:
    if kind == 'c':
        return replace(m, connection=_connection(value))
    return _attribute(m, value) if kind == 'a' else m


def _attribute(m: Media, value: str) -> Media:
    """An `a=` line of a media, without the prefix."""
    name, _, arg = value.partition(':')
    if value in DIRECTIONS:
        return replace(m, direction=value)
    if name == 'ptime':
        return replace(m, ptime=arg)
    if name == 'candidate':
        return replace(m, candidates=(*m.candidates, arg))
    if name in ('crypto', 'fingerprint'):
        return replace(m, crypto=True)
    if name in ('rtpmap', 'fmtp'):
        payload, _, rest = arg.partition(' ')
        if not rest:
            raise ValueError(t('a={name} has no value', name=name))
        field = 'name' if name == 'rtpmap' else 'fmtp'
        formats = tuple(
            replace(f, **{field: rest}) if f.payload == payload else f for f in m.formats
        )
        return replace(m, formats=formats)
    return m


def _connection(value: str) -> str:
    parts = value.split()
    if len(parts) != CONNECTION_FIELDS or parts[0] != 'IN':
        raise ValueError(t('c= is "IN IP4 address" or "IN IP6 address"'))
    return parts[2].split('/', 1)[0]  # strips the multicast TTL


# ---------------------------------------------------------------- common problems


def problems(sdp: Sdp, *, behind_nat: bool = False, codecs: Sequence[str] = ()) -> tuple[str, ...]:
    """What usually causes mute or one-way audio. `codecs`: the engine's ("PCMA/8000/1")."""
    found = located(sdp, behind_nat=behind_nat, codecs=codecs)
    return (*sdp.errors, *(text for text, _, _ in found))


def located(
    sdp: Sdp, *, behind_nat: bool = False, codecs: Sequence[str] = ()
) -> Iterator[tuple[str, str, int]]:
    """Each problem with the kind of line it is on ("m=", "c=") and the index of the media."""
    ours = {_codec(c) for c in codecs} - set(NOT_CODECS)
    for n, m in enumerate(sdp.media):
        label = t('Media {kind}', kind=m.kind)
        if m.port == 0:
            yield t('{label} with port 0: flow refused or disabled', label=label), 'm=', n
            continue
        if problem := _address_problem(m.connection or sdp.connection, behind_nat=behind_nat):
            yield f'{label}{problem}', 'c=', n
        yield from _codec_problem(label, m, ours, n)


def _codec_problem(label: str, m: Media, ours: set[str], n: int) -> Iterator[tuple[str, str, int]]:
    """No codec in common with the engine; only audio and only when the engine has codecs."""
    offered = {_codec(f.name) for f in m.formats if f.name} - set(NOT_CODECS)
    if m.kind != 'audio' or not ours or offered & ours:
        return
    names = ', '.join(sorted(offered)) or t('none recognized')
    yield (
        t(
            '{label} has no codec in common with the engine (offered: {names})',
            label=label,
            names=names,
        ),
        'm=',
        n,
    )


def _codec(name: str) -> str:
    return name.split('/', 1)[0].lower()


def _address_problem(address: str | None, *, behind_nat: bool) -> str:
    if address is None:
        return t(' has no address (c=) in the session or the media')
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return ''  # a DNS name: cannot tell
    if ip.is_unspecified:  # 0.0.0.0 ou ::
        return t(
            (': c={address} is hold-style old syntax (RFC 2543) or an address not known yet'),
            address=address,
        )
    if behind_nat and ip.is_private:
        return t(
            (
                ': private IP {address} in c= behind NAT; the other side cannot '
                'reach it (set up STUN, ICE or a public address)'
            ),
            address=address,
        )
    return ''
