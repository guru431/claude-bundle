#!/usr/bin/env python3
"""Local health report for a full-tier deployment — "is the pipeline actually
wired, or did files just get copied?" (IDEAS "full-profile status page").

Prints a read-only snapshot: config + provider keys, the effective privacy
policy, settings an upgrade left behind, the Task Scheduler launcher, pipeline
state (pending queue, processed count, last per-phase success checkpoint,
quarantine), wiki page counts, and where this install keeps its logs and state.
Makes NO network call and changes nothing. Run it any time:

  python ~/.claude/cron/bundle-status.py

Exit code is always 0 (it's a status view, not a gate — use scripts/self-test.ps1
for the pass/fail check). Lines are tagged [ok] / [--] / [!!] for quick scanning.

  python ~/.claude/cron/bundle-status.py --hooks [--settings PATH] [--smoke]

is the hook doctor instead: every command hook in settings.json — does it parse,
do its interpreter and script exist — and with --smoke, one run of each hook the
bundle ships, with a payload it ignores. That mode exits 1 when a hook is broken.
Wiring an older example taught is reported as `upgrade:` advice, never as broken.
--settings and --smoke mean something only to the doctor, so each implies --hooks.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import date, datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CLI_CONFIG_DIR = os.environ.get("CLAUDE_CONFIG_DIR")
sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
from utils import (  # noqa: E402
    config_report, config_errors, config_deprecations,
    PROJECT_MAP, manifest_broken, policy_summary,
    BUNDLE_ROOT, WIKI_ROOT, PENDING_DIR, STATE_PATH, LLM_PROVIDER,
    DEFAULT_CHAIN, PROVIDERS, _env_first, ALLOW_OFFBOX,
    PROJECTS_ROOT, PROJECTS_ROOT_SOURCE, count_wiki_pages,
    CLAUDE_HOME, PROJECTS_BASE, find_bash, CHAIN_DEAD_PATH, _DEPLETED_PATH, _AUDIT_DIR,
    _env_source,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runs import (read_latest_runs, latest_by_task,  # noqa: E402
                  freshness_windows, age_days, never_recorded, runs_logs)
from matrix_delivery import pending_summary  # noqa: E402
from retention import retention_days  # noqa: E402
from session_sources import codex_home  # noqa: E402


def ok(msg):   print(f"  [ok] {msg}")
def na(msg):   print(f"  [--] {msg}")
def bad(msg):  print(f"  [!!] {msg}")


# Page counting comes from utils.count_wiki_pages — the same rule the index
# builder applies. The two used to disagree (this one counted CLAUDE.md,
# log.md and BOOTSTRAP_RUN.md as pages, wiki-build-index.py did not), so
# `wiki/index.md` § Stats and the line below reported different totals for one
# vault with nothing to say which was the real number.
_count_md = count_wiki_pages




def profile_paths() -> None:
    config = CLI_CONFIG_DIR
    config_root = Path(config).expanduser() if config else Path.home() / ".claude"
    print("\n[profile paths]")
    print(f"  CLI config: {config_root.resolve()} ({'CLAUDE_CONFIG_DIR' if config else 'profile default'})")
    session_source = _env_source("CLAUDE_HOME") if os.environ.get("CLAUDE_HOME") else "profile default"
    print(f"  Cron session root: {PROJECTS_BASE.resolve()} ({session_source})")
    print(f"  Codex profile: {codex_home(PROJECTS_BASE).resolve()} (sibling of the cron Claude profile)")
    print(f"  Cron pipeline: {BUNDLE_ROOT} (resolved script location)")
    for rel in ("cron/hooks/utils.py", "cron/lib/session_sources.py"):
        (ok if (BUNDLE_ROOT / rel).is_file() else bad)(rel)
    try:
        data = json.loads((config_root / "settings.json").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return
    except (OSError, ValueError):
        bad("hook paths: settings.json unreadable")
        return
    hooks = data.get("hooks") if isinstance(data, dict) else None
    if not isinstance(hooks, dict):
        return
    for event, groups in hooks.items():
        for group in groups if isinstance(groups, list) else ():
            entries = group.get("hooks") if isinstance(group, dict) else None
            for entry in entries if isinstance(entries, list) else ():
                if not isinstance(entry, dict) or entry.get("type") != "command":
                    continue
                argv, _ = _hook_argv(entry)
                script = next((arg for arg in (argv or [])[1:]
                               if arg.lower().endswith(SCRIPT_SUFFIXES)), None)
                if script is None:
                    continue
                path = Path(os.path.expanduser(os.path.expandvars(script)))
                if path.is_absolute():
                    (ok if path.is_file() else bad)(f"{event} hook: {path} (settings.json)")
                    if path.parent.name == "hooks" and path.parent.parent.name == "cron":
                        module = path.with_name("utils.py")
                        (ok if module.is_file() else bad)(f"  hook module: {module}")
                else:
                    na(f"{event} hook: relative script (resolved from the hook's working directory)")


def quarantine_calendar(directory: Path, *, now: float | None = None) -> None:
    try:
        days = retention_days("WIKI_REJECTED_RETENTION_DAYS", 7)
    except ValueError as exc:
        bad(f"quarantine retention: {exc}")
        return
    now = time.time() if now is None else now
    groups = {}
    for path in sorted(directory.glob("*.txt")):
        if path.is_symlink():
            continue
        try:
            stat = path.stat()
            if not path.is_file() or stat.st_size > 2 * 1024 * 1024:
                continue
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict) or record.get("schema") != "wiki-change-v1":
            continue
        kind, source = record.get("kind"), record.get("source")
        if kind not in ("sessions", "kb") or not isinstance(source, str):
            continue
        receipt = path.with_suffix(".review.json")
        stage = "unreviewed"
        if receipt.is_file() and not receipt.is_symlink():
            try:
                review = json.loads(receipt.read_text(encoding="utf-8"))
                if isinstance(review, dict):
                    stage = "apply recorded" if review.get("applying") else "previewed"
            except (OSError, ValueError):
                stage = "unreadable receipt"
        expiry = stat.st_mtime + days * 86400 if days else None
        if expiry is None:
            due = "rotation disabled"
        elif expiry < now:
            due = "eligible for deletion on the next sweep"
        else:
            due = f"eligible after {datetime.fromtimestamp(expiry).isoformat(timespec='minutes')}"
        groups.setdefault((kind, source), []).append((
            path, stage, due, bool(record.get("source_sha256")), record.get("target_verified") is True))
    for (kind, source), records in sorted(groups.items()):
        print(f"  {kind} {source!r}")
        for path, stage, due, has_source, target_verified in records:
            print(f"    {path.name}: {stage}, {due}")
            if not has_source or stage == "unreadable receipt":
                print("      inspect manually before recovery")
                continue
            target = "" if target_verified else " --target <canonical wiki path>"
            print(f'      python cron/wiki/wiki-recover-change.py "{path}"{target}')


def llm_attempts(since: date | None, until: date | None) -> None:
    groups = {}
    unreadable = 0
    for path in sorted(_AUDIT_DIR.glob("provider_attempts_????-??-??.jsonl")):
        try:
            day = date.fromisoformat(path.stem.removeprefix("provider_attempts_"))
            if (since and day < since) or (until and day > until):
                continue
            with path.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    try:
                        row = json.loads(line)
                        key = tuple(row[field] for field in ("caller", "provider", "model"))
                        if not all(isinstance(part, str) for part in key):
                            raise ValueError("invalid attempt identifiers")
                    except (KeyError, TypeError, ValueError):
                        unreadable += 1
                        continue
                    stats = groups.setdefault(key, Counter())
                    stats["attempts"] += 1
                    stats["fallbacks"] += bool(row.get("fallback_from"))
                    stats["status", str(row.get("status", "?"))] += 1
                    elapsed = row.get("elapsed_ms")
                    if type(elapsed) is int and elapsed >= 0:
                        stats["timed"] += 1
                        stats["total_ms"] += elapsed
        except (OSError, ValueError):
            unreadable += 1
    for (caller, provider, model), stats in sorted(groups.items()):
        statuses = ", ".join(f"{key[1]}={count}" for key, count in stats.items()
                             if isinstance(key, tuple))
        mean = f"{stats['total_ms'] / stats['timed']:.0f} ms" if stats["timed"] else "n/a"
        print(f"{caller!r} / {provider!r} / {model!r}: {stats['attempts']} attempts, "
              f"fallback {stats['fallbacks'] / stats['attempts']:.1%}, mean {mean}, {statuses}")
    if not groups:
        na("no provider attempts in this date range")
    if unreadable:
        bad(f"{unreadable} unreadable audit row(s) or file(s)")


def main() -> int:
    print("=== claude-bundle status ===")
    print(f"Bundle root: {BUNDLE_ROOT}")
    ver = BUNDLE_ROOT / ".bundle-version"
    print(f"Version:     {ver.read_text(encoding='utf-8').strip() if ver.is_file() else '(unstamped)'}")

    # ── config ───────────────────────────────────────────────────────────────
    print("\n[config]")
    # The chain the SELECTED provider actually uses: only `chain` (the default)
    # falls back; any explicit provider name is that provider alone.
    chain = DEFAULT_CHAIN if LLM_PROVIDER == "chain" else [LLM_PROVIDER]
    unknown = [p for p in chain if p not in PROVIDERS]
    chain = [p for p in chain if p in PROVIDERS]
    keys = {p: _env_first(PROVIDERS[p]["key_env"]) for p in chain}
    # A key can perfectly well come from the process env instead of the file, so
    # a missing .env is only a problem when the selected chain has no key at all.
    have_env = (BUNDLE_ROOT / ".env").is_file()
    if have_env:
        ok(".env: present")
    elif any(keys.values()):
        na(".env: absent (provider keys come from the process environment)")
    else:
        bad(".env: MISSING (no provider keys / alerts)")
    print(f"  provider (WIKI_LLM_PROVIDER): {LLM_PROVIDER}")
    # A misspelt provider name left NOTHING in the chain, so the key checks below
    # had nothing to iterate and the "no key set" line could not fire either: the
    # section read green for a provider that cannot run at all.
    if unknown:
        bad(f"WIKI_LLM_PROVIDER={LLM_PROVIDER}: unknown provider(s) "
            f"{', '.join(unknown)} — not in the PROVIDERS table, nothing will run")
    # Derived from the PROVIDERS table, not a hardcoded pair: a new provider row
    # used to be invisible here and its missing key read as "all good".
    for p in chain:
        name = PROVIDERS[p]["key_env"][0]
        (ok if keys[p] else na)(f"{name} ({p}): {'set' if keys[p] else 'not set'}")
    if chain and not any(keys.values()) and not all(
            PROVIDERS[p].get("key_optional") for p in chain):
        bad(f"no key set for the selected chain ({' → '.join(chain)}) — "
            "nightly LLM phases will no-op")
    tg = bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))
    (ok if tg else na)(f"Telegram alerts: {'configured' if tg else 'not configured (failures log only)'}")

    manifest = BUNDLE_ROOT / "bundle.local.yaml"
    # "present" alone was a lie whenever the file could not be parsed: the
    # policy line then printed allow_projects=ALL while project_allowed() was
    # denying everything, so the one page whose job is "is the pipeline really
    # wired?" answered the opposite of the truth.
    if manifest_broken():
        bad("manifest (bundle.local.yaml): present but UNREADABLE — every "
            "project is denied (see the ERROR above; missing PyYAML, bad YAML "
            "or a mistyped field)")
    else:
        (ok if manifest.is_file() else na)(
            f"manifest (bundle.local.yaml): {'present' if manifest.is_file() else 'absent (using template defaults)'}")
    if not ALLOW_OFFBOX:
        ok("WIKI_ALLOW_OFFBOX=0 blocks off-box API providers in the registry. "
           "The Claude CLI follows its own configuration.")
    print(f"  policy: {policy_summary()}")
    # The EFFECTIVE configuration, with the source of every value. Six separate
    # defects had one cause — a value misread with no visible diagnostic — and
    # this is where the answer to "what is this pipeline actually set to do"
    # now lives.
    for line in config_report():
        print(f"  cfg | {line}")
    for err in config_errors():
        bad(f"config: {err}")
    # A setting an upgrade left behind still WORKS, so nothing above goes red for
    # it — which is how `WIKI_LLM_PROVIDER=deepseek` quietly stopped being a
    # chain on every install that carried it across 0.16.0.
    for note in config_deprecations():
        bad(f"deprecated: {note} (see UPGRADING.md)")
    print(f"  project_map entries: {len(PROJECT_MAP)}")

    # One value, two historical spellings (bundle.local.yaml::projects_root and
    # .env::PROJECTS_ROOT). Filling in only one used to leave half the jobs
    # working with no diagnostic anywhere — so print the EFFECTIVE value and
    # where it came from, and name the tasks that go quiet without it.
    _root_users = ("ClaudeTestSweep / ClaudeTestSweepFull / "
                   "ClaudeAgentsMdSyncCheck / ClaudeGitPushAll / ClaudeMd2PdfSync")
    if PROJECTS_ROOT is None:
        na(f"projects_root: not set — {_root_users} will no-op")
    elif not PROJECTS_ROOT.is_dir():
        bad(f"projects_root: {PROJECTS_ROOT} does not exist "
            f"(source: {PROJECTS_ROOT_SOURCE}) — {_root_users} will no-op")
    else:
        ok(f"projects_root: {PROJECTS_ROOT} (source: {PROJECTS_ROOT_SOURCE})")

    profile_paths()

    # ── launcher (Windows Task Scheduler) ────────────────────────────────────
    print("\n[launcher]")
    launcher = BUNDLE_ROOT / "bin" / "_run-hidden.vbs"
    if os.name != "nt":
        # The VBS launcher exists to hide a console window under Task Scheduler.
        # There is no Task Scheduler here — systemd/launchd units come from
        # scripts/gen-scheduler.py — so its absence is not a fault.
        na("bin/_run-hidden.vbs: n/a on this platform (Windows Task Scheduler only)")
    else:
        (ok if launcher.is_file() else bad)(
            f"bin/_run-hidden.vbs: {'present' if launcher.is_file() else 'MISSING (Password-mode bash/python tasks cannot run)'}")

    # ── pipeline state ───────────────────────────────────────────────────────
    print("\n[pipeline state]")
    pend = len(list(PENDING_DIR.glob("*.md"))) if PENDING_DIR.is_dir() else 0
    print(f"  pending queue (wiki/daily/.pending): {pend} file(s)")
    # Read the state file directly rather than via load_state(): that helper
    # persists a legacy log.md → .processed.json migration as a side effect,
    # and this script promises to change nothing.
    try:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else {}
    except (OSError, json.JSONDecodeError) as exc:
        bad(f".processed.json unreadable ({exc}) — treating as empty; the next "
            f"pipeline run quarantines a copy and rebuilds it from log.md")
        state = {}
    # Valid JSON whose root is a list/string parses fine and then raises on
    # .get() — a status view must survive a corrupt state file, not crash on it.
    if not isinstance(state, dict):
        bad(f".processed.json root is {type(state).__name__}, not an object — treating as empty")
        state = {}
    flush_state = state.get("flush")
    processed = flush_state.get("processed_jsonls", []) if isinstance(flush_state, dict) else []
    print(f"  processed JSONLs (.processed.json): {len(processed)}")
    last = STATE_PATH.with_name("last_success.json")
    if last.is_file():
        try:
            data = json.loads(last.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("root is not an object")
            joined = "; ".join(f"{k}={v}" for k, v in sorted(data.items()))
            print(f"  last phase success: {joined or '(none)'}")
        except (OSError, json.JSONDecodeError, ValueError):
            na("last_success.json unreadable")
    else:
        na("no phase has recorded a success yet (last_success.json absent)")
    rej_dir = BUNDLE_ROOT / "cron" / "logs" / "rejected"
    rej = len(list(rej_dir.glob("*"))) if rej_dir.is_dir() else 0
    (na if rej == 0 else bad)(f"rejected quarantine (cron/logs/rejected): {rej} file(s)")
    if rej:
        quarantine_calendar(rej_dir)
    # Sources the retry ceiling has given up on. A growing pending queue used to
    # be the only symptom of a source that fails identically every night, and it
    # never said WHICH source; this does.
    for phase in ("flush", "compile_sessions", "compile_kb"):
        # From the state read above, not utils.quarantined(): that goes through
        # load_state(), which on a corrupt state file writes a copy into
        # cron/logs/rejected/ — so every run of this "changes nothing" view added
        # a file to the very quarantine count it prints two lines up.
        section = state.get(phase)
        stuck = section.get("quarantined") if isinstance(section, dict) else None
        stuck = sorted({str(s) for s in stuck}) if isinstance(stuck, list) else []
        if stuck:
            # NAME them. The count alone used to be the whole report, and it was
            # always 0 anyway: it counted `attempts >= RETRY_LIMIT`, while every
            # caller resets that counter on the same line it quarantines the
            # source. The list lives in its own state key now.
            bad(f"{phase}: {len(stuck)} source(s) quarantined after "
                f"WIKI_RETRY_LIMIT failures — {', '.join(stuck[:5])}"
                + (f" (+{len(stuck) - 5})" if len(stuck) > 5 else ""))
            print(f"      findings: {BUNDLE_ROOT / 'FINDINGS.md'}")
            print(f"      payloads: {BUNDLE_ROOT / 'cron' / 'logs' / 'rejected'}")

    # ── artifact health (Semantic Artifact SLO) ──────────────────────────────
    # Deliberately separate from the pipeline-state block above: that one is
    # PROCESS health (did it run?), this one is ARTIFACT health (did the run
    # produce anything of value, and was it delivered?). A task can be green on
    # the first and empty on the second — that false-green gap is the point.
    print("\n[artifact health]")
    matrix = pending_summary(BUNDLE_ROOT / "cron/state/matrix-pending")
    print(f"  Matrix queue: {matrix['pending']} pending, {matrix['expired']} expired, "
          f"{matrix['unreadable']} unreadable")
    if matrix["oldest_seconds"] is not None:
        print(f"    oldest pending: {matrix['oldest_seconds'] / 3600:.1f} h")
    if any(matrix[k] for k in ("pending", "expired", "unreadable")):
        print("    inspect: python cron/lib/matrix_delivery.py --replay")
    # The two newest yearly slices, not the whole history: this block asks
    # "what did each task do last?", which never needed a decade of records.
    runs = read_latest_runs()
    if not runs:
        na("no runs-<year>.jsonl yet — no task has recorded a terminal verdict "
           "(cron/runs.py documents how to instrument one)")
    else:
        freshness = freshness_windows()
        for task, rec in sorted(latest_by_task(runs).items()):
            verdict = rec.get("verdict", "?")
            items = rec.get("useful_items")
            detail = f"useful={items}" if items is not None else "useful=n/a"
            size = rec.get("artifact_bytes")
            if size is not None:
                detail += f", {size}B"
            ts = rec.get("ts", "?")
            # A verdict is only as good as it is recent. `green (last 2026-05-01)`
            # printed in August is a task that has been silent for four months,
            # and the word "green" is the last thing it should read as: the
            # ledger records the last run, not the current state.
            age = age_days(ts)
            window = freshness.get(task)
            stale = age is not None and window is not None and age > window
            mark = bad if (verdict != "green" or stale) else ok
            note = (f", STALE — last run {age:.0f}d ago, expected within "
                    f"{window}d") if stale else ""
            duration = rec.get("duration_s")
            if duration is not None:
                detail += f", took {duration}s"
            mark(f"{task}: {verdict} ({detail}, last {ts}{note})")

    # An ENABLED task that has never written a record is invisible to the block
    # above: no row, so nothing to be stale about, so nothing anywhere says it
    # exists. That is the same false-green the ledger was built to remove.
    for task in never_recorded():
        bad(f"{task}: enabled in registry.yaml, but has NEVER recorded a run")

    # ── wiki ─────────────────────────────────────────────────────────────────
    print("\n[wiki]")
    print(f"  projects/ pages: {_count_md(WIKI_ROOT / 'projects')}")
    print(f"  kb/ pages:       {_count_md(WIKI_ROOT / 'kb')}")
    daily = WIKI_ROOT / "daily"
    n_daily = len(list(daily.glob("????-??-??.md"))) if daily.is_dir() else 0
    print(f"  daily logs:      {n_daily}")

    where_to_look()

    print(f"\n(status generated {date.today().isoformat()})")
    return 0


def _newest(directory: Path, pattern: str) -> Path | None:
    """The most recently written match of `pattern` in `directory`, or None."""
    try:
        return max(directory.glob(pattern), key=lambda p: p.stat().st_mtime, default=None)
    except OSError:
        return None


def where_to_look() -> None:
    """The files that answer "what happened last night", for THIS install.

    They were spread across INSTALL.md, the architecture doc, the .env template
    and the CHANGELOG, so someone new had no way to learn that depleted.json or
    the launcher's own log existed. Resolved from this install's root, and only
    what is actually there — a path to a file that was never written sends a
    reader looking for something that cannot help.
    """
    print("\n[where to look]")
    logs, state = BUNDLE_ROOT / "cron" / "logs", BUNDLE_ROOT / "cron" / "state"

    def existing(path: Path) -> str | None:
        return str(path) if path.exists() else None

    task_log = _newest(logs, "*_????-??-??.log")
    attempts = _newest(_AUDIT_DIR, "provider_attempts_????-??-??.jsonl")
    ledger = runs_logs()
    places = [
        ("what each task printed",
         task_log and f"{logs / '<task>_<date>.log'}   (newest: {task_log.name})"),
        ("a task the scheduler could not even start", existing(logs / "launcher.log")),
        ("every provider call: status, latency, whether a fallback fired",
         attempts and f"{_AUDIT_DIR / 'provider_attempts_<date>.jsonl'}   (newest: {attempts.name})"),
        ("each task's last verdict, behind [artifact health] above",
         ledger and str(ledger[-1])),
        ("providers taken out of service, and why", existing(_DEPLETED_PATH)),
        ("when every provider last failed at once", existing(CHAIN_DEAD_PATH)),
        ("failures the task monitor has already alerted on",
         existing(state / "task-monitor-seen.json")
         or existing(state / "task-monitor-posix-seen.json")),
        ("what was sent and compiled: markers, retry counts, quarantine", existing(STATE_PATH)),
        ("payloads the pipeline gave up on", existing(logs / "rejected")),
        ("one finding per source it gave up on", existing(BUNDLE_ROOT / "FINDINGS.md")),
    ]
    found = [(why, where) for why, where in places if where]
    if not found:
        na(f"nothing yet under {BUNDLE_ROOT} — no task has run from this install")
    for why, where in found:
        print(f"  {why}:\n      {where}")


# ── hook doctor (--hooks) ────────────────────────────────────────────────────
# INSTALL.md warns that merging a hook entry before its tier is installed "fires
# a hook against a missing file" at every session start, and nothing checked for
# it: self-test.ps1 smoke-ran two tier-1 hooks from fixed paths, on Windows only,
# and never read settings.json at all. This reads the settings.json Claude Code
# loads and checks every command hook wired in it.

# The hooks this bundle ships — the only ones --smoke runs. Each is a no-op on the
# payload below; a hook of the user's own could do anything with it. A test keeps
# this set equal to the hook files in the bundle.
SHIPPED_HOOKS = frozenset({
    "bash-guard.py", "block-iptables-save-to-rules.py", "md2pdf-on-edit.py",
    "prompt-secret-warn.py", "ps1-bom-guard.py", "sensitive-path-guard.py",
    "session-telegram.py", "text-encoding-guard.py",
    "pre-compact.py", "session-end.py", "session-start.py",
})
# Events whose plain-text stdout Claude Code adds to the context; for every other
# event, non-empty stdout has to be JSON.
PLAIN_TEXT_EVENTS = frozenset({"SessionStart", "UserPromptSubmit"})
SCRIPT_SUFFIXES = (".py", ".sh", ".ps1", ".js", ".mjs", ".ts")
HOOK_SMOKE_TIMEOUT = 30


def noop_payload(event: str, scratch: Path) -> dict | None:
    """A payload every shipped hook answers with nothing: no file, no message.

    No transcript path (nothing to save, compact or measure), a Bash command no
    rule matches, a file no hook cares about, a notification type nobody alerts
    on. None for an event this bundle wires no hook to.
    """
    specific = {
        "PreToolUse": {"tool_name": "Bash", "tool_input": {"command": "true"}},
        "PostToolUse": {"tool_name": "Write", "tool_response": {"success": True},
                        "tool_input": {"file_path": str(scratch / "hook-doctor.txt")}},
        "UserPromptSubmit": {"prompt": "hook doctor"},
        "SessionStart": {"source": "startup"},
        "SessionEnd": {"reason": "other"},
        "PreCompact": {"trigger": "auto", "custom_instructions": None},
        "Stop": {"stop_hook_active": False},
        "Notification": {"notification_type": "hook_doctor", "message": "hook doctor"},
    }.get(event)
    if specific is None:
        return None
    return {"session_id": "hook-doctor", "transcript_path": "", "cwd": str(scratch),
            "hook_event_name": event, **specific}


def _hook_argv(hook: dict) -> tuple[list[str] | None, str]:
    """(argv, problem). Shell form is split the way sh and Git Bash split it."""
    command = hook.get("command")
    if not isinstance(command, str) or not command.strip():
        return None, "has no command"
    args = hook.get("args")
    if args is not None:            # exec form: no shell, argv as written
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            return None, "`args` must be a list of strings"
        return [command, *args], ""
    try:
        return shlex.split(command), ""
    except ValueError as exc:
        return None, f"does not parse as a shell command ({exc})"


# The converter budget md2pdf-on-edit.py waits for (MD2PDF_TIMEOUT, default 120)
# plus the 30 s it adds for the converter's own cleanup. A hook `timeout` below
# the sum lets Claude Code kill the hook first — the example sets 180.
MD2PDF_HOOK_MIN_TIMEOUT = 150


def stale_wiring(event: str, matcher, hook: dict, script: str) -> str | None:
    """What an older settings.example-with-hooks.json taught and the bundle no
    longer recommends for this entry, or None.

    Advice, never a failure: every one of these still runs. But a re-install
    never touches the hooks in settings.json, so nothing else would ever say so.
    Each script named here has its step in UPGRADING.md, which
    tests/test_upgrade_notes.py checks.
    """
    if script == "session-telegram.py" and event == "Stop":
        return ("the example now wires this hook to Notification with the matcher "
                "idle_prompt|permission_prompt — Stop fires after every answer; keep "
                "it only for headless `claude -p` runs")
    if script == "session-telegram.py" and event == "Notification" and not matcher:
        return ("give this entry the matcher idle_prompt|permission_prompt — the other "
                "notification types were never worth an alert")
    if script == "ps1-bom-guard.py":
        return ("renamed text-encoding-guard.py, which also fixes .sh files; the old "
                "name keeps working")
    if script == "block-iptables-save-to-rules.py":
        return ("bash-guard.py carries the same rule — drop this entry unless PyYAML is "
                "missing, which makes bash-guard.py inert")
    timeout = hook.get("timeout")
    if script == "md2pdf-on-edit.py" and (not isinstance(timeout, (int, float))
                                          or timeout < MD2PDF_HOOK_MIN_TIMEOUT):
        return (f"set \"timeout\": 180 — the hook waits up to {MD2PDF_HOOK_MIN_TIMEOUT} s "
                f"for the converter, and a shorter timeout kills it before its cleanup")
    return None


def _check_hook(event: str, hook: dict, smoke: bool, scratch: Path,
                matcher=None) -> bool:
    """Print the verdict for one hook entry; True when it is broken."""
    if hook.get("type") != "command":
        na(f"{event}: a `{hook.get('type')}` hook — not checked")
        return False
    argv, problem = _hook_argv(hook)
    if argv is None:
        bad(f"{event}: {problem}: {hook.get('command')!r}")
        return True
    argv = [os.path.expanduser(os.path.expandvars(a)) for a in argv]
    scripts = [a for a in argv[1:] if a.lower().endswith(SCRIPT_SUFFIXES)]
    label = f"{event} → {Path(scripts[0]).name if scripts else argv[0]}"

    placeholders = [a for a in argv if re.search(r"<[\w-]+>", a)]
    if placeholders:
        bad(f"{label}: placeholder never replaced: {', '.join(placeholders)}")
        return True
    exe = argv[0]
    found = Path(exe).is_file() if ("/" in exe or "\\" in exe) else shutil.which(exe)
    if not found:
        bad(f"{label}: interpreter not found: {exe}")
        return True
    for script in scripts:
        if "$" in script:
            na(f"{label}: {script} is expanded by Claude Code at run time — not checked")
        elif not Path(script).is_file():
            bad(f"{label}: script not found: {script}")
            return True

    if (os.name == "nt" and hook.get("args") is None
            and hook["command"].lstrip().startswith(('"', "'")) and not find_bash()):
        bad(f"{label}: no Git Bash on this machine, so Claude Code runs the command "
            f"through PowerShell, which rejects a command starting with a quoted "
            f"path — install Git for Windows, or use exec form (command + args)")
        return True
    if event == "SessionEnd" and "timeout" not in hook:
        na(f"{label}: no `timeout` — every SessionEnd hook then shares a 1.5 s budget")
    advice = stale_wiring(event, matcher, hook, Path(scripts[0]).name if scripts else "")
    if advice:
        na(f"{label}: upgrade: {advice}")

    if not smoke:
        ok(f"{label}: command resolves")
        return False
    name = Path(scripts[0]).name if scripts else ""
    payload = noop_payload(event, scratch)
    if name not in SHIPPED_HOOKS or payload is None:
        ok(f"{label}: command resolves (not a bundle hook here — not run)")
        return False
    try:
        r = subprocess.run(argv, input=json.dumps(payload), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", cwd=scratch,
                           timeout=HOOK_SMOKE_TIMEOUT)
    except subprocess.TimeoutExpired:
        bad(f"{label}: no answer within {HOOK_SMOKE_TIMEOUT}s")
        return True
    except OSError as exc:
        bad(f"{label}: could not start ({exc})")
        return True
    if r.returncode != 0:
        tail = " | ".join((r.stderr or r.stdout).strip().splitlines()[-3:])[:300]
        bad(f"{label}: exited {r.returncode}: {tail}")
        return True
    if r.stdout.strip() and event not in PLAIN_TEXT_EVENTS:
        try:
            json.loads(r.stdout)
        except ValueError:
            bad(f"{label}: stdout is not JSON: {r.stdout.strip()[:120]!r}")
            return True
    ok(f"{label}: smoke run exit 0")
    return False


def check_hooks(settings_arg: str | None, smoke: bool) -> int:
    """The --hooks mode. 0 when every command hook resolves (and runs), else 1."""
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    settings = (Path(settings_arg).expanduser() if settings_arg else
                (Path(config_dir).expanduser() if config_dir else CLAUDE_HOME)
                / "settings.json")
    print(f"=== hook doctor: {settings} ===")
    try:
        data = json.loads(settings.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        bad(f"cannot read {settings} ({exc})")
        return 1
    hooks = data.get("hooks") if isinstance(data, dict) else None
    if not hooks:
        na("no hooks configured")
        return 0
    if not isinstance(hooks, dict):
        bad("`hooks` must be an object keyed by event name")
        return 1
    broken = 0
    with tempfile.TemporaryDirectory(prefix="hook-doctor-",
                                     ignore_cleanup_errors=True) as tmp:
        for event, groups in hooks.items():
            for group in groups if isinstance(groups, list) else [None]:
                entries = group.get("hooks") if isinstance(group, dict) else None
                if not isinstance(entries, list):
                    bad(f"{event}: an entry without a `hooks` list")
                    broken += 1
                    continue
                for hook in entries:
                    if not isinstance(hook, dict):
                        bad(f"{event}: a hook that is not an object")
                        broken += 1
                    elif _check_hook(event, hook, smoke, Path(tmp), group.get("matcher")):
                        broken += 1
    print(f"\n{broken} broken hook(s)" if broken else "\nall hooks resolve")
    return 1 if broken else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Read-only health report for the "
                                                 "bundle, or (--hooks) a hook doctor.")
    parser.add_argument("--hooks", action="store_true",
                        help="check the command hooks wired in settings.json")
    parser.add_argument("--settings", metavar="PATH",
                        help="settings.json to check (default: $CLAUDE_CONFIG_DIR, "
                             "else ~/.claude); implies --hooks")
    parser.add_argument("--smoke", action="store_true",
                        help="also run each bundle hook once, with a payload it "
                             "ignores; implies --hooks")
    parser.add_argument("--llm-attempts", action="store_true", help="summarize the local provider audit")
    parser.add_argument("--since", type=date.fromisoformat, help="first audit date (YYYY-MM-DD)")
    parser.add_argument("--until", type=date.fromisoformat, help="last audit date (YYYY-MM-DD)")
    opts = parser.parse_args()
    if opts.llm_attempts:
        if opts.hooks or opts.smoke or opts.settings or (
                opts.since and opts.until and opts.since > opts.until):
            parser.error("select either the audit or hooks, and supply dates in increasing order")
        llm_attempts(opts.since, opts.until)
        sys.exit(0)
    if opts.since or opts.until:
        parser.error("--since and --until require --llm-attempts")
    # Both options mean something only to the doctor, so either one asks for it.
    # --smoke alone always ran it while the help said "with --hooks"; --settings
    # alone printed the status view and ignored the file it was handed.
    if opts.hooks or opts.smoke or opts.settings:
        sys.exit(check_hooks(opts.settings, opts.smoke))
    sys.exit(main())
