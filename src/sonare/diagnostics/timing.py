"""What a call's SIP trace says about it: the PDD and who ended it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from sonare.i18n import t

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import CallRecord, SipMsg

RINGING = range(180, 190)  # the first 18x (180 Ringing, 183 Session Progress) ends the PDD
FINAL = 200
FAILED = 300  # from here on the final response to the INVITE is a rejection


def _answers_invite(m: SipMsg) -> bool:
    return m.code is not None and m.cseq.upper().endswith('INVITE')


WHO = {'local': t('You'), 'remote': t('Other side'), 'network': t('Network')}
REASONS = {
    'hangup': t('hung up'),
    'cancelled': t('cancelled'),
    'rejected': t('rejected'),
    'timeout': t('no response'),
    'transport': t('network failure'),
}


def pdd(messages: Sequence[SipMsg], record: CallRecord | None = None) -> float | None:
    """Seconds from the sent INVITE to the first 18x; made calls only, `None` if it never rang.

    Comes from simple-phone when the record has it; the trace only counts for old calls."""
    if record is not None and (record.pdd is not None or record.ended_by):
        return record.pdd  # simple-phone measured it: no PDD on received calls
    first = _sent_invite(messages)
    if first is None:
        return None
    ring = next((m for m in messages if _answers_invite(m) and m.code in RINGING), None)
    return max(ring.at - first.at, 0.0) if ring is not None else None


def _sent_invite(messages: Sequence[SipMsg]) -> SipMsg | None:
    """The first INVITE, when we sent it."""
    first = next((m for m in messages if m.method == 'INVITE'), None)
    return first if first is not None and first.outgoing else None


def ended_by(messages: Sequence[SipMsg], record: CallRecord | None = None) -> str:
    """Who ended it and how; from simple-phone when the record has it, else from the SIP trace."""
    if record is not None and record.ended_by:
        who = WHO.get(record.ended_by, record.ended_by)
        why = REASONS.get(record.end_reason, record.end_reason)
        return f'{who} ({why})' if why else who
    for m in messages:
        if m.method in ('BYE', 'CANCEL'):
            return _who(m, m.method)
    for m in messages:
        if _answers_invite(m) and m.code is not None and m.code >= FAILED:
            return _who(m, str(m.code))
    return ''


def _who(m: SipMsg, what: str) -> str:
    return f'{t("You") if m.outgoing else t("Other side")} ({what})'


# ---------------------------------------------------------------- transactions


@dataclass
class Transaction:
    """A request, its first answer and its final one."""

    request: SipMsg
    first: SipMsg | None = None
    final: SipMsg | None = None
    repeats: int = 0  # how many times the request went again


def transactions(messages: Sequence[SipMsg]) -> list[Transaction]:
    """Every request but the ACK, which nobody answers, in the order they went."""
    found: dict[tuple[str, str, bool], Transaction] = {}
    for m in messages:
        # both sides count their own CSeq: the side that asked is part of the key
        key = (m.call_id, m.cseq.upper(), m.outgoing if m.method is not None else not m.outgoing)
        known = found.get(key)
        if m.method is not None:
            if known is not None:
                known.repeats += 1
            elif m.method != 'ACK':
                found[key] = Transaction(m)
        elif known is not None:
            _answer_of(known, m)
    return list(found.values())


def _answer_of(known: Transaction, m: SipMsg) -> None:
    """First and final answer of a transaction, kept as the first of each kind that comes in."""
    if m.code is None:
        return
    known.first = known.first or m
    if m.code >= FINAL:
        known.final = known.final or m


def steps(
    messages: Sequence[SipMsg], record: CallRecord | None = None
) -> list[tuple[str, float | None]]:
    """How long each part of a call took, only what happened; `None` is an ACK that never came."""
    invite = next((m for m in messages if m.method == 'INVITE'), None)
    answers = [m for m in messages if _answers_invite(m)]
    if invite is None or not answers:
        return []
    found = _before_answer(messages, answers, invite, record)
    place = _accepted_at(messages)
    if place is None:
        return found
    return [*found, *_after_answer(messages[place], messages[place:], answers)]


def _before_answer(
    messages: Sequence[SipMsg],
    answers: Sequence[SipMsg],
    invite: SipMsg,
    record: CallRecord | None,
) -> list[tuple[str, float | None]]:
    found: list[tuple[str, float | None]] = [
        (t('INVITE to the first answer'), answers[0].at - invite.at)
    ]
    rang = pdd(messages, record)
    if rang is not None:
        found.append((t('INVITE to ringing (PDD)'), rang))
    return found


def _after_answer(
    accepted: SipMsg, after: Sequence[SipMsg], answers: Sequence[SipMsg]
) -> list[tuple[str, float | None]]:
    found: list[tuple[str, float | None]] = []
    ring = next((m for m in answers if m.code in RINGING), None)
    if ring is not None and ring.at <= accepted.at:
        found.append((t('Ringing to answered'), accepted.at - ring.at))
    ack = _later(after, 'ACK')
    found.append((t('Answered to ACK'), ack.at - accepted.at if ack is not None else None))
    bye = _later(after, 'BYE')
    if bye is not None:
        found.append((t('Answered to BYE'), bye.at - accepted.at))
    return found


def _later(messages: Sequence[SipMsg], method: str) -> SipMsg | None:
    """The first message of that method after the accepted INVITE."""
    return next((m for m in messages if m.method == method), None)


def _accepted_at(messages: Sequence[SipMsg]) -> int | None:
    return next((n for n, m in enumerate(messages) if _accepted(m)), None)


def _accepted(m: SipMsg) -> bool:
    return _answers_invite(m) and m.code is not None and FINAL <= m.code < FAILED
