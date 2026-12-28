"""The Start menu entry of a Sonare installed with `uv tool install`, which only adds commands."""

from __future__ import annotations

import logging
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

from sonare.paths import ASSETS

# the paths go in the environment: nothing of them is read as PowerShell
_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    '$s = (New-Object -ComObject WScript.Shell).CreateShortcut('
    "(Join-Path ([Environment]::GetFolderPath('Programs')) 'Sonare.lnk')); "
    '$s.TargetPath = $env:SONARE_TARGET; $s.IconLocation = $env:SONARE_ICON; $s.Save()'
)
TIMEOUT_S = 30
log = logging.getLogger(__name__)


def add_start_menu() -> None:
    """On Windows, once: an entry the person removes stays removed. It opens `sonarew`, which
    has no console window."""
    tool = Path(sys.prefix)
    target, marker = tool / 'Scripts' / 'sonarew.exe', tool / 'start-menu'  # gone on uninstall
    if sys.platform != 'win32' or '--headless' in sys.argv or marker.exists():
        return
    if not (tool / 'uv-receipt.toml').is_file() or not target.is_file():
        return  # the installer makes its own entry, and a `uvx` run is not installed
    system = Path(os.environ.get('SYSTEMROOT', r'C:\Windows'))  # not one in the current folder
    powershell = system / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
    env = os.environ | {
        'SONARE_TARGET': str(target),
        'SONARE_ICON': str(ASSETS / 'icons' / 'sonare.ico'),
    }
    try:
        subprocess.run(  # noqa: S603  # nosec B603
            [str(powershell), '-NoProfile', '-NonInteractive', '-Command', _SCRIPT],
            env=env,
            check=True,
            capture_output=True,
            timeout=TIMEOUT_S,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        marker.touch()
    except (OSError, subprocess.SubprocessError) as error:
        log.warning('Start menu entry not created: %s', error)
