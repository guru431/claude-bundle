"""End-to-end wiki-pipeline smoke test with the offline `mock` LLM provider.

The bundle's core value — turning a daily log into atomic project pages, then
rebuilding the index and linting the vault — was never exercised by CI, yet
every past review found real bugs in exactly this pipeline. This test drives
compile-sessions → build-index → lint against a fixture, using
`WIKI_LLM_PROVIDER=mock` (utils._llm_mock) so it needs no network and no key.

It copies cron/ into a tmpdir so every path the scripts derive from __file__
(BUNDLE_ROOT, WIKI_ROOT, state, logs) lands in the tmpdir — the repo's own
wiki/ is never touched.

Run: pytest tests/ -q
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

from conftest import copy_cron_tree

ROOT = Path(__file__).resolve().parent.parent


def _run(script: Path, env_extra: dict, cwd: Path,
         args: list[str] | None = None) -> subprocess.CompletedProcess:
    import os
    env = os.environ.copy()
    # Neutralise any real provider config from the developer's shell.
    for k in ("DEEPSEEK_KEY", "OPENCODE_GO_API_KEY", "OPENCODE_GO_KEY"):
        env.pop(k, None)
    env.update(env_extra)
    env["WIKI_LLM_PROVIDER"] = "mock"
    return subprocess.run(
        [sys.executable, str(script), *(args or [])],
        cwd=str(cwd), env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120,
    )


@pytest.fixture()
def bundle(short_tmp_path: Path) -> Path:
    """A throwaway bundle tree: cron/ copied in, an empty wiki/ with one daily.

    At the top of %TEMP%, not under --basetemp: see conftest.short_tmp_path.
    As in conftest.cron_copy, exclude runtime logs, state and bytecode caches.
    """
    tmp_path = short_tmp_path
    copy_cron_tree(tmp_path)
    wiki = tmp_path / "wiki"
    (wiki / "daily").mkdir(parents=True)
    # Replicate the shipped vault skeleton the index builder expects to exist.
    for sub in ("kb/concepts", "kb/tools", "kb/people", "projects"):
        (wiki / sub).mkdir(parents=True, exist_ok=True)
    # Minimal main index so build-index's stats-table update has a target.
    (wiki / "index.md").write_text(
        "# Wiki\n\n## Stats\n\n| Section | Pages | Updated |\n"
        "|---------|-------|---------|\n| projects/ | 0 | - |\n",
        encoding="utf-8",
    )
    # One daily log with a single, cleanly-named project section.
    (wiki / "daily" / "2026-01-01.md").write_text(
        "# Daily 2026-01-01\n\n## myproject\n"
        "Investigated the widget parser dropping trailing tokens; the boundary\n"
        "check was off by one. Fixed and verified against the sample corpus.\n",
        encoding="utf-8",
    )
    return tmp_path


def test_compile_build_lint(bundle: Path):
    wiki = bundle / "wiki"

    # Canned compile-sessions response: one page under projects/myproject/.
    page_body = (
        "# Widget parser fix\n\n"
        "The parser dropped trailing tokens because the boundary check was "
        "off by one. Adjusting it fixed the loss. Verified against the sample "
        "corpus. Back to [[index]].\n"
    )
    resp = bundle / "compile_response.json"
    resp.write_text(json.dumps(
        [{"path": "projects/myproject/widget-parser-fix.md",
          "action": "create", "content": page_body}]), encoding="utf-8")

    # 1) compile-sessions: daily → project page (right slug, not "main").
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"compile-sessions failed:\n{r.stdout}\n{r.stderr}"

    proj_pages = list((wiki / "projects" / "myproject").glob("*.md"))
    proj_pages = [p for p in proj_pages if p.name != "_log.md"]
    assert proj_pages, f"no page created under projects/myproject; stdout:\n{r.stdout}"
    assert not (wiki / "projects" / "main").exists(), \
        "section collapsed into projects/main instead of its own slug"

    # 2) build-index: projects/index.md regenerated and names the project.
    r = _run(bundle / "cron" / "wiki" / "wiki-build-index.py", {}, cwd=bundle)
    assert r.returncode == 0, f"build-index failed:\n{r.stdout}\n{r.stderr}"
    idx = wiki / "projects" / "index.md"
    assert idx.is_file(), "projects/index.md not written"
    assert "myproject" in idx.read_text(encoding="utf-8")

    # 3) lint: no ERRORs (broken links / ambiguous names / index desync).
    r = _run(bundle / "cron" / "wiki" / "wiki-lint.py", {}, cwd=bundle)
    assert r.returncode == 0, f"lint crashed:\n{r.stdout}\n{r.stderr}"
    m = re.search(r"(\d+)\s+errors", r.stdout)
    assert m, f"lint printed no stats line:\n{r.stdout}"
    assert int(m.group(1)) == 0, f"lint reported errors:\n{r.stdout}"


def test_compile_rejects_path_escape(bundle: Path):
    """A page path that escapes projects/ ('projects/../CLAUDE.md') must be
    rejected: no file written outside the tree, the payload quarantined, and the
    run flagged as a hard failure (wave-1 contract: exit != 0)."""
    wiki = bundle / "wiki"
    resp = bundle / "escape_response.json"
    resp.write_text(json.dumps(
        [{"path": "projects/../CLAUDE.md", "action": "create",
          "content": "# Escaped\n\nThis must never be written outside projects/.\n"}]),
        encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode != 0, \
        f"expected non-zero exit on rejected payload:\n{r.stdout}\n{r.stderr}"
    # No page escaped the projects/ tree.
    assert not (wiki / "CLAUDE.md").exists(), "traversal wrote a page under wiki/"
    assert not (bundle / "CLAUDE.md").exists(), "traversal wrote a page in the bundle"
    # The dropped payload was quarantined for later inspection.
    rejected = list((bundle / "cron" / "logs" / "rejected").glob("*"))
    assert rejected, f"no quarantine file under cron/logs/rejected/:\n{r.stdout}"


def test_a_page_aimed_at_another_project_is_quarantined_with_its_payload(bundle: Path):
    """What is kept for inspection is the refused change itself, filed under the
    daily and project it came from. The call passed its arguments in the wrong
    order: the file held the single word "path-outside-project", and the change
    — sanitised and cut to 80 characters — ended up in the file NAME. And it is
    kept readable: json.dumps escaped every Cyrillic letter as \\uXXXX."""
    resp = bundle / "foreign_response.json"
    resp.write_text(json.dumps(
        [{"path": "projects/otherproject/foreign-page.md", "action": "create",
          "content": "# Foreign\n\nAimed at another project's pages. Чужая страница.\n"}]),
        encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode != 0, f"a refused change did not fail the run:\n{r.stdout}\n{r.stderr}"
    assert not (bundle / "wiki" / "projects" / "otherproject").exists()
    rejected_dir = bundle / "cron" / "logs" / "rejected"
    kept = list(rejected_dir.glob("*_path-outside-project.txt"))
    assert len(kept) == 1, sorted(p.name for p in rejected_dir.glob("*"))
    assert kept[0].name.endswith("_2026-01-01_myproject_path-outside-project.txt"), kept[0].name
    body = kept[0].read_text(encoding="utf-8")
    assert "projects/otherproject/foreign-page.md" in body and "Aimed at another project" in body, body
    assert "Чужая страница." in body, body


@pytest.mark.integration  # Repeated CLI invocations exceeded one second on Windows.
def test_a_source_that_always_fails_is_quarantined_once(bundle: Path):
    """The retry ceiling, end to end: three runs, then it stops — once.

    The pieces were each unit-tested (the counter bumps, a finding dedupes) and
    the BEHAVIOUR they exist for was not: a source the provider deterministically
    refuses must stop being re-sent after WIKI_RETRY_LIMIT nights, leave its
    payload where a human can read it, and file exactly ONE finding rather than
    one per night. Getting this wrong is expensive in the direction that does not
    announce itself — every night, forever, for the same rejected payload.
    """
    # Deterministically unusable: a prose refusal, not JSON. Retrying reproduces
    # it exactly, which is what makes it count against the ceiling (a provider
    # outage is `transient` and deliberately does not).
    resp = bundle / "unusable_response.txt"
    resp.write_text("I'm sorry, I can't help with that.\n", encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"

    for _ in range(3):
        r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert "QUARANTINED after 3" in r.stdout, \
        f"the ceiling did not stop the source on the third run:\n{r.stdout}"

    rejected = list((bundle / "cron" / "logs" / "rejected").glob("*"))
    assert rejected, f"the payload was not kept for inspection:\n{r.stdout}"

    findings = bundle / "FINDINGS.md"
    assert findings.is_file(), f"no finding was filed:\n{r.stdout}"
    body = findings.read_text(encoding="utf-8")
    entries = [ln for ln in body.splitlines() if ln.startswith("## ")]
    assert len(entries) == 1, f"expected exactly one finding, got {entries}"

    # A fourth run must not re-send the source: the ceiling is reached, so the
    # night is a no-op rather than another call and another finding.
    r4 = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    after = findings.read_text(encoding="utf-8")
    assert after.count("\n## ") == body.count("\n## "), \
        f"a second finding was filed for an already-quarantined source:\n{r4.stdout}"


@pytest.mark.integration  # Repeated CLI invocations exceeded one second on Windows.
def test_a_daily_whose_paths_are_always_rejected_reaches_the_ceiling(bundle: Path):
    """A rejected change is a deterministic failure, and it must count.

    The model answered, so the call's kind was `ok`; the ceiling never counts
    `ok`; and a daily whose answer always names another project's path failed
    every night with no end — the loop the ceiling exists for.
    """
    resp = bundle / "out_of_scope.json"
    resp.write_text(json.dumps([{
        "path": "projects/someotherproject/page.md", "action": "create",
        "content": "# Page\n\nWritten for the wrong project. [[index]]\n"}]),
        encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    for _ in range(3):
        r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert "QUARANTINED after 3" in r.stdout, \
        f"rejected paths never counted towards the ceiling:\n{r.stdout}"
    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0 and "Nothing to compile" in r.stdout, \
        f"the quarantined daily was sent a fourth time:\n{r.stdout}"


def _kb_article(bundle: Path, name: str, data: bytes) -> Path:
    arts = bundle / "kb_sources" / "articles"
    arts.mkdir(parents=True, exist_ok=True)
    path = arts / name
    path.write_bytes(data)
    # compile-kb skips a source younger than five minutes (it may still be written).
    os.utime(path, (1_000_000_000, 1_000_000_000))
    return path


def _ledger_rows(task: str) -> list[dict]:
    """This test's run-ledger records for `task` (conftest points the ledger at tmp)."""
    rows = []
    for path in Path(os.environ["CLAUDE_BUNDLE_RUNS_DIR"]).glob("runs-*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line) if line.strip() else {}
            if rec.get("task") == task:
                rows.append(rec)
    return rows


@pytest.mark.parametrize("script,task,prompt", [
    ("wiki-flush-sessions.py", "ClaudeWikiFlush", "wiki-flush-sessions.md"),
    ("wiki-compile-sessions.py", "ClaudeWikiCompileSessions", "wiki-compile-sessions.md"),
    ("wiki-compile-kb.py", "ClaudeWikiCompileKB", "wiki-compile-kb.md"),
])
def test_a_phase_that_crashes_still_leaves_its_ledger_record(bundle: Path, tmp_path: Path,
                                                             script: str, task: str,
                                                             prompt: str):
    """The record was written at the END of main(), so an exception before it left
    no row, and a crashed night looked exactly like a task that never ran. A
    missing prompt file — a partial deploy — is the crash here."""
    home = tmp_path / "home_crash"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-crash"
    proj_dir.mkdir(parents=True)
    _seed_session_jsonl(proj_dir / "s.jsonl", 12, SESSION_DAY)           # flush: a bucket
    _kb_article(bundle, "crash.md", b"An article nobody will compile.\n")  # compile-kb: a file
    (bundle / "cron" / "prompts" / prompt).unlink()

    r = _run(bundle / "cron" / "wiki" / script,
             {"USERPROFILE": str(home), "HOME": str(home)}, cwd=bundle)
    assert r.returncode != 0 and "FileNotFoundError" in r.stderr, r.stderr
    rows = _ledger_rows(task)
    assert len(rows) == 1, f"the crashed run left no ledger record:\n{r.stderr}"
    assert rows[0]["process_rc"] == 1, rows[0]
    assert "crashed: FileNotFoundError" in rows[0]["note"], rows[0]


@pytest.mark.integration  # Repeated CLI invocations exceeded one second on Windows.
def test_compile_kb_stops_resending_an_article_with_a_rejected_path(bundle: Path):
    """The partially-rejected article was kept for a retry — with no ceiling."""
    _kb_article(bundle, "widgets.md", b"Widgets are small parts.\n")
    resp = bundle / "kb_partial.json"
    resp.write_text(json.dumps([
        {"path": "kb/concepts/Widget.md", "action": "create",
         "content": "# Widget\n\nA small part. See [[index]].\n"},
        {"path": "projects/elsewhere/leak.md", "action": "create",
         "content": "# Leak\n\nNot the curator's namespace.\n"}]), encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-kb.py"
    for _ in range(3):
        r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert "QUARANTINED after 3" in r.stdout, \
        f"a partially rejected article was retried with no ceiling:\n{r.stdout}"
    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert "Nothing to process" in r.stdout, f"the article was sent again:\n{r.stdout}"


def test_compile_kb_retry_does_not_append_a_created_page_to_itself(bundle: Path):
    """A rejected sibling keeps the article for a retry, and the retry re-applies
    the change that CREATED a page. append_fragment demoted the fragment's
    headings before asking "already on the page?", so a page with sections never
    matched itself and got its own body again under `## Update (…)`."""
    _kb_article(bundle, "widgets.md", b"Widgets are small parts.\n")
    resp = bundle / "kb_retry.json"
    resp.write_text(json.dumps([
        {"path": "kb/concepts/Widget.md", "action": "create",
         "content": "# Widget\n\nA small part.\n\n## Usage\n\nBolt it on. See [[index]].\n"},
        {"path": "projects/elsewhere/leak.md", "action": "create",
         "content": "# Leak\n\nNot the curator's namespace.\n"}]), encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-kb.py"
    for _ in range(2):
        _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    page = (bundle / "wiki" / "kb" / "concepts" / "Widget.md").read_text(encoding="utf-8")
    assert "## Update" not in page and page.count("Bolt it on.") == 1, page


def test_compile_kb_keeps_a_refused_change_readable(bundle: Path):
    """The quarantined copy of a change aimed outside kb/ is for a person to read.
    json.dumps escaped every non-Latin letter, so a Cyrillic article's payload
    was a wall of \\uXXXX in cron/logs/rejected/."""
    _kb_article(bundle, "gears.md", "Шестерни сцепляются друг с другом.\n".encode("utf-8"))
    resp = bundle / "kb_outside.json"
    resp.write_text(json.dumps([{"path": "projects/elsewhere/gears.md", "action": "create",
                                 "content": "# Шестерни\n\nНе пространство имён kb.\n"}]),
                    encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-kb.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode != 0, f"a refused change did not fail the run:\n{r.stdout}\n{r.stderr}"
    kept = list((bundle / "cron" / "logs" / "rejected").glob("*_path-outside-kb.txt"))
    assert len(kept) == 1, sorted(p.name for p in kept)
    body = kept[0].read_bytes().decode("utf-8")   # strict: the file is UTF-8
    assert "# Шестерни" in body and "Не пространство имён kb." in body, body
    assert "\\u04" not in body, body


def test_compile_kb_survives_a_source_that_is_not_utf8(bundle: Path):
    """One ANSI-encoded article returned a bare None into a two-value unpack:
    a TypeError, no ledger record, and every other article left unprocessed."""
    _kb_article(bundle, "ansi.md", b"caf\xe9 au lait\n")     # Latin-1, not UTF-8
    _kb_article(bundle, "fine.md", b"A perfectly ordinary article.\n")
    resp = bundle / "kb_empty.json"
    resp.write_text("[]", encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-kb.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert "Traceback" not in r.stderr, f"one bad article crashed the run:\n{r.stderr}"
    assert r.returncode != 0, "the unreadable article must still fail the run"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    assert state["compile_kb"]["processed"] == ["articles/fine.md"]
    ledger = "".join(p.read_text(encoding="utf-8")
                     for p in Path(os.environ["CLAUDE_BUNDLE_RUNS_DIR"]).glob("runs-*.jsonl"))
    assert "ClaudeWikiCompileKB" in ledger, "the crashed run left no ledger record"


def test_compile_kb_a_source_gone_since_the_listing_is_not_a_failure(bundle: Path,
                                                                     monkeypatch):
    """The KB writer may still be moving files: a source gone between the
    listing and the read failed the run, and the monitor paged for a state
    that clears itself."""
    _kb_article(bundle, "fine.md", b"A perfectly ordinary article.\n")
    moved = _kb_article(bundle, "moved.md", b"Moved away by the writer.\n")
    resp = bundle / "kb_empty.json"
    resp.write_text("[]", encoding="utf-8")
    for key in ("DEEPSEEK_KEY", "OPENCODE_GO_API_KEY", "OPENCODE_GO_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WIKI_LLM_PROVIDER", "mock")
    monkeypatch.setenv("WIKI_LLM_MOCK_RESPONSE", str(resp))
    monkeypatch.setenv("WIKI_LLM_PACE_SECONDS", "0")
    kb = _load_wiki_script(bundle, monkeypatch, "compile_kb_gone", "wiki-compile-kb.py")
    listed = kb.find_new_files

    def list_then_move(processed):
        files = listed(processed)
        moved.unlink()
        return files

    monkeypatch.setattr(kb, "find_new_files", list_then_move)
    assert kb.main([]) == 0
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    assert state["compile_kb"]["processed"] == ["articles/fine.md"]


def test_compile_kb_a_page_that_cannot_be_written_does_not_end_the_run(bundle: Path,
                                                                      monkeypatch):
    """A full disk or a page a sync client holds raised out of the loop: the rest
    of the batch went unprocessed and the run left no ledger record."""
    _kb_article(bundle, "a_locked.md", b"Its page cannot be written.\n")
    _kb_article(bundle, "b_fine.md", b"A perfectly ordinary article.\n")
    resp = bundle / "kb_page.json"
    resp.write_text(json.dumps([{"path": "kb/concepts/Gear.md", "action": "create",
                                 "content": "# Gear\n\nA toothed wheel.\n"}]),
                    encoding="utf-8")
    for key in ("DEEPSEEK_KEY", "OPENCODE_GO_API_KEY", "OPENCODE_GO_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WIKI_LLM_PROVIDER", "mock")
    monkeypatch.setenv("WIKI_LLM_MOCK_RESPONSE", str(resp))
    monkeypatch.setenv("WIKI_LLM_PACE_SECONDS", "0")
    kb = _load_wiki_script(bundle, monkeypatch, "compile_kb_write_fails", "wiki-compile-kb.py")
    real_write, calls = kb.write_page, []

    def locked_once(*a, **kw):
        calls.append(a[0])
        if len(calls) == 1:
            raise PermissionError("held by a sync client")
        return real_write(*a, **kw)

    monkeypatch.setattr(kb, "write_page", locked_once)
    assert kb.main([]) != 0, "a page that was not written must fail the run"
    assert len(calls) == 2, "the article after the failed write was never compiled"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    assert state["compile_kb"]["processed"] == ["articles/b_fine.md"]


def test_compile_kb_continues_when_the_wiki_log_is_unwritable(bundle: Path, monkeypatch, capsys):
    _kb_article(bundle, "first.md", b"First article.\n")
    _kb_article(bundle, "second.md", b"Second article.\n")
    kb = _load_wiki_script(bundle, monkeypatch, "compile_kb_log_fails", "wiki-compile-kb.py")
    unusable_log = bundle / "wiki" / "log-directory"
    unusable_log.mkdir()
    monkeypatch.setattr(kb, "LOG_MD", unusable_log)
    monkeypatch.setattr(kb, "compile_article", lambda *_: ([], None))

    assert kb.main([]) == 0
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    assert state["compile_kb"]["processed"] == ["articles/first.md", "articles/second.md"]
    errors = capsys.readouterr().err
    assert "wiki log not written for articles/first.md" in errors
    assert "wiki log not written for articles/second.md" in errors


def test_replay_is_scoped_to_its_project_and_previews_without_changes(bundle: Path):
    """`--replay DATE#demo --dry-run` cleared markers and retry counters, then
    printed "no state changes"; and `DATE#demo` also cleared `DATE#demo-app`."""
    (bundle / "wiki" / "daily" / "2026-01-01.md").unlink()   # nothing to recompile
    state_path = bundle / "wiki" / ".processed.json"
    state_path.write_text(json.dumps({"compile_sessions": {
        "compiled_dailies": ["2020-01-02@aaaaaaaaaaaa", "2020-01-03@bbbbbbbbbbbb"],
        "compiled_pairs": ["2020-01-02#demo@111111111111",
                           "2020-01-02#demo-app@222222222222",
                           "2020-01-03#demo@333333333333"],
        "quarantined": ["2020-01-02#demo@111111111111"],
        "attempts": {"2020-01-02#demo-app@222222222222": 2}}}, indent=2),
        encoding="utf-8")
    before = state_path.read_text(encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"

    r = _run(script, {}, cwd=bundle, args=["--replay", "2020-01-02#demo", "--dry-run"])
    assert r.returncode == 0, f"dry-run replay failed:\n{r.stdout}\n{r.stderr}"
    assert state_path.read_text(encoding="utf-8") == before, "a dry run changed the state"

    r = _run(script, {}, cwd=bundle, args=["--replay", "2020-01-02#demo"])
    assert r.returncode == 0, f"replay failed:\n{r.stdout}\n{r.stderr}"
    after = json.loads(state_path.read_text(encoding="utf-8"))["compile_sessions"]
    assert "2020-01-02#demo@111111111111" not in after["compiled_pairs"]
    assert "2020-01-02#demo@111111111111" not in after["quarantined"]
    assert "2020-01-02#demo-app@222222222222" in after["compiled_pairs"], \
        "replaying `demo` cleared `demo-app` too"
    assert after["attempts"] == {"2020-01-02#demo-app@222222222222": 2}
    assert "2020-01-03#demo@333333333333" in after["compiled_pairs"]


def test_compile_kb_records_the_directory_it_read(bundle: Path):
    """Provenance said `kb_news/…` for every page, whatever directory was read."""
    _kb_article(bundle, "gears.md", b"Gears mesh with other gears.\n")
    resp = bundle / "kb_gear.json"
    resp.write_text(json.dumps([{"path": "kb/concepts/Gear.md", "action": "create",
                                 "content": "# Gear\n\nA toothed wheel. [[index]]\n"}]),
                    encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-kb.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"compile-kb failed:\n{r.stdout}\n{r.stderr}"
    page = (bundle / "wiki" / "kb" / "concepts" / "Gear.md").read_text(encoding="utf-8")
    assert "kb_sources/articles/gears.md" in page and "kb_news" not in page, page


def test_compile_kb_does_not_count_a_change_already_on_the_page(bundle: Path):
    """A `skipped` change — its fragment already on the page — writes nothing, yet
    it was counted into useful_items, and a night of pure replays went into the
    ledger as useful work."""
    page = bundle / "wiki" / "kb" / "concepts" / "Gear.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# Gear\n\nA toothed wheel. See [[index]].\n", encoding="utf-8")
    _kb_article(bundle, "gears.md", b"Gears are toothed wheels.\n")
    resp = bundle / "kb_gear_replay.json"
    resp.write_text(json.dumps([{"path": "kb/concepts/Gear.md", "action": "append",
                                 "content": "A toothed wheel. See [[index]].\n"}]),
                    encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-kb.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)

    assert r.returncode == 0, f"compile-kb failed:\n{r.stdout}\n{r.stderr}"
    assert "1 already on the page" in r.stdout, r.stdout
    assert _ledger_rows("ClaudeWikiCompileKB")[-1]["useful_items"] == 0


def test_compile_kb_renames_the_old_kb_news_entry_instead_of_adding_one(bundle: Path,
                                                                        monkeypatch):
    """Pages compiled before provenance named the real directory say `kb_news/…`.

    Recording the same article again added a second entry for one source under
    the real directory's name.
    """
    page = bundle / "wiki" / "kb" / "concepts" / "Gear.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("---\nsources:\n  - path: kb_news/articles/gears.md\n"
                    "    processed: 2026-01-01T00:00:00\n---\n"
                    "# Gear\n\nA toothed wheel. See [[index]].\n", encoding="utf-8")
    _kb_article(bundle, "gears.md", b"Gears mesh; the ratio sets the speed.\n")
    resp = bundle / "kb_gear_update.json"
    resp.write_text(json.dumps([{"path": "kb/concepts/Gear.md", "action": "append",
                                 "content": "The gear ratio sets the output speed.\n"}]),
                    encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-kb.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"compile-kb failed:\n{r.stdout}\n{r.stderr}"

    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_provenance", "wiki-compile-sessions.py")
    sources = wcs.read_page(page)[0]["sources"]
    assert [s["path"] for s in sources] == ["kb_sources/articles/gears.md"], sources


def test_add_source_to_frontmatter_folds_aliases_and_duplicates(bundle: Path, monkeypatch):
    u = _load_utils(bundle, "utils_aliases")
    fm = {"sources": [{"path": "kb_news/articles/a.md", "processed": "2026-01-01T00:00:00"},
                      {"path": "daily/2026-01-02.md", "processed": "2026-01-02T00:00:00"},
                      {"path": "kb_sources/articles/a.md", "processed": "2026-01-03T00:00:00"}]}
    out = u.add_source_to_frontmatter(fm, "kb_sources/articles/a.md",
                                      aliases=("kb_news/articles/a.md",))
    assert [s["path"] for s in out["sources"]] == ["kb_sources/articles/a.md",
                                                   "daily/2026-01-02.md"]
    # Without aliases nothing else changes: an unrelated source gets its own entry.
    out = u.add_source_to_frontmatter(out, "daily/2026-01-04.md")
    assert [s["path"] for s in out["sources"]][-1] == "daily/2026-01-04.md"
    assert len(out["sources"]) == 3


# A date safely in the past on any machine, so nothing here depends on the
# clock (the bundle's own test policy, rule 3): flush clamps a session date to
# today, and a fixture dated "tomorrow" would be green some days and red others.
SESSION_DAY = "2020-05-04"


def _seed_session_jsonl(path: Path, count: int, day: str, marker: str = "m",
                        append: bool = False) -> None:
    """A session transcript whose messages carry `day` as their timestamp."""
    filler = "x" * 600
    lines = []
    for i in range(count):
        for role in ("user", "assistant"):
            lines.append(json.dumps({
                "type": role, "timestamp": f"{day}T21:10:0{i % 10}.000Z",
                "message": {"role": role,
                            "content": f"{marker} {role} {i} {filler}"}}))
    body = "\n".join(lines) + "\n"
    with open(path, "a" if append else "w", encoding="utf-8") as f:
        f.write(body)


def test_flush_dates_the_daily_by_session_not_by_run(bundle: Path, tmp_path: Path):
    """A session belongs in the daily of the day it HAPPENED.

    Everything used to be written to the daily of the day the run happened, so
    the 02:30 flush filed last night's evening session under this morning's
    date, compile stamped its incidents "the morning after", and a backlog sweep
    piled a month of sessions into one daily log.
    """
    home = tmp_path / "home_dated"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-dated"
    proj_dir.mkdir(parents=True)
    _seed_session_jsonl(proj_dir / "s.jsonl", 12, SESSION_DAY)

    resp = bundle / "dated_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-flush-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp),
              "USERPROFILE": str(home), "HOME": str(home)}, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"

    daily = bundle / "wiki" / "daily" / f"{SESSION_DAY}.md"
    assert daily.is_file(), f"no daily for the session's own day:\n{r.stdout}"
    assert "## dated" in daily.read_text(encoding="utf-8")
    stray = [p.name for p in (bundle / "wiki" / "daily").glob("????-??-??.md")
             if p.name != f"{SESSION_DAY}.md"
             and "## dated" in p.read_text(encoding="utf-8")]
    assert not stray, f"the session was also filed under the run date: {stray}"


def test_flush_appends_to_a_daily_without_touching_what_is_there(bundle: Path,
                                                                 tmp_path: Path):
    """An append must leave every existing section byte for byte.

    compile pins a marker to each section's text. write_daily rstrip()ed the
    file before appending, which trimmed the LAST section's trailing blank lines
    — a new fingerprint, so that already-compiled section was billed again.
    """
    home = tmp_path / "home_append"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-dated"
    proj_dir.mkdir(parents=True)
    _seed_session_jsonl(proj_dir / "s.jsonl", 12, SESSION_DAY)
    daily = bundle / "wiki" / "daily" / f"{SESSION_DAY}.md"
    before = f"# {SESSION_DAY}\n\n## other\nCompiled last night.\n\n\n"
    daily.write_text(before, encoding="utf-8", newline="\n")

    resp = bundle / "append_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-flush-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp),
              "USERPROFILE": str(home), "HOME": str(home)}, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    after = daily.read_bytes().decode("utf-8")
    assert after.startswith(before), "the append rewrote the sections already there"
    assert "## dated" in after[len(before):]


def test_flush_resends_only_the_tail_of_a_grown_session(bundle: Path, tmp_path: Path):
    """A session that grew must cost only its DELTA.

    The state key used to be the file's SIZE, which made a still-open session
    look new: the whole transcript was re-read and re-sent every night — the
    same conversation billed twice and appended to a second daily. The key is
    now the offset the read stopped at.
    """
    home = tmp_path / "home_delta"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-grown"
    proj_dir.mkdir(parents=True)
    jf = proj_dir / "s.jsonl"
    _seed_session_jsonl(jf, 12, SESSION_DAY)

    resp = bundle / "delta_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp),
           "USERPROFILE": str(home), "HOME": str(home)}
    flush = bundle / "cron" / "wiki" / "wiki-flush-sessions.py"

    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    processed = state.get("flush", {}).get("processed_jsonls", [])
    assert f"grown/s.jsonl@{jf.stat().st_size}" in processed, \
        f"the read offset was not recorded: {processed}"

    # The session continues: two more exchanges, ~2.5 KB, on the next day.
    _seed_session_jsonl(jf, 2, "2020-05-05", marker="tail", append=True)

    import os
    env2 = os.environ.copy()
    env2.update(env)
    env2["WIKI_LLM_PROVIDER"] = "mock"
    r2 = subprocess.run(
        [sys.executable, str(flush), "--dry-run"], cwd=str(bundle), env=env2,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120)
    assert r2.returncode == 0, f"flush --dry-run failed:\n{r2.stdout}\n{r2.stderr}"
    sizes = [int(m) for m in re.findall(r"LLM call\(s\), (\d+) chars", r2.stdout)]
    assert sizes, f"dry run reported no payload for the grown session:\n{r2.stdout}"
    assert max(sizes) < jf.stat().st_size // 2, (
        f"the whole transcript was re-collected ({max(sizes)} chars of a "
        f"{jf.stat().st_size}-byte file):\n{r2.stdout}")


def test_a_truncated_transcript_is_read_from_its_own_offset_afterwards(bundle: Path,
                                                                       tmp_path: Path):
    """One offset key per JSONL — the stale one goes when the new one is written.

    A file used to gain a key a night and resume_offset took the MAX. After a
    transcript was truncated or replaced, the higher offset of its earlier
    incarnation won every night: the file was read whole again, and again, until
    it outgrew the stale number (and was skipped outright at exactly that size).
    """
    home = tmp_path / "home_trunc"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-trunc"
    proj_dir.mkdir(parents=True)
    jf = proj_dir / "s.jsonl"
    _seed_session_jsonl(jf, 12, SESSION_DAY)
    size = jf.stat().st_size
    # The file's earlier, longer incarnation was read further than it now is.
    (bundle / "wiki" / ".processed.json").write_text(json.dumps(
        {"flush": {"processed_jsonls": [f"trunc/s.jsonl@{size + 5000}"]}}), encoding="utf-8")

    resp = bundle / "trunc_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp), "USERPROFILE": str(home), "HOME": str(home)}
    flush = bundle / "cron" / "wiki" / "wiki-flush-sessions.py"
    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    keys = [k for k in state["flush"]["processed_jsonls"] if k.startswith("trunc/s.jsonl@")]
    assert keys == [f"trunc/s.jsonl@{size}"], f"the stale offset survived: {keys}"

    # It grows by a couple of exchanges: only those are sent, not the whole file.
    _seed_session_jsonl(jf, 2, SESSION_DAY, marker="tail", append=True)
    import os
    env2 = os.environ.copy()
    env2.update(env)
    env2["WIKI_LLM_PROVIDER"] = "mock"
    r2 = subprocess.run([sys.executable, str(flush), "--dry-run"], cwd=str(bundle), env=env2,
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        timeout=120)
    sizes = [int(m) for m in re.findall(r"LLM call\(s\), (\d+) chars", r2.stdout)]
    assert sizes and max(sizes) < size // 2, \
        f"the grown file was re-read whole:\n{r2.stdout}"


def test_flush_honours_offsets_recorded_under_a_projects_old_name(bundle: Path,
                                                                 tmp_path: Path):
    """A directory named `…-project` was recorded under `main` until its name was
    fixed. Its transcripts must not be read from byte 0 and sent again because
    the key now reads `project/…`: the old key is honoured, and replaced by the
    new one the next time the file is recorded."""
    home = tmp_path / "home_rename"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-work-my-project"
    proj_dir.mkdir(parents=True)
    jf = proj_dir / "s.jsonl"
    _seed_session_jsonl(jf, 12, SESSION_DAY)
    size = jf.stat().st_size
    (bundle / "wiki" / ".processed.json").write_text(json.dumps(
        {"flush": {"processed_jsonls": [f"main/s.jsonl@{size}"]}}), encoding="utf-8")
    resp = bundle / "rename_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp), "USERPROFILE": str(home), "HOME": str(home)}
    flush = bundle / "cron" / "wiki" / "wiki-flush-sessions.py"

    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0 and "Nothing to process" in r.stdout, \
        f"a transcript recorded under the old name was sent again:\n{r.stdout}"

    _seed_session_jsonl(jf, 2, SESSION_DAY, marker="tail", append=True)
    r = _run(flush, env, cwd=bundle, args=["--dry-run"])
    sizes = [int(m) for m in re.findall(r"LLM call\(s\), (\d+) chars", r.stdout)]
    assert sizes and max(sizes) < size // 2, f"the grown file was read whole:\n{r.stdout}"
    assert "project: 1 chunk(s)" in r.stdout, f"not under its own name:\n{r.stdout}"

    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    keys = json.loads((bundle / "wiki" / ".processed.json").read_text(
        encoding="utf-8"))["flush"]["processed_jsonls"]
    assert keys == [f"project/s.jsonl@{jf.stat().st_size}"], keys


def test_flush_does_not_send_a_feedback_file_twice(bundle: Path, tmp_path: Path):
    """The 48-hour window let the same text out on two nights running.

    A feedback file edited at 10:00 is "fresh" at 02:30 the next night and the
    night after, so it was sent — and written into a daily — twice. What was
    sent is recorded now; an edit is new text and goes out again.
    """
    home = tmp_path / "home_feedback"
    mem = home / ".claude" / "projects" / "C--Users-test-projects-rules" / "memory"
    mem.mkdir(parents=True)
    fb = mem / "feedback_testing.md"
    fb.write_text("Always run the fast suite before committing.\n", encoding="utf-8")
    resp = bundle / "feedback_response.md"
    resp.write_text("- A durable rule. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp), "USERPROFILE": str(home), "HOME": str(home)}
    flush = bundle / "cron" / "wiki" / "wiki-flush-sessions.py"

    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0 and "Source B (feedback): 1 files" in r.stdout, r.stdout
    r = _run(flush, env, cwd=bundle)
    assert "Source B (feedback): 0 files" in r.stdout and "Nothing to process" in r.stdout, \
        f"the same feedback file was sent a second night:\n{r.stdout}"

    fb.write_text("Always run the fast suite and the guards before committing.\n",
                  encoding="utf-8")
    r = _run(flush, env, cwd=bundle)
    assert "Source B (feedback): 1 files" in r.stdout, f"an edited file was not sent:\n{r.stdout}"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    markers = [m for m in state["flush"]["processed_sources"] if "feedback_testing.md" in m]
    assert len(markers) == 1, f"the edit left the old marker behind: {markers}"


def test_compile_honours_skip_projects(bundle: Path):
    """The privacy policy is unified across the pipeline — compile included.

    flush gates every SOURCE, but a project added to skip_projects AFTER its
    daily was written still had that section sent to the provider, and a
    wiki/projects/<it>/ folder created for it. A daily already on disk is not
    consent.
    """
    pytest.importorskip("yaml")
    (bundle / "bundle.local.yaml").write_text(
        "skip_projects:\n  - myproject\n", encoding="utf-8")
    resp = bundle / "denied_response.json"
    resp.write_text(json.dumps(
        [{"path": "projects/myproject/leak.md", "action": "create",
          "content": "# Leak\n\nThis must never be written. [[index]]\n"}]),
        encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"compile-sessions failed:\n{r.stdout}\n{r.stderr}"
    assert "denied by policy" in r.stdout, \
        f"the denied section was not reported:\n{r.stdout}"
    assert not (bundle / "wiki" / "projects" / "myproject").exists(), \
        "a denied project got a wiki namespace"
    state = bundle / "wiki" / ".processed.json"
    if state.exists():
        compile_state = json.loads(state.read_text(encoding="utf-8")).get("compile_sessions", {})
        assert not compile_state.get("compiled_dailies")
        assert not compile_state.get("compiled_pairs")


@pytest.mark.integration  # Four compiler processes across a policy change take >1 s on Windows.
def test_a_held_back_section_is_compiled_once_the_policy_allows_it(bundle: Path):
    """A denied section was left unmarked, but its daily was marked compiled all
    the same, so no later run opened that daily again: relaxing the policy
    compiled nothing, and a bundle.local.yaml that failed to parse for a night —
    which denies every project — finalized each daily with none of it sent."""
    pytest.importorskip("yaml")
    compile_sessions = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    project_dir = bundle / "wiki" / "projects" / "myproject"
    with open(bundle / "wiki" / "daily" / "2026-01-01.md", "a", encoding="utf-8") as daily:
        daily.write("\n## alpha\nMoved the alpha exporter to the new queue; retries now back off.\n")
    nothing = bundle / "empty_response.json"
    nothing.write_text("[]", encoding="utf-8")
    manifest = bundle / "bundle.local.yaml"
    manifest.write_text("skip_projects:\n  - myproject\n", encoding="utf-8")

    r = _run(compile_sessions, {"WIKI_LLM_MOCK_RESPONSE": str(nothing)}, cwd=bundle)
    assert r.returncode == 0 and "[alpha] → 0 changes" in r.stdout, f"{r.stdout}\n{r.stderr}"
    assert not project_dir.exists(), "a held-back section was sent"
    # The next night has nothing it may send: idle, with alpha not sent again.
    r = _run(compile_sessions, {"WIKI_LLM_MOCK_RESPONSE": str(nothing)}, cwd=bundle)
    assert r.returncode == 0 and "Nothing to compile" in r.stdout, r.stdout
    assert "Held back, denied by policy" in r.stdout and "myproject" in r.stdout, r.stdout

    manifest.unlink()
    page = bundle / "page_response.json"
    page.write_text(json.dumps(
        [{"path": "projects/myproject/boundary-check.md", "action": "create",
          "content": "# Boundary check\n\nOff by one, fixed and verified. [[index]]\n"}]),
        encoding="utf-8")
    r = _run(compile_sessions, {"WIKI_LLM_MOCK_RESPONSE": str(page)}, cwd=bundle)
    assert r.returncode == 0, f"{r.stdout}\n{r.stderr}"
    assert (project_dir / "boundary-check.md").is_file(), \
        f"the section was not compiled once the policy allowed it:\n{r.stdout}"
    assert "[alpha] existing pages" not in r.stdout, "alpha's compiled section was sent again"
    r = _run(compile_sessions, {"WIKI_LLM_MOCK_RESPONSE": str(page)}, cwd=bundle)
    assert "Nothing to compile" in r.stdout, f"the daily was not finished after that:\n{r.stdout}"


def test_flush_dedup(bundle: Path, tmp_path: Path):
    """flush turns a JSONL session into a daily log and records it processed;
    a second run must NOT reprocess it (dedup via .processed.json)."""
    wiki = bundle / "wiki"
    # Sandbox HOME/USERPROFILE so utils.PROJECTS_BASE (Path.home()/.claude/
    # projects) resolves into tmp, where we seed one session fixture.
    home = tmp_path / "home"
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-myproj"
    proj_dir.mkdir(parents=True)

    # >3 user messages and >10 KB (flush's size floor); not a subagent session.
    filler = "x" * 600
    lines = []
    for i in range(12):
        lines.append(json.dumps({"type": "user",
            "message": {"role": "user", "content": f"user message {i} {filler}"}}))
        lines.append(json.dumps({"type": "assistant",
            "message": {"role": "assistant", "content": f"assistant reply {i} {filler}"}}))
    (proj_dir / "sess1.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # flush appends the LLM text verbatim under a `## project` heading.
    resp = bundle / "flush_response.md"
    resp.write_text("- A durable fact about the widget parser. [[index]]\n",
                    encoding="utf-8")

    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp),
           "USERPROFILE": str(home), "HOME": str(home)}
    flush = bundle / "cron" / "wiki" / "wiki-flush-sessions.py"

    r = _run(flush, env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    dailies = list((wiki / "daily").glob("????-??-??.md"))
    assert dailies, f"no daily log produced:\n{r.stdout}"
    state = json.loads((wiki / ".processed.json").read_text(encoding="utf-8"))
    processed = state.get("flush", {}).get("processed_jsonls", [])
    assert any("sess1.jsonl" in k for k in processed), \
        f"session not recorded processed: {processed}"

    before = {p.name: p.read_text(encoding="utf-8")
              for p in (wiki / "daily").glob("????-??-??.md")}

    # Second run: the session is already processed → nothing to reprocess.
    r2 = _run(flush, env, cwd=bundle)
    assert r2.returncode == 0, f"flush rerun failed:\n{r2.stdout}\n{r2.stderr}"
    assert "Nothing to process" in r2.stdout, \
        f"expected dedup skip on rerun:\n{r2.stdout}"
    after = {p.name: p.read_text(encoding="utf-8")
             for p in (wiki / "daily").glob("????-??-??.md")}
    assert after == before, "rerun changed the daily logs (duplicate processing)"


def test_flush_respects_allowlist(bundle: Path, tmp_path: Path):
    """allow_projects in bundle.local.yaml makes flush read ONLY the listed
    projects — an off-list project's sessions are never collected/processed
    (unified privacy policy)."""
    wiki = bundle / "wiki"
    # Manifest lives at BUNDLE_ROOT (= the copied bundle tree); utils loads it
    # at import, and each _run() is a fresh process, so it takes effect.
    (bundle / "bundle.local.yaml").write_text(
        "allow_projects:\n  - keepme\n", encoding="utf-8")

    home = tmp_path / "home_allow"
    projects = home / ".claude" / "projects"
    filler = "x" * 600

    def seed(dirname: str):
        d = projects / dirname
        d.mkdir(parents=True)
        lines = []
        for i in range(12):
            lines.append(json.dumps({"type": "user",
                "message": {"role": "user", "content": f"msg {i} {filler}"}}))
            lines.append(json.dumps({"type": "assistant",
                "message": {"role": "assistant", "content": f"reply {i} {filler}"}}))
        (d / "s.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    seed("C--Users-test-projects-keepme")   # on the allowlist
    seed("C--Users-test-projects-secret")   # off the allowlist → must be skipped

    resp = bundle / "allow_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp),
           "USERPROFILE": str(home), "HOME": str(home)}

    r = _run(bundle / "cron" / "wiki" / "wiki-flush-sessions.py", env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    state = json.loads((wiki / ".processed.json").read_text(encoding="utf-8"))
    processed = state.get("flush", {}).get("processed_jsonls", [])
    assert any(k.startswith("keepme/") for k in processed), \
        f"allowed project not processed: {processed}"
    assert not any(k.startswith("secret/") for k in processed), \
        f"off-list project leaked past the allowlist: {processed}"


@pytest.mark.integration  # The full multi-process pipeline exceeded one second on Windows.
def test_wiki_pipeline_runs_phases_in_order(bundle: Path, tmp_path: Path):
    """wiki-pipeline.py runs flush -> compile -> index in one process, in that
    order, and exits 0 (F6 orchestrator)."""
    home = tmp_path / "home_pipe"
    (home / ".claude" / "projects").mkdir(parents=True)  # empty → flush no-ops
    resp = bundle / "pipe_compile.json"
    resp.write_text(json.dumps(
        [{"path": "projects/myproject/note.md", "action": "create",
          "content": "# Note\n\nA durable fact. Back to [[index]].\n"}]),
        encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-pipeline.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp),
              "USERPROFILE": str(home), "HOME": str(home)}, cwd=bundle)
    assert r.returncode == 0, f"pipeline failed:\n{r.stdout}\n{r.stderr}"
    order = [r.stdout.find(f"[{p}]") for p in ("flush", "compile", "index")]
    assert all(i != -1 for i in order), f"a phase did not run:\n{r.stdout}"
    assert order == sorted(order), f"phases ran out of order:\n{r.stdout}"
    assert "all phases OK" in r.stdout


@pytest.mark.integration  # All three child phases together take >1 s on Windows.
def test_the_last_preview_night_announces_what_the_first_real_one_sends(bundle: Path,
                                                                       monkeypatch):
    """A dated dry_run_until window ends by itself, so the first night that ships
    transcripts off-box was one nobody chose and nothing announced. On the last
    preview night the pipeline now sends one line: projects, size, provider."""
    home = Path(os.environ["HOME"])
    proj_dir = home / ".claude" / "projects" / "C--Users-test-projects-dated"
    proj_dir.mkdir(parents=True)
    _seed_session_jsonl(proj_dir / "s.jsonl", 12, SESSION_DAY)
    monkeypatch.setenv("WIKI_LLM_PROVIDER", "mock")
    monkeypatch.setattr(sys, "argv", ["wiki-pipeline.py", "--dry-run"])
    pipe = _load_wiki_script(bundle, monkeypatch, "pipeline_notice", "wiki-pipeline.py")
    sent: list[str] = []
    monkeypatch.setattr(pipe, "send_telegram", sent.append)
    monkeypatch.setattr(pipe, "dry_run_last_night", lambda: True)

    assert pipe.main() == 0
    assert len(sent) == 1, f"expected one notice, got {sent}"
    notice = sent[0]
    assert "LAST preview night" in notice and "dated" in notice, notice
    assert "Provider: mock" in notice and "WIKI_ALLOW_OFFBOX=1" in notice, notice
    chars = int(re.search(r"flush would have sent (\d+) chars", notice).group(1))
    assert chars > 5000, f"the notice did not carry the preview's size: {notice}"


def test_a_mistyped_brake_flag_runs_nothing(bundle: Path, monkeypatch, capsys):
    """`--dry_run` was ignored, and the real night ran — sessions sent to the
    provider — for someone who meant to preview it."""
    monkeypatch.setattr(sys, "argv", ["wiki-pipeline.py", "--dry_run"])
    pipe = _load_wiki_script(bundle, monkeypatch, "pipeline_argv", "wiki-pipeline.py")
    monkeypatch.setattr(pipe.subprocess, "Popen",
                        lambda *a, **k: pytest.fail("a phase was started"))
    assert pipe.main() == 2
    assert "unknown argument(s): --dry_run" in capsys.readouterr().err


def test_the_preview_notice_reads_each_phase_once(bundle: Path, monkeypatch):
    """Every preview night logs the line; only the last one says LAST."""
    pipe = _load_wiki_script(bundle, monkeypatch, "pipeline_summary", "wiki-pipeline.py")
    pipe.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    pipe.LOG_FILE.write_text(
        "noise\n[02:30:00] DRY-RUN-SUMMARY {\"phase\": \"flush\", \"calls\": 2, "
        "\"chars\": 4000, \"projects\": [\"alpha\"]}\n", encoding="utf-8")
    start = pipe.LOG_FILE.stat().st_size
    with open(pipe.LOG_FILE, "a", encoding="utf-8") as f:
        f.write("[02:31:00] DRY-RUN-SUMMARY {\"phase\": \"compile\", \"chars\": 800, "
                "\"projects\": [\"beta\"]}\nDRY-RUN-SUMMARY not json\n")
    assert [s["phase"] for s in pipe.read_summaries(0)] == ["flush", "compile"]
    assert [s["phase"] for s in pipe.read_summaries(start)] == ["compile"]
    notice = pipe.preview_notice(pipe.read_summaries(0), last_night=False)
    assert "LAST" not in notice
    assert "4000 chars" in notice and "2 call(s)" in notice and "800 chars" in notice
    assert "alpha, beta" in notice
    last = pipe.preview_notice(pipe.read_summaries(0), last_night=True)
    assert "LAST preview night" in last and "4000 chars" in last and "alpha, beta" in last
    assert "Provider:" in last and "WIKI_ALLOW_OFFBOX=" in last


def test_gen_scheduler_skips_windows_only_task(tmp_path: Path):
    """gen-scheduler must not emit a POSIX unit for a `platform: windows` task
    (ClaudeTaskMonitor) — guards against a Windows-only task leaking into
    systemd/launchd units."""
    yaml = pytest.importorskip("yaml")  # gen-scheduler requires PyYAML

    # Read the registry FIRST and assert the fixture this test needs actually
    # exists. Without it the test was vacuous: delete every `platform: windows`
    # task and it still passes, green and checking nothing.
    reg = yaml.safe_load((ROOT / "home-claude" / "cron" / "registry.yaml")
                         .read_text(encoding="utf-8"))
    windows_only = [t["name"] for t in reg["tasks"]
                    if str(t.get("platform", "")).lower() == "windows"]
    assert windows_only, ("registry.yaml has no `platform: windows` task, so this "
                          "test can no longer prove anything — point it at one")

    out_dir = tmp_path / "units"
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gen-scheduler.py"),
         "--target", "both", "--out-dir", str(out_dir)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60,
    )
    assert r.returncode == 0, f"gen-scheduler failed:\n{r.stdout}\n{r.stderr}"
    emitted = [p.name for p in out_dir.rglob("*") if p.is_file()]
    assert emitted, f"gen-scheduler wrote no unit files:\n{r.stdout}"
    leaked = [n for n in emitted for w in windows_only if w in n]
    assert not leaked, f"platform: windows task leaked into POSIX units: {leaked}"


def test_compile_empty_response_is_a_noop(bundle: Path):
    """A valid-but-empty LLM answer ('[]') means "nothing worth extracting".

    It must no-op cleanly: exit 0, write no page, and leave an existing page
    untouched. An empty array is indistinguishable from a parse give-up
    (parse_llm_json returns [] on failure), so the danger is treating "no
    changes" as "wipe what's there".
    """
    wiki = bundle / "wiki"
    keep = wiki / "projects" / "myproject" / "keeper.md"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text("# Keeper\n\nPre-existing content.\n", encoding="utf-8")
    before = keep.read_text(encoding="utf-8")

    resp = bundle / "empty_response.json"
    resp.write_text("[]", encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"empty [] should be a clean no-op:\n{r.stdout}\n{r.stderr}"
    assert keep.read_text(encoding="utf-8") == before, "empty response destroyed an existing page"
    assert not list((bundle / "cron" / "logs" / "rejected").glob("*")), \
        "empty [] was quarantined as if it were a failure"


def test_compile_rejects_wrong_schema(bundle: Path):
    """Entries that parse as JSON but don't match the {path, content} contract
    must be rejected and quarantined, not written as empty/garbage pages, and
    the pair must not be finalized (exit != 0 so the retry redoes it)."""
    resp = bundle / "schema_response.json"
    resp.write_text(json.dumps([
        {"path": "projects/myproject/no-content.md", "action": "create"},  # content missing
        {"content": "orphaned content with no path"},                      # path missing
        ["not", "an", "object"],                                           # not a dict
    ]), encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode != 0, \
        f"a schema-violating payload must be a hard failure:\n{r.stdout}\n{r.stderr}"
    assert not (bundle / "wiki" / "projects" / "myproject" / "no-content.md").exists(), \
        "wrote a page for an entry that carried no content"
    assert list((bundle / "cron" / "logs" / "rejected").glob("*")), \
        f"schema-violating payload was dropped without quarantine:\n{r.stdout}"


def test_flush_merges_colliding_slugs(bundle: Path, tmp_path: Path):
    """Two project dirs can resolve to ONE slug (dir_to_project's trailing-
    segment fallback). Both sessions must be processed and merged — the second
    dir must not silently displace the first, and neither may be skipped."""
    home = tmp_path / "home_collide"
    projects = home / ".claude" / "projects"
    filler = "x" * 600

    def seed(dirname: str, marker: str):
        d = projects / dirname
        d.mkdir(parents=True)
        lines = []
        for i in range(12):
            lines.append(json.dumps({"type": "user",
                "message": {"role": "user", "content": f"{marker} msg {i} {filler}"}}))
            lines.append(json.dumps({"type": "assistant",
                "message": {"role": "assistant", "content": f"reply {i} {filler}"}}))
        (d / f"{marker}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Different absolute paths, same trailing segment → both become "myapp".
    seed("C--Users-test-work-myapp", "first")
    seed("D--clients-other-myapp", "second")

    resp = bundle / "collide_response.md"
    resp.write_text("- A durable fact. [[index]]\n", encoding="utf-8")
    env = {"WIKI_LLM_MOCK_RESPONSE": str(resp),
           "USERPROFILE": str(home), "HOME": str(home)}

    r = _run(bundle / "cron" / "wiki" / "wiki-flush-sessions.py", env, cwd=bundle)
    assert r.returncode == 0, f"flush failed:\n{r.stdout}\n{r.stderr}"
    state = json.loads((bundle / "wiki" / ".processed.json").read_text(encoding="utf-8"))
    processed = state.get("flush", {}).get("processed_jsonls", [])
    # Both sessions recorded, both under the one shared slug.
    assert any("first.jsonl" in k for k in processed), f"first dir's session lost: {processed}"
    assert any("second.jsonl" in k for k in processed), f"second dir's session lost: {processed}"


def test_a_blind_append_retried_the_next_night_adds_no_copy(bundle: Path, monkeypatch):
    """The appended fragment was dated by the RUN: a pair retried the next night
    came back as "State as of <tomorrow>", the presence check did not recognize
    what was already on the page, and the page got the section twice."""
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_retry_date", "wiki-compile-sessions.py")
    monkeypatch.setattr(wcs, "append_per_project_log", lambda *_a, **_k: None)
    page = bundle / "wiki" / "projects" / "demo" / "gateway.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("---\nupdated: 2020-05-04\n---\n# Gateway\n\nthe original body\n",
                    encoding="utf-8")
    change = {"path": "projects/demo/gateway.md",
              "content": "## Current state\n\nthe gateway is back up"}

    for night in ("2020-05-05", "2020-05-06"):
        monkeypatch.setattr(wcs, "DATE", night)
        wcs.apply_changes([dict(change)], source_daily="2020-05-04.md",
                          project="demo", blind_update=True)

    text = page.read_text(encoding="utf-8")
    assert text.count("the gateway is back up") == 1, "the retry appended a copy"
    assert "State as of 2020-05-04 (snapshot)" in text


def test_compile_leaves_generated_indexes_to_the_builder(bundle: Path, monkeypatch):
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_indexes", "wiki-compile-sessions.py")
    page = bundle / "wiki" / "projects" / "demo" / "index.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# Generated index\n", encoding="utf-8")
    monkeypatch.setattr(wcs, "append_per_project_log", lambda *a: None)
    applied, rejected = wcs.apply_changes(
        [{"path": "projects/demo/index.md", "content": "# Model index"}],
        source_daily="2020-05-04.md", project="demo")
    assert (applied, rejected) == ([], [])
    assert page.read_text(encoding="utf-8") == "# Generated index\n"


def test_compile_checks_the_resolved_target_policy(bundle: Path, monkeypatch):
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_target_policy", "wiki-compile-sessions.py")
    denied = bundle / "wiki" / "projects" / "private-demo"
    denied.mkdir(parents=True)
    public = bundle / "wiki" / "projects" / "demo"
    public.mkdir(exist_ok=True)
    resolve = Path.resolve
    def resolved_target(path, *args, **kwargs):
        if path.is_relative_to(public):
            path = denied / path.relative_to(public)
        return resolve(path, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", resolved_target)
    monkeypatch.setattr(wcs, "project_allowed", lambda slug: slug == "demo")
    monkeypatch.setattr(wcs, "quarantine_raw", lambda *a, **k: None)
    monkeypatch.setattr(wcs, "append_per_project_log", lambda *a: None)
    applied, rejected = wcs.apply_changes(
        [{"path": "projects/demo/solution-test.md", "content": "# Public material"}],
        source_daily="2020-05-04.md", project="demo")
    assert not applied and rejected
    assert not (denied / "solution-test.md").exists()


def test_compile_write_failure_keeps_processing_sibling_changes(bundle: Path, monkeypatch):
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_write_failure", "wiki-compile-sessions.py")
    monkeypatch.setattr(wcs, "append_per_project_log", lambda *a: None)
    write = wcs.write_page
    def guarded_write(path, *args, **kwargs):
        if path.name == "locked.md":
            raise OSError("fixture lock")
        return write(path, *args, **kwargs)
    monkeypatch.setattr(wcs, "write_page", guarded_write)
    applied, rejected = wcs.apply_changes([
        {"path": "projects/demo/locked.md", "content": "# Locked"},
        {"path": "projects/demo/available.md", "content": "# Available"},
    ], "2020-05-04.md", "demo")
    assert len(applied) == len(rejected) == 1
    assert (bundle / "wiki" / "projects" / "demo" / "available.md").exists()


@pytest.mark.parametrize("second, rejected_count", [
    ("# Topic\n\nfact A\n\nfact B", 0),
    ("# Topic\n\nunrelated fact", 1),
])
def test_split_compile_reconciles_full_snapshots(bundle: Path, monkeypatch, second, rejected_count):
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_snapshots", "wiki-compile-sessions.py")
    monkeypatch.setattr(wcs, "append_per_project_log", lambda *a: None)
    monkeypatch.setattr(wcs, "llm_pace", lambda: None)
    monkeypatch.setattr(wcs, "quarantine_raw", lambda *a, **k: None)
    responses = iter(["# Topic\n\nfact A", second])
    prompts = []
    def call(prompt, **kwargs):
        prompts.append(prompt)
        return types.SimpleNamespace(
            text=json.dumps([{"path": "projects/demo/topic.md", "content": next(responses)}]),
            kind="ok")
    monkeypatch.setattr(wcs, "llm_call_ex", call)
    changes, complete, _ = wcs.compile_project_data("demo", "x" * 80000 + "\n\ny", {})
    applied, rejected = wcs.apply_changes(changes, "2020-05-04.md", "demo")
    assert complete and "fact A" in prompts[1]
    assert len(applied) == 1 and len(rejected) == rejected_count
    text = (bundle / "wiki" / "projects" / "demo" / "topic.md").read_text(encoding="utf-8")
    assert text.count("fact A") == 1
    assert ("fact B" in text) == (not rejected_count)
    assert "unrelated fact" not in text


def test_compile_coalesces_same_path_changes(bundle: Path):
    """Two changes targeting ONE page must merge, not overwrite.

    apply_changes re-reads the page it just wrote and replaces the body, so a
    model that split one page across two entries lost the first entry with no
    reject and no log line.
    """
    import importlib.util
    sys.path.insert(0, str(bundle / "cron" / "hooks"))
    spec = importlib.util.spec_from_file_location(
        "wcs", bundle / "cron" / "wiki" / "wiki-compile-sessions.py")
    wcs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wcs)

    out = wcs.coalesce_changes([
        {"path": "projects/demo/incident-x.md", "content": "## Symptom\nIt broke."},
        {"path": "projects/demo/incident-x.md", "content": "## Fix\nRestart it."},
        {"path": "projects/demo/other.md", "content": "unrelated"},
    ])
    assert len(out) == 2, f"same-path entries not coalesced: {out}"
    merged = next(c for c in out if c["path"].endswith("incident-x.md"))
    assert "It broke." in merged["content"], "first entry's content was lost"
    assert "Restart it." in merged["content"], "second entry's content was lost"
    assert merged["content"].index("Symptom") < merged["content"].index("Fix"), \
        "coalescing reordered the model's output"


def _load_gen_scheduler():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "gen_scheduler", ROOT / "scripts" / "gen-scheduler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_utils(bundle: Path, name: str):
    """Import the COPIED cron/hooks/utils.py so BUNDLE_ROOT lands in tmp_path."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, bundle / "cron" / "hooks" / "utils.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_llm_queue_never_steals_a_live_lock(bundle: Path):
    """The queue's whole point is one provider call at a time on one account.

    Taking an abandoned lock over used to be an unconditional unlink, which is a
    TOCTOU race: two waiters both see age > STALE, the first removes the lock and
    takes its own, the second removes THAT fresh lock and takes its own — both
    then call the provider in parallel on one key, the self-inflicted 429 the
    queue exists to prevent. A live lock must survive a waiter; an abandoned one
    must be taken over without leaving debris behind.
    """
    import os
    import time
    u = _load_utils(bundle, "utils_lock")
    u.LLM_LOCK.parent.mkdir(parents=True, exist_ok=True)

    # 1. Normal round trip: held inside, released after.
    with u._llm_queue():
        assert u.LLM_LOCK.exists()
    assert not u.LLM_LOCK.exists()

    # 2. A LIVE lock is never removed by a waiter that gave up (fail-open: the
    #    call proceeds unqueued, but the holder keeps the slot). The holder PID
    #    has to be a real live process — the queue now checks it.
    u.LLM_LOCK.write_text(f"{os.getpid()} holder\n", encoding="utf-8")
    u.LLM_LOCK_WAIT = 0
    with u._llm_queue():
        pass
    assert u.LLM_LOCK.exists(), "a waiter deleted a live holder's lock"

    # 3. An abandoned lock IS taken over, and no .stale.* debris is left.
    old = time.time() - 10_000
    os.utime(u.LLM_LOCK, (old, old))
    u.LLM_LOCK_STALE = 1800
    with u._llm_queue():
        assert u.LLM_LOCK.exists()
    assert not u.LLM_LOCK.exists()
    assert not list(u.LLM_LOCK.parent.glob(f"{u.LLM_LOCK.name}.stale.*"))


def test_llm_queue_loses_the_steal_race_gracefully(bundle: Path, monkeypatch):
    """The interleaving the old unconditional unlink got wrong.

    Waiter sees an abandoned lock; before it acts, the holder releases and a
    DIFFERENT waiter takes a fresh one. The lock now on disk is that fresh lock,
    and removing it puts two processes on the provider at once — the exact 429
    the queue prevents. The steal must therefore be undone once the stolen file
    turns out to be fresh.
    """
    import os
    import time
    u = _load_utils(bundle, "utils_race")
    u.LLM_LOCK.parent.mkdir(parents=True, exist_ok=True)
    # The put-back waits a second before retrying; the fast suite does not.
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    # A real live PID: the competing waiter must look alive, or the queue is
    # entitled to reclaim its lock and the race this test models never happens.
    u.LLM_LOCK.write_text(f"{os.getpid()} other-waiter\n", encoding="utf-8")
    old = time.time() - 10_000
    os.utime(u.LLM_LOCK, (old, old))
    u.LLM_LOCK_STALE = 1800
    u.LLM_LOCK_WAIT = 0  # give up quickly instead of looping on a live lock

    real_replace = os.replace

    def racing_replace(src, dst):
        # Simulate the window: what we are about to steal is already the fresh
        # lock a competing waiter just took, not the abandoned one we stat'ed.
        if Path(src) == u.LLM_LOCK and Path(src).exists():
            os.utime(src, None)
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", racing_replace)
    with u._llm_queue():
        pass

    assert u.LLM_LOCK.exists(), "the fresh lock of a competing waiter was destroyed"
    assert u.LLM_LOCK.read_text(encoding="utf-8").startswith(f"{os.getpid()} other-waiter"), \
        "the competing waiter's lock was overwritten"
    assert not list(u.LLM_LOCK.parent.glob(f"{u.LLM_LOCK.name}.stale.*")), \
        "the undone steal left debris behind"


def test_a_holder_that_was_taken_over_leaves_the_new_lock_alone(bundle: Path):
    """Release used to unlink the lock file whoever's it was.

    A provider call can legitimately hold the queue past LLM_LOCK_STALE (five
    retries of a 600-second timeout). A waiter then takes the lock over, as it
    should — and when the original holder finished, it deleted the NEW holder's
    lock, a third process got in, and each release after that repeated it.
    """
    u = _load_utils(bundle, "utils_takeover")
    with u._llm_queue():
        # Taken over while we worked: our file renamed away, the waiter's in place.
        u.LLM_LOCK.unlink()
        u.LLM_LOCK.write_text("4242 2026-01-01T00:00:00 waiter-token\n", encoding="utf-8")
    assert u.LLM_LOCK.exists(), "the released holder deleted the lock of the one that took over"
    assert "waiter-token" in u.LLM_LOCK.read_text(encoding="utf-8")


def test_a_release_that_meets_a_reader_still_frees_the_lock(bundle: Path, monkeypatch):
    """Windows refuses to delete a file another process has open, and waiters
    open the lock many times a second to read its owner's PID. A release that
    lost that race gave up without a word: the lock stayed behind, owned by a
    live PID, and every waiter sat out its whole wait until the file was `stale`
    seconds old. Eight processes taking the findings lock ten times each, to do
    nothing under it, needed 102 s; 63 of the waits timed out."""
    u = _load_utils(bundle, "utils_release_race")
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    real_unlink, refused = Path.unlink, []

    def in_use(self, *a, **kw):
        if self == u.FINDINGS_LOCK and len(refused) < 2:
            refused.append(1)
            raise PermissionError(13, "being used by another process", str(self))
        return real_unlink(self, *a, **kw)
    monkeypatch.setattr(Path, "unlink", in_use)

    with u._findings_lock():
        assert u.FINDINGS_LOCK.exists()
    assert refused, "the race was not staged"
    assert not u.FINDINGS_LOCK.exists(), "the lock outlived its release"


def test_putting_a_stolen_lock_back_never_overwrites_a_newer_one(bundle: Path,
                                                                 monkeypatch):
    """A steal undone with os.replace clobbered a lock taken in the meantime.

    The waiter moves an old-looking lock aside, finds it was fresh after all and
    puts it back — but while the slot was empty a third process created its own
    lock there. Replacing that file handed the slot to two holders at once.
    """
    import os
    import time
    u = _load_utils(bundle, "utils_put_back")
    u.LLM_LOCK.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    u.LLM_LOCK.write_text(f"{os.getpid()} original-holder\n", encoding="utf-8")
    old = time.time() - 10_000
    os.utime(u.LLM_LOCK, (old, old))
    u.LLM_LOCK_STALE = 1800
    u.LLM_LOCK_WAIT = 0

    real_replace = os.replace

    def steal_then_race(src, dst):
        if Path(src) != u.LLM_LOCK:
            return real_replace(src, dst)
        os.utime(src, None)                # it was fresh after all
        result = real_replace(src, dst)
        # …and while it is aside, a third process takes the empty slot.
        u.LLM_LOCK.write_text(f"{os.getpid()} third-process\n", encoding="utf-8")
        return result

    monkeypatch.setattr(os, "replace", steal_then_race)
    with u._llm_queue():
        pass

    assert u.LLM_LOCK.read_text(encoding="utf-8").startswith(f"{os.getpid()} third-process"), \
        "putting the stolen lock back overwrote the lock taken in the meantime"
    assert not list(u.LLM_LOCK.parent.glob(f"{u.LLM_LOCK.name}.stale.*")), \
        "the abandoned put-back left debris behind"


def test_llm_queue_reclaims_a_dead_owners_lock_at_once(bundle: Path, monkeypatch):
    """A lock whose owner died must not cost the next job the full STALE wait.

    Age alone cannot tell "holder is working" from "holder was killed": a job
    stopped by a timeout or a reboot leaves a lock with a fresh mtime, and every
    later job then waits out LLM_LOCK_STALE — half an hour of silence that reads
    as a hung script, since a waiter logs nothing while it waits.
    """
    import os
    u = _load_utils(bundle, "utils_dead_owner")
    u.LLM_LOCK.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)

    # Fresh by mtime, but the owning process is gone.
    u.LLM_LOCK.write_text("4242 killed-by-timeout\n", encoding="utf-8")
    # Patch the name _file_lock calls. Patching an alias of it changed nothing,
    # and the test then asked Windows about 4242 for real — read as 4240 (the
    # low two bits of a PID are ignored), which a reboot can hand to a svchost.
    monkeypatch.setattr(u, "pid_alive", lambda pid: pid != 4242)

    with u._llm_queue():
        assert u._lock_owner_pid(u.LLM_LOCK) == os.getpid(), "the queue was not entered"

    assert not u.LLM_LOCK.exists()
    assert not list(u.LLM_LOCK.parent.glob(f"{u.LLM_LOCK.name}.stale.*")), \
        "the reclaimed lock left debris behind"


def test_llm_queue_keeps_waiting_on_an_unreadable_lock(bundle: Path, monkeypatch):
    """No PID to check → fall back to the age rule, never to "steal it anyway"."""
    u = _load_utils(bundle, "utils_bad_lock")
    u.LLM_LOCK.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    u.LLM_LOCK.write_text("garbage\n", encoding="utf-8")
    u.LLM_LOCK_WAIT = 0

    with u._llm_queue():
        pass

    assert u.LLM_LOCK.exists(), "an unreadable lock was treated as abandoned"


def test_llm_call_latches_a_403(bundle: Path, monkeypatch):
    """403 = the model is not available to this account (a region opt-in never
    accepted) or a WAF rejected us. Neither clears mid-run, so it must latch the
    provider like 402 does. Falling through to the generic error handler left
    the circuit breaker open, and every remaining call of the batch paid another
    round trip to a door already known to be shut.

    On the SECOND consecutive one. The latch now persists for six hours across
    processes, so latching on a single 403 would let one bad minute at a proxy
    take the provider out for the whole night and hand the payload to the next
    one in the chain — a real bill for someone else's blip."""
    u = _load_utils(bundle, "utils_403")
    # Not token-shaped on purpose: the repo's own secret guard scans this diff.
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    calls = {"n": 0}

    class Resp:
        status_code = 403
        text = "RegionError: requires explicit opt in"

    def fake_post(*a, **kw):
        calls["n"] += 1
        return Resp()

    # A STUB module, not the real `requests`. requirements-dev.txt says the fast
    # suite "needs no provider SDK", and a bare `import requests` here made that
    # false: the suite was red on any machine without it and green on CI only
    # because CI happens to install requirements.txt too. _llm_openai_compat
    # imports requests at CALL time, so a stub in sys.modules is what it gets.
    fake_requests = types.ModuleType("requests")
    fake_requests.post = fake_post
    monkeypatch.setitem(sys.modules, "requests", fake_requests)

    res = u._llm_openai_compat("deepseek", "hi")
    assert res.text is None
    assert res.kind == "config", f"a 403 is not something waiting fixes: {res.kind}"
    assert calls["n"] == 1, "a 403 was retried instead of returned"
    assert not u._is_depleted("deepseek"), \
        "one 403 latched the provider for six hours — two in a row is the evidence"

    res = u._llm_openai_compat("deepseek", "hi")
    assert res.text is None
    assert res.kind == "config"
    assert calls["n"] == 2, "the second 403 was retried instead of latched"
    assert "deepseek" in u._DEPLETED_PROVIDERS
    assert u._is_depleted("deepseek"), \
        "the circuit breaker did not open on the second consecutive 403"


def test_a_dead_chain_is_written_down_for_the_healthcheck(bundle: Path, monkeypatch):
    """Every provider failing must leave a trace — silently, but a trace.

    A dead chain is not one event: a night is a hundred calls meeting the same
    shut door, so this library must not alert (and must not acquire an outbound
    channel of its own — see record_chain_dead). It writes the fact; the daily
    healthcheck, which already owns the Telegram channel, reports it. Without
    that note each task logs its own bad night and nothing says the machine has
    no LLM at all — upstream that lasted two nights.
    """
    u = _load_utils(bundle, "utils_chain_dead")
    monkeypatch.setattr(u, "LLM_PROVIDER", u.PROVIDER_CHAIN_NAME)
    monkeypatch.setattr(u, "OFFBOX_FALLBACK", True)
    monkeypatch.setattr(u, "_llm_openai_compat",
                        lambda *a, **kw: u.LLMResult(None, "transient", "stub"))

    res = u._llm_call_unlocked("hi")
    assert res.text is None

    state = json.loads((bundle / "cron" / "state" / "chain-dead.json")
                       .read_text(encoding="utf-8"))
    assert state["fails"] == 1
    assert state["first_iso"] and state["last_iso"]

    # A second failure counts up but keeps the START of the outage: what a
    # reader needs is how long it has been down, not that it failed a second ago.
    first = state["first_iso"]
    u._llm_call_unlocked("hi again")
    state = json.loads((bundle / "cron" / "state" / "chain-dead.json")
                       .read_text(encoding="utf-8"))
    assert state["fails"] == 2 and state["first_iso"] == first


def test_nothing_to_compile_is_a_failure_when_pending_is_not_empty(bundle: Path):
    """An idle night and a lost night must not report the same way.

    "No uncompiled dailies" is healthy when flush ran and found nothing. It is a
    FAILURE when flush died (no provider, an exception) and wrote no daily while
    the raw material still sits in .pending: there is nothing to compile because
    the night was lost. Both used to exit 0, so a stalled pipeline read as green
    to every health check watching the return code.
    """
    wiki = bundle / "wiki"
    (wiki / "daily" / "2026-01-01.md").unlink()      # no daily for either case

    # Case 1: nothing pending either — an honest idle run.
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py", {}, cwd=bundle)
    assert r.returncode == 0, f"an idle run must stay green:\n{r.stdout}\n{r.stderr}"

    # Case 2: raw material stuck in .pending — flush never turned it into a daily.
    pending = wiki / "daily" / ".pending"
    pending.mkdir(parents=True, exist_ok=True)
    (pending / "session-abc.md").write_text("## myproject\nraw notes\n",
                                            encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py", {}, cwd=bundle)
    assert r.returncode != 0, \
        f"a lost night reported green:\n{r.stdout}\n{r.stderr}"
    assert ".pending" in r.stdout, \
        f"the reason must name .pending, or nobody can act on it:\n{r.stdout}"
    # A verdict, not a crash: the ledger says why, and does not say "crashed".
    last = _ledger_rows("ClaudeWikiCompileSessions")[-1]
    assert last["process_rc"] == 1 and "crashed" not in last["note"], last

    # Case 3: a preview. Its flush consumed nothing ON PURPOSE, so the drafts
    # are no evidence of a lost night — every night of the dry_run_until week
    # used to exit 1 here and page the owner.
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py", {}, cwd=bundle,
             args=["--dry-run"])
    assert r.returncode == 0, f"a preview night reported a failure:\n{r.stdout}\n{r.stderr}"


def test_a_draft_written_after_flush_started_is_not_a_lost_night(bundle: Path,
                                                                 tmp_path: Path):
    """Only drafts the last flush had its chance at count as stuck.

    A session that ends between one night's flush and its compile leaves a
    draft flush never saw. Counting it failed a healthy run; a draft OLDER than
    the flush's start is what a lost night looks like.
    """
    import os
    (bundle / "wiki" / "daily" / "2026-01-01.md").unlink()
    home = tmp_path / "home_after_flush"
    (home / ".claude" / "projects").mkdir(parents=True)
    env = {"USERPROFILE": str(home), "HOME": str(home)}

    r = _run(bundle / "cron" / "wiki" / "wiki-flush-sessions.py", env, cwd=bundle)
    assert r.returncode == 0, f"idle flush failed:\n{r.stdout}\n{r.stderr}"

    pending = bundle / "wiki" / "daily" / ".pending"
    pending.mkdir(parents=True, exist_ok=True)
    draft = pending / "late-session.md"
    draft.write_text("# Session late-session\nProject: myproject\n\n### USER\nhi\n",
                     encoding="utf-8")
    compile_ = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    r = _run(compile_, env, cwd=bundle)
    assert r.returncode == 0, f"a draft newer than flush failed the run:\n{r.stdout}"

    os.utime(draft, (1_000_000_000, 1_000_000_000))     # long before that flush
    r = _run(compile_, env, cwd=bundle)
    assert r.returncode != 0, f"a draft flush left behind reported green:\n{r.stdout}"


def test_a_flush_that_crashed_tonight_does_not_excuse_todays_drafts(bundle: Path):
    """A crashed flush writes no ledger record, so the newest one is an OLD night's.

    Its start must not excuse the drafts written since: they are exactly what
    tonight's flush failed to process.
    """
    (bundle / "wiki" / "daily" / "2026-01-01.md").unlink()
    runs_dir = Path(os.environ["CLAUDE_BUNDLE_RUNS_DIR"])
    runs_dir.mkdir(parents=True, exist_ok=True)
    # A fixed date in the past: stale on any machine, so no real clock is involved.
    (runs_dir / "runs-2001.jsonl").write_text(json.dumps({
        "ts": "2001-01-01T02:40:00", "task": "ClaudeWikiFlush", "process_rc": 0,
        "duration_s": 600.0, "verdict": "green"}) + "\n", encoding="utf-8")
    pending = bundle / "wiki" / "daily" / ".pending"
    pending.mkdir(parents=True, exist_ok=True)
    (pending / "today.md").write_text("# Session today\nProject: myproject\n\n### USER\nhi\n",
                                      encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py", {}, cwd=bundle)
    assert r.returncode != 0, \
        f"an old flush record excused a draft tonight's flush never took:\n{r.stdout}"


def test_an_unreadable_flush_record_does_not_fail_the_run(bundle: Path):
    """Not knowing when flush started decides nothing either way.

    An unreadable ledger used to read as "no flush ran", and then every draft in
    .pending was stuck — the one a session wrote a minute ago included — so a
    read error failed the run and paged as a lost night.
    """
    (bundle / "wiki" / "daily" / "2026-01-01.md").unlink()
    runs_dir = Path(os.environ["CLAUDE_BUNDLE_RUNS_DIR"])
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / "runs-2001.jsonl").write_text(json.dumps({
        "ts": "not a timestamp", "task": "ClaudeWikiFlush", "process_rc": 0,
        "verdict": "green"}) + "\n", encoding="utf-8")
    pending = bundle / "wiki" / "daily" / ".pending"
    pending.mkdir(parents=True, exist_ok=True)
    (pending / "fresh.md").write_text("# Session fresh\nProject: myproject\n\n### USER\nhi\n",
                                      encoding="utf-8")

    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py", {}, cwd=bundle)

    assert r.returncode == 0, f"a ledger read error failed the run:\n{r.stdout}\n{r.stderr}"
    assert ".pending not judged" in r.stdout, r.stdout


_WIDGET_PAGE = json.dumps([{
    "path": "projects/myproject/widget-parser-fix.md", "action": "create",
    "content": "# Widget parser fix\n\nThe boundary check was off by one. "
               "See [[index]] and [[projects/myproject/tokenizer]].\n"}])


def _sent_chars(stdout: str, project: str) -> list[int]:
    """What compile logged as the data it sent for `project`, per call."""
    return [int(n) for n in re.findall(
        rf"\[{re.escape(project)}\] existing pages: \d+, data: (\d+) chars", stdout)]


def test_compiling_the_same_daily_again_changes_nothing(bundle: Path):
    """The compile markers are the only thing that makes the chain re-entrant.

    `DATE@fp` and `DATE#project@fp` are what docs/maintaining.md credits for a
    safe re-run, and no test ran compile twice: a second run must neither call
    the provider nor touch a page, a section already compiled must be skipped
    when its daily gains another project, and an EDITED section is new text.
    """
    resp = bundle / "widget.json"
    resp.write_text(_WIDGET_PAGE, encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    daily = bundle / "wiki" / "daily" / "2026-01-01.md"
    page = bundle / "wiki" / "projects" / "myproject" / "widget-parser-fix.md"
    state_path = bundle / "wiki" / ".processed.json"

    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0 and page.is_file(), f"first compile failed:\n{r.stdout}"
    written = page.read_bytes()

    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0 and "Nothing to compile" in r.stdout, r.stdout
    assert page.read_bytes() == written, "a re-run rewrote a compiled page"
    pairs = json.loads(state_path.read_text(encoding="utf-8"))["compile_sessions"]["compiled_pairs"]
    assert len([p for p in pairs if p.startswith("2026-01-01#myproject@")]) == 1, pairs


def test_a_compiled_section_is_skipped_until_it_changes(bundle: Path):
    """The pair marker, as opposed to the daily one: see the test above."""
    resp = bundle / "widget.json"
    resp.write_text(_WIDGET_PAGE, encoding="utf-8")
    script = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    daily = bundle / "wiki" / "daily" / "2026-01-01.md"
    page = bundle / "wiki" / "projects" / "myproject" / "widget-parser-fix.md"
    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0 and page.is_file(), f"first compile failed:\n{r.stdout}"
    written = page.read_bytes()

    # Another project joins the daily. The answer below would be REJECTED for
    # myproject (its path is outside myproject's folder), so a green run proves
    # myproject was not sent again.
    other = bundle / "other.json"
    other.write_text(json.dumps([{"path": "projects/otherproj/note.md", "action": "create",
                                  "content": "# Note\n\nAbout the other project. [[index]]\n"}]),
                     encoding="utf-8")
    with open(daily, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## otherproj\nA note about the other project.\n")
    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(other)}, cwd=bundle)
    assert r.returncode == 0, f"the compiled section was sent again:\n{r.stdout}\n{r.stderr}"
    assert "[myproject] already compiled (pair marker)" in r.stdout, r.stdout
    assert page.read_bytes() == written

    # Editing the compiled section makes it new material.
    daily.write_text(daily.read_text(encoding="utf-8").replace("off by one", "off by two"),
                     encoding="utf-8", newline="\n")
    r = _run(script, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0 and _sent_chars(r.stdout, "myproject"), \
        f"an edited section was not compiled again:\n{r.stdout}"


def _load_wiki_script(bundle: Path, monkeypatch, name: str, script: str):
    """Import a COPIED wiki script together with ITS utils.

    A `utils` already in sys.modules may belong to another test's tree (and its
    BUNDLE_ROOT), so the shared modules are dropped before the import.
    """
    import importlib.util
    monkeypatch.syspath_prepend(str(bundle / "cron"))
    monkeypatch.syspath_prepend(str(bundle / "cron" / "hooks"))
    for mod in ("utils", "untrusted", "runs", "wiki_recovery"):
        monkeypatch.delitem(sys.modules, mod, raising=False)
    spec = importlib.util.spec_from_file_location(name, bundle / "cron" / "wiki" / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_compile_shows_the_pages_the_data_links_to_without_frontmatter(bundle: Path,
                                                                       monkeypatch):
    """What the byte cap cuts, and what it spends the budget on.

    Bodies went into the prompt in mtime order, so a cap could cut the older
    page the new notes explicitly link to while showing fresher pages they never
    mention — and every body carried its frontmatter: a `sources:` list and an
    `updated:` stamp, dead tokens in every call.
    """
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_context", "wiki-compile-sessions.py")
    proj = bundle / "wiki" / "projects" / "myproject"
    proj.mkdir(parents=True, exist_ok=True)
    filler = "lorem ipsum " * 1600            # about 19 KB: two bodies fit the 40 KB cap
    for i, name in enumerate(["linked-old", "fresh-a", "fresh-b"]):
        page = proj / f"{name}.md"
        page.write_text(f"---\nsources:\n  - path: daily/2020-01-0{i + 1}.md\n"
                        f"updated: 2020-01-0{i + 1}\n---\n# {name}\n\n"
                        f"BODY-OF-{name} {filler}\n", encoding="utf-8")
        os.utime(page, (1_000_000 + i * 1000,) * 2)    # linked-old is the oldest
    sent: list[str] = []

    def fake_llm(prompt, timeout=600):
        sent.append(prompt)
        return types.SimpleNamespace(text="[]", kind="ok", detail="")

    monkeypatch.setattr(wcs, "llm_call_ex", fake_llm)
    wcs.compile_project_data("myproject", "The fix touched [[linked-old]] again.",
                             wcs.get_existing_project_pages("myproject"))
    assert "BODY-OF-linked-old" in sent[0], "the cap cut the page the data links to"
    assert "BODY-OF-fresh-b" in sent[0] and "BODY-OF-fresh-a" not in sent[0]
    assert "daily/2020-01-0" not in sent[0] and "updated: 2020-01-0" not in sent[0], \
        "page frontmatter was sent to the provider"


def test_compile_excludes_denied_project_subsections_from_older_dailies(bundle: Path, monkeypatch):
    pytest.importorskip("yaml")
    (bundle / "bundle.local.yaml").write_text("skip_projects:\n  - restricted\n", encoding="utf-8")
    wcs = _load_wiki_script(bundle, monkeypatch, "wcs_private_h3", "wiki-compile-sessions.py")
    daily = (
        "## allowed\nfirst public note\n```\n### restricted\n```\n"
        "### [[Project: restricted]]\nwithheld note\n### Details\nmore withheld\n"
        "### Project: allowed\nsecond public note\n"
        "### restricted\nanother withheld note\n## other\nthird public note\n"
    )
    units = wcs.daily_units("2026-01-01", daily, set())
    assert "```\n### restricted\n```" in units["allowed"].data
    assert "second public note" in units["allowed"].data
    assert "third public note" in units["other"].data
    assert "withheld" not in units["allowed"].data


def test_a_link_to_a_same_named_page_of_another_project_is_a_backlink(bundle: Path,
                                                                     monkeypatch):
    """The self-link check compared stems only, and the same stem in two projects
    is normal: `projects/a/setup` linking to `[[projects/b/setup]]` vanished from
    "Linked from". A bare `[[setup]]` on a page named setup is still itself."""
    index = _load_wiki_script(bundle, monkeypatch, "index_backlinks", "wiki-build-index.py")
    projects = bundle / "wiki" / "projects"
    for name, body in (("a", "[[projects/b/setup]] and [[setup]]"), ("b", "# Setup\n")):
        (projects / name).mkdir(parents=True, exist_ok=True)
        (projects / name / "setup.md").write_text(f"# Setup\n\n{body}\n", encoding="utf-8")

    assert index.collect_backlinks().get("setup") == ["projects/a/setup"]


def test_the_stats_table_is_replaced_without_the_note_under_it(bundle: Path, monkeypatch):
    """The replace ran from the table header to the next `##`, so a note kept
    under the Stats table was deleted by every nightly rebuild."""
    index = _load_wiki_script(bundle, monkeypatch, "index_stats", "wiki-build-index.py")
    main = bundle / "wiki" / "index.md"
    main.parent.mkdir(parents=True, exist_ok=True)
    main.write_text("# Wiki\n\n## Stats\n\n| Section | Pages | Updated |\n|---|---|---|\n"
                    "| projects/ | 1 | 2020-01-01 |\n\nCounted nightly — keep this note.\n\n"
                    "## How to use\n", encoding="utf-8")

    index.update_main_index(2, 7, {"tools": 3})

    text = main.read_text(encoding="utf-8")
    assert "| projects/ | 7 (in 2 projects) |" in text and "2020-01-01" not in text
    assert "\nCounted nightly — keep this note.\n\n## How to use\n" in text


def test_stats_update_preserves_an_adjacent_table(bundle: Path, monkeypatch):
    index = _load_wiki_script(bundle, monkeypatch, "index_adjacent", "wiki-build-index.py")
    main = bundle / "wiki" / "index.md"
    main.parent.mkdir(parents=True, exist_ok=True)
    extra = "| Custom | Value |\n|---|---|\n| kept | 42 |\n"
    main.write_text("# Wiki\n| Section | Pages | Updated |\n|---|---|---|\n"
                    "| projects/ | 1 | old |\n" + extra, encoding="utf-8")
    index.update_main_index(2, 7, {})
    assert main.read_text(encoding="utf-8").endswith(extra)


def test_wiki_search_does_not_match_only_the_project_directory(bundle: Path, monkeypatch):
    search = _load_wiki_script(bundle, monkeypatch, "grep_directory", "wiki-grep.py")
    assert search.score_page("# Unrelated\ncontent\n", Path("projects/demo/setup.md"),
                             [re.compile("demo")]) == (0, [])


def test_lint_walkers_skip_the_same_folders(bundle: Path, monkeypatch):
    """The page list, the link targets and the orphan check each had their own
    skip set; `.git` was in none of them, while build-index skips it."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_skip", "wiki-lint.py")
    wiki = bundle / "wiki"
    (wiki / ".git").mkdir()
    (wiki / ".git" / "notes.md").write_text("# Notes\n\n[[projects/myproject/lonely]]\n",
                                            encoding="utf-8")
    (wiki / "projects" / "myproject").mkdir(parents=True, exist_ok=True)
    (wiki / "projects" / "myproject" / "lonely.md").write_text(
        "# Lonely\n\nNobody links here.\n", encoding="utf-8")
    pages = lint.find_all_pages()
    assert "notes" not in pages
    assert ".git/notes" not in lint.vault_targets()[0]
    assert "WARN: orphan page: projects/myproject/lonely" in lint.check_orphan_pages(pages), \
        "a link from outside the vault kept a page from being reported as an orphan"


def test_a_page_linking_only_to_itself_is_an_orphan(bundle: Path, monkeypatch):
    """Every link of every page went into one set, its own included: a page
    that named itself counted as linked."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_self", "wiki-lint.py")
    proj = bundle / "wiki" / "projects" / "myproject"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "selfish.md").write_text("# Selfish\n\nSee [[projects/myproject/selfish]] and [[selfish]].\n",
                                     encoding="utf-8")
    pages = lint.find_all_pages()
    assert "WARN: orphan page: projects/myproject/selfish" in lint.check_orphan_pages(pages)
    (proj / "fan.md").write_text("# Fan\n\n[[selfish]]\n", encoding="utf-8")
    assert "WARN: orphan page: projects/myproject/selfish" not in lint.check_orphan_pages(pages)


def test_service_files_do_not_vouch_for_orphan_pages(bundle: Path, monkeypatch):
    lint = _load_wiki_script(bundle, monkeypatch, "lint_service_links", "wiki-lint.py")
    proj = bundle / "wiki" / "projects" / "myproject"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "lonely.md").write_text("# Lonely\n", encoding="utf-8")
    for name in ("_log.md", "CLAUDE.md", "patterns.md"):
        (proj / name).write_text("[[lonely]]\n", encoding="utf-8")
    assert "WARN: orphan page: projects/myproject/lonely" in lint.check_orphan_pages(
        lint.find_all_pages())


def test_lint_resolves_links_the_way_obsidian_does(bundle: Path, monkeypatch):
    """Case-insensitively. Obsidian resolves `[[Hugo]]` to `hugo.md`, the
    compilers dedupe page names case-insensitively, and so do the Windows and
    macOS filesystems — the lint alone compared exact case. In one vault 2952 of
    19021 "broken" links were that, and the orphan check missed the same links."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_case", "wiki-lint.py")
    tools = bundle / "wiki" / "kb" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (tools / "hugo.md").write_text("# Hugo\n\nA static site generator.\n", encoding="utf-8")
    (tools / "site.md").write_text("# Site\n\nBuilt with [[Hugo]], see [[kb/Tools/Hugo]].\n",
                                   encoding="utf-8")
    pages = lint.find_all_pages()
    broken = [w for w in lint.check_broken_links(pages) if "kb/tools/site.md" in w.replace("\\", "/")]
    assert broken == [], broken
    assert "WARN: orphan page: kb/tools/hugo" not in lint.check_orphan_pages(pages)


def test_only_the_scheduled_lint_moves_the_baseline(bundle: Path, monkeypatch):
    """The baseline is what next week's run is compared with. Every run used to
    overwrite it, so a manual check between two scheduled ones silently swallowed
    whatever had grown since the last of them. Only `--save-baseline` — the flag
    the registry passes — writes it now."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_baseline", "wiki-lint.py")
    for argv in (["wiki-lint.py"], ["wiki-lint.py", "--save-baseline"]):
        monkeypatch.setattr(sys, "argv", argv)
        try:
            lint.main()
        except SystemExit:
            pass                        # an index desync in the sandbox vault is not the point
        assert lint.BASELINE_FILE.exists() == ("--save-baseline" in argv), argv


def test_lint_reports_a_new_class_even_below_the_growth_threshold(bundle, monkeypatch):
    lint = _load_wiki_script(bundle, monkeypatch, "lint_new_class", "wiki-lint.py")
    assert lint.baseline_regressions({"new": 1, "empty": 0, "old": 11}, {"old": 10}) == [
        "new: new class, 1"]


def test_flush_retries_short_unfinished_sessions(bundle, monkeypatch, tmp_path):
    flush = _load_wiki_script(bundle, monkeypatch, "flush_short_retry", "wiki-flush-sessions.py")
    projects = tmp_path / "projects"
    project = projects / "C--work-demo"
    project.mkdir(parents=True)
    transcript = project / "short.jsonl"
    transcript.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(flush, "PROJECTS_BASE", projects)
    monkeypatch.setattr(flush, "project_allowed", lambda name: True)
    found = flush.find_recent_jsonls(set(), seen_unprocessed={"demo/short.jsonl"})
    assert transcript in [path for paths in found.values() for path in paths]


def test_an_undelivered_regression_alert_does_not_move_the_baseline(bundle: Path,
                                                                    monkeypatch):
    """The baseline moved whether the alert about the jump arrived or not, so a
    lost alert meant the next run compared against the new numbers in silence."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_alert_lost", "wiki-lint.py")
    lint.BASELINE_FILE.write_text('{"date": "2020-01-01", "counts": {"x": 0}}',
                                  encoding="utf-8")
    before = lint.BASELINE_FILE.read_text(encoding="utf-8")
    monkeypatch.setattr(lint, "ENABLE_TELEGRAM_ALERTS", True)
    monkeypatch.setattr(lint, "baseline_regressions", lambda *_a: ["x: 0 → 99 (+99)"])
    monkeypatch.setattr(lint.notify, "send", lambda *_a, **_k: False)
    monkeypatch.setattr(sys, "argv", ["wiki-lint.py", "--save-baseline"])

    with pytest.raises(SystemExit) as exc:
        lint.main()

    assert exc.value.code == 1
    assert lint.BASELINE_FILE.read_text(encoding="utf-8") == before


def test_an_undelivered_error_alert_is_a_failed_delivery(bundle: Path, monkeypatch):
    """The answer of the error alert was thrown away: the ledger said delivery
    "n/a" for a run whose alert was due and never arrived."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_error_alert", "wiki-lint.py")
    monkeypatch.setattr(lint, "ENABLE_TELEGRAM_ALERTS", True)
    monkeypatch.setattr(lint, "check_index_sync", lambda _pages: ["ERROR: index out of sync"])
    monkeypatch.setattr(lint.notify, "send", lambda *_a, **_k: False)
    recorded: dict = {}
    monkeypatch.setattr(lint, "record_run", lambda **kw: recorded.update(kw))
    monkeypatch.setattr(sys, "argv", ["wiki-lint.py"])

    with pytest.raises(SystemExit):
        lint.main()

    assert recorded["delivery"] == "failed", recorded


def test_a_failed_baseline_write_leaves_the_old_baseline(bundle: Path, monkeypatch):
    """The baseline was written in place, so a run killed mid-write left a
    truncated file — no baseline at all to the next run, which then reported
    every class of 20 findings or more as new."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_baseline_atomic", "wiki-lint.py")
    lint.BASELINE_FILE.write_text('{"date": "2020-01-01", "counts": {"x": 7}}',
                                  encoding="utf-8")

    def killed(self, target):
        raise OSError("killed before the new file took the old one's place")

    monkeypatch.setattr(Path, "replace", killed)
    lint.save_baseline({"x": 99})

    assert lint.load_baseline() == {"x": 7}


def test_a_page_that_ends_at_its_frontmatter_keeps_one_block(bundle: Path, monkeypatch):
    """The closing `---` had to be followed by a newline. A page saved without
    one read as having no frontmatter, and the next write put a second block on
    top of the first — what read_page already prevents for a BOM."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_fm_eof", "wiki-lint.py")
    page = bundle / "wiki" / "kb" / "tools" / "stub.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_bytes(b"---\ntitle: Stub\n---")

    fm, body = lint.read_page(page)
    assert fm == {"title": "Stub"} and body == ""
    lint.write_page(page, fm, body + "# Stub\n")

    assert page.read_text(encoding="utf-8").splitlines().count("---") == 2
    # The same block at the top of an LLM answer is dropped whole, too.
    assert sys.modules["utils"].strip_leading_frontmatter("---\ntitle: Stub\n---") == ""


def test_lint_asks_the_page_reader_whether_a_page_has_frontmatter(bundle: Path, monkeypatch):
    """The lint had a test of its own, "starts with ---": a page that opens with
    a horizontal rule passed as having frontmatter, while read_page — and every
    compiler with it — finds none in it."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_fm_reader", "wiki-lint.py")
    tools = bundle / "wiki" / "kb" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (tools / "ruled.md").write_text("---\n\n# Ruled\n\nOpens with a rule.\n", encoding="utf-8")
    (tools / "sourced.md").write_text("---\ntitle: Sourced\n---\n# Sourced\n", encoding="utf-8")

    warned = "\n".join(lint.check_missing_frontmatter(lint.find_all_pages()))

    assert "ruled.md" in warned and "sourced.md" not in warned


def test_lint_content_checks_strip_the_frontmatter_read_page_finds(bundle: Path,
                                                                   monkeypatch):
    """strip_frontmatter was a second definition: `find("\\n---")` stopped at a
    `----` rule and cut a page that has no frontmatter there."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_strip_fm", "wiki-lint.py")
    ruled = "---\n# Ruled\n\nOpens with a rule.\n----\nThe rest.\n"
    assert lint.strip_frontmatter(ruled) == ruled
    assert lint.strip_frontmatter("---\ntitle: T\n---\n# T\n") == "# T\n"


def test_project_collapse_counts_pages_not_every_markdown_file(bundle: Path, monkeypatch):
    """Each project's _log.md and the drafts under .pending/ were counted as
    pages, which moved the share of projects/main the check pages on."""
    lint = _load_wiki_script(bundle, monkeypatch, "lint_collapse", "wiki-lint.py")
    projects = bundle / "wiki" / "projects"
    for project, n in (("main", 8), ("alpha", 2)):
        (projects / project / ".pending").mkdir(parents=True)
        for i in range(n):
            (projects / project / f"p{i}.md").write_text("# P\n", encoding="utf-8")
        (projects / project / "_log.md").write_text("# Log\n", encoding="utf-8")
    for i in range(3):
        (projects / "alpha" / ".pending" / f"d{i}.md").write_text("# D\n", encoding="utf-8")

    assert lint.check_project_collapse() == [
        "WARN: project-collapse — projects/main holds 8/10 pages (80%); "
        "check KNOWN_PROJECTS / normalize_project_name"]


def test_a_second_section_of_a_compiled_project_is_sent_alone(bundle: Path):
    """The next night's append must not re-send the section already compiled.

    A daily holds one project twice whenever a day is split across two runs —
    the 02:30 flush writes `## P` for what came before it, the next night appends
    `## P` for the rest of that day. The two used to be merged and fingerprinted
    together, so the append minted a new marker and the old section went to the
    provider again with it.
    """
    resp = bundle / "widget.json"
    resp.write_text(_WIDGET_PAGE, encoding="utf-8")
    compile_ = bundle / "cron" / "wiki" / "wiki-compile-sessions.py"
    r = _run(compile_, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"first compile failed:\n{r.stdout}\n{r.stderr}"

    later = "A later session: the tokenizer cache was cold after the fix.\n"
    daily = bundle / "wiki" / "daily" / "2026-01-01.md"
    with open(daily, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## myproject\n" + later)

    r = _run(compile_, {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"second compile failed:\n{r.stdout}\n{r.stderr}"
    assert _sent_chars(r.stdout, "myproject") == [len(later)], \
        f"the compiled section was sent again with the new one:\n{r.stdout}"


@pytest.mark.parametrize("leading_sections", [1, 2])
def test_markers_from_before_per_section_compile_still_count(bundle: Path, leading_sections):
    """Upgrading must not re-send what the old merged marker already covered.

    Before per-section markers, `DATE#project@fp` fingerprinted the project's
    sections MERGED. A daily compiled that way, then appended to, must send only
    the appended section.
    """
    import hashlib
    first = ("Investigated the widget parser dropping trailing tokens; the boundary\n"
             "check was off by one. Fixed and verified against the sample corpus.\n")
    second = "Second section written by an older run.\n"
    daily = bundle / "wiki" / "daily" / "2026-01-01.md"
    bodies = [first, second][:leading_sections]
    daily.write_text("# Daily 2026-01-01\n\n" + "\n".join("## myproject\n" + body for body in bodies),
                      encoding="utf-8", newline="\n")
    merged = "\n\n".join(bodies)    # how the old compile joined same-named sections
    legacy = "2026-01-01#myproject@" + hashlib.sha256(merged.encode("utf-8")).hexdigest()[:12]
    (bundle / "wiki" / ".processed.json").write_text(json.dumps(
        {"compile_sessions": {"compiled_pairs": [legacy]}}), encoding="utf-8")

    third = "Third section, appended after the upgrade.\n"
    with open(daily, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n## myproject\n" + third)

    resp = bundle / "widget.json"
    resp.write_text(_WIDGET_PAGE, encoding="utf-8")
    r = _run(bundle / "cron" / "wiki" / "wiki-compile-sessions.py",
             {"WIKI_LLM_MOCK_RESPONSE": str(resp)}, cwd=bundle)
    assert r.returncode == 0, f"compile failed:\n{r.stdout}\n{r.stderr}"
    assert _sent_chars(r.stdout, "myproject") == [len(third)], \
        f"sections covered by a pre-upgrade marker were re-sent:\n{r.stdout}"


def test_provider_sends_its_required_session_header(bundle: Path, monkeypatch):
    """A gateway that demands a conversation id must actually be handed one.

    OpenCode Go started requiring `x-opencode-session` on 2026-09-12 and answers
    HTTP 400 MissingSessionID without it — to every call, whatever the key or
    the quota says. A provider dead for that reason looks exactly like a provider
    dead for any other, so the header is declared in the PROVIDERS table and
    asserted here rather than trusted to stay in place.

    The id is per PROCESS, not per call: a run's calls share a system prefix the
    gateway can cache only if the id is stable across them.
    """
    u = _load_utils(bundle, "utils_session_header")
    monkeypatch.setenv("OPENCODE_GO_KEY", "unit-test-placeholder")
    seen = []

    class Resp:
        status_code = 200

        @staticmethod
        def json():
            return {"choices": [{"message": {"content": "ok"}}]}

    def fake_post(*a, **kw):
        seen.append(kw.get("headers", {}))
        return Resp()

    fake_requests = types.ModuleType("requests")
    fake_requests.post = fake_post
    monkeypatch.setitem(sys.modules, "requests", fake_requests)

    assert u._llm_openai_compat("opencode", "hi").text == "ok"
    assert u._llm_openai_compat("opencode", "hi again").text == "ok"

    header = u.PROVIDERS["opencode"]["session_header"]
    assert all(header in h for h in seen), \
        f"{header} missing — the gateway answers 400 MissingSessionID to every call"
    assert seen[0][header] == seen[1][header], \
        "a fresh id per call throws away the prompt caching the header exists for"

    # A provider that declares no such header must not grow one.
    assert "session_header" not in u.PROVIDERS["deepseek"]


def test_gen_scheduler_escapes_and_passes_script_args(tmp_path: Path):
    """An install path with a space or '&' must not corrupt the emitted units,
    and registry `script_args` must reach the command line: the launchd plist
    was hand-built XML (invalid on '&') and ExecStart was an unquoted join."""
    import plistlib
    gs = _load_gen_scheduler()
    task = {"name": "T", "kind": "bash", "trigger": "Daily 03:00",
            "script": "<bundle-install-path>/cron/x.sh",
            "script_args": ["--flag", "a b", "x&y"]}
    argv = gs.exec_argv(task, "/opt/Claude & Team")
    assert argv == ["/bin/bash", "/opt/Claude & Team/cron/x.sh",
                    "--flag", "a b", "x&y"], argv

    assert gs.emit_launchd(task, "/opt/Claude & Team", tmp_path) is None
    plist_path = tmp_path / "launchd" / "com.claude-bundle.T.plist"
    with open(plist_path, "rb") as f:
        obj = plistlib.load(f)  # raises on malformed XML
    assert obj["ProgramArguments"] == argv

    assert gs.emit_systemd(task, "/opt/Claude & Team", tmp_path) is None
    exec_line = next(l for l in (tmp_path / "systemd" / "T.service")
                     .read_text(encoding="utf-8").splitlines()
                     if l.startswith("ExecStart="))
    # Each token must survive shell-style splitting as one word.
    import shlex
    assert shlex.split(exec_line[len("ExecStart="):].replace("%%", "%")) == argv
