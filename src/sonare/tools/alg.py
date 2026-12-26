"""The SIP ALG test: an OPTIONS leaves with this machine's address in it, and the answer returns
the same headers (RFC 3261, 8.2.6.2). One that came back different was rewritten on the way."""

from __future__ import annotations

import ipaddress
import secrets
import socket
from dataclasses import dataclass

from sonare.i18n import t
from sonare.tools.net import TIMEOUT_S
from sonare.tools.sip import parse_message

TRIES = 2  # UDP may lose one
MAX_DATAGRAM = 65535


@dataclass(frozen=True)
class AlgReport:
    server: str
    local: str = ''  # the address this machine sent from
    answer: str = ''  # the first line of the response
    changed: tuple[tuple[str, str, str], ...] = ()  # (header, as it left, as it came back)
    near: bool = False  # the server has a private address: the router may be out of the way
    error: str = ''


def request(host: str, port: int, local: str) -> tuple[str, dict[str, str]]:
    """The OPTIONS, and the headers a response has to return as they are."""
    ident, address = secrets.token_hex(8), local.rsplit(':', 1)[0]
    echoed = {
        'Via': f'SIP/2.0/UDP {local};branch=z9hG4bK{ident};rport',
        'From': f'<sip:sonare@{address}>;tag={ident[:8]}',
        'Call-ID': f'{ident}@{address}',
    }
    target = f'sip:{host}:{port}'
    lines = [
        f'OPTIONS {target} SIP/2.0',
        *(f'{name}: {value}' for name, value in echoed.items()),
        f'To: <{target}>',
        'CSeq: 1 OPTIONS',
        f'Contact: <sip:sonare@{local}>',
        'Max-Forwards: 70',
        'Content-Length: 0',
    ]
    return '\r\n'.join(lines) + '\r\n\r\n', echoed


def rewritten(
    echoed: dict[str, str], local: str, answer: tuple[tuple[str, str], ...]
) -> tuple[tuple[str, str, str], ...]:
    """The headers whose address is not ours any more. `received` and `rport` are not a change:
    the server adds them after the address."""
    back: dict[str, str] = {}
    for name, value in answer:
        back.setdefault(name.lower(), value)
    found = []
    for name, sent in echoed.items():
        got = back.get(name.lower(), '')
        ours = local if name == 'Via' else local.rsplit(':', 1)[0]
        where = got.partition(';')[0].split()[-1:] == [ours] if name == 'Via' else ours in got
        if got and not where:
            found.append((name, sent, got))
    return tuple(found)


def sip_alg(host: str, port: int, timeout: float = TIMEOUT_S) -> AlgReport:
    """Sends the OPTIONS over UDP, what an ALG touches, and compares the answer. Never raises."""
    server, local = f'{host}:{port}', ''
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.connect((host, port))
            local = '{}:{}'.format(*sock.getsockname())
            near = ipaddress.ip_address(sock.getpeername()[0]).is_private
            text, echoed = request(host, port, local)
            answer = parse_message(_ask(sock, text.encode()).decode(errors='replace'))
    except TimeoutError:
        return AlgReport(server, local, error=t('The server did not answer OPTIONS over UDP'))
    except (OSError, ValueError) as exc:
        return AlgReport(server, local, error=str(exc) or type(exc).__name__)
    changed = rewritten(echoed, local, answer.headers)
    return AlgReport(server, local, answer.first_line, changed, near)


def _ask(sock: socket.socket, data: bytes) -> bytes:
    for _ in range(TRIES - 1):
        sock.send(data)
        try:
            return sock.recv(MAX_DATAGRAM)
        except TimeoutError:
            continue
    sock.send(data)
    return sock.recv(MAX_DATAGRAM)
