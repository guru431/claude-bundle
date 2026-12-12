#!/usr/bin/env python3
"""Compile external knowledge source into wiki/kb/.

Reads articles / plans / proposals from a knowledge-news directory, calls the
configured LLM (via utils.llm_call) to extract entities, creates/updates wiki
pages.

Schedule: daily at 03:30 (after KB Update at 03:00).
"""

# Declared I/O for scripts/check-io-matrix.py, which fails when this line and
# the table in docs/cron-architecture.md disagree. The code is the source; the
# doc reflects it. Keep it honest — it is what people read to decide whether to
# enable this task.
# bundle-io: offbox=your KB source text -> LLM provider money=tokens writes=wiki/kb/

import argparse
import hashlib
import json
import os
import re
import sys
import time

# Windows CP1251 → UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "hooks"))
from utils import (  # noqa: E402
    add_source_to_frontmatter,
    append_fragment,
    atomic_write_text,
    config_report,
    give_up_after_repeated_failure,
    llm_call_ex,
    llm_pace,
    masked,
    normalize_wiki_path,
    parse_llm_json_result,
    quarantine_raw,
    read_page,
    render_page,
    state_add,
    state_get,
    strip_leading_frontmatter,
    is_dry_run,
    mark_phase_success,
    write_page,
    BUNDLE_ROOT,
    WIKI_ROOT,
    LOG_MD,
)
from untrusted import fence  # noqa: E402
from wiki_recovery import checked_target, fingerprint, page_lock, quarantine_change  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent))
from runs import terminal_record  # noqa: E402

# Allow nested Claude CLI invocation
for env_key in ["CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"]:
    os.environ.pop(env_key, None)

KB_DIR = WIKI_ROOT / "kb"
# The external-source directory. `kb_news` was the name of a PRIVATE pipeline
# the bundle was extracted from — it means nothing to anyone else, and a
# sanitized public bundle should not carry a stranger's project name as a
# directory contract. `kb_sources/` is the name now; the old one is still
# accepted so an existing deployment keeps working, and KB_SOURCE_DIR overrides
# both.
def _kb_source_dir():
    explicit = os.environ.get("KB_SOURCE_DIR")
    if explicit:
        return Path(explicit).expanduser()
    for name in ("kb_sources", "kb_news"):
        candidate = BUNDLE_ROOT / name
        if candidate.is_dir():
            return candidate
    return BUNDLE_ROOT / "kb_sources"


KBNEWS_DIR = _kb_source_dir()
PROMPT_PATH = BUNDLE_ROOT / "cron" / "prompts" / "wiki-compile-kb.md"
CRON_LOG_DIR = BUNDLE_ROOT / "cron" / "logs"

DATE = datetime.now().strftime("%Y-%m-%d")


def get_processed_files() -> set[str]:
    """Return the set of already-processed KB source files from .processed.json.

    Failed files are simply never recorded (no (ERROR) marker needed anymore),
    so they are retried on the next run.
    """
    return state_get("compile_kb", "processed")


def find_new_files(processed: set[str]) -> list[Path]:
    """Find new/unprocessed files in the knowledge-news directory."""
    sources = []
    for subdir in ["articles", "plans", "proposals"]:
        src_dir = KBNEWS_DIR / subdir
        if not src_dir.exists():
            continue
        for f in sorted(src_dir.glob("*.md")):
            rel = f"{subdir}/{f.name}"
            if rel in processed:
                continue
            # KB Update (03:00) may still be writing the file — anything fresher
            # than 5 minutes is skipped WITHOUT marking it processed (the next
            # run will pick it up once it has settled).
            try:
                if time.time() - f.stat().st_mtime < 300:
                    continue
            except OSError:
                continue
            sources.append(f)
    return sources


def read_existing_pages() -> dict[str, str]:
    """Read existing wiki pages for context."""
    pages = {}
    for subdir in ["concepts", "tools", "people"]:
        d = KB_DIR / subdir
        if not d.exists():
            continue
        for f in d.glob("*.md"):
            # errors="replace" (as in wiki-compile-sessions.py): one page with a
            # stray non-UTF-8 byte would otherwise raise before the first article
            # is touched, so the whole nightly compile dies and nothing is marked
            # processed.
            pages[f.stem] = f.read_text(encoding="utf-8", errors="replace")
    return pages


def compile_article(article_path: Path,
                    existing_pages: dict[str, str],
                    prompt: str) -> tuple[list[dict] | None, str]:
    """Call the LLM to compile one article into wiki pages → (changes, kind).

    `changes` is None when the article could not be compiled, and `kind` (an
    LLMResult kind) says whether a retry can help — or "gone": the file is no
    longer there, and there is nothing to compile.
    """
    try:
        article_text = article_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        # Gone between find_new_files() and here (the KB Update writer may still
        # be mutating the source directory). Not a failure of this run: it
        # failed the run, and the monitor paged for a state that clears itself.
        return None, "gone"
    except OSError as e:
        # Locked or unreadable. Not marked processed, retried next run — and not
        # counted against the ceiling; the run fails, so it is seen.
        print(f"  ERROR compile-kb {article_path.name}: cannot read it ({e})",
              file=sys.stderr)
        return None, "transient"
    except UnicodeDecodeError as e:
        # A source saved in the system ANSI code page — a real case on Windows.
        # It fails the same way every night, so it counts towards the ceiling.
        #
        # This branch returned a bare None into a caller that unpacks two
        # values, so the "one failed article" the comment promised was a
        # TypeError that took the whole run down: no ledger record, no
        # heartbeat, and every other article of the night unprocessed.
        print(f"  ERROR compile-kb {article_path.name}: not valid UTF-8 ({e}) — "
              f"re-save it as UTF-8", file=sys.stderr)
        return None, "deterministic"

    existing_list = ", ".join(sorted(existing_pages.keys())[:100])

    article_rel_path = article_path.relative_to(KBNEWS_DIR)
    full_prompt = f"""{prompt}

---

## Existing pages (check before creating new ones):
{fence("kind=existing-page-names", existing_list)}

## Article to process:
{fence(f"kind=article file={article_rel_path}", masked(article_text))}

---

Answer STRICTLY in JSON format (array of objects):
[
  {{
    "path": "kb/concepts/Name.md",
    "action": "create" or "append",
    "content": "full page text (if create) or appendable text (if append)"
  }}
]

JSON only, no markdown wrapper, no commentary."""

    res = llm_call_ex(full_prompt, timeout=600)
    if not res.text:
        return None, res.kind
    # parse_llm_json_result handles fenced output, broken escapes and truncation,
    # and — crucially — reports whether the answer PARSED separately from whether
    # it was empty. The prompt explicitly allows `[]` for "no entity here"; a
    # local string comparison used to decide that, and it was stricter than the
    # parser, so `[ ]` with a space read as a permanent failure and the article
    # was re-sent every night forever.
    parsed_ok, result = parse_llm_json_result(res.text)
    if parsed_ok:
        source_sha256 = hashlib.sha256(article_text.encode("utf-8")).hexdigest()
        result = [{**change, "_source_sha256": source_sha256}
                  if isinstance(change, dict) else change for change in result]
        return result, "ok"
    return None, "deterministic"


def apply_changes(changes: list[dict], existing_pages: dict[str, str],
                  article_rel: str, *, dry_run: bool = False, on_preview=None,
                  source_sha256: str | None = None) -> tuple[list[str], list[str]]:
    """Apply changes: handle frontmatter + source tracking for create/append.

    Returns (created, rejected). A rejected change used to disappear silently
    whenever a sibling change applied — the article was then marked processed
    and the dropped entity never came back. The caller must not finalize the
    article while `rejected` is non-empty.
    """
    created = []
    rejected: list[str] = []

    def reject(change, reason, rel_path=""):
        rejected.append(f"{reason}: {rel_path}")
        if not dry_run:
            source_rel = article_rel.split("/", 1)[-1]
            quarantine_change(change, reason, kind="kb", source=KBNEWS_DIR / source_rel,
                              source_rel=source_rel, target_rel=rel_path,
                              blind=True, source_sha256=change.get("_source_sha256", source_sha256)
                              if isinstance(change, dict) else source_sha256)

    for change in changes:
        if not isinstance(change, dict):
            reject(change, "non-dict entry")
            continue
        raw_path = change.get("path", "")
        rel_path = normalize_wiki_path(raw_path) if isinstance(raw_path, str) else ""
        action = change.get("action", "create")
        content = change.get("content", "")

        if not rel_path or not isinstance(content, str) or not content:
            reject(change, "unusable path/content")
            continue

        # The session compiler pins writes to its own project; this one is the
        # KB curator, so kb/ is the whole of its namespace and anything else
        # (e.g. projects/...) is a model error or an injected instruction.
        if not rel_path.startswith("kb/"):
            # ensure_ascii=False: the file is for a person to read, and every
            # non-Latin letter came out as a \uXXXX escape.
            print(f"  WARN compile-kb: rejected out-of-scope path {rel_path}", file=sys.stderr)
            reject(change, "path-outside-kb", rel_path)
            continue

        try:
            full_path = checked_target(rel_path, "", "kb")
        except (OSError, ValueError):
            reject(change, "unsafe target", rel_path)
            continue

        content = strip_leading_frontmatter(content)

        existing_fm, existing_body = read_page(full_path)

        if full_path.exists():
            # The prompt only ever shows page NAMES, never bodies, so the model
            # cannot have judged what a non-append action would overwrite. An
            # existing target therefore always appends — a stray action:create
            # on a live page used to be a silent full-body replace.
            #
            # Through append_fragment (utils), the SAME implementation
            # compile-sessions uses. This branch used to glue the raw answer onto
            # the body with a bare `rstrip() + "\n\n"`, so a kb page got a second
            # H1 and a second set of same-named sections — "two versions of
            # itself", the thing the shared transformers exist to prevent. Its
            # "already there?" test compared the RAW fragment against the body,
            # while write_page stores a normalized one, so it never matched and
            # every re-run appended another copy.
            merged = append_fragment(existing_body, content, DATE)
            if merged == existing_body:
                final_body = existing_body
                label = "skipped"
            else:
                final_body = merged
                label = "appended" if action == "append" else "appended (forced)"
        else:
            final_body = content
            label = "created"

        # src_hash intentionally omitted: the only consumer (source_already_processed)
        # is dead code — dedup is done via state (.processed.json), not per-page hashes.
        #
        # Pages compiled before provenance named the real directory carry the
        # same article as `kb_news/<rel>`, whatever was read. The rel part is the
        # same, so that entry is renamed rather than joined by a second one.
        legacy = "kb_news/" + article_rel.split("/", 1)[-1]
        new_fm = add_source_to_frontmatter(
            existing_fm,
            src_path=article_rel,
            aliases=(legacy,) if legacy != article_rel else (),
        )
        try:
            if dry_run:
                if on_preview is not None:
                    on_preview(rel_path, render_page(full_path, new_fm, final_body))
            else:
                write_page(full_path, new_fm, final_body)
        except OSError:
            reject(change, "write failed", rel_path)
            continue
        created.append(f"{label}: {rel_path}")

        page_name = Path(rel_path).stem
        if not dry_run:
            existing_pages[page_name] = final_body

    return created, rejected


def update_log(article_rel: str, changes: list[str]):
    """Record processed items in log.md when the journal is writable."""
    entry = f"- [compile-kb] processed: {article_rel} → {', '.join(changes)}\n"
    try:
        with open(LOG_MD, "a", encoding="utf-8") as f:
            f.write(entry)
    except OSError as exc:
        print(f"  WARNING: wiki log not written for {article_rel}: {exc}", file=sys.stderr)


def replay_source(rel: str) -> Path:
    if not re.fullmatch(r"(?:articles|plans|proposals)/[^/\\:]+\.md", rel):
        raise ValueError("use a relative article path such as articles/example.md")
    source = KBNEWS_DIR / rel
    if source.resolve() != KBNEWS_DIR.resolve() / rel or not source.is_file():
        raise ValueError("selected article is missing or redirected")
    return source


def preview_article(rel: str, plan: Path) -> int:
    source = replay_source(rel)
    if is_dry_run():
        print(f"WOULD compile {rel}")
        return 0
    if plan.exists() or plan.is_symlink():
        raise ValueError("select a new preview file")
    if any(plan.resolve().is_relative_to(root.resolve()) for root in (WIKI_ROOT, KBNEWS_DIR)):
        raise ValueError("choose a preview file outside the wiki and KB source directories")
    snapshot = fingerprint(source)
    existing = read_existing_pages()
    changes, kind = compile_article(source, existing, PROMPT_PATH.read_text(encoding="utf-8"))
    if changes is None:
        raise ValueError(f"article could not be compiled ({kind})")
    if fingerprint(source) != snapshot:
        raise ValueError("article changed during compilation")
    pages = {}

    def preview(path, text):
        if path in pages:
            raise ValueError(f"compiler returned multiple changes for {path}")
        pages[path] = {"before_sha256": fingerprint(checked_target(path, "", "kb")),
                       "after": text}

    with page_lock():
        actions, rejected = apply_changes(changes, existing, f"{KBNEWS_DIR.name}/{rel}",
                                          dry_run=True, on_preview=preview)
        if rejected:
            raise ValueError(f"article contains {len(rejected)} rejected change(s)")
        if plan.exists() or plan.is_symlink():
            raise ValueError("the preview file was created during compilation")
        atomic_write_text(plan, json.dumps({"article": rel, "source_sha256": snapshot, "pages": pages},
                                           ensure_ascii=False, indent=2))
    for action in actions:
        print(masked(action))
    print(f"Preview: {len(pages)} page(s) in {plan}")
    return 0


def apply_article_preview(plan: Path) -> int:
    if is_dry_run():
        raise ValueError("dry-run policy is active")
    record = json.loads(plan.read_text(encoding="utf-8"))
    rel = record["article"]
    source = replay_source(rel)
    pending = []
    with page_lock():
        if fingerprint(source) != record["source_sha256"]:
            raise ValueError("source changed since preview")
        for path, change in record["pages"].items():
            target = checked_target(path, "", "kb")
            before = fingerprint(target)
            after = change["after"]
            if before == hashlib.sha256(after.encode("utf-8")).hexdigest():
                continue  # Recover an interrupted apply.
            if before != change["before_sha256"]:
                raise ValueError(f"target changed since preview: {path}")
            pending.append((target, after))
        for target, after in pending:
            atomic_write_text(target, after)
        if not state_add("compile_kb", "processed", [rel]):
            raise OSError("pages written but processing marker could not be recorded")
    print(f"Applied reviewed article {rel}: {len(pending)} page(s) written")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--article", help="select one KB article by its relative path")
    mode.add_argument("--apply-preview", type=Path, help="apply one saved KB preview locally")
    parser.add_argument("--preview", type=Path, help="save a proposed page update for --article")
    parser.add_argument("--dry-run", "--no-llm", dest="dry_run", action="store_true")
    args = parser.parse_args(argv)
    if args.preview and not args.article:
        parser.error("--preview requires --article")
    if args.article and not args.preview and not args.dry_run:
        parser.error("--article requires --preview or --dry-run")
    if args.apply_preview and args.dry_run:
        parser.error("--apply-preview cannot be used with --dry-run")
    try:
        if args.article:
            if args.dry_run:
                replay_source(args.article)
                print(f"WOULD compile {args.article}")
                return 0
            return preview_article(args.article, args.preview)
        if args.apply_preview:
            return apply_article_preview(args.apply_preview)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    # ONE terminal ledger record per run (cron/runs.py), a crash included — a
    # record written at the end was never written by a run that raised first.
    with terminal_record("ClaudeWikiCompileKB", delivery="n/a") as rec, page_lock():
        return _compile_kb(rec)


def _compile_kb(rec: dict) -> int:
    CRON_LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = CRON_LOG_DIR / f"wiki-compile-kb_{DATE}.log"

    def log(msg):
        # Best effort, like wiki-flush-sessions' log(): a locked or unwritable
        # log file must not take the compile down between two articles.
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line)
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError as exc:
            print(f"  (log not written: {exc})", file=sys.stderr)

    def mark_processed(rel: str) -> None:
        # state_add reports a marker it could not write (see utils.state_add).
        if not state_add("compile_kb", "processed", [rel]):
            log(f"  WARNING: {rel} NOT marked processed (state lock busy) — "
                f"expect it to be compiled, and billed, again next run")

    log(f"=== Wiki Compile KB {DATE} ===")
    for line in config_report():
        log(f"  cfg | {line}")

    # Source dir is optional — the bundle ships without one (the
    # transcript-ingest pipeline that filled it is not included). If you don't
    # wire up your own source, just keep this task disabled in registry.yaml.
    if not KBNEWS_DIR.exists():
        log(f"No source directory at {KBNEWS_DIR} — nothing to compile, exiting.")
        rec.update(useful_items=None, note="no KB source dir")
        return 0

    processed = get_processed_files()
    log(f"Already processed: {len(processed)} files")

    new_files = find_new_files(processed)
    log(f"New files: {len(new_files)}")

    if not new_files:
        log("Nothing to process. Exiting.")
        rec.update(useful_items=None, note="no new source files")
        return 0

    if is_dry_run():
        log("DRY RUN — files that WOULD be compiled (no LLM, no writes):")
        for f in new_files:
            log(f"  {str(f.relative_to(KBNEWS_DIR)).replace(chr(92), '/')}")
        log(f"DRY RUN — {len(new_files)} file(s), no state changes.")
        return 0

    existing_pages = read_existing_pages()
    log(f"Existing wiki pages: {len(existing_pages)}")
    prompt = PROMPT_PATH.read_text(encoding="utf-8")

    total_created = 0
    hard_failure = False
    def give_up(rel: str, kind: str, payload: str) -> bool:
        # The bundle's one give-up rule: counts `deterministic` failures, ignores
        # `transient` and `config` ones.
        return give_up_after_repeated_failure(
            section="compile_kb", marker=rel, label=rel, kind=kind,
            payload=payload,
            finding_title=f"compile-kb gave up on {rel}",
            finding_context="`cron/wiki/wiki-compile-kb.py` (retry ceiling, WIKI_RETRY_LIMIT)",
            finding_what=(f"The KB source `{rel}` failed the same way on every "
                          f"attempt — it could not be read as UTF-8, the model's "
                          f"answer could not be used, or a path in it was "
                          f"rejected. It is now marked processed so the nightly "
                          f"run stops paying for it."),
            finding_proposal=("Read the quarantined payload in `cron/logs/rejected/` "
                              "and the run log. Usually the source is not UTF-8 or "
                              "too large for the provider, or the prompt asks for a "
                              "path shape `normalize_wiki_path` refuses."),
            log=log)

    for i, article_path in enumerate(new_files):
        rel = str(article_path.relative_to(KBNEWS_DIR)).replace("\\", "/")
        log(f"[{i+1}/{len(new_files)}] Processing: {rel}")

        changes, kind = compile_article(article_path, existing_pages, prompt)
        if kind == "gone":
            log("  → gone since the listing — skipped (nothing to compile)")
            continue
        if changes is not None and not changes:
            # Valid empty result: the model read the article and found no entity
            # worth a page. That is a successful no-op — mark it processed so it
            # isn't re-sent every night (the failure path is `changes is None`).
            mark_processed(rel)
            update_log(rel, ["(no entities)"])
            log("  → 0 entities extracted (valid empty result) — marked processed")
        elif changes:
            # The directory actually read. A hardcoded `kb_news/` stamped every
            # page's provenance with the private pipeline's name that
            # _kb_source_dir exists to stop requiring — whatever was read.
            try:
                applied, rejected = apply_changes(changes, existing_pages,
                                                  f"{KBNEWS_DIR.name}/{rel}")
            except OSError as e:
                # A page that cannot be written (a full disk, permissions, a file
                # a sync client holds) used to end the run: the rest of the batch
                # and its terminal record were lost. Not marked processed — the
                # pages already written are re-applied as `skipped` — and not
                # counted toward give_up: nothing says the answer is at fault.
                hard_failure = True
                print(f"  ERROR compile-kb {rel}: a page could not be written ({e})",
                      file=sys.stderr)
                log("  → ERROR: write failed — retried next run")
                update_log(rel, ["(ERROR: write failed)"])
                continue
            if any(reason.startswith("write failed:") for reason in rejected):
                # I/O failures are retryable, including after some siblings succeeded.
                hard_failure = True
                log("  → ERROR: write failed — retried next run")
                update_log(rel, ["(ERROR: write failed)"])
                continue
            # Save the dropped payload for inspection BEFORE we mark it processed
            # (deterministic rejection is still recorded so it won't loop forever).
            if not applied:
                quarantine_raw(rel, "all-paths-rejected", str(changes))
            elif rejected:
                # Partial rejection: siblings applied, so the article used to be
                # marked processed and the rejected entities were lost for good.
                quarantine_raw(rel, "partially-rejected", "\n".join(rejected))
                print(f"  ERROR compile-kb {rel}: {len(rejected)} of {len(changes)} "
                      f"changes rejected — quarantined", file=sys.stderr)
                hard_failure = True
            # State (.processed.json) is the dedup source of truth; update_log
            # keeps the human-readable journal in log.md.
            #
            # NOT marked when siblings applied but something was rejected: that
            # is the case apply_changes' contract is about. Re-applying the
            # applied siblings is idempotent (an unchanged body is "skipped"),
            # so the retry costs one LLM call and can still recover the dropped
            # entity, whereas finalizing here loses it for good. The all-rejected
            # case IS marked — it is deterministic and would loop forever.
            #
            # The retry had no ceiling, though: a model that names one bad path
            # next to good ones does so every night, and the article was re-sent
            # forever. A rejection is a deterministic failure, and it now counts.
            if applied and rejected:
                if give_up(rel, "deterministic", "\n".join(rejected)):
                    mark_processed(rel)
                else:
                    print(f"  compile-kb {rel}: NOT marked processed — retry can still "
                          f"recover the {len(rejected)} rejected change(s)", file=sys.stderr)
            else:
                mark_processed(rel)
            if applied:
                update_log(rel, applied)
                # Pages actually written. A `skipped` change (its fragment already
                # on the page) wrote nothing, and counting it made a run of pure
                # replays a green, useful one in the ledger.
                written = [a for a in applied if not a.startswith("skipped:")]
                total_created += len(written)
                log(f"  → {len(written)} changes"
                    + (f" ({len(applied) - len(written)} already on the page)"
                       if len(written) < len(applied) else ""))
            else:
                # changes was non-empty but normalize_wiki_path rejected every
                # path → applied == []. Deterministic: a retry would produce the
                # same result, so we still mark it processed (above) but make
                # noise in the log and stderr instead of silently dropping it.
                hard_failure = True
                update_log(rel, ["(ERROR: 0 applied)"])
                print(f"  ERROR compile-kb {rel}: {len(changes)} changes, 0 applied "
                      f"(all paths rejected by normalize_wiki_path) — content dropped", file=sys.stderr)
                log(f"  → ERROR: 0 applied of {len(changes)} changes — marked processed")
        else:
            # Not recorded in state → retried next run. Journal the failure only.
            #
            # …but not FOREVER. This branch had no ceiling at all: an article
            # whose answer never parsed was re-sent every single night, paying
            # for the same unusable response indefinitely. It now shares the
            # bundle's one give-up rule, which counts `deterministic` failures
            # and ignores `transient` and `config` ones.
            hard_failure = True
            log(f"  → ERROR: compile failed ({kind})")
            update_log(rel, [f"(ERROR: {kind})"])
            if give_up(rel, kind, f"{rel}: compile failed ({kind}) — see the run log"):
                mark_processed(rel)

        if i < len(new_files) - 1:
            llm_pace()

    # kb/index.md is rebuilt by wiki-build-index.py, scheduled after the
    # compile tasks — no duplicate index writer here.
    log(f"=== Total: {total_created} changes across {len(new_files)} files ===")

    # Heartbeat only on a clean run; a compile failure or an all-rejected drop
    # must surface as a non-zero exit for the cron monitor.
    if not hard_failure:
        mark_phase_success("compile-kb")

    # The run's terminal record (written by terminal_record): useful_items =
    # pages actually written, so a run that burned LLM calls and changed nothing
    # is recorded as empty-artifact instead of passing for healthy.
    rec.update(
        process_rc=1 if hard_failure else 0,
        useful_items=total_created,
        note=f"{len(new_files)} source file(s)",
    )
    return 1 if hard_failure else 0


if __name__ == "__main__":
    sys.exit(main())
