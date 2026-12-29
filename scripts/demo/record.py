"""The clickable demo of the site: records screens of the real app, with made-up data and no engine,
and writes a page that shows them with Ardor's own renderer. Nothing is saved or sent.

`uv run python scripts/demo/record.py OUT_DIR [en|pt-BR]`
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tests' / 'shots')]  # the fake engine and the data
HERE = Path(__file__).parent
STATIC = Path(str(getattr(find_spec('ardor'), 'origin', ''))).parent / 'static'
START = 'UI.transport = location.protocol === "file:" ? nativeTransport() : webTransport();'
SHARED = 120  # characters: a part this long that repeats between screens is stored once
PAGE = """<!doctype html>
<html lang="{lang}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Sonare</title>
<link rel="stylesheet" href="ardor.css">
<div id="root"></div>
<script src="screens.js"></script>
<script src="renderer.js"></script>
</html>
"""


def walk(node: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """The node dictionaries of a recorded tree, the root first."""
    yield node
    for child in node.get('c') or ():
        yield from walk(child)


class Recorder:
    """Drives the app and keeps each screen, with what leads to it."""

    def __init__(self, ui: Any) -> None:
        self.ui = ui
        self.screens: dict[str, tuple[dict[str, Any], list[tuple[str, str, str]]]] = {}
        # (key of the element, event, data as JSON) -> screen
        self.leads: dict[tuple[str, str, str], str] = {}
        # the floating phone, drawn over any screen: state -> its nodes and leads
        self.phone: dict[str, dict[str, Any]] = {}
        self.phone_now: str | None = None

    def nodes(self) -> list[Any]:
        from ardor.tree import iter_nodes

        return list(iter_nodes(self.ui.tree))

    def keys(self, pattern: str) -> list[str]:
        found = (str(n.key) for n in self.nodes() if n.events and re.fullmatch(pattern, str(n.key)))
        return list(dict.fromkeys(found))

    @staticmethod
    def name_of(node: Any) -> str:
        return f'nav:{node.props.get("text")}' if node.kind == 'nav-item' else str(node.key)

    def run(self, handler: Any) -> None:
        """Runs a handler as an event would."""
        self.ui.session.submit(self.ui.session.apply_handler, handler).result()
        self.ui.settle()

    def mount(self) -> dict[str, Any]:
        """The last mount message, once the app settled."""
        self.ui.settle()
        self.ui.session.ready()
        self.ui.settle()
        return next(m for m in reversed(self.ui.transport.messages) if m['op'] == 'mount')

    def shot(self, screen: str, *leads: tuple[str, str, Any]) -> None:
        """Keeps what is on the app as `screen`, reached by any of `leads`."""
        mount = self.mount()
        on = [
            (f'{node.id} {event}', self.name_of(node), event)
            for node in self.nodes()
            for event in node.events
        ]
        self.screens[screen] = (json.loads(json.dumps(mount)), on)
        for key, event, data in leads:
            self.leads[key, event, json.dumps(data, separators=(',', ':'))] = screen

    def opens(self, page: str, screen: str) -> None:
        """The menu item of `page` leads to `screen`: the page with something open."""
        for lead, target in self.leads.items():
            if lead[0].startswith('nav:') and target == page:
                self.leads[lead] = screen

    def click(self, key: str, screen: str = '', *also: tuple[str, str, Any]) -> None:
        self.ui.click(key)
        self.shot(screen or key, (key, 'click', None), *also)

    def change(self, key: str, value: Any, screen: str) -> None:
        self.ui.change(key, value)
        self.shot(screen, (key, 'change', value))

    def tabs(self, key: str, screen: str) -> None:
        """One screen per choice of the tabs or toggle group `key`, ending on the first."""
        props = next(n.props for n in self.nodes() if n.key == key)
        options = props.get('options') or props['tabs']
        values = [o[0] if isinstance(o, (list, tuple)) else o['value'] for o in options]
        for value in [*values[1:], values[0]]:
            self.change(key, value, f'{screen}-{key}-{value}')

    def phone_shot(self, state: str) -> None:
        """Keeps the open phone as `state`: the nodes floating over any screen, with their leads."""
        children = self.mount()['tree']['c']
        fab = next(child for child in children if child.get('k') == 'fab')
        dialer = next((child for child in children if child.get('k') == 'dialer'), None)
        into = None
        if dialer is None:  # docked: a side panel inside the app shell
            shell = next(child for child in children if child.get('t') == 'app-shell')
            dialer = next(node for node in walk(shell) if node.get('k') == 'dialer')
            into = 'shell'
        self.phone[state] = {'fab': fab, 'dialer': dialer, 'into': into, 'on': {}}
        self.phone_now = state

    def phone_lead(self, state: str, key: str, event: str, data: Any, then: str | None) -> None:
        """In phone `state`, `key` leads to phone state `then`, or closes it (None)."""
        held = self.phone[state]
        node = next(
            node
            for root in (held['fab'], held['dialer'])
            for node in walk(root)
            if node.get('k') == key
        )
        address = f'{node["id"]} {event} {json.dumps(data, separators=(",", ":"))}'
        held['on'][address] = None if then is None else f'@{then}'

    def open_phone_state(self) -> str:
        if self.phone_now is None:
            raise RuntimeError('no phone is open')
        return self.phone_now

    def phone_click(self, key: str, then: str | None) -> None:
        """Clicks `key` in the open phone; afterwards the phone shows `then`, or closes (None)."""
        before = self.open_phone_state()
        self.ui.click(key)
        self.phone_lead(before, key, 'click', None, then)
        self.phone_after(then)

    def phone_change(self, key: str, value: Any, then: str | None) -> None:
        """Chooses `value` in the open phone's `key`; afterwards the phone shows `then`."""
        before = self.open_phone_state()
        self.ui.change(key, value)
        self.phone_lead(before, key, 'change', value, then)
        self.phone_after(then)

    def phone_after(self, then: str | None) -> None:
        if then is None:
            self.phone_now = None
        elif then in self.phone:  # already kept: same nodes and leads
            self.phone_now = then
        else:
            self.phone_shot(then)

    def dump(self) -> str:
        """The screens as JavaScript data, with the parts they share stored once."""
        pool: list[Any] = []
        seen: dict[str, int] = {}

        def share(value: Any) -> Any:
            if isinstance(value, list):
                value = [share(item) for item in value]
            elif isinstance(value, dict):
                value = {key: share(item) for key, item in value.items()}
            else:
                return value
            text = json.dumps(value, separators=(',', ':'))
            if len(text) < SHARED:
                return value
            if text not in seen:
                seen[text] = len(pool)
                pool.append(value)
            return {'$': seen[text]}

        by_element: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
        for (key, event, data), screen in self.leads.items():
            by_element[key, event].append((data, screen))

        def fits(target: str, screen: str) -> bool:
            # every call has the same tabs and SIP rows: one call's tabs open only on that call
            call = re.match(r'(record-\d+)-', target)
            return not call or screen == call[1] or screen.startswith(f'{call[1]}-')

        screens = {}
        for name, (mount, on) in self.screens.items():
            found = {
                f'{address} {data}': target
                for address, key, event in on
                for data, target in by_element.get((key, event), ())
                if fits(target, name)
            }
            screens[name] = {'mount': share(mount), 'on': found}
        phone = {
            state: {
                'fab': share(held['fab']),
                'dialer': share(held['dialer']),
                'into': held['into'],
                'on': held['on'],
            }
            for state, held in self.phone.items()
        }
        return json.dumps({'screens': screens, 'pool': pool, 'phone': phone}, separators=(',', ':'))


def open_app() -> Any:
    # here, after main() has set the language and the data folder, both read at import
    from ardor.testing import Tester

    from sonare import runtime
    from sonare.app import build
    from sonare.state import Sonare
    from sonare.telephony.models import TRANSPORTS, EngineStarted, RegistrationChanged
    from sonare.vault import Vault

    from conftest import FakeEngine  # isort: skip  (it asks for Portuguese: after sonare's import)
    from data import ACCOUNTS, filled  # isort: skip
    import sample

    engine, vault = FakeEngine(), Vault(persistent=False)
    for account in ACCOUNTS:
        vault.set(account.id, 'demo', remember=False)
    store = filled('dark', 'neutral', 'default')
    sample.seed(store, ACCOUNTS)
    sample.network()
    recordings = Path(os.environ['XDG_DATA_HOME']) / 'sonare' / 'recordings'  # hidden by record()
    ui = Tester(build(runtime.Runtime(store, vault, engine, recordings=recordings)))
    engine.events.put(
        EngineStarted(('PCMA', 'PCMU', 'opus', 'G722'), version('simple-phone'), TRANSPORTS)
    )
    for account in ACCOUNTS:
        if account.register:
            engine.events.put(RegistrationChanged(account.id, 200, 'OK', True))
    for event in sample.events(ACCOUNTS):
        engine.events.put(event)
    ui.session.submit(ui.session.apply_handler, Sonare.pump).result()
    return ui


def record() -> str:
    ui = open_app()
    import tour

    from sonare.state import Sonare
    from sonare.ui.commands import ALL_PAGES

    recorder = Recorder(ui)
    for page, (title, _icon) in ALL_PAGES.items():
        ui.navigate(page)
        if ui.state.collapsed == (page == 'home'):  # the menu is open only on Home
            recorder.run(Sonare.toggle_sidebar)
        nav = (f'nav:{title}', 'click', None)
        recorder.shot(page, nav)
        visit = getattr(tour, page, None)
        if visit:
            visit(recorder)
            ui.navigate(page)
    ui.navigate('home')
    tour.phone(recorder)
    # the round button opens the phone on every screen
    recorder.leads['fab', 'click', 'null'] = '@open'
    ui.close()
    return recorder.dump()


def main(out: Path, lang: str) -> None:
    os.environ['SONARE_LANG'] = lang
    out.mkdir(parents=True, exist_ok=True)
    renderer = (STATIC / 'renderer.js').read_text(encoding='utf-8')
    if renderer.count(START) != 1:
        raise SystemExit('Ardor changed how its page starts: update scripts/demo')
    player = (HERE / 'player.js').read_text(encoding='utf-8')
    (out / 'renderer.js').write_text(renderer.replace(START, player), encoding='utf-8')
    (out / 'ardor.css').write_bytes((STATIC / 'ardor.css').read_bytes())
    with tempfile.TemporaryDirectory() as folder:  # all the app writes, gone at the end
        tempfile.tempdir = os.environ['XDG_DATA_HOME'] = os.environ['XDG_CONFIG_HOME'] = folder
        screens = record()
        # no build path: the tests' setup, imported while recording, moves the data folder
        screens = screens.replace(os.environ['XDG_DATA_HOME'], '~/.local/share')
        tempfile.tempdir = None
    (out / 'screens.js').write_text(f'const DEMO = {screens};\n', encoding='utf-8')
    (out / 'index.html').write_text(PAGE.format(lang=lang), encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'en')
