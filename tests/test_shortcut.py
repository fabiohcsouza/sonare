from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from sonare import shortcut

if TYPE_CHECKING:
    from pathlib import Path


def test_a_uv_tool_install_gets_one_start_menu_entry(tmp_path: Path, monkeypatch) -> None:
    ran = []
    monkeypatch.setattr(shortcut.subprocess, 'run', lambda *a, **kw: ran.append(kw['env']))
    monkeypatch.setattr(sys, 'platform', 'win32')
    monkeypatch.setattr(sys, 'prefix', str(tmp_path))

    shortcut.add_start_menu()  # not a uv tool: no receipt
    assert ran == []

    (tmp_path / 'Scripts').mkdir()
    (tmp_path / 'Scripts' / 'sonarew.exe').touch()
    (tmp_path / 'uv-receipt.toml').touch()
    with monkeypatch.context() as headless:
        headless.setattr(sys, 'argv', ['sonare', '--headless'])
        shortcut.add_start_menu()
    assert ran == []

    shortcut.add_start_menu()
    shortcut.add_start_menu()

    assert [env['SONARE_TARGET'] for env in ran] == [str(tmp_path / 'Scripts' / 'sonarew.exe')]
