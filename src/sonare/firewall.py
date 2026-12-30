"""Windows Firewall: incoming call audio (RTP) is dropped without an allow rule.

The SIP responses come back on the connection the phone opened; RTP arrives from another
port, so Windows drops it unless the program is allowed in. The rule is per executable:
an update in another folder asks again.
"""

from __future__ import annotations

import base64
import subprocess  # nosec B404
import sys
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from sonare.telephony.models import FirewallChecked

if TYPE_CHECKING:
    from collections.abc import Callable

    from sonare.telephony.models import Event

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
    return f"""$ErrorActionPreference = 'Stop'
$exe = {path}
$fw = New-Object -ComObject HNetCfg.FwPolicy2
$active = [int]$fw.CurrentProfileTypes
$profiles = 0
foreach ($p in 1, 2, 4) {{
  if (($active -band $p) -and $fw.FirewallEnabled($p) -and $fw.DefaultInboundAction($p) -eq 0) {{
    $profiles = $profiles -bor $p
  }}
}}
if (-not $profiles) {{ 'ok'; exit }}
$blocked = $false
$allowed = $false
foreach ($rule in $fw.Rules) {{
  if ($rule.Direction -ne 1 -or -not $rule.Enabled) {{ continue }}
  if (-not ($rule.Profiles -band $profiles)) {{ continue }}
  $app = [string]$rule.ApplicationName
  if (-not $app -or $app -eq 'Any') {{ continue }}
  $program = ([Environment]::ExpandEnvironmentVariables($app)).Trim('"')
  if ($program -ine $exe) {{ continue }}
  if ($rule.Action -eq 0) {{ $blocked = $true }}
  elseif ($rule.Action -eq 1) {{ $allowed = $true }}
}}
if ($blocked) {{ 'blocked' }} elseif ($allowed) {{ 'ok' }} else {{ 'missing' }}
"""


def _allow_script(exe: str) -> str:
    # A dismissed Windows prompt leaves a block rule for the program; Allow replaces it.
    path = _quoted(exe)
    return f"""$exe = {path}
try {{
  Remove-NetFirewallRule -DisplayName {_quoted(RULE)} -ErrorAction SilentlyContinue
  Get-NetFirewallRule -Direction Inbound -Action Block -ErrorAction SilentlyContinue |
    Where-Object {{
      $filter = $_ | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue
      ([string]$filter.Program).Trim('"') -ieq $exe
    }} |
    Remove-NetFirewallRule -ErrorAction SilentlyContinue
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


def _program() -> str:
    """The running executable, as Windows Firewall names it.

    A venv starts the base Python; the packaged Windows app leaves `sys.executable` and
    `sys._base_executable` empty and runs from the launcher in `sys.orig_argv`.
    """
    if sys.executable:
        path = getattr(sys, '_base_executable', '') or sys.executable
    else:
        path = sys.orig_argv[0]
    return str(Path(path).resolve())


def status() -> str:
    """ok, missing, blocked, other (not Windows) or unknown (the check failed)."""
    if sys.platform != 'win32':
        return 'other'
    return _query(_program())


def check(put: Callable[[Event], object]) -> None:
    """Looks in the background: `put` gets a `FirewallChecked` when the query ends."""

    def run() -> None:
        put(FirewallChecked(status()))

    threading.Thread(target=run, name='sonare-firewall', daemon=True).start()


def start_allow() -> bool:
    """Starts the UAC prompt that adds the rule; `poll_allow` follows it."""
    global _pending
    if _pending is not None and _pending.poll() is None:
        return True
    if sys.platform != 'win32':
        return False
    exe = _program()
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
