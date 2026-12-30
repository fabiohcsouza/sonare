"""The URI inspector, and what is wrong with a SIP message or an SDP."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import (
    Badge,
    Button,
    Card,
    Column,
    DescriptionList,
    Grid,
    Icon,
    Input,
    Row,
    Text,
)

from sonare.diagnostics import check
from sonare.diagnostics.state import DiagState
from sonare.i18n import t
from sonare.literal import Alert, Item
from sonare.tools.sdp import parse_sdp
from sonare.tools.sip import Via, parse_header, parse_message

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.diagnostics.findings import Finding
    from sonare.state import Sonare
    from sonare.tools.sdp import Media, Sdp
    from sonare.tools.sip import Address


PARAMS = {  # what each parameter is for
    'tag': t('identifies this side of the dialog'),
    'branch': t('identifies the transaction; starts with z9hG4bK'),
    'received': t('the address the message really came from'),
    'rport': t('the port the message really came from'),
    'transport': t('how to reach this address'),
    'lr': t('loose routing: the proxy keeps the destination'),
    'expires': t('how long the registration lasts, in seconds'),
    'q': t('preference, from 0 to 1'),
    'ob': t('keep using the same connection (outbound)'),
    'user': t('the user part is a phone number when it says phone'),
    'maddr': t('send to this address instead of the host'),
    'ttl': t('how far a multicast message goes'),
    '+sip.instance': t('identifies the device'),
    'reg-id': t('which connection of the device this is'),
    'phone-context': t('where this local number is valid'),
}


def _pairs(items: tuple[tuple[str, str], ...]) -> str:
    return '; '.join(f'{k}={v}' if v else k for k, v in items) or '—'


def _param_rows(items: tuple[tuple[str, str], ...]) -> dict[str, str]:
    """Each parameter with its value and what it is for."""
    rows = {}
    for name, value in items:
        parts = [value, PARAMS.get(name.lower(), '')]
        rows[name] = ' · '.join(x for x in parts if x) or t('present, no value')
    return rows


def uri_tab(s: Sonare):
    ts = s.tools
    yield Input(
        ts.uri, label=t('URI or header'),
        placeholder='"Support" <sip:2001@sip.example.com>;tag=a1b2c3',
        key='uri-input', clearable=True,
    )  # fmt: skip
    if not ts.uri.value.strip():
        yield Text(
            t(
                'Accepts sip:, sips: and tel:, with a name and parameters, '
                'or a whole From, To, Contact or Via line.'
            ),
            size='sm',
            muted=True,
        )
        return
    try:
        found = parse_header(ts.uri.value)
    except ValueError as exc:
        yield Alert(t('Invalid URI'), str(exc), tone='destructive', key='uri-error')
        return
    if isinstance(found, Via):
        port = str(found.port) if found.port is not None else t('default ({port})', port='5060')
        rows = {t('Transport'): found.transport, t('Host'): found.host, t('Port'): port}
        with Card(pad=3, title='Via', key='uri-result'):
            yield DescriptionList(rows)
    else:
        with Card(pad=3, title=found.header or None, key='uri-result'):
            yield DescriptionList(_address_rows(found))
        if found.uri.params:
            with Card(pad=3, title=t('URI parameters'), key='uri-params'):
                yield DescriptionList(_param_rows(found.uri.params))
    if found.params:
        with Card(pad=3, title=t('Header parameters'), key='header-params'):
            yield DescriptionList(_param_rows(found.params))


def _address_rows(found: Address) -> dict[str, str]:
    uri = found.uri
    rows = {t('Display name'): found.name or '—', t('Scheme'): uri.scheme}
    if uri.scheme == 'tel':
        rows |= {t('Number'): uri.user}
    else:
        default_port = '5061' if uri.scheme == 'sips' else '5060'
        rows |= {
            t('User'): uri.user or '—',
            t('Password'): t('present (not shown)') if uri.has_password else t('no'),
            t('Host'): uri.host,
            t('Port'): (
                str(uri.port) if uri.port is not None else t('default ({port})', port=default_port)
            ),
        }
    if uri.headers:
        rows |= {'Headers': _pairs(uri.headers)}
    return rows


def check_sdp(s: Sonare, text: str):
    """What is wrong with an SDP, then what is in it."""
    try:
        found = [f for f in check.check_sdp(text, tuple(s.codecs)) if f.rule not in s.diag.muted]
    except ValueError as exc:
        yield Alert(t('Invalid SDP'), str(exc), tone='destructive', key='sdp-error')
        return
    yield from problems_view(found)
    yield from sdp_view(parse_sdp(text))


def check_message(raw: str, found: Sequence[Finding], chosen: int):
    """What is wrong with a message; a click shows the line. Then its SDP, by parts."""
    yield from problems_view(found, chosen)
    try:
        sdp = parse_message(raw).sdp
    except ValueError:
        return  # already among the problems
    if sdp is not None:
        yield from sdp_view(sdp)


def ok_line(title: str, text: str = '', *, key: str):
    """A good result is one line, not a box."""
    with Row(gap=2, align='start', key=key):
        yield Icon('check', size=16, cls='ok-check')
        with Column(gap=0):
            yield Text(title, size='sm')
            if text:
                yield Text(text, size='sm', muted=True)


def problems_view(found: Sequence[Finding], chosen: int = -1):
    labels = {'destructive': t('Error'), 'warning': t('Warning'), 'info': t('Note')}
    if all(f.tone == 'info' for f in found):
        yield ok_line(t('No common problem found'), key='check-ok')
    for n, f in enumerate(found):
        yield _problem(f, n, labels, chosen)


def _problem(f: Finding, n: int, labels: dict[str, str], chosen: int) -> Item:
    """A problem; a click on a linked one shows its line."""
    linked = chosen >= 0 and f.line >= 0
    mute = f.rule and Button(
        icon='eye-off',
        variant='ghost',
        size='sm',
        tooltip=t('Do not show this again'),
        on_click=DiagState.mute,
        value=f.rule,
        key=f'mute-{n}',
    )
    return Item(
        title=f.text,
        description=f.detail or None,
        media=Badge(labels[f.tone], tone='outline' if f.tone == 'info' else f.tone),
        actions=[mute] if mute else [],
        actions_on_hover=True,
        size='sm',
        on_click=DiagState.mark_line if linked else None,
        value=f'{chosen}:{f.line}' if linked else None,
        key=f'problem-{n}',
    )


def sdp_view(sdp: Sdp):
    """The session and each media."""
    o = sdp.origin
    origin = (
        t(
            '{address} · session {session} v{version}',
            address=o.address,
            session=o.session_id,
            version=o.version,
        )
        if o is not None
        else '—'
    )
    with Card(pad=3, title=t('SDP details'), key='sdp-details'):
        yield _compact(
            [
                (t('Origin (o=)'), origin),
                (t('Session (s=)'), sdp.session or '—'),
                (t('Connection (c=)'), sdp.connection or '—'),
                (t('Direction'), sdp.direction or t('sendrecv (default)')),
            ]
        )
    for index, media in enumerate(sdp.media):
        yield media_card(media, index)


def _compact(rows: list[tuple[str, object]]):
    """Pairs in two columns: half the height of a single list."""
    with Grid(cols=2, gap=4):
        yield DescriptionList(rows[0::2])
        yield DescriptionList(rows[1::2])


def media_card(m: Media, index: int):
    with Card(pad=3, key=f'sdp-media-{index}'), Column(gap=2):
        with Row(gap=2, align='center'):
            yield Text(m.kind, weight='semibold')
            yield Badge(m.proto, tone='outline')
            if m.port == 0:
                yield Badge(t('port 0'), tone='destructive')
        yield _compact(
            [
                (t('Port'), m.port),
                ('ptime', f'{m.ptime} ms' if m.ptime is not None else '—'),
                (t('Connection (c=)'), m.connection or t("the session's")),
                (t('ICE candidates'), len(m.candidates) or t('none')),
                (t('Direction'), m.direction or t("the session's")),
                (t('Encryption'), t('yes (crypto or fingerprint)') if m.crypto else t('no')),
            ]
        )
        yield from _payload_lines(m)


def _payload_lines(m: Media):
    """Each payload on a line, then the ICE candidates."""
    for f in m.formats:
        line = f'{f.payload}  {f.name or t("(dynamic, no rtpmap)")}'
        yield Text(f'{line} · {f.fmtp}' if f.fmtp else line, size='xs', mono=True)
    for candidate in m.candidates:
        yield Text(candidate, size='xs', mono=True, muted=True, truncate=True)
