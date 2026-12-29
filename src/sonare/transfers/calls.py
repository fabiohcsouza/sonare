"""Call history as exchange files: JSON, JSON Lines and the localized CSV."""

from __future__ import annotations

import math
from dataclasses import asdict
from typing import TYPE_CHECKING

from sonare.i18n import t
from sonare.telephony.models import CallRecord
from sonare.transfers.common import dump_json, dump_jsonl, parse_lines, parse_list

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sonare.storage import Store

MAX_TEXT = 10_000
MAX_TAGS = 500
MAX_REASON = 500
SKIP = frozenset({'id', 'ref', 'recording'})


def call_row(r: CallRecord) -> dict[str, object]:
    data = asdict(r)
    return {key: value for key, value in data.items() if key not in SKIP}


def calls_json(records: Iterable[CallRecord]) -> str:
    return dump_json([call_row(r) for r in records])


def calls_jsonl(records: Iterable[CallRecord]) -> str:
    return dump_jsonl([call_row(r) for r in records])


def _text(row: dict[str, object], key: str, limit: int, *, required=False) -> str:
    value = row.get(key, '')
    if not isinstance(value, str) or (required and not value.strip()) or len(value) > limit:
        raise ValueError
    return value


def _number(row: dict[str, object], key: str, *, optional=False) -> float | None:
    value = row.get(key)
    if value is None and optional:
        return None
    if not isinstance(value, int | float) or isinstance(value, bool):
        raise ValueError
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError
    return number


def _optional_text(row: dict[str, object], key: str, limit: int) -> str | None:
    value = row.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError
    return value


def _call(row: object) -> CallRecord:
    if not isinstance(row, dict):
        raise ValueError
    account_id = _text(row, 'account_id', 64, required=True)
    incoming = row.get('incoming')
    if not isinstance(incoming, bool):
        raise ValueError
    remote = _text(row, 'remote', 512, required=True)
    started_at = _number(row, 'started_at')
    answered_at = _number(row, 'answered_at', optional=True)
    ended_at = _number(row, 'ended_at')
    duration = _number(row, 'duration')
    code = row.get('code')
    if code is not None and (
        not isinstance(code, int) or isinstance(code, bool) or not 0 <= code <= 999
    ):
        raise ValueError
    reason = _text(row, 'reason', MAX_REASON)
    call_id = _text(row, 'call_id', 256)
    codec = _optional_text(row, 'codec', 64)
    mos = _number(row, 'mos', optional=True)
    answer_time = _number(row, 'answer_time', optional=True)
    pdd = _number(row, 'pdd', optional=True)
    if started_at is None or ended_at is None or duration is None:
        raise ValueError
    return CallRecord(
        ref='',
        account_id=account_id,
        incoming=incoming,
        remote=remote,
        started_at=started_at,
        answered_at=answered_at,
        ended_at=ended_at,
        duration=duration,
        code=code,
        reason=reason,
        call_id=call_id,
        codec=codec,
        mos=mos,
        answer_time=answer_time,
        account_label=_text(row, 'account_label', 160),
        recording='',
        notes=_text(row, 'notes', MAX_TEXT),
        tags=_text(row, 'tags', MAX_TAGS),
        script=_text(row, 'script', 64),
        pdd=pdd,
        ended_by=_text(row, 'ended_by', 32),
        end_reason=_text(row, 'end_reason', 64),
    )


def parse_calls(text: str, fmt: str) -> tuple[list[CallRecord], int]:
    rows = (
        parse_list(text, t('The file is not a list of calls'))
        if fmt == 'json'
        else parse_lines(text)
    )
    good: list[CallRecord] = []
    bad = 0
    for row in rows:
        try:
            good.append(_call(row))
        except ValueError:
            bad += 1
    return good, bad


def _call_id(row: CallRecord) -> tuple[object, ...]:
    if row.call_id:
        return ('id', row.call_id, round(row.started_at, 3), row.remote, row.incoming)
    return ('call', round(row.started_at, 3), row.remote, row.incoming, round(row.duration, 3))


def import_calls(store: Store, found: Iterable[CallRecord]) -> tuple[int, int]:
    seen = {_call_id(r) for r in store.calls(limit=100_000)}
    added = duplicates = 0
    for record in found:
        key = _call_id(record)
        if key in seen:
            duplicates += 1
            continue
        store.add_call(record)
        seen.add(key)
        added += 1
    return added, duplicates


def history_example(fmt: str) -> str:
    record = CallRecord(
        ref='',
        account_id='main',
        incoming=False,
        remote='sip:1002@pbx.example.com',
        started_at=1767225600.0,
        answered_at=1767225602.0,
        ended_at=1767225642.0,
        duration=40.0,
        code=200,
        reason='OK',
        call_id='example-call',
        codec='PCMU',
        mos=4.3,
        account_label='Main',
        notes='Example call',
        tags='example',
        ended_by='local',
        end_reason='hangup',
    )
    return calls_json([record]) if fmt == 'json' else calls_jsonl([record])
