#!/usr/bin/env python3
"""Keep each project's AGENTS.md in sync with its CLAUDE.md — and fix the drift.

Two files describe the same project to two different agents: CLAUDE.md for
Claude Code, AGENTS.md for everything else (Codex, Cursor, Aider). They drift
the moment you edit one and not the other, and the drift is invisible until an
agent acts on a stale path or a renamed command.

The job runs weekly and does three things:

1. Asks the LLM what diverged.
2. Throws out the claims it can disprove mechanically. "X is missing from
   AGENTS.md" is checkable with a grep, and models get it wrong often enough
   that this matters — one run rejected 5 of 12 items, an entire file pair's
   worth of pure invention.
3. Fixes what survives, by editing AGENTS.md through narrow old/new
   replacements. Only the leftovers it could not apply are written to
   FINDINGS.md for a human.

Set `projects_root` in bundle.local.yaml to point at your working copies;
without it the job no-ops. Projects denied by the privacy policy are skipped —
their CLAUDE.md never reaches the provider.

Writes one terminal record to cron/logs/runs-<year>.jsonl (see cron/runs.py), and
exits 1 when it had projects to check but could not examine a single one —
"verified nothing" must not be indistinguishable from "everything is in sync"
for a job that edits files unattended.

Schedule: weekly.
"""

# Declared I/O for scripts/check-io-matrix.py, which fails when this line and
# the table in docs/cron-architecture.md disagree. The code is the source; the
# doc reflects it. Keep it honest — it is what people read to decide whether to
# enable this task.
# bundle-io: offbox=the FULL CLAUDE.md and AGENTS.md of every allowed project -> LLM provider money=tokens writes=AGENTS.md + FINDINGS.md in your working copies
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
# ONE writer for FINDINGS.md (utils). This file used to carry its own
# has_open_drift_finding / append_to_findings pair, and the two copies had
# already drifted from each other over where an entry goes when the file's
# header is non-standard.
from utils import (  # noqa: E402
    BUNDLE_ROOT,
    PROJECTS_ROOT,
    append_finding as file_finding,
    atomic_write_text,
    finding_is_open,
    is_dry_run,
    llm_call,
    manifest_broken,
    masked,
    parse_llm_json,
    policy_summary,
    strip_edge_fences,
    working_copy_allowed,
)
from untrusted import fence  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runs import terminal_record  # noqa: E402

LOG_DIR = BUNDLE_ROOT / "cron" / "logs"

# The fix step edits files, so it is worth a stronger model than the detection
# pass — but only if you have one: unset means "same model as everything else".
# Weigh it against your provider's quota, since this fires only on real drift.
FIX_MODEL = os.environ.get("AGENTS_SYNC_FIX_MODEL") or None

PROMPT_TEMPLATE = """You are auditing two instruction files for consistency.

Project: {project}

File A — CLAUDE.md (for Claude Code; may hold Claude-specific things — skills,
hooks, slash commands — and that is fine):
```markdown
{claude_md}
```

File B — AGENTS.md (for any AI agent: Codex, Cursor, Aider; holds shared rules
and entry points, without Claude-only features):
```markdown
{agents_md}
```

IMPORTANT — AGENTS.md is deliberately a compact pointer file (15-40 lines). It
does NOT duplicate CLAUDE.md. Full rules, detailed docs, code style and
directory descriptions stay in CLAUDE.md. AGENTS.md carries only a short
project description, links to key files, project-specific gotchas and entry
points.

So do NOT report as drift:
- documentation missing from AGENTS.md that CLAUDE.md covers in full
- Claude-specific features missing from AGENTS.md
- AGENTS.md simply being terser

Report ONLY:
- stale or contradictory data in AGENTS.md (old paths, removed services,
  renamed commands)
- references in AGENTS.md to files that no longer exist or were renamed
- forgotten entry points: new key services, credentials, commands or files that
  appeared in CLAUDE.md and are not mentioned in AGENTS.md even as a link

Answer in markdown, terse, bullets only:

```
### CRITICAL_MISSING_IN_AGENTS
- <item>

### OUTDATED_IN_AGENTS
- <item>

### CONTRADICTIONS
- <item>
```

Skip a section that has no items. If there is no drift at all, answer with
exactly one word: OK
"""

FIX_PROMPT_TEMPLATE = """You are editing the AGENTS.md of project {project} to
bring it in line with CLAUDE.md.

Source of truth — CLAUDE.md:
```markdown
{claude_md}
```

File to edit — AGENTS.md:
```markdown
{agents_md}
```

Confirmed drift to resolve:
{report}

Return ONLY a JSON array, one object per drift item:

[
  {{"item": "<the drift item in 3-6 words>",
    "old": "<exact snippet of the current AGENTS.md to replace>",
    "new": "<what to replace it with>"}},
  {{"item": "<an item you cannot fix>",
    "skip_reason": "<why the edit is impossible or unnecessary>"}}
]

Hard rules:
- `old` is a VERBATIM copy of a snippet of AGENTS.md, including newlines and
  indentation, and it MUST occur EXACTLY ONCE in the file. If a line is short
  and not unique, include the neighbouring line with it.
- To ADD a line to a list or table, put an existing neighbouring line in `old`
  and repeat it in `new` together with the added line.
- Edits are minimal and surgical. Do not rewrite sections, do not restyle, do
  not touch anything outside the listed drift.
- AGENTS.md is a compact pointer file. Do not move detailed documentation into
  it from CLAUDE.md — entry points only.
- Write in the same language as the surrounding text of AGENTS.md.
- If an item cannot be fixed, return `skip_reason` for it. Never invent an `old`.
- No prose outside the JSON array.
"""

# What must never be carried from CLAUDE.md into the AGENTS.md of a repo with a
# public remote: private addresses, internal hosts, key formats. An edit that
# trips this is not applied — it goes to FINDINGS.md for a human instead.
#
# The shapes come from cron/lib/secret_shapes.py, the same table behind the
# commit guard and mask_secrets. This gate used to carry its own list and knew
# nothing about AKIA keys, JWTs, `ccr-…` or Telegram bot tokens — so the one
# job in the bundle that WRITES to other people's repositories had the weakest
# of the three detectors.
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from secret_shapes import leak_regex  # noqa: E402

PUBLIC_LEAK_RE = leak_regex()

_MISSING_SECTION = "CRITICAL_MISSING_IN_AGENTS"
_IDENT_RE = re.compile(r"`([^`]+)`")


def log(msg: str, log_path: Path):
    line = f"[{date.today().isoformat()}] {msg}"
    print(line)
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as e:
        print(f"log write failed: {e}", file=sys.stderr)


def read_file(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"  ERROR reading {path}: {e}", file=sys.stderr)
        return None


def detect_newline(path: Path) -> str:
    """The line ending the file is stored with.

    `write_text` translates `\\n` to `os.linesep`, which on Windows rewrites an
    LF file to CRLF in full: a two-line edit then shows up as a whole-file diff.
    """
    try:
        raw = path.read_bytes()
    except OSError:
        return "\n"
    crlf = raw.count(b"\r\n")
    return "\r\n" if crlf > raw.count(b"\n") - crlf else "\n"


_PATH_SEP = re.compile(r"[/\\]")
_TAIL2 = re.compile(r"[^/\\]+[/\\][^/\\]+$")


def _path_forms(word: str) -> list[str]:
    """Forms a path may have been written in inside AGENTS.md.

    The model quotes a path as `~/.config/thing.md` while the file spells it
    absolutely; comparing whole strings would miss that, so the tail counts too.
    The tail is the last TWO segments, not the bare basename: `README.md` or
    `.mcp.json` is in almost any AGENTS.md and used to vouch for a real item.
    """
    word = word.rstrip("/\\")
    forms = [word]
    m = _TAIL2.search(word)
    if m and m.group(0) != word:
        forms.append(m.group(0))
    return forms


def _identifiers(token: str) -> list[list[str]]:
    """The identifiers of a backticked fragment, each with its accepted forms.

    A multi-word fragment holding paths (`python scripts/probe.py net/.mcp.json`)
    is a command: every path-like word is checked on its own. Otherwise the tail
    of its last word, found in the file, passed the whole item off as false. A
    fragment with no path (`Sat 07:00`) is compared whole, as before.
    """
    token = token.strip()
    if not token:
        return []
    words = token.split()
    paths = [w for w in words if _PATH_SEP.search(w.rstrip("/\\"))]
    if len(words) > 1 and paths:
        return [_path_forms(p) for p in paths]
    return [_path_forms(token)]


def _is_vacuous(tokens: list[str]) -> bool:
    """True when an item contrasts two values that are in fact identical.

    Models produce "stale `X`, current `\"X\"`" — a difference of quoting, not
    of content.
    """
    if len(tokens) < 2:
        return False
    return len({t.strip().strip("\"'` ") for t in tokens}) == 1


def verify_report(report: str, agents_md: str) -> tuple[str, list[str]]:
    """Drop the claims that can be disproved mechanically.

    Returns (cleaned report, dropped items). Dropped are: "X is missing" when X
    is present in AGENTS.md (a claim about absence is greppable, "stale" is
    not), and any item whose contrasted values are the same.
    """
    dropped: list[str] = []
    out_lines: list[str] = []
    in_missing = False

    for line in report.split("\n"):
        if line.lstrip().startswith("#"):
            in_missing = _MISSING_SECTION in line
            out_lines.append(line)
            continue

        item = line.lstrip()
        if item.startswith(("-", "*")) and "`" in item:
            tokens = _IDENT_RE.findall(item)
            if _is_vacuous(tokens):
                dropped.append(item.lstrip("-* ").strip())
                continue
            if in_missing:
                idents = [i for t in tokens for i in _identifiers(t)]
                # False only when EVERY identifier it names is there.
                if idents and all(
                    any(v in agents_md for v in forms) for forms in idents
                ):
                    dropped.append(item.lstrip("-* ").strip())
                    continue
        out_lines.append(line)

    # A section emptied by the filter would otherwise read as remaining drift.
    cleaned: list[str] = []
    for i, line in enumerate(out_lines):
        if line.lstrip().startswith("#"):
            nxt = next((r for r in out_lines[i + 1:] if r.strip()), "")
            if not nxt or nxt.lstrip().startswith("#"):
                continue
        cleaned.append(line)

    return "\n".join(cleaned).strip(), dropped


# A remote counts as PRIVATE only when it is unmistakably one: loopback, an
# RFC1918 address, a `.local`/`.internal` name, or a plain filesystem path.
# Everything else — Codeberg, sourcehut, a self-hosted Forgejo, a repo with no
# remote at all — is treated as public.
_PRIVATE_REMOTE_RE = re.compile(
    r"(?i)(^|[@/])("
    r"localhost|127\.\d+\.\d+\.\d+|::1"
    r"|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+"
    r"|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+"
    r"|[A-Za-z0-9-]+\.(local|internal|lan|home|test)(:|/|$)"
    r")")


def is_public_repo(project_dir: Path) -> bool:
    """Whether AGENTS.md here could end up published.

    Unknown counts as PUBLIC: the leak gate is only worth having if it fails
    towards caution. That was the intent all along, but the implementation
    inverted it — it listed three hosts and called every other remote private,
    so a Codeberg repo, a self-hosted forge, or a checkout with no remote had
    the gate switched OFF, and an edit carrying a LAN address into AGENTS.md
    would have been written and then committed by the nightly push.
    """
    try:
        res = subprocess.run(
            ["git", "-C", str(project_dir), "remote", "-v"],
            capture_output=True, timeout=20, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    remotes = res.stdout.decode("utf-8", errors="replace").strip()
    if not remotes:
        return True                       # no remote at all — assume it may be pushed
    urls = [ln.split()[1] for ln in remotes.splitlines() if len(ln.split()) > 1]
    if not urls:
        return True
    allowed = {h.strip().lower() for h in
               os.environ.get("SYNC_CHECK_PRIVATE_HOSTS", "").split(",") if h.strip()}

    def private(url: str) -> bool:
        if url.startswith(("/", "./", "../", "file://")) or re.match(r"^[A-Za-z]:[\\/]", url):
            return True
        if _PRIVATE_REMOTE_RE.search(url):
            return True
        return any(host and host in url.lower() for host in allowed)

    # ANY public remote makes the repo public — one private mirror is not a
    # reason to relax the gate.
    return not all(private(u) for u in urls)


_PLACEHOLDER_RE = re.compile(r"[<*{\[]")


def missing_path_dirs(new: str, text: str, roots: tuple[Path, ...]) -> list[tuple[str, str]]:
    """Backticked paths in `new` whose directory exists under none of `roots`.

    The model completes a relative path from CLAUDE.md against the wrong root: a
    correct `dashboard/app/web/static/views/<view>.js` came back as
    `dashboard/static/views/<view>.js`, a directory that does not exist, and the
    edit was applied. Only the directory is checked (the part before the first
    `<…>`/`*`, or before the file name): an edit may name a new file before it
    exists. Not checked: paths the file already holds (this edit did not bring
    them), absolute and remote ones (`/etc/…`, `c:/…`, `host:path`), home paths
    (`~/…`), URLs and environment variables. Returns [(path, directory)].
    """
    bad: list[tuple[str, str]] = []
    for token in _IDENT_RE.findall(new):
        for word in token.split():
            if word in text or not _PATH_SEP.search(word):
                continue
            if word[0] in "/\\~" or any(c in word for c in ":$%@"):
                continue
            head = _PLACEHOLDER_RE.split(word, 1)[0]
            cut = max(head.rfind("/"), head.rfind("\\"))
            if cut <= 0:
                continue
            folder = head[:cut]
            if not any((root / folder).is_dir() for root in roots):
                bad.append((word, folder))
    return bad


def apply_edits(agents_md: str, edits: list[dict], public: bool,
                roots: tuple[Path, ...] = ()) -> tuple[str, list[str], list[str]]:
    """Apply narrow edits to the AGENTS.md text.

    Returns (new text, applied items, unfixed items with a reason). An edit is
    applied only when `old` occurs exactly once; for a public repo `new` must
    also clear the leak gate. With `roots`, an edit that writes in a path into a
    directory that does not exist is refused (missing_path_dirs).
    """
    text = agents_md
    applied: list[str] = []
    failed: list[str] = []

    for edit in edits:
        item = str(edit.get("item") or "").strip() or "(unnamed)"
        if edit.get("skip_reason"):
            failed.append(f"{item} — model could not fix it: {edit['skip_reason']}")
            continue

        old, new = edit.get("old"), edit.get("new")
        if not isinstance(old, str) or not isinstance(new, str) or not old or not new:
            failed.append(f"{item} — edit without old/new")
            continue
        count = text.count(old)
        if count != 1:
            failed.append(f"{item} — `old` occurs {count} times, replacement is ambiguous")
            continue
        if public and PUBLIC_LEAK_RE.search(new):
            failed.append(f"{item} — edit would carry private data into a public repo")
            continue
        broken = missing_path_dirs(new, text, roots) if roots else []
        if broken:
            word, folder = broken[0]
            failed.append(f"{item} — edit writes in the path `{word}`, "
                          f"and there is no directory `{folder}`")
            continue
        text = text.replace(old, new, 1)
        applied.append(item)

    return text, applied, failed


def autofix(project: str, claude_md: str, agents_md: str, report: str,
            agents_path: Path, public: bool) -> tuple[list[str], list[str]]:
    """Resolve the drift by editing AGENTS.md. Returns (applied, unfixed)."""
    # masked(), like every other sink: a rules file routinely quotes the key or
    # token it tells an agent to use, and this job ships TWO of them per project
    # to a provider. The masking only affects the copy that is sent — the edits
    # come back as old/new snippets and are applied to the real text, so a snippet
    # anchored inside a masked region simply fails to match and becomes a finding.
    prompt = FIX_PROMPT_TEMPLATE.format(
        project=project,
        claude_md=fence(f"kind=claude-md project={project}", masked(claude_md)),
        agents_md=fence(f"kind=agents-md project={project}", masked(agents_md)),
        report=report,
    )
    raw = llm_call(prompt, timeout=300, model=FIX_MODEL)
    if not raw:
        return [], ["whole report — the LLM returned no edits"]

    edits = parse_llm_json(raw)
    if not edits:
        return [], ["whole report — the edit response did not parse"]

    # Paths are checked from the project and from projects_root: AGENTS.md may
    # point at a sibling project as `<sibling>/scripts/...`.
    roots = tuple(r for r in (agents_path.parent, PROJECTS_ROOT) if r is not None)
    new_text, applied, failed = apply_edits(agents_md, edits, public, roots)
    if not applied:
        return [], failed

    # Guard against a mangled file: narrow edits cannot cut a quarter of it.
    if len(new_text) < len(agents_md) * 0.75:
        return [], failed + [
            f"all edits discarded — file shrank from {len(agents_md)} to "
            f"{len(new_text)} characters"
        ]
    # ...nor make it half as long again. The shrink check cannot see the opposite
    # failure: a model that "resolves the drift" by pouring CLAUDE.md into what is
    # meant to be a compact pointer file. Such an edit anchors on a unique snippet
    # like any other, so apply_edits passes it — and ClaudeGitPushAll commits it.
    if len(new_text) > len(agents_md) * 1.5:
        return [], failed + [
            f"all edits discarded — file grew from {len(agents_md)} to "
            f"{len(new_text)} characters"
        ]

    # The DIFF goes into the log before the write. `ClaudeGitPushAll` commits and
    # pushes this file the next night, so without a record of what changed the
    # only account of a model editing somebody's repository was the commit it
    # produced — read, if ever, after the fact.
    diff = "".join(difflib.unified_diff(
        agents_md.splitlines(keepends=True), new_text.splitlines(keepends=True),
        fromfile=f"a/{agents_path.name}", tofile=f"b/{agents_path.name}"))
    try:
        (LOG_DIR / f"agents-sync-{project}_{date.today().isoformat()}.diff").write_text(
            diff, encoding="utf-8", errors="replace")
    except OSError:
        pass
    print(diff, file=sys.stderr)

    # The file's OWN line endings, not this machine's: rewriting somebody's
    # CRLF AGENTS.md as LF turns a two-line fix into a whole-file diff, and
    # ClaudeGitPushAll commits it unattended.
    atomic_write_text(agents_path, new_text, detect_newline(agents_path))
    return applied, failed


def finding_title(project: str) -> str:
    """The title utils keys this check's entry on — one per project."""
    return f"CLAUDE.md/AGENTS.md sync drift — {project}"


def has_open_drift_finding(findings_path: Path, project: str) -> bool:
    """True when this check already has an open entry for the project.

    Without it the same unfixable drift is re-filed every week.
    """
    return finding_is_open(findings_path, finding_title(project))


def append_to_findings(findings_path: Path, project: str, report: str) -> bool:
    """File ONE finding about drift this run could not fix. True if written.

    The LLM's diagnosis rides along in the Proposal, inside a `<details>` block
    so a long report does not bury the entries under it. utils.append_finding
    masks every field — the report quotes two whole rules files.
    """
    return file_finding(
        findings_path,
        finding_title(project),
        "weekly sync-check (`cron/agents-md-sync-check.py`)",
        "drift between CLAUDE.md and AGENTS.md that could **not** be resolved "
        "automatically (the rest has already been applied to AGENTS.md).",
        "reconcile by hand, or accept the difference as intentional.\n\n"
        f"<details>\n<summary>LLM diagnosis</summary>\n\n{report}\n</details>",
        priority="P3", project=project)


def is_ok_response(response: str) -> bool:
    """The model's "no drift" answer.

    Besides a bare `OK` the model writes `OK.` and `**OK**`; read as drift,
    such an answer went on to the larger fix call with a report of nothing.

    A section of the prompt's report format is never OK, however the answer
    begins: "OK — except:\\n### CONTRADICTIONS ..." was dropped unread.
    """
    if re.search(rf"^#+\s*({_MISSING_SECTION}|OUTDATED_IN_AGENTS|CONTRADICTIONS)\b",
                 response, re.M):
        return False
    if response == "OK" or response.startswith(("OK\n", "OK ")):
        return True
    first = response.split("\n", 1)[0].strip().strip("*_`").strip()
    return re.fullmatch(r"OK[.!]?", first) is not None


def check_pair(project: str, claude_path: Path, agents_path: Path,
               findings_path: Path, log_path: Path) -> tuple[bool, int, bool | None]:
    """Check one CLAUDE.md / AGENTS.md pair.

    Returns (was a finding filed, items fixed automatically, was the pair
    actually examined). The third value is what separates "checked and found
    nothing" from "never reached the provider": without it a night where every
    project returned LLM_FAIL looked exactly like a clean sweep. It is None
    when there is no pair — no CLAUDE.md, or an AGENTS.md that is only a link
    to it — which is neither: counted as "not
    examined", a projects_root of such folders read as an unreachable LLM.
    """
    if not claude_path.exists():
        log(f"  {project}: SKIP (no CLAUDE.md)", log_path)
        return False, 0, None
    claude_md = read_file(claude_path)
    agents_md = read_file(agents_path)

    if claude_md is None:
        log(f"  {project}: SKIP (CLAUDE.md could not be read)", log_path)
        return False, 0, False
    # There but unreadable (a lock, the permissions) is not missing: it was
    # filed as "AGENTS.md is missing" in a repository that has one.
    if agents_md is None and agents_path.exists():
        log(f"  {project}: SKIP (AGENTS.md could not be read)", log_path)
        return False, 0, False
    if agents_md is None:
        if has_open_drift_finding(findings_path, project):
            log(f"  {project}: MISSING AGENTS.md — finding already open, skip", log_path)
            return False, 0, True
        if is_dry_run():
            log(f"  {project}: DRY RUN — AGENTS.md is missing; would file a finding", log_path)
            return False, 0, True
        log(f"  {project}: MISSING AGENTS.md — CLAUDE.md exists but no counterpart", log_path)
        append_to_findings(findings_path, project,
                           "AGENTS.md is missing while CLAUDE.md exists.")
        return True, 0, True
    # AGENTS.md is a git symlink to CLAUDE.md; with core.symlinks=false it is
    # checked out as a one-line file reading `CLAUDE.md`. One instruction set,
    # nothing to compare — and a "fix" would replace the link with a copy. Sent
    # to the model it read as an empty AGENTS.md, the fix was refused as a
    # balloon, and a drift finding came back every week.
    if agents_path.is_symlink() or agents_md.strip() == claude_path.name:
        log(f"  {project}: SKIP (AGENTS.md is a link to CLAUDE.md)", log_path)
        return False, 0, None

    if is_dry_run():
        # The most invasive task in the bundle — it edits files in OTHER
        # people's repositories and ships both files to a provider — was the one
        # with no preview at all. `--dry-run` (and the `dry_run_until` window,
        # which this script never consulted) now name exactly what would be sent.
        log(f"  {project}: DRY RUN — would send CLAUDE.md ({len(claude_md)} chars) "
            f"+ AGENTS.md ({len(agents_md)} chars), ~{(len(claude_md) + len(agents_md)) // 4} "
            f"tokens; AGENTS.md would NOT be edited", log_path)
        return False, 0, True

    # Both files go in FENCED and MASKED. They are ordinary project
    # documentation, but the answer decides what gets written into somebody's
    # repository, so the instruction has to be able to say "everything inside is
    # data" — and a rules file is one of the likeliest places on disk for a key
    # to be quoted, so key-shaped tokens do not leave the box (WIKI_MASK_SECRETS).
    response = llm_call(
        PROMPT_TEMPLATE.format(
            project=project,
            claude_md=fence(f"kind=claude-md project={project}", masked(claude_md)),
            agents_md=fence(f"kind=agents-md project={project}", masked(agents_md))),
        timeout=300,
    )
    if response is None:
        log(f"  {project}: LLM_FAIL (skipping)", log_path)
        return False, 0, False

    # The prompt SHOWS its answer format inside a ``` fence, so the model often
    # returns `OK` inside one too. Unfenced first: otherwise the run fell through
    # to the drift branch and paid for a second, larger fix call to rewrite a
    # file that was already in sync.
    response = strip_edge_fences(response)
    if is_ok_response(response):
        log(f"  {project}: OK", log_path)
        return False, 0, True

    response, dropped = verify_report(response, agents_md)
    if dropped:
        log(f"  {project}: dropped {len(dropped)} item(s) — present in AGENTS.md:", log_path)
        for item in dropped:
            log(f"      false positive: {item[:160]}", log_path)
    if not response:
        log(f"  {project}: OK (every item turned out to be a false positive)", log_path)
        return False, 0, True

    model_note = f" on {FIX_MODEL}" if FIX_MODEL else ""
    log(f"  {project}: DRIFT detected ({len(response)} chars) — autofix{model_note}", log_path)
    applied, failed = autofix(project, claude_md, agents_md, response,
                              agents_path, is_public_repo(agents_path.parent))
    for item in applied:
        log(f"      FIXED: {item[:160]}", log_path)

    if not failed:
        log(f"  {project}: AUTOFIXED {len(applied)} item(s), no finding filed", log_path)
        return False, len(applied), True

    for item in failed:
        log(f"      UNFIXED: {item[:200]}", log_path)

    if has_open_drift_finding(findings_path, project):
        log(f"  {project}: leftovers remain, finding already open — skip", log_path)
        return False, len(applied), True

    leftover = "### Could not be fixed automatically\n" + "\n".join(
        f"- {item}" for item in failed
    )
    if applied:
        leftover += "\n\n### Fixed automatically in this run\n" + "\n".join(
            f"- {item}" for item in applied
        )
    leftover += "\n\n**Original report:**\n\n" + response
    append_to_findings(findings_path, project, leftover)
    return True, len(applied), True


def main() -> int:
    ap = argparse.ArgumentParser(description="CLAUDE.md ↔ AGENTS.md sync check")
    ap.add_argument("--project", help="check this project only")
    # Register the flags for argparse and --help. The shared is_dry_run()
    # reads sys.argv itself and also honours the manifest's preview window.
    ap.add_argument("--dry-run", "--no-llm", dest="dry_run", action="store_true",
                    help="preview without LLM calls or project file edits")
    args = ap.parse_args()

    # ONE terminal ledger record per run, the crash included (cron/runs.py). The
    # job that EDITS files in other people's repositories must not be able to
    # die quietly: an exception before done() used to leave the ledger with no
    # record, so a crashed run and an uninstrumented task looked the same.
    with terminal_record("ClaudeAgentsMdSyncCheck", delivery="n/a") as rec:
        return _check_projects(args, rec)


def _check_projects(args, rec: dict) -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"agents-md-sync-check_{date.today().isoformat()}.log"
    log("=== AGENTS.md sync check START ===", log_path)
    log(f"privacy policy: {policy_summary()}", log_path)

    rec["artifact_path"] = log_path

    def done(rc: int, useful, note: str) -> int:
        """Fill in the run's terminal record (written by terminal_record).

        The contract in cron/runs.py is "every LLM task writes ONE terminal
        record"; this, the sixth LLM task, wrote none, so the job that EDITS
        files in other people's repositories was the one job absent from
        bundle-status' artifact health.
        """
        rec.update(process_rc=rc, useful_items=useful, note=note)
        return rc

    if manifest_broken():
        log("bundle.local.yaml could not be read — every project denied, nothing to do",
            log_path)
        return done(0, None, "manifest unreadable — every project denied")
    if PROJECTS_ROOT is None:
        log("projects_root is not set in bundle.local.yaml — nothing to check", log_path)
        return done(0, None, "projects_root not set")
    if not PROJECTS_ROOT.is_dir():
        log(f"projects_root does not exist: {PROJECTS_ROOT} — nothing to check", log_path)
        return done(0, None, f"projects_root missing: {PROJECTS_ROOT}")

    drift_count = fixed_count = checked = examined = 0
    failed_pairs: list[str] = []
    for project_dir in sorted(PROJECTS_ROOT.iterdir()):
        if not project_dir.is_dir():
            continue
        project = project_dir.name
        if args.project and project != args.project:
            continue
        # working_copy_allowed, not project_allowed: this walk is over git
        # checkouts, whose directory names are a different namespace from the
        # resolved slugs the policy is written in (see utils).
        if not working_copy_allowed(project):
            log(f"  skip {project} (privacy policy)", log_path)
            continue
        # One pair's failure (a PermissionError writing AGENTS.md or
        # FINDINGS.md, say) used to end the run: the projects after it were not
        # checked that week.
        try:
            drifted, fixed, reached = check_pair(
                project,
                project_dir / "CLAUDE.md",
                project_dir / "AGENTS.md",
                project_dir / "FINDINGS.md",
                log_path,
            )
        except Exception as exc:
            log(f"  {project}: FAILED to check the pair — {type(exc).__name__}: {exc}",
                log_path)
            failed_pairs.append(project)
            continue
        if reached is None:
            continue                     # no CLAUDE.md: not a pair to check
        drift_count += int(drifted)
        fixed_count += fixed
        checked += 1
        examined += int(reached)

    log(f"=== DONE: {checked} pair(s) seen, {examined} actually examined, "
        f"{fixed_count} item(s) auto-fixed, {drift_count} finding(s) filed, "
        f"{len(failed_pairs)} pair(s) failed ===",
        log_path)
    if failed_pairs:
        return done(1, fixed_count or None,
                    f"{examined}/{checked} pair(s) examined; failed: {', '.join(failed_pairs)}")

    # A run where every candidate project failed to reach the provider verified
    # NOTHING, and used to exit 0 all the same: main() returned None, so "did
    # not check a single pair" and "everything is in sync" were the same signal
    # to the task monitor.
    if checked and not examined:
        log("ERROR: not one pair could be examined (LLM unreachable for all) — "
            "nothing was verified this run.", log_path)
        return done(1, 0, f"{checked} pair(s), none examined")
    return done(0, fixed_count or None, f"{examined}/{checked} pair(s) examined")


if __name__ == "__main__":
    # An exception anywhere inside main() used to skip `done()` entirely: the
    # ledger got no record at all, so a crashed run and an uninstrumented task
    # were the same thing to bundle-status. A cp1251-encoded FINDINGS.md in one
    # project was enough to do it, taking every remaining project with it.
    # runs.terminal_record now guarantees the record — including on a crash —
    # so this no longer needs a hand-written except branch of its own.
    sys.exit(main())
