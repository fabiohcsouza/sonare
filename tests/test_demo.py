"""The clickable demo of the site (`scripts/demo`): what a click on it leads to."""

from __future__ import annotations

import json
import re
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope='module')
def demo(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """The recording: the screens and the states of the phone, from a real run (its own process:
    it sets the language and the data folder, both read at import)."""
    out = tmp_path_factory.mktemp('demo')
    record = ROOT / 'scripts' / 'demo' / 'record.py'
    subprocess.run([sys.executable, str(record), str(out)], check=True, timeout=300)  # noqa: S603
    text = (out / 'screens.js').read_text(encoding='utf-8')
    assert 'share/tmp' not in text  # no folder of the build machine
    return json.loads(text.removeprefix('const DEMO = ').removesuffix(';\n'))


def targets(demo: dict[str, Any]) -> dict[str, dict[str, str | None]]:
    """Screen -> what each event leads to."""
    return {name: screen['on'] for name, screen in demo['screens'].items()}


def expand(value: Any, pool: list[Any]) -> Any:
    if isinstance(value, list):
        return [expand(item, pool) for item in value]
    if isinstance(value, dict):
        if '$' in value:
            return expand(pool[value['$']], pool)
        return {key: expand(item, pool) for key, item in value.items()}
    return value


def nodes(root: dict[str, Any]) -> Iterator[dict[str, Any]]:
    yield root
    for child in root.get('c') or ():
        yield from nodes(child)


def test_every_part_of_the_demo_is_reachable(demo) -> None:
    screens = targets(demo)
    phone = {f'@{state}' for state in demo['phone']}
    reached = {
        target for leads in screens.values() for target in leads.values() if target is not None
    }
    assert reached <= set(screens) | phone
    for part in (
        r'history', r'record-\d+', r'record-\d+-sip-view-\w+', r'home', r'home-accounts',
        r'contact-\d+', r'talk-.+', r'account-a\d', r'scr-[0-9a-f]+', r'tool-net-done', r'log-\d+',
        r'section-\w+',
    ):  # fmt: skip
        assert any(re.fullmatch(part, name) for name in reached), part


def test_a_calls_tabs_stay_on_that_call(demo) -> None:
    for name, leads in targets(demo).items():
        for target in leads.values():
            if target is not None and (call := re.match(r'(record-\d+)-', target)):
                assert name == call[1] or name.startswith(f'{call[1]}-'), (name, target)


def test_the_phone_opens_over_any_screen(demo) -> None:
    assert {'open', 'contacts', 'dock', 'dock-contacts'} <= set(demo['phone'])
    for name, leads in targets(demo).items():
        assert '@open' in leads.values(), name  # the round button
    opened = expand(demo['phone']['open'], demo['pool'])
    # the player types into these: the number field, the delete key and the keypad
    keys = {node['k'] for node in nodes(opened['dialer']) if node.get('k')}
    assert {'number', 'number-delete', 'message', 'key-1', 'key-0', 'key-#'} <= keys
