"""scripts/gen-scheduler.py --check: the installed units, against the registry.

On POSIX the documented install was "generate, cp, and hope": nothing compared
what systemd/launchd actually loads with what the registry now says, so an edited
trigger stayed on its old schedule and the unit of a task that was removed or
disabled kept firing forever. `--check` is the diff. Everything here runs against
directories under tmp_path — no real unit directory is read or written.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

REGISTRY = """version: 1
tasks:
  - name: ClaudeNightly
    script: <bundle-install-path>\\cron\\nightly.py
    kind: python
    trigger: Daily 02:30
    timeout_hours: 2
  - name: ClaudeWeekly
    script: <bundle-install-path>\\cron\\weekly.sh
    kind: bash
    trigger: Weekly Sunday 03:00
    timeout_hours: 1
  - name: ClaudeSwitchedOff
    script: <bundle-install-path>\\cron\\off.py
    kind: python
    trigger: Daily 04:00
    timeout_hours: 1
    enabled: false
"""


def test_compare_reads_powershell_and_posix_report_encodings(gs, tmp_path, capsys):
    task = {"name": "ClaudeNightly", "action": "update", "fields": ["trigger"], "reason": None}
    windows = tmp_path / "windows.json"
    posix = tmp_path / "posix.json"
    windows.write_text(json.dumps({"tasks": [{**task, "target": "windows"}]}), encoding="utf-16")
    posix.write_text(json.dumps({"tasks": [{**task, "target": "systemd"}]}), encoding="utf-8")
    assert gs.main(["--compare-plans", str(windows), str(posix)]) == 0
    assert json.loads(capsys.readouterr().out) == []


@pytest.fixture()
def gs():
    pytest.importorskip("yaml")            # gen-scheduler requires PyYAML
    spec = importlib.util.spec_from_file_location("gen_scheduler",
                                                  ROOT / "scripts" / "gen-scheduler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def registry(tmp_path: Path) -> Path:
    path = tmp_path / "registry.yaml"
    path.write_text(REGISTRY, encoding="utf-8")
    return path


def _check(gs, registry: Path, units: Path, target: str = "systemd") -> int:
    return gs.main(["--check", "--target", target, "--registry", str(registry),
                    "--install-path", "/opt/claude", "--units-dir", str(units)])


def _install(gs, tmp_path: Path, registry: Path, target: str = "systemd") -> Path:
    """What INSTALL.md tells a user to do: generate, then copy into place."""
    out = tmp_path / "generated"
    assert gs.main(["--target", target, "--registry", str(registry),
                    "--install-path", "/opt/claude", "--out-dir", str(out)]) == 0
    units = tmp_path / "installed"
    shutil.copytree(out / target, units)
    return units


def _rows(out: str, status: str) -> list[str]:
    return sorted(line.split()[1] for line in out.splitlines()
                  if line.strip().startswith(status + " "))


@pytest.mark.parametrize("text", ["version: 1\n", "version: 1\ntasks:\n", "[]\n"])
def test_a_registry_without_a_task_list_says_so(gs, tmp_path, capsys, text):
    """One `except Exception` used to cover the import AND the lookup, so a
    registry with no `tasks:` list was reported as a missing PyYAML."""
    path = tmp_path / "registry.yaml"
    path.write_text(text, encoding="utf-8")
    assert gs.main(["--registry", str(path), "--out-dir", str(tmp_path / "out")]) == 1
    err = capsys.readouterr().err
    assert "no `tasks:` list" in err and "PyYAML" not in err, err


def test_every_unit_is_new_on_a_clean_machine_and_nothing_is_written(gs, registry,
                                                                     tmp_path, capsys):
    units = tmp_path / "installed"
    out_dir = tmp_path / "out"
    assert gs.main(["--check", "--target", "systemd", "--registry", str(registry),
                    "--install-path", "/opt/claude", "--units-dir", str(units),
                    "--out-dir", str(out_dir)]) == 3
    assert _rows(capsys.readouterr().out, "new") == [
        "ClaudeNightly.service", "ClaudeNightly.timer",
        "ClaudeWeekly.service", "ClaudeWeekly.timer"]
    assert not units.exists(), "--check must not create the unit directory"
    assert not out_dir.exists(), "--check must not write generated units anywhere"


def test_installed_units_that_match_are_in_sync(gs, registry, tmp_path, capsys):
    units = _install(gs, tmp_path, registry)
    capsys.readouterr()
    assert _check(gs, registry, units) == 0
    out = capsys.readouterr().out
    assert not _rows(out, "new") and not _rows(out, "changed") and not _rows(out, "stale")


def test_a_unit_that_differs_from_the_registry_is_changed(gs, registry, tmp_path, capsys):
    units = _install(gs, tmp_path, registry)
    registry.write_text(REGISTRY.replace("Daily 02:30", "Daily 01:15"), encoding="utf-8")
    capsys.readouterr()
    assert _check(gs, registry, units) == 3
    assert _rows(capsys.readouterr().out, "changed") == ["ClaudeNightly.timer"]


def test_units_of_removed_or_disabled_tasks_are_stale_and_foreign_units_are_not(
        gs, registry, tmp_path, capsys):
    units = _install(gs, tmp_path, registry)
    (units / "ClaudeRetired.timer").write_text("[Timer]\n", encoding="utf-8")
    (units / "ClaudeSwitchedOff.service").write_text("[Service]\n", encoding="utf-8")
    (units / "backup.service").write_text("[Service]\n", encoding="utf-8")   # not ours
    (units / "timers.target.wants").mkdir()
    capsys.readouterr()
    assert _check(gs, registry, units) == 3
    assert _rows(capsys.readouterr().out, "stale") == ["ClaudeRetired.timer",
                                                      "ClaudeSwitchedOff.service"]


def test_launchd_agents_are_checked_by_their_label_prefix(gs, registry, tmp_path, capsys):
    units = _install(gs, tmp_path, registry, target="launchd")
    (units / "com.claude-bundle.ClaudeRetired.plist").write_bytes(b"<plist/>")
    (units / "com.example.agent.plist").write_bytes(b"<plist/>")             # not ours
    capsys.readouterr()
    assert _check(gs, registry, units, target="launchd") == 3
    out = capsys.readouterr().out
    assert _rows(out, "stale") == ["com.claude-bundle.ClaudeRetired.plist"]
    assert not _rows(out, "new") and not _rows(out, "changed")


def test_the_default_unit_directories(gs, monkeypatch, tmp_path):
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    assert gs.installed_units_dir("systemd") == Path.home() / ".config" / "systemd" / "user"
    assert gs.installed_units_dir("launchd") == Path.home() / "Library" / "LaunchAgents"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert gs.installed_units_dir("systemd") == tmp_path / "xdg" / "systemd" / "user"


def test_python_tasks_run_the_pinned_interpreter(gs, registry, tmp_path):
    """`/usr/bin/env python3` resolves on the init system's PATH, not the user's:
    the venv or pyenv Python that holds PyYAML and requests is not found at
    night. --python (what install.sh passes) pins the verified one."""
    out = tmp_path / "out"
    assert gs.main(["--target", "systemd", "--registry", str(registry), "--install-path",
                    "/opt/claude", "--out-dir", str(out), "--python", "/opt/py/bin/python3"]) == 0
    service = (out / "systemd" / "ClaudeNightly.service").read_text(encoding="utf-8")
    assert "ExecStart=/opt/py/bin/python3 /opt/claude/cron/nightly.py" in service
    bash_task = (out / "systemd" / "ClaudeWeekly.service").read_text(encoding="utf-8")
    assert "ExecStart=/bin/bash /opt/claude/cron/weekly.sh" in bash_task
    task = {"name": "T", "kind": "python", "script": "<bundle-install-path>/x.py"}
    assert gs.exec_argv(task, "/opt/claude")[:2] == ["/usr/bin/env", "python3"], \
        "without --python the default must not change"


def _task(trigger: str, **fields) -> dict:
    return {"name": "T", "kind": "python", "script": "<bundle-install-path>/x.py",
            "trigger": trigger, **fields}


def _oncalendar_hours(timer: str) -> set[int]:
    """The hours an `OnCalendar=*-*-* H...:MM:00` line fires at, whether the
    field is a list (`01,05`) or a step (`09/4`, which systemd stops at 23)."""
    field = next(line for line in timer.splitlines()
                 if line.startswith("OnCalendar=")).split()[1].split(":")[0]
    hours: set[int] = set()
    for part in field.split(","):
        start, _, step = part.partition("/")
        hours.update(range(int(start), 24, int(step)) if step else {int(start)})
    return hours


@pytest.mark.parametrize("every, expected", [
    # What Task Scheduler does with `Daily 09:30` + repeat_every + repeat_for P1D:
    # the repetition carries past midnight until the next day's 09:30.
    ("PT4H", {9, 13, 17, 21, 1, 5}),
    ("PT5H", {9, 14, 19, 0, 5}),
    ("PT24H", {9}),
])
def test_a_daily_repetition_carries_past_midnight_on_both_generators(gs, tmp_path, every,
                                                                     expected):
    """systemd's `09/4` steps from 09 up to 23 and stops: four runs a day where
    Task Scheduler makes six. launchd wrapped only when the period divided the day
    and otherwise fell back to a StartInterval counted from load time."""
    import plistlib
    task = _task("Daily 09:30", repeat_every=every)
    assert gs.emit_systemd(task, "/opt/claude", tmp_path) is None
    assert _oncalendar_hours((tmp_path / "systemd" / "T.timer").read_text(encoding="utf-8")) \
        == expected
    assert gs.emit_launchd(task, "/opt/claude", tmp_path) is None
    plist = plistlib.loads((tmp_path / "launchd" / "com.claude-bundle.T.plist").read_bytes())
    assert "StartInterval" not in plist
    entries = plist["StartCalendarInterval"]
    entries = entries if isinstance(entries, list) else [entries]
    assert {e["Hour"] for e in entries} == expected and {e["Minute"] for e in entries} == {30}


def test_a_startup_task_that_repeats_gets_a_boot_anchored_timer(gs, tmp_path):
    """AtStartup + repeat_every was SKIPPED for systemd while the docs promised
    "a boot-anchored timer": OnBootSec for the first run (the startup delay applies
    to it only, as on Windows), then OnUnitActiveSec from each run."""
    task = _task("AtStartup", repeat_every="PT30M", startup_delay="PT2M")
    assert gs.emit_systemd(task, "/opt/claude", tmp_path) is None
    timer = (tmp_path / "systemd" / "T.timer").read_text(encoding="utf-8")
    assert "OnBootSec=120s\n" in timer and "OnUnitActiveSec=1800s\n" in timer
    plain = _task("AtStartup")
    assert gs.emit_systemd({**plain, "name": "U"}, "/opt/claude", tmp_path) is None
    assert "OnUnitActiveSec" not in (tmp_path / "systemd" / "U.timer").read_text(encoding="utf-8")


def test_invalid_startup_repetition_reports_the_boot_interval(gs, tmp_path):
    task = _task("AtStartup", repeat_every="30m")
    warning = gs.emit_systemd(task, "/opt/claude", tmp_path)
    assert warning == "skip T: repeat_every=30m must be a positive ISO 8601 duration for OnUnitActiveSec (AtStartup)"
    assert not (tmp_path / "systemd" / "T.timer").exists()


def test_units_dir_is_ambiguous_for_both_targets(gs, registry, tmp_path):
    with pytest.raises(SystemExit) as exc:
        gs.main(["--check", "--target", "both", "--registry", str(registry),
                 "--units-dir", str(tmp_path)])
    assert exc.value.code == 2


def test_a_bash_task_runs_the_bash_it_is_given(gs, tmp_path):
    """Bash tasks ran /bin/bash whatever was pinned in .env as BASH_EXE — 3.2 on
    macOS beside a Homebrew 5.x, absent on NixOS. --bash names it, as --python
    does for python tasks; /bin/bash stays the default."""
    task = _task("Daily 02:00", kind="bash", script="<bundle-install-path>/x.sh")
    assert gs.exec_argv(task, "/opt/claude")[0] == "/bin/bash"
    assert gs.emit_systemd(task, "/opt/claude", tmp_path, bash="/opt/homebrew/bin/bash") is None
    service = (tmp_path / "systemd" / "T.service").read_text(encoding="utf-8")
    assert "ExecStart=/opt/homebrew/bin/bash /opt/claude/x.sh\n" in service, service


def test_a_percent_in_the_description_is_not_a_specifier(gs, tmp_path):
    """systemd expands specifiers in Description= as in ExecStart=, and only the
    latter was escaped: "100% of %h" came out mangled or refused."""
    task = _task("Daily 02:00", description="100% of %h")
    assert gs.emit_systemd(task, "/opt/claude", tmp_path) is None
    service = (tmp_path / "systemd" / "T.service").read_text(encoding="utf-8")
    assert "Description=100%% of %%h\n" in service, service
