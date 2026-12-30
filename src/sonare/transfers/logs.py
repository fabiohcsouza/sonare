"""The log lines as exchange files: always the filtered lines and never credentials."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from simple_phone import redact

from sonare.diagnostics.export import stamp
from sonare.i18n import t
from sonare.logs.feed import feed
from sonare.logs.state import labels
from sonare.runtime import rt
from sonare.transfers.common import dump_csv, dump_json, dump_jsonl, parse_lines

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sonare.journal import LogLine


def log_rows(lines: Iterable[LogLine]) -> list[dict[str, object]]:
    tags = feed(rt().journal).tags
    accounts = labels()
    rows: list[dict[str, object]] = []
    for line in lines:
        tag = tags.get(line)
        where = accounts.get(tag.account_id, tag.account_id) if tag and tag.account_id else ''
        at = datetime.fromtimestamp(line.at, UTC).isoformat(timespec='milliseconds')
        rows.append(
            {
                'at': at.replace('+00:00', 'Z'),
                'level': line.level,
                'source': line.source,
                'account': where,
                'text': redact(line.text),
            }
        )
    return rows


def logs_text(lines: Iterable[LogLine], fmt: str) -> str:
    rows = log_rows(lines)
    if fmt == 'json':
        return dump_json(rows)
    if fmt == 'jsonl':
        return dump_jsonl(rows)
    if fmt == 'csv':
        tags = feed(rt().journal).tags
        accounts = labels()
        body: list[list[str]] = []
        for line in lines:
            tag = tags.get(line)
            where = accounts.get(tag.account_id, tag.account_id) if tag and tag.account_id else ''
            body.append(
                [
                    stamp(line.at),
                    line.level,
                    line.source,
                    where,
                    redact(line.text),
                ]
            )
        headers = [t('Time'), t('Level'), t('Source'), t('Account'), t('Text')]
        return dump_csv(headers, body)
    raise ValueError(fmt)


def parse_logs(text: str) -> tuple[LogLine, ...]:
    """Log lines from the redacted JSON Lines of a configuration export."""
    rows = parse_lines(text)
    if len(rows) > 5_000:
        raise ValueError(t('Too many items in the file (at most {n})', n=5_000))
    return tuple(_log_line(row) for row in rows)


def _seconds(raw: object) -> float:
    """Seconds since the epoch: an ISO date or a number, between 0 and the end of year 2100."""
    if isinstance(raw, str):
        try:
            at = datetime.fromisoformat(raw.replace('Z', '+00:00')).timestamp()
        except ValueError:
            raise ValueError(t('The file is not a list of logs')) from None
    elif not isinstance(raw, int | float) or isinstance(raw, bool):
        raise ValueError(t('The file is not a list of logs'))
    else:
        at = float(raw)
    if not math.isfinite(at) or at < 0 or at > 4_102_444_800:
        raise ValueError(t('The file is not a list of logs'))
    return at


def _log_line(row: object) -> LogLine:
    """One log line from its JSON row; anything that is not one raises `ValueError`."""
    from sonare.journal import LogLine

    if not isinstance(row, dict):
        raise ValueError(t('The file is not a list of logs'))
    at = _seconds(row.get('at'))
    level, source, body = row.get('level'), row.get('source'), row.get('text')
    if (
        not isinstance(level, str)
        or len(level) > 16
        or not isinstance(source, str)
        or len(source) > 32
        or not isinstance(body, str)
        or len(body) > 10_000
    ):
        raise ValueError(t('The file is not a list of logs'))
    return LogLine(at, level, source, redact(body))
