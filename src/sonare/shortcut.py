"""The Start menu entry of a Sonare installed with `uv tool install`, which only adds commands."""

from __future__ import annotations

import ctypes
import logging
import os
import subprocess  # nosec B404
import sys
import uuid
from pathlib import Path

from sonare.paths import ASSETS

# the paths go in the environment: nothing of them is read as PowerShell
_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    '$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:SONARE_LINK); '
    '$s.TargetPath = $env:SONARE_TARGET; $s.IconLocation = $env:SONARE_ICON; $s.Save()'
)
TIMEOUT_S = 30
APP_ID = 'fabiohcsouza.Sonare'
log = logging.getLogger(__name__)


def own_taskbar_icon() -> None:
    """Without an id of its own, the taskbar may group the window under Python and show its icon.
    Before the window opens; the installer's app already has its own."""
    if sys.platform == 'win32' and (Path(sys.prefix) / 'uv-receipt.toml').is_file():
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)


def _com_bytes(value: str) -> ctypes.Array[ctypes.c_char]:
    return (ctypes.c_char * 16).from_buffer_copy(uuid.UUID(value).bytes_le)


def set_app_id(link: Path) -> None:
    """The process id on the .lnk too: without it, pinning the window pins `pythonw` and its icon.
    WScript.Shell cannot write it, so this goes through the shell's `IPropertyStore`."""

    if sys.platform != 'win32':
        return

    class Key(ctypes.Structure):  # PROPERTYKEY
        _fields_ = (('fmtid', ctypes.c_char * 16), ('pid', ctypes.c_ulong))

    class Value(ctypes.Structure):  # PROPVARIANT holding a string (VT_LPWSTR)
        _fields_ = (('vt', ctypes.c_ushort), ('reserved', ctypes.c_ushort * 3),
                    ('text', ctypes.c_wchar_p), ('pad', ctypes.c_void_p))  # fmt: skip

    ctypes.oledll.ole32.CoInitialize(None)
    store = ctypes.c_void_p()
    ctypes.oledll.shell32.SHGetPropertyStoreFromParsingName(
        str(link), None, 2,  # GPS_READWRITE
        _com_bytes('886d8eeb-8cf2-4446-8d02-cdba1dbdcf99'), ctypes.byref(store),
    )  # fmt: skip
    vtable = ctypes.cast(store, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]

    def method(index: int, *types: type):
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(vtable[index])

    try:
        key = Key(_com_bytes('9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3').raw, 5)  # AppUserModel.ID
        value = Value(31, text=APP_ID)
        method(6, ctypes.POINTER(Key), ctypes.POINTER(Value))(
            store, ctypes.byref(key), ctypes.byref(value)
        )  # SetValue
        method(7)(store)  # Commit
    finally:
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])(store)  # Release


def add_start_menu() -> None:
    """On Windows, once: an entry the person removes stays removed. It opens `sonarew`, which
    has no console window."""
    tool = Path(sys.prefix)
    target = tool / 'Scripts' / 'sonarew.exe'
    marker, named = tool / 'start-menu-entry', tool / 'start-menu-id'  # gone on uninstall
    if sys.platform != 'win32' or '--headless' in sys.argv or named.exists():
        return
    if not (tool / 'uv-receipt.toml').is_file() or not target.is_file():
        return  # the installer makes its own entry, and a `uvx` run is not installed
    system = Path(os.environ.get('SYSTEMROOT', r'C:\Windows'))  # not one in the current folder
    powershell = system / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
    roaming = Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming')
    link = roaming / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Sonare.lnk'
    if marker.exists():  # made by an earlier version, without the id
        _name_entry(link, named)
        return
    env = os.environ | {
        'SONARE_LINK': str(link),
        'SONARE_TARGET': str(target),
        'SONARE_ICON': str(ASSETS / 'icons' / 'sonare.ico'),
    }
    try:
        subprocess.run(  # noqa: S603  # nosec B603
            [
                r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe',
                '-NoProfile',
                '-NonInteractive',
                '-Command',
                _SCRIPT,
            ],
            executable=str(powershell),
            env=env,
            check=True,
            capture_output=True,
            timeout=TIMEOUT_S,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if link.is_file():  # a PowerShell that saved nothing is tried again next time
            marker.touch()
            _name_entry(link, named)
        else:
            log.warning('Start menu entry not created: %s is missing', link)
    except (OSError, subprocess.SubprocessError) as error:
        log.warning('Start menu entry not created: %s', error)


def _name_entry(link: Path, named: Path) -> None:
    if not link.is_file():
        return  # removed by the person
    try:
        set_app_id(link)
        named.touch()
    except OSError as error:
        log.warning('Start menu entry has no app id: %s', error)
