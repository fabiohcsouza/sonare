"""The MTU test: OPTIONS of growing sizes that no router may fragment, to find the largest IP packet
that reaches the SIP server. Only the way out is measured."""

from __future__ import annotations

import errno
import socket
import sys
import time
from dataclasses import dataclass
from typing import Any

from sonare.i18n import t
from sonare.tools.alg import MAX_DATAGRAM, TRIES, request
from sonare.tools.net import TIMEOUT_S

ETHERNET = 1500
UDP_HEAD, IPV4_HEAD, IPV6_HEAD = 8, 20, 40
MIN_WAIT_S = 0.5  # for an answer, once the server is known to give one
SLOWER = 4  # how much longer than the first answer a later one may take
TOO_BIG = (errno.EMSGSIZE, 10040)  # 10040: the same error in Windows


@dataclass(frozen=True)
class MtuReport:
    server: str
    mtu: int = 0  # the largest IP packet answered
    message: int = 0  # the largest SIP message in it
    told: bool = False  # the network refused the next size; if not, nothing answered it
    error: str = ''


def _whole(sock: socket.socket, v6: bool) -> None:
    """Never fragment what this socket sends. The `socket` module has no name for these options."""
    level = socket.IPPROTO_IPV6 if v6 else socket.IPPROTO_IP
    if sys.platform == 'win32':
        option, value = 14, 1  # IP_DONTFRAGMENT, IPV6_DONTFRAG
    elif sys.platform == 'darwin':
        option, value = 62 if v6 else 28, 1  # IPV6_DONTFRAG, IP_DONTFRAG
    else:
        option, value = 23 if v6 else 10, 3  # IP_MTU_DISCOVER: IP_PMTUDISC_PROBE
    sock.setsockopt(level, option, value)


@dataclass(frozen=True)
class Path:
    family: int
    address: tuple[Any, ...]  # as getaddrinfo gives it
    host: str

    @property
    def heads(self) -> int:
        return UDP_HEAD + (IPV6_HEAD if self.family == socket.AF_INET6 else IPV4_HEAD)

    def ask(self, packet: int, wait: float) -> int:
        """The size of the packet that was answered. 0 for `packet`: the smallest OPTIONS.
        Raises `TimeoutError`, or `OSError` with one of `TOO_BIG`."""
        with socket.socket(self.family, socket.SOCK_DGRAM) as sock:  # a late answer has no way in
            _whole(sock, self.family == socket.AF_INET6)
            sock.settimeout(wait)
            sock.connect(self.address)
            here, port = sock.getsockname()[:2]
            local = f'[{here}]:{port}' if ':' in here else f'{here}:{port}'
            data = request(self.host, self.address[1], local)[0].encode()
            if packet:
                data = padded(data, packet - self.heads)
            for left in reversed(range(TRIES)):
                sock.send(data)
                try:
                    sock.recv(MAX_DATAGRAM)
                    break
                except TimeoutError:
                    if not left:
                        raise
            return len(data) + self.heads


def padded(options: bytes, size: int) -> bytes:
    """The OPTIONS with a body that takes it to `size` bytes."""
    head = options.removesuffix(b'Content-Length: 0\r\n\r\n') + b'Content-Type: text/plain\r\n'
    # the length always takes four columns, so that every size can be made
    body = max(size - len(head) - len(b'Content-Length: 1234\r\n\r\n'), 0)
    return head + f'Content-Length: {body:>4}\r\n\r\n'.encode() + b'.' * body


def path_mtu(host: str, port: int, timeout: float = TIMEOUT_S) -> MtuReport:
    """Tries 1500, then halves the distance to what did not get through. Never raises."""
    server = f'{host}:{port}'
    try:
        found = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
        family, *_, address = min(found, key=lambda x: x[0] != socket.AF_INET)  # as the calls do
        path = Path(family, address, f'[{host}]' if ':' in host else host)
        started = time.monotonic()
        fits = path.ask(0, timeout)
        wait = min(timeout, max(MIN_WAIT_S, SLOWER * (time.monotonic() - started)))
        fits, told = _largest(path, fits, wait)
    except TimeoutError:
        return MtuReport(server, error=t('The server did not answer OPTIONS over UDP'))
    except (OSError, ValueError) as exc:
        return MtuReport(server, error=str(exc) or type(exc).__name__)
    return MtuReport(server, fits, fits - path.heads, told)


def _largest(path: Path, fits: int, wait: float) -> tuple[int, bool]:
    """The largest packet answered, and whether the network itself refused the next size."""
    over, size, told = ETHERNET + 1, ETHERNET, False
    while over - fits > 1:
        try:
            path.ask(size, wait)
        except TimeoutError:
            over, told = size, False
        except OSError as exc:
            if exc.errno not in TOO_BIG:
                raise
            over, told = size, True
        else:
            fits = size
        size = (fits + over) // 2
    return fits, told
