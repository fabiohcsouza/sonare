"""The user's own rules for the Check, and the built-in findings they can turn off.

A rule only reads a message and shows a text. Values are matched as plain text where `*` stands
for any text: no regular expression comes from the user.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, replace
from typing import TYPE_CHECKING, Literal, cast

from sonare.diagnostics.findings import Finding
from sonare.i18n import t
from sonare.tools.body import parts
from sonare.tools.sip import COMPACT

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from sonare.diagnostics.check import Read
    from sonare.storage import Store

MAX_RULES = 200
NAME_MAX, HEADER_MAX, VALUE_MAX, DETAIL_MAX = 80, 64, 200, 300

# the options of the form; 'method', 'code' and 'header' ask for a text beside them
APPLIES = {
    'any': t('Any message'),
    'request': t('Any request'),
    'answer': t('Any answer'),
    'method': t('A method'),
    'code': t('An answer code'),
}
WHERE = {
    'header': t('A header'),
    ':first': t('First line'),
    ':sdp': 'SDP',
    ':message': t('Whole message'),
}
CONDITIONS = {
    'present': t('Is present'),
    'missing': t('Is missing'),
    'contains': t('Contains'),
    'not_contains': t('Does not contain'),
    'equals': t('Is equal to'),
    'differs': t('Is different from'),
}
NO_VALUE = ('present', 'missing')  # conditions that take no value
TONES = {'destructive': t('Error'), 'warning': t('Warning'), 'info': t('Note')}

BUILTIN = {  # the key of each built-in finding: what the list to turn them back on shows
    'error-answer': t('What an error answer means'),
    'reason-header': t('Reason given in a message'),
    'bad-line': t('A line that cannot be read'),
    'missing-headers': t('Mandatory header missing'),
    'cseq-format': t('CSeq badly written'),
    'cseq-method': t('CSeq with another method'),
    'via-branch': t('Branch of the Via'),
    'max-forwards': t('Max-Forwards reached 0'),
    'content-length-missing': t('No Content-Length over TCP or TLS'),
    'content-length': t('Wrong Content-Length'),
    'via-nat': t('NAT on the way'),
    'contact-private': t('Private address in the Contact'),
    'fragment-missing': t('IP fragment missing'),
    'ip-fragments': t('Message in IP fragments'),
    'udp-over-mtu': t('Larger than one UDP packet'),
    'udp-large': t('Large for UDP'),
    'sdp-line': t('SDP line that cannot be read'),
    'sdp-port-zero': t('Media with port 0'),
    'sdp-address': t('Media address (c=)'),
    'sdp-codec': t('No codec in common with the engine'),
    'sdp-private': t('Private audio address'),
    'no-dtmf': t('No telephone-event'),
    'answer-media': t('Offer and answer with different media'),
    'answer-codec': t('Codec that was not offered'),
    'answer-srtp': t('Encryption on one side only'),
    'answer-dtmf': t('telephone-event left out of the answer'),
    'dtmf-payload': t('telephone-event with another number'),
    'ptime': t('Different packet time'),
    'answer-direction': t('Audio direction of the answer'),
    'isup-unreadable': t('ISUP that cannot be read'),
    'isup-cut': t('ISUP cut short'),
    'isup-cause': t('ISUP cause and SIP code disagree'),
    'isup-reason': t('ISUP cause and Reason disagree'),
    'isup-called': t('Called number differs in the ISUP'),
    'isup-caller': t('Caller differs in the ISUP'),
}

_METHOD = re.compile(r'[A-Z][A-Z-]{0,31}')
_CODE = re.compile(r'[1-6](\d\d|xx)')
_HEADER = re.compile(r"[A-Za-z0-9.!%*_+`'~-]+")
_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS check_rules (id TEXT PRIMARY KEY, position INTEGER, data TEXT)'
)
MUTED_KEY = 'check_muted'


@dataclass(frozen=True)
class Rule:
    id: str
    name: str = ''  # the title of the finding
    enabled: bool = True
    applies: str = 'any'  # any, request, answer, a method (INVITE) or a code (486, 4xx)
    where: str = ''  # a header name, :first, :sdp or :message
    condition: str = 'present'
    value: str = ''
    tone: str = 'warning'
    detail: str = ''


def check_rule(rule: Rule) -> Rule:
    """The rule cleaned up. Raises `ValueError` with the message for the user."""
    name, value = ' '.join(rule.name.split()), rule.value.strip()
    detail = rule.detail.strip()
    if not name:
        raise ValueError(t('Give the rule a name'))
    if rule.condition not in CONDITIONS or rule.tone not in TONES:
        raise ValueError(t('Invalid rule'))
    if rule.condition in NO_VALUE:
        value = ''
    elif not value:
        raise ValueError(t('Type the value to look for'))
    if len(name) > NAME_MAX or len(value) > VALUE_MAX or len(detail) > DETAIL_MAX:
        raise ValueError(t('Text too long'))
    return replace(
        rule,
        name=name,
        value=value,
        detail=detail,
        applies=_applies(rule.applies.strip()),
        where=_where(rule.where.strip()),
    )


def _applies(text: str) -> str:
    if text in ('any', 'request', 'answer'):
        return text
    if _CODE.fullmatch(text.lower()):
        return text.lower()
    if _METHOD.fullmatch(text.upper()):
        return text.upper()
    raise ValueError(t('Type a method, such as INVITE, or a code, such as 486 or 4xx'))


def _where(text: str) -> str:
    if text in WHERE and text != 'header':
        return text
    name = text.removesuffix(':')
    if not _HEADER.fullmatch(name) or len(name) > HEADER_MAX:
        raise ValueError(t('Type a header name, such as User-Agent'))
    return COMPACT.get(name.lower(), name)


# ---------------------------------------------------------------- matching


def findings(rules: Sequence[Rule], read: Read) -> Iterator[Finding]:
    """What the enabled rules say about one message."""
    for rule in rules:
        if rule.enabled and _applies_to(rule.applies, read):
            line = _match(rule, read)
            if line is not None:
                tone = cast("Literal['info', 'warning', 'destructive']", rule.tone)
                yield Finding(tone, rule.name, rule.detail, line)


def _applies_to(applies: str, read: Read) -> bool:
    method, code = read.msg.method, read.msg.code
    if applies == 'any':
        return True
    if applies == 'request':
        return method is not None
    if applies == 'answer':
        return code is not None
    if applies.endswith('xx'):
        return code is not None and str(code)[0] == applies[0]
    return applies in (method, str(code))


def _match(rule: Rule, read: Read) -> int | None:
    """The line to mark when the rule triggers (-1: none); `None` when it does not."""
    values, line = _target(rule.where, read)
    if rule.where == ':sdp' and not values and rule.condition not in NO_VALUE:
        return None  # nothing to say about a message without SDP
    return line if _holds(rule.condition, rule.value.casefold(), values) else None


def _target(where: str, read: Read) -> tuple[list[str], int]:
    if where == ':first':
        return [read.msg.first_line], 0
    if where == ':message':
        return ['\n'.join(read.lines).rstrip('\n')], -1
    if where == ':sdp':
        return _sdp_target(read)
    values = [v for n, v in read.msg.headers if n.lower() == where.lower()]
    return values, read.line(where) if values else -1


def _sdp_target(read: Read) -> tuple[list[str], int]:
    """The SDP of the message: the part named as such, or one that starts like it."""
    if read.msg.sdp is None:
        return [], -1
    found = next(
        p
        for p in parts('\n'.join(read.lines))
        if 'application/sdp' in p.type or p.text.startswith('v=')
    )
    return [found.text.rstrip('\n')], found.line


def _holds(condition: str, value: str, values: list[str]) -> bool:
    if condition in NO_VALUE:
        return bool(values) == (condition == 'present')
    pattern = value if condition in ('equals', 'differs') else f'*{value}*'
    found = any(_like(v.casefold(), pattern) for v in values)
    if condition == 'differs':
        return bool(values) and not found  # a missing header is not "different"
    return found != (condition == 'not_contains')


def _like(text: str, pattern: str) -> bool:
    """`*` matches any text; everything else is literal. One pass, no backtracking."""
    first, *rest = pattern.split('*')
    if not rest:
        return text == first
    last = rest.pop()
    end = len(text) - len(last)
    if not text.startswith(first) or not text.endswith(last) or end < len(first):
        return False
    at = len(first)
    for piece in rest:
        at = text.find(piece, at, end)
        if at < 0:
            return False
        at += len(piece)
    return True


# ---------------------------------------------------------------- storage


def load(store: Store) -> tuple[Rule, ...]:
    store.db.execute(_SCHEMA)
    rows = store.db.execute('SELECT data FROM check_rules ORDER BY position').fetchall()
    return tuple(Rule(**json.loads(data)) for (data,) in rows)


def save_all(store: Store, rules: tuple[Rule, ...]) -> None:
    with store.db:
        store.db.execute(_SCHEMA)
        store.db.execute('DELETE FROM check_rules')
        for position, rule in enumerate(rules):
            store.db.execute(
                'INSERT INTO check_rules (id, position, data) VALUES (?, ?, ?)',
                (rule.id, position, json.dumps(asdict(rule))),
            )


def load_muted(store: Store) -> tuple[str, ...]:
    """The built-in findings turned off."""
    try:
        found = json.loads(store.get(MUTED_KEY, '[]'))
        return tuple(sorted(x for x in found if x in BUILTIN))
    except ValueError, TypeError:
        return ()  # a corrupted value does not stop the app from opening


def save_muted(store: Store, muted: tuple[str, ...]) -> None:
    store.set(MUTED_KEY, json.dumps(sorted(set(muted))))
