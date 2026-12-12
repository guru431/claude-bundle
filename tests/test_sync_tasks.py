"""`cron/admin/sync-tasks.ps1`, without registering anything.

The syncer runs elevated and writes to Task Scheduler, so its tests stay on the
paths that cannot: single functions defined out of the script with the rest of
it left unrun, and the read-only switches (-DryRun, -Verify) against a registry
of task names that exist nowhere.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from ps_helpers import ROOT, define_functions, ps_quote, requires_powershell, run_ps, run_ps_file

pytestmark = requires_powershell

SYNC = ROOT / "home-claude" / "cron" / "admin" / "sync-tasks.ps1"

windows_only = pytest.mark.skipif(
    sys.platform != "win32", reason="Task Scheduler cmdlets exist on Windows only")


def test_missing_and_extra_actions_and_triggers_require_sync(tmp_path: Path):
    """Ported from the meta-repo: a matching first object hides extra objects."""
    source = SYNC.read_text(encoding="utf-8-sig")
    start = source.index("    if ($current) {\n        $action_needs_change")
    comparison = source[start:source.index("    # WHY a task counts as changed.", start)]
    code = define_functions(SYNC, ["Get-XmlMonthDays", "Get-CurrentSummary",
                                  "Normalize-TaskArgs", "Test-UserChanged",
                                  "ConvertTo-DurationSpan"]) + r'''
$task = @{ trigger='Daily 09:00'; enabled=$true; hidden=$true; user='fixture-user'; runlevel='limited'; timeout_hours=1 }
$wantedExec = 'expected.exe'; $wantedArgs = 'args'; $description = 'desc'; $logonType = 'Password'
$wantedDelay = ''; $wantedRestartCount = '0'; $wantedRestartInterval = ''
$wantedRepeatEvery = ''; $wantedRepeatFor = ''
function Get-ScheduledTask {
    [pscustomobject]@{
        Actions = @((1..$script:actionCount | Where-Object { $script:actionCount -gt 0 }) | ForEach-Object {
            [pscustomobject]@{ Execute='expected.exe'; Arguments='args' }
        })
        Triggers = @((1..$script:triggerCount | Where-Object { $script:triggerCount -gt 0 }) | ForEach-Object {
            [pscustomobject]@{ CimClass=[pscustomobject]@{ CimClassName='MSFT_TaskDailyTrigger' }
                StartBoundary=$script:boundary; DaysOfWeek=$null; Delay=''; Repetition=$null }
        })
        Principal = [pscustomobject]@{ UserId='fixture-user'; RunLevel='Limited'; LogonType='Password' }
        Settings = [pscustomobject]@{ Enabled=$true; Hidden=$true; StartWhenAvailable=$true
            ExecutionTimeLimit='PT1H'; RestartCount=0; RestartInterval='' }
        Description='desc'
    }
}
foreach ($case in @(@(1,1,'2020-05-04T09:00:00'), @(0,1,'2020-05-04T09:00:00'),
                   @(2,1,'2020-05-04T09:00:00'), @(1,0,''), @(1,2,'2020-05-04T09:00:00'), @(1,1,''))) {
    $script:actionCount = $case[0]; $script:triggerCount = $case[1]; $script:boundary = $case[2]
    $current = Get-CurrentSummary 'Fixture'
    $trigger_needs_change = $false; $triggertype_needs_change = $false
    $dow_needs_change = $false; $dom_needs_change = $false
''' + comparison + r'''
    Write-Output ('{0}/{1}/{2}|{3}' -f $case[0], $case[1], [bool]$case[2], ($action_needs_change -or $triggertype_needs_change -or $trigger_needs_change))
}
'''
    result = run_ps(code, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    actual = dict(line.split("|", 1) for line in result.stdout.splitlines() if "|" in line)
    assert actual == {"1/1/True": "False", "0/1/True": "True", "2/1/True": "True",
                      "1/0/False": "True", "1/2/True": "True", "1/1/False": "True"}


def _deployment(tmp_path: Path, tasks: str) -> Path:
    """A bootstrapped registry whose tasks point into tmp and exist nowhere."""
    (tmp_path / "bin").mkdir(exist_ok=True)
    (tmp_path / "bin" / "_run-hidden.vbs").write_text("' stub\n", encoding="utf-8")
    reg = tmp_path / "registry.yaml"
    reg.write_text(
        "version: 1\n"
        "managed_marker: managed-by-registry\n"
        f"launcher: {tmp_path / 'bin' / '_run-hidden.vbs'}\n"
        "tasks:\n" + tasks, encoding="utf-8")
    return reg


def test_a_launcher_on_a_mapped_drive_is_a_session_zero_path(tmp_path: Path):
    """F52: the predicate saw the script and the executable but not the
    launcher, so `launcher: M:\\...` registered a Password task that exits 127."""
    code = define_functions(SYNC, ["Get-TaskRunPaths", "Test-PathOnMappedDrive"]) + r"""
function Test-DriveLetterMapped([string]$letter) { return ($letter.ToUpper() -eq 'M') }
$launcher = 'M:\bundle\bin\_run-hidden.vbs'
foreach ($kind in @('bash', 'python', 'cmd', 'vbs', 'python_local', 'exec')) {
    $task = @{ kind = $kind; script = 'C:\bundle\cron\job.sh'; execute = $null }
    $exec = if ($kind -eq 'python_local') { 'C:\Python\python.exe' } else { 'wscript.exe' }
    $action = @{ execute = $exec; script_path = $task.script }
    $bad = Get-TaskRunPaths $task $launcher $action | Where-Object { Test-PathOnMappedDrive $_ } | Select-Object -First 1
    Write-Output ("{0}={1}" -f $kind, $bad)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = dict(line.split("=", 1) for line in r.stdout.split() if "=" in line)
    # The three kinds that run through the launcher are caught ...
    for kind in ("bash", "python", "cmd"):
        assert lines[kind] == r"M:\bundle\bin\_run-hidden.vbs", lines
    # ... and the three that never touch it are not blamed for it.
    for kind in ("vbs", "python_local", "exec"):
        assert lines[kind] == "", lines


def test_s4u_is_refused_a_share_and_password_is_not(tmp_path: Path):
    """I15: an S4U task has no network credentials, so a UNC path is as dead to
    it as a mapped drive is to any session-0 task — and the advice must not
    send an S4U user to the UNC path it cannot use."""
    code = define_functions(SYNC, ["Get-SessionZeroProblem", "Get-TaskRunPaths",
                                   "Test-PathOnMappedDrive"]) + r"""
function Test-DriveLetterMapped([string]$letter) { return ($letter.ToUpper() -eq 'M') }
$local  = @{ name = 'T'; kind = 'python'; script = 'C:\bundle\cron\job.py' }
$share  = @{ name = 'T'; kind = 'python'; script = '\\host\share\cron\job.py' }
$cases = [ordered]@{
    's4u-share'         = @($share, 'C:\bundle\bin\_run-hidden.vbs', 'S4U')
    'password-share'    = @($share, 'C:\bundle\bin\_run-hidden.vbs', 'Password')
    's4u-local'         = @($local, 'C:\bundle\bin\_run-hidden.vbs', 'S4U')
    's4u-mapped'        = @($local, 'M:\bundle\bin\_run-hidden.vbs', 'S4U')
    'password-mapped'   = @($local, 'M:\bundle\bin\_run-hidden.vbs', 'Password')
    'interactive-mapped'= @($local, 'M:\bundle\bin\_run-hidden.vbs', 'Interactive')
}
foreach ($k in $cases.Keys) {
    $c = $cases[$k]
    $action = @{ execute = 'wscript.exe'; script_path = $c[0].script }
    Write-Output ("{0}|{1}" -f $k, (Get-SessionZeroProblem $c[0] $c[1] $action $c[2]))
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    got = dict(line.split("|", 1) for line in r.stdout.splitlines() if "|" in line)
    assert got["s4u-share"].startswith("[skipped: network path + S4U]"), got
    assert got["password-share"] == "", got
    assert got["s4u-local"] == "", got
    assert got["s4u-mapped"].startswith("[skipped: mapped drive + S4U]"), got
    assert "UNC" not in got["s4u-mapped"], got
    assert got["password-mapped"].startswith("[skipped: mapped drive + Password]"), got
    assert got["interactive-mapped"] == "", got


def test_repetition_is_registered_as_the_change_detection_expects(tmp_path: Path):
    """AtStartup/AtLogOn dropped repeat_every from the XML while the change
    detection still expected it, so such a task re-registered as `updated` on
    every sync and never repeated. The XML goes through Task Scheduler's own
    parser (COM, in memory — nothing is registered) and what it reads back must
    be what the detection wants."""
    code = define_functions(SYNC, ["Build-XmlTrigger", "Get-RepeatDuration", "Get-CalendarStart",
                                   "Build-TaskXml", "ConvertTo-DurationSpan"]) + r"""
$svc = New-Object -ComObject Schedule.Service
$svc.Connect()
$task = @{ name = 'T'; user = $env:USERNAME; hidden = $true; enabled = $true; runlevel = 'limited'; timeout_hours = 1 }
foreach ($c in @(@('AtStartup', ''), @('AtLogOn', ''), @('AtStartup', 'PT8H'),
                 @('Daily 01:00', ''), @('Weekly Sun 02:00', 'PT8H'))) {
    $xml = Build-TaskXml $task 'cmd.exe' '/c exit 0' 'probe' 'Interactive' (Build-XmlTrigger $c[0] 'PT1M' 'PT4H' $c[1])
    $def = $svc.NewTask(0)
    $def.XmlText = $xml
    $rep = $def.Triggers.Item(1).Repetition
    $wantFor = Get-RepeatDuration $c[0] 'PT4H' $c[1]
    $agree = ((ConvertTo-DurationSpan $rep.Interval) -eq (ConvertTo-DurationSpan 'PT4H')) -and
             ((ConvertTo-DurationSpan $rep.Duration) -eq (ConvertTo-DurationSpan $wantFor))
    Write-Output ("{0}|{1}|{2}|{3}" -f $c[0], $rep.Interval, $rep.Duration, $agree)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    rows = [line.split("|") for line in r.stdout.splitlines() if "|" in line]
    assert rows == [
        # Fired once, so no day-long default: repeat for as long as it is up.
        ["AtStartup", "PT4H", "", "True"],
        ["AtLogOn", "PT4H", "", "True"],
        ["AtStartup", "PT4H", "PT8H", "True"],
        ["Daily 01:00", "PT4H", "P1D", "True"],
        ["Weekly Sun 02:00", "PT4H", "PT8H", "True"],
    ], r.stdout


def test_an_unparsable_duration_is_not_the_empty_one(tmp_path: Path):
    """An unparsable duration came out as the same zero as an empty one: a
    repetition with a garbage interval compared equal to none at all, and the
    <Repetition> change printed [unchanged]. Now a WARN, and a value equal to
    nothing — the task is re-registered."""
    code = define_functions(SYNC, ["ConvertTo-DurationSpan"]) + r"""
foreach ($c in @(@('garbage-vs-empty', '10m', ''), @('empty-vs-empty', '', ''),
                 @('P1D-vs-PT24H', 'P1D', 'PT24H'), @('PT1H-vs-PT2H', 'PT1H', 'PT2H'))) {
    $ne = (ConvertTo-DurationSpan $c[1]) -ne (ConvertTo-DurationSpan $c[2])
    Write-Output ("{0}|{1}" -f $c[0], $ne)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    got = dict(line.split("|", 1) for line in r.stdout.splitlines() if "|" in line)
    assert got == {"garbage-vs-empty": "True", "empty-vs-empty": "False",
                   "P1D-vs-PT24H": "False", "PT1H-vs-PT2H": "True"}, got
    assert "WARN" in r.stdout and "10m" in r.stdout, r.stdout


def test_a_time_of_day_out_of_range_is_refused_not_rolled_over(tmp_path: Path):
    """`Daily 25:00` passed the trigger regex, and the start boundary was built
    with AddHours(25): the task was registered, silently, for one o'clock the
    next night. Only check-registry.py read the range — and the syncer is what
    applies a registry, checked or not."""
    code = define_functions(SYNC, ["Build-XmlTrigger", "Get-RepeatDuration",
                                   "Get-CalendarStart"]) + r"""
foreach ($spec in @('Daily 24:00', 'Daily 07:60', 'Weekly Mon 99:00', 'Monthly day=1 25:61',
                   'Monthly day=0 01:00', 'Monthly day=32 01:00', 'Daily 23:59')) {
    try { Build-XmlTrigger $spec '' '' '' | Out-Null; Write-Output "$spec|accepted" }
    catch { Write-Output ("$spec|" + $_.Exception.Message) }
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    got = dict(line.split("|", 1) for line in r.stdout.splitlines() if "|" in line)
    assert got.pop("Daily 23:59") == "accepted", got
    assert len(got) == 6 and all("out of range" in why for why in got.values()), got


def test_a_repeating_calendar_trigger_is_not_rolled_to_tomorrow(tmp_path: Path):
    """A slot already passed today rolls to tomorrow — except for a trigger with
    repeat_every: its <Repetition> ticks only from StartBoundary on, so rolling
    it silenced the task until the next day after every daytime sync."""
    code = define_functions(SYNC, ["Get-CalendarStart"]) + r"""
function Get-Date { [datetime]'2026-10-04T14:00:00' }
Write-Output ("once=" + (Get-CalendarStart 1 0))
Write-Output ("repeating=" + (Get-CalendarStart 1 0 $true))
Write-Output ("later=" + (Get-CalendarStart 20 0 $true))
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.split() == ["once=2026-10-05T01:00:00", "repeating=2026-10-04T01:00:00",
                                "later=2026-10-04T20:00:00"], r.stdout


def test_the_day_of_a_monthly_trigger_is_read_from_the_task_xml(tmp_path: Path):
    """CIM may hand a Monthly trigger back as a bare MSFT_TaskTrigger without its
    day, and `day=1` -> `day=2` printed `[unchanged]`."""
    code = define_functions(SYNC, ["Build-XmlTrigger", "Get-RepeatDuration", "Get-CalendarStart",
                                   "Build-TaskXml", "Get-XmlMonthDays"]) + r"""
$task = @{ name = 'T'; user = 'someone'; hidden = $true; enabled = $true; runlevel = 'limited'; timeout_hours = 1 }
foreach ($spec in @('Monthly day=2 03:00', 'Daily 03:00')) {
    $xml = Build-TaskXml $task 'cmd.exe' '/c exit 0' 'probe' 'Password' (Build-XmlTrigger $spec '' '' '')
    Write-Output ("{0}|{1}" -f $spec, (Get-XmlMonthDays $xml))
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    rows = [line.split("|") for line in r.stdout.splitlines() if "|" in line]
    assert rows == [["Monthly day=2 03:00", "2"], ["Daily 03:00", ""]], r.stdout


@windows_only
@pytest.mark.integration   # reads the live Task Scheduler
def test_the_day_of_a_monthly_trigger_is_read_from_a_live_task(tmp_path: Path):
    """The test above parses the XML; this one checks how the syncer fetches it.
    `Export-ScheduledTask -InputObject` failed on live Monthly tasks ("The
    parameter is incorrect"), a silent catch left the day empty, and a changed
    day printed `[unchanged]`. The day is read independently over COM here."""
    code = define_functions(SYNC, ["Get-XmlMonthDays", "Get-CurrentSummary"]) + r"""
$svc = New-Object -ComObject Schedule.Service
$svc.Connect()
foreach ($t in Get-ScheduledTask) {
    if ("$(($t.Triggers | Select-Object -First 1).CimClass.CimClassName)" -ne 'MSFT_TaskTrigger') { continue }
    $want = Get-XmlMonthDays $svc.GetFolder($t.TaskPath.TrimEnd('\')).GetTask($t.TaskName).Xml
    if (-not $want) { continue }
    Write-Output ("{0}|{1}|{2}" -f $t.TaskName, $want, (Get-CurrentSummary $t.TaskName).monthDays)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    rows = [line.split("|") for line in r.stdout.splitlines() if line.count("|") == 2]
    if not rows:
        pytest.skip("no Monthly task is registered on this machine")
    assert all(want == got for _, want, got in rows), r.stdout + r.stderr


def test_a_task_is_ours_only_when_the_marker_leads_its_description(tmp_path: Path):
    """One predicate for -Unregister and the foreign-task guard. Matched anywhere,
    a task that merely mentioned the marker was ours to delete."""
    code = define_functions(SYNC, ["Test-ManagedDescription"]) + r"""
foreach ($d in @('managed-by-registry | Nightly job', 'Mine. See managed-by-registry docs', '', $null)) {
    Write-Output ("[{0}]={1}" -f $d, (Test-ManagedDescription $d 'managed-by-registry'))
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert [line.rsplit("=", 1)[1] for line in r.stdout.splitlines() if "=" in line] == \
        ["True", "False", "False", "False"], r.stdout


def test_task_xml_carries_the_logon_type(tmp_path: Path):
    code = define_functions(SYNC, ["Build-TaskXml"]) + r"""
$task = @{ name = 'T'; user = 'someone'; hidden = $true; enabled = $true; runlevel = 'limited'; timeout_hours = 1 }
foreach ($lt in @('Password', 'S4U', 'Interactive')) {
    $xml = [xml](Build-TaskXml $task 'wscript.exe' 'args' 'desc' $lt '<BootTrigger><Enabled>true</Enabled></BootTrigger>')
    Write-Output ("{0}={1}" -f $lt, $xml.Task.Principals.Principal.LogonType)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.split() == ["Password=Password", "S4U=S4U", "Interactive=InteractiveToken"]


def test_verify_detail_shows_what_task_scheduler_actually_holds(tmp_path: Path):
    """I24(e): the `>-` description passed -Verify for months because nothing
    ever printed a registered task next to its registry entry."""
    code = define_functions(SYNC, ["Get-VerifyDetail", "Build-Action", "Quote-Arg",
                                   "Quote-Path", "Normalize-TaskArgs"]) + r"""
$script:WSCRIPT_FLAGS = '//B //nologo'
$launcher = 'C:\bundle\bin\_run-hidden.vbs'
$task = @{ name = 'T'; kind = 'python'; script = 'C:\bundle\cron\job.py'; script_args = @()
           description = 'Nightly job'; trigger = 'Daily 02:30' }
$current = @{
    description = 'managed-by-registry | >-'
    execute = 'wscript.exe'
    args = '//B //nologo  "C:\bundle\bin\_run-hidden.vbs" python "C:\bundle\cron\job.py"'
    triggerType = 'MSFT_TaskDailyTrigger'; startBoundary = '2026-09-17T02:30:00'
    repeatInterval = ''; repeatDuration = ''; bootDelay = ''
}
foreach ($row in (Get-VerifyDetail $task $current $launcher 'managed-by-registry')) {
    Write-Output ("{0}`t{1}`t{2}`t{3}" -f $row.field, $row.same, $row.want, $row.have)
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    rows = {line.split("\t", 1)[0]: line.split("\t") for line in r.stdout.splitlines() if "\t" in line}
    assert rows["description"][1:] == ["False", "managed-by-registry | Nightly job",
                                       "managed-by-registry | >-"], rows
    assert rows["execute"][1] == "True", rows
    # Whitespace Task Scheduler re-emits differently is not a difference.
    assert rows["arguments"][1] == "True", rows
    assert rows["trigger"][1:] == ["", "Daily 02:30", "Daily 02:30"], rows


def test_a_boot_or_logon_task_gets_the_launcher_mode_without_stderr_capture(tmp_path: Path):
    """The launcher keeps a bash/python task's stderr in a file; a task started
    at boot or logon runs until the next reboot, so its file would grow all that
    time. Those get `<kind>-daemon` — the same launch, no capture."""
    code = define_functions(SYNC, ["Build-Action", "Quote-Arg", "Quote-Path"]) + r"""
$script:WSCRIPT_FLAGS = '//B //nologo'
foreach ($t in @(@{ kind = 'python'; trigger = 'Daily 02:30' },
                 @{ kind = 'bash';   trigger = 'AtStartup' },
                 @{ kind = 'python'; trigger = 'AtLogOn' },
                 @{ kind = 'cmd';    trigger = 'AtLogOn' })) {
    $t.name = 'T'; $t.script = 'C:\b\job'; $t.script_args = @()
    Write-Output (Build-Action $t 'C:\b\bin\_run-hidden.vbs').arguments
}
"""
    r = run_ps(code, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    modes = [line.split('_run-hidden.vbs" ', 1)[1].split(" ", 1)[0] for line in r.stdout.splitlines()]
    assert modes == ["python", "bash-daemon", "python-daemon", "cmd"], r.stdout


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_a_deployed_syncer_reads_python_exe_from_the_deployed_env(tmp_path: Path):
    """I24(a): the syncer looked for the .env parser in the CHECKOUT only, so the
    deployed copy — the one sync.cmd runs — registered python_local tasks with a
    bare `python.exe`, which session 0 cannot resolve."""
    root = tmp_path / "deploy"
    shutil.copytree(SYNC.parent, root / "cron" / "admin")
    (root / "cron" / "lib").mkdir()
    shutil.copy(ROOT / "scripts" / "lib" / "dotenv.ps1", root / "cron" / "lib" / "dotenv.ps1")
    (root / "bin").mkdir()
    (root / "bin" / "_run-hidden.vbs").write_text("' stub\n", encoding="utf-8")
    (root / "cron" / "job.py").write_text("# stub\n", encoding="utf-8")
    (root / ".env").write_text("PYTHON_EXE=C:\\Interpreters\\python-from-env.exe\n", encoding="utf-8")
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    (root / "cron" / "registry.yaml").write_text(
        "version: 1\n"
        f"launcher: {root / 'bin' / '_run-hidden.vbs'}\n"
        "tasks:\n"
        f"  - name: {name}\n"
        f"    script: {root / 'cron' / 'job.py'}\n"
        "    kind: python_local\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n", encoding="utf-8")
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    r = run_ps_file(root / "cron" / "admin" / "sync-tasks.ps1", "-DryRun", env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "wanted exec: C:\\Interpreters\\python-from-env.exe" in r.stdout, r.stdout


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_detail_is_accepted_through_the_args_file(tmp_path: Path):
    """sync.cmd hands switches over in a file that is checked against an
    allowlist; a switch missing from it is a hard error, not a no-op."""
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    reg = _deployment(tmp_path, (
        f"  - name: {name}\n"
        f"    script: {tmp_path / 'job.sh'}\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"
        "    enabled: false\n"))
    args = tmp_path / "args.txt"
    args.write_text(f'-Verify -Detail -RegistryPath "{reg}"\n', encoding="utf-8")
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    r = run_ps_file(SYNC, "-ArgsFile", args, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "-Verify" in r.stdout and name in r.stdout


@windows_only
def test_sync_cmd_writes_an_exclamation_mark_into_the_args_file(tmp_path: Path):
    """With delayed expansion on for the whole script, `set "ARGS=%*"` ate every
    `!` in an argument as half of a !variable! reference: `-User dom\\ain!user`
    reached sync-tasks.ps1 as `dom\\ainuser`. The hand-off block of sync.cmd is
    run as it is, without the elevation and the sync around it."""
    text = (SYNC.parent / "sync.cmd").read_text(encoding="utf-8")
    assert text.splitlines()[1].strip().lower() == "setlocal", \
        "delayed expansion is on for the whole script again"
    m = re.search(r'(?m)^set "ARGS=%\*"\r?\n.*?^endlocal\r?$', text, re.S)
    assert m, "no args hand-off block in sync.cmd"
    block = m.group(0)
    harness = tmp_path / "handoff.cmd"
    harness.write_bytes(("@echo off\nsetlocal\n"
                         f'set "ARGS_FILE={tmp_path / "args.txt"}"\n'
                         + block + "\n").replace("\r\n", "\n").replace("\n", "\r\n")
                        .encode("ascii"))

    r = subprocess.run([str(harness), "-User", "dom\\ain!user", "-Only", "ClaudeX"],
                       capture_output=True, text=True, timeout=30)

    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "args.txt").read_text().strip() == "-User dom\\ain!user -Only ClaudeX"


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_verify_leaves_no_transcript_behind(tmp_path: Path):
    """F52: -Verify is read-only and the self-test runs it on every deployment
    check, yet each run left a `sync-tasks_<stamp>.log` in %TEMP%."""
    temp = tmp_path / "temp"
    temp.mkdir()
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    reg = _deployment(tmp_path, (
        f"  - name: {name}\n"
        f"    script: {tmp_path / 'job.sh'}\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"
        "    enabled: false\n"))
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp))
    r = run_ps_file(SYNC, "-Verify", "-RegistryPath", reg, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert name in r.stdout
    assert list(temp.glob("sync-tasks_*.log")) == []


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_verify_reads_enabled_the_way_the_sync_registers_it(tmp_path: Path):
    """`enabled:` with no value: the sync registers the task Disabled (an empty
    string is falsy), -Verify read it as enabled, and every check after such a
    sync came back exit 4 over a state the syncer itself had produced."""
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    reg = _deployment(tmp_path, (
        f"  - name: {name}\n"
        f"    script: {tmp_path / 'job.sh'}\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"
        "    enabled:\n"))
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    r = run_ps_file(SYNC, "-Verify", "-RegistryPath", reg, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "disabled in registry.yaml" in r.stdout, r.stdout


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_a_posix_only_task_does_not_make_the_sync_partial(tmp_path: Path):
    """`platform: posix` is left out by design, and was counted with the tasks
    that could NOT be registered: the shipped registry has one (the POSIX task
    monitor), so every sync of it exited 3 and install.ps1 said "NOT every task
    was registered"."""
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    reg = _deployment(tmp_path, (
        f"  - name: {name}\n"
        f"    script: {tmp_path / 'job.py'}\n"
        "    kind: python\n"
        "    platform: posix\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"))
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    r = run_ps_file(SYNC, "-DryRun", "-RegistryPath", reg, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"[skipped: posix-only] {name}" in r.stdout, r.stdout


@windows_only
@pytest.mark.integration   # exercises full -DryRun in Windows PowerShell
def test_the_arguments_of_an_exec_task_are_not_a_target_to_find(tmp_path: Path):
    """Only the script token of an interpreter's command line is a target."""
    switch, missing, plain, quoted, legacy, missing_legacy, no_args = (
        f"ClaudeBundleTest-{case}" for case in range(7))
    server = r".\server.py"
    absent = r".\nowhere\server.py"
    (tmp_path / server).touch()
    server_with_spaces = tmp_path / "local server.py"
    server_with_spaces.touch()
    absent_with_spaces = tmp_path / "existing folder" / "server.py"
    (tmp_path / "existing").mkdir()
    task = ("  - name: {name}\n"
            "    kind: exec\n"
            f"    execute: {sys.executable}\n"
            "    script: {script}\n"
            "    trigger: Daily 02:00\n"
            "    timeout_hours: 1\n")
    reg = _deployment(tmp_path, (
        task.format(name=switch, script=f"--out={tmp_path / 'nowhere' / 'x.log'}")
        + task.format(name=missing, script=f"{absent} --port 8080")
        + task.format(name=plain, script=f"{server} --port 8080")
        + task.format(name=quoted, script=f"""'"{server_with_spaces}" --port 8080'""")
        + task.format(name=legacy, script=server_with_spaces)
        + task.format(name=missing_legacy, script=absent_with_spaces)
        + task.format(name=no_args, script="")))
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    code = "function Get-ScheduledTask { return $null }\n" + (
        f"& {ps_quote(SYNC)} -DryRun -RegistryPath {ps_quote(reg)}\nexit $LASTEXITCODE")
    r = run_ps(code, tmp_path, cwd=tmp_path, env=env)
    assert r.returncode == 3, r.stdout + r.stderr
    for name, path in ((missing, absent), (missing_legacy, absent_with_spaces)):
        missing_line = next(line for line in r.stdout.splitlines()
                            if line.startswith(f"[skipped: missing target] {name}"))
        assert missing_line.endswith(f"'{path}' does not exist"), r.stdout
    for name in (switch, plain, quoted, legacy, no_args):
        assert f"[created  ] {name}" in r.stdout, r.stdout
    assert f'wanted args: {server} --port 8080' in r.stdout, r.stdout
    assert f'wanted args: "{server_with_spaces}" --port 8080' in r.stdout, r.stdout
    assert f'wanted args: "{server_with_spaces}"\n' in r.stdout, r.stdout
    assert f"[created  ] {no_args}\n   wanted exec: {sys.executable}\n   wanted args: \n" in r.stdout, r.stdout


@windows_only
@pytest.mark.integration   # loads the ScheduledTasks module; never registers a task
def test_an_invalid_action_is_skipped_and_later_tasks_are_still_checked(tmp_path: Path):
    bad, good = (f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}" for _ in range(2))
    reg = _deployment(tmp_path, (
        f"  - name: {bad}\n"
        "    kind: exec\n"
        "    script: --version\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"
        f"  - name: {good}\n"
        "    kind: exec\n"
        f"    execute: {sys.executable}\n"
        "    script: --version\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"))
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))

    r = run_ps_file(SYNC, "-DryRun", "-RegistryPath", reg, env=env)

    assert r.returncode == 3, r.stdout + r.stderr
    assert f"[skipped  ] {bad}" in r.stdout, r.stdout
    assert "action: kind=exec requires 'execute:'" in r.stdout, r.stdout
    assert good in r.stdout and "=== Summary ===" in r.stdout, r.stdout
    assert re.search(r"(?m)^\s+created\s+1$", r.stdout), r.stdout
    assert re.search(r"(?m)^\s+skipped\s+1$", r.stdout), r.stdout


@windows_only
@pytest.mark.integration   # ~1.6 s: loading the ScheduledTasks module dominates
def test_an_only_name_the_registry_lacks_is_refused(tmp_path: Path):
    """A typo'd -Only name was skipped in silence and the sync exited 0 without
    touching what it was called for. `A,B` on a direct -File call is split."""
    name = f"ClaudeBundleTest-{uuid.uuid4().hex[:12]}"
    reg = _deployment(tmp_path, (
        f"  - name: {name}\n"
        f"    script: {tmp_path / 'job.sh'}\n"
        "    trigger: Daily 02:00\n"
        "    timeout_hours: 1\n"
        "    enabled: false\n"))
    env = dict(os.environ, TEMP=str(tmp_path), TMP=str(tmp_path))
    r = run_ps_file(SYNC, "-Verify", "-RegistryPath", reg, "-Only", f"{name},NoSuchTask", env=env)
    assert r.returncode == 1, r.stdout + r.stderr
    # Only the unknown name is listed: the known one was split off and found.
    assert re.search(r"not in the registry: NoSuchTask\s*$", r.stdout, re.M), r.stdout
