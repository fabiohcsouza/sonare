"""What every exchange file shares: size limit, text decoding and JSON, JSON Lines and CSV."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import cast

from sonare.fmt import cell
from sonare.i18n import t

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 20_000


def read_text(path: str | Path) -> str:
    """A text file up to `MAX_BYTES`, no null bytes, UTF-8 or Windows-1252."""
    with Path(path).open('rb') as file:
        data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(t('File too large (maximum {mb} MB)', mb=MAX_BYTES // 1024 // 1024))
    if b'\x00' in data:
        raise ValueError(t('Not a text file'))
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        pass
    try:
        return data.decode('cp1252')
    except UnicodeDecodeError:
        raise ValueError(t('Unrecognized encoding: save the file as UTF-8')) from None


def parse_list(text: str, what: str) -> list[object]:
    try:
        data: object = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            t('Invalid JSON: {msg} (line {line})', msg=exc.msg, line=exc.lineno)
        ) from None
    except RecursionError:
        raise ValueError(t('JSON nested too deeply')) from None
    if not isinstance(data, list):
        raise ValueError(what)
    rows = cast('list[object]', data)
    check_rows(rows)
    return rows


def parse_lines(text: str) -> list[object]:
    rows: list[object] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            raise ValueError(t('Line {line}: invalid JSON', line=number)) from None
        except RecursionError:
            raise ValueError(t('JSON nested too deeply')) from None
        if len(rows) > MAX_ROWS:
            raise ValueError(t('Too many items in the file (at most {n})', n=MAX_ROWS))
    return rows


def check_rows(rows: list[object]) -> None:
    if len(rows) > MAX_ROWS:
        raise ValueError(t('Too many items in the file (at most {n})', n=MAX_ROWS))


def dump_json(rows: object) -> str:
    return json.dumps(rows, ensure_ascii=False, indent=2) + '\n'


def dump_jsonl(rows: list[dict[str, object]]) -> str:
    return ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)


def dump_csv(headers: list[str], rows: list[list[str]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\r\n')
    writer.writerow(headers)
    for row in rows:
        writer.writerow([cell(value) for value in row])
    return out.getvalue()


def write_text(path: str | Path, text: str, *, bom: bool = False) -> None:
    encoding = 'utf-8-sig' if bom else 'utf-8'
    Path(path).write_bytes(text.encode(encoding))
