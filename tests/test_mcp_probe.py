"""scripts/mcp-probe.py: a handshake with a real deadline, and an audit that sees.

Every server launched here is a few lines of Python written into tmp_path —
nothing from a real ~/.claude.json is ever started, and HOME is the sandbox
tests/conftest.py sets up. The module is loaded INSIDE each test for that
reason: it resolves Path.home() at import time.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("mcp_probe", ROOT / "scripts" / "mcp-probe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── fake servers ─────────────────────────────────────────────────────────────

ANSWERS = r'''
import json, sys
for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("method") == "initialize":
        result = {"serverInfo": {"name": "fake", "version": "1.0"}}
    elif msg.get("method") == "tools/list":
        result = {"tools": [{"name": "t"}]}
    else:
        continue
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}) + "\n")
    sys.stdout.flush()
'''

# Never answers and never exits on its own. The lifetime cap only bounds the
# orphan a HUNG probe would leave behind — the bug this file exists to catch.
SILENT = """
import time
start = time.monotonic()
while time.monotonic() - start < 60:
    time.sleep(0.05)
"""

# Logs a megabyte before it answers: far past any pipe buffer, so a probe that
# does not drain stderr deadlocks against it.
FLOODS_STDERR = "import sys\nsys.stderr.write('x' * 1_000_000)\nsys.stderr.flush()\n" + ANSWERS

CRASHES = "import sys\nsys.stderr.write('boom: missing API key\\n')\nsys.exit(3)\n"

# Valid JSON on stdout that is not a JSON-RPC message, ahead of the handshake.
SCALAR_FIRST = "print(42, flush=True)\n" + ANSWERS

# A clean initialize, then a banner before the tools/list reply.
LATE_BANNER = ANSWERS.replace('result = {"tools": [{"name": "t"}]}',
                              'print("server ready", flush=True); result = {"tools": []}')


def _server(tmp_path: Path, name: str, body: str) -> dict:
    script = tmp_path / f"{name}.py"
    script.write_text(body, encoding="utf-8")
    return {"command": sys.executable, "args": [str(script)]}


@pytest.mark.parametrize("method", ["initialize", "tools/list"])
def test_rpc_errors_fail_the_handshake(tmp_path, capsys, method):
    body = ANSWERS.replace(
        'sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}) + "\\n")',
        'reply = {"jsonrpc": "2.0", "id": msg["id"], "result": result}\n'
        f'    if msg["method"] == {method!r}:\n'
        '        reply.pop("result")\n'
        '        reply["error"] = {"code": -32603, "message": "stub failure"}\n'
        '    sys.stdout.write(json.dumps(reply) + "\\n")')
    assert not _load().probe("rpc-error", _server(tmp_path, "rpc_error", body), timeout=10)
    output = capsys.readouterr().out
    assert "FAIL" in output and method in output


@pytest.mark.parametrize("args", [42, True, "-c npx"])
def test_wrapper_audit_tolerates_invalid_args(args):
    assert _load().is_wrapper({"command": "bash", "args": args}) is None


def _probe_with_watchdog(mod, name: str, spec: dict, timeout: float) -> bool:
    """Run probe() on a thread, so a regression HANGS this test for 20 s instead
    of hanging the whole suite forever."""
    result: list[bool] = []
    worker = threading.Thread(target=lambda: result.append(mod.probe(name, spec, timeout=timeout)),
                              daemon=True)
    worker.start()
    worker.join(timeout=20)
    assert not worker.is_alive(), (
        f"probe({name!r}) is still blocked after 20 s with timeout={timeout} — "
        f"the handshake deadline is not enforced")
    return result[0]


@pytest.fixture()
def spawned(monkeypatch) -> list:
    """Every process the probe starts, so a test can ask whether it was reaped."""
    procs: list = []

    class Recording(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            procs.append(self)

    monkeypatch.setattr(subprocess, "Popen", Recording)
    return procs


# ── F32: the timeout has to be real ──────────────────────────────────────────

def test_a_silent_server_fails_at_the_deadline_and_is_reaped(tmp_path, spawned, capsys):
    """readline() had no timeout; `deadline` was only checked BETWEEN lines.

    A server that reads stdin and never writes a byte therefore hung the probe
    forever — `timeout=25.0` was a declaration, not a limit.
    """
    mod = _load()
    mod.SHUTDOWN_GRACE = 0.1
    assert _probe_with_watchdog(mod, "silent", _server(tmp_path, "silent", SILENT), 0.3) is False
    assert "no reply to initialize" in capsys.readouterr().out
    assert spawned and all(p.returncode is not None for p in spawned), \
        "the probed server was killed but never waited for"


def test_a_server_that_floods_stderr_still_completes_the_handshake(tmp_path, spawned, capsys):
    """stderr was a PIPE read only after a failure. A chatty server filled it,
    blocked on its own write and never answered: a deadlock, not a slow server."""
    mod = _load()
    spec = _server(tmp_path, "chatty", FLOODS_STDERR)
    assert _probe_with_watchdog(mod, "chatty", spec, 10.0) is True
    assert "OK — fake 1.0, 1 tool(s)" in capsys.readouterr().out


def test_a_well_behaved_server_is_reaped_after_the_probe(tmp_path, spawned, capsys):
    """`proc.kill()` without `wait()` left the process unreaped (a zombie on
    POSIX, a leaked handle on Windows) for every server probed."""
    mod = _load()
    assert _probe_with_watchdog(mod, "good", _server(tmp_path, "good", ANSWERS), 10.0) is True
    assert spawned and all(p.returncode is not None for p in spawned)


def test_a_server_that_dies_at_startup_reports_its_stderr(tmp_path, spawned, capsys):
    """Writing the request to a server that already exited must be a FAIL line
    naming what it said — not a BrokenPipeError out of the whole probe run."""
    mod = _load()
    assert _probe_with_watchdog(mod, "crash", _server(tmp_path, "crash", CRASHES), 10.0) is False
    out = capsys.readouterr().out
    assert "FAIL" in out and "boom: missing API key" in out


@pytest.mark.parametrize("body", [SCALAR_FIRST, LATE_BANNER], ids=["json-scalar", "late-banner"])
def test_stray_stdout_fails_the_server_whenever_it_comes(tmp_path, spawned, capsys, body):
    """Two lines the probe let through. `42` is valid JSON, so it passed the
    non-JSON check and reached `message.get`: AttributeError, and the run ended
    there. A banner printed after initialize was collected and never checked —
    the server came out OK."""
    mod = _load()
    assert _probe_with_watchdog(mod, "noisy", _server(tmp_path, "noisy", body), 10.0) is False
    assert "this breaks JSON-RPC" in capsys.readouterr().out


def test_a_banner_after_tools_reply_still_fails(tmp_path, spawned, capsys):
    body = ANSWERS + "\n"
    body = body.replace('    sys.stdout.flush()',
                        '    sys.stdout.flush()\n'
                        '    if msg.get("method") == "tools/list":\n'
                        '        import time\n'
                        '        time.sleep(0.05)\n'
                        '        print("server ready", flush=True)')
    mod = _load()
    assert not _probe_with_watchdog(mod, "post-reply", _server(tmp_path, "post_reply", body), 10)
    assert "this breaks JSON-RPC" in capsys.readouterr().out


def test_a_non_string_argument_does_not_end_the_whole_run(tmp_path, spawned, capsys):
    """A number in `args` is valid JSON. Popen raised TypeError on it — not the
    OSError the probe catches — so one odd declaration took the run down with a
    traceback instead of a line about that one server."""
    mod = _load()
    spec = _server(tmp_path, "numeric", ANSWERS)
    spec["args"] = spec["args"] + [8080, True]
    assert _probe_with_watchdog(mod, "numeric", spec, 10.0) is True
    assert mod.probe("stringy", {"command": sys.executable, "args": "-V"}) is False
    assert "`args` is not a list" in capsys.readouterr().out


# ── F53: a wrapper behind a shell is still a wrapper ─────────────────────────

@pytest.mark.parametrize("spec", [
    {"command": "npx", "args": ["-y", "some-mcp-server"]},
    {"command": "C:\\Program Files\\nodejs\\npx.cmd", "args": ["-y", "some-mcp-server"]},
    # The form Claude Code's own documentation gives for Windows.
    {"command": "cmd", "args": ["/c", "npx", "-y", "some-mcp-server"]},
    {"command": "cmd.exe", "args": ["/s", "/C", "npx -y some-mcp-server"]},
    {"command": "powershell", "args": ["-NoProfile", "-Command", "npx -y some-mcp-server"]},
    {"command": "pwsh", "args": ["-c", "& uvx some-mcp-server"]},
    {"command": "bash", "args": ["-lc", "exec uv run server.py"]},
    {"command": "/bin/sh", "args": ["-c", "DOTENV_CONFIG_QUIET=true npx some-mcp-server"]},
])
def test_a_resolver_wrapper_is_flagged_behind_a_shell(spec):
    """`is_wrapper` looked at `command` alone, so `cmd /c npx -y pkg` passed as
    clean and self-test printed "no resolver wrappers" on that basis."""
    assert _load().is_wrapper(spec)


@pytest.mark.parametrize("spec", [
    {"command": "cmd", "args": ["/c", "C:\\venv\\Scripts\\python.exe", "server.py"]},
    {"command": "bash", "args": ["-c", "python3 server.py"]},
    {"command": "bash", "args": ["server.sh"]},          # a script file: nothing inline to read
    {"command": "/opt/venv/bin/python", "args": ["-c", "npx"]},  # not a shell: -c is Python code
    {"type": "http", "url": "https://mcp.example.com/mcp"},
])
def test_a_direct_interpreter_is_not_flagged(spec):
    assert _load().is_wrapper(spec) is None


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows process listing")
def test_a_process_list_without_command_lines_is_not_a_clean_result(monkeypatch, capsys):
    """`tasklist /v /fo csv` has no CommandLine column, so `npx`/`uv run` can
    never show in it. With PowerShell unavailable it answered, and the audit
    printed "no resolver wrappers" without the warning a failed listing gets."""
    mod = _load()

    def fake_run(cmd, **_kw):
        if cmd[0] == "tasklist":
            return subprocess.CompletedProcess(cmd, 0, stdout=(
                '"Image Name","PID","Session Name","Session#","Mem Usage","Status",'
                '"User Name","CPU Time","Window Title"\n'
                '"node.exe","4242","Console","1","80,000 K","Running","u","0:00:01","N/A"\n'),
                stderr="")
        raise OSError(f"{cmd[0]} is not here")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    assert mod.running_wrappers() == []
    assert "NOT a verified result" in capsys.readouterr().err


def test_process_audit_checks_the_resolver_command(monkeypatch):
    mod = _load()
    lines = [
        'editor readme about mcp and npx usage',
        '"C:/Program Files/nodejs/node.exe" "C:/nodejs/npx-cli.js" -y some-mcp-server',
        'uv run some-mcp-server',
    ]
    monkeypatch.setattr(mod.subprocess, "run", lambda cmd, **_: subprocess.CompletedProcess(
        cmd, 0, stdout="\n".join(lines), stderr=""))
    assert mod.running_wrappers() == lines[1:]


def test_declaration_only_audit_skips_the_process_inventory(tmp_path, monkeypatch, capsys):
    mod = _load()
    config = tmp_path / ".mcp.json"
    config.write_text('{"mcpServers": {}}', encoding="utf-8")
    monkeypatch.setattr(mod, "running_wrappers",
                        lambda: pytest.fail("self-test audit enumerated processes"))
    monkeypatch.setattr(sys, "argv", ["mcp-probe.py", "--check-wrappers",
                                      "--declarations-only", str(config)])
    assert mod.main() == 0
    assert "no resolver wrappers found" in capsys.readouterr().out


def test_the_audit_fails_on_a_cmd_wrapped_npx(tmp_path, monkeypatch, capsys):
    mod = _load()
    # Enumerating live processes spawns PowerShell or ps; not what is tested here.
    monkeypatch.setattr(mod, "running_wrappers", lambda: [])
    config = tmp_path / ".mcp.json"
    config.write_text('{"mcpServers": {"docs": {"command": "cmd", '
                      '"args": ["/c", "npx", "-y", "some-mcp-server"]}}}', encoding="utf-8")
    assert mod.check_wrappers([config]) == 1
    assert "WRAPPER  docs" in capsys.readouterr().out


# ── I24(d): the declarations that live next to projects ──────────────────────

NPX = {"command": "npx", "args": ["-y", "some-mcp-server"]}


def _project_with_wrapper(tmp_path: Path) -> tuple[Path, Path]:
    work = tmp_path / "work"
    (work / "app").mkdir(parents=True)
    config = work / "app" / ".mcp.json"
    config.write_text(json.dumps({"mcpServers": {"docs": NPX}}), encoding="utf-8")
    return work, config


def _manifest(text: str) -> None:
    path = Path.home() / ".claude" / "bundle.local.yaml"      # the conftest sandbox
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_default_configs_include_each_projects_mcp_json(tmp_path, monkeypatch, capsys):
    """default_configs() knew ~/.claude.json and the plugin cache only, so a
    wrapper in a repository's own .mcp.json — which Claude Code loads for anyone
    opening that project — never reached the audit."""
    pytest.importorskip("yaml")
    work, config = _project_with_wrapper(tmp_path)
    _manifest(f"projects_root: '{work.as_posix()}'\n")
    mod = _load()
    monkeypatch.setattr(mod, "running_wrappers", lambda: [])
    configs = mod.default_configs()
    assert config in configs
    assert mod.check_wrappers(configs) == 1


def test_a_server_disabled_in_the_project_is_listed_not_counted(tmp_path, monkeypatch, capsys):
    """A fork carries its upstream's `.mcp.json`; the server it does not want is
    switched off in `.claude/settings.local.json` (`disabledMcpjsonServers`).
    Claude Code does not start it — no resolver at session start — and the
    upstream's file is not edited for the audit's sake."""
    mod = _load()
    monkeypatch.setattr(mod, "running_wrappers", lambda: [])
    _work, config = _project_with_wrapper(tmp_path)
    (config.parent / ".claude").mkdir()
    (config.parent / ".claude" / "settings.local.json").write_text(
        json.dumps({"disabledMcpjsonServers": ["docs"]}), encoding="utf-8")

    assert mod.check_wrappers([config]) == 0
    assert "off      docs" in capsys.readouterr().out
    config.write_text(json.dumps({"mcpServers": {"docs": NPX, "other": NPX}}), encoding="utf-8")
    assert mod.check_wrappers([config]) == 1, "the server next to it is still a finding"


def test_a_disabled_plugins_cache_is_not_a_declaration(tmp_path, monkeypatch):
    """A disabled plugin's cache stays on disk, and Claude Code does not load it.
    The audit read every cached .mcp.json, so a wrapper in a plugin switched off
    in settings.json kept failing the check for a server that never starts."""
    cfg = tmp_path / "cfg"
    cache = cfg / "plugins" / "cache" / "official"
    for plugin in ("on", "off", "unlisted"):
        (cache / plugin / "v1").mkdir(parents=True)
        (cache / plugin / "v1" / ".mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
    (cfg / "settings.json").write_text(
        '{"enabledPlugins": {"on@official": true, "off@official": false}}', encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(cfg))
    monkeypatch.delenv("PROJECTS_ROOT", raising=False)

    cached = [p for p in _load().default_configs() if cache in p.parents]

    # One that enabledPlugins does not name stays in the audit: silence is worse.
    assert cached == [cache / "on" / "v1" / ".mcp.json", cache / "unlisted" / "v1" / ".mcp.json"]


def test_the_config_root_follows_claude_config_dir(tmp_path, monkeypatch):
    """Under CLAUDE_CONFIG_DIR Claude Code keeps `.claude.json`, the plugin cache
    and (by the installers' default) bundle.local.yaml inside that directory; the
    audit read them from home only and missed the main declarations."""
    pytest.importorskip("yaml")
    home_json = Path.home() / ".claude.json"                 # the conftest sandbox
    home_json.write_text("{}", encoding="utf-8")
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(cfg))
    assert _load().DEFAULT_CONFIG == home_json               # nothing inside yet: home
    (cfg / ".claude.json").write_text("{}", encoding="utf-8")
    work, config = _project_with_wrapper(tmp_path)
    (cfg / "bundle.local.yaml").write_text(f"projects_root: '{work.as_posix()}'\n",
                                           encoding="utf-8")
    mod = _load()
    assert mod.DEFAULT_CONFIG == cfg / ".claude.json"
    assert mod.PLUGIN_CACHE == cfg / "plugins" / "cache"
    assert config in mod.default_configs()


def test_projects_root_env_is_the_fallback(tmp_path, monkeypatch):
    work, config = _project_with_wrapper(tmp_path)
    monkeypatch.setenv("PROJECTS_ROOT", str(work))
    assert config in _load().default_configs()


def test_a_broken_manifest_costs_the_scan_not_the_audit(tmp_path, monkeypatch, capsys):
    work, config = _project_with_wrapper(tmp_path)
    _manifest("projects_root: [this is not closed\n")
    monkeypatch.setenv("PROJECTS_ROOT", str(work))
    configs = _load().default_configs()          # must not raise
    assert config in configs
    assert "bundle.local.yaml" in capsys.readouterr().err


def test_local_scope_servers_in_claude_json_are_audited(tmp_path, monkeypatch, capsys):
    """`claude mcp add` stores a server in ~/.claude.json under
    projects.<dir>.mcpServers by default (the "local" scope). The audit read only
    the top-level mcpServers, so the most common way to add a server was the one
    it could not see."""
    mod = _load()
    monkeypatch.setattr(mod, "running_wrappers", lambda: [])
    config = tmp_path / ".claude.json"
    config.write_text(json.dumps({
        "numStartups": 3,
        "mcpServers": {},
        "projects": {"/home/someone/app": {"allowedTools": [], "mcpServers": {"docs": NPX}}},
    }), encoding="utf-8")
    assert mod.check_wrappers([config]) == 1
    assert "/home/someone/app" in capsys.readouterr().out


def test_the_probe_reads_the_servers_the_audit_reads(tmp_path, monkeypatch, capsys):
    """`claude mcp add` puts a server under projects.<dir>.mcpServers by default.
    The audit read those; a plain probe read the top-level mcpServers only and
    said "no MCP servers declared" on a machine whose servers were all added
    that way."""
    config = tmp_path / ".claude.json"
    config.write_text(json.dumps({"projects": {"/work/app": {"mcpServers": {
        "local-one": {"command": sys.executable, "args": ["-c", "pass"]}}}}}), encoding="utf-8")
    mod = _load()
    probed = []
    monkeypatch.setattr(mod, "probe", lambda name, spec, *a, **k: probed.append(name) or True)
    monkeypatch.setattr(sys, "argv", ["mcp-probe.py", str(config)])

    assert mod.main() == 0
    assert probed == ["local-one"], capsys.readouterr().out
