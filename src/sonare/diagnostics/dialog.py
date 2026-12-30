"""Who is on each side of a call, read from its SIP headers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from simple_phone import redact

from sonare.diagnostics import export
from sonare.diagnostics.compare import Row
from sonare.i18n import t
from sonare.tools.sip import Address, SipMessage, parse_header, parse_message

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import SipMsg

SHOWN = (  # what the row is, and the headers that say it: the first one found counts
    (t('Program'), ('User-Agent', 'Server')),
    ('Contact', ('Contact',)),
    (t('Asserted identity'), ('P-Asserted-Identity', 'Remote-Party-ID', 'P-Preferred-Identity')),
    (t('Diverted by'), ('Diversion', 'History-Info')),
    (t('Accepts (Allow)'), ('Allow',)),
    (t('Extensions (Supported)'), ('Supported',)),
    (t('Demands (Require)'), ('Require',)),
    (t('Session timer'), ('Session-Expires',)),
    (t('Reason'), ('Reason',)),
    ('Record-Route', ('Record-Route',)),
)


def of(messages: Sequence[SipMsg], call_id: str) -> list[SipMsg]:
    """The messages of one dialog: a trace may bring several."""
    return [m for m in messages if m.call_id == call_id]


def _read(messages: Sequence[SipMsg]) -> list[SipMessage]:
    found = []
    for m in messages:
        try:
            found.append(parse_message(redact(m.raw)))
        except ValueError:
            continue  # the check of the message already says so
    return found


def _first(messages: Sequence[SipMessage], names: Sequence[str]) -> str:
    values = (m.header(name) or '' for name in names for m in messages)
    return next((v for v in values if v), '')


def _own(messages: Sequence[SipMessage]) -> str:
    """The X- headers: what a PBX says in its own words."""
    found = {n: v for m in messages for n, v in m.headers if n.lower().startswith('x-')}
    return ' · '.join(f'{n}: {v}' for n, v in found.items())


def _peers(messages: Sequence[SipMsg]) -> str:
    """The addresses the call went through, each once."""
    return ', '.join(dict.fromkeys(m.peer for m in messages if m.peer))


def _address(value: str) -> tuple[str, str, str]:
    """Name, URI and tag of a From or To."""
    uri = (value.partition('<')[2].partition('>')[0] or value.partition(';')[0]).strip()
    try:
        found = parse_header(f'From: {value}')
    except ValueError:
        return '', uri, ''
    if not isinstance(found, Address):
        return '', uri, ''
    return found.name, uri, dict(found.params).get('tag', '')


def _called(everything: Sequence[SipMessage]) -> tuple[str, str, str]:
    """Who was called: the tag only comes in the answers."""
    tagged = next((v for m in everything if ';tag=' in (v := m.header('To') or '')), '')
    return _address(tagged or _first(everything, ('To',)))


def rows(messages: Sequence[SipMsg]) -> list[Row]:
    """This side and the other, for the messages of one dialog."""
    if not messages:
        return []
    here = _read([m for m in messages if m.outgoing])
    there = _read([m for m in messages if not m.outgoing])
    everything = _read(messages)
    caller = _address(_first(everything, ('From',)))
    called = _called(everything)
    first = messages[0]
    asked_here = first.outgoing == (first.method is not None)
    mine, other = (caller, called) if asked_here else (called, caller)
    return [
        Row(t('Network address'), export.local_address(messages), _peers(messages)),
        Row(t('Display name'), mine[0], other[0]),
        Row('URI', mine[1], other[1]),
        Row('Tag', mine[2], other[2]),
        *(Row(name, _first(here, headers), _first(there, headers)) for name, headers in SHOWN),
        Row(t('Own headers (X-)'), _own(here), _own(there)),
    ]
