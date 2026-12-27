"""The pictures of the site's home page: the app as it runs, registered to the Asterisk of `lab`.

One session takes them all, in the order the data needs: keep alive pings first, then the messages
and the calls, which is what History and Logs show. Silent media, no sound card, no tray, no
notifications, and a data folder of its own.
"""

import copy
import json
import tempfile
import time
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from ardor.testing import Tester, _in_child
from ardor.transport.native import run_native
from ardor.tree import UNSET
from data import calls, traced_call
from lab import ACCOUNTS, DNS_STUB_PORT, HOST_IP, rasterisk, serve_dns

from sonare import runtime
from sonare.app import build
from sonare.automation import store as scripts
from sonare.automation.state import AutomationState
from sonare.automation.templates import build as template
from sonare.contacts import store as contacts
from sonare.contacts.messages import MessagesState
from sonare.desk import layout
from sonare.desk.state import DeskState
from sonare.diagnostics.state import DiagState
from sonare.logs.feed import feed
from sonare.logs.state import LogsState
from sonare.settings import prefs
from sonare.settings.state import SettingsState
from sonare.state import Sonare
from sonare.storage import Store
from sonare.telephony.engine import SipEngine
from sonare.telephony.models import RING_SILENT, Account
from sonare.tools import net
from sonare.vault import Vault

if TYPE_CHECKING:
    from collections.abc import Callable

    from sonare.journal import LogLine

OUT = Path(__file__).parents[2] / 'docs' / 'assets' / 'images' / 'app'
SIZE = (1180, 738)
TALL = {  # page -> window height: the ones whose content runs past SIZE, as tall as the content
    'home': 1700,
    'accounts': 1300,
    'history': 1600,
    'logs': 1180,
    'tools': 1180,
}
HISTORY_PANE = 28  # % of the split, about 300 px at SIZE: the call gets the room
SIP_PORT = 5100  # not 5070: a Sonare left open on this computer keeps it
PING_SECONDS = 80  # one OPTIONS every 5 s: enough bars
LOOKS = (('', 'dark', 'default'), ('-light', 'light', 'violet'))
PEOPLE = (
    ('NOC desk', '3001'),
    ('Field tech', '3002'),
    ('Front desk', '3003'),
    ('Escalations', '3004'),
    ('Dispatch', '3005'),
    ('Echo test', '600'),
)
# left and right columns of Home: the accounts, with keep alive, where the eye goes
HOME = (('today', 'rates', 'recent', 'codes', 'mos_day'), ('accounts', 'alerts', 'contacts'))


class Session:
    """The running app, driven without a window, and the camera."""

    def __init__(self, store: Store, vault: Vault, names: list[str]) -> None:
        engine = SipEngine(audio=False)
        self.store, self.names = store, names
        folder = Path(tempfile.mkdtemp())
        self.services = runtime.Runtime(store, vault, engine, recordings=folder)
        self.app = build(self.services)
        self.ui: Tester[Sonare] = Tester(self.app)

    def do(
        self, handler: Callable[..., object], value: object = UNSET, data: object = UNSET
    ) -> None:
        """Runs a handler as an event would: `handler(value, data)`."""
        self.ui.session.submit(self.ui.session.apply_handler, handler, data, value).result()
        self.ui.settle()

    def wait(self, seconds: float, until: Callable[[], object] | None = None) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end and not (until and until()):
            self.do(Sonare.pump)
            self.do(Sonare.monitor_tick)
            time.sleep(0.5)

    def page(self, name: str, *, sidebar: bool = False) -> None:
        if self.ui.state.collapsed == sidebar:
            self.do(Sonare.toggle_sidebar)
        self.ui.navigate(name)
        self.ui.settle()

    def shoot(self, name: str) -> None:
        """Dark and light of what is on screen (`capture` would start another app)."""
        if self.names and name not in self.names:
            return
        for suffix, mode, accent in LOOKS:
            look = replace(self.ui.state.prefs.look, mode=mode, base='neutral', accent=accent)
            self.do(SettingsState.restyle, look)
            self.do(Sonare.pump)
            shot = copy.copy(self.app)
            shot.size, shot.theme = (SIZE[0], TALL.get(name, SIZE[1])), mode
            shot.state, shot.start = self.ui.state, self.ui.page
            shot.on_start = shot.on_close = None
            path = OUT / f'{name}{suffix}.png'
            _in_child(lambda: run_native(shot, screenshot=path))  # noqa: B023  runs right here
            print(path.name, flush=True)

    def close(self) -> None:
        self.services.engine.stop()
        self.ui.close()


# ---------------------------------------------------------------- data


def account(id_: str, label: str, host: str, user: str, kind: str) -> Account:
    return Account(
        id_, label, host, user,
        kind='ip' if kind == 'ip' else 'register', ringtone=RING_SILENT, monitor=True,
    )  # fmt: skip


def seed(store: Store, vault: Vault, passwords: dict[str, str]) -> None:
    accounts = [account(*row) for row in ACCOUNTS]
    for found, row in zip(accounts, ACCOUNTS, strict=True):
        store.save_account(found)
        if row[4] != 'ip':
            vault.set(found.id, passwords[found.user], remember=False)
    calls(store, tuple(a for a in accounts if a.id != 'a11'))
    traced_call(store)
    contacts.create(store.db)
    for name, number in PEOPLE:
        person = contacts.Contact(0, name, (number,), favorite=True, account='a1', blf=True)
        contacts.save_contact(store.db, person)
    scripts.create(store.db)
    for name in ('check_ivr', 'measure', 'monitor', 'ivr'):
        scripts.save(store.db, template(name))
    prefs.save(store, prefs.Prefs(
        media='silent', sip_port=SIP_PORT, monitor_interval=5,
        bind_address=HOST_IP, public_address=HOST_IP,
    ))  # fmt: skip
    store.set('outgoing', 'a1')
    store.set('pane_sizes', json.dumps({'history': [HISTORY_PANE, 100 - HISTORY_PANE]}))
    store.set('home_layout', layout.dump(HOME))
    store.set('home_stats', '1')
    store.set('look', json.dumps({'mode': 'dark', 'base': 'neutral', 'accent': 'default'}))


# ---------------------------------------------------------------- scenes


def home(s: Session) -> None:
    s.page('home', sidebar=True)
    s.ui.change('accounts-tab', 'keepalive')
    s.shoot('home')


def accounts(s: Session) -> None:
    s.page('accounts')
    s.shoot('accounts')


def chat(s: Session) -> None:
    """A real exchange: what the app writes is accepted, what comes back the server sends."""
    s.page('messages')
    for n in (2, 3):
        rasterisk(f'channel originate Local/r{n}@chat application Wait 1')
        s.wait(2)
    s.do(MessagesState.show, '3002@sip.example.com', 'a1')
    s.do(MessagesState.send, 'Ticket 4471: the desk phone on 2003 drops calls. Can you check?')
    s.wait(3)
    rasterisk('channel originate Local/r0@chat application Wait 1')
    s.wait(3)
    s.do(MessagesState.send, 'Thanks. Does it stay registered now?')
    s.wait(3)
    rasterisk('channel originate Local/r1@chat application Wait 1')
    s.wait(3)
    s.do(MessagesState.send, 'Great, closing the ticket.')
    s.wait(3)


def dialpad(s: Session) -> None:
    """A call to the echo with the docked phone open, beside the monitored extensions."""
    s.do(Sonare.dial_typed, '600')
    s.wait(8, lambda: any(c.answered_at for c in s.ui.state.calls))
    s.page('contacts')  # dialing goes to History
    s.wait(10, lambda: all(p.status != 'unknown' for p in s.ui.state.contacts.presence))
    s.do(DeskState.toggle_dock)
    s.ui.type('number', '+15550100')
    s.wait(14)
    s.shoot('dialpad')
    s.do(Sonare.hangup_live)
    s.wait(10, lambda: not s.ui.state.calls)
    s.do(DeskState.toggle_dock)
    s.do(DeskState.close_dialer)


def ping(s: Session, line: LogLine) -> bool:
    tag = feed(s.services.journal).tags.get(line)
    return 'OPTIONS' in (tag.sip.raw if tag and tag.sip else line.text)


def logs(s: Session) -> None:
    s.do(Sonare.dial_typed, '999')  # no such extension: an error in the feed
    s.wait(4)
    s.do(Sonare.register, 'a1')
    # no new pings (the app's own timer too), and the unanswered ones give up after 32 s:
    # both looks get the same feed
    s.services.engine.options = lambda *_: None  # ty: ignore[invalid-assignment]
    s.wait(35)
    lines = s.services.journal.logs
    kept = [line for line in lines if not ping(s, line)]  # the keep alive drowns the rest
    lines.clear()
    lines.extend(kept)
    s.page('logs')
    s.do(LogsState.pick, next(line for line in reversed(kept) if '404' in line.text))
    s.shoot('logs')


def messages(s: Session) -> None:
    s.page('messages')
    s.do(MessagesState.show, '3002@sip.example.com', 'a1')
    s.shoot('messages')


def history(s: Session) -> None:
    echo = next(r for r in s.store.calls() if '600@' in r.remote)
    s.page('history')
    s.do(DiagState.open_record, echo.id)
    s.ui.send('sip-0', 'h1')
    s.ui.settle()
    s.shoot('history')


def tools(s: Session) -> None:
    serve_dns()
    net.nameserver = lambda *_: HOST_IP  # ty: ignore[invalid-assignment]
    net.DNS_PORT = DNS_STUB_PORT  # ty: ignore[invalid-assignment]
    s.page('tools')
    s.ui.click('tool-net')
    s.ui.type('net-host', 'sip.example.com')
    s.ui.click('net-check')
    s.wait(40, lambda: s.ui.state.tools.net_left == 0)
    s.shoot('tools')


def editor(s: Session) -> None:
    s.page('automation')
    found = next(x for x in scripts.scripts(s.store.db) if x.inputs and len(x.steps) == 7)
    s.do(AutomationState.open, found.id)
    s.do(AutomationState.zoom_by, -0.25)  # more of the flow
    s.shoot('scripts')


def take(passwords: dict[str, str], names: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    store, vault = Store(Path(tempfile.mkdtemp()) / 'sonare.db'), Vault(persistent=False)
    seed(store, vault, passwords)
    session = Session(store, vault, names)
    try:
        registered = sum(row[4] == 'register' for row in ACCOUNTS)
        session.wait(30, lambda: ready(session) >= registered)
        print(f'{ready(session)} accounts ready', flush=True)
        session.wait(PING_SECONDS if not names or 'home' in names else 10)
        for scene in (home, accounts, chat, dialpad, logs, messages, history, tools, editor):
            scene(session)
    finally:
        session.close()


def ready(s: Session) -> int:
    return sum(v.status == 'registered' for v in s.ui.state.accounts)
