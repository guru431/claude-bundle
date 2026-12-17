# Maintaining the bundle

Use this guide when changing the bundle, its guards or CI. The repository's
[working rules and commands](../CLAUDE.md) apply to the checkout. The installers
ship [global Claude rules](../home-claude/CLAUDE.md) and an optional
[Codex mirror](../codex/AGENTS.md). Editing the checkout instructions leaves
both payloads alone.

## Structure

Tier 1 supplies the Claude Code configuration and optional hooks. Lite takes
Tier 1 without the Python hooks. Full combines Tier 1 and Tier 2, which adds
the wiki, scheduled pipeline and optional switcher and Codex companion.
See the [profile matrix](../INSTALL.md#install-paths-at-a-glance) for exactly
what each installer copies and [the example](examples/README.md) for demo data.

```
.
├── README.md, README.ru.md, INSTALL.md, AGENT-INSTRUCTIONS.md, CHANGELOG.md, UPGRADING.md, LICENSE
├── home-claude/              payload for ClaudeHome and PipelineRoot
│   ├── CLAUDE.md             global Claude Code rules
│   ├── settings.json, settings.example-with-hooks.json
│   ├── hooks/                7 opt-in hooks (Bash, sensitive paths, iptables,
│   │                         md2pdf, text encoding, prompt secrets, Telegram)
│   ├── skills/               4 skills (3 templates and rules-reference)
│   ├── commands/             2 slash commands (/code-review-ext and Full's /wiki)
│   ├── agents/               implementer.md for code edits
│   ├── wiki/                 empty Karpathy vault skeleton
│   ├── bin/                  _run-hidden.vbs (Task Scheduler launcher), md2pdf.py
│   └── cron/                 Tier 2 pipeline
│       ├── hooks/            3 session hooks (session-start, session-end, pre-compact),
│       │                     precompact-handoff, untrusted, utils.py
│       ├── lib/              secret_shapes.py, secret-scan.sh, dotenv.sh, runtime.sh,
│       │                     env_names.py, run-pester.ps1, session_sources.py,
│       │                     notify.py, matrix_delivery.py, wiki_recovery.py
│       ├── wiki/             flush, compile-sessions, compile-kb, build-index,
│       │                     lint, conflict-resolve, grep, pipeline, recover-change
│       ├── prompts/, tests/  LLM prompts and shell tests
│       ├── admin/            sync-tasks, save-cred, .cmd launchers, lib/registry-parse.ps1
│       ├── registry.yaml     scheduled task definitions
│       └── *.py, *.sh        runs.py (ledger), bundle-status, monitors, test-sweep,
│                             memory-update, knowledge-search, healthcheck, push, CI
├── codex/                    AGENTS.md and AGENTS-per-project.template.md
├── scripts/                  claude-switch.ps1 (master), get-key.ps1, install.{ps1,sh},
│                             uninstall.{ps1,sh}, install-lite.sh, gen-scheduler.py,
│                             lib/ (bundle_install.py, dotenv.ps1, registry.py),
│                             bootstrap-registry.ps1, self-test.ps1, mcp-probe.py,
│                             enable-guard.{sh,ps1}, check-*.py (five CI guards)
├── config/                   llm-providers.example.env, bundle.local.example.yaml
├── tests/                    pytest suites and isolated fixtures
├── VERSION, requirements*.txt, pytest.ini (reference test policy)
├── .githooks/                pre-commit, pre-merge-commit, commit-msg, pre-push
├── .github/                  workflows/ci.yml (Ubuntu and Windows)
├── docs/                     wiki-method, cron-architecture, llm-routing, mcp-servers,
│                             decisions, maintaining, examples/, config-reference
├── AGENTS.md                 short repository guide for Codex and other agents
└── CLAUDE.md                 repository rules and commands
```

[check-doc-counts.py](../scripts/check-doc-counts.py) checks this tree and both
README layouts. Its `shipped_counts()` counts the hooks,
skills and commands from the payload. It skips compatibility shims and counts
session hooks from the example wiring.

## What lives where

For a universal rule, edit [home-claude/CLAUDE.md](../home-claude/CLAUDE.md)
and [codex/AGENTS.md](../codex/AGENTS.md) together. The authoritative
`REQUIRED` list in [check-agents-sync.py](../scripts/check-agents-sync.py)
is Shared project knowledge, Findings, When to continue, File Operations,
Tool Selection Rules, Declaring MCP servers, Coding Discipline, Test policy,
Secrets, Windows Task Scheduler, Error Recovery and File Encoding. The guard
checks those headings in both files, compares normalized wording for
`COMPARED` and verifies both this list and the payload's
[coexistence section](../home-claude/CLAUDE.md#codex-cli-coexistence-optional).
Keep Claude-specific rules for slash commands, hooks, skills and plugin
workflows in the Claude payload. Put long explanations in
[rules-reference](../home-claude/skills/rules-reference/).

| When changing | Update together |
|---|---|
| A skill or slash command | [Skills README](../home-claude/skills/README.md), any wrapper in [commands](../home-claude/commands/), its README and the counts above. |
| A user hook | [Hooks README](../home-claude/hooks/README.md), [example wiring](../home-claude/settings.example-with-hooks.json) and counts above. Keep the default settings free of hooks and keep permissions identical. |
| A scheduled task | [Registry](../home-claude/cron/registry.yaml), its script under `home-claude/cron/`, the script's `# bundle-io:` declaration, [README](../README.md) and the [schedule](cron-architecture.md#what-ships-in-the-bundle) and [data and cost matrix](cron-architecture.md#data-cost--publishing-per-task). |
| A `bundle.local.yaml` key | Manifest loader and `_MANIFEST_KNOWN_KEYS` in [utils.py](../home-claude/cron/hooks/utils.py), [template](../config/bundle.local.example.yaml), [privacy guide](cron-architecture.md#per-project-privacy-policy-bundlelocalyaml) and generated reference. Apply privacy keys to every collector, including `wiki-flush-sessions.py` and `memory-update.py`, via `project_allowed()`. |
| A cron LLM provider | `utils.py::PROVIDERS`, the [env template](../config/llm-providers.example.env) and [routing table](llm-routing.md). Reuse `_llm_openai_compat()` for compatible providers. Only a different protocol needs another caller. |
| A switcher provider | Edit the [master](../scripts/claude-switch.ps1), env template and [routing guide](llm-routing.md). Keep copies in authorized projects byte-identical to the master (one SHA-256). |
| An offline check | [Windows self-test](../scripts/self-test.ps1) and, when supported on Linux, [CI](../.github/workflows/ci.yml). |
| A top-level directory | [This map](#structure) and the [English](../README.md#layout) and [Russian](../README.ru.md#структура-репозитория) README layouts. |
| A sanitization rule | [Sanitization](#sanitization) and [CHANGELOG.md](../CHANGELOG.md). |
| A release affecting files or settings preserved on reinstall | Add the manual step under [Unreleased](../UPGRADING.md#unreleased). Record deprecated settings with `_CONFIG_DEPRECATIONS.append(...)` at the read site in `utils.py`, and stale hook wiring in [bundle-status.py](../home-claude/cron/bundle-status.py) (`stale_wiring`). [test_upgrade_notes.py](../tests/test_upgrade_notes.py) checks both. |

## Generated files

Keep one implementation of each shared rule. Source helpers such as
[dotenv.sh](../home-claude/cron/lib/dotenv.sh) and the journal header functions
in `utils.py` directly where possible. For derived files, update the source
first and run the following commands from the checkout root.

- After changing variable names in [the env template](../config/llm-providers.example.env),
  run `python scripts/check-env-ref.py --emit-names` to rewrite
  [env_names.py](../home-claude/cron/lib/env_names.py). The regular
  `python scripts/check-env-ref.py` checks the result.
- After changing the template, variable readers, manifest keys or field lists
  in [check-registry.py](../scripts/check-registry.py), run
  `python scripts/check-env-ref.py --emit-table`. It writes
  [config-reference.md](config-reference.md) directly. Verify with
  `python scripts/check-env-ref.py --check-table`.
- For [secret-scan.sh](../home-claude/cron/lib/secret-scan.sh), run
  `python home-claude/cron/lib/secret_shapes.py` with no argument, then with
  `paths`, `paths-allow` and `placeholder`. The outputs are the values of
  `SECRET_SCAN_PATTERN`, `SENSITIVE_PATH_PATTERN`, `SENSITIVE_PATH_ALLOW` and
  `SECRET_SCAN_URI_PLACEHOLDER` respectively. Replace only the generated values.
  [test_guards.py](../tests/test_guards.py) compares all four to their source.
- For systemd and launchd, generate units from the deployed registry with
  [gen-scheduler.py](../scripts/gen-scheduler.py). See the [POSIX commands](../INSTALL.md#linux--macos-notes)
  for paths and `--check`. On Windows use the deployed `cron/admin/sync.cmd`.

## Architecture — the parts you can't see from one file

**[utils.py](../home-claude/cron/hooks/utils.py)** handles four concerns shared
across the pipeline.

- The machine-local manifest (`<PipelineRoot>/bundle.local.yaml`) supplies the
  policy for `project_allowed()` and `working_copy_allowed()`.
- The JSON state ledger handles locking, quarantine and per-source attempt counts.
- Wiki page I/O handles frontmatter, `sources:` provenance, project slugs and
  reserved names.
- `PROVIDERS` and `llm_call()` manage the cross-process queue and fallback chain.

**Privacy checks fail closed.** An existing manifest that cannot be parsed
denies every project, including when PyYAML is missing. A malformed `tests:`
contract is reported separately because it grants no access. Empty
`PROJECT_MAP` and `KNOWN_PROJECTS` provide no personal mappings. With no
allowlist, Claude projects are eligible unless excluded. Codex requires an
explicit `session_projects` mapping. Check the [privacy policy](cron-architecture.md#per-project-privacy-policy-bundlelocalyaml)
and [routing limits](llm-routing.md#local-only-runs) before enabling a source
or changing a provider. Preserve [the owner's exceptions](decisions.md#d-10--fail-closed-is-the-rule-the-exceptions-are-named)
and the invariants in [test_guards.py](../tests/test_guards.py).

**The nightly chain is ordered and re-entrant.** `wiki-pipeline.py`
(`ClaudeWikiPipeline`, the default task) runs `flush → compile → index` in one
process, each phase a subprocess whose log folds into the pipeline log, with
`--dry-run` / `--no-llm` passed to all of them. The three phases also exist as
separate tasks, shipping `enabled: false`. Sessions enter as the JSONL
transcripts under `~/.claude/projects/`, which flush reads itself; the opt-in
`session-end` / `pre-compact` hooks add tails as drafts in
`wiki/daily/.pending/`.

A re-run is idempotent because of the state ledger's (`wiki/.processed.json`)
PER-SOURCE MARKERS, each recording what the run actually read:
`project/name.jsonl@offset` for a transcript (the byte offset flush has read up
to, so the next night reads only the delta), `project/rel@fp` for feedback,
plans and incidents, and for compile `DATE@fp` over the whole daily plus
`DATE#project@fp` over ONE project's section — only sections without a marker
are sent again. (Not `source_hash`: no shipped script calls it.) The ledger is
written under an OS file lock (`_file_lock(mode="os")`), falling back to an
exclusive-create lock file where the filesystem cannot lock. `compile-kb` is a
separate, off-by-default source, deliberately not in the chain.

**`registry.yaml` is the only declaration of a scheduled task**, checked three
ways: `check-registry.py` (field/kind/trigger grammar, every `script:` path
exists), `check-doc-counts.py` (task counts and names in README and docs) and
`check-io-matrix.py`. The last enforces a contract to know before adding a
task: **every task script carries a machine-readable
`# bundle-io: offbox=… money=… writes=…` header line**, which must agree with
the data/money matrix in `docs/cron-architecture.md` — whose "Default state"
column must agree with each task's `enabled:`. That is how the bundle answers
"what does this send off my machine, and what does it cost" without reading
every script.

**Manual recovery on Full.** From the installed pipeline root, follow
[wiki recovery](wiki-method.md#recovering-a-rejected-change) for
`cron/wiki/wiki-recover-change.py`. Its offline preview writes a review receipt
that `--apply` requires. Inspect [queued Matrix alerts](cron-architecture.md#alerts)
with `python cron/lib/matrix_delivery.py --replay`. Adding `--apply` resends
messages. Neither command adds a scheduled task.

## Sanitization

`.sanitize-patterns` is a **local, untracked** file in the repo root (listed in
`.gitignore`), one regex per line: the concrete strings you must never publish.
Do NOT commit it — it IS the leak it tries to prevent.

- One regex per line. No comments, no blank lines — `grep -f` treats a blank
  line as "match anything" and a `#` as a literal. Comments go in a separate
  `.sanitize-patterns.md`.
- Escape regex metacharacters: `.` → `\.`, `$` → `\$`, `\` → `\\`.
- Bootstrap it from your real environment: your Windows / Linux usernames;
  machine and LAN hostnames; domains of personally-owned services; the first
  6–8 characters of every API key and bot token you use; LAN IPs of private
  hosts; names of internal projects or repos that are not public.

The [Bash](../scripts/enable-guard.sh) and [PowerShell](../scripts/enable-guard.ps1)
setup scripts set `core.hooksPath` to `.githooks` and seed a local
`.sanitize-patterns.md` guide on a fresh clone. Only the Bash script also
restores executable bits. POSIX Git skips hooks without them. Without a real
`.sanitize-patterns`, generic checks still run but personal strings go unchecked.
A malformed pattern blocks all four Git hooks.

| Hook | What it checks |
|---|---|
| [pre-commit](../.githooks/pre-commit) | Added or renamed sensitive paths, added lines and staged binaries. Checks include the denylist and generic key and token formats. |
| [pre-merge-commit](../.githooks/pre-merge-commit) | The same checks for a merge that would otherwise skip `pre-commit`. |
| [commit-msg](../.githooks/commit-msg) | The commit message, which enters published history verbatim. |
| [pre-push](../.githooks/pre-push) | File names, blobs, commit messages and annotated-tag messages in the outgoing range. |

For the [staged diff check](../CLAUDE.md#sanitization-checklist), Git must
succeed and grep must return 1 (no matches). A zero means a hit. A status
above 1 means the scan failed. GNU grep 3.0 in some Git for Windows installs
aborts when combining `-i` and `-f`. On those installs use the same normalized
patterns as the hooks for the full diff. This Bash check returns zero only
when the diff was read and the scan was clean.

```bash
(
  set -e -o pipefail
  . home-claude/cron/lib/secret-scan.sh
  patterns=$(mktemp)
  trap 'rm -f "$patterns"' EXIT
  secret_scan_denylist .sanitize-patterns "$patterns"
  test -s "$patterns"
  git diff --cached | secret_scan_denylist_text "$patterns"
)
```

The manual check covers the entire diff, including deletions. The hook
examines added content so it can accept removal of a leaked string.
Reserve `git commit --no-verify` for a confirmed false positive.

Also forbidden in committed files: real domain names of personally-owned
services; real LAN IPs (`<host>`, `<server>`, or RFC1918 ranges only when
discussing address classes generically); paths of a specific developer's
machine (`C:\Users\<name>`, `/home/<name>`); names of internal projects, repos
or hosts not previously published; dates that reference unpublished incidents;
any `.env` with values. `config/llm-providers.example.env` is the only env file
committed, and all its values are empty.

### Publication

The bundle originated in a private setup. Treat its contents as public at
every step. The primary remote is Forgejo `origin`. The Gitea mirror pulls
from it roughly every eight hours. Never push to that mirror. Keep URLs
machine-local. A separate `github` remote may be configured for public
releases. Publishing there needs explicit authorization.

For that remote, [github-push.sh](../home-claude/cron/github-push.sh)
checks the outgoing range. Its `--check-only` mode stops after privacy
checks, before [local CI](../home-claude/cron/ci-precheck.py), the push and
[CI monitoring](../home-claude/cron/ci-watch.py).

## Adding a new component — the pattern

1. **Source** — read the original in the private setup and note every
   hard-coded value: paths, keys, hostnames, project names, dates.
2. **Sanitize** — specific paths become relative ones from `<bundle-root>` or
   documented `<placeholder>` tokens; keys become `os.environ.get('NAME')` /
   `${NAME}`, documented in `config/llm-providers.example.env`; project names
   become `<project>` / `<name>` or empty defaults; anything tied to a past
   incident is generalized.
3. **Write** it into the bundle at the right place.
4. **Cross-link** — follow [What lives where](#what-lives-where), update
   [README.md](../README.md), [INSTALL.md](../INSTALL.md) and the matching guides.
5. **Grep** — the sanitization check.
6. **Commit** — with a `CHANGELOG.md` entry saying what was added and what was
   sanitized.

## Local verification — the traps

Use the [checkout commands](../CLAUDE.md#commands). The maintainer's
[test contract](cron-architecture.md#the-test-sweep-and-the-test-contract)
lives outside this repository under `tests:` in `bundle.local.yaml`. Where
configured, use its targeted, fast, full and precheck commands. Keep
[pytest.ini](../pytest.ini) as the reference for the [test policy](../home-claude/skills/rules-reference/test-policy.md).
Keep `testpaths = tests`, a 30 s per-test timeout and the fast marker filter.
Use `--durations=N` to measure slow tests before changing their level.
Full includes integration and excludes manual tests. Give slower runs their
own `--timeout`.

- **Run the fast suite after the other local checks finish.** On Windows,
  parallel ShellCheck, encoding scans or self-tests compete with pytest's
  workers for process startup and can push a Git Bash subprocess past its
  timeout. If a test times out only in a busy run, rerun its module and then
  the complete fast suite on their own before changing timeouts or markers.
- **Windows `-n auto` limits the worker count.** `tests/conftest.py` caps it at
  six on hosts with at least eight physical cores and at four elsewhere to
  leave capacity for child processes.
  An explicit `-n N`, `-n logical` or `PYTEST_XDIST_AUTO_NUM_WORKERS` retains
  xdist's own behavior; serial runs and other platforms are unchanged. Hook
  fixtures use `cron_copy` to leave checkout logs, state and bytecode caches
  out of each isolated copy. Each worker compiles `utils.py` once and gives
  each copy its own hash-checked bytecode. Imports still execute the module
  against the test's own files and environment.
- **The suite leaves the checkout as it found it.** `tests/conftest.py`
  sandboxes every run, and a run that created, changed or deleted anything
  under `home-claude/cron/logs`, `home-claude/cron/state`, `home-claude/wiki` or
  `home-claude/FINDINGS.md`, or left its `%TEMP%/sweep-run-<pid>` behind,
  FAILS. It compares with the start of the run: the logs of a pipeline you ran
  by hand are fine, one run from this checkout while the suite runs is not — nor
  an edit or commit made in the checkout by another session meanwhile.
- **Bash tests on Windows need Git for Windows.** Every test that runs bash
  takes it from the one `bash` fixture in `tests/conftest.py`, which FAILS on
  Windows when no Git Bash is found (`System32\bash.exe`, the WSL launcher, does
  not count): a skip would leave the shell half of a Windows-first bundle
  unverified on Windows. When Git's `usr/bin/bash.exe` is selected, the test
  session adds its tools to PATH so a plain PowerShell launch works too.
- **Hooks** — `tests/test_hooks.py` drives every hook in the fast suite;
  `self-test.ps1` runs its own two-payload version on Windows. Against a
  deployment's real wiring: `python ~/.claude/cron/bundle-status.py --hooks --smoke`.
- **`claude-switch.ps1`** — `status` must not modify any file. The script is
  identical in every project that carries a copy: a change is made here first,
  then copied byte for byte. It is UTF-8 with BOM and CRLF.
- **ShellCheck on Windows.** If the self-test skips lint after a user install,
  add the directory printed by `python -c "import sysconfig; print(sysconfig.get_path('scripts', scheme='nt_user'))"`
  to the current session's `PATH`. Check that the self-test reports the number
  of scripts scanned. ShellCheck's default output carries em dashes a CP-1251
  console cannot encode (`commitBuffer: invalid argument`), hence `-f gcc`. A
  working-tree `.sh` from before `.gitattributes` can still be CRLF
  (`git ls-files --eol` shows `i/lf w/crlf`), which shellcheck reports as SC1017
  on every line. Verify the index and preserve any edits before refreshing
  the working copy. The same applies to a `.cmd` still using LF.
- **Exec bits are pinned** — CI fails on any change to the set
  `{.githooks/commit-msg, .githooks/pre-commit, .githooks/pre-merge-commit,
  .githooks/pre-push, home-claude/cron/github-push.sh, scripts/enable-guard.sh}`.
  Adding or dropping `+x` is a decision, not a side effect.

## CI

[ci.yml](../.github/workflows/ci.yml) runs two jobs. **Ubuntu** (matrix 3.10 and 3.x, so
the declared minimum is exercised): compileall, JSON validity, YAML parse and
the `script:` path guard, the five guard scripts, the exec-bit and encoding
guards, the generated-table checks (`secret-scan.sh` and
`docs/config-reference.md` must match their generators), the secret-format
guard (`.github/` included, `.githooks/` excluded in the `Secret guard` step),
ShellCheck over every tracked shell script, every `home-claude/cron/tests/test_*.sh`
(push guards, runtime and Telegram delivery, including the scripts marked
`# test-level: integration` that the local publication check skips),
and pytest — the fast suite and `-m integration`.
**Windows**: a PowerShell parse-check under BOTH pwsh 7 and Windows PowerShell
5.1 (the scripts execute under 5.1, and parsing them only with 7 let 7-only
syntax through), `scripts/self-test.ps1` with requirements.txt installed, and
the same two pytest levels. Both platforms deselect three installed-browser
PDF tests by name in CI. The local integration command includes them.
Every pytest run in CI sets `CI=1`, which
`tests/conftest.py` turns into two gates: a skip for a missing dependency — at
collection, in setup or in the call — is a failure, and so is a fast-suite test
whose call takes over 3 seconds twice in a row (a slow call runs once more with
fresh fixtures: a shared runner's one-off stall is a warning, not a red run).
The timing gate holds in a serial run only, as CI's is: in an xdist worker —
the publication gate runs `CI=1 -n auto` — a call's wall time belongs to the
machine, and a busy one failed a different set of tests on each run.
Keep CI independent of any LLM provider:
anyone forking the repo must be able to run it.
