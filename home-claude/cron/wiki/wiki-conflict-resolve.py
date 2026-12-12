#!/usr/bin/env python3
"""Merge pages that accumulated two versions of themselves (semantic pass).

The compiler used to append a whole new version of a page under
`## Update (date)` — with its own H1 and its own sections. The source is fixed
(wiki-compile-sessions.py strips the leading H1 and demotes headings), so new
pages like this stop appearing; this script works through what ACCUMULATED.

Why an LLM and not a regex: the versions describe one solution with DIFFERENT
facts, often in different languages ("extracted into push_repo(), 5 test
scenarios" vs "error isolation, protected-branch guard"). Neither is a superset
of the other, so there is nothing to merge mechanically.

PREVIEW by default: writes the result next to the log (`.merged.md`) and does
NOT touch the page. Writing requires --apply — no auto-rewrite of the vault.

Serial, never parallel: every alias goes through one provider key, so parallel
calls are a self-DoS via HTTP 429.

Usage:
  python wiki-conflict-resolve.py --limit 3            # preview 3 pages
  python wiki-conflict-resolve.py --limit 3 --apply    # write them
  python wiki-conflict-resolve.py --apply-preview PATH # apply one reviewed file locally
"""

import argparse
import difflib
import hashlib
import json
import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent / "hooks"))
from utils import (  # noqa: E402
    BUNDLE_ROOT, WIKI_ROOT, WIKI_NON_PAGES, atomic_write_text, is_dry_run,
    llm_call, manifest_broken, project_allowed, read_page, render_page,
)
from untrusted import fence  # noqa: E402
from wiki_recovery import fingerprint, page_lock  # noqa: E402

PROMPT_PATH = BUNDLE_ROOT / "cron" / "prompts" / "wiki-conflict-merge.md"
LOG_DIR = BUNDLE_ROOT / "cron" / "logs"
PREVIEW_DIR = LOG_DIR / "wiki-conflicts"
DATE = datetime.now().strftime("%Y-%m-%d")

log_lines: list[str] = []


def log(msg: str) -> None:
    print(msg)
    log_lines.append(msg)


def strip_code(text: str) -> str:
    # An unfinished fence keeps the rest of the page in code too.
    text = re.sub(r"```.*?(?:```|\Z)", " ", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", " ", text)


def find_collisions() -> list[Path]:
    """Pages holding two versions of themselves.

    Same criterion as wiki-lint.check_version_collision: similar H1s plus an
    independent glue signal (a duplicated section or an `## Update (` header).
    Keeping one criterion matters — otherwise the linter and the resolver
    disagree about what needs fixing.
    """
    out = []
    skip = {".obsidian", "daily", ".pending", ".git"}
    for f in sorted(WIKI_ROOT.rglob("*.md")):
        if any(p in skip for p in f.relative_to(WIKI_ROOT).parts):
            continue
        # WIKI_NON_PAGES, not a fourth private copy of the list: wiki-lint,
        # build-index and utils each carried their own and they had drifted, so
        # the same vault yielded a different page set depending on who asked.
        if f.name in WIKI_NON_PAGES:
            continue
        try:
            body = strip_code(f.read_text(encoding="utf-8", errors="replace"))
        except OSError as e:
            # Deleted, or held by a sync client, between rglob and the read: one
            # page used to end the whole scan.
            print(f"  skipped {f.relative_to(WIKI_ROOT)}: {e}", file=sys.stderr)
            continue
        h1 = [h.lstrip("# ").strip().lower() for h in re.findall(r"^# .+$", body, re.M)]
        if len(h1) < 2:
            continue
        sec: dict[tuple[str, str], int] = {}
        for lvl, title in re.findall(r"^(#{2,}) (.+)$", body, re.M):
            sec[(lvl, title.strip().lower())] = sec.get((lvl, title.strip().lower()), 0) + 1
        appended = any(c > 1 for c in sec.values()) or \
            re.search(r"^##+ Update \(", body, re.M) is not None
        if not appended:
            continue
        if any(difflib.SequenceMatcher(None, h1[i], h1[j]).ratio() >= 0.6
               for i in range(len(h1)) for j in range(i + 1, len(h1))):
            out.append(f)
    return out


def page_allowed(page: Path) -> bool:
    """The privacy gate for a whole page going to the provider.

    `projects/<slug>/…` belongs to a project, and the policy decides
    (project_allowed — a broken manifest denies them all). This script sent
    every colliding page with no gate at all: a project added to skip_projects
    after its pages were compiled still went out whole on the next merge, while
    every collector upstream had stopped reading it. Pages outside `projects/`
    (kb/ and the like) are compiled from the user's own KB inbox — no project's
    data, the same reason compile-kb has no gate.
    """
    parts = page.relative_to(WIKI_ROOT).parts
    if len(parts) >= 3 and parts[0] == "projects":
        return project_allowed(parts[1])
    return True


def merged_is_sane(original: str, merged: str) -> tuple[bool, str]:
    """Checks run BEFORE writing. Silent fact loss is the main risk of merging.

    The model is asked to merge two versions; it may instead "tidy up" the page
    and drop half of it. An empty or stunted answer, or vanished wikilinks, is a
    refusal — not something to write to the vault.
    """
    if not merged.strip():
        return False, "empty model response"
    if not merged.lstrip().startswith("# "):
        return False, "response does not start with '# Heading'"
    h1 = re.findall(r"^# .+$", strip_code(merged), re.M)
    if len(h1) != 1:
        return False, f"result has {len(h1)} H1s instead of one"
    if re.search(r"^##+ Update \(", merged, re.M):
        return False, "result still carries '## Update (…)'"
    # Volume: merging two versions cannot yield text three times shorter.
    if len(merged) < len(original) * 0.35:
        return False, (f"result is 3x shorter than the source "
                       f"({len(merged)} vs {len(original)}) — fact loss is likely")
    lost = set(re.findall(r"\[\[([^\]|]+)", original)) - set(re.findall(r"\[\[([^\]|]+)", merged))
    if lost:
        return False, f"lost wikilinks: {sorted(lost)[:4]}"

    # Numbers are the densest form of fact, and exactly the one that vanishes
    # silently. Measured: one merge dropped a whole thresholds table while
    # passing both the wikilink check (links survived) and the length check
    # (85% of the original). Without this check the semantic pass eats facts.
    # Code is NOT stripped: a number inside ``` is just as much a fact (a
    # threshold, a version, a limit), and the model legitimately moves text into
    # a code block while merging. Counting via strip_code rejected a good merge
    # whose "10-15 slides" had moved into a fenced block and looked lost.
    def numbers(t: str, drop_update_headers: bool = False) -> set[str]:
        if drop_update_headers:
            # The date in `## Update (2026-06-13)` is not a fact of the page but
            # a service header the merge is REQUIRED to remove. Counting it
            # punished the model for following the instruction.
            t = re.sub(r"^#{2,}\s*Update\s*\([^)]*\)\s*$", " ", t, flags=re.M)
        return set(re.findall(r"\d+(?:[.,]\d+)?", t))
    # Compared as NORMALIZED numbers: `2026-06-13` and `2026-6-13` are the same
    # date, and a merge that reformats one used to be rejected for "losing" a
    # number it had simply rewritten.
    def norm(ns: set[str]) -> set[Decimal]:
        return {Decimal(n.replace(",", ".")) for n in ns}
    lost_nums = norm(numbers(original, drop_update_headers=True)) - norm(numbers(merged))
    if lost_nums:
        return False, f"lost numbers (likely a table/thresholds): {sorted(map(str, lost_nums))[:6]}"

    # Table rows are the second form the model likes to "tidy" into prose.
    def rows(t: str) -> int:
        return len([ln for ln in t.split("\n") if ln.strip().startswith("|")])
    if rows(merged) < rows(original):
        return False, f"table rows disappeared ({rows(original)} → {rows(merged)})"
    return True, ""


def preview_path(rel: str) -> Path:
    parts = rel.removesuffix(".md").split("/")
    name = "__".join(part.replace("%", "%25").replace("__", "%5F%5F") for part in parts)
    return PREVIEW_DIR / (name + ".merged.md")


def apply_preview(preview: Path) -> None:
    if preview.is_symlink():
        raise ValueError("the preview is a link")
    preview = preview.resolve()
    preview.relative_to(PREVIEW_DIR.resolve())
    if not preview.name.endswith(".merged.md"):
        raise ValueError("select a .merged.md preview")
    receipt_path = preview.with_suffix(".json")
    if receipt_path.is_symlink():
        raise ValueError("the preview receipt is a link")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    page = WIKI_ROOT / receipt["path"]
    rel = page.resolve().relative_to(WIKI_ROOT.resolve())
    if (rel.as_posix() != receipt["path"] or preview != preview_path(rel.as_posix()).resolve()
            or manifest_broken()
            or not page_allowed(page) or not page.is_file()):
        raise ValueError("preview target is unavailable or denied")
    after = preview.read_bytes()
    if hashlib.sha256(after).hexdigest() != receipt["preview_sha256"]:
        raise ValueError("preview changed since it was generated")
    with page_lock():
        before = fingerprint(page)
        if before == receipt["preview_sha256"]:
            print(f"Already applied: {rel.as_posix()}")
            return
        if before != receipt["page_sha256"]:
            raise ValueError("source page changed since preview")
        atomic_write_text(page, after.decode("utf-8"))
    print(f"Applied reviewed merge: {rel.as_posix()}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=3)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="generate and apply new merges")
    mode.add_argument("--apply-preview", type=Path, help="apply one saved .merged.md file without an LLM")
    ap.add_argument("--dry-run", "--no-llm", dest="dry_run", action="store_true",
                    help="list the pages that WOULD be merged; make no LLM call")
    args = ap.parse_args(argv)
    if args.limit < 1:
        ap.error("--limit must be at least 1")

    # `dry_run_until` promises the same brake on EVERY phase, and this script —
    # which sends whole pages to a provider — was the one that ignored it.
    dry = args.dry_run or is_dry_run()
    if args.apply_preview:
        try:
            if dry:
                raise ValueError("dry-run policy is active")
            apply_preview(args.apply_preview)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        return 0

    if not PROMPT_PATH.exists():
        print(f"ERROR: prompt not found: {PROMPT_PATH}", file=sys.stderr)
        return 1
    prompt_tpl = PROMPT_PATH.read_text(encoding="utf-8")
    found = find_collisions()
    pages = [f for f in found if page_allowed(f)]
    log(f"=== WikiConflictResolve {DATE} ===")
    if len(pages) < len(found):
        log(f"withheld by the privacy policy: {len(found) - len(pages)} page(s)")
    log(f"pages holding two versions: {len(pages)}; taking {min(args.limit, len(pages))}")
    if len(pages) > args.limit:
        # Explicitly, not silently: a truncated batch must not read as "all done".
        log(f"CAPPED by --limit: {len(pages) - args.limit} pages left untouched")

    if dry:
        for f in pages[:args.limit]:
            try:
                body = f.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                log(f"  skipped {f.relative_to(WIKI_ROOT).as_posix()}: {exc}")
                continue
            log(f"  WOULD MERGE {f.relative_to(WIKI_ROOT).as_posix()} "
                f"({len(body)} chars, ~{len(body) // 4} tokens)")
        log("DRY RUN — no LLM call, nothing written.")
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        atomic_write_text(LOG_DIR / f"wiki-conflict-resolve_{DATE}.log",
                          "\n".join(log_lines) + "\n")
        return 0

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    ok = failed = 0
    try:
        for f in pages[:args.limit]:
            rel = f.relative_to(WIKI_ROOT).as_posix()
            if f.resolve() != WIKI_ROOT.resolve() / rel:
                log(f"  SKIP {rel}: redirected path")
                continue
            before_sha = fingerprint(f)
            fm, body = read_page(f)
            # FENCED, like every other prompt in the bundle. This was the one place
            # a whole page — attacker-influenced text, since a page is compiled out
            # of session transcripts — was interpolated into an instruction with no
            # boundary at all.
            prompt = (prompt_tpl.replace("{PAGE_NAME}", f.name)
                      .replace("{PAGE_BODY}", fence(f"kind=wiki-page file={f.name}", body)))

            merged = llm_call(prompt, timeout=300)
            if not merged:
                log(f"  FAIL {rel}: no LLM response")
                failed += 1
                continue
            merged = re.sub(r"^\s*```(?:markdown)?\s*", "", merged)
            merged = re.sub(r"\s*```\s*$", "", merged).strip() + "\n"

            sane, why = merged_is_sane(body, merged)
            if not sane:
                log(f"  FAIL {rel}: {why}")
                failed += 1
                continue

            # Named after the page's PATH, not its stem: the same stem in two
            # projects is normal (setup, overview), and the second preview
            # overwrote the first.
            if fingerprint(f) != before_sha:
                log(f"  FAIL {rel}: source page changed during generation")
                failed += 1
                continue
            preview = preview_path(rel)
            rendered = render_page(f, fm, merged)
            atomic_write_text(preview, rendered)
            receipt = {"path": rel, "page_sha256": before_sha,
                       "preview_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest()}
            atomic_write_text(preview.with_suffix(".json"), json.dumps(receipt))
            if args.apply:
                try:
                    apply_preview(preview)
                except (OSError, ValueError) as e:
                    # A full disk, permissions, a file locked by an editor: one
                    # page must not stop the rest of the batch.
                    log(f"  FAIL {rel}: could not write: {e}")
                    failed += 1
                    continue
                log(f"  MERGED {rel}: {len(body)} → {len(merged)} chars")
            else:
                log(f"  PREVIEW {rel}: {len(body)} → {len(merged)} chars → {preview}")
            ok += 1

        log(f"done: ok={ok} failed={failed} "
            f"({'WRITTEN' if args.apply else 'preview only, write with --apply'})")
    finally:
        # The log is the only list of the pages an --apply run has already
        # rewritten, so it is written even when the loop dies half-way.
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        atomic_write_text(LOG_DIR / f"wiki-conflict-resolve_{DATE}.log",
                          "\n".join(log_lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
