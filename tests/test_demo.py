"""The clickable demo of the site (`scripts/demo`): what a click on it leads to."""

import json
import re
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope='module')
def screens(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict[str, str]]:
    """Screen -> what each event leads to, from a real recording (its own process: it sets the
    language and the data folder, both read at import)."""
    out = tmp_path_factory.mktemp('demo')
    record = ROOT / 'scripts' / 'demo' / 'record.py'
    subprocess.run([sys.executable, str(record), str(out)], check=True, timeout=300)  # noqa: S603
    text = (out / 'screens.js').read_text(encoding='utf-8')
    assert 'share/tmp' not in text  # no folder of the build machine
    found = json.loads(text.removeprefix('const DEMO = ').removesuffix(';\n'))['screens']
    return {name: screen['on'] for name, screen in found.items()}


def test_every_part_of_the_demo_is_reachable(screens) -> None:
    reached = {target for leads in screens.values() for target in leads.values()}
    assert reached <= set(screens)
    for part in (
        r'history', r'record-\d+', r'record-\d+-sip-view-\w+', r'home', r'home-accounts',
        r'contact-\d+', r'talk-.+', r'account-a\d', r'scr-[0-9a-f]+', r'tool-net-done', r'log-\d+',
        r'section-\w+',
    ):  # fmt: skip
        assert any(re.fullmatch(part, name) for name in reached), part


def test_a_calls_tabs_stay_on_that_call(screens) -> None:
    for name, leads in screens.items():
        for target in leads.values():
            if call := re.match(r'(record-\d+)-', target):
                assert name == call[1] or name.startswith(f'{call[1]}-'), (name, target)
