"""The server of the live pictures: an Asterisk in its own Docker network, with its config made from
the account list, and the host names of the pictures pointing to it.

The addresses are documentation ones (RFC 5737), so nothing real shows in a picture. The app runs
under `unshare`, with its own /etc/hosts: nothing on the system changes and no name is looked up
on the internet.
"""

import json
import os
import secrets
import socket
import struct
import subprocess  # nosec B404
import sys
import tempfile
import threading
import time
from pathlib import Path

NAME = 'sonare-shots'  # of the container and of the network
SUBNET, HOST_IP, SERVER_IP = '198.51.100.0/24', '198.51.100.1', '198.51.100.20'
# Asterisk 23, the one `~/dotfiles/vms/asterisk` uses
IMAGE = os.environ.get(
    'SHOTS_ASTERISK_IMAGE',
    'andrius/asterisk@sha256:9dd770172add68dd06eaf62396d74890b0df427906619c1cf0813afe0c5e4421',
)
# any local image with `tc`, to give the keep alive bars a latency to draw; never pulled
TC_IMAGE = os.environ.get('SHOTS_TC_IMAGE', 'dockurr/windows:latest')
DNS_STUB_PORT = 5354
HOSTS = ('sip.example.com', 'voip.example.com', 'pbx.example.net', 'sbc.example.org')
# id, label, host, user, kind: 'register' or 'ip' (trunk)
ACCOUNTS = (
    ('a1', 'Support line', 'sip.example.com', '2001', 'register'),
    ('a2', 'Sales', 'sip.example.com', '2002', 'register'),
    ('a3', 'Lab trunk', 'pbx.example.net', 'lab-01', 'register'),
    ('a4', 'Carrier test', 'sbc.example.org', 'carrier-01', 'ip'),
    ('a5', 'Home office', 'voip.example.com', '3105', 'register'),
    ('a6', 'Reception', 'sip.example.com', '2003', 'register'),
    ('a7', 'Billing', 'sip.example.com', '2004', 'register'),
    ('a8', 'On call', 'sip.example.com', '2005', 'register'),
    ('a9', 'Warehouse', 'sip.example.com', '2006', 'register'),
    ('a10', 'Night desk', 'sip.example.com', '2007', 'register'),
    ('a11', 'Partner SBC', 'voip.example.com', 'partner-01', 'ip'),
    ('a12', 'Remote agent', 'voip.example.com', '3106', 'register'),
    ('a13', 'Lab phone', 'pbx.example.net', 'lab-02', 'register'),
    ('a14', 'Conference room', 'pbx.example.net', 'lab-03', 'register'),
)
# extension -> the line state its BLF shows
LINES = {
    '3001': 'INUSE',
    '3002': 'RINGING',
    '3003': 'NOT_INUSE',
    '3004': 'UNAVAILABLE',
    '3005': 'NOT_INUSE',
    '600': 'NOT_INUSE',
}
# what the other side writes back, in the order it is asked for
REPLIES = (
    ('3002', 'Field tech', 'On site now. The router had SIP ALG on, I turned it off.'),
    ('3002', 'Field tech', 'Registered again. Test call to the echo sounds clean.'),
    ('3001', 'NOC desk', 'Maintenance on the carrier trunk tonight at 23:00.'),
    ('3003', 'Front desk', 'Line 2003 is ringing fine again, thanks.'),
)


def run(*command: str, check: bool = True) -> str:
    done = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603  # nosec B603
    if check and done.returncode:
        raise SystemExit(f'{" ".join(command[:3])}: {done.stderr.strip()}')
    return done.stdout


def rasterisk(command: str) -> str:
    return run('docker', 'exec', NAME, 'asterisk', '-rx', command)


# ---------------------------------------------------------------- config


def endpoint(user: str, password: str) -> str:
    auth = f'auth = {user}\n' if password else ''
    secret = f'[{user}]\ntype = auth\nauth_type = userpass\nusername = {user}\n'
    return (
        f'[{user}](phone)\n{auth}aors = {user}\n'
        f'[{user}]\ntype = aor\nmax_contacts = 3\nremove_existing = yes\n'
        + (f'{secret}password = {password}\n' if password else '')
    )


def pjsip(passwords: dict[str, str]) -> str:
    transports = ''.join(
        f'[{proto}]\ntype = transport\nprotocol = {proto}\nbind = 0.0.0.0:{port}\n{extra}'
        for proto, port, extra in (
            ('udp', 5060, ''),
            ('tcp', 5060, ''),
            ('tls', 5061, 'cert_file = /etc/asterisk/lab.crt\nmethod = tlsv1_2\n'
             'priv_key_file = /etc/asterisk/lab.key\n'),
        )
    )  # fmt: skip
    head = (
        '[global]\ntype = global\nuser_agent = Demo PBX\n'
        'endpoint_identifier_order = header,username,ip,anonymous\n'
        '[phone](!)\ntype = endpoint\ncontext = lab\nsubscribe_context = lab\n'
        'message_context = messages\nallow_subscribe = yes\ndisallow = all\nallow = ulaw,alaw\n'
        'direct_media = no\nrtp_symmetric = yes\nforce_rport = yes\nrewrite_contact = yes\n'
    )
    users = ''.join(
        endpoint(user, '' if kind == 'ip' else passwords[user]) for _, _, _, user, kind in ACCOUNTS
    )
    return transports + head + users + unchallenged()


def unchallenged() -> str:
    """The app sends OPTIONS and MESSAGE without credentials, so those two are not asked for one."""
    return (
        '[open](phone)\n[open-requests]\ntype = identify\nendpoint = open\n'
        'match_header = CSeq: /(OPTIONS|MESSAGE)/\n'
    )


def extensions() -> str:
    lab = '[lab]\nexten => s,1,Hangup()\n'
    lab += 'exten => 600,1,Answer()\n same => n,Echo()\n same => n,Hangup()\n'
    for number in LINES:
        lab += f'exten => {number},hint,Custom:{number}\n'
    messages = '[messages]\nexten => _X.,1,Hangup()\n'
    chat = '[chat]\n'
    for n, (number, name, body) in enumerate(REPLIES):
        chat += (
            f'exten => r{n},1,Answer()\n same => n,Set(MESSAGE(body)={body})\n'
            f' same => n,MessageSend(pjsip:2001,"{name}" <sip:{number}@sip.example.com>)\n'
            ' same => n,Hangup()\n'
        )
    return lab + messages + chat


def openssl(*args: str) -> None:
    run('openssl', *args)


def certificates(folder: Path) -> None:
    """A CA only this run trusts, and the server certificate it signs."""
    ca, ca_key = str(folder / 'ca.crt'), str(folder / 'ca.key')
    key, csr = str(folder / 'lab.key'), str(folder / 'lab.csr')
    names = ','.join(f'DNS:{h}' for h in HOSTS)
    (folder / 'san').write_text(
        f'subjectAltName={names}\nauthorityKeyIdentifier=keyid\nsubjectKeyIdentifier=hash\n'
    )
    openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '365',
            '-subj', '/CN=Example Demo CA', '-keyout', ca_key, '-out', ca,
            '-addext', 'keyUsage=critical,keyCertSign,cRLSign')  # fmt: skip
    openssl('req', '-newkey', 'rsa:2048', '-nodes', '-subj', f'/CN={HOSTS[0]}',
            '-keyout', key, '-out', csr)  # fmt: skip
    openssl('x509', '-req', '-in', csr, '-CA', ca, '-CAkey', ca_key, '-CAcreateserial',
            '-days', '90', '-extfile', str(folder / 'san'),
            '-out', str(folder / 'lab.crt'))  # fmt: skip
    (folder / 'lab.key').chmod(0o644)  # read by the asterisk user inside the container


def config(folder: Path, passwords: dict[str, str]) -> None:
    (folder / 'pjsip.conf').write_text(pjsip(passwords))
    (folder / 'extensions.conf').write_text(extensions())
    (folder / 'rtp.conf').write_text('[general]\nrtpstart = 10000\nrtpend = 10100\n')
    certificates(folder)


# ---------------------------------------------------------------- container


def start(folder: Path) -> None:
    run('docker', 'network', 'create', '--subnet', SUBNET, '--gateway', HOST_IP, NAME)
    run('docker', 'create', '--pull', 'never', '--name', NAME, '--network', NAME,
        '--ip', SERVER_IP, IMAGE)  # fmt: skip
    for name in ('pjsip.conf', 'extensions.conf', 'rtp.conf', 'lab.crt', 'lab.key'):
        run('docker', 'cp', str(folder / name), f'{NAME}:/etc/asterisk/{name}')
    run('docker', 'start', NAME)
    wait_up()
    for number, state in LINES.items():
        rasterisk(f'devstate change Custom:{number} {state}')
    delay()


def wait_up() -> None:
    for _ in range(60):
        out = run('docker', 'exec', NAME, 'asterisk', '-rx', 'pjsip show transports', check=False)
        if ':5061' in out:
            return
        time.sleep(1)
    raise SystemExit('Asterisk did not start: docker logs ' + NAME)


def delay() -> None:
    """Optional: without a local image with `tc` the pings are just faster."""
    try:
        run(
            'docker', 'run', '--rm', '--pull', 'never', '--network', f'container:{NAME}',
            '--cap-add', 'NET_ADMIN', '--entrypoint', 'tc', TC_IMAGE,
            'qdisc', 'add', 'dev', 'eth0', 'root', 'netem', 'delay', '24ms', '14ms',
        )  # fmt: skip
    except SystemExit as failed:
        print(f'no latency added: {failed}')


def stop() -> None:
    run('docker', 'rm', '-fv', NAME, check=False)
    run('docker', 'network', 'rm', NAME, check=False)


# ---------------------------------------------------------------- DNS


def srv_answer(query: bytes) -> bytes:
    """`_sip*._udp.<host>`: one SRV record pointing to the host itself."""
    end = query.index(b'\0', 12)
    question, labels, at = query[12 : end + 5], [], 12
    while query[at]:
        labels.append(query[at + 1 : at + 1 + query[at]])
        at += 1 + query[at]
    port = 5061 if labels[0] == b'_sips' else 5060
    target = b''.join(bytes([len(x)]) + x for x in labels[2:]) + b'\0'
    record = struct.pack('!HHH', 10, 100, port) + target
    head = query[:2] + struct.pack('!HHHHH', 0x8180, 1, 1, 0, 0)
    return head + question + struct.pack('!HHHIH', 0xC00C, 33, 1, 300, len(record)) + record


def serve_dns() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST_IP, DNS_STUB_PORT))

    def loop() -> None:
        while True:
            query, sender = sock.recvfrom(512)
            sock.sendto(srv_answer(query), sender)

    threading.Thread(target=loop, daemon=True).start()


# ---------------------------------------------------------------- running


def isolated(folder: Path, names: list[str]) -> int:
    """This script again, with its own hosts file; only files are looked at for names."""
    lines = [f'{SERVER_IP} {" ".join(HOSTS)}', '127.0.0.1 localhost']
    (folder / 'hosts').write_text('\n'.join(lines) + '\n')
    (folder / 'nsswitch.conf').write_text('passwd: files\ngroup: files\nhosts: files\n')
    script = (
        'mount --bind "$1/hosts" /etc/hosts && mount --bind "$1/nsswitch.conf" /etc/nsswitch.conf '
        f'&& shift && exec unshare -U --map-user={os.getuid()} --map-group={os.getgid()} "$@"'
    )
    command = ['unshare', '-rm', 'sh', '-c', script, 'sh', str(folder)]
    command += [sys.executable, str(Path(__file__).parent), 'live', *names]
    env = os.environ | {'SHOTS_LAB': str(folder), 'SSL_CERT_FILE': str(folder / 'ca.crt')}
    env['PYTHON_KEYRING_BACKEND'] = 'keyring.backends.null.Keyring'
    return subprocess.run(command, env=env, check=False).returncode  # noqa: S603  # nosec B603


def main(names: list[str]) -> None:
    if (folder := os.environ.get('SHOTS_LAB')) is not None:  # inside `isolated`
        import live

        live.take(json.loads(Path(folder, 'passwords.json').read_text()), names)
        return
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        folder.chmod(0o755)
        passwords = {user: secrets.token_hex(12) for _, _, _, user, _ in ACCOUNTS}
        saved = folder / 'passwords.json'
        saved.touch(mode=0o600)
        saved.write_text(json.dumps(passwords))
        config(folder, passwords)
        stop()  # what a run that was cut left behind
        try:
            start(folder)
            code = isolated(folder, names)
        finally:
            stop()
    raise SystemExit(code)
