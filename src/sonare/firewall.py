"""Windows Firewall: incoming call audio (RTP) is dropped without an allow rule.

The SIP responses come back on the connection the phone opened; RTP arrives from another
port, so Windows drops it unless the program is allowed in. The rule is per executable:
an update in another folder asks again.
"""

from __future__ import annotations

import base64
import contextlib
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

RULE = 'Sonare'
TIMEOUT_S = 6
CREATE_NO_WINDOW = 0x08000000
_pending: subprocess.Popen[bytes] | None = None


def _quoted(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _encoded(script: str) -> str:
    return base64.b64encode(script.encode('utf-16-le')).decode('ascii')


def _powershell(script: str) -> list[str]:
    return [
        'powershell.exe',
        '-NoProfile',
        '-NonInteractive',
        '-ExecutionPolicy',
        'Bypass',
        '-EncodedCommand',
        _encoded(script),
    ]


def _query_script(exe: str) -> str:
    path = _quoted(exe)
    return f"""$exe = {path}
$profiles = @(Get-NetFirewallProfile -PolicyStore ActiveStore -ErrorAction Stop |
  Where-Object {{ $_.Enabled -and $_.DefaultInboundAction -eq 'Block' }} |
  ForEach-Object {{ [string]$_.Name }})
if (-not $profiles) {{ 'ok'; exit }}
$blocked = $false
$allowed = $false
$rules = @(Get-NetFirewallRule -Direction Inbound -Enabled True -ErrorAction SilentlyContinue)
foreach ($rule in $rules) {{
  $matched = [bool]($profiles | Where-Object {{ [string]$rule.Profile -match $_ }})
  $applies = [string]$rule.Profile -eq 'Any' -or $matched
  if (-not $applies) {{ continue }}
  $filter = $rule | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue
  if (-not $filter -or -not $filter.Program -or $filter.Program -eq 'Any') {{ continue }}
  $program = ([Environment]::ExpandEnvironmentVariables([string]$filter.Program)).Trim('"')
  if ($program -ine $exe) {{ continue }}
  if ($rule.Action -eq 'Block') {{ $blocked = $true }}
  elseif ($rule.Action -eq 'Allow') {{ $allowed = $true }}
}}
if ($blocked) {{ 'blocked' }} elseif ($allowed) {{ 'ok' }} else {{ 'missing' }}
"""


def _allow_script(exe: str) -> str:
    path = _quoted(exe)
    return f"""$exe = {path}
try {{
  Remove-NetFirewallRule -DisplayName {_quoted(RULE)} -ErrorAction SilentlyContinue
  New-NetFirewallRule -DisplayName {_quoted(RULE)} `
    -Description 'Sonare call audio (RTP)' `
    -Direction Inbound -Program $exe -Action Allow -Profile Any -Enabled True `
    -ErrorAction Stop | Out-Null
  exit 0
}} catch {{ exit 1 }}
"""


def _elevated(script: str) -> str:
    inner = _encoded(script)
    return f"""$code = {_quoted(inner)}
try {{
  $p = Start-Process -FilePath 'powershell.exe' -Verb RunAs -PassThru -Wait `
    -WindowStyle Hidden -ArgumentList @('-NoProfile','-NonInteractive', `
    '-ExecutionPolicy','Bypass','-EncodedCommand',$code)
  exit $p.ExitCode
}} catch {{ exit 1 }}
"""


def _query(exe: str) -> str:
    try:
        done = subprocess.run(  # noqa: S603  # nosec B603
            _powershell(_query_script(exe)),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            creationflags=CREATE_NO_WINDOW,
            check=False,
        )
    except OSError, subprocess.SubprocessError:
        return 'unknown'
    lines = done.stdout.split()
    answer = lines[-1].strip().lower() if done.returncode == 0 and lines else ''
    return answer if answer in {'ok', 'missing', 'blocked'} else 'unknown'


def status() -> str:
    """ok, missing, blocked, other (not Windows) or unknown (the check failed)."""
    if sys.platform != 'win32':
        return 'other'
    return _query(str(Path(sys.executable).resolve()))


def start_allow() -> bool:
    """Starts the UAC prompt that adds the rule; `poll_allow` follows it."""
    global _pending
    if _pending is not None and _pending.poll() is None:
        return True
    if sys.platform != 'win32':
        return False
    exe = str(Path(sys.executable).resolve())
    try:
        _pending = subprocess.Popen(  # noqa: S603  # nosec B603
            _powershell(_elevated(_allow_script(exe))),
            creationflags=CREATE_NO_WINDOW,
        )
    except OSError, subprocess.SubprocessError:
        return False
    return True


def poll_allow() -> bool | None:
    """None while the prompt is open; True when the rule was added."""
    global _pending
    if _pending is None:
        return None
    code = _pending.poll()
    if code is None:
        return None
    _pending = None
    return code == 0


def open_settings() -> None:
    """Opens the Windows Defender Firewall window to remove a block rule by hand."""
    if sys.platform != 'win32':
        return
    control = Path(os.environ.get('SYSTEMROOT', 'C:\\Windows')) / 'System32' / 'control.exe'
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        subprocess.Popen(  # noqa: S603  # nosec B603
            [str(control), 'firewall.cpl'], creationflags=CREATE_NO_WINDOW
        )
