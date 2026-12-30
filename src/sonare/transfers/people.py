"""Contacts and messages as exchange files."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from sonare.contacts import csvfile, vcard
from sonare.contacts.formats import MAX_CONTACTS, clean
from sonare.contacts.formats import read_text as read_contacts
from sonare.contacts.store import Contact, Message, add_message
from sonare.i18n import t
from sonare.transfers.common import (
    dump_csv,
    dump_json,
    dump_jsonl,
    parse_lines,
    parse_list,
    read_text,
)

if TYPE_CHECKING:
    import sqlite3
    from collections.abc import Iterable

MAX_MESSAGE_BODY = 65_536
MAX_PEER = 256
MAX_REASON = 500
STATUSES = frozenset({'delivered', 'failed', 'received'})


# ---------------------------------------------------------------- contacts


def contact_row(c: Contact) -> dict[str, object]:
    return {
        'name': c.name,
        'numbers': list(c.numbers),
        'labels': list(c.labels),
        'company': c.company,
        'email': c.email,
        'notes': c.notes,
        'tags': list(c.tags),
        'favorite': c.favorite,
        'account': c.account,
        'watch': c.watch,
        'blf': c.blf,
    }


def contacts_json(contacts: Iterable[Contact]) -> str:
    return dump_json([contact_row(c) for c in contacts])


def contacts_csv(contacts: Iterable[Contact]) -> str:
    items = list(contacts)
    labels = list(dict.fromkeys(label for c in items for label in c.labels if label))
    headers = [t('Name'), t('Phone')]
    headers += [f'{t("Phone")} {label}' for label in labels]
    headers += [t('Company'), t('Email'), t('Tags'), t('Favorite'), t('Notes')]
    rows: list[list[str]] = []
    for c in items:
        grouped: dict[str, list[str]] = {}
        for label, number in zip(c.labels, c.numbers, strict=False):
            grouped.setdefault(label, []).append(number)
        row = [c.name, ' | '.join(grouped.get('', []))]
        row += [' | '.join(grouped.get(label, [])) for label in labels]
        row += [
            c.company,
            c.email,
            ', '.join(c.tags),
            'yes' if c.favorite else 'no',
            c.notes,
        ]
        rows.append(row)
    return dump_csv(headers, rows)


def contacts_text(contacts: Iterable[Contact], fmt: str) -> str:
    items = list(contacts)
    match fmt:
        case 'vcf':
            return vcard.dump(items)
        case 'csv':
            return contacts_csv(items)
        case 'json':
            return contacts_json(items)
        case _:
            raise ValueError(fmt)


def _string(row: dict[str, object], key: str, default: str = '') -> str:
    """The text of the field, or its default; anything that is not text is refused."""
    value = row.get(key, default)
    if not isinstance(value, str):
        raise ValueError
    return value


def _strings(row: dict[str, object], key: str) -> list[str]:
    value = row.get(key, [])
    if not isinstance(value, list):
        raise ValueError
    strings: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError
        strings.append(item)
    return strings


def _flag(row: dict[str, object], key: str) -> bool:
    value = row.get(key, False)
    if not isinstance(value, bool):
        raise ValueError
    return value


def _contact_json(row: object) -> Contact:
    if not isinstance(row, dict):
        raise ValueError
    numbers, labels = _strings(row, 'numbers'), _strings(row, 'labels')
    pairs = [(labels[i] if i < len(labels) else '', number) for i, number in enumerate(numbers)]
    name = _string(row, 'name')
    tags = _strings(row, 'tags')
    company = _string(row, 'company')
    email = _string(row, 'email')
    notes = _string(row, 'notes')
    account = _string(row, 'account')
    favorite = _flag(row, 'favorite')
    watch = _flag(row, 'watch')
    blf = _flag(row, 'blf')
    return clean(
        name,
        pairs,
        tags=tags,
        company=company,
        email=email,
        notes=notes,
        account=account,
        favorite=favorite,
        watch=watch,
        blf=blf,
    )


def contacts_import(path: str, fmt: str) -> tuple[list[Contact], int]:
    if fmt == 'vcf':
        return vcard.parse(read_contacts(path))
    if fmt == 'csv':
        return csvfile.parse(read_contacts(path))
    if fmt == 'json':
        rows = parse_list(read_text(path), t('The file is not a list of contacts'))
        good: list[Contact] = []
        bad = 0
        for row in rows:
            try:
                good.append(_contact_json(row))
            except ValueError:
                bad += 1
            if len(good) > MAX_CONTACTS:
                raise ValueError(t('More than {n} contacts in one file', n=MAX_CONTACTS))
        return good, bad
    raise ValueError(fmt)


def contacts_example(fmt: str) -> str:
    contact = clean(
        'Example Contact',
        [('celular', '1002')],
        company='Example Co',
        email='contact@example.com',
        notes='Example contact from Sonare',
        tags=['example'],
    )
    return contacts_text([contact], fmt)


# ---------------------------------------------------------------- messages


def message_row(m: Message) -> dict[str, object]:
    return {
        'peer': m.peer,
        'account_id': m.account_id,
        'outgoing': m.outgoing,
        'body': m.body,
        'at': m.at,
        'status': m.status,
        'code': m.code,
        'reason': m.reason,
        'key': m.key,
    }


def messages_json(messages: Iterable[Message]) -> str:
    return dump_json([message_row(m) for m in messages])


def messages_jsonl(messages: Iterable[Message]) -> str:
    return dump_jsonl([message_row(m) for m in messages])


def _text_field(row: dict[str, object], key: str, limit: int, *, required=False) -> str:
    value = _string(row, key)
    if (required and not value) or len(value) > limit:
        raise ValueError
    return value


def _timestamp(row: dict[str, object]) -> float:
    """Seconds since the epoch, not before it and not after year 2100."""
    at = row.get('at')
    if (
        not isinstance(at, int | float)
        or isinstance(at, bool)
        or not math.isfinite(at)
        or at < 0
        or at > 4_102_444_800
    ):
        raise ValueError
    return float(at)


def _status(row: dict[str, object], outgoing: bool) -> str:
    """`sending` comes out as `failed`: the file cannot know how it ended."""
    status = row.get('status', 'delivered' if outgoing else 'received')
    if not isinstance(status, str):
        raise ValueError
    if status not in STATUSES:
        if status == 'sending':
            return 'failed'
        raise ValueError
    return status


def _message(row: object) -> Message:
    if not isinstance(row, dict):
        raise ValueError
    peer = _text_field(row, 'peer', MAX_PEER, required=True)
    account_id = _text_field(row, 'account_id', 64)
    outgoing = row.get('outgoing')
    if not isinstance(outgoing, bool):
        raise ValueError
    body = _text_field(row, 'body', MAX_MESSAGE_BODY)
    at = _timestamp(row)
    status = _status(row, outgoing)
    code = row.get('code')
    if code is not None and (not isinstance(code, int) or isinstance(code, bool)):
        raise ValueError
    reason = _text_field(row, 'reason', MAX_REASON)
    key = _text_field(row, 'key', 64)
    if status == 'failed' and not reason:
        reason = 'Imported'
    return Message(0, peer, account_id, outgoing, body, at, status, code, reason, key)


def parse_messages(text: str, fmt: str) -> tuple[list[Message], int]:
    rows = (
        parse_list(text, t('The file is not a list of messages'))
        if fmt == 'json'
        else parse_lines(text)
    )
    good: list[Message] = []
    bad = 0
    for row in rows:
        try:
            good.append(_message(row))
        except ValueError:
            bad += 1
    return good, bad


def _message_id(row: Message) -> tuple[object, ...]:
    if row.key:
        return ('key', row.key)
    return ('text', row.peer, row.outgoing, round(row.at, 3), row.body)


def all_messages(db: sqlite3.Connection) -> tuple[Message, ...]:
    from sonare.contacts.store import _MESSAGE_COLUMNS
    from sonare.contacts.store import _message as from_row

    rows = db.execute(_MESSAGE_COLUMNS + ' ORDER BY at, id').fetchall()
    return tuple(from_row(row) for row in rows)


def import_messages(db: sqlite3.Connection, found: Iterable[Message]) -> tuple[int, int]:
    seen = {_message_id(m) for m in all_messages(db)}
    added = duplicates = 0
    for m in found:
        key = _message_id(m)
        if key in seen:
            duplicates += 1
            continue
        add_message(db, m)
        seen.add(key)
        added += 1
    return added, duplicates


def messages_example(fmt: str) -> str:
    rows = [
        Message(
            0, '1002@pbx.example.com', '', False, 'Hello from Sonare', 1767225600.0, 'received'
        ),
        Message(0, '1002@pbx.example.com', '', True, 'Thanks!', 1767225660.0, 'delivered'),
    ]
    return messages_json(rows) if fmt == 'json' else messages_jsonl(rows)
