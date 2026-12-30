import os
import queue
import tempfile

os.environ['SONARE_LANG'] = 'pt-BR'  # tests read the UI in Portuguese
# no test reads or writes the real data folder (language, instance, database)
os.environ['XDG_DATA_HOME'] = os.environ['APPDATA'] = tempfile.mkdtemp()
os.environ['XDG_CONFIG_HOME'] = tempfile.mkdtemp()  # autostart never writes to the real ~/.config

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, override

import pytest
from ardor.testing import Tester

from sonare import firewall, runtime, updates
from sonare.app import build
from sonare.desktop import ArdorTray
from sonare.state import Sonare
from sonare.storage import Store
from sonare.telephony.captures import Captures
from sonare.telephony.engine import SipEngine
from sonare.telephony.models import EngineConfig
from sonare.vault import Vault

if TYPE_CHECKING:
    from sonare.telephony.models import Event

_fetch = updates.fetch


def _offline_fetch(url: str = updates.LATEST):
    """No test asks GitHub: the check is on by default. Set once, a late thread sees it too."""
    if url == updates.LATEST:
        raise OSError('offline in tests')
    return _fetch(url)


setattr(updates, 'fetch', _offline_fetch)  # noqa: B010 - ty refuses the plain assignment
if sys.platform == 'win32':  # the CI runner's firewall is not what the UI tests are about
    setattr(firewall, 'status', lambda: 'ok')  # noqa: B010


class FakeEngine(SipEngine):
    """The engine without PJSIP: records commands and lets the test inject events."""

    def __init__(self) -> None:
        self.events = queue.SimpleQueue()
        self.commands: list[tuple[Any, ...]] = []
        self.variables = {}
        self._accounts = {}
        self._scripted = {}
        self.config = EngineConfig()
        self.captures = Captures()

    @override
    def start(self, accounts=(), config=None) -> None:
        self.config = config or self.config
        self.commands.append(('start', tuple(accounts)))

    @override
    def stop(self) -> None:
        self.commands.append(('stop',))

    @override
    def _submit(self, action, fn, *args) -> None:
        self.commands.append((action, *args))


class Desk:
    """The app mounted without a window, with the fake engine."""

    def __init__(self, folder: Path | None = None, *, tray: bool = False) -> None:
        self.folder = folder or Path(tempfile.mkdtemp())  # no test goes to the real folder
        self.engine = FakeEngine()
        self.store = Store()
        self.services = runtime.Runtime(
            self.store,
            Vault(persistent=False),
            self.engine,
            recordings=self.folder / 'recordings',
        )
        if tray:  # Ardor's, as on Linux
            self.services.tray = ArdorTray(self.engine.events.put)
        self.ui = Tester(build(self.services))

    @property
    def state(self) -> Sonare:
        return self.ui.state

    def emit(self, *events: Event) -> None:
        for event in events:
            self.engine.events.put(event)
        self.ui.session.submit(self.ui.session.apply_handler, Sonare.pump).result()
        self.ui.settle()


@pytest.fixture
def desk(tmp_path: Path):
    desk = Desk(tmp_path)
    yield desk
    desk.ui.close()
