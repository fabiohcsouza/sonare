"""The pictures of the README and the docs: the fake engine of the tests, nothing on the network."""

import tempfile
from importlib.metadata import version
from pathlib import Path

from ardor.testing import Tester, capture
from ardor.tree import UNSET
from data import ACCOUNTS, TRACE, filled

from sonare import runtime
from sonare.app import build
from sonare.automation.store import scripts
from sonare.diagnostics.state import DiagState
from sonare.paths import root_dir
from sonare.state import Sonare
from sonare.telephony.models import TRANSPORTS, EngineStarted, RegistrationChanged
from sonare.vault import Vault

SIMPLE_PHONE = version('simple-phone')
OUT = Path(__file__).parents[2] / 'docs' / 'assets' / 'images'
SIZE = (1440, 900)
# file, page, look: the default accent keeps the Sonare icon white on dark
SHOTS = (
    ('home', 'home', 'dark', 'neutral', 'default'),
    ('history', 'history', 'dark', 'neutral', 'default'),
    ('scripts', 'automation', 'dark', 'neutral', 'default'),
    ('tools', 'tools', 'dark', 'neutral', 'default'),
    ('home-light', 'home', 'light', 'neutral', 'violet'),
    ('settings-blue', 'settings', 'dark', 'slate', 'blue'),
    ('scripts-green', 'automation', 'dark', 'stone', 'green'),
    ('accounts-orange', 'accounts', 'dark', 'neutral', 'orange'),
)


def shot(name: str, page: str, mode: str, base: str, accent: str) -> None:
    from conftest import FakeEngine  # here: it asks for Portuguese, after the language is read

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
        if page != 'home':  # the sidebar is open only on Home
            ui.session.submit(
                ui.session.apply_handler, Sonare.toggle_sidebar, UNSET, UNSET
            ).result()
        ui.navigate(page)
        if page == 'accounts':
            ui.click(f'account-{ACCOUNTS[0].id}')
        if page == 'automation':
            ui.click(f'scr-{scripts(store.db)[0].id}')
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
