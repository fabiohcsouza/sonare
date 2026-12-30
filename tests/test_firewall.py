"""Windows Firewall: the query and allow scripts stay quoted and follow the prompt."""

import subprocess
import threading
from types import SimpleNamespace

from sonare import firewall
from sonare.telephony.models import Event, FirewallChecked


def test_query_script_quotes_the_program_and_reads_the_active_profiles() -> None:
    script = firewall._query_script("C:\\Tools\\O'Brien\\sonare.exe")

    assert "C:\\Tools\\O''Brien\\sonare.exe" in script
    assert 'New-Object -ComObject HNetCfg.FwPolicy2' in script
    assert '$active = [int]$fw.CurrentProfileTypes' in script
    assert 'foreach ($p in 1, 2, 4)' in script
    assert '($active -band $p)' in script
    assert 'DefaultInboundAction($p) -eq 0' in script
    assert '$rule.Profiles -band $profiles' in script
    assert 'if ($rule.Action -eq 0)' in script
    assert 'elseif ($rule.Action -eq 1)' in script
    assert "'ok'" in script
    assert "'missing'" in script
    assert "'blocked'" in script


def test_program_path_is_the_base_interpreter_behind_a_windows_venv(monkeypatch, tmp_path) -> None:
    real = tmp_path / 'python.exe'
    real.write_text('')
    monkeypatch.setattr(firewall.sys, '_base_executable', str(real), raising=False)
    monkeypatch.setattr(firewall.sys, 'executable', str(tmp_path / 'python-stub.exe'))
    assert firewall._program() == str(real.resolve())


def test_program_path_uses_the_packaged_launcher_when_sys_executable_is_empty(
    monkeypatch, tmp_path
) -> None:
    exe = tmp_path / 'Sonare.exe'
    exe.write_text('')
    monkeypatch.setattr(firewall.sys, 'executable', '')
    monkeypatch.setattr(firewall.sys, '_base_executable', '', raising=False)
    monkeypatch.setattr(firewall.sys, 'orig_argv', [str(exe)])
    assert firewall._program() == str(exe.resolve())


def test_program_path_falls_back_to_sys_executable_without_a_base_interpreter(
    monkeypatch, tmp_path
) -> None:
    exe = tmp_path / 'python.exe'
    exe.write_text('')
    monkeypatch.setattr(firewall.sys, 'executable', str(exe))
    monkeypatch.setattr(firewall.sys, '_base_executable', '', raising=False)
    assert firewall._program() == str(exe.resolve())


def test_allow_script_adds_one_rule_for_the_program() -> None:
    script = firewall._allow_script('C:\\Sonare\\sonare.exe')

    assert "New-NetFirewallRule -DisplayName 'Sonare'" in script
    assert '-Direction Inbound -Program $exe -Action Allow -Profile Any' in script
    assert "Remove-NetFirewallRule -DisplayName 'Sonare'" in script
    assert 'Get-NetFirewallRule -Direction Inbound -Action Block' in script
    assert 'Get-NetFirewallApplicationFilter' in script
    assert '([string]$filter.Program).Trim' in script


def test_the_prompt_runs_powershell_elevated_with_the_encoded_script() -> None:
    inner = firewall._allow_script('C:\\Sonare\\sonare.exe')
    outer = firewall._elevated(inner)

    assert '-Verb RunAs' in outer
    assert firewall._encoded(inner) in outer
    assert 'powershell.exe' in outer


def test_query_reads_only_the_known_answers(monkeypatch) -> None:
    calls: list[list[str]] = []

    def run(args, **_kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout='missing\n')

    monkeypatch.setattr(subprocess, 'run', run)
    assert firewall._query('C:\\Sonare\\sonare.exe') == 'missing'
    assert calls[0][0] == 'powershell.exe'
    assert '-EncodedCommand' in calls[0]

    monkeypatch.setattr(
        subprocess, 'run', lambda *_a, **_k: SimpleNamespace(returncode=1, stdout='ok\n')
    )
    assert firewall._query('C:\\Sonare\\sonare.exe') == 'unknown'
    monkeypatch.setattr(
        subprocess, 'run', lambda *_a, **_k: SimpleNamespace(returncode=0, stdout='banana\n')
    )
    assert firewall._query('C:\\Sonare\\sonare.exe') == 'unknown'


def test_check_reports_its_result_in_the_background(monkeypatch) -> None:
    monkeypatch.setattr(firewall, 'status', lambda: 'missing')
    seen: list[Event] = []
    done = threading.Event()

    def put(event: Event) -> None:
        seen.append(event)
        done.set()

    firewall.check(put)
    assert done.wait(2)
    assert seen == [FirewallChecked('missing')]


def test_allow_follows_the_elevated_process_until_it_exits(monkeypatch) -> None:
    class Process:
        def __init__(self) -> None:
            self.code: int | None = None

        def poll(self) -> int | None:
            return self.code

    process = Process()
    monkeypatch.setattr(firewall.sys, 'platform', 'win32')
    monkeypatch.setattr(firewall.subprocess, 'Popen', lambda *_a, **_k: process)
    assert firewall.start_allow()
    assert firewall.poll_allow() is None
    process.code = 0
    assert firewall.poll_allow() is True
    assert firewall.poll_allow() is None
