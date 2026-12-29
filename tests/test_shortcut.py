from __future__ import annotations

import sys
from pathlib import Path

from sonare import shortcut


def test_a_uv_tool_install_gets_one_start_menu_entry(tmp_path: Path, monkeypatch) -> None:
    ran = []
    saves = [False, True]  # the first PowerShell saves nothing

    def powershell(*_args, **kw) -> None:
        ran.append(kw['env'])
        if saves.pop(0):
            link = Path(kw['env']['SONARE_LINK'])
            link.parent.mkdir(parents=True)
            link.touch()

    named = []
    monkeypatch.setattr(shortcut.subprocess, 'run', powershell)
    monkeypatch.setattr(shortcut, 'set_app_id', named.append)
    monkeypatch.setenv('APPDATA', str(tmp_path / 'roaming'))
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

    for _ in range(3):  # tried again while the file is missing, then left alone
        shortcut.add_start_menu()

    assert [env['SONARE_TARGET'] for env in ran] == [str(tmp_path / 'Scripts' / 'sonarew.exe')] * 2
    assert [link.name for link in named] == ['Sonare.lnk']

    (tmp_path / 'start-menu-id').unlink()  # an entry an earlier version made
    shortcut.add_start_menu()
    assert len(named) == 2
    assert len(ran) == 2
