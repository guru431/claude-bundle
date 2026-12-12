"""agents-md-sync-check: rejecting bad claims, and applying only safe edits.

The job edits AGENTS.md unattended, so the two things worth pinning down are
what it refuses to believe and what it refuses to write. Both were shaped by a
live run in the meta-repo where the model reported 12 drift items and 5 were
pure invention — including one whole file pair that had nothing wrong with it.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CRON = ROOT / "home-claude" / "cron"


@pytest.fixture(scope="module")
def sync(tmp_path_factory):
    """Import the script by path — its filename is not a valid module name.

    From a COPY of `cron/`, never the repo's own tree. Every path in these
    scripts is derived from `__file__`, so importing the real one pointed
    LOG_DIR at `home-claude/cron/logs/` — and `test_a_run_that_examined_nothing`
    calls `main()`, which duly created `agents-md-sync-check_<date>.log` inside
    the working tree of the repository under test. The same import also read
    whatever `home-claude/.env` and `bundle.local.yaml` happened to exist on the
    developer's machine, both gitignored, which is the coincidence
    `tests/conftest.py` was written to end.
    """
    import shutil

    root = tmp_path_factory.mktemp("bundle")
    shutil.copytree(CRON, root / "cron")
    cron = root / "cron"

    sys.path.insert(0, str(cron / "hooks"))
    sys.modules.pop("utils", None)          # rooted at the copy, not the repo
    spec = importlib.util.spec_from_file_location(
        "agents_md_sync_check", cron / "agents-md-sync-check.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["agents_md_sync_check"] = mod
    spec.loader.exec_module(mod)
    return mod


# ── verify_report: claims that can be disproved mechanically ────────────────

def test_drops_missing_claim_when_the_identifier_is_there(sync):
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- AGENTS.md never mentions `scripts/setup.sh`\n")
    cleaned, dropped = sync.verify_report(report, "run `scripts/setup.sh` once\n")

    assert cleaned == ""
    assert len(dropped) == 1


def test_matches_on_the_path_tail_too(sync):
    """The model quotes `~/.config/routing.md`, the file spells it absolutely."""
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- No mention of `~/.config/routing.md`\n")
    cleaned, dropped = sync.verify_report(
        report, "see `/home/user/.config/routing.md` for routing\n")

    assert cleaned == ""
    assert dropped


def test_a_bare_basename_does_not_vouch_for_a_path(sync):
    """The tail used to be the basename alone, and `README.md` or `.mcp.json`
    is in almost any AGENTS.md — a real missing item was dropped on it."""
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- No mention of `tools/network/.mcp.json`\n")
    cleaned, dropped = sync.verify_report(report, "MCP servers live in `.mcp.json`\n")

    assert "tools/network/.mcp.json" in cleaned
    assert dropped == []


def test_every_path_of_a_command_is_checked_on_its_own(sync):
    """A multi-word fragment is a command: the tail of its last word being in the
    file passed the whole item off as false."""
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- run `python scripts/mcp-probe.py network/.mcp.json` after edits\n")
    cleaned, dropped = sync.verify_report(report, "edit `network/.mcp.json` by hand\n")

    assert "mcp-probe.py" in cleaned
    assert dropped == []
    cleaned, dropped = sync.verify_report(
        report, "`scripts/mcp-probe.py` checks `network/.mcp.json`\n")
    assert dropped, "both paths are there — the claim is false"


def test_keeps_a_claim_that_is_actually_true(sync):
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- `scripts/gen-scheduler.py` is not listed\n")
    cleaned, dropped = sync.verify_report(report, "| scripts | `install.ps1` |\n")

    assert "gen-scheduler.py" in cleaned
    assert dropped == []


def test_keeps_a_claim_when_only_some_identifiers_are_present(sync):
    """"X is missing, only Y is there" — Y present, X absent: a real item."""
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- `enable-guard.sh` missing, only `core.hooksPath` documented\n")
    cleaned, dropped = sync.verify_report(report, "activate: `core.hooksPath`\n")

    assert "enable-guard.sh" in cleaned
    assert dropped == []


def test_drops_an_item_whose_two_values_are_the_same(sync):
    """"stale `X`, current `"X"`" — a difference of quoting, not of content."""
    report = ('### OUTDATED_IN_AGENTS\n'
              '- Stale path `/usr/bin/python` (current: `"/usr/bin/python"`)\n')
    cleaned, dropped = sync.verify_report(report, "unrelated content\n")

    assert cleaned == ""
    assert len(dropped) == 1


def test_absence_filter_does_not_touch_other_sections(sync):
    """A contradiction about a present identifier is still a contradiction."""
    report = ("### CONTRADICTIONS\n"
              "- AGENTS.md says `API_TOKEN`, CLAUDE.md says `API_KEY`\n")
    cleaned, dropped = sync.verify_report(report, "the `API_TOKEN` variable\n")

    assert "API_KEY" in cleaned
    assert dropped == []


def test_emptied_section_header_is_removed(sync):
    report = ("### CRITICAL_MISSING_IN_AGENTS\n"
              "- `setup.sh` missing\n"
              "\n"
              "### OUTDATED_IN_AGENTS\n"
              "- a genuinely stale path\n")
    cleaned, _ = sync.verify_report(report, "`setup.sh`\n")

    assert "CRITICAL_MISSING_IN_AGENTS" not in cleaned
    assert "OUTDATED_IN_AGENTS" in cleaned


# ── apply_edits: only unambiguous, non-leaking replacements ─────────────────

def test_applies_a_unique_edit(sync):
    text = "alpha\nAPI_TOKEN\nomega\n"
    new_text, applied, failed = sync.apply_edits(
        text, [{"item": "var name", "old": "API_TOKEN", "new": "API_KEY"}], public=False)

    assert "API_KEY" in new_text and "API_TOKEN" not in new_text
    assert applied == ["var name"] and failed == []


def test_refuses_an_ambiguous_edit(sync):
    """Two matches means the model cannot say which one it meant."""
    text = "dup\ndup\n"
    new_text, applied, failed = sync.apply_edits(
        text, [{"item": "ambiguous", "old": "dup", "new": "fixed"}], public=False)

    assert new_text == text and applied == []
    assert "occurs 2 times" in failed[0]


def test_refuses_an_edit_whose_anchor_is_absent(sync):
    _, applied, failed = sync.apply_edits(
        "content\n", [{"item": "phantom", "old": "absent", "new": "x"}], public=False)

    assert applied == [] and "occurs 0 times" in failed[0]


def test_skip_reason_is_carried_to_the_findings(sync):
    _, applied, failed = sync.apply_edits(
        "content\n", [{"item": "hard one", "skip_reason": "needs a human"}], public=False)

    assert applied == [] and "needs a human" in failed[0]


@pytest.mark.parametrize("leak", [
    "host 192.168.0.42",
    "internal 10.0.0.8",
    "key sk-abcdef123456",
    "token ghp_abcdef123456",
])
def test_leak_gate_blocks_private_data_in_a_public_repo(sync, leak):
    text = "placeholder\n"
    new_text, applied, failed = sync.apply_edits(
        text, [{"item": "leak", "old": "placeholder", "new": leak}], public=True)

    assert new_text == text and applied == []
    assert "private data" in failed[0]


def test_the_same_edit_is_fine_in_a_private_repo(sync):
    new_text, applied, failed = sync.apply_edits(
        "placeholder\n",
        [{"item": "internal host", "old": "placeholder", "new": "host 192.168.0.42"}],
        public=False)

    assert "192.168.0.42" in new_text and applied and failed == []


def test_a_clean_edit_passes_in_a_public_repo(sync):
    new_text, applied, failed = sync.apply_edits(
        "| scripts | `install.ps1` |\n",
        [{"item": "add script",
          "old": "| scripts | `install.ps1` |",
          "new": "| scripts | `install.ps1`, `gen-scheduler.py` |"}],
        public=True)

    assert "gen-scheduler.py" in new_text and applied and failed == []


def test_malformed_edits_are_reported_not_raised(sync):
    _, applied, failed = sync.apply_edits(
        "content\n",
        [{"item": "no anchor"}, {"old": "content"}, {"item": "x", "old": "content", "new": ""}],
        public=False)

    assert applied == [] and len(failed) == 3


# ── autofix: the size guards around a model's edits ────────────────────────

AGENTS_FIXTURE = ("# Project\n\nCompact pointer file.\n\n"
                  "- entry point: `scripts/run.sh`\n- tests: `pytest -q`\n")


def _stub_fix_answer(sync, monkeypatch, edits: list[dict]) -> None:
    import json
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: json.dumps(edits))


def test_autofix_refuses_an_edit_that_balloons_the_file(sync, tmp_path, monkeypatch):
    """Only shrinking was guarded; pouring CLAUDE.md into AGENTS.md was not.

    A dump anchored on a unique line applies cleanly, and the nightly push
    commits it into somebody's repository.
    """
    agents = tmp_path / "AGENTS.md"
    agents.write_text(AGENTS_FIXTURE, encoding="utf-8")
    dump = "- tests: `pytest -q`\n" + "".join(
        f"- rule {i}: a whole section copied over from CLAUDE.md\n" for i in range(12))
    _stub_fix_answer(sync, monkeypatch,
                     [{"item": "sync", "old": "- tests: `pytest -q`\n", "new": dump}])

    applied, failed = sync.autofix("myproject", "# CLAUDE.md\n", AGENTS_FIXTURE,
                                   "- drift", agents, public=False)

    assert applied == []
    assert any("grew" in item for item in failed), failed
    assert agents.read_text(encoding="utf-8") == AGENTS_FIXTURE


def test_autofix_still_applies_an_ordinary_addition(sync, tmp_path, monkeypatch):
    """The growth limit must leave room for the edit this job exists to make."""
    agents = tmp_path / "AGENTS.md"
    agents.write_text(AGENTS_FIXTURE, encoding="utf-8")
    _stub_fix_answer(sync, monkeypatch, [{
        "item": "add lint entry point", "old": "- tests: `pytest -q`\n",
        "new": "- tests: `pytest -q`\n- lint: `ruff check .`\n"}])

    applied, failed = sync.autofix("myproject", "# CLAUDE.md\n", AGENTS_FIXTURE,
                                   "- drift", agents, public=False)

    assert applied == ["add lint entry point"] and failed == []
    assert "ruff check" in agents.read_text(encoding="utf-8")


def test_autofix_refuses_a_path_into_a_missing_directory(sync, tmp_path, monkeypatch):
    """The model completed a path from CLAUDE.md against the wrong root: a
    correct `dashboard/app/web/static/views/<view>.js` became
    `dashboard/static/views/<view>.js` — no such directory — and was applied."""
    (tmp_path / "dashboard" / "app" / "web" / "static" / "views").mkdir(parents=True)
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path / "projects")
    agents = tmp_path / "AGENTS.md"
    agents.write_text(AGENTS_FIXTURE, encoding="utf-8")
    _stub_fix_answer(sync, monkeypatch, [{
        "item": "dashboard views", "old": "- tests: `pytest -q`\n",
        "new": "- tests: `pytest -q`\n- views: `dashboard/static/views/<view>.js`\n"}])

    applied, failed = sync.autofix("myproject", "# CLAUDE.md\n", AGENTS_FIXTURE,
                                   "- drift", agents, public=False)

    assert applied == []
    assert any("dashboard/static/views" in item for item in failed), failed
    assert agents.read_text(encoding="utf-8") == AGENTS_FIXTURE


def test_autofix_accepts_a_placeholder_path_in_an_existing_directory(sync, tmp_path,
                                                                     monkeypatch):
    """The directory before `<…>` exists — the edit applies."""
    (tmp_path / "app" / "views").mkdir(parents=True)
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path / "projects")
    agents = tmp_path / "AGENTS.md"
    agents.write_text(AGENTS_FIXTURE, encoding="utf-8")
    _stub_fix_answer(sync, monkeypatch, [{
        "item": "views", "old": "- tests: `pytest -q`\n",
        "new": "- tests: `pytest -q`\n- `app/views/<view>.js`\n"}])

    applied, failed = sync.autofix("myproject", "# CLAUDE.md\n", AGENTS_FIXTURE,
                                   "- drift", agents, public=False)

    assert failed == [] and applied == ["views"]
    assert "app/views/<view>.js" in agents.read_text(encoding="utf-8")


def test_remote_home_and_url_paths_are_not_checked(sync, tmp_path):
    new = ("`/etc/app/env` `~/.claude/x/y.md` `https://a.b/c/d` `host:/opt/x/y`"
           " `c:/none/x` `$HOME/a/b` `<project>/FINDINGS.md` `README.md`")
    assert sync.missing_path_dirs(new, "", (tmp_path,)) == []
    assert sync.missing_path_dirs("`nowhere/x.md`", "", (tmp_path,)) == [
        ("nowhere/x.md", "nowhere")]
    # a path the file already holds is not this edit's business
    assert sync.missing_path_dirs("`nowhere/x.md`", "see nowhere/x.md", (tmp_path,)) == []
    # a sibling project's path is found under the second root, projects_root
    (tmp_path / "projects" / "sibling" / "scripts").mkdir(parents=True)
    assert sync.missing_path_dirs("`sibling/scripts/x.py`", "",
                                  (tmp_path / "here", tmp_path / "projects")) == []


# ── file handling ──────────────────────────────────────────────────────────

def test_detect_newline_preserves_the_files_own_style(sync, tmp_path):
    """A two-line edit must not rewrite every line ending in the file."""
    lf, crlf = tmp_path / "lf.md", tmp_path / "crlf.md"
    lf.write_bytes(b"one\ntwo\n")
    crlf.write_bytes(b"one\r\ntwo\r\n")

    assert sync.detect_newline(lf) == "\n"
    assert sync.detect_newline(crlf) == "\r\n"


def test_findings_entry_creates_the_file_with_the_canonical_header(sync, tmp_path):
    findings = tmp_path / "FINDINGS.md"
    sync.append_to_findings(findings, "myproject", "### CONTRADICTIONS\n- something")

    text = findings.read_text(encoding="utf-8")
    assert text.startswith("# Findings — myproject\n")
    assert "sync drift — myproject [P3]" in text


def test_findings_entry_goes_above_existing_entries(sync, tmp_path):
    # The header comes from utils — the one source every generator shares. The
    # script no longer imports it: since the FINDINGS.md writer itself moved to
    # utils, the header is that writer's business, not this script's.
    from utils import findings_header

    findings = tmp_path / "FINDINGS.md"
    findings.write_text(findings_header("myproject") +
                        "## 2020-01-01 · An older finding [P2]\n**Status:** open\n",
                        encoding="utf-8")
    sync.append_to_findings(findings, "myproject", "### CONTRADICTIONS\n- something")

    body = findings.read_text(encoding="utf-8")
    assert body.index("sync drift") < body.index("An older finding")
    assert body.startswith("# Findings — myproject\n")


def test_open_finding_is_detected_for_dedup(sync, tmp_path):
    findings = tmp_path / "FINDINGS.md"
    sync.append_to_findings(findings, "myproject", "### CONTRADICTIONS\n- something")

    assert sync.has_open_drift_finding(findings, "myproject") is True
    assert sync.has_open_drift_finding(findings, "otherproject") is False


def test_pair_without_claude_md_is_skipped(sync, tmp_path):
    """No CLAUDE.md means there is nothing to be the source of truth.

    The third value is `examined`, and main() counts on it to tell "checked
    everything, all in sync" from "could not check anything". Here it is None:
    there is no pair at all, so it is neither verified nor missed.
    """
    drifted, fixed, examined = sync.check_pair(
        "myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
        tmp_path / "FINDINGS.md", tmp_path / "run.log")

    assert (drifted, fixed, examined) == (False, 0, None)
    assert not (tmp_path / "FINDINGS.md").exists()


def test_projects_without_claude_md_do_not_fail_the_run(sync, tmp_path, monkeypatch):
    """A project with no CLAUDE.md counted as a pair nobody could examine, so a
    projects_root of such folders failed every run as "LLM unreachable for
    all" — without one call made."""
    for name in ("myproject", "otherproject"):
        (tmp_path / name).mkdir()
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path)
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: pytest.fail("no pair, no call"))
    monkeypatch.setattr(sys, "argv", ["agents-md-sync-check.py"])

    assert sync.main() == 0


def test_agents_md_linking_to_claude_md_is_not_a_drift(sync, tmp_path, monkeypatch):
    """A git symlink AGENTS.md → CLAUDE.md, checked out with core.symlinks=false,
    is a one-line file reading `CLAUDE.md`. The model saw an empty AGENTS.md,
    the fix was refused as a balloon, and a drift finding was filed every week."""
    (tmp_path / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("CLAUDE.md", encoding="utf-8")
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: pytest.fail("the link reached the LLM"))

    assert sync.check_pair("myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
                           tmp_path / "FINDINGS.md", tmp_path / "run.log") == (False, 0, None)
    assert not (tmp_path / "FINDINGS.md").exists()
    assert "SKIP (AGENTS.md is a link to CLAUDE.md)" in (
        tmp_path / "run.log").read_text(encoding="utf-8")


def test_a_failing_pair_does_not_stop_the_others(sync, tmp_path, monkeypatch):
    for name in ("alpha", "beta"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path)
    seen = []

    def check(project, *a):
        seen.append(project)
        if project == "alpha":
            raise PermissionError("AGENTS.md is busy")
        return False, 0, True
    monkeypatch.setattr(sync, "check_pair", check)
    monkeypatch.setattr(sys, "argv", ["agents-md-sync-check.py"])

    assert sync.main() == 1, "a pair that could not be checked must reach the monitor"
    assert seen == ["alpha", "beta"]
    text = "".join(p.read_text(encoding="utf-8")
                   for p in sync.LOG_DIR.glob("agents-md-sync-check_*.log"))
    assert "alpha: FAILED to check the pair — PermissionError" in text
    assert "1 pair(s) seen, 1 actually examined" in text


def test_missing_agents_md_is_filed_once(sync, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    findings = tmp_path / "FINDINGS.md"

    first = sync.check_pair("myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
                            findings, tmp_path / "run.log")
    second = sync.check_pair("myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
                             findings, tmp_path / "run.log")

    assert first == (True, 0, True)
    assert second == (False, 0, True), "the same missing file was filed twice"
    assert findings.read_text(encoding="utf-8").count("sync drift") == 1


def test_an_unreadable_agents_md_is_not_reported_missing(sync, tmp_path, monkeypatch):
    """read_file gives None for an absent file and for one it cannot read, and
    both were filed as "AGENTS.md is missing" — in a repository that has one."""
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Project\n", encoding="utf-8")
    real = sync.read_file
    monkeypatch.setattr(sync, "read_file",
                        lambda p: None if p.name == "AGENTS.md" else real(p))
    findings = tmp_path / "FINDINGS.md"

    assert sync.check_pair("myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
                           findings, tmp_path / "run.log") == (False, 0, False)
    assert not findings.exists(), "an unreadable AGENTS.md was filed as missing"


def test_a_run_that_examined_nothing_exits_nonzero(sync, tmp_path, monkeypatch):
    """Every project failing to reach the provider is not a clean sweep.

    main() used to return None on this path, so a night where nothing was
    verified reported success — for the one task in the bundle that edits files
    in other people's repositories.
    """
    project = tmp_path / "myproject"
    project.mkdir()
    (project / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    (project / "AGENTS.md").write_text("# Project\n", encoding="utf-8")
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path)
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: None)
    monkeypatch.setattr(sys, "argv", ["agents-md-sync-check.py"])
    # The ledger record is written by runs.terminal_record, into the RUNS_DIR that
    # `runs` resolved when it was IMPORTED — during collection, or in the module
    # fixture above, both before any per-test fixture exists. It lands in tmp
    # because tests/conftest.py sets CLAUDE_BUNDLE_RUNS_DIR for the whole session
    # first; the per-test value this comment used to credit never reaches it.

    assert sync.main() == 1


def test_unknown_cli_flags_stop_before_checking_projects(sync, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["agents-md-sync-check.py", "--dryrun"])
    monkeypatch.setattr(sync, "_check_projects",
                        lambda *a: pytest.fail("unknown argument reached project writes"))
    with pytest.raises(SystemExit) as exc:
        sync.main()
    assert exc.value.code == 2


@pytest.mark.parametrize("flag", ["--dry-run", "--no-llm"])
def test_preview_never_calls_the_provider_or_files_missing_agents(sync, tmp_path,
                                                                monkeypatch, capsys, flag):
    for name in ("full", "missing"):
        project = tmp_path / name
        project.mkdir()
        (project / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    agents = tmp_path / "full" / "AGENTS.md"
    agents.write_text("# Existing rules\n", encoding="utf-8")
    monkeypatch.setattr(sync, "PROJECTS_ROOT", tmp_path)
    monkeypatch.setattr(sync, "working_copy_allowed", lambda _: True)
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: pytest.fail("preview called the provider"))
    monkeypatch.setattr(sys, "argv", ["agents-md-sync-check.py", flag])

    assert sync.main() == 0
    preview = capsys.readouterr().out
    assert "full: DRY RUN" in preview
    assert "missing: DRY RUN" in preview
    assert agents.read_text(encoding="utf-8") == "# Existing rules\n"
    assert not list(tmp_path.glob("*/FINDINGS.md"))
    assert not (tmp_path / "missing" / "AGENTS.md").exists()


# ── the "no drift" answer ──────────────────────────────────────────────────

@pytest.mark.parametrize("answer", ["OK", "OK.", "OK!", "**OK**", "**OK.**", "`OK`",
                                    "OK\nall in sync", "OK — no drift"])
def test_ok_answer_variants_are_recognised(sync, answer):
    assert sync.is_ok_response(answer)


@pytest.mark.parametrize("answer", ["OKAY", "Not OK", "- AGENTS.md never mentions `x`",
                                    "OK?", "### CRITICAL_MISSING_IN_AGENTS\n- `x`",
                                    "OK — except:\n### CONTRADICTIONS\n- `x`",
                                    "OK\n## OUTDATED_IN_AGENTS\n- `y`"])
def test_non_ok_answers_are_not_taken_for_ok(sync, answer):
    assert not sync.is_ok_response(answer)


def test_ok_with_a_dot_does_not_trigger_the_autofix(sync, tmp_path, monkeypatch):
    """`OK.` read as drift: a second, larger fix call and a finding about nothing."""
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Project\n", encoding="utf-8")
    monkeypatch.setattr(sync, "llm_call", lambda *a, **k: "**OK.**\n")
    monkeypatch.setattr(sync, "autofix", lambda *a, **k: pytest.fail("autofix on an OK"))

    assert sync.check_pair("myproject", tmp_path / "CLAUDE.md", tmp_path / "AGENTS.md",
                           tmp_path / "FINDINGS.md", tmp_path / "run.log") == (False, 0, True)
    assert not (tmp_path / "FINDINGS.md").exists()
