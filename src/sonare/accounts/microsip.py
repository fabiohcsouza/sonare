"""Accounts from MicroSIP's `microsip.ini`: `[Account1]`, `[Account2]`...

MicroSIP keeps its password encrypted; it is left behind and the account comes waiting for a
secret variable, as any imported account without a password.
"""

from __future__ import annotations

import configparser
import re
from typing import Any

SECTION = re.compile(r'account(\d+)', re.IGNORECASE)


def microsip_accounts(text: str) -> list[dict[str, Any]]:
    parser = configparser.RawConfigParser(strict=False, interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ValueError(str(exc)) from exc
    found = []
    for section in sorted(parser.sections(), key=_number):
        match = SECTION.fullmatch(section)
        if match is None:
            continue
        row = _account(parser, section)
        if row is not None:
            found.append(row)
    return found


def _number(section: str) -> int:
    match = SECTION.fullmatch(section)
    return int(match[1]) if match else 0


def _account(parser: configparser.RawConfigParser, section: str) -> dict[str, Any] | None:
    server, port = _host_port(parser.get(section, 'server', fallback=''))
    user = parser.get(section, 'username', fallback='').strip()
    if not server or not user:
        return None
    display = parser.get(section, 'displayname', fallback='').strip()
    row: dict[str, Any] = {
        'label': display or f'{user}@{server}',
        'server': server,
        'port': port,
        'user': user,
        'register': True,
    }
    for key, name in (
        ('authid', 'auth_user'),
        ('domain', 'domain'),
        ('proxy', 'proxy'),
        ('displayname', 'display_name'),
    ):
        value = parser.get(section, key, fallback='').strip()
        if value:
            row[name] = value
    srtp = parser.get(section, 'srtp', fallback='').strip().lower()
    if srtp in ('optional', 'mandatory'):
        row['srtp'] = srtp
    if parser.get(section, 'ice', fallback='').strip() == '1':
        row['ice'] = True
    return row


def _bracketed(value: str) -> tuple[str, int] | None:
    """`[host]` or `[host]:port`; None when the value is not in that form."""
    if not value.startswith('['):
        return None
    end = value.find(']')
    if end < 0:
        return None
    host, rest = value[1:end], value[end + 1 :]
    if rest.startswith(':') and rest[1:].isdigit():
        return host, int(rest[1:])
    return host, 5060


def _host_port(raw: str) -> tuple[str, int]:
    """MicroSIP's server may be `host` or `host:port`; `sip:` is stripped."""
    value = raw.strip()
    if value.lower().startswith('sip:'):
        value = value[4:]
    if (found := _bracketed(value)) is not None:
        return found
    host, sep, tail = value.rpartition(':')
    if sep and host and tail.isdigit() and value.count(':') == 1 and 1 <= int(tail) <= 65535:
        return host, int(tail)
    return value, 5060
