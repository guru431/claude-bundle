"""cron/ci-precheck.py: the local CI gate github-push.sh runs before publishing.

A gate exists so that a red CI does not reach a public remote — so it must both
catch a defect and leave a clean tree alone. Use a real repository for index
and checkout checks, and a scratch tree for content and command checks.

The autofixes are checked byte by byte: reading a file in text mode would
"fix" a BOM or CRLF by itself.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BOM = b"\xef\xbb\xbf"


def _load():
    spec = importlib.util.spec_from_file_location(
        "ci_precheck", ROOT / "home-claude" / "cron" / "ci-precheck.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _load()


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch) -> Path:
    """All fixture files are tracked. Avoid a Git process for each pattern."""
    r = tmp_path / "repo"
    (r / ".git").mkdir(parents=True)

    def tracked(root, *patterns):
        return sorted({path.relative_to(root).as_posix()
                       for pattern in patterns for path in root.glob(pattern)})

    monkeypatch.setattr(gate, "tracked", tracked)
    return r


@pytest.fixture()
def git_repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "-C", str(r), "init", "-q", "--template="],
                   check=True, capture_output=True)
    return r


def add(repo: Path, rel: str, data: bytes) -> Path:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


# --- autofix: shellcheck directives (SC1125) ----------------------------------

def test_a_directive_note_moves_above_the_directive(repo: Path):
    """shellcheck reads a note after the codes as part of the directive and
    ignores the rest — the suppression may not apply at all."""
    path = add(repo, "s.sh", b"#!/bin/bash\n"
                             b"    # shellcheck disable=SC2086 \xe2\x80\x94 must split.\n"
                             b"    echo $x\n")
    assert gate.fix_sc_directives(repo) == ["s.sh"]
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[1:4] == ["    # must split.", "    # shellcheck disable=SC2086", "    echo $x"]


def test_a_clean_directive_or_prose_is_left_alone(repo: Path):
    add(repo, "a.sh", b"# shellcheck disable=SC2086\ntrue\n")
    add(repo, "b.sh", b"# see also: shellcheck disable=SC2086 nonsense here\ntrue\n")
    assert gate.fix_sc_directives(repo) == []


def test_a_non_utf8_script_is_not_rewritten(repo: Path):
    """errors="replace" would have turned each non-ASCII byte into U+FFFD for good."""
    raw = "# shellcheck disable=SC2086 — note\ntrue\n".encode("cp1252", "replace") + b"\xe9\n"
    path = add(repo, "s.sh", raw)
    assert gate.fix_sc_directives(repo) == []
    assert path.read_bytes() == raw


# --- autofix: BOM and CRLF ----------------------------------------------------

def test_bom_and_crlf_are_fixed_in_shell_scripts(repo: Path):
    a = add(repo, "a.sh", BOM + b"#!/bin/bash\ntrue\n")
    b = add(repo, "b.sh", b"#!/bin/bash\r\ntrue\r\n")
    assert gate.fix_sh_bom(repo) == ["a.sh"] and a.read_bytes().startswith(b"#!/bin/bash")
    assert gate.fix_sh_crlf(repo) == ["b.sh"] and b"\r\n" not in b.read_bytes()


def test_a_lone_carriage_return_is_data_not_a_line_ending(repo: Path):
    add(repo, "s.sh", b"#!/bin/bash\ntr -d '\\r' < f\n")
    assert gate.fix_sh_crlf(repo) == []
    assert gate.check_encodings(repo).status == "ok"


def test_untracked_files_are_ignored(git_repo: Path):
    """Only what is under version control is published."""
    data = BOM + b"#!/bin/bash\n"
    loose = add(git_repo, "loose.sh", data)
    add(git_repo, "tracked.sh", data)
    subprocess.run(["git", "-C", str(git_repo), "add", "tracked.sh"], check=True)
    assert gate.fix_sh_bom(git_repo) == ["tracked.sh"]
    assert loose.read_bytes() == data


# --- checks -------------------------------------------------------------------

def test_the_encoding_check_names_the_file(repo: Path):
    add(repo, "bad.sh", BOM + b"#!/bin/bash\ntrue\n")
    res = gate.check_encodings(repo)
    assert res.blocking and "bad.sh" in res.detail


def test_powershell_with_non_ascii_needs_a_bom(repo: Path):
    add(repo, "p.ps1", "Write-Output 'café'\n".encode("utf-8"))
    assert gate.check_encodings(repo).status == "fail"
    (repo / "p.ps1").write_bytes(BOM + "Write-Output 'café'\n".encode("utf-8"))
    assert gate.check_encodings(repo).status == "ok"


def test_compileall_catches_broken_python(repo: Path):
    add(repo, "x.py", b"def broken(:\n")
    res = gate.check_compileall(repo)
    assert res.status == "fail" and "x.py" in res.detail
    (repo / "x.py").write_bytes(b"value = 1\n")
    assert gate.check_compileall(repo).status == "ok"


def test_a_missing_tool_is_a_skip_not_a_failure(repo: Path, monkeypatch):
    add(repo, "s.sh", b"#!/bin/bash\ntrue\n")
    monkeypatch.setattr(gate.shutil, "which", lambda _name: None)
    res = gate.check_shellcheck(repo)
    assert res.status == "skip" and not res.blocking


def test_tests_that_do_not_finish_here_do_not_block(repo: Path, monkeypatch):
    monkeypatch.setattr(gate, "_test_command", lambda _r: [sys.executable, "-c", "pass"])

    def boom(*a, **kw):
        raise subprocess.TimeoutExpired(cmd="pytest", timeout=1)
    monkeypatch.setattr(gate.subprocess, "run", boom)
    res = gate.check_fast_tests(repo)
    assert res.status == "skip" and not res.blocking


def test_a_shell_suite_that_does_not_finish_here_does_not_block(repo: Path, monkeypatch):
    """As for the fast suite: a 172-second suite went past the 300 s on a busy
    machine and cancelled a publication CI would have passed. A red one still
    blocks, and the unfinished one is named next to it."""
    tests = repo / "cron" / "tests"
    tests.mkdir(parents=True)
    for name in ("test_slow.sh", "test_red.sh"):
        (tests / name).write_bytes(b"#!/bin/bash\n")
    monkeypatch.setattr(gate, "find_bash", lambda: "bash")
    red_rc = [0]

    def run(cmd, **kw):
        if cmd[1].endswith("test_slow.sh"):
            raise subprocess.TimeoutExpired(cmd, timeout=1)
        return subprocess.CompletedProcess(cmd, red_rc[0], "FAIL: x\n", "")
    monkeypatch.setattr(gate.subprocess, "run", run)
    res = gate.check_shell_tests(repo)
    assert res.status == "skip" and not res.blocking and "test_slow.sh" in res.detail

    red_rc[0] = 1
    res = gate.check_shell_tests(repo)
    assert res.blocking and "test_red.sh" in res.detail and "test_slow.sh" in res.detail


def test_an_integration_shell_suite_is_left_to_ci(repo: Path, monkeypatch):
    """The gate runs the fast level: test_push_repo.sh took 172 s of it under Git
    Bash, seconds on Linux. A marked suite is not run and is named; a red
    unmarked one still blocks; with every suite marked there is nothing to run."""
    tests = repo / "home-claude" / "cron" / "tests"
    tests.mkdir(parents=True)
    (tests / "test_slow.sh").write_bytes(b"#!/bin/bash\n# A note.\n# test-level: integration\n")
    (tests / "test_fast.sh").write_bytes(b"#!/bin/bash\n")
    monkeypatch.setattr(gate, "find_bash", lambda: "bash")
    ran, rc = [], [0]
    monkeypatch.setattr(gate.subprocess, "run", lambda cmd, **kw: ran.append(Path(cmd[1]).name)
                        or subprocess.CompletedProcess(cmd, rc[0], "", ""))

    res = gate.check_shell_tests(repo)
    assert ran == ["test_fast.sh"]
    assert res.status == "ok" and "test_slow.sh" in res.detail

    rc[0] = 1
    assert gate.check_shell_tests(repo).blocking

    (tests / "test_fast.sh").unlink()
    ran.clear()
    res = gate.check_shell_tests(repo)
    assert ran == [] and res.status == "skip" and "test_slow.sh" in res.detail


def test_the_slow_shell_suites_carry_the_mark():
    """By measurement under Git Bash: push_repo 172 s, push_visibility 52 s,
    telegram_send 25 s — a fast level has 60 s for everything."""
    tests = ROOT / "home-claude" / "cron" / "tests"
    marked = sorted(t.name for t in tests.glob("test_*.sh")
                    if gate.INTEGRATION_MARK.search(t.read_text(encoding="utf-8")))
    assert marked == ["test_push_repo.sh", "test_push_visibility.sh", "test_telegram_send.sh"]


def test_the_test_command_follows_the_config_and_the_venv(repo: Path):
    (repo / "tests").mkdir()
    assert gate._test_command(repo) is None                     # no pytest config
    (repo / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
    assert gate._test_command(repo)[0] == sys.executable
    assert "tests" not in gate._test_command(repo)[1:], "testpaths decides, not the gate"
    venv_py = repo / ".venv" / "Scripts" / "python.exe"
    venv_py.parent.mkdir(parents=True)
    venv_py.write_bytes(b"")
    assert gate._test_command(repo)[0] == str(venv_py)


# --- the test contract: `fast` and the project's guards -----------------------
# The gate ran neither a project's own CI guards (this bundle's `scripts/check-*.py`)
# nor its `fast` command: a bare `pytest -q` dropped the `-n auto` this suite
# needs to stay inside its budget.

def _contract(monkeypatch, *, errors=(), **suite) -> None:
    base = {"name": "main", "cwd": ".", "runner": "pytest", "fast": "python -m pytest -q -n auto"}
    monkeypatch.setattr(gate, "project_contract", lambda _repo: {
        "suites": [{**base, **suite}], "errors": list(errors)})


def _stub_commands(monkeypatch, rc: int = 0, out: str = "") -> list:
    ran = []
    monkeypatch.setattr(gate, "find_bash", lambda: "bash")
    monkeypatch.setattr(gate, "_run_contract_command", lambda bash, cmd, cwd: ran.append((cmd, cwd))
                        or subprocess.CompletedProcess(cmd, rc, out, ""))
    return ran


@pytest.mark.skipif(gate.find_bash() is None, reason="no bash")
def test_a_failing_project_guard_blocks(repo: Path, monkeypatch):
    _contract(monkeypatch, precheck=[
        'python -c "pass"',
        'python -c "import sys; print(\'XDG_CACHE_HOME undocumented\'); sys.exit(3)"'])
    res = gate.check_project_guards(repo)
    assert res.status == "fail" and res.blocking
    assert "rc 3" in res.detail and "XDG_CACHE_HOME undocumented" in res.detail
    assert 'python -c "pass"' not in res.detail          # a green guard is not reported


def test_project_guards_run_from_the_suite_dir(repo: Path, monkeypatch):
    ran = _stub_commands(monkeypatch)
    _contract(monkeypatch, cwd="scripts", precheck=["python check-a.py"])
    assert gate.check_project_guards(repo).status == "ok"
    assert ran == [("python check-a.py", repo / "scripts")]


def test_no_declared_guards_is_a_skip(repo: Path, monkeypatch):
    _contract(monkeypatch)
    assert gate.check_project_guards(repo).status == "skip"


def test_an_unusable_contract_blocks_with_its_errors(repo: Path, monkeypatch):
    """Its guards did not run — a typo must not switch them off without a word."""
    monkeypatch.setattr(gate, "project_contract", lambda _repo: {
        "suites": [], "errors": ["tests.repo[0] (main): precheck: a non-empty list"]})
    res = gate.check_project_guards(repo)
    assert res.blocking and "precheck: a non-empty list" in res.detail


def test_fast_tests_come_from_the_contract(repo: Path, monkeypatch):
    """The flags of `fast` (here `-n auto`) reach the run; the config does not override them."""
    (repo / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
    ran = _stub_commands(monkeypatch, out="5 passed in 1.0s\n")
    _contract(monkeypatch)
    res = gate.check_fast_tests(repo)
    assert res.status == "ok" and "5 passed" in res.detail
    assert ran == [("python -m pytest -q -n auto -p no:cacheprovider", repo / ".")]


def test_fast_suite_and_guards_share_one_contract_per_run(tmp_path, monkeypatch):
    ran = _stub_commands(monkeypatch)
    loaded = []

    def load_contract(repo):
        loaded.append(repo)
        return {"suites": [{"name": "main", "cwd": ".", "runner": "bash",
                            "fast": "run-fast", "precheck": ["run-guard"]}], "errors": []}

    monkeypatch.setattr(gate, "project_contract", load_contract)
    monkeypatch.setattr(gate, "CHECKS", (gate.check_fast_tests, gate.check_project_guards))

    for expected_loads in (1, 2):
        assert [result.status for result in gate.run_checks(tmp_path)] == ["ok", "ok"]
        assert loaded == [tmp_path] * expected_loads
    assert ran == [("run-fast", tmp_path), ("run-guard", tmp_path)] * 2


def test_a_red_contract_suite_blocks(repo: Path, monkeypatch):
    _stub_commands(monkeypatch, rc=1, out="1 failed in 0.1s\n")
    _contract(monkeypatch, runner="bash", fast="bash run.sh")
    res = gate.check_fast_tests(repo)
    assert res.status == "fail" and "1 failed" in res.detail


@pytest.mark.parametrize("contract", [True, False])
def test_failed_fast_suite_prints_all_output_without_leaking_a_log(tmp_path, monkeypatch,
                                                                  capsys, contract):
    stdout = "FAILED tests/test_case.py::test_original_failure\n" + "detail\n" * 40
    stderr = "worker traceback\n" * 40
    suites = [{"name": "main", "cwd": ".", "runner": "pytest", "fast": "pytest"}]
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(gate, "project_contract", lambda repo:
                        {"suites": suites if contract else [], "errors": []})
    monkeypatch.setattr(gate, "find_bash", lambda: "bash")
    monkeypatch.setattr(gate, "_test_command", lambda repo: ["pytest"])
    monkeypatch.setattr(gate, "_run_contract_command", lambda *a, **kw:
                        subprocess.CompletedProcess([], 1, stdout, stderr))
    monkeypatch.setattr(gate.subprocess, "run", lambda *a, **kw:
                        subprocess.CompletedProcess([], 1, stdout, stderr))

    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(tmp_path)])
    monkeypatch.setattr(gate, "CHECKS", (gate.check_fast_tests,))

    assert gate.main() == 1
    report = capsys.readouterr().out
    assert "test_original_failure" in report
    assert report.count("detail\n") == 40
    assert report.count("worker traceback\n") == 40
    assert not list(tmp_path.glob("ci-precheck-*.log"))


def test_the_gate_reads_the_contract_the_sweep_validates(cron_copy: Path):
    """Through test-sweep.py in a child process — the gate itself never imports utils."""
    (cron_copy / "bundle.local.yaml").write_text(
        "tests:\n  demo:\n"
        "    - {name: main, cwd: ., runner: pytest, targeted: 'python -m pytest {path}',\n"
        "       fast: python -m pytest -q, full: null, budget_s: 60,\n"
        "       precheck: [python scripts/check-a.py]}\n"
        "  broken:\n"
        "    - {name: main, cwd: ., runner: pytest, targeted: 'python -m pytest {path}',\n"
        "       fast: python -m pytest -q, full: null, budget_s: 60, precheck: []}\n",
        encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        "ci_precheck_copy", cron_copy / "cron" / "ci-precheck.py")
    copy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(copy)
    for name in ("demo", "broken", "other"):
        (cron_copy / "projects" / name).mkdir(parents=True)

    demo = copy.project_contract(cron_copy / "projects" / "demo")
    assert demo["errors"] == [] and "unread" not in demo
    assert demo["suites"][0]["precheck"] == ["python scripts/check-a.py"]
    broken = copy.project_contract(cron_copy / "projects" / "broken")
    assert broken["suites"] == [] and "precheck" in " ".join(broken["errors"])
    assert copy.project_contract(cron_copy / "projects" / "other") == {"suites": [], "errors": []}


def test_python_versions_only_in_ci_are_reported_not_blocking(repo: Path):
    wf = repo / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "ci.yml").write_text('    strategy:\n      matrix:\n        python: ["3.9", "3.x"]\n',
                               encoding="utf-8")
    res = gate.check_python_matrix(repo)
    assert res.status == "skip" and "3.9" in res.detail and not res.blocking
    local = f"{sys.version_info.major}.{sys.version_info.minor}"
    (wf / "ci.yml").write_text(f'        python-version: ["{local}"]\n', encoding="utf-8")
    assert gate.check_python_matrix(repo).status == "ok"


def test_the_bash_for_shell_tests_is_never_the_wsl_launcher(monkeypatch):
    monkeypatch.delenv("BASH_EXE", raising=False)
    found = gate.find_bash()
    assert found is None or "system32" not in found.lower()


# --- the whole run ------------------------------------------------------------
# shellcheck and the test contract are left out of these (a subprocess less per
# check): the defects they plant are caught
# by the encoding check and compileall, and the contract has a test of its own.

@pytest.fixture()
def fewer_spawns(monkeypatch):
    monkeypatch.setattr(gate.shutil, "which", lambda _name: None)
    monkeypatch.setattr(gate, "project_contract", lambda _repo: {"suites": [], "errors": []})


def test_a_clean_repo_exits_0(git_repo: Path, monkeypatch, fewer_spawns):
    add(git_repo, "ok.py", b"value = 1\n")
    subprocess.run(["git", "-C", str(git_repo), "add", "ok.py"], check=True)
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(git_repo)])
    assert gate.main() == 0


def test_publication_gate_checks_checkout_before_and_after_checks(git_repo: Path, monkeypatch):
    repo = git_repo
    path = add(repo, "ok.py", b"value = 1\n")
    subprocess.run(["git", "-C", str(repo), "add", "ok.py"], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c",
                    "user.email=test@example.com", "commit", "-qm", "initial"], check=True)
    sha = gate.git(repo, "rev-parse", "HEAD").strip()
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(repo), "--sha", sha])
    calls = []

    def run_checks(selected_repo):
        calls.append(selected_repo)
        path.write_text("value = 3\n", encoding="utf-8")
        return []

    monkeypatch.setattr(gate, "run_checks", run_checks)
    path.write_text("value = 2\n", encoding="utf-8")
    assert gate.main() == 1 and not calls
    path.write_bytes(b"value = 1\n")
    assert gate.main() == 1 and calls == [repo]


def test_a_check_that_cannot_run_is_a_skip_not_a_traceback(repo: Path, monkeypatch,
                                                           fewer_spawns, capsys):
    """The header's contract. An interpreter that will not start raised out of
    the gate, and github-push.sh read the traceback's rc 1 as a red CI."""
    wf = repo / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "ci.yml").write_text('        python-version: ["3.10"]\n', encoding="utf-8")
    monkeypatch.setattr(gate, "project_python", lambda _repo: str(repo / "no-such-python"))
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(repo)])
    assert gate.main() == 0
    assert "[skip] python matrix — could not run" in capsys.readouterr().out


def test_an_autofix_stops_the_publication_with_rc_2(repo: Path, monkeypatch, fewer_spawns, capsys):
    """The fix sits in the working tree and a push sends commits: going on would
    publish without it."""
    add(repo, "bad.sh", BOM + b"#!/bin/bash\ntrue\n")
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(repo), "--fix"])
    assert gate.main() == 2
    assert not (repo / "bad.sh").read_bytes().startswith(BOM)
    assert "STOPPED" in capsys.readouterr().out


def test_a_defect_without_an_autofix_blocks(repo: Path, monkeypatch, fewer_spawns, capsys):
    add(repo, "x.py", b"def broken(:\n")
    monkeypatch.setattr(sys, "argv", ["ci-precheck.py", str(repo), "--fix"])
    assert gate.main() == 1
    assert "BLOCKED" in capsys.readouterr().out
