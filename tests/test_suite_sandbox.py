"""tests/conftest.py itself: the sandbox, its two nets and the CI gates.

Each of these once failed in silence. The ledger rows the suite wrote into the
checkout read as nightly runs; a module evicted from sys.modules broke a test two
files away, and only in the full run; a dependency skipped inside a fixture was
a green dot on CI, and so was every shell test on a Windows box without bash;
`--durations` measured slow tests and nothing acted on it. A gate that stops
working says nothing either, so the gates run here in sessions of their own,
under a copy of the conftest this suite runs under.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
CRON = ROOT / "home-claude" / "cron"
CONFTEST = Path(__file__).with_name("conftest.py")

# Imported while pytest collects — before any fixture, as the hyphenated scripts
# are. Whatever these two resolve at import is what a collected module lives with.
sys.path.insert(0, str(CRON))
sys.path.insert(0, str(CRON / "hooks"))
import runs  # noqa: E402
import utils  # noqa: E402


@pytest.mark.parametrize("platform,mode,override,available,expected", [
    ("win32", "auto", None, 8, 6),
    ("win32", "auto", None, 6, 4),
    ("win32", "auto", None, 2, 2),
    ("linux", "auto", None, 16, 16),
    ("win32", "logical", None, 32, 32),
    ("win32", "auto", "6", 6, 6),
])
def test_auto_workers_preserve_xdist_overrides(monkeypatch, platform, mode, override,
                                              available, expected):
    """The project caps xdist's result while keeping explicit settings."""
    import conftest
    from xdist import newhooks

    monkeypatch.setattr(sys, "platform", platform)
    if override is None:
        monkeypatch.delenv("PYTEST_XDIST_AUTO_NUM_WORKERS", raising=False)
    else:
        monkeypatch.setenv("PYTEST_XDIST_AUTO_NUM_WORKERS", override)
    # xdist chooses how to detect CPUs. Supply its hook result directly so
    # changes to that detection do not affect this test of the bundle's cap.
    backend = SimpleNamespace(pytest_xdist_auto_num_workers=lambda config: available)
    manager = pytest.PytestPluginManager()
    manager.add_hookspecs(newhooks)
    manager.register(backend)
    manager.register(conftest)
    config = SimpleNamespace(option=SimpleNamespace(numprocesses=mode))
    assert manager.hook.pytest_xdist_auto_num_workers(config=config) == expected


def test_cron_copy_excludes_runtime_and_keeps_source_isolated(tmp_path, monkeypatch, request):
    import conftest

    source = tmp_path / "source"
    for rel in ("hooks/code.py", "hooks/__pycache__/code.pyc", "logs/run.log",
                "state/depleted.json"):
        path = source / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("original", encoding="utf-8")
    monkeypatch.setattr(conftest, "CRON_SRC", source)
    copied = request.getfixturevalue("cron_copy") / "cron"
    assert sorted(p.relative_to(copied).as_posix() for p in copied.rglob("*")
                  if p.is_file()) == ["hooks/code.py"]
    (copied / "hooks" / "code.py").write_text("changed", encoding="utf-8")
    assert (source / "hooks" / "code.py").read_text(encoding="utf-8") == "original"


def test_cron_copies_recheck_utils_even_after_a_same_size_edit(tmp_path, monkeypatch):
    import conftest

    source = tmp_path / "source"
    (source / "hooks").mkdir(parents=True)
    (source / "hooks" / "utils.py").write_text("value = 1", encoding="utf-8")
    monkeypatch.setattr(conftest, "CRON_SRC", source)
    for value in (1, 2):
        root = tmp_path / str(value)
        conftest.copy_cron_tree(root)
        script = root / "cron" / "hooks" / "utils.py"
        if value == 2:
            stamp = script.stat().st_mtime_ns
            script.write_text("value = 2", encoding="utf-8")
            os.utime(script, ns=(stamp, stamp))
        spec = importlib.util.spec_from_file_location("copied_utils", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert module.value == value
        assert Path(module.__file__) == script


def test_git_bash_tools_are_available_from_a_plain_windows_path(tmp_path, monkeypatch):
    import conftest

    tools = tmp_path / "Git" / "usr" / "bin"
    tools.mkdir(parents=True)
    (tools / "grep.exe").touch()
    monkeypatch.setattr(conftest, "find_bash", lambda: str(tools / "bash.exe"))
    monkeypatch.setenv("PATH", str(tmp_path))
    conftest._add_bash_tools(monkeypatch)
    assert os.get_exec_path() == [str(tools), str(tmp_path)]


def test_what_collection_imports_resolves_into_the_sandbox():
    """RUNS_DIR and CLAUDE_HOME are read at import, which here is collection.

    The per-test fixture came too late for both: every run appended its ledger
    rows to this checkout's cron/logs/, and utils looked at the real ~/.claude.
    """
    # TEMP may live inside this checkout; only the shipped payload must stay clean.
    assert not runs.RUNS_DIR.resolve().is_relative_to(ROOT / "home-claude"), runs.RUNS_DIR
    assert utils.CLAUDE_HOME.parent == runs.RUNS_DIR.parent, \
        f"{utils.CLAUDE_HOME} is not in the session's sandbox home"


@pytest.mark.skipif(os.name != "nt", reason="known folders are a Windows notion")
def test_windows_finds_local_appdata_inside_the_sandbox_home(tmp_path):
    """The sandbox home has to be a profile Windows can resolve folders in.

    Pointed at a bare directory, .NET answers LocalApplicationData with '', and
    Windows PowerShell then writes its module and startup caches RELATIVE TO THE
    WORKING DIRECTORY — for a test, the checkout, where an untracked
    `Microsoft\\Windows\\PowerShell\\` turned up.
    """
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    assert powershell, "no PowerShell on this Windows machine"
    done = subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-Command",
                           "[Environment]::GetFolderPath('LocalApplicationData')"],
                          capture_output=True, text=True, cwd=tmp_path, timeout=120)
    expected = Path(os.environ["USERPROFILE"]) / "AppData" / "Local"
    assert os.path.normcase(done.stdout.strip()) == os.path.normcase(str(expected)), done


def test_a_test_that_evicts_a_shared_module():
    sys.modules.pop("runs")        # the bare pop that once broke a test two files away


def test_the_next_test_gets_the_module_collection_imported():
    """Runs after the test above: the conftest put `runs` back between them."""
    assert sys.modules["runs"] is runs


# ── the gates, each in a session of its own ──────────────────────────────────

def _session(pytester: pytest.Pytester, monkeypatch, tests: str, conftest_tail: str = "",
             *args: str) -> pytest.RunResult:
    """Run `tests` under this suite's conftest, laid out as in the repository:
    the conftest's ROOT, and so the checkout the guard watches, is pytester's.
    The generated name list the sandbox clears comes along.

    Without the plugins this machine happens to have installed: what the inner
    session prints and counts must not depend on the developer's site-packages.
    """
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    folder = pytester.path / "tests"
    folder.mkdir(exist_ok=True)
    (folder / "conftest.py").write_text(
        CONFTEST.read_text(encoding="utf-8") + conftest_tail, encoding="utf-8")
    lib = pytester.path / "home-claude" / "cron" / "lib"
    lib.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CRON / "lib" / "env_names.py", lib / "env_names.py")
    (folder / "test_inner.py").write_text(textwrap.dedent(tests), encoding="utf-8")
    pytester.makeini("[pytest]\nmarkers =\n    integration: x\n    manual: x\n")
    return pytester.runpytest("tests", "-p", "no:cacheprovider", *args)


def _reported_call_times(durations: dict[str, list[float]]) -> str:
    """Feed the CI gate deterministic reports while retaining real retries."""
    return f'''
_SLOW_CALL_SECONDS = 0.05
_TEST_DURATIONS = {durations!r}
_TEST_CALLS = {{}}

@pytest.hookimpl(specname="pytest_runtest_makereport", hookwrapper=True, trylast=True)
def pytest_runtest_makereport_test_clock(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and item.name in _TEST_DURATIONS:
        index = _TEST_CALLS.get(item.name, 0)
        times = _TEST_DURATIONS[item.name]
        report.duration = times[min(index, len(times) - 1)]
        _TEST_CALLS[item.name] = index + 1
'''


def test_a_variable_the_env_template_names_does_not_reach_a_test(pytester, monkeypatch):
    """The cleared names are the template's, not a hand-kept subset of them.

    Exported in a shell, CCR_HOST failed the switcher's menu test and
    TEST_SWEEP_SKIP=demo the sweep's alert tests. BASH_EXE is cleared as well,
    and find_bash() still honours it: it reads the environment from before.
    """
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_GIT_BASH_PATH", raising=False)
    monkeypatch.setenv("CCR_HOST", "http://ccr.example.invalid:4000")
    monkeypatch.setenv("TEST_SWEEP_SKIP", "demo")
    monkeypatch.setenv("BASH_EXE", sys.executable)
    result = _session(pytester, monkeypatch, """
        import os
        import sys

        import conftest

        def test_the_shell_is_not_the_suites():
            assert not {"CCR_HOST", "TEST_SWEEP_SKIP", "BASH_EXE"} & set(os.environ)
            assert conftest.find_bash() == sys.executable
    """)
    result.assert_outcomes(passed=1)


def test_a_config_file_in_the_checkout_stops_the_run_before_collection(pytester, monkeypatch):
    """utils reads home-claude/.env and bundle.local.yaml where it is imported from.

    No environment sandbox reaches that: TEST_SWEEP_SKIP=demo in the .env failed a
    sweep alert test, and `dry_run_until` in the manifest suppressed the ledger
    row an md2pdf-sync test asserts. So the run refuses to start and says why.
    """
    monkeypatch.delenv("CI", raising=False)
    (pytester.path / "home-claude").mkdir()
    (pytester.path / "home-claude" / ".env").write_text("TEST_SWEEP_SKIP=demo\n",
                                                        encoding="utf-8")
    result = _session(pytester, monkeypatch, """
        def test_never_collected():
            raise AssertionError("ran despite the checkout's .env")
    """)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stderr.fnmatch_lines(["*home-claude/.env in this checkout*Move it*"])


def test_a_run_that_writes_into_the_checkout_fails(pytester, monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    result = _session(pytester, monkeypatch, """
        from pathlib import Path

        def test_passes_and_leaves_a_ledger_row_behind():
            logs = Path(__file__).resolve().parents[1] / "home-claude" / "cron" / "logs"
            logs.mkdir(parents=True)
            (logs / "runs-2026.jsonl").write_text("{}\\n", encoding="utf-8")
    """)
    result.assert_outcomes(passed=1)
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    result.stdout.fnmatch_lines(["*created*home-claude/cron/logs/runs-2026.jsonl*"])


def test_a_file_left_anywhere_in_the_checkout_fails_the_run(pytester, monkeypatch):
    """Not only where a nightly task writes: `git status` before and after.

    An untracked `Microsoft\\Windows\\PowerShell\\` once appeared at the root of a
    checkout — PowerShell caches written relative to a test's working directory —
    and the run that left it was green.
    """
    monkeypatch.delenv("CI", raising=False)
    subprocess.run(["git", "init", "-q", str(pytester.path)], check=True, capture_output=True)
    result = _session(pytester, monkeypatch, """
        from pathlib import Path

        def test_passes_and_leaves_a_cache_at_the_root():
            stray = Path(__file__).resolve().parents[1] / "Microsoft" / "ModuleAnalysisCache"
            stray.parent.mkdir()
            stray.write_bytes(b"x")
    """)
    result.assert_outcomes(passed=1)
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    result.stdout.fnmatch_lines(["git *Microsoft/ModuleAnalysisCache"])


def test_on_ci_a_check_that_did_not_run_or_ran_slow_fails(pytester, monkeypatch):
    monkeypatch.setenv("CI", "1")
    (pytester.path / "tests").mkdir()
    (pytester.path / "tests" / "test_needs_it_at_import.py").write_text(
        'import pytest\npytest.importorskip("no_such_module_anywhere")\n', encoding="utf-8")
    result = _session(pytester, monkeypatch, """
        import pytest

        @pytest.fixture
        def dependency():
            pytest.importorskip("no_such_module_anywhere")

        def test_through_a_fixture(dependency):
            pass

        def test_slow():
            pass

        @pytest.mark.integration
        def test_slow_and_marked():
            pass
    """, _reported_call_times({"test_slow": [0.15], "test_slow_and_marked": [0.15]}),
        "--continue-on-collection-errors")
    # errors: the module skipped at import, the fixture skipped in setup
    result.assert_outcomes(passed=1, failed=1, errors=2)
    result.stdout.fnmatch_lines(["*Skips are failures on CI*"])
    result.stdout.fnmatch_lines(["*over the 0.05s*The first run took*"])


def test_on_ci_a_call_slow_only_once_is_the_runners_stall(pytester, monkeypatch):
    """GitHub's Windows runner once took 3.8 s over a test that takes 0.01 s
    anywhere else: a slow call runs again, and only a second slow one fails."""
    monkeypatch.setenv("CI", "1")
    result = _session(pytester, monkeypatch, """
        runs = []

        def test_stalls_once(tmp_path):
            (tmp_path / "unit").mkdir()   # fails on a tmp_path left over from the first run
            runs.append(tmp_path)
    """, _reported_call_times({"test_stalls_once": [0.15, 0.0]}))
    result.assert_outcomes(passed=1, warnings=1)
    result.stdout.fnmatch_lines(["*when run again: counted as the runner's stall*"])


def test_on_ci_an_xdist_worker_does_not_time_calls(pytester, monkeypatch):
    """A worker shares the cores with the other workers and with the rest of the
    machine. The publication gate's `CI=1 -n auto` went red on tests over 3 s
    that take 0.75-2.3 s alone — a different set each run. Serial CI times
    calls; a skipped dependency still fails in a worker."""
    monkeypatch.setenv("CI", "1")
    result = _session(pytester, monkeypatch, """
        import pytest

        def test_slow():
            pass

        def test_needs_it():
            pytest.importorskip("no_such_module_anywhere")
    """, _reported_call_times({"test_slow": [0.15]}) + "\n"
         "@pytest.hookimpl(specname='pytest_configure')\n"
         "def pytest_configure_as_an_xdist_worker(config):\n"
         "    config.workerinput = {'workerid': 'gw0'}\n")
    result.assert_outcomes(passed=1, failed=1)
    result.stdout.fnmatch_lines(["*Skips are failures on CI*"])


def test_without_bash_a_shell_test_fails_on_windows(pytester, monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    result = _session(pytester, monkeypatch, """
        def test_shell(bash):
            pass
    """, "\nfind_bash = lambda: None\n")
    if os.name == "nt":
        result.assert_outcomes(errors=1)
        result.stdout.fnmatch_lines(["*CLAUDE_CODE_GIT_BASH_PATH*"])
    else:
        result.assert_outcomes(skipped=1)
