"""What is wrong with each message of a trace, and what an error answer means."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from sonare.diagnostics import negotiation, rules, sipi, size
from sonare.diagnostics.findings import AUTH_CODES, FAILED, Finding, is_address, is_private
from sonare.i18n import t
from sonare.tools import codes
from sonare.tools.body import packed
from sonare.tools.sdp import NOT_CODECS, Media, Sdp, located, parse_sdp
from sonare.tools.sip import COMPACT, SipMessage, parse_message, parse_uri

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from sonare.telephony.models import SipMsg

REQUIRED = ('Via', 'From', 'To', 'Call-ID', 'CSeq')  # RFC 3261, 8.1.1 and 8.2.6
REDIRECT, CANCELLED, NOT_ALLOWED, BAD_EXTENSION = 300, 487, 405, 420
STREAMS = ('tcp', 'tls')  # Content-Length is what separates the messages there
SPARE_BYTES = 4  # blank lines at the end of the body, which a copy loses
REACHED_BY_CONTACT = ('INVITE', 'REGISTER', 'SUBSCRIBE')
TONES = ('destructive', 'warning', 'info')
ANSWERS = {  # what may answer each direction (RFC 3264, 6.1); anything answers sendrecv
    'sendonly': ('recvonly', 'inactive'),
    'recvonly': ('sendonly', 'inactive'),
    'inactive': ('inactive',),
}
_BRANCH = re.compile(r';\s*branch=([^;\s,]+)', re.I)
_RECEIVED = re.compile(r';\s*received=\[?([^;\s,\]]+)', re.I)
_SENT_BY = re.compile(r'^SIP\s*/\s*2\.0\s*/\s*\w+\s+(\[[^\]]+\]|[^;:\s,]+)', re.I)
_CSEQ = re.compile(r'\d+\s+(\S+)')
_CAUSE = re.compile(r'cause\s*=\s*(\d+)', re.I)
_QUOTED = re.compile(r'"([^"]*)"')


@dataclass(frozen=True)
class Read:
    """A message and its text by lines, to say on which line a problem is."""

    seen: SipMsg
    msg: SipMessage
    lines: tuple[str, ...]

    def line(self, header: str) -> int:
        for n, text in enumerate(self.lines[1:], 1):
            if not text.strip():
                break
            name = text.partition(':')[0].strip()
            if COMPACT.get(name.lower(), name).lower() == header.lower():
                return n
        return -1

    @property
    def answers_invite(self) -> bool:
        return self.msg.code is not None and self.seen.cseq.upper().endswith('INVITE')

    @property
    def accepted_invite(self) -> bool:
        return self.answers_invite and (self.msg.code or 0) // 100 == 2


@lru_cache(maxsize=4)
def check(
    messages: tuple[SipMsg, ...],
    codecs: tuple[str, ...],
    own: tuple[rules.Rule, ...] = (),
    muted: frozenset[str] = frozenset(),
) -> tuple[tuple[Finding, ...], ...]:
    """The findings of each message, the worst first. `own`: the user's rules; `muted`: the
    built-in ones they turned off."""
    found: list[list[Finding]] = [list(_message(m, codecs, own)) for m in messages]
    place = {id(m): n for n, m in enumerate(messages)}
    dialogs: dict[str, list[SipMsg]] = {}
    for m in messages:
        dialogs.setdefault(m.call_id, []).append(m)
    for dialog in dialogs.values():
        _pair(dialog, found, place)
    return tuple(
        tuple(sorted((f for f in x if f.rule not in muted), key=lambda f: TONES.index(f.tone)))
        for x in found
    )


def _pair(dialog: Sequence[SipMsg], found: list[list[Finding]], place: dict[int, int]) -> None:
    """The findings of each offer and answer of a dialog, into `found` by message."""
    for exchange in negotiation.exchanges(dialog):
        offer, first = _sdp_of(exchange.offer)
        if offer is None:
            continue
        found[place[id(exchange.offer)]] += _no_dtmf(offer, first)
        if exchange.answer is not None:
            answer, start = _sdp_of(exchange.answer)
            if answer is not None:
                found[place[id(exchange.answer)]] += _compare(offer, answer, start)


def flagged(found: Sequence[Finding]) -> bool:
    """Worth a mark on the ladder. An error answer (line 0) has a red arrow already."""
    # a user rule (no key) may point at line 0 too: the first line
    return any(f.tone != 'info' and (f.line != 0 or not f.rule) for f in found)


def check_sdp(text: str, codecs: tuple[str, ...]) -> list[Finding]:
    """An SDP on its own; `ValueError` when it is not one."""
    sdp = parse_sdp(text)
    lines = tuple(text.replace('\r\n', '\n').split('\n'))
    return [*_sdp(sdp, lines, None, codecs), *_no_dtmf(sdp, lines)]


# ---------------------------------------------------------------- one message


def _message(
    seen: SipMsg, codecs: tuple[str, ...], own: tuple[rules.Rule, ...]
) -> Iterator[Finding]:
    text = seen.raw.replace('\r\n', '\n')
    try:
        msg = parse_message(text)
    except ValueError as exc:
        yield Finding('destructive', str(exc))
        return
    read = Read(seen, msg, tuple(text.split('\n')))
    yield from _answer(read)
    for error in msg.errors:
        yield Finding('warning', error, rule='bad-line')
    yield from rules.findings(own, read)
    yield from _headers(read)
    yield from _length(read)
    yield from size.check(seen)
    yield from _nat(read)
    yield from sipi.check(msg, text, read.line)
    if msg.sdp is not None:
        outside = not is_private(seen.peer) if is_address(seen.peer) else None
        yield from _sdp(msg.sdp, read.lines, outside, codecs)


def _headers(read: Read) -> Iterator[Finding]:
    msg = read.msg
    wanted = [*REQUIRED]
    if msg.method is not None:
        wanted.append('Max-Forwards')
    if msg.method == 'INVITE' or read.accepted_invite:
        wanted.append('Contact')
    if missing := [name for name in wanted if msg.header(name) is None]:
        yield Finding(
            'warning',
            t('Missing: {names}', names=', '.join(missing)),
            t('These headers are mandatory here; the other side may refuse the message.'),
            rule='missing-headers',
        )
    yield from _cseq(read)
    if msg.method is not None:
        yield from _request(read)


def _cseq(read: Read) -> Iterator[Finding]:
    msg = read.msg
    cseq = msg.header('CSeq')
    if cseq is not None:
        number = _CSEQ.fullmatch(cseq)
        if number is None:
            yield Finding(
                'warning',
                t('CSeq is not a number and a method'),
                line=read.line('CSeq'),
                rule='cseq-format',
            )
        elif msg.method is not None and number.group(1) != msg.method:
            yield Finding(
                'warning',
                t(
                    'CSeq says {cseq}, but this is {method}',
                    cseq=number.group(1),
                    method=msg.method,
                ),
                t('The other side answers 400 or drops it.'),
                read.line('CSeq'),
                'cseq-method',
            )


def _request(read: Read) -> Iterator[Finding]:
    msg = read.msg
    via = msg.header('Via') or ''
    branch = _BRANCH.search(via)
    if via and (branch is None or not branch.group(1).startswith('z9hG4bK')):
        yield Finding(
            'warning',
            t('The branch of the Via does not start with z9hG4bK'),
            t('Old SIP (RFC 2543): answers and repeated messages may not be matched.'),
            read.line('Via'),
            'via-branch',
        )
    if msg.header('Max-Forwards') == '0':
        yield Finding(
            'warning',
            t('Max-Forwards reached 0'),
            t('The next proxy refuses it with 483. Look for a loop in the routes.'),
            read.line('Max-Forwards'),
            'max-forwards',
        )


def _length(read: Read) -> Iterator[Finding]:
    said = read.msg.header('Content-Length')
    if said is None:
        if read.seen.transport.lower() in STREAMS:
            yield Finding(
                'warning',
                t('No Content-Length over {transport}', transport=read.seen.transport.upper()),
                t('The other side cannot tell where the message ends.'),
                rule='content-length-missing',
            )
        return
    line = read.line('Content-Length')
    if not said.isdecimal():
        yield Finding(
            'warning', t('Content-Length is not a number'), line=line, rule='content-length'
        )
        return
    text = '\n'.join(read.lines).rstrip('\n')
    sizes = {  # pasted text loses CR, and ISUP is kept in hexadecimal
        len(packed(x).partition(blank)[2])
        for x, blank in ((text, b'\n\n'), (text.replace('\n', '\r\n'), b'\r\n\r\n'))
    }
    if not any(size <= int(said) <= size + SPARE_BYTES for size in sizes):
        yield Finding(
            'warning',
            t('Content-Length says {said}, the body has {size}', said=said, size=max(sizes)),
            t('Something cut or changed the message. In pasted text, it may be the copy.'),
            line,
            'content-length',
        )


def _nat(read: Read) -> Iterator[Finding]:
    yield from _via_nat(read)
    yield from _contact_private(read)


def _via_nat(read: Read) -> Iterator[Finding]:
    """The Via left one address and came back with another: a router rewrote it."""
    via = read.msg.header('Via') or ''
    sent, received = _SENT_BY.match(via), _RECEIVED.search(via.partition(',')[0])
    if (
        sent
        and received
        and is_address(host := sent.group(1).strip('[]'))
        and (host != received.group(1))
    ):
        yield Finding(
            'info',
            t(
                'NAT on the way: sent as {sent}, seen as {seen}',
                sent=host,
                seen=received.group(1),
            ),
            t('Usual behind a router. If audio or incoming calls fail, set up STUN or ICE.'),
            read.line('Via'),
            'via-nat',
        )


def _contact_private(read: Read) -> Iterator[Finding]:
    """A Contact that the other side needs to reach us, with a private address."""
    msg, peer = read.msg, read.seen.peer
    if not is_address(peer) or is_private(peer):
        return
    # with a Record-Route the next requests go to the proxy, not to the Contact
    routed = not read.seen.outgoing and msg.header('Record-Route') is not None
    reached = msg.method in REACHED_BY_CONTACT or read.accepted_invite
    if routed or not reached:
        return
    try:
        host = parse_uri(msg.header('Contact') or '').host
    except ValueError:
        return  # none, or the "*" that removes a registration
    if is_private(host):
        yield Finding(
            'warning',
            t('The Contact has the private address {address}', address=host),
            t('From outside, the other side may not reach it: calls or the BYE get lost.'),
            read.line('Contact'),
            'contact-private',
        )


# ---------------------------------------------------------------- the answer


def _answer(read: Read) -> Iterator[Finding]:
    """What an error answer means, with the reason the server gave."""
    code = read.msg.code or 0
    said = list(_said(read.msg))
    if code < REDIRECT:
        if said and read.msg.header('Reason') is not None:
            yield Finding('info', said[0], line=read.line('Reason'), rule='reason-header')
        return
    known = _known_code(code)
    yield Finding(
        'info' if _calm(code) else 'destructive',
        f'{code}: {known.meaning if known else codes.describe(code)}',
        ' '.join([*([known.cause] if known is not None else []), *said]),
        0,
        'error-answer',
    )


def _known_code(code: int) -> codes.Code | None:
    return next((c for c in codes.CODES if c.code == code), None)


def _calm(code: int) -> bool:
    """The error does not end the call by itself: a redirect, an auth round, a cancel."""
    return code < FAILED or code in (*AUTH_CODES, CANCELLED)


def _said(msg: SipMessage) -> Iterator[str]:
    if reason := msg.header('Reason') or '':
        yield t('Reason given: {reason}.', reason=_reason_parts(reason))
    if warning := msg.header('Warning') or '':
        text = _QUOTED.search(warning)
        yield t('Server warning: {text}.', text=text.group(1) if text else warning)
    if again := re.match(r'\d+', msg.header('Retry-After') or ''):
        yield t('Try again in {n} s.', n=again.group())
    yield from _methods_said(msg)


def _reason_parts(reason: str) -> str:
    cause, text = _CAUSE.search(reason), _QUOTED.search(reason)
    parts = (
        reason.partition(';')[0].strip(),
        cause.group(1) if cause else '',
        text.group(1) if text else '',
    )
    return ' '.join(x for x in parts if x)


def _methods_said(msg: SipMessage) -> Iterator[str]:
    if msg.code == NOT_ALLOWED and (allow := msg.header('Allow') or ''):
        yield t('It accepts: {methods}.', methods=allow)
    if msg.code == BAD_EXTENSION and (names := msg.header('Unsupported') or ''):
        yield t('It does not support: {names}.', names=names)


# ---------------------------------------------------------------- SDP


def _sdp_of(m: SipMsg) -> tuple[Sdp | None, tuple[str, ...]]:
    text = m.raw.replace('\r\n', '\n')
    try:
        return parse_message(text).sdp, tuple(text.split('\n'))
    except ValueError:
        return None, ()


def _sdp_line(lines: Sequence[str], kind: str, media: int) -> int:
    """The line of `kind` that applies to a media: its own, or the session's (`c=`)."""
    start = next((n for n, x in enumerate(lines) if x.strip().startswith('v=')), len(lines))
    current, session = -1, -1
    for n, text in enumerate(lines[start:], start):
        current += text.startswith('m=')
        if text.startswith(kind):
            if current == media:
                return n
            if current < 0:
                session = n
    return session


def _sdp(
    sdp: Sdp, lines: Sequence[str], outside: bool | None, codecs: tuple[str, ...]
) -> Iterator[Finding]:
    """`outside`: the other side has a public address; `None`: not known."""
    for error in sdp.errors:
        yield Finding('warning', error, rule='sdp-line')
    for text, kind, media in located(sdp, behind_nat=bool(outside), codecs=codecs):
        if kind == 'c=':
            key = 'sdp-address'
        else:
            key = 'sdp-codec' if sdp.media[media].port else 'sdp-port-zero'
        yield Finding('warning', text, line=_sdp_line(lines, kind, media), rule=key)
    if outside is None:
        yield from _private_media(sdp, lines)


def _private_media(sdp: Sdp, lines: Sequence[str]) -> Iterator[Finding]:
    """The first media that promises audio to a private address, when it is not known that the
    other side is public."""
    for n, m in enumerate(sdp.media):
        address = m.connection or sdp.connection or ''
        if m.port and is_private(address) and address != '0.0.0.0':  # noqa: S104  # nosec B104
            yield Finding(
                'info',
                t('The audio address {address} is private', address=address),
                t('It works only when both sides are on the same network.'),
                _sdp_line(lines, 'c=', n),
                'sdp-private',
            )
            return


def _codecs(m: Media) -> set[str]:
    names = {(f.name or f.payload).lower().removesuffix('/1') for f in m.formats}
    return {x for x in names if x.partition('/')[0] not in NOT_CODECS}


def _dtmf(m: Media) -> str:
    """The payload number of telephone-event; empty without it."""
    wanted = (f.payload for f in m.formats if f.name.lower().startswith('telephone-event'))
    return next(wanted, '')


def _no_dtmf(sdp: Sdp, lines: Sequence[str]) -> Iterator[Finding]:
    for n, m in enumerate(sdp.media):
        if m.kind == 'audio' and m.port and not _dtmf(m):
            yield Finding(
                'info',
                t('No telephone-event: digits do not go by RFC 4733'),
                t('Use SIP INFO or in-band DTMF for this call.'),
                _sdp_line(lines, 'm=', n),
                'no-dtmf',
            )


def _compare(offer: Sdp, answer: Sdp, lines: Sequence[str]) -> Iterator[Finding]:
    if len(offer.media) != len(answer.media):
        yield Finding(
            'warning',
            t('The offer has {n} media, the answer {m}', n=len(offer.media), m=len(answer.media)),
            t('The answer needs one m= for each one offered; a refused one has port 0.'),
            rule='answer-media',
        )
    for n, (asked, given) in enumerate(zip(offer.media, answer.media, strict=False)):
        if not (asked.port and given.port):
            continue
        yield from _codec_pair(asked, given, _sdp_line(lines, 'm=', n))
        direction = _direction_of(given, answer)
        yield from _direction_pair(
            _direction_of(asked, offer),
            direction,
            _sdp_line(lines, 'a=' + direction, n),
        )


def _direction_of(m: Media, sdp: Sdp) -> str:
    return m.direction or sdp.direction or 'sendrecv'


def _codec_pair(asked: Media, given: Media, line: int) -> Iterator[Finding]:
    if asked.kind == 'audio' and not _codecs(asked) & _codecs(given):
        yield Finding(
            'destructive',
            t('No codec of the answer was in the offer'),
            _offered_names(asked),
            line,
            'answer-codec',
        )
    if ('SAVP' in asked.proto) != ('SAVP' in given.proto):
        yield Finding(
            'warning',
            t(
                'Encryption on one side only: {offer} and {answer}',
                offer=asked.proto,
                answer=given.proto,
            ),
            t('Use SRTP on both sides or on neither, or the audio is noise or silence.'),
            line,
            'answer-srtp',
        )
    yield from _dtmf_pair(asked, given, line)
    yield from _ptime_pair(asked, given, line)


def _offered_names(m: Media) -> str:
    return t('Offered: {names}.', names=', '.join(f.name or f.payload for f in m.formats))


def _dtmf_pair(asked: Media, given: Media, line: int) -> Iterator[Finding]:
    there, here = _dtmf(asked), _dtmf(given)
    if there and not here:
        yield Finding(
            'warning',
            t('The answer left out telephone-event'),
            t('Digits by RFC 4733 do not work in this call. Use SIP INFO or in-band.'),
            line,
            'answer-dtmf',
        )
    elif there and here and there != here:
        yield Finding(
            'info',
            t('telephone-event is {there} in the offer and {here} here', there=there, here=here),
            t('It is allowed, but some devices send the digits with the wrong number.'),
            line,
            'dtmf-payload',
        )


def _ptime_pair(asked: Media, given: Media, line: int) -> Iterator[Finding]:
    if asked.ptime is not None and given.ptime is not None and asked.ptime != given.ptime:
        yield Finding(
            'info',
            t(
                'Packet time: {offer} ms offered, {answer} ms here',
                offer=asked.ptime,
                answer=given.ptime,
            ),
            t('If the audio is choppy, use the same value on both sides.'),
            line,
            'ptime',
        )


def _direction_pair(asked: str, given: str, line: int) -> Iterator[Finding]:
    allowed = ANSWERS.get(asked)
    if allowed is not None and given not in allowed:
        yield Finding(
            'warning',
            t('{offer} was answered with {answer}', offer=asked, answer=given),
            t('Expected {names}. The audio may stay silent.', names=t(' or ').join(allowed)),
            line,
            'answer-direction',
        )
