"""Takes the pictures of the README and the docs again: `uv run python tests/shots.py`.

The engine is the fake one of the tests and the data is made up, so nothing touches the network
or the user's folder. Linux with Qt.

`--fill` takes no picture: it puts the made-up data in the default profile, for the `publish`
workflow to photograph the packaged app on each system. It stops if Sonare already has data there.
"""

import json
import os
import random
import sys
import tempfile
import time
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

# the language is read once, at the import
os.environ['SONARE_LANG'] = 'en'
os.environ['QT_SCALE_FACTOR'] = '2'  # two pixels for each one of SIZE: sharp on any screen
if '--fill' not in sys.argv:
    os.environ['XDG_DATA_HOME'] = tempfile.mkdtemp()

from ardor.testing import Tester, capture
from ardor.tree import UNSET

from sonare import runtime
from sonare.app import build
from sonare.automation import store as scripts
from sonare.automation.templates import build as template
from sonare.diagnostics.state import DiagState
from sonare.paths import root_dir
from sonare.settings.variables import variables
from sonare.state import Sonare
from sonare.storage import Store
from sonare.telephony.models import (
    TRANSPORTS,
    Account,
    CallRecord,
    EngineStarted,
    RegistrationChanged,
    RtpSample,
    SipMsg,
)
from sonare.vault import Vault

SIMPLE_PHONE = version('simple-phone')
OUT = Path(__file__).parent.parent / 'docs' / 'images'
SIZE = (1440, 900)
PEER = 'sip:+15551340179@sip.example.com'
ACCOUNTS = (
    Account('a1', 'Support line', 'sip.example.com', '2001'),
    Account('a2', 'Sales', 'sip.example.com', '2002'),
    Account('a3', 'Lab trunk', 'pbx.example.net', 'lab-01'),
    Account('a4', 'Carrier test', 'sbc.example.org', '551155550100', register=False),
    Account('a5', 'Home office', 'voip.example.com', '3105'),
)
ENDS = [(200, 'OK')] * 15 + [(486, 'Busy Here')] * 3 + [(480, 'Temporarily Unavailable')] * 2
ENDS += [(404, 'Not Found'), (487, 'Request Terminated'), (503, 'Service Unavailable')]
VARIABLES = (
    ('server', 'text', 'sip.example.com'),
    ('ivr_number', 'text', '+15550100'),
    ('test_numbers', 'list', '+15550101\n+15550102\n+15550103'),
)
# file, page, look: the default accent keeps the Sonare icon white on dark
SHOTS = (
    ('home', 'home', 'dark', 'neutral', 'default'),
    ('history', 'history', 'dark', 'neutral', 'default'),
    ('scripts', 'automation', 'dark', 'neutral', 'default'),
    ('tools', 'tools', 'dark', 'neutral', 'default'),
    ('home-light', 'home', 'light', 'neutral', 'violet'),
    ('history-light', 'history', 'light', 'neutral', 'violet'),
    ('scripts-light', 'automation', 'light', 'neutral', 'violet'),
    ('tools-light', 'tools', 'light', 'neutral', 'violet'),
    ('settings-blue', 'settings', 'dark', 'slate', 'blue'),
    ('scripts-green', 'automation', 'dark', 'stone', 'green'),
    ('accounts-orange', 'accounts', 'dark', 'neutral', 'orange'),
)


# a call refused by the trunk, as sngrep shows it
HERE, THERE = '192.0.2.10:5070', '198.51.100.20:5060'
STEPS = (  # (time, sent, first line, CSeq, branch)
    ('00.100', True, 'INVITE', '1 INVITE', 1),
    ('00.142', False, '401 Unauthorized', '1 INVITE', 1),
    ('00.150', True, 'ACK', '1 ACK', 1),
    ('00.162', True, 'INVITE', '2 INVITE', 2),
    ('00.205', False, '100 Trying', '2 INVITE', 2),
    ('01.480', False, '503 Service Unavailable', '2 INVITE', 2),
    ('01.488', True, 'ACK', '2 ACK', 2),
)


OFFER = (
    'v=0\no=- 1 1 IN IP4 192.0.2.10\ns=-\nc=IN IP4 192.0.2.10\nt=0 0\n'
    'm=audio 40000 RTP/AVP 8 0 9 101\na=rtpmap:101 telephone-event/8000\n\n'
)


def step(time_: str, sent: bool, line: str, cseq: str, branch: int) -> str:
    ends = (HERE, THERE) if sent else (THERE, HERE)
    first = f'{line} sip:+15550100@pbx.example.com SIP/2.0' if sent else f'SIP/2.0 {line}'
    extra = 'Max-Forwards: 70\n' if sent else ''
    extra += f'Contact: <sip:2001@{HERE}>\n' if line == 'INVITE' else ''
    extra += 'Reason: Q.850;cause=34;text="No circuit available"\n' if line[:3] == '503' else ''
    body = OFFER if line == 'INVITE' else ''
    extra += 'Content-Type: application/sdp\n' if body else ''
    size = len(body.replace('\n', '\r\n'))
    return (
        f'2026/12/22 10:00:{time_} {ends[0]} -> {ends[1]}\n{first}\n'
        f'Via: SIP/2.0/UDP {HERE};branch=z9hG4bK{branch}\n'
        'From: "Support" <sip:2001@sip.example.com>;tag=a1b2c3\n'
        'To: <sip:+15550100@pbx.example.com>\n'
        f'Call-ID: demo@192.0.2.10\nCSeq: {cseq}\n{extra}Content-Length: {size}\n\n{body}'
    )


TRACE = ''.join(step(*each) for each in STEPS)


PAYLOADS = {'PCMA': '8 PCMA/8000', 'PCMU': '0 PCMU/8000', 'G722': '9 G722/8000'}
OURS, THEIRS = '192.0.2.10', '198.51.100.20'


def dialog(r: CallRecord) -> tuple[SipMsg, ...]:
    """A call from INVITE to its end, as the ladder shows it."""
    out = not r.incoming
    target = r.remote if out else f'sip:2001@{OURS}:5070'
    start, end = r.started_at, r.ended_at
    steps: list[tuple[float, bool, str, str | None, int | None, str]] = [
        (start, out, f'INVITE {target} SIP/2.0', 'INVITE', None, '1 INVITE'),
        (start + 0.02, not out, 'SIP/2.0 100 Trying', None, 100, '1 INVITE'),
    ]
    if r.code not in (404, 503):
        ring = start + (r.pdd or 0.48)
        steps.append((ring, not out, 'SIP/2.0 180 Ringing', None, 180, '1 INVITE'))
    answered = r.answered_at or end
    steps += [
        (answered, not out, f'SIP/2.0 {r.code} {r.reason}', None, r.code, '1 INVITE'),
        (answered + 0.02, out, f'ACK {target} SIP/2.0', 'ACK', None, '1 ACK'),
    ]
    if r.answered_at is not None:
        ours = r.ended_by == 'local'
        bye = r.remote if ours else f'sip:2001@{OURS}:5070'
        steps += [
            (end, ours, f'BYE {bye} SIP/2.0', 'BYE', None, '7 BYE'),
            (end + 0.02, not ours, 'SIP/2.0 200 OK', None, 200, '7 BYE'),
        ]
    return tuple(message(r, *step) for step in steps)


def message(
    r: CallRecord, at: float, outgoing: bool, first: str, method: str | None, code: int | None,
    cseq: str,
) -> SipMsg:  # fmt: skip
    address = OURS if outgoing else THEIRS
    here, there = (
        f'"{r.account_label}" <sip:2001@sip.example.com>;tag=8d1f',
        f'<{r.remote}>;tag=c40e',
    )
    # who asked: the caller in the INVITE and its ACK, who hung up in the BYE
    asked = not r.incoming if cseq != '7 BYE' else r.ended_by == 'local'
    sender, receiver = (here, there) if asked else (there, here)
    head = (
        f'{first}\r\n'
        f'Via: SIP/2.0/UDP {OURS if asked else THEIRS}:5070;rport;branch=z9hG4bKPj7f3a\r\n'
        f'From: {sender}\r\nTo: {receiver}\r\n'
        f'Call-ID: {r.call_id}\r\nCSeq: {cseq}\r\nUser-Agent: Sonare\r\n'
    )
    if method is not None:
        head += 'Max-Forwards: 70\r\n'
    if cseq == '1 INVITE' and code in (None, 200):
        payload = PAYLOADS.get(r.codec or 'PCMA', '96 opus/48000/2')
        first_pt = payload.split()[0]
        others = [x for x in ('8', '0', '9') if x != first_pt] if code is None else []
        offered = ' '.join([first_pt, *others])
        head += (
            f'Contact: <sip:2001@{address}>\r\n'
            f'Content-Type: application/sdp\r\n\r\nv=0\r\no=- 1 1 IN IP4 {address}\r\ns=-\r\n'
            f'c=IN IP4 {address}\r\nt=0 0\r\nm=audio 40000 RTP/AVP {offered} 101\r\n'
            f'a=rtpmap:{payload}\r\na=rtpmap:101 telephone-event/8000\r\n'
        )
    return SipMsg(
        at, outgoing, f'{THEIRS}:5060', 'udp', first, method, code, cseq, r.call_id, head + '\r\n'
    )


def calls(store: Store) -> None:
    rnd = random.Random(7)  # noqa: S311  the same pictures every time
    now = time.time()
    midnight = time.mktime((*time.localtime(now)[:3], 0, 0, 0, 0, 0, -1))
    today = min(8 * 3600, max(now - midnight - 900, 0))
    for n in range(180):
        account = rnd.choice(ACCOUNTS)
        # the first ones are from today, the others spread over two weeks
        age = 900 + rnd.random() * today if n < 14 else rnd.random() ** 1.6 * 14 * 86400 + 4000
        start, wait = now - age, rnd.uniform(2, 11)
        code, reason = rnd.choice(ENDS)
        ok = code == 200
        talk = rnd.uniform(20, 600) if ok else 0.0
        peer = f'sip:+1555{rnd.randint(100, 199)}01{rnd.randint(0, 99):02d}@{account.server}'
        incoming = rnd.random() < 0.4
        record = CallRecord(
            f'd{n}',
            account.id,
            incoming,
            peer,
            start,
            start + wait if ok else None,
            start + wait + talk,
            talk,
            code,
            reason,
            call_id=f'demo-{n}',
            codec=rnd.choice(('PCMA', 'PCMU', 'opus', 'G722')) if ok else None,
            mos=min(4.5, round(rnd.gauss(4.25, 0.15), 2)) if ok else None,
            answer_time=wait if ok else None,
            account_label=account.label,
            pdd=None if incoming else rnd.uniform(0.4, 2.5),
            ended_by=rnd.choice(('local', 'remote')),
        )
        store.add_call(record, dialog(record))


def traced_call(store: Store) -> None:
    """The newest call, with its SIP messages and RTP: the one the History picture opens."""
    start = time.time() - 240
    rtp = tuple(
        RtpSample(start + 7 + n * 5, 'PCMA', 250 * n, 0, 0.0, 2.1, 250 * n, 0, 1.8, 24.0, 4.38)
        for n in range(1, 37)
    )
    record = CallRecord(
        'demo',
        'a1',
        False,
        PEER,
        start,
        start + 6.1,
        start + 192.1,
        186.0,
        200,
        'OK',
        call_id='demo-call@192.0.2.10',
        codec='PCMA',
        mos=4.38,
        answer_time=6.1,
        account_label='Support line',
        pdd=0.48,
        ended_by='remote',
    )
    store.add_call(record, dialog(record), rtp)


def filled(
    mode: str, base: str, accent: str, path: Path | str = ':memory:', register: bool = True
) -> Store:
    store = Store(path)
    for account in ACCOUNTS if register else [replace(a, register=False) for a in ACCOUNTS]:
        store.save_account(account)
    calls(store)
    traced_call(store)
    for name, kind, value in VARIABLES:
        variables.save(store, variables.Variable(name, kind, ((variables.DEFAULT_ENV, value),)))
    scripts.create(store.db)
    for name in ('check_ivr', 'measure', 'monitor', 'ivr'):
        scripts.save(store.db, template(name))
    store.set('look', json.dumps({'mode': mode, 'base': base, 'accent': accent}))
    store.set('theme', mode)
    return store


def shot(name: str, page: str, mode: str, base: str, accent: str) -> None:
    from conftest import FakeEngine  # here: it asks for Portuguese, after the import above

    store, engine = filled(mode, base, accent), FakeEngine()
    folder, vault = Path(tempfile.mkdtemp()), Vault(persistent=False)
    for account in ACCOUNTS:  # no "No password" badge; it stays in memory
        vault.set(account.id, 'demo', remember=False)
    app = build(runtime.Runtime(store, vault, engine, recordings=folder))

    def ready(ui: Tester[Sonare]) -> None:
        engine.events.put(EngineStarted(('PCMA', 'PCMU', 'opus', 'G722'), SIMPLE_PHONE, TRANSPORTS))
        for account in ACCOUNTS:
            if account.register:
                engine.events.put(RegistrationChanged(account.id, 200, 'OK', True))
        ui.session.submit(ui.session.apply_handler, Sonare.pump).result()
        ui.navigate(page)
        if page == 'history':
            newest = store.calls(limit=1)[0]
            ui.session.submit(
                ui.session.apply_handler, DiagState.open_record, UNSET, newest.id
            ).result()
            ui.settle()
            ui.send('sip-0', 'h1')
        if page == 'tools':
            ui.click('tool-trace')
            ui.type('trace-input', TRACE)
        ui.settle()

    capture(app, OUT / f'{name}.png', size=SIZE, before=ready)
    print(name)


def fill() -> None:
    database = root_dir() / 'sonare.db'
    if database.exists():
        raise SystemExit(f'{database} already exists')
    # without registration: these servers do not exist, and the engine is the real one
    filled('dark', 'neutral', 'default', database, register=False).close()


if __name__ == '__main__':
    if '--fill' in sys.argv:
        fill()
    else:
        for each in SHOTS:
            shot(*each)
