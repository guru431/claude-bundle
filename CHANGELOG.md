# Changelog

Versioned releases start here (`## [x.y.z] - date`, semver). Older entries below
are date-headed and predate the `VERSION` file.

## [Unreleased]

- Moved the repository map, related edits and generator instructions to
  [Maintaining the bundle](docs/maintaining.md). The documentation checks
  cover the relocated map and universal rule list, plus both README layouts.
  Clarified provider selection, preview alerts and pre-commit checks on Windows.

- Clarified that `WIKI_ALLOW_OFFBOX=0` blocks off-box API providers in the
  registry and that an explicit Claude CLI selection still runs the CLI.
  Documented the loopback setup for local inference.

- Ported from the meta-repo: the publication scan, local checks, push and CI
  lookup use the same commit, and CI reads workflows from that commit. The
  nightly push checks that staged renames preserve protected paths. The wiki
  compiler also keeps denied project subsections out of prompts and enforces
  the existing page-body limit before including each page.

- Budgeted Telegram and Matrix retries using the sender's dotenv settings.
  Windows task-monitor records distinguish delivery from measurement failures.
- Made publication previews report failed secret scans. The local CI gate
  loads the test contract once and reports complete failure output in place.
  Documentation guards agree on disabled registry tasks without PyYAML.
  The environment reference includes settings read through forwarding helpers.
- Made the MCP self-test audit declarations independently of running processes.
  The process inventory identifies the resolver from the launch command.
- Fixed project-root comments during registry bootstrap, interpreter script
  paths with arguments, and the systemd startup repeat diagnostic.
- Kept AGENTS.md sync previews read-only in project directories, continued KB
  batches when the wiki journal could not be written, and made the switcher
  report invalid JSON with recovery instructions while preserving settings.
- Assigned six measured Windows CLI scenarios to the integration suite.

- Split discovered fast and full test-sweep results and preserve earlier
  findings until a full rerun can reconcile them.
- Added local Matrix queue, wiki retention, profile path, Codex backlog
  and LLM attempt reports. The healthcheck can evaluate a saved disk snapshot.
- Added exact wiki merge apply and targeted KB article preview and replay.
- Added JSON installer and scheduler plans, offline scheduler plan comparison,
  backup restore previews and a read-only provider switch preview.

- Ported from the meta-repo: test sweeps retain named test failures when
  later output pushes them out of the log excerpt, and the healthcheck uses
  available memory and pressure to interpret Linux snapshots. The source's
  host inventory, scheduler ordering, and local budget workflow are installation-specific.

- Ported from the meta-repo: a test sweep preview prints its plan to the
  console. Writing logs, state, and run ledger entries requires a live sweep.
  The source's scheduling changes depend on its host and private projects.

- Telegram alerts require a completed HTTP 200 transfer and a JSON receipt with
  boolean `ok: true`. Ambiguous responses after upload fail without resending
  the message. Connection failures before upload and confirmed API 5xx
  rejections still use the configured retry schedule.

- Preserved CRLF bytes when mapping Git blobs in the secret scanner on Windows.
  A CRLF blob no longer sends every blob through the slow precise scan.

- Ported from the meta-repo: a silent diff-scanner failure blocks the push
  preview, and index rollback preserves an originally absent index. Added
  offline regressions for both paths and a real local-repository scenario.
  Checked and not ported: the source's infrastructure-specific dirty-file
  monitor, which has no equivalent stage in the portable monitor.

- Resolved the backlog review: hardened lock recovery and audit/state writes,
  preserved frontmatter values and finding boundaries, and corrected CLI
  validation, retention accounting and complete-name alert digests. Wiki
  previews tolerate unreadable pages, unfinished code fences stay out of
  content checks, equivalent decimal values survive merges, journal failures
  do not invalidate a completed flush, and pipeline phases have a time limit.
  Commit guards retain added lines beginning with plus signs and require a
  securely created, cleaned temporary denylist; runtime and MCP probes handle
  explicit shell names and trailing stdout noise. Installers require explicit
  uninstall confirmation, pin roots after manifest creation, and refuse the
  unsupported custom-header key-helper combination. Added offline regressions;
  unconfirmed review claims were checked against the existing contracts.
  The Windows self-test inventories shipped script trees, keeping temporary
  test copies out of encoding checks and ShellCheck's command line.
  Shared secret-scan filters preserve blocking hits when a normalizer fails,
  report unreadable diff input and scan token lines beginning with plus signs.
  CI timing-gate tests use deterministic reported durations, and dotenv
  regressions restore environment values before the next test runs.
  Atomic-write cleanup fault injection targets the Path API directly, so it
  exercises the same failure on the supported Python versions.

- Fixed weekly-review findings in alert deduplication, MCP handshake errors,
  directory privacy checks, session retries, installer diagnostics and backend
  status matching. Notification temporary files now require secure creation;
  UTF-8 shell prompts work independently of the process locale, and an empty
  auto-commit sweep preserves the user's staged changes. The Pester watchdog
  retries a file interrupted before it observed that file's start. Added offline regression
  coverage; all examples remain sanitized and credentials remain local.

- Test sandboxes also support a temporary directory inside the checkout.
  PowerShell portability scans inspect shipped source trees, and unknown
  session attribution remains denied when its temporary root inherits Git.

- Windows fast tests limit automatic parallelism to four workers while honoring
  explicit worker settings. Hook fixtures reuse isolated source copies without
  checkout logs, state or bytecode caches; test coverage and time limits stay
  unchanged.

- Added offline preview/apply for structured wiki rejection records, with
  source/target fingerprints, an exact-review receipt, conflict detection,
  current privacy checks and a lock shared with both compilers. Portable roots
  replace private registries; legacy records remain available for inspection.
- Optional Matrix alerts now persist masked parts before delivery, retain
  stable transaction IDs across replay, check the saved destination and expire
  after seven days. Credentials still come from the local environment file;
  Telegram continues to determine the sender's delivery status.

- Ported from the meta-repo: scheduler sync repairs missing or extra actions
  and triggers, including calendar triggers without a valid start time. Test
  sweep retains undelivered failure, recovery and environment alerts until the
  sender confirms delivery, and retries closing temporarily locked findings.
  Wiki compilation reconciles consecutive full snapshots, keeps conflicting
  snapshots retryable, ignores generated indexes, checks resolved target privacy
  and continues past a failed page write.
  Checked and not ported: installation-specific provider, key, infrastructure
  and incident-extractor rules; portable shared-knowledge attribution and the
  earlier publication/handoff hardening already have equivalent implementations.
- Marked the subscription-mode PowerShell workflow as integration after three
  isolated measurements exceeded the fast-test limit; it remains in the full suite.

- Ported from the meta-repo: shared Claude/Codex session readers, local knowledge
  search and Codex ingestion in the existing full-tier memory/wiki jobs. Portable
  manifest roots replace the private project registry; snapshots, thread cursors,
  continuation retries and the existing privacy policy are covered offline.
  Checked and not ported: private registry paths, provider routing, extra scheduled
  jobs and the optional incident-extractor extension; these are installation-specific.

- Handoffs keep whole messages and their roles; wiki search no longer matches
  a page solely through its project directory. Index rebuilds preserve adjacent
  custom tables, LLM CLI calls reject extra arguments, and MCP reader threads
  close their output pipe even when a descendant outlives the probe.
- Commit-message scans check message text without treating generated commit
  IDs as personal data; the same denylisted text in a message remains blocked.
- A binary scanner failure stays blocking even when it also emits a note.
- Clarified the Windows verification order: finish other local checks before
  the fast suite, and recheck load-sensitive Git Bash timeouts with the module
  and full suite running on their own. Test limits and coverage are unchanged.
- Resolved 18 findings from the latest review; six false positives were checked
  against the implementation and archived locally. Alert deduplication now locks
  delivery and state together, bootstrap backs up `.env` under an exclusive lock,
  and malformed task actions no longer abort the remaining scheduler sync.
- Secret scans in CI and auto-push fail closed on scanner errors; shellcheck
  handles spaces in tracked paths. Environment and provider documentation guards
  cover embedded Python reads and the full OpenCode Gateway name.
- Wiki orphan checks ignore links from service files, merge previews are written
  atomically, source hashes cover the entire file, and article compilation reads
  its prompt once per batch. Self-test ledgers use private temporary directories;
  BSD process listings are sorted by CPU and unknown sync-check flags are refused.
- Implemented the optional Matrix alert mirror, disabled until its three settings
  are supplied. Retries reuse transaction IDs, long Unicode messages are split
  within event limits, and the Python notifier reserves both channels' timeouts.

Clears FINDINGS.md and IDEAS.md again — 62 findings and 28 ideas from a full
review of the tree. Every entry was checked against the code before anything was
changed, and almost every fix comes with a regression test that fails on the code
it replaces. What was done only in part, or declined on the merits, is recorded
with its reasoning in the local archives; nothing was dropped in silence.
Several fixes change what a deployed machine does — read **UPGRADING.md** before
updating.

### Upgrade notes

The short list; UPGRADING.md has the steps.

- **Windows registry:** `enabled: no` / `off` used to register the task as
  ENABLED (the subset parser read a truthy string). It now disables it — check
  custom registries before the next `sync.cmd`. `timeout_hours` is required
  (`0` = no limit), multi-line values are rejected — a registry kept from 0.17.0
  still carries five `description: >-` lines and fails `self-test -InstallPath`
  until they are made one line — and `repeat_for` must be `P1D` unless the task
  is `platform: windows`. Five shipped tasks show "updated" once. A quoted value
  is a string, as in YAML: `script_args: ["yes"]` is no longer the argument
  `True`. A `kind: exec` task whose arguments are a switch (`/c …`) is
  registered instead of skipped as a missing target. The task monitor names a
  task in a folder `Folder\Name` (`MONITOR_EXCLUDE_TASKS` takes either form).
- **Privacy policy:** project names are compared normalized, so
  `allow_projects: [MyApp]` now matches the `myapp` directory and STARTS sending
  it; a typo'd key in `bundle.local.yaml` denies every project.
- **Hooks in settings.json:** session-telegram belongs on `Notification` with the
  matcher `idle_prompt|permission_prompt` — `Stop` fires after every answer. New
  opt-in hooks, a `"timeout": 10` for SessionEnd, the block-iptables entry
  retired; `bundle-status.py --hooks` checks the result.
- **State:** `memory.sent_hashes` converts from a list to `{digest: date}` in
  place; `flush.processed_sources` and `memory.deferred` are new. Compile markers
  stay compatible — nothing is re-sent. Don't run the old and the new version
  side by side during the upgrade: the state lock file now persists.
- **Project names starting with `project`** (`project-alpha`) get their own wiki
  folder instead of `main`; offsets and denials recorded under the old name are
  honoured.
- **`llm-call.py`** exits 0 ok, 1 deterministic, 2 usage, 3 transient, 4 config
  (was 1 for every failure).
- **`git-push-all.sh`** fails a repository with untracked sensitive files that
  .gitignore does not cover, or outgoing commits that add one — instead of
  pushing them.
- **Leftovers:** `commands/README.md` (it appeared as a `/README` command) and,
  on lite, `commands/wiki.md` are no longer installed; copies from an earlier
  install stay until deleted.
- **POSIX clones of this repo:** re-run `scripts/enable-guard.sh` for the new
  `pre-merge-commit` hook.
- **`sync-tasks.ps1 -Verify`** exits **4** when the current state is in doubt
  (was 3, the code a partial SYNC uses). Anything that branched on 3 for a
  `-Verify` call — `self-test.ps1` did — needs the new number.
- **`runs.py stale --json --seen <file>`** is now refused by argparse instead of
  silently ignoring `--seen`.
- **`~/.claude/CLAUDE.md` is replaced by a shorter one** (383 → ~230 lines; the
  installer backs up a changed one as usual). Nothing it required was dropped:
  the long references moved to the new `rules-reference` skill.
- **POSIX units run the bash on your PATH** (`BASH_EXE`), not a hard-coded
  `/bin/bash`; on macOS with a Homebrew bash the units read `changed` until the
  next `install.sh --profile full --install-units`.
- **`bundle.local.yaml` takes an optional `tests:` key** (the test contract,
  below). A near miss of it (`test:`, `tasks:`) is reported and ignored — it is
  not a privacy key, so it denies nothing.
- **The Windows task monitor exits 1** when its session-0 path check cannot
  collect the tasks; that failure used to be silent.
- **`git-push-all.sh` and `github-push.sh` check outgoing commits against the
  key VALUES in `~/.claude/.env`**; a repository that carries one is FAILED
  instead of pushed. Logs and payloads show such a value as
  `[REDACTED-VAULT:<NAME>]`.
- **The healthcheck pages on free space**: less than `HEALTHCHECK_DISK_FREE_GB`
  (default 5) free on the tightest local filesystem. `HEALTHCHECK_DISK_PCT` no
  longer has a default — set it to keep the old 85% alert as well.
- **`wiki-lint.py` moves its baseline only with `--save-baseline`**, which
  `ClaudeWikiLint` now passes; a registry kept from an earlier install needs
  that `script_args` line, or its baseline stays where it is.
- **`git-push-all.sh` FAILs** a repository with an unfinished merge, rebase,
  cherry-pick or revert, one git cannot open, and a failed `cd`, `git status`
  or `git add` — instead of committing conflict markers or skipping in silence.
- **The Windows launcher keeps task stderr** in `cron/logs/task-stderr/`;
  AtStartup/AtLogOn bash/python tasks get a `-daemon` launch mode without it,
  and `sync.cmd` reports them `updated` once.
- **Both task monitors report changes that have not reached their remote for
  48 hours** — only while `ClaudeGitPushAll` is enabled.
- **`telegram-send.sh` retries** an alert that certainly did not arrive, after
  30 and 90 s by default (`TELEGRAM_RETRY_GAPS`; empty = one attempt), so a
  failed send now takes up to ~4 minutes before it reports; `notify.send` waits
  for the whole schedule.
- **`sync-tasks.ps1`**: an `-Only` name the registry does not have exits 1; a
  same-named task whose description does not START with the marker is foreign
  (`-Adopt` to take it over). **`ClaudeTaskMonitor`** reports a calendar task
  Task Scheduler killed (`267014`), which it used to count as a success.
- **Eight more key shapes** block commits and pushes and are masked: OpenCode
  console, Groq, NVIDIA, Jina, Tavily and Replicate keys, Google OAuth client
  secrets and WireGuard private keys. A repository that already carries one
  fails the push guards on the next commit that touches the file — except the
  nightly sweep, which lets a token through when the remote branch already
  holds it.
- **The hooks scan `.githooks/` too**, so the personal denylist now reads the
  hooks a repository publishes; github-push.sh no longer skips them either.
- **With `MEMORY_CROSS_NOTES=1`, a night whose cross-notes call fails is red**
  and alerts, and its messages go out again the next night — both calls. It
  used to exit 0 and lose that night's links.
- **`git-push-all.sh` no longer pushes to a remote anyone can read.** Each
  remote is asked anonymously for its ref list; a public one is skipped with one
  Telegram line, unless its repo is named in `GIT_PUSH_PUBLIC_REPOS` (`*` = all).
  List the repositories you publish on purpose before the next night.
- **`github-push.sh` runs a CI gate**: local checks before the push, and a wait
  for the GitHub Actions run after it. A gate failure cancels the publication;
  `GITHUB_PUSH_NO_CI=1` skips both halves for one run. A project with a test
  contract (`tests:` in `bundle.local.yaml`) has its `fast` commands and its
  new, optional `precheck` guards run there — and a contract with errors blocks.
- **New task `ClaudeDaemonWatch`** (off, Windows only) restarts a registry
  service whose `health_port` stopped listening; `MONITOR_PULSE_URL` (optional)
  gives both task monitors a dead-man's switch outside the machine.
- **Context7 is a declared server, not a plugin.** `settings.json` no longer
  enables `context7@claude-plugins-official`; an existing `settings.json` keeps
  its `enabledPlugins` — disable the plugin and add the server by hand.
- **Registry: `enabled:` or `hidden:` with no value is a schema error** — the
  syncer registered such a task Disabled, the POSIX generator enabled it.
  **`uninstall.sh`** exits 1 for a bad argument (was 2).
- **`agents/implementer.md` ships, and `settings.json` limits subagents** (4 at
  a time, one level deep, Bash output capped at 15000 characters). The merge
  now adds missing `env` variables too — yours win.
- **md2pdf on Windows:** a PDF printed under Python 3.13+ keeps an owner-only
  ACL until it is reset (`icacls … /reset`); new prints take the folder's.
- **Registry:** a `health_port` outside 1–65535 and a `repeat_every` not
  shorter than its repetition window are schema errors. `sync-tasks.ps1` exits
  0, not 3, when the only tasks it leaves out are `platform: posix`, and
  reports `ClaudeDaemonWatch` `updated` once (its description changed).
- **`uninstall.ps1` / `uninstall.sh`** exit 2 also when a file could not be
  removed; they used to stop at the first one.
- **Registry escapes:** inside double quotes `\\` is one backslash and `\"` no
  longer ends a list item; any other escape stops the sync (single quotes
  instead). **`ClaudeTaskMonitor`** starts again a calendar task whose launch a
  Windows shutdown swallowed (`0x8007045B`) and reports a Windows update that
  failed 3 times. **`run-pester.ps1`** exits 2 (`TESTS_ENV`) when PowerShell or
  the Pester import hangs or dies before the first file.

### claude-switch: the `cleaner` mode for a Cleaner gateway

`claude-switch.ps1 cleaner [model]` points Claude Code at a Cleaner gateway:
`ANTHROPIC_BASE_URL` is `<CLEANER_URL>/agent/anthropic`, the gateway key
(`CLEANER_KEY`, also through `-KeyHelper`) is sent as Bearer, every
`ANTHROPIC_*_MODEL` is the given model or `CLEANER_MODEL`, the attribution
block is off (`CLAUDE_CODE_ATTRIBUTION_HEADER=0`), and the self-signed Cleaner
certificate is trusted through `NODE_EXTRA_CA_CERTS` from `CLEANER_CA_FILE` —
TLS checks stay on. Without `CLEANER_URL` or `CLEANER_KEY` the switch stops
with exit 2 and leaves the settings as they were; plain `http://` to a remote
host is refused without `-AllowInsecureHttp`. `status` names the mode by the
`/agent/anthropic` path, whatever host and port the gateway runs on. The four
`CLEANER_*` variables are in `config/llm-providers.example.env`, and switching
to another mode removes `NODE_EXTRA_CA_CERTS` and the attribution switch again.

### claude-switch: the `cleaner-sub` mode — the gateway in front of your Claude subscription

`claude-switch.ps1 cleaner-sub` (menu item 8) points Claude Code at the same
gateway, `<CLEANER_URL>/agent/anthropic`, but keeps its claude.ai login: Claude
Code sends its own Authorization, which the gateway passes on to Anthropic, and
the gateway key — a subscription key an administrator issues on the Cleaner
"Keys" page — travels as `ANTHROPIC_CUSTOM_HEADERS = "X-Cleaner-Key: <key>"`.
`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY` and `apiKeyHelper` are removed (each
would replace the login), so is the attribution switch (it would change what
the subscription requests carry); no model is set, and `-KeyHelper` has no
effect. The certificate and the URL checks are those of the `cleaner` mode.
`status` tells the two gateway modes apart by the `X-Cleaner-Key` header.
`ANTHROPIC_CUSTOM_HEADERS` is now a key the switcher owns: switching to any other
mode removes it, so the gateway key does not follow the project to another
backend.

### Ported from the meta-repo: four fixes since the last comparison

The shared files were compared again, commit by commit. Four changes made in
the meta-repo since the last port apply here; each comes with a test that fails
on the code it replaces.

- **`test-sweep.py` masks the summary as well as the tail.** For a runner it
  does not recognize, the summary is the last line of the raw output, and it
  went to the log, Telegram and FINDINGS.md unmasked.
- **`agents-md-sync-check.py`: a report section is never "no drift".** An
  answer that opened with `OK` on its own line or `OK ` and went on with
  `### CONTRADICTIONS` was read as OK and dropped.
- **`wiki-compile-kb.py`: a page that cannot be written no longer ends the
  run.** A full disk or a page a sync client holds raised out of the loop: the
  rest of the batch went unprocessed and the run left no ledger record. The
  article fails the run and is retried; the failure is not counted toward
  give-up.
- **`wiki-conflict-resolve.py` skips a page it cannot read** — deleted or held
  between the listing and the read — instead of ending the scan.

Checked and not ported: `ci-watch.py`'s unreadable HEAD (this repo's own fix of
2026-10-25 is stricter), the meta-repo's Phase 2 ceiling for `memory-update.py`
(here 1800 s inside a 4 h task timeout already), a `no_fallback` branch of a
provider this repo does not have, and a second delivery channel for alerts (a
meta-repo experiment, not a bundle feature).

### Findings: 18 resolved, 3 declined

The weekly code review of 2026-10-26 filed 21 findings; each was checked against
the code. Resolved, each with a test that fails on the code it replaces:

- **`uninstall.ps1`**: scheduled tasks that cannot be listed stop the uninstall
  (exit 3, nothing removed) — the sweep went on as if none were registered and
  deleted the syncer and the registry. A manifest entry outside its root keeps
  the manifest and exits 2 there and in `uninstall.sh`: the manifest, its only
  record, was deleted and the run reported success.
- **`install.sh --diff`** takes the pipeline root from the manifest, as
  `install.ps1 -Diff` does; on a split-root deployment every `cron/` file read
  as new.
- **`self-test.ps1 -InstallPath`** on a lite deployment: the registry parse,
  both hook smokes and the `sync-tasks` dry run are skipped with a WARN — they
  failed a complete lite install four times.
- **`check-registry.py`**: a `cmd` / `vbs` / `exec` task without
  `platform: windows` is an error — `gen-scheduler.py` skips it on POSIX, as it
  does an unexpressible trigger. **`check-doc-counts.py`** compares a one-digit
  trigger hour (`Daily 3:00`) with the docs; such a task was never compared.
- **`wiki-flush-sessions.py`**: a pending draft covered by a filtered-out JSONL
  is deleted on a night with nothing else to process — the early return came
  before the cleanup, and the next night fed the draft on its own. A heading
  `[[Project: main]]` is retargeted like `Project: main` (the prefix was cut
  before the brackets).
- **`utils.py`**: `parse_jsonl_delta` stops before a last line still being
  written — the offset passed it and the next read began mid-line, losing the
  message; a `## …` page's `### Notes` is not cut for matching another
  section's; `bundle.local.yaml::projects_root` is exported over a different
  `.env` value, which children (md2pdf-sync) used to keep.
- **`test-sweep.py`**: a "tests are failing" entry that could not be written is
  filed the next red night (the alert is still sent once); output that is not
  UTF-8 is decoded in the machine's code page, not cp1251 by name.
- **`memory-update.py`**: a hanging `incident-extract.py` is stopped with the
  processes it started.
- **`wiki-lint.py`**: a page linking only to itself is an orphan.
- **Small ones**: `notify.py` reads a signed `TELEGRAM_RETRY_GAPS` as the
  sender does (the default); `ci-watch.py` reads a `CI_WATCH_TIMEOUT` that is
  not a number as 900 with a line saying so, instead of a traceback at import.

Declined, with the reason for each in the local findings archive: an aware
timestamp in the run ledger (its one writer writes naive local time), a UNC
`PipelineRoot` warning (UNC is the documented safe path for Password-mode
tasks), and repairing a non-dict state section on load (only a hand edit makes
one; the task fails loudly, while a "repair" would silently re-send the backlog).

### Findings: 22 resolved, 4 declined

The weekly code review of 2026-10-24 filed 26 findings; each was checked against
the code. Resolved, each with a test that fails on the code it replaces (or, for
the comment-only one, a measurement):

- **`registry-parse.ps1`**: a quoted value is a string, as PyYAML reads it —
  `script_args: ["yes"]` reached Task Scheduler as `True`. A quoted boolean in
  `enabled:` / `hidden:` is still read as one, single quotes too (`'false'`
  registered the task enabled); `check-registry.py` still refuses it.
- **`sync-tasks.ps1`**: the arguments of a `kind: exec` task (its `script:`)
  are not checked as a file when they are a switch, so `/c …` is not
  "[skipped: missing target]"; the script an interpreter runs still is.
- **Task monitor**: Windows' own tasks are dropped by folder name, not by a
  substring (`\MyWindowsJobs\` was not monitored), in the CIM branch and the
  schtasks fallback alike; a task in a folder is named with it (`Vendor\backup`)
  in both, so two `backup` tasks in two folders are two tasks and two entries
  of the seen-state — the fallback had kept one, the CIM branch one key for
  both; the CIM branch asks for a task's status by path and name.
- **`daemon-watch.py`**: a session is found by quser's USERNAME column — `ann`
  was "found" in joanne's — and a registry `user: HOST\name` is found at all.
- **`ci-watch.py`**: a HEAD git cannot name is nothing to wait for, not 900 s of
  polling and "CI red".
- **`telegram-send.sh`**: a `TELEGRAM_RETRY_GAPS` that is not numbers falls back
  to `30,90`, as `notify.py` does; a `*` was globbed into file names.
- **`check-agents-sync.py`**: the rules-file and home synonyms match — one was
  written in capitals for lowercased text, the other shadowed by the tool rule.
- **`wiki-pipeline.py`**: an unknown argument is an error (exit 2). `--dry_run`
  ran a real night.
- **`wiki-compile-kb.py`**: a source gone between the listing and the read is
  skipped, not a failed run.
- **`claude-healthcheck.sh`**: an exclude ERE awk cannot compile falls back to
  the default; it left no filesystem measured and no disk alert possible.
- **`check-registry.py`**: a broken `--ps-parsed` dump is a reported problem,
  not a traceback.
- **`wiki-lint.py`**: the content checks strip the frontmatter `read_page` finds
  (a `----` rule cut the body), and the project-collapse share counts pages,
  not `_log.md` and drafts.
- **`agents-md-sync-check.py`**: an AGENTS.md that exists but cannot be read is
  skipped, not filed as missing.
- **Uninstallers**: a manifest entry without a sha256 is kept unless forced, in
  `bundle_install.py` and `uninstall.ps1` alike.
- **LLM layer**: a 200 whose body is not the API's JSON is *config*, not
  *transient* — it is the endpoint, the same for every request; a `claude`
  provider whose CLI is not there is *config* (everything else it fails with
  stays transient); any answer between two 403s breaks the "two in a row" that
  latches a provider.
- **Small ones**: `check-env-ref.py --emit-table` writes LF; `git-push-all.sh`
  logs a dry-run push once; `runtime.sh` says why it prefers `Git\bin\bash.exe`
  (measured: `usr\bin\bash.exe` with session 0's PATH has no sed or tail).

Declined, with the reason for each in the local findings archive: the POSIX
monitor's dedup key (by design, as on Windows), the `check-doc-counts.py` regex
and `install.ps1`'s `$LASTEXITCODE` (both false — the latter measured), and a
race in `load_state` (every caller that persists holds the state lock).

### Ported from the meta-repo: nine fixes since the last comparison

The shared files were compared again, commit by commit. Nine changes made in
the meta-repo since the last port apply here; each comes with a test that fails
on the code it replaces.

- **`test-sweep.py` keeps a hung suite's full output.** The finding said the
  stack was in the day's log, which keeps a 12-line tail — and pytest-timeout's
  dump puts the hung test's frame first, so the log held `+++ Timeout +++` and
  nothing else. The whole output (masked, at most 1M characters) now goes to
  `cron/logs/test-sweep_<date>_<suite>.hang.log`, and the finding names that
  file — or says the output was lost to a process outside the killed tree.
- **`normalize_wiki_path` refuses an empty page name or project folder.**
  `projects/myapp-` was repaired into `projects/myapp/.md`, a page with no name
  that `write_page` created.
- **`session-telegram.py` times the task from the right prompt.** Its cheap
  filter skipped any line holding `"toolUseResult"`, and a prompt ending in that
  word holds it too; it now looks for the key with its colon.
- **`agents-md-sync-check.py` leaves an AGENTS.md that is a link to CLAUDE.md
  alone** — a git symlink, or the one-line `CLAUDE.md` it becomes with
  `core.symlinks=false`. Sent to the model it read as an empty file, and a drift
  finding came back every week.
- **`agents-md-sync-check.py` refuses an edit that writes in a path into a
  directory that does not exist** (the model completes a relative path from
  CLAUDE.md against the wrong root), checked from the project and from
  `projects_root`; the item goes to the finding instead. **One pair that fails
  no longer ends the run:** it is logged, the others are checked, and the run
  exits 1 naming it.
- **The Windows task monitor's policy check fails on an empty collection.** The
  PowerShell half prints an object even with no task at all, so an empty stdout
  at exit 0 read as "no violation" exactly when nothing was looked at.
- **The task monitor reads git without taking `index.lock`**
  (`--no-optional-locks`). A `git status` killed by the 120 s timeout left the
  lock behind, and the next night's `git-push-all` could not commit there.
- **`sync-tasks.ps1`: an unparsable duration is not the empty one.** Both came
  out as zero, so a `<Repetition>` with a garbage interval compared equal to none
  and printed `[unchanged]`; it is a WARN and the task is registered again.
  **`run-pester.ps1`** takes a truncated `<n>.json` (a process killed mid-write)
  for no result: `ConvertFrom-Json` used to take the runner down, without the
  files after it and without `TESTS_RESULT`.
- **`_run-hidden.vbs` doubles an argument's trailing backslashes.** `C:\x y\`
  became `"C:\x y\"`, whose `\"` the child's argv parser reads as an escaped
  quote — the argument ran on into the next one.

Checked and not ported: the meta-repo's `ci-precheck.py` and `test-sweep.py`
changes of the same days are its twins of this repo's own (integration level of
shell suites, an unfinished shell suite as a skip, the contract-driven gate,
stale `pytest-of-*` runs); a full disk as `env` for every runner and a
retry ceiling for a KB article with every path rejected are already so here
(`run_contract`, marked processed at once); an unreadable project registry
(there is none here — the contract errors are filed as a finding); the
meta-repo's own LLM provider counters and pause file, its shell compile
wrappers with their shared LLM lock (here the compilers are Python and the lock
is `utils._file_lock`), and its own task timeouts. A retry of `os.replace` in
`agents-md-sync-check.py`'s writer stays out: here it writes through the hub's
`atomic_write_text`, and a retry there reaches every task.

### The dead-owner lock test no longer depends on which PIDs are in use

`test_llm_queue_reclaims_a_dead_owners_lock_at_once` patched `_pid_alive`, an
alias `_file_lock` never called, so it asked Windows about PID 4242 for real.
Windows ignores the low two bits of a PID: 4242 is 4240, and after a reboot gave
that PID to a svchost the test waited out pytest-timeout's 30 s — one red test
and a fast suite at 60 s instead of 38. The test patches `pid_alive`; the alias
is gone, so patching the old name now fails at once instead of doing nothing.

### Stale pytest temp directories no longer fill the system drive

Manual test runs in parallel sessions left `%TEMP%/pytest-of-<user>` holding ten
old runs (1.3 GB) on a morning drive C: dropped to zero mid-test: pytest keeps the
last three runs whole and does not clean up after a parallel session.

- **`test-sweep.py`** removes `pytest-<N>` runs older than a day from
  `pytest-of-*` in its own temp. A run in progress, the `pytest-current` link and
  other names stay.
- **`pytest.ini`** sets `tmp_path_retention_policy = failed`: only failed tests
  keep their `tmp_path`. Set the same in your projects — the sweep cannot reach
  another account's temp.

### Shell suites get an integration level the publication gate leaves to CI

The gate ran every `cron/tests/*.sh`, and under Git Bash three of them took 25,
52 and 172 s — over four minutes of a gate whose fast level has 60 s, and the
reason a loaded machine pushed `test_push_repo.sh` past its 300 s. There is no
hot spot to fix: a profile of that suite shows ~1100 git calls and ~1500 other
processes, each costing 40–100 ms to start under Git Bash (`/usr/bin/true`
included) and about a millisecond on Linux, where CI runs all five suites in
10 s.

- **`# test-level: integration`** in a suite's header moves it to the full
  level. `ci-precheck.py` runs the unmarked suites and names the marked ones as
  left to CI; with every suite marked the check is a skip. CI still runs every
  suite. On this repository the gate's shell check takes 6.5 s instead of
  ~4 minutes.
- **Marked by measurement:** `test_push_repo.sh`, `test_push_visibility.sh`,
  `test_telegram_send.sh`. `tests/test_ci_precheck.py` pins the set, so a typo
  in the mark cannot quietly put them back into the gate.

### The publication gate no longer fails at random on a busy machine

The local gate of `github-push.sh` cancelled publications that CI would have
passed — five times in a week, a different set of tests each time, every one
green on its own. Three causes, each fixed with a test that fails without it.

- **A released lock could stay behind (`utils._file_lock`, the findings lock
  and the LLM queue).** Windows refuses to delete a file another process has
  open, and the waiters open the lock many times a second to read its owner's
  PID. A release that met such a reader gave up without a word: the file stayed,
  owned by a live PID, and every waiter sat out its whole wait until the lock
  was `stale` seconds old. Eight processes taking the findings lock ten times
  each, doing nothing under it, needed 102 s and timed out 63 waits; the release
  now retries for up to a second, and the same run takes 2.5 s. In the suite it
  crashed xdist workers: a test that files findings five times waited out
  pytest-timeout's 30 s. The sweep tests' fixture also keeps the lock in tmp
  now — every worker used to queue on one file in the checkout.
- **The 3 s gate of `CI=1` times serial runs only.** CI runs the suite serially;
  in an xdist worker a call's wall time is the machine's, and the gate's
  `CI=1 -n auto` failed tests that take 0.75–2.3 s alone. A skipped dependency
  still fails in a worker.
- **A shell test that does not finish within the gate's limit is a skip**, as a
  fast suite that does not finish already was: `test_push_repo.sh` takes 172 s
  and went past the 300 s on a loaded machine. A red one still blocks.

### ci-precheck: the fast suite and the project's guards from the test contract

Ported from the meta-repo in a design of its own. The publication gate built
the fast suite as a bare `pytest -q` from the pytest config, so a `fast`
command with flags — this repository's `-n auto` — ran serially, twice over
its budget; and it never ran a project's own CI guards, so a publication could
pass the gate and go red in CI on a `scripts/check-*.py` step.

- **`ci-precheck.py` runs the contract.** Each suite's `fast` (a `pytest` one
  with `-p no:cacheprovider`) and every command of the new `precheck` list, the
  way the sweep runs a command: `bash -c` from `<project>/<cwd>`, `CI=1`, the
  gate's interpreter as a bare `python`. A red command blocks, and so does a
  contract with errors — its guards did not run. Without a contract nothing
  changes: a bare `pytest` from the config, no guards.
- **`precheck` is the contract's first optional key**: a non-empty list of
  command strings. `test-sweep.py` validates it — a typo is a contract error,
  not a guard switched off — and never runs it.
- **The gate asks the sweep for the contract**: `test-sweep.py --contract <dir>`
  prints one project's validated entry as JSON, without a ledger record. The
  meta-repo reads its registry directly; here matching a repository to its
  entry takes `utils` (the manifest, `normalize_project_name`), and importing
  `utils` would load the bundle's `.env` into the process that runs a project's
  tests. The child process keeps it out, and the entry means the same to the
  nightly sweep and to the gate.

### self-test: an absolute `core.hooksPath` is an active guard

§10 accepted only the literal `.githooks`; a clone whose `core.hooksPath` points
at its own `.githooks` by absolute path was told "secret-guard hook not active"
on every run while its hooks fired. Both spellings now pass; a path to another
directory still warns.

### Ported from the meta-repo: eight fixes since the last comparison

The shared files were compared again, commit by commit. Eight changes made in
the meta-repo since the last port apply here; each comes with a test that fails
on the code it replaces.

- **The registry parser reads `\\` and `\"` as YAML does.** Inside double
  quotes only `\"` was expanded, so `"C:\\x"` reached Task Scheduler with both
  backslashes, and a `\"` inside a quoted list item closed it — the comma after
  it split the item in two. Any other escape is now refused rather than
  registered as a literal backslash, and `check-registry.py` reports the line.
- **The Windows task monitor starts a calendar task again when its launch fell
  on a shutdown.** `0x8007045B` (ERROR_SHUTDOWN_IN_PROGRESS) is what an update's
  reboot leaves on a task that was due at that minute; StartWhenAvailable does
  not repeat such a launch, and a Daily task stayed silent for a day. A registry
  task with a calendar trigger is restarted once, and the alert line says so.
- **The Windows task monitor reports an update that does not install.** The
  WindowsUpdateClient events of the last 14 days, by update GUID (the text is
  localized): three failures since the last successful install are one alert
  per update; next month's update is a new GUID and news again. An event log it
  could not read is a NOTE, not "everything installs".
- **`run-pester.ps1` no longer blames the first file for a broken start.** A
  hang or a crash before the first file's marker — PowerShell starting, Pester
  importing — was charged to that file as TESTS_TIMEOUT or FAILED, though it
  never began; it is `TESTS_ENV` and exit 2 now.
- **`agents-md-sync-check.py` takes `OK.` and `**OK**` for "no drift".** Read as
  drift, they went on to the larger fix call and a finding about nothing.
- **`_llm_openai_compat` retries only a transport failure** — a refused
  connection, a timeout, a body cut off mid-way. A 200 whose body is not JSON
  was retried as well: the same answer `max_retries` times, `retry_sleep`
  apart, for every call of the batch.
- **`mcp-probe.py`: a server a project switches off is not a finding.** A
  `.mcp.json` server listed in that project's `.claude/settings*.json`
  `disabledMcpjsonServers` is not started by Claude Code; the audit shows it as
  `off` and neither counts nor probes it.
- **`test-sweep.py` reclaims a dead sweep's directory when its pid is reused.**
  "The pid exists" kept `%TEMP%/sweep-run-<pid>` for as long as any later
  process held that pid; a process started after the directory was last
  changed is not its owner.

Also from the meta-repo: the registry header says why a Daily task's
`timeout_hours` stays well under a day (a hung run eats the next trigger).

Checked and not ported: an empty `script:` for `kind: exec` refused (here it is
optional on purpose — the arguments of a daemon that takes none), the
`WIKI_LLM_LOCK_*` parsing and a failed secret scan with nothing to show (both
already so here), the interpreter search and the pulse's shared-secret header
of the task monitor (`runtime.sh` resolves the interpreter, the pulse here is a
GET to a URL that is its own secret), the auth-status check of one particular
service in `daemon-watch.py` and the meta-repo's own tasks and timeout values.
The fast suite and project guards from the test contract in `ci-precheck.py`
needed a design of their own — here the contract lives in `bundle.local.yaml`,
keyed by project name, and the gate does not import `utils` — and came
separately (the ci-precheck section above).

### Findings: 17 resolved, 9 declined

The weekly code review of 2026-10-17 filed 26 findings; each was checked against
the code. Resolved, each with a test that fails on the code it replaces:

- **`sync-tasks.ps1`**: a `platform: posix` task is left out by design and no
  longer counts as a skipped one. The shipped registry carries
  `ClaudeTaskMonitorPosix`, so every sync exited 3 (partial) and `install.ps1`
  said "NOT every task was registered".
- **`check-registry.py`** rejects a `health_port` outside 1–65535 — the monitors
  skipped such a port in silence — and a `repeat_every` not shorter than its
  repetition window (`repeat_for`, `P1D` on a calendar trigger): Task Scheduler
  refuses a longer one at registration, an equal one never fires, and the
  systemd unit ran the task daily.
- **`uninstall.ps1`** and its POSIX twin go on past a file they cannot remove
  (held open by another process, a directory without write permission): the
  rest is removed, the manifest kept, the summary printed, exit 2. The first
  such file used to end the run with a raw error.
- **`install.ps1 -Diff`** takes the pipeline root from the manifest unless
  `-PipelineRoot` names one; on a split-root deployment every file in `cron/`,
  `wiki/` and `bin/` read as new.
- **`git-push-all.sh`**: the dry-run preview reports a failed listing of the new
  file names instead of checking none — the real run fails the repo there.
- **`agents-md-sync-check.py`**: a project without CLAUDE.md is not a pair.
  Counted as one nobody could examine, a projects_root of such folders failed
  every run as "LLM unreachable for all".
- **FINDINGS.md** is read and written under one lock
  (`cron/state/.findings.lock`, fail-open), so two tasks filing at once cannot
  lose an entry.
- **`wiki-flush-sessions.py`** reads `history.jsonl` with `errors="replace"`:
  one byte that was not UTF-8 took the whole run down.
- **Logs**: `wiki-compile-sessions.py`, `wiki-compile-kb.py`, `wiki-lint.py`
  and `md2pdf-sync.py` write their log best-effort, like the other cron
  scripts — a locked log file ended the run where it stood. A test now holds
  every cron `log()` to that.
- **`wiki-lint.py`** records an undelivered error alert as `delivery: failed`
  in the run ledger; it said `n/a`.
- **`mcp-probe.py`** no longer falls back to `tasklist`, which lists no command
  lines: its answer could only ever read as "no resolver wrappers".
- **`gen-scheduler.py`** says a registry has no `tasks:` list instead of
  "PyYAML is required".
- **Hooks**: `bash-deny.yaml` asks before printing direnv's `.envrc`, which the
  sensitive-path table already covered; `text-encoding-guard.py` warns about a
  UTF-16 `.sh` without a BOM and leaves it alone, as it does a `.ps1`.
- **Docs**: `ClaudeDaemonWatch` alerts at most every 6 h per service *and
  outcome* (restarted / still down), as its code always did, so a "still down"
  is never held back behind a "restarted". `wiki-pipeline.py` declares its index
  writes in words `check-io-matrix.py` reads as local.

Found on the way and fixed with them: the same unguarded `log()` in three more
scripts, and the same unguarded delete in the prune steps of both uninstallers.

The 9 declined, with the reason for each, are in the local findings archive.

### md2pdf: the folder's permissions, and no link to `strategy.md`

- **A printed PDF takes the permissions of its folder.** The print goes into a
  temp directory next to the target, and from Python 3.13 `tempfile.mkdtemp`
  gives that directory an owner-only ACL on Windows; `os.replace` carried the
  PDF out with it. A PDF one account printed, another could not read or rebuild
  — `md2pdf-on-edit` failed there with `PermissionError`. The directory is now a
  plain `mkdir`, which inherits. PDFs printed before keep the closed ACL:
  UPGRADING.md has the reset.
- **A bare file name is no longer a link.** With `linkify-it-py` installed,
  linkify also linked bare host names, and `.md`, `.py`, `.sh` are country
  domains: "strategy.md" in plain text printed as a link to
  `http://strategy.md/`. A bare name in one of those three zones is now taken
  for a file; a bare domain in any other zone (`booking.com`) stays a link.
  `linkify-it-py` joins `requirements-dev.txt`, so CI runs the check.
- **A print no longer counts towards the Windows account lockout.** Chrome and
  Edge, started with a profile that has not yet recorded whether the Windows
  password is blank, find out by logging on with an empty password — a failed
  logon (Security 4625) per browser start, and md2pdf starts each browser with
  a fresh profile. A few prints in a row (`--pair` over several files) reached
  the lockout threshold, and scheduled tasks with a stored password stopped
  starting. The answer — Local State's `password_manager` section, nothing else
  from it — is now cached per user (`%LOCALAPPDATA%\md2pdf\`, elsewhere
  `$XDG_CACHE_HOME/md2pdf/` or `~/.cache/md2pdf/`) and seeded into each new
  profile: the first print still pays the check, later ones do not.
- **Edge prints in one process and no longer falls through to Chrome.** Edge
  relaunched itself, and its first process exited 0 before anything was
  printed: md2pdf took that for a failed print and tried Chrome as well, and
  removed the profile under the relaunched Edge, which then started without the
  cached answer — a failed logon per print, and an `md2pdf-profile-*` directory
  it recreated in the temp dir. Edge is now started with
  `--edge-skip-compat-layer-relaunch` and exits only once the PDF is written.

### The subagent setup CLAUDE.md assumed

`CLAUDE.md` sends code edits by a subagent to an implementer agent, and the
bundle shipped neither that agent nor the limits the rule was written with. A
machine installed from the bundle ran without them: in ten days a quarter of
its subagents grew past 400k tokens of context, against a handful on a machine
that had them. Now:

- **`home-claude/agents/implementer.md`** — the agent the rule names: one bounded
  task, no subagents of its own, targeted tests while working and the fast suite
  once before the commit, a hand-off when the turns run out (`maxTurns: 150`).
  Both installers copy `agents/` into the config root, on every profile.
- **`settings.json` → `env`**: `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=4`,
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`, `BASH_MAX_OUTPUT_LENGTH=15000`.
- **The `settings.json` merge goes one level into `env`.** The template had
  shipped `"env": {}`, so every install already carried the key, and a merge of
  top-level keys alone would never have delivered the limits to one. A variable
  you set keeps your value. Tested on both installers against the shipped
  template.

### From a second-model review of the files just ported

The files the port below touched were read once more by an outside model. It
filed six findings; each was checked against the code. Fixed, each with a test
that fails on the code it replaces:

- **`sync-tasks.ps1` refuses a trigger time or day out of range.** `Daily 25:00`
  passed the regex and the start boundary was built with `AddHours(25)`: the
  task was registered, silently, for another day; `Monthly day=32` reached Task
  Scheduler as written. Only `check-registry.py` read the ranges, and the syncer
  is what applies a registry — checked or not.
- **The Windows task monitor says when it could not read the registry.** Without
  it the hung-task check, the service port probe and the stderr tail do not run,
  and the monitor went on in silence. The reason is now a line in the alert.
- **The dry-run preview of `git-push-all.sh` reports a failed listing of
  untracked files** instead of calling files it never read "clean" — the same
  rule the preview already had for a failed `git diff`.
- **`mcp-probe.py`**: a plain probe reads the servers the audit reads, the local
  scope (`projects.<dir>.mcpServers`, where `claude mcp add` puts a server by
  default) included; a `.claude.json` that holds nothing but `projects` is no
  longer taken for a server named "projects"; and the cache of a plugin that
  `settings.json` switches off is not a declaration — it stays on disk and is
  not loaded.

Declined, with the reason in the local findings archive: the in-repository
fallback of the denylist temp file in `github-push.sh` (reached only on a system
with no `mktemp`), `GIT_PUSH_PUBLIC_REPOS` and a directory name with a space
(it matches), and CRLF in `get_recent_pages_preview` (declined before:
`read_text` already normalizes line endings).

### Ported from the meta-repo: five fixes since the last comparison

The shared files were compared again, commit by commit. Five fixes made in the
meta-repo since the last port apply here; each comes with a test that fails on
the code it replaces.

- **`github-push.sh` checks a new branch for what it adds, not for its whole
  history.** The range was `github/<branch>..<branch>`, and a branch github had
  not seen yet has no `github/<branch>`: everything reachable was scanned, so a
  pull-request branch cut from published history stopped on files that had been
  on github's main for years. The range is now the branch minus everything
  github has (`<branch> --not --remotes=github`, after `git fetch github
  --prune`) — the way the pre-push hook counts a publication. A branch that
  adds no commits is still created on github; an empty or unreachable github is
  scanned in full, as before.
- **A task-monitor run that was cut short no longer buries its failures.** The
  monitor marks failures as reported before the alert leaves, and keeps a
  snapshot to put back if the delivery fails. A run killed in between left the
  snapshot behind, and the next run deleted it and went on from the state the
  dead run had written. A snapshot found at the start of a run is restored
  first.
- **The session-0 path policy reads forward slashes.** `Z:/…` and
  `//host/share/…` are the same paths to Windows as their backslash spellings,
  and a Password or S4U task registered with them passed the monitor's backstop.
- **Without PyYAML, a comment after a quoted value is dropped.**
  `platform: 'windows'  # this box only` came back whole — the comment and both
  quotes — so `monitor_checks.read_registry`'s line parser stopped matching a
  quoted spelling the moment someone annotated the line. A `#` inside the quotes
  stays.
- **The Claude CLI timeout holds for an npm install.** `claude.cmd` makes
  cmd.exe the child and the CLI its grandchild; on a timeout `subprocess.run`
  killed cmd.exe alone and then read the pipes to the end — pipes the CLI still
  held — so a call with a 1-second timeout came back when the CLI was done.
  `_llm_claude` now stops the whole tree, with the helper `notify.send` already
  used.

### Findings: 16 resolved, 19 declined

The weekly code review of 2026-10-10 filed 35 findings; each was checked against
the code. Resolved, each with a test that fails on the code it replaces:

- **`mcp-probe.py`**: stdout that is valid JSON and still no JSON-RPC message
  (`42`, `"ready"`) fails that server instead of ending the whole run with a
  traceback, and a banner printed between the two replies of the handshake is a
  FAIL — it was collected and never looked at.
- **`github-push.sh <project> <branch>`** with another branch checked out:
  `ci-watch.py` is given the published commit (`--sha`) instead of waiting for
  a run of HEAD that never comes, and the local CI gate is skipped with a line
  saying why — it reads the working tree, not the branch.
- **`ci-precheck.py`**: a check that cannot run (a tool past its timeout, an
  interpreter that will not start) is a skip, as its header promises, not a
  traceback that `github-push.sh` reads as a red CI.
- **`uninstall.ps1`**: with the deployment's `sync-tasks.ps1` gone it still
  looks for the tasks its registry names and refuses (exit 3) while one is
  registered — that step used to be skipped whole, and the files went while the
  tasks stayed. A registry the parser cannot read no longer ends the script
  with a raw error.
- **`bootstrap-registry.ps1`** fills `PROJECTS_ROOT` in the `.env` under
  `-InstallPath`, not two levels above `-RegistryPath`.
- **`git-push-all.sh`**: a lock with no pid file yet gets two seconds before it
  is called stale — a second sweep could remove the lock of one that was just
  starting; the dry-run preview reports a failed `git diff` instead of "clean";
  and a dry run sends no Telegram alerts (the staged-`.env` guard and the
  closing "N failed repos" did).
- **Registry**: a boolean with no value is rejected (above), `sync-tasks.ps1
  -Verify` reads `enabled` the way the sync registers it, and
  `check-registry.py` names a file that is not YAML instead of a traceback.
  `registry-parse.ps1` reads an integer past Int32 — a chat id in `script_args`
  — as YAML does; its cast threw, and the whole sync with it.
- **Wiki**: a page whose closing `---` is the last thing in the file keeps one
  frontmatter block — the next write used to stack a second on top;
  `wiki-lint.py` asks `read_page` whether a page has frontmatter instead of
  testing for a leading `---`, and writes its baseline through a temp file.
- **`test-sweep.py`** keeps the contract errors in its state until their finding
  is really closed: with `FINDINGS.md` unwritable on the night they were fixed,
  it stayed open for good.
- **`uninstall.sh`**: 2 means only "changed files were kept".

### Findings: "leave only the header" is a goal, not a ban on recording

Asked to resolve everything in FINDINGS.md and IDEAS.md and leave only the
header, the agent kept running into two rules at once: a side problem is not
solved inline, and now the file may not take a new entry either. It settled for
neither — new problems found on the way were mentioned in the final message,
unfixed and unrecorded, often in later turns of the same session. `home-claude/CLAUDE.md`
§ Findings and its `codex/AGENTS.md` mirror gain a **Clearing to the header**
paragraph: everything found until the session ends is part of the task and fixed
right away, the user's decisions are collected into one question at the end,
only what waits on an external event is recorded, and a finding mentioned only in
the chat is named as the failure it is.

### Context7: the plugin needs a login, the server does not

The `context7` plugin's `.mcp.json` now points at
`https://mcp.context7.com/mcp?client=claude-code-plugin`, which answers 401
without a token, so a fresh install showed the server in `/mcp` as needing
authentication; the plugin sends no headers, so an API key could not reach it.
The plain `https://mcp.context7.com/mcp` still answers anonymously. README,
INSTALL.md, AGENT-INSTRUCTIONS.md and both installers now recommend
`claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp`
instead of `/plugin install context7`; both shipped settings files drop the
plugin from `enabledPlugins`, `claude-switch.ps1 -SeedPermissions` allows the
tools under their declared-server names (`mcp__context7__*`), and
`docs/mcp-servers.md` covers this case next to the stale-`installPath` one.

### Ported from the meta-repo: what had no twin here

The comparison of shared files only ever looked at files both repositories
have, so fixes travelled and whole features did not. These four lived in the
meta-repo alone; each comes with tests that fail without it.

- **The nightly push asks whether a remote is public before pushing to it.**
  The sweep's gates look for secrets, not for privacy: they hold while a remote
  is private, and self-hosted Gitea and Forgejo create repositories public by
  default. `git-push-all.sh` now requests `info/refs?service=git-upload-pack`
  from each remote the way a stranger would (curl -q, no netrc, no credential
  helper; an ssh or scp-style remote at the https address of the same host and
  path). A 200 with git's own content type holds the push back — skipped, not
  failed, one alert per remote until a probe finds it closed. A login page, a
  401/403/404 or no answer pushes as before; `GIT_PUSH_PUBLIC_REPOS` names the
  repositories that are public on purpose. Scenarios:
  `cron/tests/test_push_visibility.sh`.
- **A dead service comes back within minutes.** `restart_count` covers a
  failed start only; a service that started and died, or hangs alive with a
  dead socket, was noticed by the monitor once a day. `cron/daemon-watch.py`
  (`ClaudeDaemonWatch`, every 10 minutes, off by default) probes each enabled
  task's `health_port` twice, restarts a closed one with `schtasks /end` +
  `/run`, judges by the port again, and pages at most every 6 hours per
  service. It leaves a machine alone for 10 minutes after boot, and an
  interactive task alone while its user has no session. The probe and the
  restart live in `monitor_checks` (`revive_if_dead`), whose line parser now
  reads `logon_type` and `user` too.
- **The monitors can be watched from outside.** With `MONITOR_PULSE_URL` set,
  both task monitors send an empty GET after every run that measured and
  delivered; a watcher such as healthchecks.io or an Uptime Kuma push monitor
  turns the silence of a dead machine, a stopped scheduler or a broken monitor
  into an alert. The URL is never logged (`monitor_checks.send_pulse`).
- **`github-push.sh` checks what CI will check before publishing.**
  `cron/ci-precheck.py` runs shellcheck, compileall, the project's fast suite
  (under its `.venv` when it has one) and its `cron/tests/*.sh`, and checks
  encodings and line endings; `--fix` repairs SC1125 directives, a BOM or CRLF
  in `.sh` and then stops the publication, since the fix is not committed yet.
  After the push, `cron/ci-watch.py` waits for the Actions run of the published
  commit and prints the tail of each failed job; a repository whose Actions
  never ran is not waited for. `GITHUB_TOKEN` (environment, or that one key of
  `.env`) lets it watch a private repository.
- **`mcp-probe.py` follows `CLAUDE_CONFIG_DIR`**: `.claude.json`, the plugin
  cache and `bundle.local.yaml` are read inside it when it is set — both
  installers support that root, and the audit read only the home directory.

### The three findings the meta-repo comparison left open

Each fix comes with a test that fails on the code it replaces.

- **`memory-update.py` records a night only when both calls answered.** The
  sent journal was written as soon as USER.md answered; a recorded message is
  never collected again, so when the cross-notes call failed afterwards, its
  links for that night were lost — with exit 0 and no alert. Now `sent_hashes`
  and `deferred` wait for both, the night is red, and the alert names the call
  that failed. Repeating the USER.md call is safe: its prompt carries the tail
  of USER.md, where that night's facts were appended.
- **`known_projects` entries with capitals match.** Headings were lowercased,
  entries were not, so `MyApp` never matched and `MyApp-notes` became a bucket
  of its own. Entries are lowercased where the manifest is read — for the
  section normalizer, the LLM path normalizer and flush alike, and the path
  normalizer lowercases the file name it compares them with — and the bucket
  stays `myapp`, the name the slug path already gave: no flush or compile
  marker moves.
- **`registry-parse.ps1` no longer cuts a quoted list item at `#`.** Only a
  value that started with a quote was protected, so `script_args: [a, "b #c"]`
  reached Task Scheduler as `[a, "b`, and only `check-registry --ps-parsed`
  noticed. Comments are now stripped by a scan that knows where a quoted scalar
  starts — the value or a list item.

### Ported from the meta-repo: the secret gates

The comparison of the secret-gate files the bundle shares with the meta-repo.
Each fix comes with a test that fails on the code it replaces.

- **`git-push-all.sh` failed every repository whose `.env` is gitignored** —
  nearly all of them: the exclusion `:!.env` names an ignored path explicitly,
  `git add` exits 1, and the exit code is checked since the merge/rebase port
  in this release. The top-level `.env` is now excluded as `:(exclude,glob)**/.env`
  (same set, rc 0).
- **Sensitive names: the full table for NEW paths only.** The staged guard
  applied it to every staged state, so an edit of a tracked `*.key` or `.npmrc`
  failed the repo every night; now the `.env` family counts in any state and
  the rest only when added or renamed. The outgoing name check lets through a
  path the remote branch already has (the `.env` family excepted), and tracked
  `.env.example` / `.env.template` edits are committed instead of hanging
  uncommitted behind the `.env.*` pathspec.
- **A token the remote branch already holds no longer blocks the nightly push**:
  every new blob of a file that has carried one for months used to fail the repo.
  A hit passes only when each of its tokens is found in `<remote>/<branch>`
  (`hit_is_published`); a new token, a scan error, or a first push of the branch
  still blocks.
- **Placeholder passwords in connection strings pass.** `postgres://user:password@`
  from a README, `<password>`, `***`, `$VAR` / `${VAR}`: a short, exact list
  (`URI_PLACEHOLDER_PASSWORDS`, generated into `SECRET_SCAN_URI_PLACEHOLDER`) is
  dropped after grep by `secret_scan_drop_placeholders`; anything else on the
  line keeps it a hit. The CI secret guard applies the filter too: without it,
  the step went red on the library's own example of a placeholder.
- **commit-msg scans `#` lines when git keeps them.** With `-F` or `-m` git
  stores a `#` line as written; only the editor template (recognised by git's
  own hint) and everything under the scissors line are skipped now.
- **`.githooks/` is no longer excluded** from pre-commit, pre-push and
  github-push.sh: the exclusion was for the token table, and it switched the
  personal denylist off for the hooks as well.
- Eight key shapes (above); `test_guard_protected.sh` checks that the guard
  fails closed without the scan library.

### Ported from the meta-repo: the scheduler contour

The comparison of the files the bundle shares with the meta-repo, for the
scheduler's: syncer, task monitor, healthcheck, test sweep. Each fix comes with
a test that fails on the code it replaces.

- **`sync-tasks.ps1`.** A `repeat_every` task on a calendar trigger is no longer
  rolled to tomorrow by a daytime sync — its repetition ticks only from the
  start boundary, so it went silent for the rest of the day. The day of a
  Monthly trigger is read from the task's XML, since CIM may return it as a bare
  `MSFT_TaskTrigger`: `day=1` → `day=2` printed `[unchanged]`. An `-Only` name the
  registry lacks is exit 1 instead of an empty, successful sync, and `-Only A,B`
  on a direct `powershell -File` call is split. `-Unregister` and the
  foreign-task guard share one predicate: the marker has to lead the
  description, not merely appear in it.
- **`claude-task-monitor.sh`.** `267014` ("terminated") on a registry task with a
  Daily/Weekly/Monthly trigger is a failure — almost always Task Scheduler
  killing it at its `timeout_hours` ceiling, which the registry header promised
  would show up as a failed run. The session-0 path check found mapped drives
  through `Win32_LogicalDisk DriveType=4`, which sees none from session 0, where
  the monitor itself runs: the violation branch could never fire. It now reads
  the persistent mappings in `HKCU:\Network` and the session's `Get-PSDrive`
  table, and runs under `-X utf8` with UTF-8 output from PowerShell.
- **`claude-healthcheck.sh`** always attempts the analysis. It used to skip the
  call while `chain-dead.json` held a failure from the last day, and that file
  knows nothing about recovery: a one-minute outage at night silenced the
  morning's analysis. The chain is now asked after the call; a failed call with
  the chain down still pages nothing of its own.
- **`test-sweep.py`.** A full disk (`Errno 28`, `could not create numbered dir`)
  is `env`, not a red suite with a finding. Every suite gets stdin from
  `DEVNULL` (contract suites alone did), and output that is not UTF-8 is read
  as cp1251 rather than turned into `?????`. The over-budget finding is filed
  again when it was deleted by hand while the suite is still over budget. The
  state is saved after every suite, so a sweep that dies mid-run keeps what it
  learned.
- **`registry.yaml`** documents `restart_count` — Task Scheduler restarts a
  failed START, not a process that exited non-zero — and `set "VAR="` for
  `kind: exec` through `cmd /c`, where `set VAR= &&` sets VAR to a space.

### Ported from the meta-repo: alert retries, the fence, wiki and memory fixes

The second half of the comparison of the files the bundle shares with the
meta-repo: fixes made there since the last comparison. Each comes with a test
that fails on the code it replaces.

- **`telegram-send.sh`** retries spread out in time, and only what certainly
  did not arrive: a 5xx, or no answer while the body never left (connect
  failure, `size_upload` 0). No answer after the body went out, and refusals on
  the merits (400/403/429), are not retried — a retry could post twice. curl's
  stderr goes to its own file: folded into stdout, the Windows CRT put
  `curl: (28) …` where the HTTP code belongs. `TELEGRAM_RETRY_GAPS` is in the
  `.env` template; `notify.timeout_for` covers the schedule.
- **`untrusted.fence`** removes a forged marker without its closing `>>>` too
  (`<<<END_UNTRUSTED_DATA` alone used to survive whole).
- **`wiki-compile-sessions.py`** dates an appended fragment by the daily, not by
  the run: a pair retried the next night came back as another day's snapshot and
  was appended twice. The page-body cap is `MAX_CONTENT_CHARS` (it always
  counted characters).
- **`wiki-conflict-resolve.py`** names a preview after the page's path (two
  projects' `setup.md` overwrote each other's), fails one page on a write
  error instead of the whole run, and writes its log even when the loop dies.
- **`wiki-lint.py`** keeps the baseline and exits 1 when the regression alert
  was not delivered — the next run compared against the new numbers in silence.
- **`memory-update.py`** subtracts the exact `### <name>` headers from the
  prompt cap before sharing it out; the flat 12 characters per project fitted a
  six-letter name only, and longer names pushed the summary over the cap.
- **`agents-md-sync-check.py`**: a path is matched on its last two segments, not
  its basename (`.mcp.json` vouched for any path ending in it), and each path of
  a backticked command is checked on its own.

### Findings: 20 resolved, 15 declined

The weekly code review filed 34 findings, and one about slow tests was open;
each was checked against the code. Resolved, most with a regression test:

- **`wiki-build-index.py`** replaces only the rows of the Stats table in
  `wiki/index.md` — a note kept under it was deleted every night — and walks the
  vault for backlinks once per run instead of twice.
- **`append_fragment`** (compile-kb, compile-sessions): a retried article no
  longer appends a page it created to itself under `## Update (…)`.
- **`github-push.sh`** masks a token embedded in the `github` remote URL before
  printing it.
- **`git-push-all.sh`**: of two sweeps that find the same stale lock, the one
  that loses the `mkdir` exits instead of running on unlocked.
- **`check-io-matrix.py`** reads every place a `writes=` field names, not just
  its first word; **`check-registry.py`** reports an empty or non-mapping
  registry instead of a traceback.
- **`log-retention.py`**: a bad retention window now reaches the run ledger
  (exit 2 recorded) — it was read at import, before the record was opened.
- **Seen-state files** of the Windows task monitor and `runs.py stale --seen`
  are written through a temp file, as the POSIX monitor's already were.
- **`claude-switch.ps1`**: a host value with two colons that is not an IPv6
  address (`127.0.0.1:3456:1`) is refused as malformed.
- **`config_report()`** tells a value from `.env` from one in the process
  environment (`.env` / `env`, was `env/.env` for both).
- Smaller: the file lock's wait uses the monotonic clock; `wiki-flush` survives
  an unwritable log; `--demo` reports a phase timeout; test-sweep gives
  discovered suites the same private pytest temp root as contract suites;
  `get-key.ps1` exits 3 (not 1) when its `.env` parser is missing;
  `save-cred.ps1` exits 1 when an overwrite is declined; `enable-guard.ps1` says
  pushes are guarded too.
- **Tests:** seven bash probes of `secret-scan.sh` that take 1–2.5 s on Windows
  moved to `integration` (CI runs it on both platforms).

### CI: a slow call has to be slow twice

On CI (`CI=1`) `tests/conftest.py` fails a fast-suite test whose call takes over
3 s. GitHub's shared Windows runner stalls now and then, and the gate turned
red on tests that do not change: one that only writes a few files under
`tmp_path` took 3.8 s there and 0.01 s anywhere else. A slow call now runs once
more — setup, call and teardown, with fresh fixtures — and only a second slow
call fails, naming both times; a fast second run leaves a warning in the
summary. `tests/test_suite_sandbox.py::test_on_ci_a_call_slow_only_once_is_the_runners_stall`.

### `run-pester.ps1`: one process per suite, not per file

A fresh PowerShell process pays ~3 s for importing Pester and warming up the
first `Invoke-Pester`; for a suite of seven files that was half of a 48 s run,
and the suite left its 60 s budget. The files now run one by one in a single
process. The per-file timeout stays: a hung file is killed with its children and
the files after it continue in a new process; a process that dies mid-file is
that file's failure. The price — files share global state (the current
directory is restored before each). Ported from the meta-repo with its test,
`test_pester_wrapper_files_share_a_process_but_not_its_failures`. Unlike the
meta-repo's copy, a file's `-TimeoutSec` runs from the file's own start, as its
`TESTS_DURATION` does: the process start-up and the Pester import have a limit
of their own. The first file of every process still pays for the first
`Invoke-Pester` — on GitHub's Windows runner 7-16 s of "Preparing modules for
first use." — so the wrapper's tests run with `-TimeoutSec 40`; at 15 they
timed out a one-line file twice.

### Ported back from the meta-repo: no hands for `claude -p`, one more privacy gate, the push sweep's git failures

A two-week comparison of the files the bundle shares with the meta-repo it is
extracted from turned up fixes made on one side only. These went the meta-repo's
way into the bundle; each comes with a test that fails on the code it replaces.

**`WIKI_LLM_PROVIDER=claude` runs without hands.** The CLI was started bare: every
built-in tool (Bash included), the user's MCP servers and the permissions of the
directory the task ran in — on a prompt carrying transcript and wiki text nobody
vetted. It now runs with `--tools ""`, `--strict-mcp-config`, from an empty
temporary directory and with `--no-session-persistence` (a machine call is not a
session for the nightly flush to compile).

**`wiki-conflict-resolve.py` honors the privacy policy.** It sent every colliding
page to the provider with no gate, so a project added to `skip_projects` after
its pages were compiled still went out whole on the next merge pass. Pages under
`projects/<slug>/` now ask `project_allowed`; a broken manifest withholds them
all. `tests/test_llm_exit_privacy_contract.py` makes the gate a contract: every
module that calls the LLM references `project_allowed` / `working_copy_allowed`
or is listed with its reason.

**`git-push-all.sh` and git's own failures.** Under an unfinished merge,
`git add --all` marked conflicted files resolved and the auto-commit published
the markers; an unfinished rebase detached HEAD and became a quiet skip. A
repository git refuses (dubious ownership under another account), a failed
`git status` (a full disk) and a failed `git add` all read as "nothing to
commit". All of these are FAILED now. And a blocked auto-commit gives the index
back as it was before the run: what the sweep had staged used to wait for the
user's next manual commit, secret included.

**Disk: free space, not the share used.** A build-cache-heavy system drive lives
at 85-100% for months; the 85% default paged every morning until the morning the
disk really filled read like the thirty before it. The tightest local filesystem
with less than `HEALTHCHECK_DISK_FREE_GB` free pages; the percent is opt-in, for
remote hosts as well. `df` rows are found by their capacity field, so a
filesystem or mount point with a space in its name (Git Bash's
`C:/Program Files/Git`) is measured instead of dropped.

**`wiki-lint.py` resolves links the way Obsidian does** — case-insensitively — and
only the scheduled run moves the regression baseline: a manual check between two
scheduled ones used to swallow whatever had grown since the last.

**The traceback of a failed task.** `bin/_run-hidden.vbs` keeps the stderr of
bash/python tasks in `cron/logs/task-stderr/<script>_<date>.log` (empty files
removed, 14 days kept), and `ClaudeTaskMonitor` puts its last three lines under
the task's FAIL line. The exit code still reaches Task Scheduler unchanged.

**Work that never leaves.** Both monitors now name the repositories git-push-all
sweeps whose commits or uncommitted changes have waited more than 48 hours —
once per set of stuck repositories, only for projects the privacy policy allows,
and only while `ClaudeGitPushAll` is enabled.

**Smaller:** `close_finding` cuts entries at headings outside code fences, as the
writer finds them (`tests/test_findings_writer.py`).

### A finding is found by its heading, not by a substring

`utils.finding_is_open` and `utils.append_finding` looked for `· <title> [`
anywhere in FINDINGS.md, so another entry that only QUOTED the title — a
code-review Evidence line, a fenced example — counted as "already open" and the
real finding was never filed. Both now compare the titles of the OPEN entries:
`## <date> · <title> [Px]` lines outside a code fence whose last status is not
done/superseded/wontfix/deferred. A new entry goes before the first such line,
never into a fenced block. `tests/test_findings_writer.py`.

### Secret gates fail closed; keys are also detected by VALUE

The commit/push guards read a failed git or grep as "clean": `|| true` cannot
tell grep's rc 1 ("no match") from rc 2 ("could not run"), and in `git … | tr`
the status was tr's. Now a scan that did not read its input says so with a
`scan-error:` line and blocks — `_secret_scan_sel` in `cron/lib/secret-scan.sh`,
git's status through fd 4 in `secret_scan_git_paths` and the suspect pass, every
step of `secret_scan_range` / `secret_scan_range_paths` checked, `git log
--ignore-missing` for messages. pre-commit, commit-msg, pre-push (rev-list with
`--ignore-missing`, typed-object count, unreadable tags and blobs), git-push-all
and github-push block on such a failure; the denylist passes in pre-commit and
commit-msg join the patterns into one ERE, out of reach of the GNU grep 3.0
abort on `-i` with `-f`. Every `|| true` left behind git or grep in a gate file
carries `# rc-ok: <why>` (`tests/test_secret_gates_rc.py`).

Four more key shapes: VK (`vk1.a.`), Yandex OAuth (`y0_`), Google refresh
tokens (`1//0`) and Airtable PATs (`pat….<hex64>`).

New `cron/lib/vault_values.py`: the exact values of the secret-named keys in the
bundle's `.env` (or the file `SECRET_VAULT_FILE` names) are struck out by
`mask_secrets` as `[REDACTED-VAULT:<NAME>]` and block git-push-all and
github-push when an outgoing commit carries one — reported by the key's name,
never its value. It catches a key whose format no shape knows. No file — no-op.

### One way to send an alert from Python: `cron/lib/notify.py`

Every Python task that alerted called `telegram-send.sh` through its own
wrapper, and the copies had drifted: a 30, 45 or 120 s timeout, the message in
argv, `capture_output` (on Windows `run()` keeps reading the pipes after
`kill()`, so the timeout came late), the exit code checked by some and not
others. `notify.send(text) -> bool` is now the only caller of the sender: bash
from `utils.find_bash()`, the text on stdin, output into a temp file, a timeout
sized to the parts of the message, the whole process tree stopped on timeout,
and True only on exit 0 — a failure is one log line, never an exception.
`memory-update`, `md2pdf-sync`, `test-sweep`, `wiki-lint`, `wiki-pipeline`, the
POSIX task monitor and the `session-telegram` hook use it;
`telegram-send.sh` takes the text on stdin when called without an argument.
`tests/test_notify.py` fails on any `*.py` that names `telegram-send.sh` in code
again, and `check-io-matrix.py` counts `notify.send` as a Telegram send.

### CLAUDE.md: the rules every session needs, references on demand

Following Anthropic's cost guide ("move instructions from CLAUDE.md to
skills"), `home-claude/CLAUDE.md` keeps the rules and drops what made it long:
the reasons behind the test policy, the MCP measurements and config examples,
the Windows path, sandbox and encoding detail, and the Task Scheduler how-to now
live in `home-claude/skills/rules-reference/` (`test-policy.md`,
`windows-shell.md`, `mcp-servers.md`, `task-scheduler.md`), linked from the
section they explain. `skills/` is installed by every profile, lite included,
so no installer change was needed; `tests/test_rules_reference.py` holds every
pointer to a shipped file.

Two sections are new: **When to continue vs. stop and ask** (continue on an
unambiguous, reversible step inside the request; stop on the user's decisions,
hard-to-undo or production-touching steps and ambiguous readings; never ask
what a command can answer; at most two attempts at a failing command) and
**Subagents, verification, tests** (delegate only large independent parallel
work, one review per batch, targeted tests along the way and the fast suite
once at the end). The first is universal: it is mirrored into
`codex/AGENTS.md` and compared by `scripts/check-agents-sync.py`. The `.cmd`
rule now says CRLF, and why.

The repository's own `CLAUDE.md` — read by every session that works on the
bundle — goes the same way, 464 → ~200 lines: the rules, the layout map and the
"what lives where" table stay; the architecture background, the sanitization
detail, the verification traps and the CI description move to the new
`docs/maintaining.md`.

### The test sweep reads a per-project test contract

`bundle.local.yaml` takes a `tests:` key: per project, a list of suites with a
runner (`pytest`, `bash`, `dotnet`, `pester`, `js`), a `cwd`, the commands of
three levels (`targeted`, `fast`, `full`) and a `budget_s`. `ClaudeTestSweep`
runs each suite's `fast` level and `ClaudeTestSweepFull` its `full` level,
locally through bash. Results are read per runner, and a hang the runner reports
(pytest-timeout, dotnet blame-hang, a `TESTS_TIMEOUT` line) becomes `timeout`,
naming the test. A green `fast` level over its budget two nights running files
one P3 finding with the five slowest parts and closes it once the suite is back
within budget; the full level has its own state entry and finding title. An
unusable contract files one finding in the bundle's own `FINDINGS.md` and the
project falls back to discovery. The new `cron/lib/run-pester.ps1` runs Pester
with a timeout per file and prints the markers the sweep reads. Projects without
a contract are swept exactly as before. Remote hosts and the maintainer's
nightly-log reader were deliberately left out.

### A third sweep: the findings of 2026-09-26

`ClaudeCodeReviewWeekly` filed 22 findings on 2026-09-26, one more came from
the flaky-test fix. Twenty-one are fixed, each with a regression test that fails
on the code it replaces; two were declined after checking them against the code,
with the reasoning in the local archive:

- a P1 "shell injection through the healthcheck heredoc" — a line `LLM_EOF`
  inside `${METRICS}` cannot end the heredoc: bash finds the terminator while
  parsing the script, and an expanded value is never parsed again (reproduced
  with a payload that tries both the terminator and `$(…)`);
- a lock re-entered by `_parse_llm_json`'s reformat call — every caller parses
  AFTER `llm_call` has returned and released the queue.

**Nothing is lost in silence any more.** A quarantined payload whose file name
is too long for the filesystem is saved under a short name instead of vanishing
behind `except: pass`; a finding whose title the masker changes is found again
(it was refiled on every retry and could not be closed); two providers refused
at the same moment both reach `depleted.json` (it is locked now); an unreadable
run ledger no longer fails the compile night as "lost"; and a compile-kb change
already on the page no longer counts as useful work in the ledger.

**Monitors that could not see.** The Windows monitor's session-0 path check
crashed into an empty alert on a timeout or a malformed reply — it now says so
and exits 1; a `chain-dead.json` stamp with a time-zone offset no longer crashes
either monitor; the registry reader used without PyYAML drops a trailing
`# comment` (`health_port: 8080  # probe` was never probed); the POSIX monitor
no longer skips the first line of `launchctl list` on a guess about its header.

**Installers and the scheduler.** `bootstrap-registry.ps1` re-run on a
bootstrapped registry still fills an empty `PROJECTS_ROOT`, and a drive root
(`C:\`) is recognised as a drive. `sync.cmd` keeps a `!` in an argument (delayed
expansion is on only for the echo that writes the args file). `install.sh`
survives a failing helper instead of ending a full install without a manifest.
`gen-scheduler.py` takes `--bash` and doubles `%` in `Description=`. The
optional `cron/incident-extract.py` gets a 30-minute ceiling.

**Smaller.** `mcp-probe.py` reports a non-string or non-list `args` as that
server's failure instead of ending the run; `claude-switch.ps1` recognises an
ollama or ccr backend on an IPv6 host (`[::1]`); `self-test.ps1` finds Python
through the deployment's `PYTHON_EXE`, the `py` launcher and the newest
`Python3x` instead of two hard-coded versions; backlinks keep a link to a
same-named page of another project.

### A second sweep: the 28 findings the weekly auto-review filed

`ClaudeCodeReviewWeekly` filed 28 findings on 2026-09-19. Twenty-seven were real
and are fixed here; the one that was not — a claim that `cron/lib/dotenv.sh`
resolves a duplicated key "last wins" — is in the local archive with the reason
(the parser's `env > dotenv` guard already makes the FIRST occurrence win, and
`tests/test_dotenv_parity.py` pins exactly that).

**An undelivered alert is no longer filed as delivered.** Both task monitors
marked a failure "already reported" BEFORE the alert left the machine, so one
failed Telegram delivery buried it: on POSIX for good (a failed unit does not
fail again on its own), on Windows until the Monday digest — up to seven days of
the "monitor down, nobody noticed" silence both scripts exist to prevent. The
POSIX monitor now writes its seen-state only after a successful send, and the
Windows one snapshots the file at the start of the run and restores it when
delivery fails. `save_seen()` writes through a temp file + replace, like every
other state writer here.

**Telegram: a whitespace-only message, and a message sent twice.** The empty
check ran on the raw argument while the splitter sends `strip()`ed text, so a
message of only newlines reached the Bot API as `text:""` (HTTP 400). And
`--retry 2` on a POST re-sent `sendMessage` whenever a reply missed
`--max-time 30` — the request had already arrived. Both gone.

**Guards that did not fail closed, checks that were blind.**

- `git-push-all.sh::guard_protected_deletions` waved a deletion through when the
  secret-scan library was not loaded, alone among the guards in that file; it now
  fails the repo, and the caller acts on that.
- `bundle-status.py` printed a green `[config]` section for a misspelt
  `WIKI_LLM_PROVIDER`: the unknown name left an empty chain, so every key check
  below it had nothing to iterate.
- `check-doc-counts.py` had stopped checking the documented default provider two
  releases ago — the regex still looked for an `os.environ.get(...)` default that
  `utils.py` no longer has. It reads the current shape and, like its
  `DEFAULT_CHAIN` sibling, now says so when it cannot.
- `mcp-probe.py` counted a server whose `tools/list` timed out as OK, so the run
  ended "all good" with exit 0 over a server no MCP client can use.
- `self-test.ps1` called python's `find_spec` and `git config` outside
  `Invoke-Checked`: under `$ErrorActionPreference='Stop'` a single line on stderr
  — the interpreter noise step 8 exists to diagnose — killed the whole run.
  `PYTHONIOENCODING` is also restored where the console encoding could not be
  changed, instead of leaking to every later child.

**Windows Task Scheduler.** `sync.cmd` passed its own path and its temp file into
a PowerShell `-Command` inside single quotes, so a profile holding an apostrophe
broke the parse and the self-elevation silently did nothing — both now travel in
the environment. `sync-tasks.ps1 -Verify` gets its own exit code (4) instead of
overloading the partial-sync 3, and `-Verify -Detail` reports a boot/logon task's
repetition through `Get-RepeatDuration` rather than promising `P1D` for a task
registered to repeat indefinitely. The monitors' PyYAML-less fallback parser now
reads `enabled: no|off|False` as disabled and unwraps quoted `platform:` values.

**Quiet data loss.** `memory-update.py` recorded a digest as sent on a SUBSTRING
match, so a message the cap dropped was never offered again if it occurred inside
one that was kept. `utils.quarantine_raw` built its filename from a second-
resolution stamp plus a truncated source id, and two payloads in the same second
collided — the second write replaced the only surviving copy of the first.
`atomic_write_text` used a pid-only temp name, which two threads of one process
share. `wiki-build-index.py` writes the `_log.md` skeleton atomically (an
interrupted run left an empty one that `exists()` then protected for ever) and
survives a page deleted between the glob and its `stat`.

**Smaller things.** `_file_lock` checks its deadline on the failed-steal path too,
so a lock file held open by another process no longer hangs the caller for ever
past `LLM_LOCK_WAIT`. `bundle_install.py` keeps the `export ` prefix when filling
an empty `.env` line. `claude-switch.ps1` anchors the port when it names the
current backend, so `:3456` no longer matches `:34567`. `test-sweep.py` reads
`TEST_SWEEP_TELEGRAM` through `_env_bool`, so `off`/`no`/`false` mean off.
`git-push-all.sh` in dry-run logs `[DRY] would push` and counts nothing, instead
of reporting the same `pushed=N` as a real sweep.

### OpenCode Go rejects every call without a session header

Since 2026-09-12 the gateway answers `HTTP 400 MissingSessionID` ("Request is
missing x-opencode-session and cannot be routed efficiently") to any request that
does not carry a conversation id. That is the whole provider dead — key, quota
and model are irrelevant — and it reads like an ordinary outage, so the chain
quietly falls through to the next provider and somebody pays for it.

- `PROVIDERS` grew an optional `session_header` field, declared for `opencode`.
  It is data like the rest of the table, so a future gateway with the same
  requirement is one line, not a code path.
- The id is generated once per PROCESS (`_SESSION_ID`): stable across the calls
  of one phase — one flush, one compile — which share a system prefix the gateway
  can cache. The nightly pipeline runs each phase as its own process, so a night
  carries one id per phase, and `llm-call.py` one per invocation. The script
  name is readable in the id (`bundle-<script>-<random>`): an identifier that now
  reaches that gateway, and the data matrix says so.
- Regression test asserts the header is present, identical across calls, and
  absent for providers that declare none.

### A failed print destroyed the PDF it was refreshing

`md2pdf` printed straight into the target file, so a browser that failed halfway
left its wreckage where the document had been. Downstream on 2026-09-13: with an
interactive Edge running, the headless print was intercepted and a 10-page trip
itinerary became a one-page PDF reading `ERR_FILE_NOT_FOUND · Microsoft Edge`.
The caller logged the error and carried on, so the broken file stayed in place as
the current one — and the `.md` it was built from is no backup, because the whole
point of the pair is the PDF someone carries offline.

- The print now goes into a sibling temp DIRECTORY and `os.replace`s the target
  only once the result is a plausible PDF. Any failure leaves the previous
  document exactly as it was; the error message says so. A directory, not just a
  temp file: an Edge that hands the job to a running instance returns 0 long
  before that instance writes, and the late file then lands under a name nothing
  cleans up. Browsers do not create missing directories, so removing this one
  closes the door on the straggler.
- `browser_candidates()` replaces the single `find_browser()` at the print site:
  every installed browser is tried in turn. "Installed" is not "will print".
- "Plausible" grew a second test in this release: the PDF's `/Title` must be the
  page's own `<title>` — Chromium titles an error page with the URL that failed,
  so a printed error page never replaces a document.

### The provider chain has one voice when it is down

When every provider in `DEFAULT_CHAIN` fails, each task logs its own bad night
and carries on; nothing said "this machine has no LLM at all". Upstream that
state lasted two full nights before anyone noticed.

- `record_chain_dead()` writes the fact to `cron/state/chain-dead.json` —
  deliberately without alerting from the library, which would mean a hundred
  messages a night and an outbound channel for every task that calls it.
- The task monitors report it — once per outage, as the first line of their
  message, repeated only in the Monday digest. The monitor needs no LLM and ships
  enabled; the healthcheck, which the privacy docs suggest switching off, speaks
  only where no monitor runs, and skips its own LLM call while the chain is down
  instead of paging "analysis failed" about the same outage.
- An outage ends after a full day without a failure, counted from the LAST one:
  counted from the first, a three-day outage restarted every 24 hours and was
  reported again each morning.

### A crashed boot service read as healthy forever

For a task triggered `AtStartup`/`AtLogOn` the scheduler's own answer carries no
information: `LastRun` is the moment the machine booted and the result stays 0
for as long as the task counts as "running". A daemon that started and then died
looked healthy indefinitely.

- New optional registry field `health_port`, validated by
  `scripts/check-registry.py`. Both monitors — the Windows one included, which
  had not read it — probe loopback through one shared implementation
  (`cron/monitor_checks.py`) and report a closed port as a failure whatever the
  exit status says. A task seen healthy is forgotten, so a second crash alerts
  again.
- Tasks that do not declare it are never probed.

### "Nothing to compile" covered a lost night as well as an idle one

`wiki-compile-sessions` exited 0 whenever there was no new daily log — including
the night flush FAILED and left its raw material in `.pending`. Upstream stood two
days without an LLM provider while this task reported `rc=0`.

- Non-empty `.pending` now means failure, with `process_rc=1` in the ledger —
  but only for drafts older than the start of tonight's flush (read from the
  ledger), and never in dry-run. The first version of this check paged every
  night of a fresh install's preview week, and on a draft a hook wrote between
  flush and compile.

### Privacy: what left the machine that should not have

- **The policy compared names as typed.** `skip_projects: [claudebundle]` closed
  the transcripts of `…-ClaudeBundle` but not its feedback, incidents and
  sessions files. `project_allowed()` now normalizes both sides, so every
  collector honours every spelling.
- **Hooks and flush named the same session differently.** `encode_cwd` replaced
  three characters where Claude Code replaces every non-alphanumeric one, so a
  hook missed `skip_projects` for a project flush denied. Drafts are now
  attributed by the transcript's own directory, carry `Dir:`/`Day:` header
  lines, apply `skip_dirs`, and are written atomically.
- **A typo in `bundle.local.yaml` was a policy that did nothing.** An unknown key
  is a config error; one within two edits of a real key (`skip_project:`) marks
  the manifest broken, which denies every project.
- **`local` sent transcripts through a proxy.** `requests` applied `HTTP_PROXY`
  to loopback and followed redirects. A local-only call now ignores proxy
  settings and refuses redirects, and `localhost`/`*.localhost` must resolve to
  loopback addresses only.
- **Unmasked payloads.** memory-update's cross-notes prompt, its memory files
  and the compaction handoff (transcript tail, `/compact` focus and the handoff
  file) now go through `masked()`; memory-update's prompts fence their data as
  untrusted.
- **md2pdf could print local files into a committed PDF.** `<iframe>`, `<embed>`
  and `<object>` pointing at `file:` rendered `.env` contents on Chrome and Edge.
  The page prints under a Content-Security-Policy; relative links no longer become
  `file:///C:/Users/<name>/…` link targets inside the PDF.
- **md2pdf-sync ignored the privacy policy** and sent file names and stderr to
  Telegram. It skips denied projects and reports relative paths only.
- **test-sweep leaked bundle settings into a foreign project's pytest.** The list
  of names to strip came from a template the installer does not deploy. It is now
  generated into `cron/lib/env_names.py` and checked in CI.
- **The generic masker mangled prose.** `foreign key:`, `sort key:`, `hotkey=`
  are left alone, and a named marker (`[REDACTED-GITHUB-TOKEN]`) is no longer
  overwritten by the anonymous one.

### Git guards a path, a typo or a merge could walk past

- **The nightly sweep committed what it staged itself.** `git-push-all.sh`
  checked sensitive names before `git add --all`; an untracked `credentials.json`
  went to origin with `pushed=1`. It now checks after staging, and the outgoing
  commits by name as well as content — for what the remote lacks, not the whole
  branch. It also resolved `GIT_NET_TIMEOUT`, `PYTHON_EXE` and `BASH_EXE` before
  loading `.env`, so values set there never reached it.
- **Non-ASCII paths were invisible.** Git quotes them by default, and no name
  pattern matched `"\320\277…/.env"`. Every gate lists paths through one NUL-safe
  helper.
- **One bad line in `.sanitize-patterns` switched the denylist off everywhere**
  (`grep -f` exits 2, read as "no match"). One loader handles UTF-16, BOM and
  CRLF, and a pattern that does not compile blocks and names the line.
- **pre-push gated no file names**, did not scan binary blobs or annotated tag
  messages, and its fast path could miss a UTF-16 blob. All covered; the precise
  pass reads only the blobs the fast path names — a first publication of a large
  repository through `github-push.sh` went from minutes to seconds.
- **`github-push.sh` read patches**, which show nothing for a merge commit. All
  four checks read the objects a publication carries.
- **pre-commit failed open** without `secret-scan.sh` (D-10 said otherwise), and
  scanned only UTF-16 among binary files.
- **`git merge` ran no guard.** New `.githooks/pre-merge-commit`.
- `tests/test_githooks.py` drives the hooks and `github-push.sh --check-only`
  against real repositories: renames, Cyrillic folders, UTF-16, CRLF messages,
  force pushes, evil merges, a commit that removes a leak.

### The wiki pipeline: re-sent, lost or stuck less than it claimed

- **A second `## <project>` in a daily re-sent the first.** Compile marks each
  section separately; old merged markers still count.
- **Feedback and incidents went out two nights running**, and a truncated
  transcript was re-read every night. Sources are marked by content, one offset
  key per transcript.
- **A rejected path never reached the retry ceiling** (`kind` stayed `ok`), and
  compile-kb crashed the whole run on one article that was not UTF-8. Both are
  counted failures of that one source now.
- **`--replay` changed state in dry-run**, cleared `demo-app` for `demo`, and
  crashed whenever there was a marker to clear. It previews in dry-run and is
  scoped to its project.
- **A stolen lock was released by its previous owner**, turning the LLM queue
  into parallel writers. Locks carry a token; the state ledger uses an OS lock,
  with the old scheme only where the filesystem has none. `state_add` reports a
  marker it could not record.
- **A negative integer flag became "unlimited"** — it is now an ERROR and keeps
  its default — and one bad byte made a transcript read as empty with no log
  line; the byte is replaced and logged, and an unreadable file is carried over
  to the next night instead of being filed as a trivial session.
- **Crashed phases left no ledger row**; flush, compile and compile-kb now use
  `terminal_record`. Reading a corrupt `.processed.json` no longer writes a copy
  per call.
- **A daily with a policy-denied section was marked compiled anyway**, so the
  section never compiled once the policy allowed it — and a manifest that failed
  to parse for one night (which denies everything) finalized every daily it
  touched with nothing sent. Denial now means "not tonight"; `--replay
  DATE#project` remains for anything older.
- **The out-of-project quarantine saved the reason, not the change** (arguments
  in the wrong order), and quarantined changes now keep non-Latin text readable
  instead of `\uXXXX` escapes.
- **A project named `project-alpha` normalized to `main`.** It keeps its own
  name; offsets and denials recorded under the old one are honoured.
- **`dry_run_until: confirm`** keeps the preview until a date is written; a dated
  window sends one summary of what the preview would have sent, on its last night.
- Compile shows the model page bodies without frontmatter, linked pages first.

### The LLM layer: whose fault a failure is, and for how long

- **401 and 404 were "deterministic"**, so a revoked key quarantined every source
  after three nights — still quarantined once the key was fixed. Only
  400/413/415/422 are the payload's fault now; 401/404 and other 4xx are `config`,
  408 and non-retried 5xx `transient`.
- **The breaker renewed every latch on each new one** and held a transient
  outage for six hours. Each provider keeps its own timestamp; `config` latches
  6 h, `transient` 30 min, and `local` never leaves the process (≤ 5 min).
- **An unconfigured optional fallback made every dead chain a config problem.**
  Only providers that are set up count toward the verdict.
- **`WIKI_LLM_PROVIDER=claude` could bill the API instead of the subscription.**
  In `-p` mode Claude Code uses `ANTHROPIC_API_KEY` whenever it is present, and
  the CLI inherited one loaded from `.env`. The child now gets no `ANTHROPIC_*`
  variable, and the caller's own environment is left alone — the old code popped
  variables out of the parent process for the rest of its run. The
  `ClaudeWarmWindow` ping withholds every `ANTHROPIC_*` too, not five by name
  (`ANTHROPIC_DEFAULT_HAIKU_MODEL` remapped the model it asks for).
- A 401/403 for a per-call model override no longer takes the provider away from
  every other task.
- `config_report()` / `bundle-status` answer why nothing went out: per provider,
  key set or not, model, endpoint, breaker state, and the last dead chain.
- `WIKI_LLM_PROVIDER=claude` finds npm's `claude.cmd`.

### Claude Code hooks

- **session-telegram fired after every answer** (`Stop` ends each response) and on
  every notification type. It is Notification-based, times a task from the last
  prompt a human typed, and has a per-session cooldown
  (`CLAUDE_STOP_ALERT_COOLDOWN_MINUTES`).
- **bash-deny.yaml missed the spellings it promised** (`git push origin main
  --force`, `rm -r -f /`, `rm -rf ~/`, `+main` refspecs), and the first matching
  rule hid a later `deny`. Every rule is evaluated and `deny` wins; the table is
  tested row by row, with rows proving nothing was widened.
- **The BOM guard broke UTF-16 and CP1251 files.** `text-encoding-guard.py`
  leaves them alone, also keeps `.sh` free of BOM and CRLF, and writes
  atomically; `ps1-bom-guard.py` stays as a compatible name.
- **A killed `/compact` hook left a marker that cost 45 s** on every session
  start. The writer is always detached and its marker carries a deadline;
  `/compact <focus>` now steers the handoff.
- SessionEnd gets its own timeout, hook reports reach the model
  (`additionalContext`), and SessionStart warns when scheduled tasks have
  recorded nothing for two days — the only alarm left when a password change
  stops every task, watchdogs included.
- `bundle-status` no longer writes a quarantine copy on every run against a
  corrupt ledger, and `bundle-status.py --hooks [--smoke]` checks that each
  configured hook's interpreter and script exist and that the bundle's own hooks
  run cleanly.

### Alerts that looked delivered, and monitors that saw less than they said

- **`python3` could be the Microsoft Store stub.** `runtime.sh` accepts an
  interpreter only after it runs; `telegram-send.sh` exits 1 when the splitter
  produced nothing, instead of letting callers log "Alert sent".
- **Localized `schtasks` output** turned each repeated header into a phantom task
  that alerted as failed on ru-RU; a repeat of the first row is skipped in any
  language.
- **Findings watch** read `projects_root` before loading the manifest, and fell
  back to the bundle's parent directory; it now takes the manifest's value and
  reads no project without one.
- **Stale verdicts are reported once** per task and bucket (`runs.py stale
  --seen`), on both monitors, with a Monday digest; a task whose `platform:`
  excludes the host is never "owed" a run.
- The Windows session-0 check covers S4U tasks and flags an S4U task on a UNC
  path.

### Tasks

- **memory-update marked messages sent before the provider saw them**, so a
  failed night was never retried; a project deferred from a full prompt could be
  lost for good. Both fixed; `sent_hashes` is bounded.
- **test-sweep:** failed → env → ok now closes its finding; temp cleanup touches
  only its own `sweep-run-<pid>` directories.
- **md2pdf:** `MD2PDF_TIMEOUT` is one budget for the whole run and callers wait
  30 s longer, so no half-written `.md2pdf-*` directory is left for the nightly
  sweep to commit (the sweep excludes them too).
- memory-update and md2pdf-sync write a ledger row on every exit, crashes
  included; `*.diff` logs are rotated; an AGENTS.md autofix that grows the file
  past 1.5× is refused.

### Windows: registry, installer, switcher

- **`description: >-` reached Task Scheduler as `>-`.** `check-registry.py`
  rejects anything the syncer's subset parser cannot read, and `self-test.ps1`
  compares that parser with PyYAML field by field — which found the `enabled: no`
  bug above.
- **`timeout_hours` became required**, and a schedule that would run differently
  under systemd is rejected where the POSIX generator runs.
- **Every SHA-256 the Windows scripts take goes through .NET now (`Get-Sha256`),
  not `Get-FileHash`.** In Windows PowerShell 5.1 `Get-FileHash` is a FUNCTION of
  the `Microsoft.PowerShell.Utility` module, not a cmdlet of the engine, so where
  that module does not resolve by name it is absent while `Test-Path` and
  `Select-String` around it keep working. On GitHub's windows-2025 image it does
  not resolve: `install.ps1` wrote `.bundle-manifest.json` with no hashes in it
  and reported success, and the next upgrade would have kept a registry it should
  have replaced. `uninstall.ps1` would have read every file as edited, and
  `sync-tasks.ps1` would have stopped redistributing the launcher. The spelling
  is unchanged (uppercase hex, no separators), so manifests written before this
  still compare. `tests/test_ps_portability.py` holds the rule for all six
  functions that module exports.
- **The full tier's dependency probe failed under Windows PowerShell 5.1,
  however complete the install was.** `Preflight-Full` asked python for
  `u.find_spec("requests")`, and 5.1 does not escape a double quote embedded in
  an argument it hands to a native exe: python received `u.find_spec(requests)`,
  raised `NameError` and exited 1, with the traceback swallowed by
  `Invoke-Native`'s `2>$null`. Every `-Profile full` install stopped there
  saying the runtime deps were missing, and the one fix it printed
  (`pip install -r requirements.txt`) could not change the answer. The module
  names are single-quoted now, like the version probe three lines above them.
  The CI PowerShell job parse-checks `install.ps1` under 5.1 but never runs its
  preflight, which is why nothing caught this.
- **`logon_type: s4u`** — tasks that run before logon without a stored password.
  Opt-in: S4U has no network credentials, so shares, Git Credential Manager and
  authenticated proxies fail. INSTALL.md has the "changed my Windows password"
  runbook.
- `install.ps1` recorded the bootstrapped registry, and a user's merged
  settings.json, as its own — `uninstall.ps1` would delete them. Lite no longer
  installs `/wiki`. A re-install now replaces a bootstrapped registry and a
  `wiki/index.md` nobody changed (the registry after a backup), as `install.sh`
  does, instead of keeping the old template forever.
- Neither installer deploys `commands/README.md` any more: Claude Code turns
  every `.md` in that folder into a slash command, so it appeared as `/README`.
- `get-key.ps1` and `claude-switch.ps1` read `.env` under `CLAUDE_CONFIG_DIR`.
- `uninstall.ps1` unregisters only its own deployment's tasks and says what
  actually happened; it and `self-test.ps1` honour `CLAUDE_CONFIG_DIR`.
- `sync-tasks.ps1`: a launcher on a mapped drive is caught, `-Verify` leaves no
  transcript, `-Verify -Detail` shows registered vs wanted, the `.env` parser ships
  with the deployment, and a repetition on a boot/logon trigger is registered.
- `claude-switch.ps1` no longer recreates the `.bak` holding the old key, and a
  typo in `OLLAMA_HOST` no longer kills `status`.
- **`self-test.ps1` reads a check's output at full width.** `Out-String` wraps
  every line at the console's, and the checks match anchored patterns against
  that text — `^browser=(...)$` on a path, whole lines by prefix — so on an
  80-column console a long enough path came back in two pieces and the check read
  the first one. The same wrap failed a `uninstall.ps1` test locally while it
  passed on CI's 120 columns.
- `self-test.ps1` no longer byte-compiles a whole drive when a deployment has
  exactly one of `cron/`, `hooks/`, `bin/` (a single path was splatted character
  by character), and prints non-ASCII output intact.

### POSIX

- **`scripts/install.sh`** (`--profile lite|full`) and **`scripts/uninstall.sh`**:
  the full tier on Linux and macOS was seven manual commands. Same manifest as
  `install.ps1`, user files preserved, units generated and installed only on
  request, uninstall by manifest. `install-lite.sh` now merges settings.json.
- **`gen-scheduler.py`** repeats past midnight like Task Scheduler (systemd's
  `HH/N` stopped at 23:00), gives `AtStartup` + `repeat_every` a boot timer, and
  `--check` reports installed units that drifted from the registry (exit 3).
- **`mcp-probe.py`:** the handshake timeout is real, a chatty stderr no longer
  deadlocks it, `--check-wrappers` sees `cmd /c npx -y …` and project
  `.mcp.json` files.
- **Four `.env` parsers, one contract:** Python, bash, PowerShell and the VBScript
  launcher are compared on one fixture — one surrounding quote pair removed, no
  inline comments, the first occurrence of a key wins; the launcher reads UTF-8
  and runs `kind: cmd` with its quotes intact.

### Tests and CI

- **The suite wrote into the checkout it tests.** Every run added 18 rows to the
  real run ledger, a log-retention log and an empty `%TEMP%/sweep-run-<pid>` — 150
  had piled up on one machine — because modules imported at collection resolved
  their paths before the sandbox existed. The sandbox is now set before
  collection, and a run that writes into `cron/{logs,state}`, `wiki/`,
  `FINDINGS.md` or `%TEMP%` fails. A bundle module a test evicts from
  `sys.modules` is put back after it: two tests failed only in a full run
  because one test had swapped `runs` under the modules holding it.
- **Under `CI=1`** a dependency skip in setup or collection is a failure, not
  only in the call phase, and a fast-suite test over 3 s fails.
- **The fast suite had outgrown its 60 s budget** (it tripled in this release).
  By measurement, the guard scripts' mutation tests — each copies the tree and
  runs a guard in a fresh interpreter — and the env guard's staleness test are
  `integration` now; CI runs them in both jobs.
- **One `bash` fixture:** tests that need a POSIX shell fail on Windows without
  one; `skipif(bash is None)` turned the git-guard tests into silent passes on
  the platform the bundle is written for.
- **The sandbox cleared 30 of the 59 settings the `.env` template names.** It now
  clears all of them (from the generated `cron/lib/env_names.py`), and the suite
  refuses to start when a `home-claude/.env` or `bundle.local.yaml` sits in the
  checkout — `_load_dotenv` would put exactly the cleared values back. A run also
  fails if the checkout's `git status` changed.
- **The Windows CI job runs pytest** — the fast suite and `-m integration` — so the
  PowerShell, Task Scheduler and cscript tests run somewhere. Checks that depend
  on the runner rather than the commit are shaped for a fresh machine: the
  schtasks parser is tested on Windows' own tasks, and the three md2pdf prints
  through an installed browser stay local (the logic is covered with the browser
  stubbed). CI's compileall treats a SyntaxWarning as an error and covers
  `scripts/` and `tests/`.
- **Two tests failed only when `--basetemp` was deep.** The retry-ceiling test and
  the demo test build trees whose deepest file — a wiki page's atomic
  `<page>.md.<pid>.<uuid>.tmp` — lies over a hundred characters below the test's
  root, and Windows without long paths refuses 260. Under a `--basetemp` in an
  agent's scratchpad they crossed it or not by the number of digits in the PID.
  They now build at the top of `%TEMP%` (`short_tmp_path`), and the pipeline and
  guard fixtures no longer copy the checkout's `cron/logs` and `cron/state`.
- **Every test is limited to 30 s** (pytest-timeout, `timeout = 30` in
  `pytest.ini`): a hung test fails with its name instead of holding the run. CI's
  integration steps pass `--timeout=300`. `--durations=10` left `addopts` — it
  belongs to whoever measures.
- **The fast suite runs with `-n auto`** (pytest-xdist, in requirements-dev.txt):
  one after another it takes ~85 s on Windows, over its 60 s budget, spread over
  the cores ~30 s. CI still runs it serially.

### Docs, and the guards that keep them honest

- **The privacy matrix said "on" for three phases registered off**, and its guard
  counted a task disclosed if its name appeared in any cell of any row.
  `check-io-matrix.py` checks the Default state per task named in the row;
  `check-doc-counts.py` checks "off by default" per row of the task table.
- **`check-io-matrix.py`'s signal patterns held literal backspace bytes where
  `\b` was meant** — since 0.16.0 only its curl and Telegram signals could match
  anything. Fixed, and a task that sends to Telegram must say so in both its
  `# bundle-io:` header and its matrix row, which found the gap in
  `git-push-all.sh`, `memory-update.py` and the healthcheck row.
- `check-doc-counts.py` counts hooks, session hooks, skills and slash commands
  against every doc that states a number, in digits or words up to twenty;
  "Declaring MCP servers" is a mirrored section of the rules payload.
- `check-env-ref.py` sees reads through helper functions, `${X:-default}`
  self-defaults and heredocs: `WIKI_ALLOW_OFFBOX` and `WIKI_MASK_SECRETS` no
  longer show as read by nobody, and two settings missing from the template were
  added. Each guard extension has a mutation test proving it can fail.
- `docs/wiki-method.md` described idempotency, backlinks and `_log.md` the
  opposite way round; D-03, D-09, the retention window, the handoff wait and the
  session-start output are corrected; `docs/cron-architecture.md` has "Where to
  look when something is wrong".
- The `.env` template leads with the key-less `local` backend; `docs/mcp-servers.md`
  has the npm recipe the "never `npx -y`" rule was missing; the Findings rule
  asks the closing commit to name the finding it closes.

### Upgrading, and a demo that spends nothing

- **UPGRADING.md** — what each release needs from an existing install, guarded
  by a test that requires a section for the release being prepared and a mention
  of every deprecation the code reports.
- `bundle-status.py` and `self-test.ps1` list deprecated settings and hook wiring
  an older example taught (`upgrade:` advice, never counted as broken); the
  installers end with what a re-install left for you to do.
- `wiki-pipeline.py --demo` compiles the shipped example in a sandbox with the
  mock provider: the pipeline, seen working before anything leaves the machine.
- `bundle-status.py` ends with `[where to look]`: the logs, ledger and state files
  this install actually has, and `config_report()` names a key written twice in
  `.env` (the first value wins everywhere).
- `WIKI_LLM_PROVIDER=deepseek` is reminded of its changed meaning for one last
  release.

### New

- Hooks: `text-encoding-guard.py`, `sensitive-path-guard.py` (asks before
  Read/Write/Edit of `.env`, keys, credentials).
- `.githooks/pre-merge-commit`.
- `UPGRADING.md`, `wiki-pipeline.py --demo` with `docs/examples/mock-response.json`.
- `scripts/install.sh`, `scripts/uninstall.sh`, `gen-scheduler.py --check`,
  `sync-tasks.ps1 -Verify -Detail`, `bundle-status.py --hooks [--smoke]`.
- `cron/monitor_checks.py`, `cron/lib/env_names.py` (generated),
  `cron/admin/lib/registry-parse.ps1`.
- Registry: `logon_type: s4u`. Manifest: `dry_run_until: confirm`. Env:
  `MD2PDF_TIMEOUT`, `CLAUDE_STOP_ALERT_COOLDOWN_MINUTES`.

## [0.17.0] - 2026-09-11

Clears FINDINGS.md and IDEAS.md again: the 0.16.0 release closed most of that
backlog but never emptied the files, so this pass verified every entry against
the shipped code rather than against the release notes. What follows is what was
still open — plus two entries filed after 0.16.0. Eight partial or declined items
are recorded in the local archives with their reasoning; nothing was dropped in
silence.

### UTF-16 was invisible to all three secret guards

`>` and `Out-File` in Windows PowerShell 5.1 write UTF-16 by default, and this is
a Windows-first bundle. A key pasted into such a file scanned clean everywhere:
`git diff --cached` calls it binary and prints no added lines (pre-commit),
`grep -I` reports nothing (pre-push's precise pass), and the commit-message hook
read the raw bytes. 0.16.0 added `iconv` to `secret_scan_text` but the fast path
that decides whether to *call* it still grepped NUL-interleaved bytes, so the
precise pass was never reached.

- `secret_scan_decode` is now the one place that knows about UTF-16; the
  pre-push fast path strips NULs before matching (deliberately over-eager — a
  false suspicion costs one extra pass), the denylist pass and `commit-msg`
  decode first, and pre-commit reads the staged blob whole for any file with a
  UTF-16 BOM. Regression tests cover it; there were none.
- `secret_scan_diff` prints `path: +line`. It used to number the
  already-filtered stream, so a hit named an ordinal matching nothing the author
  could open.

### Configuration that lies about itself

- `dry_run_until: 2026-09-05 10:00` was silently ignored. It is not a valid YAML
  timestamp (no seconds), so it stayed a string, `date.fromisoformat` rejected
  it, and the brake was dropped with a warning nobody reads in session 0 — for
  the one field whose job is keeping a first night from shipping the archive
  off-box before anyone reads a preview. Both spellings now parse.
- `docs/llm-routing.md` still documented the OLD behaviour of an unknown
  `WIKI_LLM_PROVIDER` ("fallback to `deepseek`") months after the code began
  refusing every call. The same page, and the `.env` template, still taught
  `deepseek` as the chain's name. `WIKI_OFFBOX_FALLBACK` is now deprecated: since
  a provider name pins that provider, it says the same as
  `WIKI_LLM_PROVIDER=deepseek`.
- `config_report()` reports the two interpreters RESOLVED, and says when
  `PYTHON_EXE` names a file that is not there. In session 0 that pair decides
  whether the night runs at all.
- Tests for three invariants that had none: a flag present only in `.env` reaches
  its constant, a typo'd provider sends nothing, and the dry-run window survives
  a value carrying a time.

### Money and data the pipeline was spending twice

- **`max_input_chars` per provider.** An oversized prompt is a *deterministic*
  rejection: the retry loop cannot help, the caller counts it against the retry
  ceiling, and after three nights the source is quarantined — for a payload that
  would have been answered one paragraph shorter. It is cut before the request,
  with a visible marker.
- **A 403 latches on the second consecutive one.** The breaker persists for six
  hours across processes, so latching on the first would let one bad minute at a
  proxy hand the whole night's payload to the next provider in the chain.
- **Flush reads a delta, not the file.** A session that grew was re-read and
  re-sent whole every night.
- **Daily logs are dated by the session, not by the run.** The 02:30 flush filed
  last night's evening session under this morning's date; a backlog sweep piled a
  month into one file.
- **Compile's pair markers hash the project's own section**, so an append to a
  daily no longer invalidates every project in it and re-sends them all.

### Privacy reached the collectors it had missed

`masked()` now runs before `fence()` in flush, compile, compile-kb and the
AGENTS.md sync job — it guarded the sinks on disk but not the payloads going
out. `project_allowed()` reached compile-sessions (which sent every section of a
daily, including projects excluded after that daily was written) and the
subproject promotion in flush. The vault skeleton ships a `.gitignore` for
`daily/.pending/` and `.processed.json*`, which `ClaudeGitPushAll` would
otherwise commit. `docs/cron-architecture.md` said "No redaction pass" — the
opposite of what ships since 0.16.0 — and now describes what is and is not
masked.

### A task that stops firing has no failing run

- `ClaudeHealthcheck` reads the ledger and alerts when `ClaudeTaskMonitor` has
  not recorded a run in 30 hours. The monitor watches everything except itself.
- A task still RUNNING past its own `timeout_hours` is a failure, not the `OK`
  code `267009`. Every `timeout_hours: 72` is gone; the reasoning per task is in
  the registry header.
- `ClaudeTaskMonitorPosix` brings the same alert to `systemd --user` and
  launchd. The full tier shipped to Linux and macOS with no task-failure alert
  at all.
- A remote disk over `HEALTHCHECK_REMOTE_DISK_PCT` now decides whether to page.
  It used to be text inside a prompt.
- `terminal_record` is used by the tasks it was written for, so a crash before
  the last line still lands a row in the ledger.

### Guards that were checking less than they claimed

- `check-env-ref.py` reads `.ps1` through the bundle's own `.env` accessors.
  `API_TIMEOUT_MS` — read only by `claude-switch.ps1` — reached the template
  because somebody noticed by hand.
- `docs/config-reference.md` now indexes all THREE kinds of configuration:
  environment variables, `bundle.local.yaml` keys, and `registry.yaml` task
  fields, generated from the code that defines them.
- `self-test.ps1` checks that every rule in `bash-deny.yaml` compiles. The hook
  fails open by design, so a bad regex there means the guard allows everything
  and says nothing.
- The suite no longer writes into the repository it is testing:
  `tests/test_agents_md_sync.py` imported the real `cron/` and its `main()`
  created log files in the working tree.

### New

- `hooks/session-telegram.py` (opt-in) — one Telegram line when a session longer
  than `CLAUDE_STOP_ALERT_MINUTES` finishes or stops for a permission. Project
  name, trigger and duration; never the prompt or the transcript, and the name
  goes through the privacy gate.
- `scripts/get-key.ps1` + `claude-switch.ps1 -KeyHelper` — write an
  `apiKeyHelper` instead of the key itself into `settings.local.json`.
- `install.ps1 -Diff` — what a re-install would change, from the manifest,
  writing nothing.
- `docs/examples/` — a synthetic daily log, the page compiled from it and the
  index entry, generated with the `mock` provider. The bundle asked people to
  spend tokens before showing them the output.
- `AGENTS.md` is a pointer again (40 lines, was 97) and now names the parts of
  the repo it had never heard of.

## [0.16.0] - 2026-09-04

Clears FINDINGS.md and IDEAS.md: 40 findings and 25 proposals, resolved. Both
files are back to their canonical header. The themes below are the ones that
recurred across several entries — the rest is in `git log`.

### One implementation per cross-cutting rule

The rule existed; four rules had two or three implementations that had drifted.

- **The LLM failure taxonomy.** `llm_call_ex()` returns an `LLMResult` with a
  `kind` of `ok` / `transient` / `deterministic` / `config`, and one
  `give_up_after_repeated_failure()` in `utils` consumes it. Flush, compile and
  compile-kb had three retry policies against one paragraph of documentation:
  flush counted a PROVIDER OUTAGE against `WIKI_RETRY_LIMIT` (three bad nights
  quarantined every active project and marked its transcripts processed),
  compile replayed an HTTP 400 on an oversized chunk forever, and compile-kb had
  no ceiling at all. `transient` and `config` no longer count; only an answer
  that arrived and could not be used does. See `docs/decisions.md` D-09.
- **The file lock.** `_file_lock()` is now the one implementation; the LLM queue
  and the state ledger are two parameterisations of it. The ledger lock still
  broke a stale lock with `unlink` — the TOCTOU race the queue had already been
  rewritten to avoid — so two overlapping phases could each drop the other's
  `.processed.json` update and re-send processed sources to the provider. And
  the shared PID check did not work on Windows (`os.kill(pid, 0)` maps to
  CTRL_C_EVENT), so "the owner is dead, take over" never fired and every waiter
  sat out the full 30-minute stale timeout.
- **The credential table.** `secret_shapes.py` now also generates the
  SENSITIVE PATH list, which pre-commit, `github-push.sh` and `git-push-all.sh`
  each carried by hand and disagreed on. CI asserts all three generated tables
  match their source.
- **The .env parser.** `scripts/lib/dotenv.ps1` joins the bash, Python and
  VBScript ones, and a single fixture is now parsed by the bash and Python
  halves and asserted to agree key for key. It did not: a BOM ate the first
  variable, `KEY = value` was dropped by one and trimmed by the other, and a key
  with a leading digit was a bash ERROR that, under `set -e`, ended the load and
  silently dropped every variable below it.
- **Fragment merging.** `append_fragment()` / `rewrite_is_sane()` /
  `normalize_body()` moved into `utils`. compile-kb appended raw text and
  produced the "page becomes two versions of itself" the session compiler had
  three functions to prevent.

### Configuration that fails closed, and says what it resolved

- **A typo'd `WIKI_LLM_PROVIDER` now REFUSES every call.** It used to print a
  warning to a stderr the Task Scheduler launcher does not redirect and route
  to DeepSeek — so `WIKI_LLM_PROVIDER=lokal`, set for privacy, shipped every
  transcript off-box. This was the one place in `utils.py` where a bad
  configuration failed open.
- **`WIKI_ALLOW_OFFBOX=off` meant "on".** The old reader recognised exactly
  `0`, `false` and `no`. Both DLP switches now go through `_env_bool` with
  `on_invalid=False`: an unparseable value fails closed.
- **`WIKI_LLM_PROVIDER=chain` names the chain**; `deepseek` means DeepSeek
  alone. A value naming one provider used to select three (D-07).
- **`.env` is loaded FIRST.** `WIKI_RETRY_LIMIT` was read three quarters of the
  file above `_load_dotenv()`, so under Task Scheduler — which hands the task no
  user environment, which is why the file exists — it was always the default.
- **`config_report()`** prints the effective value and the SOURCE of every flag.
  `bundle-status`, every `--dry-run` and each nightly log now open with it.
- **`dry_run_until` covers every phase.** The heartbeat, the run ledger and
  `wiki-conflict-resolve` ignored it, so a preview week stamped green rows for
  phases that had done nothing.

### Privacy

- **Credential shapes are masked at every sink** (`WIKI_MASK_SECRETS=1`):
  `.pending/`, `cron/logs/rejected/`, `FINDINGS.md`, `USER.md` and the payloads
  sent to a provider. The masker shipped and exactly one script called it
  (D-01).
- **`save_session_tail()` honours the privacy gate.** A denied project's
  transcript tail was written to `.pending/` the moment a session ended.
- **The task monitor's findings watch honours it too** — it read every
  project's `FINDINGS.md` and put the titles in a Telegram message.
- **`test-sweep` no longer hands the bundle's own keys to foreign pytest runs.**
  Importing `utils` loads `.env` into `os.environ`, and every project's suite —
  cloned third-party repos included — inherited `DEEPSEEK_KEY`,
  `TELEGRAM_BOT_TOKEN` and `OPENCODE_GO_API_KEY`.
- **`agents-md-sync-check`'s public-repo gate was inverted.** It knew three
  hosts and called every other remote private, so a Codeberg repo, a self-hosted
  forge or a checkout with no remote had the leak gate switched OFF. Unknown now
  counts as public, which is what its own docstring always claimed.
- **`local` is offered first in onboarding.** The safest mode was documented
  only in `docs/llm-routing.md`.

### Data that was quietly lost

- **A session dropped by a failed night no longer falls out of the window.**
  The 48-hour filter was also the only thing keeping a failed source in the
  queue; two bad nights and the material was gone, with its `.pending` copy
  already deleted. `flush.seen_unprocessed` carries it regardless of mtime.
- **`_enforce_source_date` no longer overwrites a live page.** A new
  `incident-…-2026-03-01.md` next to an existing `incident-…-2026-01-05.md` was
  silently redirected onto the January page and the body replaced. Reuse is now
  limited to the append path, and enforcement runs BEFORE coalescing so two
  dated entries of one response can no longer collide.
- **A non-blind rewrite is sanity-checked** (lost wikilinks, >50% shrink) and
  falls back to an append.
- **`memory-update` no longer loses a day behind a wall.** One oversized message
  ended the cap loop, discarding every older message of the day; the window is
  now derived from the last green run (capped at 7 days) with hash dedup.
- **`[ ]` is a valid empty result.** A string comparison stricter than the
  parser turned a space inside the brackets into a deterministic failure and
  quarantined the source on the third night.
- **Project slugs keep whole names.** "My App" and "My Site" both became `my`;
  a non-Latin heading became `main`.

### Scheduling, guards and CI

- **`ClaudeWikiPipeline` is the default nightly task**; the three phases ship
  `enabled: false`. The orchestrator was already shipped and tested.
- **The VBS launcher no longer exits 0 on a failed launch.** A missing
  interpreter raised a WSH error before `WScript.Quit`, Task Scheduler recorded
  Last Result 0, and the monitor had nothing to alert about. It now logs to
  `cron/logs/launcher.log` and exits 9009.
- **`install.ps1` merges `settings.json` instead of overwriting it**, backs up
  unconditionally (including under `-Force`), pins `PYTHON_EXE` / `BASH_EXE` /
  `PROJECTS_ROOT` in `.env` from its own preflight, and no longer aborts with a
  PowerShell traceback where a diagnostic was written (PS 5.1 turns a redirected
  native stderr into a terminating error under `Stop`).
- **`uninstall.ps1` unregisters the tasks BEFORE deleting the tool that
  unregisters them.** Every real uninstall landed in the fallback branch and was
  told to run `schtasks /delete` by hand — the direct manipulation this project
  forbids everywhere else.
- **`check-agents-sync` compared two EMPTY strings** for `Coding Discipline` and
  reported it as compared. `check-io-matrix` took `bundle-io` purely on trust
  and is now cross-checked against the code — it immediately found two false
  declarations. `check-registry` now runs the POSIX generator over every task,
  so a trigger Task Scheduler accepts and systemd cannot express is caught
  instead of silently skipped. `check-env-ref` reads the `PROVIDERS` table via
  `ast`, which made twelve provider variables visible to it for the first time.
- **CI**: a 3.10 + 3.x matrix, actions pinned by SHA, `permissions: contents:
  read`, a Windows PowerShell **5.1** parse pass (the scripts execute under 5.1,
  so parsing only with pwsh 7 let 7-only syntax through), `cron/tests/*.sh`,
  `-m integration`, an encoding guard for the BOM rules, and `CI=1` so a
  dependency SKIP becomes a failure.

### New

- `docs/decisions.md` — the sanitized ADRs. The verdicts on the privacy-relevant
  proposals used to live only in the gitignored `IDEAS-archive.md`, so the
  arguments behind a bundle that sells a privacy policy were unverifiable by the
  people the policy is for.
- `docs/config-reference.md` — generated, and CI fails when it is stale.
- `/wiki <words>` + `cron/wiki/wiki-grep.py` — search the vault. Local files, no
  LLM, no network (D-05).
- `wiki-compile-sessions.py --replay DATE[#project]` — the quarantine finding
  told the reader to "re-run this daily by hand" and no such mechanism existed.
- Three hooks: `bash-guard.py` with a declarative `bash-deny.yaml`,
  `ps1-bom-guard.py`, `prompt-secret-warn.py`. And `.githooks/commit-msg` — the
  third channel to the remote, which nothing scanned.
- `tests/conftest.py` (the suite ran against the developer's real environment
  and wrote to the LIVE run ledger), `tests/test_hooks.py` (the hook layer had
  no coverage at all) and `tests/test_guards_scripts.py` (mutation tests — no
  guard script had a single test, which is exactly why one shipped broken).

The fast suite is 6 seconds, down from 35: `WIKI_LLM_PACE_SECONDS` replaces two
hardcoded `sleep(5)` calls, so the bundle's own reference implementation of its
test policy finally obeys it.

## [0.15.1] - 2026-08-30

### Fixed — a test that asked the host machine whether it should pass

CI went red on `main` at 0.15.0: `test_cleanup_removes_run_dirs_and_keeps_the_named_one`
failed on ubuntu-latest and passed on the developer's Windows box. Nothing was
wrong with `cleanup_temp_roots` — the test consulted the real world twice over.
It created `sweep-run-111` expecting it to be reclaimed as a dead run, but
`_owner_alive` resolves that through `psutil`, which is optional by design:
absent, it returns "alive" so an overlapping sweep's basetemp is never deleted.
`psutil` is in no `requirements*.txt`, so on the runner the directory was
skipped and the assertion failed. Even with `psutil` installed the test would
be a coin toss on Linux, where pid 111 is an ordinary system process.

Liveness is now stubbed in both cleanup tests, which leaves them testing the
cleanup logic and nothing else. `test_cleanup_survives_undeletable_dir` needed
the same stub for a different reason: with a live owner the directory is
skipped before `rmtree_force` is reached, so its `== []` held whether or not
the `PermissionError` was handled — green for the wrong reason. The live-owner
branch (the Saturday overlap between `ClaudeTestSweep` and `...Full`) was only
ever covered by accident, so it gets an explicit test of its own.

`psutil` stays optional and undeclared: pinning it would not have fixed this,
since the pid-namespace assumption fails on Linux either way.

## [0.15.0] - 2026-08-29

Clears `FINDINGS.md` and `IDEAS.md` completely: 26 findings and 12 proposals,
most of them paired (a finding describing a defect and an idea describing the
mechanism that would prevent its whole class). Both files are back to their
headers.

### Added — three shared libraries where there had been copies

Every one of these replaced a rule that was being re-implemented by hand, and
in each case the copies had already drifted.

- **`cron/lib/secret_shapes.py`** — one table of credential formats, with roles
  (`scan` blocks a commit, `mask` redacts output, `leak` refuses to write into
  a public repo). Three detectors kept their own list: `mask_secrets` did not
  know JWTs, `ccr-…` keys or a GCP `private_key_id`, and the public-repo gate
  knew none of those plus `AKIA` and Telegram tokens. The concrete failure that
  followed: a failing test prints a JWT → the tail is "masked" (miss) → the
  token lands in a project's `FINDINGS.md` **and** in Telegram → the nightly
  `git-push-all.sh` catches it and marks that repo FAILED every night until
  someone intervenes. `cron/lib/secret-scan.sh` keeps a literal copy (a POSIX
  hook must work with no Python), and a test asserts it is byte-identical to
  what the table generates. One fixture set, one example per format, three
  assertions — the parity test is the part that stops them diverging again.
- **`cron/lib/dotenv.sh`** — one `.env` parser for the shell tasks, replacing
  **five** verbatim copies (telegram-send, task-monitor, git-push-all,
  healthcheck, warm-window). They had drifted from the Python loader on the
  thing that matters: `export "$key=$val"` was unconditional, so `.env`
  overrode the real environment. No attacker needed — a `PYTHON_EXE` exported
  for a task was silently replaced by a stale value from the file, and a
  `PATH=` line changed which `curl` and `python` the script went on to run.
  Now **env > dotenv**, as `utils.py` always claimed.
- **`utils.iter_md_lines` / `sub_outside_fences`** — "a heading inside fenced
  code is not a heading", as an API rather than a habit. Six functions honored
  it with near-identical loops; the seventh and eighth did not. `_LLM_H2_RE`
  demoted `## …` lines inside ``` blocks, editing the user's own markdown
  examples into the daily log, and `parse_daily_by_project` started a new
  project section on such a line, cutting a code block in half across two
  projects. All eight now go through the iterator.

### Added — bounded retries, so a broken source stops replaying forever

"Never finalize a source we failed on" is right and load-bearing, but it had no
ceiling. A **deterministic** failure — the model answers and the answer is
rejected (a path `normalize_wiki_path` refuses), or a payload that reliably
trips a provider filter — replayed identically every night: same call, same
rejection, same `exit 1`, same morning alert, no run any closer to succeeding.

After `WIKI_RETRY_LIMIT` nights (default 3) the source is quarantined instead:
payload to `cron/logs/rejected/`, ONE `[P2]` entry filed in the bundle's own
`FINDINGS.md` naming it, marker set, retries stop. A **transient** failure (the
provider never answered) does not count towards the limit — waiting really does
fix that one. `bundle-status.py` reports how many sources are in that state,
which also answers the older question "the pending queue keeps growing, but
behind which source?".

### Added — a real off-box switch, and the honest description of the old one

`WIKI_OFFBOX_FALLBACK=0` was documented in `utils.py` as forbidding any call to
a provider outside the machine. It never did that: it is checked only from the
SECOND element of the chain, so on the shipped default the first, off-box call
to DeepSeek happened anyway — and with `WIKI_LLM_PROVIDER=local` the chain is
not used at all, making the comment's scenario impossible for a different
reason. `docs/llm-routing.md` had it right ("it is not a DLP switch"); the code
that people actually read was the part that lied.

**`WIKI_ALLOW_OFFBOX=0`** is now the switch people believed they had: every
provider whose registry row says `offbox: True` is refused on every call, first
one included, with the same "nothing was sent" message as the local-only
endpoint check. "Fully local" is one variable instead of a provider setting
plus a belief about when the chain fires. The `[llm] provider=…` line and
`bundle-status.py` both say when it is on.

### Added — the privacy matrix is now generated-checked, not maintained by hand

`docs/cron-architecture.md` § "Data, cost & publishing per task" is the page a
user reads to decide whether to enable a task, and it was the only such page
nothing verified. It had already drifted, on the most invasive task in the
bundle: `ClaudeAgentsMdSyncCheck` appeared in no row, so the section's blanket
"everything not listed here is local-only" covered a job that sends every
project's **entire** `CLAUDE.md` and `AGENTS.md` to a provider, spends tokens,
and rewrites files inside your working copies.

Every task script now carries a machine-readable `# bundle-io: offbox=… money=…
writes=…` header, and `scripts/check-io-matrix.py` (CI + self-test) fails when a
task that sends, spends or writes anything is missing from the table. Same
pattern as the `DEFAULT_CHAIN` guard: the code is the source, the doc reflects
it. The missing row is written, and worded as strongly as the task deserves.

### Added — the artifact ledger covers every task, and knows when it is stale

`cron/runs.py`'s contract said "every LLM task writes ONE terminal record", and
five did. `ClaudeAgentsMdSyncCheck` — the sixth, and the one that edits other
people's files — wrote none, and its `main()` returned no code at all, so a
night where every project failed to reach the provider exited 0 and looked
exactly like a clean sweep. It now records, and exits 1 when it had pairs to
check and examined none.

The deterministic tasks are instrumented too (`test-sweep`, `log-retention`,
`wiki-build-index`, `wiki-lint`, `md2pdf-sync`, `git-push-all`, `task-monitor`,
`warm-window`): "ran and produced nothing useful" is exactly as invisible for
them — a sweep that finds no suite, a retention pass pointed at the wrong tree,
an index rebuild over an empty vault all exit 0.

Second gap, in the reading rather than the writing: `bundle-status` printed
`[ok] task: green (… last 2026-05-01)` in August. The ledger records the last
RUN, not the current state, so a verdict older than the task's own schedule
(derived from its registry trigger — Daily 2d, Weekly 10d, Monthly 40d) is now
marked `STALE`, and `claude-task-monitor.sh` alerts on it. Task Scheduler's
Last Result can never catch this: a task that stops firing has no failing run.

Finally, the ledger itself is bounded. `runs.jsonl` was deliberately exempt from
retention (its mtime is the last write, not the age of its contents) and had no
other limit — thousands of lines a year, re-read whole on every status check,
in a bundle that teaches "don't create unbounded logs". It is now sliced per
calendar year, and readers open only the two newest slices.

### Added — a safe first week (`dry_run_until`)

`WIKI_BACKLOG_MAX=0` protects the archive but not the first **night**:
everything from the last 48 hours reached the provider before anyone had read a
`--dry-run` preview. `dry_run_until: YYYY-MM-DD` in `bundle.local.yaml` holds
every phase in preview mode until that date. The installer sets it a week out
on a fresh manifest (never on a reinstall). It expires by itself, which is the
design — a flag you must remember to remove is a flag that stays on for a year.

### Added — SessionStart has a context budget

The hook runs at EVERY session start, making it the most frequently paid
component of the bundle, and it was the only one with no size limit at all:
`get_project_log` capped itself at 120 lines and the page preview at 12 pages,
while `wiki/index.md` and the daily log — an LLM digest of every project's day,
tens of KB on an active machine — were read whole. `SESSION_START_MAX_CHARS`
(default 8000) is now a total budget spent in priority order (handoff → recent
pages → project log → index → daily); what is cut says so and names the file
holding the full text. The daily contributes only the CURRENT project's
section, which is the part that bears on the session at hand.

### Fixed

- **`ClaudeTestSweep` no longer reports "tests are failing" for a project that
  simply has no pytest.** `interpreter_for()` picks the project's own venv;
  `python -m pytest` there exits 1 when pytest is not installed, which
  `EXIT_STATUS` read as `failed` — so the sweep filed a `[P2]` in somebody
  else's `FINDINGS.md` and alerted about a suite it had never run. New status
  `no-pytest`, outside `ALERTING`, alongside the `no-tests` exemption that was
  already there.
- **The sweep now reports recoveries and closes its own findings.** Red → green
  sent nothing, so nobody learned the fix had worked, and the `[P2]` entry it
  had filed stayed open forever in a file whose entire contract is "open entries
  only". It now sends its own line and deletes the entry it filed. Transitions
  between two red statuses (`failed` → `timeout` → `failed`) also each passed
  the change filter and appended another entry about the same broken suite;
  there is now at most one open entry per suite.
- **Two concurrent sweeps no longer delete each other's temp trees.**
  `cleanup_temp_roots()` removed every `%TEMP%/sweep-*` directory, and
  `MultipleInstancesPolicy=IgnoreNew` is per task NAME — `ClaudeTestSweep`
  (daily 05:15, 2h timeout) and `ClaudeTestSweepFull` (weekly Sat 07:00) are two
  different names whose windows overlap on Saturdays. Whichever finished first
  wiped the `--basetemp` the other was writing into, and `is_env_failure` does
  not classify that as an environment problem, because the directory did not
  fail to be cleaned up — it vanished from under a running pytest. Cleanup now
  skips directories owned by a live process. (Also: the two globs were
  `sweep-run-*` plus its own superset `sweep-*`, so every directory was visited
  twice.)
- **`WIKI_LOG_RETENTION_DAYS=0` no longer deletes every log.** `_window()`
  explained at length why a negative window is refused and let `0` through, where
  the cutoff lands at `now` and everything — including the log written half an
  hour earlier — is older than it. Nobody types 0 meaning that. It now means
  "keep everything", which is what it reads as.
- **`ClaudeLogRetention` writes a log.** The docs said "each script writes its
  own log" and "the hidden launcher does no redirection"; both were true and
  together they meant a Password task in session 0 wrote its whole output to
  nowhere. An `exit 2` from a malformed retention window left no trace at all:
  rotation stopped for weeks, the task monitor saw `LastTaskResult=2`, and the
  reason was visible to no one.
- **`bodies_withheld` is per change, not per project.** Page visibility is
  recomputed for each part (`existing_pages` grows as parts feed their output
  back in), so part 3 can cross `MAX_PAGES_WITH_CONTENT` while parts 1–2 saw
  every body in full. One project-wide flag sent those earlier, honestly
  rewritten pages down the `blind_update` path, gluing the new text on as
  `## Update (…)` under the stale body — the "two versions of itself" that
  `_dedup_h1` exists to prevent.
- **`build_summary` can no longer exceed the cap it exists to enforce.**
  `share = max(500, cap // n - overhead)` let the 500-character floor win above
  ~78 projects, so the sum overshot the budget — silently, because the log line
  printed the result size without comparing it to the cap. Past that point the
  thing to cut is the NUMBER of projects, not the share; the deferred ones are
  named in the log and picked up on a later night.
- **`.githooks/pre-commit` no longer blocks the commit that REMOVES a leaked
  string.** `secret_scan_diff` deliberately looks at added lines only — "a
  commit that removes a leaked token must not be blocked, or the leak could
  never be remediated" — while step 3 (the `.sanitize-patterns` denylist)
  grepped the whole diff, `-` lines included. So the one commit that cleans a
  hostname out of the tree matched its own denylist and was refused, leaving
  `--no-verify` (which also disables the working guard) as the only way through.
- **`wiki-build-index.py` survives a missing `wiki/projects/`.** `build_kb_index`
  checked each of its directories and this one did not, so a vault without that
  folder (a split install, a hand-deleted directory) crashed the task with
  `FileNotFoundError` instead of reporting nothing to index.
- **One page-counting rule.** The index builder excluded
  `index.md`/`CLAUDE.md`/`log.md`/`_log.md`/`BOOTSTRAP_RUN.md`; `bundle-status`
  excluded two of those. `wiki/index.md` § Stats and `[wiki] projects/ pages`
  reported different totals for one vault, with nothing to say which was real.
- **`ClaudeAgentsMdSyncCheck` applies the privacy policy in the right
  namespace.** It walks git checkouts, whose directory names are not the
  resolved slugs the policy is written in. With a non-empty `project_map` the
  two differ, and `skip_projects: [finance]` failed to exclude a working copy
  sitting in a directory called `myapp` — while the docs promise ONE policy
  honored by EVERY source. New `working_copy_allowed()` fails closed.
- **`re.split(..., 1)`** → `maxsplit=1`. Deprecated since Python 3.13, and the
  bundle supports 3.10+, so a fork running `-W error` in CI already fails on it.
- **`settings.example-with-hooks.json` no longer widens `permissions`.** It is
  offered as "the two example hooks wired in", and the README warns about
  exactly one block — but it also added `Bash(cmd.exe:*)`,
  `Bash(powershell.exe:*)`, `Bash(python:*)`, `Bash(curl:*)`, `WebFetch` and
  `Bash(git:*)` in place of read-only git. Anyone copying it for the hooks
  silently acquired the right to run any command through a shell wrapper without
  being asked; an allow-list containing `cmd.exe:*` has stopped being a list.
  Its `permissions` are now byte-identical to the default, and the README says so.
- **The AGENTS/CLAUDE mirror guard covers the blocks it claims to.**
  `sections()` split on `## ` only, so "Error Recovery" and "File Encoding" —
  H3 under `## Working methodology` in CLAUDE.md, standalone H2 in AGENTS.md —
  could not even be listed as required, and were checked in neither direction.
  Of the six required sections only three were compared by content, while the
  success message ("universal sections present in both files") read as a
  guarantee that they agreed. H2 and H3 are both indexed now, both blocks are
  compared, and the message says which sections were compared and which were
  only checked for presence.
- **CI shellchecks every shell script.** Coverage was `home-claude/cron/*.sh`
  plus `.githooks/pre-commit`, leaving out `.githooks/pre-push` (162 lines of
  `set -eu`, `git rev-list` and temp directories — the most fragile shell in the
  repo), `scripts/install-lite.sh` and `scripts/enable-guard.sh`. And a missing
  `shellcheck` printed "skipped" and passed: a silently disabled gate. It is a
  hard failure now.
- **The structure block in `CLAUDE.md` matches the tree**, and a guard keeps it
  that way. Its own table says "New file structure section | Update the layout
  block in README.md AND in this file", and nothing enforced it, so it
  accumulated a dozen missing entries while README.md stayed current.
  `check-doc-counts.py` now compares both layout blocks against the real
  top-level directories.
- **`memory-update.py` no longer points at a component that does not exist.**
  Its docstring announced that it runs `incident-extract.py` as Phase 2; no such
  file ships, and nothing describes one. It is an extension point — now
  documented as one, with a log line that says so instead of reading like a
  missing part.
- **`pytest.ini` is in English and measures what its policy demands.** It was
  the only Russian file in an otherwise English public repo, it pointed at
  `~/.claude/CLAUDE.md` as canon rather than the copy in this repo, and although
  it exists to illustrate "mark `integration` BY MEASUREMENT, never by directory
  name" it carried no `--durations`. It does now.
- **`_load_dotenv`'s comment describes what the code does.** It claimed the key
  filter "rejects e.g. 'PATH=/evil'-style lines"; `[A-Za-z0-9_]` does not reject
  `PATH` — every character is legal. What makes such a line inert is the
  `key not in os.environ` guard, which is the precedence rule itself.
- **A refused provider call no longer needs `requests` installed.** The
  local-only and off-box refusals print "nothing was sent", but `import
  requests` sat above them at function entry, so on a machine without it the
  refusal path raised instead of refusing. The import moved below the gates.

### Corrected

- The 0.11.0 entry below states that `ClaudeTestSweep` involves no LLM and that
  **"no test output leaves the machine"**. The first half is true; the second is
  not. The task sends `summary_line(res['tail'])` to Telegram — masked pytest
  output, but pytest output. The script's own docstring and
  `docs/cron-architecture.md` always said so correctly; only the CHANGELOG,
  which is what people read when deciding whether to enable it, did not.
  Historical entries are not rewritten, hence this note: read that line as "no
  test output goes to an LLM provider; a masked summary goes to Telegram".

## [0.14.0] - 2026-08-29

### Added — the md2pdf converter itself, instead of a hole where it should be

The bundle shipped both consumers of `bin/md2pdf.py` — the `md2pdf-on-edit`
PostToolUse hook and the `ClaudeMd2PdfSync` task — but not the converter, and
`home-claude/bin/` held only `_run-hidden.vbs`. Neither profile installed one.
Because the hook degrades gracefully (`skipped — converter missing`), the
feature became a silent no-op on a complete full-tier install and nothing said
so. `home-claude/bin/md2pdf.py` now ships: md → HTML (markdown-it-py, falling
back to python-markdown) → headless Edge/Chrome `--print-to-pdf`. A4, Times New
Roman 11pt, bordered tables, page-break rules that keep headings off the foot of
a page and repeat a table header across a split.

Its two prerequisites are *not* things a copy can provide, so they are surfaced
rather than assumed. `markdown-it-py` joins `requirements.txt`; the browser is
auto-detected (Windows/macOS install paths, then PATH) with `MD2PDF_BROWSER` as
the override, now a commented entry in the `.env` template. `scripts/self-test.ps1`
gained a WARN check for both, plus one for the converter's absence — the same
class of failure as before, but visible. Documented in `hooks/README.md`,
`INSTALL.md` (steps 4 and 8), `docs/cron-architecture.md` and the registry
description.

### Fixed

- **`compileall` skipped `home-claude/bin/`** in CI and `self-test.ps1` — the
  directory held no `.py` file until now. Both compile it; the self-test picks
  only the trees that exist, since a lite deployment has neither `cron/` nor
  `bin/` and `compileall` fails on a missing path.
- **`self-test.ps1` rejected `projects_root`** as an unknown `bundle.local.yaml`
  key. `cron/hooks/utils.py` has honored it since 0.11.0 (it is what
  `ClaudeTestSweep` and `ClaudeAgentsMdSyncCheck` read); only the self-test's
  copy of the key set was stale, so a correct manifest drew a WARN.

## [0.13.0] - 2026-08-26

### Added — `code-selfcheck` skill template, with its data beside the skill

Third skill template: after writing non-trivial code, check the diff against a
catalog of recurring mistakes mined from your own past reviews, before handing
the change over. `home-claude/skills/code-selfcheck/` ships `SKILL.md` plus
`catalog.example.json` — the schema (`id`, `platforms`, `severity`, `detect`,
`avoid`, `counterexample`, `status`, …) and three generic entries. No mined data
is shipped; the section "Building your own catalog" describes the loop that
produces one, including the evidence gate that keeps a cluster only when it was
actually fixed once or reported by two different models. Frequency alone proves
popularity, not truth.

The reason it ships that way is the mistake it is built around: **a skill's data
belongs next to the skill.** The source setup had this catalog living inside the
project that generated it, and the `SKILL.md` pointing at an absolute path there.
On a second machine, where that project is not cloned, the skill went inert —
every invocation fell through to the degrade checklist, with no error saying why,
because "file not found" is a valid degrade condition. `skills/README.md` now
states the rule for all three templates, and the skill reads `catalog.json`
relative to its own directory.

## [0.12.0] - 2026-08-20

### Added — `scripts/mcp-probe.py` and a rule for how MCP servers get declared

An MCP server declared through `npx -y` or `uv run` costs far more than it
looks. The wrapper never hands off — it parents the real server and stays
resident: measured, an idle `npx` wrapper held **95 MB** of commit, roughly
twice the server it had launched. It re-resolves the package on *every* session
start, measured at **6.4 s** per server with 4.0 s of that a round-trip to the
npm registry. On Windows each wrapper drags a shell and a console host along, so
one server can cost six processes. With several editor windows open, that is
exactly the pause you feel when a new one starts — and it makes local tooling
depend on the registry being reachable.

`docs/mcp-servers.md` states the rule (HTTP url when the project offers a hosted
endpoint, otherwise a direct path to the interpreter) and covers two traps that
make a working server look broken: stray output on stdout, where MCP speaks
JSON-RPC — `dotenv` v17 prints a banner there and that alone kills a session —
and packages whose `bin` is broken while `main` starts fine, which `npx` can
never reach because it always launches `bin`.

`scripts/mcp-probe.py` verifies by handshake rather than by "the process
started": it launches each declared stdio server exactly as configured, runs
`initialize` + `tools/list`, and reports stray stdout separately.
`--check-wrappers` launches nothing at all — it audits declarations, including
plugin-provided ones, and looks for wrapper processes already running. Exit code
is 1 on any finding, so it can gate a script.

### Changed — the plugin step now says what to check afterwards

A plugin can ship an HTTP config and still leave you running a local server.
Seen with `context7`: an update fetched the HTTP version and recorded its commit,
but `installPath` stayed pinned to the older npx-based copy in the plugin cache,
with nothing to indicate it. README and INSTALL now point at the check, and
`docs/mcp-servers.md` documents the fallback — declare the server yourself and
disable the plugin, remembering that tool names depend on the declaration style,
so `permissions.allow` needs updating in the same pass.

### Added — "log before you touch anything that can block" (docs/cron-architecture.md)

Companion to the existing pathing policy, drawn from a task that ran twelve
hours without writing a single log line. A `mkdir -p` on an unreachable network
share was its first statement; the ssh timeout, the integrity check, the atomic
rename and the failure alert all sat below it and never ran. Protection placed
after the point of failure protects nothing, and a `timeout_hours` far above the
real runtime buys silence rather than safety.

## [0.11.0] - 2026-08-19

### Added — a nightly test sweep, because local projects have no CI

`ClaudeTestSweep` (daily, **off by default**) runs the fast suite of every
project under `projects_root`; `ClaudeTestSweepFull` (weekly) does the same
including `integration`. A suite that turns red gets a `[P2]` entry in **that
project's** `FINDINGS.md` and one Telegram line. No LLM is involved and no test
output leaves the machine.

What makes it survivable unattended is mostly the parts that are not about
running pytest:

- **The alert fires on a CHANGE of state**, not on every red run. One unfixed
  failure otherwise sends a message every night until people stop reading them.
- **Each suite gets its own process group.** A grandchild that broadcasts
  `GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)` kills the whole console — the
  sweep included. A sweep died twice in one day with `0xC000013A` while
  finishing the suite that happened to run after one pulling in uvicorn. Both
  suites pass alone; only the adjacency broke them.
- **Each suite gets its own `--basetemp`**, inside a per-run tree. A shared
  basetemp left behind by a process with an admin token cannot be wiped by the
  next run, so pytest fails in the setup of every `tmp_path` test: that turned
  13 of 16 green suites red in one night, complete with 13 "tests are failing"
  findings. Such a run is now classified as `env` — reported as a broken
  environment, and deliberately files no findings at all.
- **A timeout kills the whole process tree**, and abandoned pytest processes
  (pytest in the cmdline, dead parent, older than an hour — all three required)
  are reaped before the run. Four orphans from finished sessions once held a
  project's files for 11 hours and made a 30-second suite time out at 610.

Enable it the same way as `ClaudeAgentsMdSyncCheck`: set `projects_root` in
`bundle.local.yaml` and flip `enabled: true`. Without it the task no-ops.
`TEST_SWEEP_TIMEOUT`, `TEST_SWEEP_TIMEOUT_FULL`, `TEST_SWEEP_SKIP` and
`TEST_SWEEP_TELEGRAM` are the knobs.

### Added — the task monitor no longer goes blind when WMI is wedged

`ClaudeTaskMonitor` read every status through CIM. A wedged `WmiPrvSE` hangs
those queries, the monitor times out — and reports **"0 failed tasks"**, hiding
real failures behind a green line. It now falls back to `schtasks` (RPC, not
WMI, and it answered in 7 seconds while CIM was down), and only calls itself
broken when BOTH paths fail. When the fallback is used, the alert says so
instead of quietly succeeding.

The parsing lives in `cron/schtasks_status.py` rather than inside the shell
heredoc, because its edge cases have to be testable: `schtasks` prints exit
codes **signed** (`-1073741510` where CIM says `3221225786`), prints dates in
the console locale, uses `30.11.1999` to mean "never ran", repeats a row per
trigger, and produces CSV that shifts columns when a task description contains
a quote.

### Added — `mask_secrets()` in `utils.py`

Anything that quotes program output can quote a secret with it — a failing test
prints the environment it was handed. Used by the sweep on every tail it writes
to a log, a finding or an alert; the same credential shapes the commit-time
guard in `cron/lib/secret-scan.sh` looks for, plus a generic `name = value`
rule that keeps the NAME visible.

### Added — a written test policy

`pytest.ini` shipped in 0.10.x without the reasoning behind it. `CLAUDE.md` and
`codex/AGENTS.md` now carry the rules the sweep assumes: two levels with a fast
default and a 60-second budget, the one-second threshold marked **by
measurement** rather than by directory name, no real clock in tests (two suites
had gone red purely on the calendar), and a "why does this test exist" bar. The
mirror guard compares the section's wording in both files.

## [0.10.1] - 2026-08-16

### Fixed — the compiler could create a page that shadows a project's own file

A session discussing findings made the compiler create
`projects/<name>/FINDINGS.md`. The normalizer rejected only `index.md` and
`_log.md`, so such a page went through — and then did two kinds of damage.

It **split the source of truth**: the review process reads the project's real
`FINDINGS.md`, not the vault, so a wiki page by that name is a second list
nobody looks at. In the vault this was found in, one project's own file sat
empty while the page held seven open findings.

It **broke links**: `[[FINDINGS.md]]` in prose means "that file in my repo",
and Obsidian resolves a bare name across the entire vault — so a link written
in one project resolved into whichever project owned such a page. That
accounted for 81 of the linter's broken-and-ambiguous-link warnings in a single
run; after the fix, one (a genuinely missing page).

`normalize_wiki_path` now rejects `FINDINGS`, `IDEAS`, `CLAUDE`, `AGENTS`,
`README` and the `-archive` variants, and `wiki-lint` no longer reports a link
to such a file as broken. The name is what is reserved, not the topic — a page
called `findings-workflow.md` is still perfectly welcome.

### Fixed — `page.MD` collected a second extension

The "add `.md` if missing" check was case-sensitive, so an uppercase extension
from an LLM produced `page.MD.md`. Found by a test written for the fix above.

## [0.10.0] - 2026-08-16

### Added — a weekly job that keeps `AGENTS.md` in step with `CLAUDE.md`

Two files describe the same project to two different agents, and they drift the
moment you edit one and not the other — invisibly, until an agent acts on a
renamed command or a path that moved. `ClaudeAgentsMdSyncCheck` (weekly, **off
by default**) compares each pair and **fixes the drift in `AGENTS.md` itself**,
writing to `FINDINGS.md` only what it could not resolve.

The interesting part is what it refuses to do:

- **It disbelieves the model where it can check.** "X is missing from
  AGENTS.md" is a greppable claim, and one live run had 5 of 12 items wrong —
  an entire file pair reported as drifted when nothing was. Such items are
  dropped before anything is written, as are items contrasting two values that
  differ only in quoting.
- **It only makes unambiguous edits.** An `old` anchor that does not occur
  exactly once is refused rather than guessed at, and edits are discarded
  wholesale if the file would shrink by more than a quarter.
- **It will not carry private data into a public repo.** For a repo with a
  remote on a public host, a replacement containing a private address or a
  key-shaped token is refused and handed to a human instead. Unknown counts as
  public.
- **It preserves the file's own line endings**, so a two-line fix is a two-line
  diff rather than a whole-file rewrite.

Enable it by setting the new `projects_root` in `bundle.local.yaml` (the parent
of your working copies — the rest of the pipeline reads `~/.claude/projects/`,
which is a different thing) and flipping `enabled: true`. Without it the job
no-ops. The privacy policy applies as everywhere else: a project it denies never
reaches the provider.

`AGENTS_SYNC_FIX_MODEL` optionally points the fix step at a stronger model than
the detection pass — worth it because this step writes files, affordable because
it fires only on real drift.

### Added — `llm_call(..., model=...)`

Pins the model for a single call instead of the whole pipeline, for the rare job
where a bad answer costs more than the call does. It is also what gets audited,
so usage accounting keeps reflecting the model actually used.

### Added — `findings_header()`

One source for the `FINDINGS.md` header. Whichever job creates the file first
otherwise decides how its header reads forever, which is how a fleet of projects
ends up with a fleet of near-identical headers (a meta-repo audit found six
variants across 22 projects).

## [0.9.0] - 2026-08-16

Two batches, no new features. First, a backport of a month of fixes from the
meta-repo this bundle is extracted from — each one was found on a live install
and fixed there first. Then the `FINDINGS.md` backlog cleared by the 2026-08-15
external review, plus one older docs-drift item.

### Fixed — the code meant to unwedge the LLM queue could break it

- **Taking over an abandoned `.llm.lock` was a TOCTOU race.** The stale branch
  unlinked the lock unconditionally: two waiters both saw `age > STALE`, the
  first removed the lock and took its own, the second removed *that fresh* lock
  and took its own — and both called the provider in parallel on one account,
  which is the self-inflicted 429 the queue exists to prevent. The lock is now
  taken over by an atomic rename, and a steal that turns out to have grabbed a
  fresh lock is undone. Covered by two regression tests.
- **A lock left behind by a dead process cost the next job the full stale wait.**
  Age alone cannot tell "the holder is working" from "the holder was killed": a
  job stopped by a timeout or a reboot leaves a lock with a fresh mtime, so every
  later call waited out `WIKI_LLM_LOCK_STALE` (30 minutes by default) before
  touching it. A waiter logs nothing while it waits, so the delay read as a hung
  script rather than a queue. The queue now checks whether the PID in the lock
  file still exists and reclaims it immediately when it does not — measured at
  four seconds instead of half an hour. The check errs towards "alive"
  (`PermissionError` and any unexpected error keep the lock), the takeover still
  goes through the same atomic rename, and the undo-check compares the signal the
  steal was based on — an age-only comparison would hand a dead owner's
  fresh-mtime lock straight back in an endless loop.
- **HTTP 403 was not latched.** 402, an exhausted-cap 429 and a network failure
  all opened the circuit breaker, but a 403 — the model not enabled for this
  account (a region opt-in nobody accepted), or a WAF — fell through to the
  generic error path. Every remaining call of the batch then paid another round
  trip to a door already known to be shut; in the meta-repo that ran for twelve
  days on a metered fallback before anyone noticed.

### Fixed — Task Scheduler tasks that re-registered on every sync

- **`AtLogOn` ignored `startup_delay`.** The trigger XML never carried
  `<Delay>`, while the idempotency compare kept demanding it, so such a task
  showed up as `updated` on every sync and re-registered — still without the
  delay it asked for. (`startup_delay` is now documented in `registry.yaml` and
  `docs/cron-architecture.md`; it was supported but undocumented.)
- **Monthly triggers read back as the base CIM class on some builds.** The
  compare expected `MSFT_TaskMonthlyTrigger` alone, so every Monthly task was
  re-registered every sync. It now accepts either class.
- **`[updated]` never said why.** A task in permanent drift looked exactly like
  a task with a real registry edit. The syncer now prints one
  `changed: <field> (want … / have …)` line per differing field — which is how
  both bugs above were found.

### Added — the shipped launcher reaches the machine

- **`sync-tasks.ps1` now redistributes `bin/_run-hidden.vbs`.** When `launcher:`
  points somewhere other than the shipped copy — the documented workaround when
  the bundle lives on a share session 0 cannot see — the two are compared by
  SHA256 and the shipped one is copied over before anything is registered.
  Previously a bundle update fixed the launcher while every task kept invoking
  the stale copy, and a hand-edit of the deployed copy never came back into git.
- **The launcher sets `PYTHONIOENCODING=utf-8` for the whole process tree.**
  Python encodes stdout in the console code page, so any task redirecting
  non-ASCII output into a log produced mojibake — unreadable exactly when
  someone opened it to debug.

### Fixed — the git-push dry run disagreed with the real run

- **Neither secret guard ran in `GIT_PUSH_ALL_DRY_RUN=1`.** The preview stages
  nothing, so the staged guard had nothing to look at, and the outgoing guard
  was skipped outright. The preview therefore reported a clean night for a repo
  the real sweep refuses — a disagreement in exactly the gate the run exists
  for. Dry-run now scans what the run *would* stage (tracked changes plus new
  files, minus the `.env` pathspec) and states both verdicts, still without
  touching the index or alerting anyone. Two new scenarios in
  `cron/tests/test_push_repo.sh`.

### Fixed — a stale PDF that could never catch up

- **`md2pdf-sync.py` had one criterion, and it could wedge.** An `.md` edited
  less than `THRESHOLD` (5 min) after its PDF was generated left a delta that
  never grew again, so the PDF stayed stale forever. A second criterion — the
  `.md` changed since the last successful sweep, stamped in
  `cron/state/md2pdf-sync.json` — catches it on the next run. A missing stamp
  seeds rather than triggering a full-tree catch-up, and the stamp is held back
  on a failed conversion so the file is retried.

### Added — the env-reference guard sweeps its own allowlist

- `scripts/check-env-ref.py` now reports a `CODE_ONLY` entry the code no longer
  mentions. Each entry is a decision about a real variable; once the variable is
  gone the entry is an unverifiable name, and the list stops reading as a set of
  decisions.

### Changed — docs

- `docs/llm-routing.md` gains a section on picking the cron model by **quota**
  rather than latency on a flat-rate multi-model plan: the models draw on one
  shared budget at wildly different weights, so the fastest model can be the one
  that exhausts the plan mid-month and silently moves the pipeline onto the
  metered fallback.

### Fixed — a nightly job dying on one bad byte

- **`wiki-compile-kb.py` read the vault strictly.** One page with a non-UTF-8
  byte raised `UnicodeDecodeError` before the first article was touched, so the
  whole compile died and nothing was marked processed. Reads now use
  `errors="replace"`, matching `wiki-compile-sessions.py`.
- **A source article in the system ANSI code page killed the same run.**
  `compile_article()` caught `OSError` only; it now also catches
  `UnicodeDecodeError` and returns `None`, so one unreadable article is one
  failed article, retried next run.
- **The two compilers stripped LLM frontmatter differently.** The CRLF-tolerant
  version existed only in `compile-kb`; `compile-sessions` still required LF and
  duplicated the model's YAML into the page body. Both now call
  `utils.strip_leading_frontmatter()`.

### Fixed — the PDF pair could be regenerated by two different converters

- **`hooks/md2pdf-on-edit.py` hardcoded `~/.claude/bin/md2pdf.py`** while the
  nightly `cron/md2pdf-sync.py` had already learned to resolve it relative to
  the bundle. On a split install (`-PipelineRoot`) the two disagreed. The hook
  now tries `$CLAUDE_MD2PDF`, then its own tree, then `~/.claude/bin`.

### Fixed — Task Scheduler syncer

- **Calendar triggers were registered with today's date.** Syncing at 14:00 gave
  a "Daily 02:30" task a `StartBoundary` in the past, and with
  `StartWhenAvailable=true` the scheduler could fire the nightly job immediately.
  A time that has already passed now starts tomorrow.
- **Launcher/script paths bypassed the argument quoting.** `script_args` went
  through `Quote-Arg`, but the paths were spliced in raw, so a path containing a
  double quote produced an unbalanced command line. Both now go through
  `Quote-Path` (always-quoting, so ordinary paths emit byte-identical arguments
  and no task is re-registered for a quoting change).

### Fixed — shell and PowerShell portability

- **`claude-task-monitor.sh` built its alert with an unquoted heredoc.** The
  body carries task names and descriptions straight from Task Scheduler, and an
  unquoted `<<EOF` performs command substitution on them. Replaced with
  `printf`.
- **The same script used `du --exclude`,** a GNU extension: on BSD/macOS `du`
  the call fails, the size stays empty and the wiki size check silently stops
  running. It is now computed as `wiki` minus `wiki/.git`.
- **`github-push.sh` printed blocked paths unquoted,** so a path with spaces was
  word-split into several bogus "files" in the block report.
- **`self-test.ps1` piped native stderr under `$ErrorActionPreference='Stop'`.**
  In PS 5.1 that is a terminating `NativeCommandError` — the steps whose job is
  to report a failing script would instead kill the self-test. All child
  invocations now go through one `Invoke-Checked` helper.

### Changed — docs

- `AGENTS.md` no longer contradicts `CLAUDE.md` about where the project is
  hosted, distinguishes the shipped `codex/AGENTS.md` mirror from the installed
  `~/.codex/AGENTS.md`, and points at `scripts/` and
  `config/bundle.local.example.yaml`.

## [0.8.0] - 2026-07-25 — backport of a week of meta-repo fixes

Everything here comes from the meta-repo this bundle is extracted from, where
each item was found on a live install and fixed there first. Nothing in this
release originates from bundle-side review.

### Fixed — the provider account is shared, the schedule is not a lock

- **Overlapping nightly jobs rate-limited each other.** Every scheduled task
  here talks to the same provider account, so two runs overlapping means the
  second one collects HTTP 429s and fails. Spacing the triggers apart does not
  fix it — durations drift, and a compile that usually takes 20 minutes
  occasionally takes 90 and rolls into the next task's window (in the meta-repo
  this is what killed a monthly review). `llm_call()` now serializes through a
  cross-process queue at `cron/state/.llm.lock`. Fail-open by construction: a
  call that cannot get a slot within `WIKI_LLM_LOCK_WAIT` (900s) proceeds
  anyway, a lock older than `WIKI_LLM_LOCK_STALE` (1800s) is treated as
  abandoned, and a waiter that timed out never deletes the holder's lock. The
  `mock` provider bypasses the queue entirely.

### Fixed — the model's word taken for data

- **Pages were dated from the model's imagination.** The LLM picks the date in
  `<slug>-<date>.md`, and it lands in the future often enough to matter (57 such
  pages in one meta-repo sample). `_enforce_source_date()` now derives that
  suffix in code from the source daily's own date, clamped to today, and reuses
  an existing page under the same slug instead of minting a duplicate under a
  new date. Paths with no date suffix are untouched.
- **An appended fragment turned pages into "two versions of themselves".** The
  `blind_update` path appended the model's whole-page answer verbatim: its `# H1`
  became a second title, its `## Current state` a second section competing with
  the page's own, and — because `write_page` sanitizes the body afterwards — the
  raw-content containment check never matched what actually landed on disk, so
  every retry appended another copy. The fragment is now stripped of its own H1,
  demoted one level to nest under `## Update (…)`, has "current state" headings
  rewritten to a dated snapshot, and is sanitized *before* the idempotency check.
  Fenced code is left alone throughout.
- **A retried daily duplicated its `_log.md` lines.** `append_per_project_log()`
  now dedups within today's block only — the same page legitimately reappears on
  a later day.

### Fixed — guards and retention

- **`runs.jsonl` was pruned by `log-retention.py`.** The cumulative run registry
  lives in `cron/logs/` and matches the `*.jsonl` glob, but its mtime tracks the
  last write, not the age of its records: if the instrumented tasks went quiet
  for a month, the sweep deleted the whole audit trail exactly when it was needed
  to explain the silence. `KEEP_FOREVER` exempts it.
- **`telegram-send.sh` could log the bot token.** Keeping the token out of `argv`
  (via `-K -`) is only half the job — `2>&1` folds curl's own diagnostics, which
  quote the URL, into the body that gets printed to a cron log. The token is now
  masked with a bash substitution (not `sed`, which would treat `/ & \` inside a
  token as syntax and leave it intact).
- **The secret scanner had no way to allow a line that must look like a secret.**
  A detector's own test fixture, or documentation showing a blocked line, would
  block every later commit touching that file *and* the unattended nightly sweep.
  `SECRET_SCAN_ALLOW='secret-scan:allow'` exempts a single line — on the line
  itself, so it shows in the diff and is findable via `git log -S`, unlike
  `--no-verify`, which waves through a whole push silently.

### Added

- **`wiki-lint.py`: per-class regression alert.** WARNs are never zero on a real
  vault, so the absolute count is either always firing or switched off, and a
  genuine regression hides inside the standing noise. Counts per check class are
  now compared against the previous run (`.wiki-lint-baseline.json`, gitignored)
  and an alert fires only on growth of at least `BASELINE_DELTA_MIN` (20), or on
  a new non-empty class.
- **`claude-healthcheck.sh`: untrusted-data marker.** `METRICS` is command and
  log output from remote hosts, fed straight into an analyzing model. A log line
  phrased as an instruction is indirect prompt injection; the block is now fenced
  the way session text already is.

## [0.7.1] - 2026-07-25 — false greens, dead guards, and a third drift check

57 open findings closed: 11 hand-filed and 46 from the weekly auto-review, of
which 3 were real. The recurring shape this time is a guard that reports the
wrong colour — a run that fails while logging success, a policy that denies
everything while printing `ALL`, a block that exits 0.

### Fixed — a healthy run that reads as broken, and vice versa

- **A broken `bundle.local.yaml` blanked the pipeline and every indicator
  stayed green.** An unreadable manifest correctly makes `project_allowed()`
  deny everything, but nothing surfaced it: `bundle-status.py` printed
  `manifest: present` / `policy: allow_projects=ALL`, flush found no sources,
  logged `Nothing to process`, stamped the phase successful and recorded a
  `green` verdict. The only signal was an `ERROR` on stderr, which the Task
  Scheduler launcher does not redirect. `utils.py` now exports
  `manifest_broken()` and `policy_summary()`; status prints `[!!] present but
  UNREADABLE — every project is denied`, flush and memory-update print
  `Policy: DENIED — ...`, and flush exits non-zero instead of claiming success.
- **compile-sessions quarantined a no-op and failed the run.** An idempotent
  `blind_update` whose content the page already has applies nothing and rejects
  nothing — which tripped the `if not applied:` branch into
  `quarantine_raw(..., "all-paths-rejected")`, `exit 1` and a monitor alert,
  while the branch below simultaneously logged it as `0 applied (already
  present)`. The condition is now `if not applied and rejected:`, which is what
  the branch always described: a real path rejection always fills `rejected`.
- **A secret blocked from the nightly auto-commit left no visible trace.**
  `guard_secrets` counted the hit as `skipped`, so `failed` stayed 0 and the
  sweep exited 0 — green in the monitor, with Telegram (optional by design) as
  the only signal. It now counts as `failed` like its outgoing-commit sibling,
  and no longer runs `git reset HEAD`, which also unstaged whatever the user
  had staged by hand — against the rule stated two guards above it. Covered by
  a new scenario in `cron/tests/test_push_repo.sh` (8 total).

### Fixed — declared but not enforced

- **The cross-project leak guard was dead code on a stock install.**
  `_retarget_subproject_headers` promotes a foreign `## Project: foo` heading so
  compile-sessions files those facts under the right project — but only when the
  slug was in `KNOWN_PROJECTS`, which ships empty. Every foreign heading was
  therefore demoted to `###` and attributed to the session's project, the exact
  leak the function documents fixing. An explicit `Project:` prefix now also
  qualifies; bare chatter (`## Incidents`) still demotes, so no new project
  folders are minted.
- **`gen-scheduler.py` dropped a sub-hour `repeat_every` in silence.**
  `check-registry.py` validates it through `iso_seconds` (accepting `PT30M`),
  while the systemd branch reads `iso_hours` and got `None` — emitting a plain
  daily timer, i.e. the same registry line running 48x less often on Linux than
  on Windows, with nothing printed. Unexpressible repetitions now return `None`
  and land in the `skip …` output with the reason.
- **`WIKI_LLM_PROVIDER=deepseek` contradicted its own documentation.** Three
  places stated "any other registry key means this provider only, no fallback",
  but the code cannot tell unset from an explicit `deepseek`, and `INSTALL.md`
  step 9 told users to write exactly that. The behaviour is deliberate and
  unchanged; the docs now say so plainly — `deepseek` names the *chain*, and
  `WIKI_OFFBOX_FALLBACK=0` is the switch that pins it to one provider.
- **`check-env-ref.py` gained a third direction: code → template.** It compared
  template ↔ docs only, so "the variable exists in the code and nowhere else"
  was an invisible class. Four were found and documented:
  `HEALTHCHECK_DISK_PCT` (the pipeline's only deterministic alert threshold),
  `MEMORY_CROSS_NOTES` (enables a *second* nightly LLM call carrying user
  messages — now also stated in the data matrix), `HANDOFF_WAIT_SECONDS` and
  `WAIT_FOR_PATTERN`. Invocation-time and test-only knobs live in a `CODE_ONLY`
  allowlist with a reason each, mirroring `DOC_ONLY`.
- **`[llm] provider=` printed a stale fallback chain.** The startup diagnostic
  line hardcoded `(fallback=opencode)` after DeepInfra joined `DEFAULT_CHAIN`;
  it is now built from the chain itself.
- **`md2pdf-sync.py` ignored a split install.** It resolved the converter from
  `Path.home()/.claude/bin` while every sibling module honours `BUNDLE_ROOT`, so
  with `-PipelineRoot` ≠ `-ClaudeHome` the task died with `md2pdf not found`
  while the file sat where the installer put it. Now `BUNDLE_ROOT/bin` with the
  old path as a fallback.
- **INSTALL troubleshooting sent people down a false trail.** "Wiki pages aren't
  being generated" opened by telling users to check that `.pending/` fills up —
  which only happens if they opted into the lifecycle hooks that step 8
  describes as optional. An empty `.pending/` is normal; flush reads the JSONLs.
- **`github-push.sh` blocked every push on its own commit metadata.** The
  privacy scan read `git log -p`, so the `Author:` line was checked against
  `.sanitize-patterns` — where a username belongs precisely so it can be found
  in FILES. The identity is identical across the whole already-public history,
  so the guard fired on every single publish. It now scans with `--format=%B`:
  the commit message stays under check (a secret pasted into one ships just as
  publicly), the `commit` / `Author:` / `Date:` headers no longer do.

### Fixed — from the weekly auto-review (3 real of 46)

- `find_backlog_jsonls` stat()ed every JSONL in every project before slicing to
  `max_files`, including when `max_files` is 0 (the shipped default) and the
  result is discarded. Early return.
- `kind=exec` with no `script:` produced a literal empty `""` argument, which
  some executables parse as a real positional parameter.
- `wiki-lint.py` rescanned the whole vault twice; `vault_targets()` is cached.

The other 43 were verified line by line against the source and rejected — the
recurring class was PowerShell 5.1 semantics (property access on `$null` is not
an error; `?.` does not exist) and misread control flow. They are recorded in
`FINDINGS-archive.md` so next week's run does not re-file them.

## [0.7.0] - 2026-07-25 — the whole open findings backlog, closed

34 findings filed on 2026-07-21 (10 P1, 19 P2, 5 P3). Every one was verified
against the source and fixed; none were rejected. The theme is the same
throughout: things that were *declared* — a promise in a comment, a claim in the
docs, a guard that exists — but not actually *enforced*.

### Fixed — leaks and unattended data loss (P1)

- **`claude-switch.ps1` left an unignored copy of the old API key next to the
  project.** `Save-Settings` backs the previous file up to
  `settings.local.json.bak`, but only the main path was checked against git.
  Switching a key-based backend to `anthropic` cleared the main file and left
  the old key in an untracked, unignored backup that `git add .` would stage.
  Both paths are now git-safety-checked, before anything is written, whenever
  either the new or the existing config carries a key.
- **The backend switcher silently granted promptless execution.** With no
  `permissions` block present it wrote one allowing `Bash(*)` / `PowerShell(*)`
  / WebFetch / file writes. Choosing an LLM backend has nothing to do with what
  Claude Code may run unattended, so the seeding is now opt-in behind
  `-SeedPermissions`; existing permissions were never touched and still aren't.
- **Both public-push guards could publish a secret from history.**
  `github-push.sh` scanned only the working tree on a first push, so a key added
  and later deleted shipped invisibly — it now scans the full reachable history
  through the same per-commit path, and strips CRLF from `.sanitize-patterns`
  (a Windows-saved denylist matched nothing). `.githooks/pre-push` excluded
  objects present on ANY remote, so a commit already on a private `origin`
  counted as published when pushing it to a PUBLIC remote for the first time; it
  now excludes only what the TARGET remote has (from the hook's own stdin), and
  a missing scan lib fails closed instead of exiting 0.
- **The nightly sweep pushed already-committed secrets unscanned.**
  `guard_secrets` only ever saw the staged diff, so a clean tree with an
  unpushed commit went straight to `git push`. Every push is now preceded by a
  scan of the outgoing commit range (the whole branch on a first push), fail
  closed if the scanner is unavailable.
- **A negative retention window deleted everything.** `WIKI_LOG_RETENTION_DAYS=-1`
  put the cutoff in the future, so every log, jsonl, quarantine file and handoff
  looked old. All three windows are now validated as sane non-negative integers
  and the sweep aborts before the first unlink.
- **A negative `WIKI_BACKLOG_MAX` shipped the whole archive.** `-1` is a valid
  Python slice (`[:-1]` = everything but one file), so a typo would have sent
  almost the entire historical transcript backlog to an external provider on the
  first night. Negative now means disabled, and a safety cap bounds the rest.
- **A flush/compile overlap could lose a day's delta for good.** Compile read a
  daily, flush appended to it and cleared the markers, and the already-running
  compile then marked the daily compiled — including a section it never saw.
  Both markers now carry a fingerprint of the daily as it was read, so an append
  stops matching and the next run recompiles (`apply_changes` dedups).
- **The installer replaced your files without a backup.** The guard covered
  `CLAUDE.md` and `settings.json`; the recursive copies silently overwrote any
  same-named skill, command, hook, cron script or wiki page. Both installers now
  copy every file they are about to replace into one timestamped backup
  directory and report the count. `~/.codex/AGENTS.md` is backed up before the
  optional mirror overwrites it.
- **The uninstaller trusted the manifest's paths.** `written[].path` was joined
  onto a root with no containment check, so an edited manifest could aim
  `-Confirm` at any file; and the prune walked BOTH roots whole, removing every
  empty directory and all-`.pyc` `__pycache__` it met — including ones the
  installer never wrote. Paths must now be relative and stay inside their root,
  ClaudeHome is taken from where the manifest actually is, and the prune only
  considers directories a removal emptied.
- **"local-only" never checked that the endpoint was local.** `LOCAL_LLM_BASE_URL`
  accepted any URL while the provider stayed flagged `offbox: False`. A
  local-only provider pointed at a remote host is now REFUSED before the request;
  `LOCAL_LLM_ALLOWED_HOSTS` allows a trusted LAN box as an explicit decision.

### Fixed — silent skips, false greens and drift (P2)

- **`compile-kb` finalized partially-rejected articles**, contradicting the
  contract in `apply_changes` — the rejected entity never came back. It is no
  longer marked processed when siblings applied and something was rejected (the
  applied siblings re-apply idempotently).
- **A valid `[]` from `compile-kb` counted as a permanent failure**, so the
  article was re-sent to the LLM every night. An explicit empty array is now a
  successful no-op.
- **A policy-denied pending draft was kept forever or deleted unread depending on
  what else ran that night.** It now has one disposition, decided up front.
- **A state rebuild from `log.md` dropped the `@size` suffix**, producing a
  legacy key that matches at any size — a growing session file would never be
  re-read again.
- **The handoff could arrive from a different session.** The reader threw away
  the input `session_id` and took the newest `handoff-*.md` in the project. It
  now prefers this session's own file, waits (bounded, only while pre-compact's
  in-flight marker says one is coming) for the detached writer that the
  post-compact SessionStart used to race, and labels a fallback from another
  session instead of passing it off as this one's.
- **Split `-ClaudeHome` / `-PipelineRoot` installs were internally inconsistent.**
  Lifecycle `hooks/` now install to ClaudeHome (where `settings.json` points),
  `claude-switch.ps1` installs next to the `.env` it reads, the self-test checks
  hooks at the config root, and the installer prints the hook paths for the
  actual layout.
- **The durable `claude-switch.ps1` copy wrote to the wrong project.** Any
  `PSScriptRoot` whose leaf is `.claude` was treated as project-local — including
  the global `%USERPROFILE%\.claude` the installer copies it to. The global
  config root is now excluded explicitly.
- **Full preflight allowed an install with no usable Python.** Missing, too old
  and unreported-version interpreters are all hard stops now, and the check runs
  against `PYTHON_EXE` when set — the interpreter the tasks will actually use.
- **`bootstrap-registry.ps1` still used the WMI call that hangs.** The same
  `Get-CimInstance Win32_LogicalDisk` that was removed from the installer and the
  syncer after a reproduced hang; it now uses `System.IO.DriveInfo` like they do.
- **A partial task sync reported success.** Skipped tasks (invalid trigger,
  mapped drive, foreign same-named task, and now a missing script/executable)
  left the exit code at 0 and the installer printed "registered". The syncer
  exits 3 on a partial sync and the installer says PARTIAL. `check-registry.py`
  additionally validates duplicate names, bool/int types, non-negative integers,
  `script_args` being a list, and `repeat_for` without `repeat_every` — and it
  can now be pointed at a deployed registry, which the self-test does.
- **The Semantic Artifact SLO covered one task out of five.** `record_run` is now
  called on every terminal branch of flush, compile-sessions (including its
  clean no-op, which returned early), compile-kb, memory-update and healthcheck.
- **A monitor that could not measure or deliver still exited 0.** Reporting
  somebody else's failed task is a successful run; failing to collect, or having
  Telegram reject the message, is the monitor's own failure and now exits
  non-zero (with the undelivered alert written to the emergency log).
- **An invalid `HEALTHCHECK_DISK_PCT` disabled the deterministic disk alert** —
  a non-numeric threshold makes the comparison an error, which reads as false.
  It is validated as an integer 0..100 and falls back to 85.
- **Manifest fail-closed applied to some fields only.** A wrong-typed
  `project_map` was ignored and a wrong-typed boolean fell back to its default,
  both without denying anything. Every field now fails closed uniformly, unknown
  keys are reported as probable typos, and `self-test.ps1` validates the same
  schema (template and deployed manifest alike).
- **Memory extraction starved the same projects every night.** JSONLs were read
  in filesystem order while the cap assumed chronological, and the global 40K cap
  dropped whole project sections in alphabetical order. Files are now ordered by
  mtime and the budget is split evenly, so every project keeps its newest
  messages instead of some being dropped outright.
- **POSIX scheduling silently lost registry semantics.** `timeout_hours` is
  emitted as `RuntimeMaxSec`, an aligned "Daily HH:MM every PT4H" becomes the
  explicit list of aligned times launchd supports (and says so when it cannot),
  `startup_delay` is honored, and `find_bash()` resolves bash platform-aware —
  the hardcoded Git-for-Windows path meant no Telegram alert ever fired on
  Linux/macOS.
- **A failed `git commit` was reported as success.** A rejecting pre-commit hook
  or a missing identity left the work staged, the branch matching the remote,
  and the sweep exiting 0. The repo is now counted as failed and not pushed.
- **The official uninstall step was the one thing the project forbids.** It told
  users to run `schtasks /delete` by hand, which drifts from `registry.yaml`.
  `sync-tasks.ps1 -Unregister` removes exactly the tasks carrying the
  `managed-by-registry` marker.
- **The shipped rules files taught a lifecycle the project no longer follows.**
  `home-claude/CLAUDE.md` and `codex/AGENTS.md` still said to close a finding by
  editing its status in place; both now document `FINDINGS.md` holding `open`
  only, done entries deleted, rejected ones moved append-first to
  `FINDINGS-archive.md` — and the same for `IDEAS.md`.

### Fixed — docs and small stuff (P3)

- `bundle-status.py` crashed on valid-but-wrongly-shaped JSON, checked only two
  hardcoded provider keys, called a missing `.env` bad even when the environment
  supplied the keys, and demanded the Windows VBS launcher on POSIX.
- README/wiki-method described features that did not exist or no longer applied:
  the wiki script count, a missing-frontmatter lint check (now implemented, since
  the `sources:` provenance is what the method rests on), project mapping pointed
  at `utils.py` instead of `bundle.local.yaml`, and `wiki/index.md` claiming no
  naming conventions are enforced when `normalize_wiki_path` enforces the path
  shape strictly.
- `claude-warm-window.sh` warned about a billing change that was put on hold; it
  now links the current policy instead of freezing a superseded one.
- The POSIX custom-path example set `CLAUDE_HOME` while the installer reads
  `CLAUDE_CONFIG_DIR`, and the Windows docs claimed Claude Code "only ever" reads
  `~/.claude`. Both installers honor `CLAUDE_CONFIG_DIR`; the real constraint —
  it must be exported for the client too — is what is documented now.
- The `/code-review-ext` command listed "theoretically disclaimers" as a
  false-positive pattern, which let a confirmable finding be dropped over its
  wording; the skill's evidence-based algorithm is the only rule now.

### Added

- `tests/test_guards.py` — 18 offline tests for the fail-closed guards above
  (retention windows, backlog cap, local-endpoint verification, manifest
  validation, state-key migration).
- Two more `test_push_repo.sh` scenarios: a secret in an already-committed
  unpushed commit, and a rejecting pre-commit hook.

## [0.6.1] - 2026-07-18 — CI green again

### Fixed

- **The two shell test scripts 0.6.0 added failed the ShellCheck CI step.**
  `test_push_repo.sh` and `test_guard_protected.sh` source `git-push-all.sh`
  through a runtime-computed path (SC1090), set `failed_repos` for the sourced
  `push_repo()` to read (SC2034), and left one `origin/$(br ...)` unquoted
  (SC2046). The first two are correct as written and now carry directives; the
  third is a real quoting fix.

## [0.6.0] - 2026-07-18 — a month of fixes ported back from the private superset

The bundle was extracted from a private meta-repo that keeps running ahead of
it. The last port was 2026-06-20; since then that repo spent a month on the wiki
compiler, the nightly push sweep and provider reliability. This release brings
back the parts that are not specific to one person's setup.

### Added

- **Four new `wiki-lint` checks** for the corruption the wiki compiler itself
  produces: pages glued by literal `\n`, pages holding two versions of
  themselves, repeated section headings, and list items written as H1s. Each
  threshold was tuned against a ~10k-page vault, and the noisier variants were
  rejected there — a linter that cries wolf gets muted, and a muted linter
  catches nothing.
- **`cron/wiki/wiki-conflict-resolve.py`** — the repair pass for the pages the
  version-collision check finds. An LLM merge (the two versions state different
  facts, often in different languages, so nothing merges mechanically), gated by
  a fact-loss guard: lost wikilinks, lost numbers, vanished table rows or a
  result 3x shorter than the source all refuse the write. Preview by default,
  `--apply` to write.
- **`cron/runs.py` — Semantic Artifact SLO.** An append-only ledger of terminal
  task outcomes, so "exit code 0" stops being mistaken for "produced something
  useful". `bundle-status.py` shows artifact health as its own section, and
  `wiki-compile-sessions.py` records a verdict at the end of every run.
- **`cron/tests/test_push_repo.sh` and `test_guard_protected.sh`** — regression
  tests for the nightly push sweep, the one script that commits and pushes
  unattended. Five scenarios, real git repos with local bare origins.
- **DeepInfra as a second fallback** behind the primary provider. With one
  fallback, both gateways being down at once blanked a whole night. The order
  now lives in `utils.py::DEFAULT_CHAIN` as data, not in branching code.
- **GCP service-account keys** (`"private_key_id": "<40 hex>"`) added to the
  shared secret-scan pattern used by the pre-commit hook, the pre-push hook and
  the nightly sweep.
- **The doc linter now checks more than counts.** `check-doc-counts.py` gained
  per-task trigger times, disclosure of disabled tasks, and the LLM provider
  chain + default — the last read from `DEFAULT_CHAIN` in the code rather than
  from a docstring, since a docstring drifts exactly like the docs it validates.

### Fixed

- **`write_page()` wrote LLM damage straight to disk.** A double-escaped model
  response arrives as one line of literal `\n` and reads as mush in Obsidian.
  Page bodies now go through a repair pass (unfold glued lines, drop `<previous
  text>`-style placeholders, keep one H1, drop identical repeated sections) that
  skips fenced code and code spans, so prose *about* escape sequences survives.
- **`guard_secrets()` failed open.** If `lib/secret-scan.sh` was not sourced, the
  scan was skipped and the sweep committed and pushed anyway — with no secret
  check at all. It now fails closed: skip the repo and alert.
- **The secret-scan lib was silently not loaded when the script was sourced.**
  `SCRIPT_DIR` used `$0`, which is the *caller's* path under `source`. Now
  `${BASH_SOURCE[0]}`. This is what made the fail-open case reachable from tests.
- **An already-committed but unpushed commit was skipped** whenever the working
  tree held nothing but `.env`. The per-repo logic was copy-pasted into two
  blocks that had drifted; both are now one `push_repo()` function — which is
  also what makes the new regression tests possible.

## [0.5.3] - 2026-07-18 — three real bugs out of a seventeen-finding review batch

An automated review batch raised 17 findings. Three survived a read of the
source; the other fourteen are recorded in the archive with the reason each was
rejected, so the next automated pass doesn't re-raise them. Two of the three are
silent-data-loss paths, which is why they're worth a release.

### Fixed

- **`state_get()` could wipe state that `state_add()` had just recorded.** It
  calls `load_state()` without holding the state lock, and `load_state()`
  persists a `log.md` migration when `.processed.json` is absent. That unlocked
  write could land on top of a locked `state_add()` that ran in between,
  dropping its items — dedup then re-feeds an already-processed backlog to the
  LLM. `load_state()` grew a `persist` flag; the read-only accessor passes
  `persist=False`.
- **`wiki-compile-sessions.py` could erase facts when a project's data was split
  into parts.** Each part merges its output into `existing_pages` so the next
  part sees it, but the merge keyed by the *raw* LLM path while
  `load_existing_pages()` keys by the on-disk stem. `normalize_wiki_path()`
  rewrites filenames (`projects/proj-topic.md` → `projects/proj/topic.md`), so
  for those the keys never matched: the later part saw the pre-run body and
  rewrote the page, discarding what the earlier part had written. The merge now
  keys by the normalized stem.
- **`wiki-compile-kb.py` duplicated frontmatter on CRLF responses.** The strip
  guard matched `---\n` literally, so an LLM answer carrying `\r\n` skipped it
  and the frontmatter was written into the page body. Both the guard and the
  regex are now `\r?\n`.

### Repo hygiene

- `FINDINGS.md` / `IDEAS.md` and their archives are now gitignored — they're
  maintainer-side backlog, not part of the shipped bundle.

## [0.5.2] - 2026-07-17 — the syncer's turn to stop hanging on WMI

0.5.1 fixed a WMI hang in `install.ps1` and recorded the identical hang in the
task syncer as a finding rather than fixing it. This closes that finding.

### Fixed

- **`sync-tasks.ps1` could hang forever on a wedged WMI service.** Its
  mapped-drive predicate queried `Get-CimInstance Win32_LogicalDisk`, the same
  call that hung the 0.5.1 installer with no timeout and no output. It now reads
  `System.IO.DriveInfo`, which answers from the filesystem API and needs no WMI
  service. This mattered more here than in the installer: the predicate is the
  fail-loud guard against the mapped-drive + Password footgun (such a task
  registers cleanly, then silently exits 127 in session 0), so it has to either
  answer or fail visibly — never stall.
- **The same predicate swallowed every failure into "no mapped drives"** — the
  exact wrong answer it exists to prevent, which would have waved a doomed task
  through. The `catch {}` is gone rather than replaced with an "unknown" verdict:
  `DriveInfo` only throws on an invalid drive name, which the drive-letter regex
  already rules out, so an unknown branch would have been dead code. Anything
  unexpected now aborts the sync via `$ErrorActionPreference='Stop'`.

## [0.5.1] - 2026-07-17 — the two gaps 0.5.0 left open

Closes both items 0.5.0 recorded as "known gaps, recorded not fixed", plus a
pre-existing installer hang found while verifying them.

Still open from that list: `llm-call.py` and the healthcheck reach `llm_call`
without the project gate. They send host metrics and whatever you pipe in — not
session transcripts — so the fix there is `WIKI_LLM_PROVIDER=local` or leaving
`ClaudeHealthcheck` off, not a gate on an unattributed CLI.

### Behaviour changes (read before upgrading)

- **Plans are no longer sent to the LLM by default.** `~/.claude/plans/*.md` used
  to flow to your provider under the `main` bucket, gated only on `main` being
  allowed — which the shipped default allows. Set `collect_plans: true` in
  `bundle.local.yaml` to restore the old behaviour.

### Fixed

- **The privacy policy could not cover plans, and pretended it did.** Plan files
  are flat, randomly named (`cheeky-conjuring-noodle.md`) and carry no cwd,
  frontmatter or any other attribution — nothing can map them to a project. So a
  plan written during a `skip_projects` session was **not** excluded by
  `skip_projects`: it was indistinguishable from any other, bucketed under
  `main`, and shipped. Data that can't be attributed can't be judged by a
  per-project rule, so it is now **opt-in** (`collect_plans`, default `false`) —
  the same fail-closed posture as `WIKI_BACKLOG_MAX=0` and a broken manifest. The
  effective setting is printed on every run's policy line, and
  `docs/cron-architecture.md` now states the limit instead of listing plans as
  policy-covered.
- **`log-retention.py` swept the wrong directory on a non-default install** (a
  bug introduced in 0.5.0). It derived `projects/` from its own location, but
  Claude Code always keeps transcripts under `~/.claude` — so on any install
  outside `~/.claude` the new handoff sweep silently pruned nothing. Root cause
  was the conflation below.
- **`-InstallPath` silently put the config where Claude Code never reads it.**
  Claude Code reads `CLAUDE.md`/`settings.json` only from `~/.claude`, so
  `install.ps1 -InstallPath D:\x` produced an install that looked fine and did
  nothing for the config half — the script carried 15 lines of warnings
  apologising for it. There are now two roots: **`-ClaudeHome`** (default
  `~/.claude`; config) and **`-PipelineRoot`** (default: same; `cron/`, `wiki/`,
  `bin/`, `.env`), so the pipeline can live anywhere while the config still takes
  effect. `-InstallPath` remains as an alias setting both, so existing one-root
  and sandbox installs behave exactly as before. `.bundle-manifest.json` records
  both roots and tags every file with the root it belongs to; `uninstall.ps1`
  reads the pipeline root from the manifest rather than being told.
- **An advisory preflight check could hang the full-tier installer forever.**
  `Get-InstallDriveType` asked WMI (`Get-CimInstance Win32_LogicalDisk`) whether
  the install drive is a network drive — a check that only ever prints a warning.
  Observed and reproduced on a machine where that query never returned: the
  installer stopped dead after "python: ..." with no output, no timeout and no
  way to know why. It now uses `System.IO.DriveInfo`, which answers from the
  filesystem API, cannot hang, and needs no WMI service at all.
  `cron/admin/sync-tasks.ps1` still uses the WMI form and has the same exposure.

### Changed

- **`utils.CLAUDE_HOME`** is now the single definition of "where Claude Code
  keeps config, transcripts, plans and memory" (always `~/.claude`; overridable
  for tests), separate from `BUNDLE_ROOT` ("where the pipeline's own files
  live"). `memory-update.py`, `wiki-flush-sessions.py` and `log-retention.py`
  consumed four private copies of that path, which is how the retention bug got
  in.
- `self-test.ps1` takes an optional `-ClaudeHome` so it checks `settings.json` in
  the config root when the two are split.

## [0.5.0] - 2026-07-17 — IDEAS batch resolved: 5 real bugs fixed, ~10k lines of framework declined

Resolves all 19 proposals from the 2026-07-13 idea batch (`IDEAS.md` I-01…I-19).
Each was checked against the source rather than its own description, and that
mattered: **several diagnoses were stale or wrong when written.** I-12 argued
from "6 happy-path tests" (there were 7, and 5 were negative/regression tests);
I-14 asked for compilers that already existed; I-15's headline benefit is
impossible at the hook point it targets. The full verdict for every proposal,
with reasons, is in the (local, untracked) `IDEAS-archive.md`; the verdicts
that bear on privacy and routing are published in
[docs/decisions.md](docs/decisions.md). `IDEAS.md` is back to its header.

Shipped ~600 lines; declined ~10k lines of proposed machinery on a 6.5k-line
project. The rule applied: a framework that costs more credibility than the gap
it closes is a regression in what this bundle sells.

### Bug fixes (found while auditing the proposals, not proposed by them)

- **The healthcheck's disk alert was suppressed by a failed LLM call.** The
  `llm-call.py` invocation sat in front of the `df` threshold check and hit
  `exit 1` on a depleted provider, so the deterministic half never ran. The
  file's own comment promised "a reworded verdict can't silence an alert" — a
  *failed* verdict silenced it entirely. The alert now fires on measured data;
  the LLM failure only decides the exit code.
- **`memory-update.py` silently discarded the freshest messages of the day.**
  `joined[:8000]` kept the **head** of a chronological list, so a busy project
  lost its newest input — with no log line. Messages are now capped from the
  tail on message boundaries, colliding project dirs merge *before* the cap, and
  every drop is reported. `build_summary` keeps whole project sections instead of
  slicing mid-sentence and presenting it as that project's full day.
- **Corrupt pipeline state was overwritten instead of preserved.** `load_state()`
  rebuilt from `log.md` and the next `state_add` clobbered the bad file —
  destroying the evidence of why dedup reset, exactly when it was needed. It is
  now quarantined to `cron/logs/rejected/` first.
- **`wiki-lint.py` failed the nightly run on a legitimate page name.** Two
  projects naming a page `incident-timeout.md` is what the bundle's own
  convention produces; the linter treated it as an ERROR and demanded
  vault-globally-unique filenames. Demoted to WARN — only an unqualified *link*
  is a problem, and `check_broken_links` already reports that.
- **Orphan detection was namespace-blind.** It compared last path segments, so a
  link to `projects/a/foo` vouched for `projects/b/foo` — the busier the vault,
  the fewer orphans it could see. Now compares full paths.
- **A compile log called a no-op "content dropped"**, sending people hunting for
  data that was never missing (reachable only when every change was an already-
  present `blind_update`), and a comment above it described marking behavior the
  code does not have.

### Added

- **Local-only pipeline** (I-09). `WIKI_LLM_PROVIDER=local` targets any
  OpenAI-compatible server you run (Ollama, llama.cpp, LM Studio, vLLM), and
  **`WIKI_OFFBOX_FALLBACK=0`** forbids the off-box fallback. That fallback was
  the whole gap: a local-only run shipped its prompt to a cloud gateway
  *precisely when the local server hiccuped*. The `local` row has no default
  model on purpose — a typo fails loudly. The active policy is printed in the
  `[llm] provider=…` line.
- **`scripts/uninstall.ps1` + `.bundle-manifest.json`** (I-08). The installer now
  records what it wrote (sha256 per file) and what it preserved; the uninstaller
  removes only that, skips files modified since install unless `-Force`, and
  needs an explicit `-Confirm`. A public installer that couldn't remove itself
  was a real gap.
- **`.githooks/pre-push`** (I-10). Scans the blobs a push would actually publish
  (`git rev-list --objects --not --remotes`), closing the hole pre-commit cannot
  see: a secret committed before the guard was enabled, or via `--no-verify`.
  Reuses the shared pattern through a new `secret_scan_text()` — one regex, one
  place.
- **`scripts/check-registry.py`** (I-14). Validates required fields, the `kind`
  enum and the `trigger` grammar. A typo'd `trigger: Dialy 03:00` used to pass CI
  and then be *silently skipped* by the generator. The grammar now lives once in
  `gen-scheduler.py`; the validator imports it, so the two cannot drift.
- **`scripts/check-env-ref.py`** (I-13) + an exec-bit guard in CI. Catches drift
  between `config/llm-providers.example.env` and the docs; it immediately found
  an undocumented `CLAUDE_BIN`.
- **Handoff retention** (I-18). `projects/*/memory/handoff-*.md` — LLM summaries
  of session content, one per compaction — accumulated **forever**; nothing ever
  deleted them. Now swept on a 7-day window (`WIKI_HANDOFF_RETENTION_DAYS`).
  `wiki/daily/.pending/` is deliberately *not* swept: those are queued tails
  awaiting a flush, and retention on a queue is data loss.
- **Four tests** (I-12), 7 → 11: an empty `[]` is a clean no-op that doesn't wipe
  an existing page; a wrong-schema payload is rejected and quarantined; colliding
  slugs merge; same-path changes coalesce.

### Changed

- **The two provider adapters are now one** (I-05). `_llm_deepseek` and
  `_llm_opencode` were ~70-line near-clones whose duplicated 402/429/529 contract
  had already drifted once. Replaced by one table-driven `_llm_openai_compat()` —
  a net deletion, and the "single source of truth" the `PROVIDERS` comment always
  claimed to be. Per-provider differences live in the table.
- **Same-path changes coalesce before writing** (I-02). A model splitting one page
  across two entries lost the first: the loop re-read the page it had just
  written and replaced the body wholesale.
- **Generated indexes emit qualified links** (I-06) —
  `[[projects/<p>/<stem>|<stem>]]`, `[[kb/<sec>/<stem>|<stem>]]`. The rendered
  list is unchanged; the links now resolve unambiguously.

### Explicitly declined (the full reasoning is in [docs/decisions.md](docs/decisions.md))

- **The DLP/redaction gateway** (I-01) — a starter pack implying coverage it
  cannot warrant is worse than one documenting its boundary honestly.
- **Versioned state schema + pydantic** (I-04) — a third dependency and ~500
  lines for a file that is 4 keys of `list[str]`.
- **`--json` and exit-code changes** (I-07) — verified as *not* bugs.
  `bundle-status.py` is a manual view, not a scheduled task, and its always-0
  exit is documented. `claude-task-monitor.sh` exits 0 because it succeeded:
  it detected the failure and alerted. Non-zero would make the monitor alert
  about itself.
- **Hashed project identity** (I-11) — would make `wiki/projects/<hash>/`
  unreadable, fighting the premise of a human-readable vault.
- **Session-scoped handoff protocol** (I-15) — the race was already closed by
  atomic replace, and "reuse the compact summary" is impossible at PreCompact,
  which fires *before* the summary exists.
- **Local FTS/BM25 index** (I-17) — a second derived representation of a
  single-digit-MB vault, in a project whose thesis is "files in folders".
- **Credential broker** (I-19) — `~/.claude/.env`, the source of every key, stays
  plaintext on the same disk; brokering only the destination is theater.

### Known gaps, recorded not fixed

*(Both of these were closed in 0.5.1 — see above. Left as written for the record.)*

- `collect_plans()` buckets `~/.claude/plans/*.md` with no project attribution,
  and `llm-call.py` / the healthcheck reach `llm_call` without the project gate.
  Mitigate with `allow_projects` or `WIKI_LLM_PROVIDER=local`.
- `$ClaudeHome` / `$PipelineRoot` are one `-InstallPath`: Claude Code reads config
  only from `~/.claude`, so a custom path silently doesn't apply to the config
  half. The installer carries 15 lines of warnings about it. Closer to a bug than
  a feature; deserves its own change.

## [0.4.0] - 2026-07-17 — deep-audit batch: 66 findings resolved

Resolves the 2026-07-13 deep-audit batch (`FINDINGS.md` F-01…F-66) in full.
Every finding was independently re-verified against the real source before any
change — unlike the 2026-07-11 batch, which was 85% false positives, this one
held up: all 66 reproduced. `FINDINGS.md` is back to just its header.

### Behaviour changes (read before upgrading)

- **`WIKI_BACKLOG_MAX` now defaults to 0** (was 50). Backfilling the historical
  transcript archive is opt-in: a first run can no longer ship years of old
  sessions to an LLM before the operator has seen a `--dry-run` preview. Set it
  explicitly to sweep history.
- **A broken privacy manifest now denies everything.** `bundle.local.yaml` that
  exists but can't be honored (invalid YAML, PyYAML missing, a field of the
  wrong type) used to degrade silently to the permissive default — the one
  failure mode this file must not have. Empty `allow_projects` still means "all
  projects" (the documented default); the installer now confirms that scope
  before registering tasks instead of mentioning it afterwards.
- **Default permissions narrowed.** `home-claude/settings.json` no longer
  pre-allows blanket `powershell`/`cmd`/`python`/`curl`/`npm`/`pip`/`git:*` or
  `WebFetch`. Read-only inspection stays prompt-free; execution and network
  paths fall through to Claude Code's normal per-use prompt.
- **The flush phase now exits non-zero when a project fails**, so a failed
  night stops reporting green. A clean no-op night now marks the heartbeat
  (it previously looked stale).
- **`claude-switch.ps1` refuses to write keys into a git-TRACKED**
  `settings.local.json`, and adds an untracked-but-unignored one to
  `.git/info/exclude`. It also merges the `env` block instead of replacing it,
  so project-local variables it doesn't own survive a backend switch.

### Data-loss and correctness fixes

- **Partial multipart flush finalized the whole source** (F-06): one successful
  part made the result truthy, so every JSONL was marked processed and pending
  deleted while the failed parts' content was gone. Partial now keeps the
  sources for a retry; oversized single blocks are hard-split.
- **The tail of a live session was lost forever** (F-07): the dedup key was
  `project/name`, so anything appended after the first flush was never read
  again. Keys are now pinned to the byte size at read time.
- **Compile-sessions lost early chunks** (F-08): every chunk saw the same
  pre-run page body and overwrote the previous chunk's facts. Each part now
  merges into the state the next part is shown.
- **Compile-KB could destroy a page via `action: create`** (F-09): the model
  never sees page bodies, so any non-append action was a blind full-body
  replace. An existing target now always appends.
- **The session compiler could write into another project or global `kb/`**
  (F-10), and the per-project log attributed it to the source project. Writes
  are now pinned to `projects/<current>/`; out-of-scope paths are quarantined.
- **A partially rejected LLM batch counted as fully processed** (F-12) in both
  compilers — rejected changes vanished as long as a sibling applied. They are
  now quarantined and the source stays unfinalized.
- **A valid `[]` answer was treated as a permanent error** (F-14), making the
  intended "0 changes" path unreachable and retrying such a daily forever.
- **State writes raced** (F-18, F-55): the heartbeat did an unlocked
  read-modify-write, and a lock timeout deliberately proceeded unlocked —
  reintroducing the exact lost update the lock exists to prevent. Both now
  share the lock and skip the write rather than corrupt state.
- **`memory-update` overwrote colliding projects** (F-05/F-27) instead of
  merging, cut the summary in filesystem order, counted malformed LLM output as
  success (F-28), and could iterate a string `links` character by character
  (F-29). Slug collisions are now reported by the flush policy line.

### Privacy fixes

- `.pending` files and the detached PreCompact handoff bypassed `project_allowed()`
  entirely (F-02) — an excluded project still left the machine by two paths.
- Quarantined raw payloads (echoed session text) escaped log retention forever
  (F-33); they now have their own shorter TTL.
- Untrusted data (transcripts, external articles, existing pages) is now fenced
  with typed, un-forgeable delimiters in every LLM prompt, and wiki content
  re-injected at SessionStart is labelled reference material, not instructions
  (F-45).
- The healthcheck's real egress (local and optional remote host metrics) is now
  documented, and `REMOTE_SSH_HOST`/`WIN_REMOTE_HOST` added to the env template
  (F-34).

### Known limitation, now documented rather than implied

- **The allowlist is a source gate, not a DLP boundary** (F-03). `USER.md` is
  global and carries no per-project provenance, so a fact extracted while a
  project was allowed keeps being sent after you exclude it; and the memory
  prompts deliberately ask for exact paths/hosts/ports with no redaction pass.
  Excluding a project stops new extraction from it — prune `USER.md` by hand if
  old facts must go. Per-project provenance is a larger change, deferred.

### Guard fixes (this repo's own secret guards)

- The push guard scanned only the net `base..HEAD` diff (F-11a), so a secret
  added and removed across two outgoing commits still shipped in the published
  history. It now walks per-commit patches.
- `--diff-filter=A` missed renames (F-11b), so `git mv safe.txt .env` bypassed
  the sensitive-filename gate. Now `AR`.
- `.githooks/pre-commit` was tracked as mode 100644 (F-11c) — POSIX git
  silently skipped it despite the docs calling it active. Now 100755.
- The scanner blocked commits that *remove* a leaked token (F-48), preventing
  remediation. It now scans added lines only.
- `git-push-all.sh` auto-committed an already-staged `.env` despite the
  exclusion pathspec (F-46), and its `--dry-run` destroyed the user's staging
  area (F-47).

### Other fixes

- `sync.cmd` spliced `%*` through two cmd.exe parses, so an argument containing
  `&` executed before elevation (F-44); args now travel via an unpredictable
  file, validated against an allowlist, and the elevated run is waited on with
  its exit code propagated (F-49).
- The scheduler syncer silently adopted same-named foreign tasks despite the
  documented "left alone" contract, and ignored a changed `user:` (F-25).
- The POSIX scheduler generator dropped `script_args` and emitted invalid
  units/plists for paths with spaces or `&` (F-24).
- `wiki-pipeline --dry-run` still rewrote indexes and the heartbeat, and
  "read-only" `bundle-status.py` could create `.processed.json` (F-17).
- OpenCode's 402 didn't trip the circuit breaker (F-16); `_llm_claude` ignored
  `CLAUDE_BIN` and so couldn't find the CLI in session 0 (F-52); `read_page`
  stayed strict so a corrupt page still aborted a run at apply time (F-15).
- `md2pdf-sync` always returned 0 (F-20); the healthcheck collected none of the
  metrics it promised and never alerted on its own verdict (F-51); the monitor
  logged "Alert sent" even when Telegram failed (F-66).
- `md2pdf-sync`/`log-retention` ignored the bundle `.env` (F-19); the Full
  preflight pointed at the wrong requirements file (F-21); `self-test.ps1`
  tested the wrong deployment under `-InstallPath` (F-23); `install-lite.sh`
  force-overwrote user config and invented `CLAUDE_HOME` instead of
  `CLAUDE_CONFIG_DIR` (F-42, F-40).
- Wiki lint compared link stems only, so `[[projects/a/foo]]` resolved against
  `projects/b/foo.md`, and it hard-errored on the anticipated links its own
  prompts ask for (F-32); orphan detection counted the generated indexes and so
  was always clean (F-36).
- The AGENTS mirror check only counted headings (F-54) — it now compares
  normalized section content, which immediately caught two real drifts in
  `codex/AGENTS.md`.

### Documentation truth-fixes

Manual/agent install steps ran the source checkout's `sync.cmd` against the
deployed registry and never copied `bundle.local.yaml` (F-22); docs promised
source-hash dedup and backlinks that no code computes (F-31, F-58), claimed the
normalizer rejects deep paths when it flattens them (F-38), asserted "no
retrieval misses" and "wikilinks stable forever" while contradicting both a few
lines later (F-37), pointed users at code constants that must ship empty (F-35),
and quoted a DeepSeek price that had since halved (F-60). Prerequisites now
agree across the three entry docs (F-59); the lite hook example no longer hands
Lite users Tier-2-only hooks (F-53); the hooks README no longer gives impossible
`CLAUDE_HOOK_PYTHON` bootstrap advice (F-41); `codex/AGENTS.md` no longer
documents a nonexistent shared MCP config path (F-57); Windows path/encoding
rules no longer contradict themselves (F-62). The `personal-voice` skill now
addresses third-party consent in the corpus (F-56), and `code-review-external`
classifies severity by evidence rather than by hedging words (F-65). Two old
CHANGELOG rationales (I4, I6) were rewritten: the circuit breaker is a
dead-provider fuse, not a cost ceiling (F-63), and dry-run/quarantine/lint catch
malformed extractions, not semantic ones (F-64).

## [0.3.1] - 2026-07-12 — audit batch: 2 findings fixed, 11 declined

Resolves the 2026-07-11 GLM-5.2 auto-review batch (13 `FINDINGS`) in full. Each
finding was re-verified twice against the real source (an independent verifier
plus an adversarial skeptic) before any change — 11 of the 13 turned out to be
false positives or non-issues and were declined with rationale; 2 were real and
fixed. `FINDINGS.md` is back to just its header.

### Findings fixed

- **`compile_article` could crash the whole KB run on a vanished source file**
  (P2): `wiki-compile-kb.py` guarded `stat()` in `find_new_files` but left the
  later `article_path.read_text()` unguarded, so a source deleted mid-run (the
  03:00 KB writer may still be mutating `kb_news/`) raised an unhandled `OSError`
  that aborted the entire loop. `read_text()` is now wrapped in `try/except
  OSError` and routed into the existing compile-failure path (journaled, not
  marked processed, retried next run).
- **`wmic` disk fallback is gone on modern Windows** (P3): `claude-healthcheck.sh`
  fell back to `wmic logicaldisk` when `df` was absent, but `wmic` is deprecated
  and no longer installed by default on Windows 11 22H2+ / Server 2025. Replaced
  with `powershell.exe -Command 'Get-CimInstance Win32_LogicalDisk | ...'`,
  matching the script's existing `powershell.exe` usage.

### Findings declined (re-verified false positives / non-issues)

- **F1 (P1) wiki-lint Telegram "leak"** — the alert already sends a count-only
  summary; the detailed path list only goes to the local log, and alerts are
  opt-in (`ENABLE_TELEGRAM_ALERTS=False`). The claimed leak does not exist.
- **F2 (P2) sync-tasks arg injection** — command-line quoting is already done
  upstream in `Build-Action`; `SecurityElement::Escape` correctly XML-escapes the
  already-quoted string. The proposed `Quote-Arg`-the-whole-line fix would be
  harmful.
- **F3 (P2) deepseek 402 no fallback** — returning `None` on 402 *is* the
  fallback trigger; the dispatcher then calls `_llm_opencode`. Data is not
  skipped.
- **F4 (P2) blind_update data loss** — the `blind_update` branch never
  overwrites; it preserves the body verbatim and appends under a dated heading.
  No data loss.
- **F5 (P2) memory-update context overflow** — two deterministic caps
  (`USER_MSG_CAP_PER_PROJECT`, `PROMPT_TOTAL_CAP`) bound the prompt; overflow
  cannot occur. A cap-hit log line would be a P3 nicety, not the described bug.
- **F6 (P2) git-push-all wiki `continue`** — the wiki block is not in a loop
  (`continue` would be a no-op); `guard_secrets` already unstages on a hit so no
  secret is ever committed or pushed.
- **F7 (P2) github-push first-push OOM** — `xargs -0` batches under `ARG_MAX`;
  loading tracked content once is the deliberate design (needed to scan an empty
  index) and is reused by three checks. Speculative micro-optimization.
- **F9 (P2) secret-scan `\b`** — no `\b` exists in the pattern (it starts at the
  token literals); the premise is false and the proposed PCRE fix is invalid in
  `grep -E`.
- **F10 (P3) parse_llm_json 50-iteration LLM latency** — `llm_call` runs at most
  once (terminal, not in the loop); the loop does cheap local string repairs with
  a progress guard. No LLM latency.
- **F11 (P3) DEFAULT_PROJECT duplication** — a real DRY nit but no live bug (both
  values are `"main"`); a true single-source refactor would touch ~5 unrelated
  call sites — broader than a surgical change warrants on a public bundle.
- **F13 (P3) telegram-send empty-response message** — `-w '%{http_code}'` emits
  `000` on connection failure, so `HTTP_CODE` is never empty and `${HTTP_CODE:-?}`
  guards the print anyway. The claimed `HTTP :` output cannot occur.

## [0.3.0] - 2026-07-11 — audit batch: 9 findings fixed, 6 ideas shipped, 4 ideas declined

Resolves the 2026-07-10 audit in full: all 9 `FINDINGS` fixed and all 10 `IDEAS`
dispositioned (6 implemented, 4 declined with rationale below). Each finding was
re-verified against the real source before any change. `FINDINGS.md` and
`IDEAS.md` are back to just their headers.

### Central change — the machine-local manifest (`bundle.local.yaml`)

Project mappings and the privacy policy used to be edited directly in
`cron/hooks/utils.py` — which a bundle reinstall then silently overwrote. They
now live in an OPTIONAL, reinstall-safe `~/.claude/bundle.local.yaml` (template:
`config/bundle.local.example.yaml`; loaded by `utils.py`, PyYAML optional). This
one file underpins several of the fixes below (F4/F5 + ideas I2/I7). With no
manifest the pipeline behaves exactly as before.

### Findings fixed

- **Manual/agent full install skipped the launcher** (P1): `INSTALL.md` step 8
  and `AGENT-INSTRUCTIONS.md` step 5 copied only `wiki/` + `cron/`, not `bin/`,
  so the syncer aborted on the missing `_run-hidden.vbs` (which `install.ps1`
  does copy). Both manual flows now copy `bin/` (with a "don't skip it" note).
- **Data/money matrix mislabelled `ClaudeMemoryUpdate` as local-only** (P1):
  `docs/cron-architecture.md` listed it among the tasks that "never leave your
  machine", but it sends up to ~40 KB/night of your user messages plus a slice
  of `~/.claude/memory/` to the LLM provider. Moved into the off-box table with
  an accurate row.
- **First full run captured every project + the whole historical backlog**
  (P1): flush walked all projects unconditionally and swept up to 50 old
  transcripts a night. Added the `allow_projects` allowlist (empty = all, the
  default) and a `WIKI_BACKLOG_MAX` env cap (`0` disables the historical sweep)
  so the first run is scoped and predictable. `--dry-run` now prints the
  effective policy as a pre-send preview.
- **Project exclusion wasn't uniform across sources** (P2): `SKIP_*` only
  filtered JSONL; the feedback / incidents / sessions collectors and
  `memory-update.py` ignored it, so an "excluded" project still reached the LLM
  through its memory files. Introduced one gate, `project_allowed()`, honored by
  **every** source in both `wiki-flush-sessions.py` and `memory-update.py`.
- **Reinstall reset user config** (P2): `install.ps1 -Force` recursively copied
  the template `cron/` + `wiki/`, resetting a bootstrapped `registry.yaml` (and
  clobbering the hand-written `wiki/index.md`). The installer now snapshots and
  restores both across the copy, and project/policy config lives in the
  never-overwritten manifest.
- **Nightly phase ordering wasn't guaranteed** (P2): flush/compile/index are
  independent timers that can bunch up after a missed trigger. Documented that
  the phases are idempotent and self-healing (a bad order only defers a cycle),
  and shipped an opt-in orchestrator `cron/wiki/wiki-pipeline.py` that runs the
  three in sequence as a single task for a hard ordering guarantee.
- **Custom `-InstallPath` produced an inconsistent setup** (P2): the config and
  session store always live in `~/.claude` regardless of `-InstallPath`.
  `install.ps1` now warns when the path isn't `~/.claude`, and INSTALL clarifies
  the flag only relocates the run-from `cron/`/`bin/`/`wiki/`.
- **POSIX full didn't survive logout** (P2): user-level systemd timers only fire
  during an active login without lingering. `gen-scheduler.py` and INSTALL now
  print `loginctl enable-linger "$USER"` as the POSIX analogue of Password-mode.
- **Companion tools weren't actually delivered by full** (P3): `claude-switch.ps1`
  and `codex/AGENTS.md` were framed as part of Full but only lived in the
  checkout. `install.ps1` now offers to copy the switcher into the deployment and
  mirror the Codex file into `~/.codex`, and reports both; README reframes them
  as optional companions.

### Ideas shipped

- **I1 safe onboarding / I7 unified sensitivity policy** — `allow_projects` /
  `skip_projects` / `skip_dirs` in the manifest, applied to every source, with a
  `--dry-run` preview and the `WIKI_BACKLOG_MAX` first-run control.
- **I2 user manifest** — `bundle.local.yaml` (see above).
- **I3 phase orchestrator** — `cron/wiki/wiki-pipeline.py` (flush → compile →
  index in one process; failing phase logged/alerted, later phases still run,
  non-zero exit on failure).
- **I8 full-profile status page** — `cron/bundle-status.py`: read-only snapshot
  of keys, policy, launcher, pipeline state (pending/processed/last-success/
  quarantine) and wiki page counts.
- **I9 companion delivery modes** — installer prompts + report lines for the
  switcher and Codex mirror.

### Ideas declined (wontfix — kept out to honor the bundle's "Simplicity First")

- **I4 inbox with diff review** — contradicts the zero-touch automation premise.
  Accepted trade-off, honestly scoped: the `--dry-run` preview,
  `cron/logs/rejected/` quarantine and weekly `wiki-lint` catch *malformed*
  extractions (parse failures, structural drift, broken links/orphans) — they do
  NOT catch *semantically* wrong ones (a hallucinated fact, a destructive merge
  into an existing page). Those land in the wiki unreviewed; `git log` on the
  vault is the fallback.
- **I5 provenance + revocation tooling** — each page already records its sources
  (`path`/`hash`/`mtime`/`processed`) in frontmatter; a page-revocation +
  index-rebuild subsystem is beyond a starter bundle.
- **I6 budget contour with money/token limits** — a scope decision: a real
  budget guard needs a per-model pricing model that the bundle deliberately
  doesn't ship (and that would go stale). To be clear about what the shipped
  parts do and don't do: the circuit breaker (`_DEPLETED_PROVIDERS`) only trips
  on a provider that has ALREADY failed (402 / exhausted retries) — it is a
  failure damper, not a cost ceiling; successful paid calls have no call or
  token cap. The routing audit log tells you what was spent after the fact.
  Cap spend at the provider (DeepSeek and OpenCode Go both do this) if you want
  a hard limit.
- **I10 memory lifecycle / staleness** — `wiki-lint` already flags orphans and
  project-collapse, and `FINDINGS.md` carries the 90-day stale-review convention;
  confidence/review-by statuses + archival is a heavyweight KB layer, not
  starter material.

### New files / env

- `config/bundle.local.example.yaml` — manifest template (committed; empty).
- `home-claude/cron/wiki/wiki-pipeline.py` — opt-in phase orchestrator.
- `home-claude/cron/bundle-status.py` — on-demand health report.
- `WIKI_BACKLOG_MAX` env (default 50; `0` disables the historical sweep).
- `.gitignore` now excludes a real `bundle.local.yaml`; CI + `self-test.ps1`
  validate the manifest template YAML; two pytest cases cover the allowlist and
  the orchestrator.

## [0.2.0] - 2026-07-10 — audit batch: 25 findings fixed, 15 ideas shipped, 4 reviewed-not-changed

Resolves the 2026-07-08 adversarial multi-lens audit in full: all 29 `FINDINGS`
(25 fixed, 4 reviewed-and-kept — 2 false positives, 1 accepted tradeoff, 1
already-consistent) and all 15 `IDEAS`. Each finding was re-verified against the
real source by an independent pass before any change (the audit runs ~10% false
positives / shifted line numbers). `FINDINGS.md` and `IDEAS.md` are empty again.

Two behaviour changes worth calling out:

- **`ClaudeGitPushAll` now ships `enabled: false`** (opt-in). Auto-committing and
  pushing every repo under `PROJECTS_ROOT` is too sharp a default for a public
  bundle; enable it deliberately after setting `PROJECTS_ROOT` and dry-running
  with `GIT_PUSH_ALL_DRY_RUN=1`. (4 tasks now ship disabled, of 12.)
- **`install.ps1` default profile is now `lite`** (was `full`). `full` requires an
  explicit `-Profile full`, so a no-arg or `-NonInteractive` run no longer silently
  pulls cron/`.env`/scheduler.

### Findings fixed

- **Wiki-path traversal** (P2): `normalize_wiki_path()` accepted `.`/`..` segments,
  so an LLM-emitted `projects/../CLAUDE.md` resolved to `WIKI_ROOT/CLAUDE.md` and
  `write_page` clobbered a top-level vault file. Now normalizes `\`→`/` and returns
  `""` (skip) when any resolved segment is `.`/`..`.
- **Silent wiki-pipeline failures** (P2): `wiki-compile-sessions.py`,
  `wiki-compile-kb.py`, `wiki-lint.py` `main()` returned 0 on a provider outage /
  parse failure / all-rejected drop / lint errors, so Task Scheduler saw
  `LastResult=0`. Each now accumulates a hard-failure flag and `sys.exit(1)` at the
  very end (all work still completes first; unmarked items retry next run).
- **Rejected-path content drop** (P1×2): the all-rejected branches in both compilers
  still marked the pair/source processed (deliberate — a deterministic rejection must
  not loop forever) but discarded the raw output. They now `quarantine_raw()` the
  payload under `cron/logs/rejected/` before marking, and set the hard-failure flag.
- **Flush double-feed** (P2): a session whose full JSONL was collected also had its
  `.pending` hook draft fed to the LLM (same tail twice → duplicated facts, extra
  cost). `collect_pending()` now skips+deletes a draft whose `<session-id>.jsonl` is
  being flushed this run (the on-disk JSONL is the source of truth).
- **`_run-hidden.vbs` ignores `.env` interpreter overrides** (P2): the launcher read
  `BASH_EXE`/`PYTHON_EXE` only from the process env, which is empty in Password-mode
  session 0. It now parses `<bundle>\.env` (guarded, defaults-only override) so a
  non-standard Python/Git-Bash path survives before login.
- **Installer overwrote existing config** (P2): `install.ps1` `Copy-Item -Force`'d
  `CLAUDE.md`/`settings.json` unconditionally. Added `-Force` + an existing-config
  guard: interactive offers a timestamped backup then overwrite/abort; `-NonInteractive`
  without `-Force` errors and exits 1.
- **Self-test checked the source repo, not the deployment** (P2): `self-test.ps1`
  gained `-InstallPath`; the full installer now self-tests the actual deployment and
  the source-only checks (claude-switch, doc-count, secret-guard) are gated off in
  deployed mode. Source-mode (no args) is unchanged.
- **Lite tier violated the "no extra software" contract** (P2/P3): lite no longer
  creates `.env` (full-only) and no longer runs the full source self-test — it does a
  minimal copied-file + `settings.json` JSON-parse check. `install-lite.sh` gained the
  matching POSIX offline check (README already claimed one).
- **POSIX generator emitted a broken unit for `ClaudeTaskMonitor`** (P2): the
  Windows-only Task-Scheduler monitor (`kind: bash`) was emitted as a systemd/launchd
  unit. Added a `platform: windows|posix|all` registry field; `gen-scheduler.py` skips
  non-POSIX tasks with a note.
- **CI secret scan excluded all of `.github/`** (P2): a token pasted into a workflow
  YAML would pass CI whenever the local pre-commit was bypassed. Removed the
  `.github/` pathspec exclusion (kept `.githooks/`); verified zero current matches.
- **Bootstrap false mapped-drive warning** (P3): warned on any non-`C:` path. Now
  uses the same `Win32_LogicalDisk DriveType` detection as the syncer (4=network warn,
  3=fixed ok, query-fail hedged).
- **Docs realigned with code** (P2/P3): `AGENT-INSTRUCTIONS.md` POSIX flow points at
  `gen-scheduler.py` (not manual crontab) and its Lite verify no longer hard-requires
  Python (PowerShell `ConvertFrom-Json` / guarded `python`); the README manual-Lite
  snippet copies `skills/`+`commands/`; the repo-root `CLAUDE.md` "Verification"
  section became "Local verification" (adds the pytest smoke test, drops the false
  "hook smoke tests" CI claim); `docs/wiki-method.md` describes the current
  JSONL→daily→compile flow (not the old `.pending` contract); `docs/cron-architecture.md`
  corrects the "renamed managed tasks re-found by marker" promise (sync matches by
  name) and the `ClaudeWikiFlush` row; the `projects/main` troubleshooting cause is
  corrected (no-ASCII-slug headings, not an empty `KNOWN_PROJECTS`); layout blocks list
  `requirements.txt`; CI one-liners reflect the real jobs; `<bundle-install-path>` is
  clarified as the run-from directory; GitHub wording standardized on the `github`
  remote / "release pending"; `docs/llm-routing.md` notes the public DeepSeek→OpenCode-Go
  default is deliberate and user-overridable.

### Ideas shipped

- **Installer preflight + `-DryRun` + open-items report** — `install.ps1` gained a
  `Preflight-Full` gate (real-vs-Store-stub Python, git, deps, drive type, existing
  config), a `-DryRun` plan mode across every mutating action, and an end-of-run
  "Open items" summary (unset keys, empty maps, remaining placeholders, task count).
- **Rejected-output quarantine + per-phase heartbeat + atomic page write** —
  `utils.py` gained `quarantine_raw()`, `mark_phase_success()` (writes a
  `last_success.json` heartbeat beside the state file, for exit-code-independent
  staleness monitoring), and `write_page()` now writes via temp+`os.replace` (atomic).
- **`platform` registry field + POSIX guard** — see the `ClaudeTaskMonitor` finding; a
  pytest test asserts no Windows-only task leaks into generated POSIX units.
- **CI/guard coverage** — `check-doc-counts.py` accepts number-words for the total and
  cross-checks task *names* (not just counts) against the docs table; a new
  `scripts/check-agents-sync.py` guards the `home-claude/CLAUDE.md` ↔ `codex/AGENTS.md`
  universal-block mirror (heading presence); the Windows CI job now runs
  `self-test.ps1`.
- **Pipeline test coverage** — `tests/test_pipeline.py` gained an end-to-end flush
  test (raw JSONL → daily, plus the dedup/no-reprocess path) and a malformed-output
  test (a path-escaping page → non-zero exit, no page outside `projects/`, quarantine
  file written).
- **Docs** — a per-task data/cost/publishing matrix in `docs/cron-architecture.md`, a
  POSIX full end-to-end quickstart and an install-contract matrix in `INSTALL.md`.

### Reviewed, not changed

- **`pre-compact`/`session-end` pending overwrite** (claimed P1): the second hook
  overwrites the first's `.pending/<sid>.md`, but that is not data loss — flush reads
  the full append-only JSONL and pre-compact also writes `handoff.md`; the `.pending`
  snapshot is a supplementary fast-path. Adding per-event files would double-feed the
  LLM (see the flush fix). Left as-is.
- **State-lock timeout proceeds unlocked** (claimed P2): a conscious best-effort
  tradeoff already documented in code — hard-failing the nightly run on a rare lock
  timeout would trade a rare lost key for a guaranteed missed run. Unchanged.
- **`sync.cmd` arg command-injection** (claimed P2): false positive (re-flag of a
  2026-06-23 rejection). The elevated relaunch uses `%PASSARGS%` immediate expansion
  (no delayed expansion) and `-File` (not `-Command`), so metacharacters pass literally
  as script *parameters*, not code.
- **Cron LLM default drift** (claimed P2): false positive — the default chain
  (`deepseek → opencode → None`, Claude opt-in) is already consistent across `utils.py`,
  `docs/llm-routing.md`, `README.md` and the env template. Added only an explanatory
  note that the public default is deliberate and user-overridable.

### Sanitization

All additions use env vars / placeholders — no usernames, hostnames, LAN IPs, domains,
keys, or private paths. Two doc strings that incidentally matched the `sk-…` key shape
because the word *task* was followed by a hyphen and a long run (a hyphenated
Task Scheduler reference and a section-heading anchor)
were reworded so the generic token scan stays clean. Pre-commit denylist + generic
secret-format scan: zero matches.

## [0.1.0] - 2026-07-04 — audit batch: 11 findings fixed, 7 ideas shipped, first versioned release

First tagged release. Introduces semver: a top-level `VERSION` file, a
`.bundle-version` stamp written by the installers, and a self-test staleness
check. Resolves the 2026-07-04 adversarial multi-lens audit in full — all 11
FINDINGS and all 7 IDEAS. `FINDINGS.md` and `IDEAS.md` are now empty.

### Findings fixed

- **`bin/_run-hidden.vbs` — resolve the interpreter, not a bare name** (P2): the
  launcher ran `bash`/`python` by bare name, which a Password task's session-0
  system PATH may not resolve (Git\bin is off it by default). Now resolves
  `C:\Program Files\Git\bin\bash.exe` / `python.exe` with `BASH_EXE`/`PYTHON_EXE`
  overrides, matching the peer cron scripts.
- **Scheduled-task count drift** (P2): the registry had grown to 12 tasks / 3
  disabled while every doc still said "11 (two disabled)". Corrected README,
  INSTALL, AGENT-INSTRUCTIONS and docs/cron-architecture, added the missing
  `ClaudeWarmWindow` to the task table + README cron-tree.
- **compile-sessions silent content drop** (P3): when the LLM returned changes but
  `normalize_wiki_path` rejected every path, the pair was marked compiled and
  logged an innocuous "→ 0 changes". Now emits the same loud content-dropped ERROR
  wiki-compile-kb already does (stderr + log).
- **flush same-day append stranding** (P3): a same-day re-flush cleared
  `compiled_dailies` but not the per-project `compiled_pairs`, so compile-sessions
  re-listed the daily yet skipped every already-compiled project. Now also drops
  the `DATE#…` pair markers.
- **sync-tasks.ps1 — repetition never compared** (P3): editing `repeat_every` /
  `repeat_for` never propagated. Now compared as durations (normalization-proof,
  so a P1D↔PT24H re-emit isn't a phantom change).
- **`notify_telegram` removed** (P3): a per-task registry field nothing read, with
  a doc falsely claiming removing it silenced alerts. Dropped from all 12 entries +
  the parser default; the doc now says alerts are gated only by the Telegram env vars.
- **git-push-all.sh alert gate** (P3): the three Telegram alerts fired only under
  `[ -x telegram-send.sh ]`, false on POSIX/CI (the file ships 100644). Changed to
  `[ -f ]`, matching the ungated peer scripts.
- **claude-warm-window.sh `.env` fallback** (P3): added the bundle-`.env` parser so
  `CLAUDE_BIN` resolves in session 0 (now documented in the env template).
- **`WIKI_LOG_RETENTION_DAYS`** (P3): added to the env template (read but undocumented).
- **md2pdf-sync.py interpreter var** (P3): now `CLAUDE_HOOK_PYTHON or PYTHON_EXE or
  sys.executable`, closing the drift while keeping the twin-hook override.

### Ideas shipped

- **Doc-count CI guard** — `scripts/check-doc-counts.py` derives the task count from
  `registry.yaml` and fails on doc drift; wired into CI and self-test.
- **DRY secret-scan** — CI now sources `home-claude/cron/lib/secret-scan.sh` instead
  of inlining a second copy of the token regex.
- **Secret-guard bootstrap** — `scripts/enable-guard.{sh,ps1}` activate the
  pre-commit hook + seed a local `.sanitize-patterns.md`; self-test warns when the
  hook is inactive.
- **Pipeline smoke test** — a `mock` LLM provider (`WIKI_LLM_PROVIDER=mock`, reads
  `WIKI_LLM_MOCK_RESPONSE`) plus `tests/test_pipeline.py` drive compile-sessions →
  build-index → lint offline; wired into CI via `requirements-dev.txt`.
- **Version stamping** — `VERSION` + `.bundle-version` + self-test staleness check.
- **Guided installer** — `scripts/install.ps1` (lite/full, `-NonInteractive`).
- **POSIX support** — `scripts/install-lite.sh` (lite) and `scripts/gen-scheduler.py`
  (systemd/launchd units from the OS-neutral registry) for the full tier.

Sanitization: all new files use placeholders / env vars only — no hostnames,
usernames, keys, or private paths. Secret-format scan clean.

## 2026-06-23 — Kimi K2.7 review batch (7 fixes, 6 false positives)

Resolved the 7 open P3 findings from the 2026-06-23 Kimi K2.7 (`kimi-k2.7-code`
via OpenCode Go) whole-project review. All low-severity robustness/footgun nits;
none manifested in the shipped templates, but each is now fixed. Every fix was
verified with a focused test (regex match table, isolated-function calls via AST
extraction, end-to-end hook run, `scripts/self-test.ps1` green).

- **`cron/admin/sync-tasks.ps1` — order-independent registry parse**: top-level
  keys (`launcher:`, `managed_marker:`) are now read wherever they appear, even
  after `tasks:`. Previously a one-way `$inTasks` latch silently dropped them →
  `launcher=$null` → fail-loud "launcher not set".
- **`cron/admin/sync-tasks.ps1` — `<Repetition>` for Weekly/Monthly**:
  `repeat_every`/`repeat_for` were only emitted for Daily triggers and silently
  dropped for Weekly/Monthly. The `${rep}` fragment is now in all three calendar
  heredocs (additive — empty when no repetition is set).
- **`cron/admin/sync-tasks.ps1` — quote-aware inline-array split**:
  `Parse-InlineArray` replaced the naive `-split ','` with a small quote-tracking
  state machine, so a quoted element like `'a,b,c'` stays one item.
- **`cron/admin/sync-tasks.ps1` — argument quoting**: new `Quote-Arg` helper
  doubles embedded `"` and wraps on whitespace/quote, so a `script_args` value
  containing a quote no longer produces an unbalanced command line.
- **`hooks/block-iptables-save-to-rules.py` — `-f`/`--file` form**: the deny
  pattern now also catches `iptables-save -f /etc/iptables/rules.v4` (the flag
  writes the same persistent file directly, bypassing the old `>`/`tee`-only
  pattern).
- **`cron/hooks/utils.py` + `cron/memory-update.py` — robust JSON-object
  extraction**: added `extract_first_json_object()` (brace-balanced, string- and
  fence-aware, sibling of `extract_first_json_array`). `memory-update.py` uses it
  in place of a greedy `re.search(r"\{[\s\S]*\}")` that over-captured when the
  object was followed by prose or a second object.
- **`cron/wiki/wiki-lint.py` — full bash path in session 0**: `send_telegram_alert`
  resolves `BASH_EXE` / `C:\Program Files\Git\bin\bash.exe` instead of a bare
  `bash`, matching the peer cron scripts (Git\bin is not on PATH in session 0).

Dropped as false positives after checking against the source (recorded so they
are not re-investigated): AtStartup `<Delay>` re-registration, `sync.cmd`
injection/TOCTOU, kind=exec mapped-drive bypass, dry-run `git reset` data loss,
`.env` inline-comment stripping, and `-Only` summary totals. See the prior
`FINDINGS.md` history in git for the per-item reasoning.

## 2026-06-20 — GLM-5.2 weekly-review batch (1 fix, 11 false positives)

The auto-cron `ClaudeCodeReviewWeekly` (GLM-5.2 via OpenCode Go) appended 12
findings (2 P1, 7 P2, 3 P3). Each was adversarially verified against the
current source by an independent skeptic. Eleven did not survive: most were
re-flags of code the 2026-06-18 batch already fixed, or rested on a premise
that is factually wrong about the current code.

### P3 — correctness

- **`wiki/wiki-flush-sessions.py` backlog tie-break**: `find_backlog_jsonls()`
  sorted candidates by `-mtime` only, so files with equal mtime were ordered by
  `glob()` (filesystem) order — non-deterministic across runs. Added a secondary
  key (`x[2].name`) so the nightly slice is reproducible. Self-correcting before
  (the backlog drained over many nights), so this is a determinism nit.

### Reviewed, not changed (false positive / already fixed / cannot trigger)

- **P1 `utils.py` state_add/state_remove "load before lock"**: false — the lock
  is acquired *before* `load_state()` (the read-modify-write is already inside
  the inter-process lock).
- **P1 `ci.yml` secret guard**: false — the Telegram bot-token shape
  (`[0-9]{8,10}:…{35}`) is already in the pattern, `sk-…{16,}` is open-ended (it
  does not miss long keys), and `git grep` already scans any committed `.env`.
- **P2 `sync-tasks.ps1` kind=exec arg join**: false — `$rest` already carries its
  own leading space (`' ' + …`), so command and args are separated.
- **P2 `sync-tasks.ps1` trigger date compare**: already fixed — the compare
  extracts and compares only `HH:mm`, never the StartBoundary date.
- **P2 `claude-task-monitor.sh` fail-count filter**: cannot trigger — Windows
  task names cannot begin with whitespace; the count only picks an alert header
  and the full failure text is always sent.
- **P2 `utils.py` `_llm_claude` bare `claude` path**: false in context — that
  branch is manual-opt-in only (`WIKI_LLM_PROVIDER=claude`) and unreachable from
  any session-0 cron run, so the PATH/hijack premise does not apply.
- **P2 `telegram-send.sh` token via heredoc**: false — the token is fed over
  stdin (`-K -`, out of argv by design); an unquoted heredoc expands `${TOKEN}`
  once and bash never re-scans the result, and tokens contain no `$`.
- **P2 `wiki-compile-sessions.py` reads all pages**: false — it reads one
  project's pages (bounded), and the LLM payload is already capped
  (`MAX_CONTENT_BYTES` / `MAX_PAGES_WITH_CONTENT`).
- **P2 `git-push-all.sh` stale ref on fetch failure**: already fixed — the fetch
  was added on 2026-06-18 before the hash compare; `|| true` only keeps the sweep
  alive offline and cannot manufacture a false "up to date".
- **P3 `utils.py` parse_frontmatter block scalars**: cannot trigger — the only
  writer (`dump_frontmatter`) never emits block scalars, and the limited subset
  is documented.
- **P3 `claude-healthcheck.sh` deprecated wmic**: false — `df -h` is primary and
  succeeds under Git Bash; `wmic` is an unreachable fallback and non-fatal anyway.

## 2026-06-18 — GLM-5.2 external review batch (5 fixes, 1 reviewed-not-changed)

External code review (GLM-5.2 via OpenCode Go) over the cron pipeline + admin
scripts surfaced 8 findings; each was adversarially verified against the real
source. Two were false positives already guarded in code (`claude-task-monitor.sh`
`ConvertTo-Json` single-object → already wrapped via `isinstance(tasks, dict)`;
`utils.py` `_llm_claude` "missing `text=True`" → already present), and both
reported P1s were downgraded on verification. The five real defects were fixed,
then re-reviewed (no regressions). `FINDINGS.md` is trimmed back to an empty shell.

### P2 — correctness & hardening

- **`admin/sync-tasks.ps1` task-arg compare**: the action-change check did a
  verbatim `$current.args -ne $wantedArgs`; Task Scheduler re-emits a registered
  task's Arguments with normalized whitespace, so the compare was perpetually
  true and the task was re-registered on every sync run. Added `Normalize-TaskArgs`
  (collapse `\s+`, trim) on both sides to restore idempotency — we always join
  args with single spaces, so no real change is hidden.
- **`admin/sync-tasks.ps1` password lifetime**: the decrypted DPAPI password was
  cached in a script-scope variable for the whole run. It is now released
  (`$null` + `[GC]::Collect()`) right after the registration loop — defense in
  depth; shortens the cleartext exposure window (still encrypted at rest).
- **`admin/sync.cmd` relaunch args**: `set /p PASSARGS=<file` stops at the first
  newline; switched to `for /f "usebackq delims="` to read the args line
  robustly. (The `-File` relaunch already neutralizes injection; this is a
  robustness nit.)
- **`git-push-all.sh` stale remote ref**: the up-to-date check compared against
  `origin/<branch>` without fetching, so a force-push on origin left the
  remote-tracking ref stale and a needed push was silently skipped. Now
  `git fetch -q origin "$branch"` before the compare (main loop and wiki block);
  skipped in dry-run, errors swallowed so the sweep continues offline.

### P3 — portability

- **`claude-healthcheck.sh`**: the remote-metrics SSH call now passes `-T` (no
  PTY), overriding any `RequestTTY` in the host's ssh-config alias so stray
  pseudo-terminal noise can't pollute the captured output.

### Reviewed, not changed

- **`utils.py` `state_add`/`state_remove` per-call `load_state()`** (GLM P3,
  "redundant I/O in loops"): left as-is. The per-call reload is deliberate — it
  pairs with the inter-process state lock (`_acquire_state_lock`) so a slow flush
  overlapping a compile run cannot lose keys via a load→modify→save race. Caching
  state in memory would reintroduce that race, and the I/O is negligible against
  the LLM call + `time.sleep(5)` in the same loop. (GLM also misattributed it to
  `state_get()`, which runs once per run, not in a loop.)

## 2026-06-17 — Resolve the full 2026-06-15 analysis batch (FINDINGS + IDEAS)

Fixed and removed every open item in `FINDINGS.md` (the 2026-06-15
multi-agent analysis: ~28 defects, plus the 2026-06-14 CLAUDE.md/AGENTS.md
sync-drift note) and implemented all four `IDEAS.md` proposals. Code fixes
were applied across disjoint files in parallel, then adversarially
re-verified; docs/counters and the cross-cutting bits were reconciled by
hand. Both `FINDINGS.md` and `IDEAS.md` are now trimmed to empty shells.

### P2 — correctness & silent failures

- **`utils.py` `parse_llm_json` / `extract_first_json_array`**: a bracketed
  scalar token in prose (e.g. a footnote `[1]`) is no longer mistaken for the
  JSON array — the scanner now only accepts an array whose first inner
  non-whitespace char is `{`, and keeps scanning otherwise.
- **`utils.py` JSON-repair loop**: a literal control char inside a string
  (`Invalid control character`) is now repaired via the existing
  `\n`/`\r`/`\t`/drop ladder instead of falling straight to `[]`.
- **`utils.py` `_llm_deepseek`**: on the final 429/529 attempt it now marks
  `deepseek` depleted in the circuit breaker and returns immediately
  (mirroring `_llm_opencode`) instead of sleeping a dead 90s and re-attempting
  a throttled provider all run.
- **`wiki-compile-sessions.py` `parse_daily_by_project`**: two same-named
  sections (e.g. two `## main` blocks) now merge instead of the first body
  being silently overwritten.
- **`block-iptables-save-to-rules.py`**: the guard regex now blocks
  filtered-pipe-then-redirect / `… | tee rules.v4` forms it previously let
  through (dropped `|` from the gap classes, simplified the `tee` branch);
  still allows `iptables-restore < rules.v4` and `cat rules.v4`.
- **`md2pdf-sync.py`**: the `stat()` access is now inside `try/except OSError:
  continue`, so a file that vanishes mid-sweep no longer crashes `main()` and
  suppresses the failure alert.
- **`memory-update.py`**: dedup now sees the FULL `USER.md` / cross-notes
  (tail fallback only past 40 KB) instead of only the tail, so old facts stop
  being re-appended; the job gained a `--dry-run` preview and now returns
  non-zero (+ Telegram alert) on a provider-depleted night.
- **`claude-task-monitor.sh` + `cron/admin/sync-tasks.ps1`**: the
  Password+mapped-drive policy is consolidated onto a real
  `Win32_LogicalDisk DriveType=4` check (was "not C: == mapped", which
  false-alarmed daily on a valid `D:\` install). `sync-tasks.ps1` is now the
  fail-loud enforcement point (skips a mapped-drive Password task at
  registration); the monitor is a backstop. Also: quote-aware inline-comment
  stripping in `Parse-RegistryYaml`, and the dead `needs_drive_s` field removed.

### P3 — robustness, hygiene, docs

- **`utils.py`**: line-anchored `## YYYY-MM-DD` match in
  `append_per_project_log` (was a substring `index()` that could splice
  mid-line); `dir_to_project` docstring notes the leaf-name collision escape
  hatch; `_migrated_state_from_log` docstring documents that `compiled_pairs`
  is intentionally not rebuilt; new `state_remove()` helper.
- **`wiki-compile-sessions.py`**: oversized blank-line-free blocks are
  hard-split below `MAX_PART_SIZE` (closes the chunker stall gap);
  `blind_update` is driven from a single "any body withheld?" signal (count OR
  byte cap), preventing clobber of an unseen page; `apply_changes` skips
  non-dict change entries.
- **`wiki-flush-sessions.py`**: a same-day flush retry against an
  already-compiled daily now `state_remove`s the date from `compiled_dailies`
  so the next compile reprocesses it (no more stranded sections).
- **`wiki-lint.py`**: `[[page#anchor]]` links no longer report a false broken
  link (anchor stripped before lookup).
- **`log-retention.py`**: prunes `*.jsonl` (the `provider_attempts_*` routing
  audit logs) alongside `*.log`.
- **`claude-switch.ps1`**: `CCR_HOST`/`OLLAMA_HOST` parse via
  `LastIndexOf(':')` + `[int]::TryParse` (IPv6-safe, friendly error + `exit 2`
  instead of a cryptic cast crash on every invocation).
- **`settings.json` + `settings.example-with-hooks.json`**: added
  `Bash(python:*)` (Windows has no `python3`); the example file now wires
  `SessionStart` / `SessionEnd` / `PreCompact` lifecycle hooks (opt-in).
- **Task-count drift**: docs corrected to **11 tasks (two disabled:
  `ClaudeWikiCompileKB`, `ClaudeMd2PdfSync`)** across `README.md`,
  `INSTALL.md`, `AGENT-INSTRUCTIONS.md`, `docs/cron-architecture.md`
  (+ added the missing `ClaudeMd2PdfSync` table row and the
  `md2pdf-sync.py` README cron-tree line).
- **`pwsh` → `powershell`**: documented self-test invocations now use
  `powershell -File` (runs on PS 5.1, the bundle's stated platform) in
  `README.md`, `INSTALL.md`, `bootstrap-registry.ps1`, `self-test.ps1`.
  CI keeps `shell: pwsh` (GitHub runners ship it).
- **Mirror-rule alignment**: `home-claude/CLAUDE.md` now lists all six
  universal blocks that mirror into `codex/AGENTS.md` (added secrets/.env +
  Task Scheduler); the 2026-06-14 sync-drift note is reconciled (the
  reverse-direction mirror note already lives in `codex/AGENTS.md`; the
  wiki-specific Error/alert block is intentionally not mirrored).

### IDEAS implemented

- **Shared secret-scan snippet** — new `home-claude/cron/lib/secret-scan.sh`
  is the single source of the token regex; `.githooks/pre-commit` sources it,
  and `git-push-all.sh` now scans the staged diff before each unattended
  commit (unstage + skip + Telegram alert on a hit), closing the
  push-without-scan leak path.
- **Password+mapped-drive predicate consolidated** — see the P2 entry above.
- **`requirements.txt`** added (`requests`, `PyYAML`) and wired into INSTALL
  Tier-2, the README, CI, and a new `self-test.ps1` preflight (WARN on missing
  `requests`/`PyYAML`, Python < 3.10, and unset `PROJECTS_ROOT` under
  `~/.claude`). `PROJECTS_ROOT`/`PYTHON_EXE`/`BASH_EXE` documented in
  `config/llm-providers.example.env` + INSTALL.
- **`memory-update.py` dry-run + outage alert** — see the P2 entry above.

### Sanitization

No private data introduced. New literals are limited to the standard public
Git-for-Windows bash path (env-overridable), RFC-style `127.0.0.1` defaults,
and `<user>` / `<python-exe>` placeholders. The secret-guard pattern was
factored, not weakened. Verified with the pre-commit denylist + generic token
scan (zero matches).

## 2026-06-11 — Wiki-pipeline stall fix + silent-failure hardening (meta-repo port)

Second port from the meta-repo's Fable 5 batch — bug fixes the earlier
reliability port did not cover. Adapted to the bundle's `.processed.json`
state store and config-driven `PROVIDERS` table (not a raw cherry-pick).

### P1 — data-pipeline stall

- **`wiki-compile-sessions.py`: large-daily infinite retry.**
  `compile_project_data` sent the whole project blob to `llm_call` in one
  shot; an oversized project (~160 KB seen in practice) failed
  deterministically, and the daily was only marked compiled when
  `failed==0` — so a single big project blocked the **entire** daily
  forever and re-ran every other project through the LLM nightly. Now:
  the blob is chunked on `\n\n` boundaries at ~80 KB/part (any failed
  part → project retried whole), and per-`(daily, project)` pair markers
  (`state_get/state_add("compile_sessions", "compiled_pairs", …)`) let
  already-succeeded projects inside a stuck daily be skipped on retry.

### P2 — silent failures

- **`utils.py` `_llm_opencode`**: an empty/reasoning-only response is now
  `None` (so the fallback fires) instead of returning `""` as success.
- **`utils.py` fence stripping**: ```` ```json ```` unwrapping in
  `extract_first_json_array` / `parse_llm_json` is anchored to the start/end
  of the response, so a fenced block in the *middle* of a JSON string is no
  longer cut out (content corruption).
- **`wiki-flush-sessions.py`**: `##` headings inside extracted text are
  demoted to `###` (a stray `##` otherwise forged a phantom project section,
  since compile splits the daily on `## `).
- **`wiki-compile-kb.py`**: source files younger than 5 min are skipped
  (un-marked) to avoid ingesting a half-written file mid-update; a change set
  where every path was rejected by `normalize_wiki_path` (`0 applied`) is now
  marked processed instead of retried forever.
- **`git-push-all.sh`**: a failed push now sends a Telegram alert and
  `exit 1` (was always `exit 0`, so the task monitor never caught it).
- **`telegram-send.sh`**: the Bot API response is checked — HTTP≠200 or
  `{"ok":false}` now `exit 1` instead of an HTTP-200 `ok:false` vanishing
  silently (worst-case failure for an alert channel).
- **`memory-update.py`**: applies the `SKIP_JSONL_PROJECTS` filter and
  `is_subagent_jsonl` check (the helpers already shipped in `utils.py` but
  were never called), so sub-agent sessions stop polluting memory extraction.

### P3 — robustness

- **`errors="replace"`** on vault `.md` reads in `wiki-compile-sessions.py`
  and `wiki-lint.py` — one corrupt file no longer aborts the whole run.

## 2026-06-11 — Reliability & observability port from the meta-repo

Ported generic upstream hardening that the bundle lacked (adapted to the
bundle's config-driven `PROVIDERS` table, not a raw diff cherry-pick):

- **LLM dispatcher circuit breaker** (`cron/hooks/utils.py`): a provider that
  returns 402 (insufficient balance) or exhausts its 429/529 retries is marked
  depleted for the rest of the process; later `llm_call()`s skip it instead of
  hammering the same dead provider across a multi-part job. Per-process only.
- **Startup provider log + atexit run-summary**: one `[llm] provider=…` line at
  the first call (config-drift diagnosis) and one summary line at exit listing
  which providers went dark and how many calls were skipped.
- **Routing audit log**: one JSONL line per HTTP attempt →
  `cron/logs/provider_attempts_<date>.jsonl` (provider/model/status/latency/
  fallback_from), best-effort, daily rotation. For after-the-fact stats on the
  429/402 share, per-provider latency and how often the fallback fired.
- **git-push-all protected-deletions guard**: deletions of `FINDINGS.md`/
  `AGENTS.md`/`CLAUDE.md`/`registry.yaml`/`project-knowledge-base.yaml` are
  unstaged before the nightly auto-commit (with a Telegram alert) so the sweep
  can't silently nuke a key file; `GIT_PUSH_ALL_DRY_RUN=1` preview and
  `GIT_PUSH_ALL_LIB=1` source-for-tests mode added.
- **task-monitor managed/ORPHAN classification**: failing tasks are tagged
  `[managed]` (carry the registry sync marker) vs `[ORPHAN]` (not driven by the
  registry), with a remediation hint for orphans.
- **md2pdf-sync cron** (`cron/md2pdf-sync.py`, registry `ClaudeMd2PdfSync`,
  disabled by default): nightly catch-up that regenerates any PDF whose paired
  `.md` is newer — complements the existing `md2pdf-on-edit.py` hook for edits
  made outside Claude Code (Obsidian, git pull, external editors).

## 2026-06-10 — Fable 5 project-analysis: full fix batch (1×P1, 11×P2, ~30×P3)

### P1

- **`.env` lived where nothing read it.** All docs told users to create
  `<repo-root>/.env`, but the pipeline reads `~/.claude/.env` (BUNDLE_ROOT of
  the deployed `cron/`) and `claude-switch.ps1` read only `scripts/.env`.
  Now: docs (INSTALL step 9, AGENT-INSTRUCTIONS step 6, README, the env
  template header) all point at `~/.claude/.env`; `claude-switch.ps1` falls
  back to `~/.claude/.env` after the script-local `.env`; `scripts/.env.example`
  (a second committed template with non-empty values, violating the
  one-template rule) is removed — `config/llm-providers.example.env` is the
  single template again, now including `OLLAMA_HOST`.

### Data-loss / reliability (P2)

- **wiki-flush**: re-running on the same day APPENDS to the existing daily
  instead of overwriting it (the first run's JSONLs are already marked
  processed — their content was unrecoverable); backlog collection now
  excludes files already picked by the 48h pass (they were processed twice:
  double LLM cost + duplicated daily content); sources B/C/E
  (feedback/plans/incidents) are filtered by mtime ≤48h instead of being
  re-fed to the LLM nightly; collector reads are crash-proof
  (`errors="replace"` + per-file try).
- **wiki-compile-sessions**: a daily is marked `compiled` only when every
  project succeeded — an LLM-provider outage no longer permanently drops a
  daily; when the LLM saw only page names (>30 pages), "update" now APPENDS
  (with idempotent dedup) instead of blindly overwriting bodies it never read.
- **`_log.md` direction fixed**: new date blocks are prepended after the H1
  (as `get_project_log`'s head-slice always assumed), so session-start
  injects the freshest activity, not the oldest.
- **`.processed.json`**: corrupt state now rebuilds from the `log.md` journal
  instead of resetting dedup; `state_add` takes a best-effort lock file so an
  overlong flush can't clobber compile's state writes.
- **task-monitor no longer fail-silent**: a broken collection step (empty or
  `ERROR:` output) now SENDS an alert instead of suppressing all alerts;
  literal `\n` in size warnings fixed; "OK" no longer leaks into alert text;
  `PROJECTS_ROOT` env override + `.env` loading added.
- **git-push-all**: refuses to scan the user profile when deployed to
  `~/.claude` without an explicit `PROJECTS_ROOT` (it auto-committed and
  pushed every repo under `C:\Users\<user>`); reads `.env` (session 0 has no
  user env); skips detached-HEAD repos.
- **pre-commit secret-guard**: `tr -d '\r'` — a CRLF-saved
  `.sanitize-patterns` (the Windows default) silently disabled the entire
  personal denylist; the `.tmp` fallback file is now covered by `.gitignore`
  (`.sanitize-patterns*`) and the hook's own filename block.
- **settings.json**: permission rules unified to the documented
  `Bash(cmd:*)` prefix form (`Bash(git *)` etc. were literal matches that
  never fired); example file's blanket `"Bash"` allow-all removed; the two
  allow lists are identical again (delta = hooks only).
- **claude-switch.ps1**: no longer overwrites the user's accumulated
  permissions (incl. deny/ask) in `settings.local.json` on every switch —
  the default block is seeded only when none exists; CCR auto-launch now
  re-probes before writing the config.
- **telegram-send.sh**: `chat_id` JSON-encoded (an `@channelname` no longer
  breaks the body); text truncated to 4000 chars (4096 limit → HTTP 400 →
  silently lost alert).

### Smaller fixes (P3)

- `parse_llm_json`: truncated-at-EOF responses return `[]` instead of
  `TypeError: ord('')`; non-array JSON is rejected at the parser (was an
  `AttributeError` that killed the whole compile loop).
- `precompact-handoff.py` keeps the **end** of the transcript (the freshest
  messages) when truncating, not the beginning.
- `wiki-lint`: `_log.md` excluded (false "ambiguous name"/"thin content" on
  every project); the documented Telegram alert is actually invoked
  (still opt-in via `ENABLE_TELEGRAM_ALERTS`).
- `memory-update.py`: user messages containing an embedded
  `<system-reminder>` block are kept (block stripped) instead of dropped;
  project naming unified with the wiki pipeline via `dir_to_project`; the
  cross-notes phase documented as opt-in (needs `scan-results/scan_*.json`).
- Hooks tolerate valid-but-non-object JSON on stdin (no more traceback).
- `claude-healthcheck.sh` reads `.env` (the comment said it did; it didn't)
  and `cron/prompts/healthcheck.md` now actually ships.
- `self-test.ps1` step 5 no longer reads a stale `$LASTEXITCODE` (falsely
  FAILED on machines without Python).
- `sync-tasks.ps1` detects trigger TYPE and Weekly day-of-week changes
  (previously only HH:MM was compared — silent drift).
- CI: shellcheck now covers `.githooks/pre-commit`; registry `script:` paths
  are verified to exist in the bundle.
- Docs: wrong log names fixed (`task-monitor_*`, `wiki-*`,
  `sync-tasks_<timestamp>`); CCR link → `musistudio/claude-code-router`;
  Codex link → `openai/codex`; launcher "preserves stdout/stderr" claim
  corrected; task count 9 → 10 everywhere; layout blocks synced with the
  tree; "There is no CI yet" replaced with the real CI description;
  `wiki/index.md` auto-section stubs replaced with what build-index actually
  maintains; deploy-broken relative links reworded.

### Architecture cleanups

- Duplicate index writers removed from both compilers — `wiki-build-index.py`
  (scheduled right after) is the only index owner.
- `wiki-compile-kb.py` uses the robust `utils.parse_llm_json` instead of a
  greedy regex + bare `json.loads`; dead `source_already_processed` import
  removed.
- Wiki scripts import `BUNDLE_ROOT`/`WIKI_ROOT`/... from `utils.py` instead
  of re-deriving them (one source of truth for the layout).
- `PROVIDERS` is now genuinely the single source of truth: `max_tokens` /
  `temperature` / `max_retries` moved into the table; an unknown
  `WIKI_LLM_PROVIDER` warns loudly and falls back instead of silently hitting
  the default branch; `_llm_minimax`/`MINIMAX_*` renamed to
  `_llm_opencode`/`OPENCODE_*` (they always called OpenCode Go).
- `codex/AGENTS.md` regained the Secrets and Windows Task Scheduler universal
  blocks that the mirror rule requires.
- Documented (previously not at all): the claude-switch `ollama` mode in
  `docs/llm-routing.md` + README; backfilled the missing CHANGELOG entries
  for the 2026-06-08/09 ollama commits (Ollama backend, per-script `.env`,
  opencode model picker `minimax-m3`/`qwen3.7-max`, Ollama model list
  updates).

## 2026-06-07 — Review fixes + package-quality pass

### Bug fixes (from an external review)

- **KB compiler never retried failed files.** `wiki-compile-kb.py` logged
  failures as `ERROR` while the dedup reader skipped only `(ERROR)` (with
  parens), so a failed source was treated as done. Dedup now lives in a JSON
  state file (below), and failures are simply never recorded → retried.
- **`claude-switch.ps1 status` had a side effect.** It created `.claude/`
  before the `status` branch returned; the dir is now created lazily only
  when a write will happen, so `status` is truly read-only.
- **`sync-tasks.ps1 -DryRun` crashed on the template.** `Test-Path` choked on
  the `<bundle-install-path>` placeholder's `<`/`>`. A placeholder guard now
  prints "replace placeholders" and exits cleanly.
- **All projects collapsed into `main`.** `normalize_project_name()` returned
  `main` for any heading when `KNOWN_PROJECTS` was empty (the template
  default). It now derives a clean ASCII slug from the heading (incl. the
  `Project — extracted facts (slug)` and backtick forms), falling back to
  `main` only for unparseable/non-ASCII headings. Fixed a latent
  `lstrip("project:")` bug in the same function.
- **JSONL dedup keyed by bare filename.** Flush now keys processed sessions by
  `project/name` (legacy bare-name keys still accepted on read).
- **Failed flush wrote `(extraction failed)` into the daily log**, feeding
  noise to the compiler. Failed projects' sections are no longer written; their
  JSONLs stay unprocessed and are re-collected next run (no data loss).
- **OpenCode key name.** `OPENCODE_GO_KEY` is now accepted as an alias of
  `OPENCODE_GO_API_KEY` (the latter wins) in `utils.py` and `claude-switch.ps1`.

### Package-quality improvements

- **Processed-state moved to `.processed.json`** (`utils.py` `load_state` /
  `state_get` / `state_add`), replacing fragile regex-parsing of `log.md`.
  `log.md` is kept as a human journal; `_migrated_state_from_log()` seeds the
  JSON from an existing `log.md` so upgrades don't reprocess history. Under
  `--dry-run` that migration is computed in memory but **not persisted**
  (honouring "no state changes"). The state file is gitignored.
- **Single LLM-provider source of truth.** A `PROVIDERS` table in `utils.py`
  now declares every cron provider's env names / endpoint / default model;
  the module constants derive from it. Mirror table added to
  `docs/llm-routing.md`; pointers added to `.env` template and
  `claude-switch.ps1`.
- **`--dry-run` / `--no-llm` flags** for the wiki scripts: collect and report
  sources without any LLM call, network, or writes.
- **`scripts/self-test.ps1`** — one-command offline check (JSON, compileall,
  YAML, hook smoke, `claude-switch status` side-effect-free, `sync-tasks
  -DryRun`, placeholder report).
- **`scripts/bootstrap-registry.ps1`** — substitutes `<bundle-install-path>` /
  `<user>` in `registry.yaml` and validates the Password-mode path policy
  (warns on mapped drives). When `-InstallPath` is given, it targets the
  registry **under** that path (the deployed copy) by default, not the bundle
  source.
- **`.github/workflows/ci.yml`** — ubuntu (compileall, JSON, YAML, secret-guard
  reusing the pre-commit token patterns, shellcheck) + windows (`.ps1`
  parse-check).
- **Log retention.** New `cron/log-retention.py` + `ClaudeLogRetention` weekly
  task prune `cron/logs/*.log` older than `WIKI_LOG_RETENTION_DAYS` (30d).
- **wiki-lint project-collapse check** — warns when `projects/main` holds ≥80%
  of pages (early-warning for broken project normalization).
- Docs/counters updated (9 → 10 tasks) across `README.md`, `INSTALL.md`,
  `docs/cron-architecture.md`, plus new troubleshooting tables in
  `README.md` and `INSTALL.md`.

## 2026-06-05 — Reliability & public-repo contract fixes

Three review findings addressed:

- **P1 — wiki flush could lose data after a transient LLM failure.** In
  `home-claude/cron/wiki/wiki-flush-sessions.py`, a failed extraction still
  deleted that project's `.pending/` files and logged its JSONLs as
  processed, so provider/network blips permanently skipped session content.
  Now `collect_pending()` returns each consumed file paired with its project,
  the flush loop tracks `failed_projects`, and pending deletion / processed
  logging skip those projects so their data is reprocessed next run.
- **P2 — committed env template violated the "all values empty" rule.**
  `config/llm-providers.example.env` had `CCR_HOST=127.0.0.1:3456` and
  `WIKI_LLM_PROVIDER=deepseek`; both are now empty with the default moved
  into the comment. `home-claude/cron/hooks/utils.py` now falls back to
  `deepseek` when `WIKI_LLM_PROVIDER` is set-but-empty (matching how
  `claude-switch.ps1` already treats an empty `CCR_HOST`).
- **P2 — memory-update crashed on a fresh install.**
  `home-claude/cron/memory-update.py` iterated `~/.claude/projects` without
  checking it exists; on a new machine the scheduled task died with
  `FileNotFoundError`. `main()` now guards the missing dir and logs
  "nothing to process".

## 2026-05-28 — Lite / Full install profiles

Added a **lite vs full** framing on top of the existing Tier 1 / Tier 2
structure. No renames — they're synonyms, and Tier 1 / Tier 2 stay the
canonical split.

- **Lite** = config only, zero extra software (CLAUDE.md, settings.json,
  skill templates, slash command). Tier 1 *minus* the optional Python
  hooks. Deployable on a machine with no Python/Git/Node.
- **Full** = lite + Python hooks + wiki + cron pipeline + companions.
  Tier 1 + Tier 2.

Docs touched:
- **`INSTALL.md`** — new "Lite vs Full — pick a profile" decision table
  near the top, mapping each profile to tiers, steps, and prerequisites.
- **`README.md`** — intro reworked to lead with lite/full; states that
  lite needs nothing beyond VS Code + the Claude Code extension.
- **`AGENT-INSTRUCTIONS.md`** — intro now picks lite vs full and checks
  target prerequisites (`git`/`python`, incl. the Windows Store stub
  trap) before Full; the copy step separates the Python `hooks/`
  (full-only) from the markdown skills/commands (lite); report template
  updated.
- **`CLAUDE.md`** — maintainer note that lite/full are synonyms over the
  tier names.

## 2026-05-27 — GLM-5.1 external review fixes

Findings accepted from a second-opinion review by GLM-5.1 (3× P1 → P2
after validation, 3× P2 valid, 2× P3 valid; 4× rejected as halluc or
accepted limitations).

### Security / safety
- **`home-claude/cron/git-push-all.sh`** — replaced the `git status |
  grep .env` + `git add -A` two-step (race-prone) with a single
  `git add --all -- ':!.env' ':!.env.*' ':!**/.env' ':!**/.env.*'`
  pathspec exclusion. A `.env*` file that appears between status and add
  can no longer slip into the commit. Applied to both the per-repo loop
  and the wiki block.
- **`home-claude/cron/telegram-send.sh`** — replaced `source .env` with
  a safe line-by-line parser. `source` would execute arbitrary bash if
  `.env` ever contained `$(...)`, backticks, or `;`. The new parser
  accepts only `KEY=VALUE` lines (key matching `[A-Za-z0-9_]+`),
  strips surrounding quotes, and ignores `export ` prefixes / comments.
- **`home-claude/cron/claude-healthcheck.sh`** — `$WIN_REMOTE_HOST` is
  now wrapped in single quotes inside the PowerShell `-Command` string,
  blocking PS-side command injection if the variable contains
  whitespace or PS metacharacters.

### Correctness
- **`home-claude/cron/hooks/utils.py::parse_llm_json`** — capped the
  fix-up loop at 50 iterations and added a progress guard: if the
  `(pos, error)` tuple repeats between iterations (i.e. our patch
  didn't actually move the parser forward), bail with `[]` instead of
  burning more cycles. Previously the loop could run up to 200 times
  on a pathological input.
- **`home-claude/cron/wiki/wiki-flush-sessions.py`** — wrapped
  `jsonl.stat()` in `try/except OSError` in both `find_recent_jsonls`
  and `find_backlog_jsonls`. A JSONL deleted between `glob()` and
  `stat()` no longer crashes the whole nightly flush.
- **`home-claude/cron/claude-task-monitor.sh`** — broadened the mapped-
  drive policy-check regex from `\s[A-Za-z]:\\` to
  `(^|[\s\"])[A-Za-z]:\\` so a drive letter at the very start of the
  argument string (or after a quote) is caught too.
- **`home-claude/cron/admin/sync-tasks.ps1::Build-XmlTrigger`** — added
  an explicit day-of-week mapping for the `Weekly` trigger. Accepts
  both short (`Mon`) and full (`Monday`) forms, case-insensitive;
  throws a clear error on typos instead of generating an XML with an
  invalid `<Mon/>` tag that `Register-ScheduledTask` would reject with
  a cryptic message.

### Rejected after validation
- **Start-Transcript leaks the DPAPI password into the log** — `Start-
  Transcript` records host output, not cmdlet parameters. The
  `Register-ScheduledTask @xmlParams | Out-Null` call doesn't write the
  password to the host stream; the password stays out of the log.
- **`$REMOTE_SSH_HOST` shell injection in `claude-healthcheck.sh`** —
  the variable is already wrapped in `"..."` and passed as ssh's first
  argument; ssh treats it as a single hostname, no metacharacter
  expansion happens.
- **DPAPI password lives as plain-text in PS memory** — accepted: it's
  the standard pattern for `Register-ScheduledTask -Password`. The
  alternative (GMSA) isn't applicable to a personal Windows box, and
  memory-dump attacks require the same admin rights as the sync
  process itself.
- **Mini-YAML parser ignores `|` and `>` blocks** — accepted by design;
  the bundle's `registry.yaml` doesn't use them and the parser stays
  zero-dependency on purpose. Edge case noted in code.

## 2026-05-27 — review fixes (Tier 2 runnable out of the box)

Self-review found several gaps that would prevent Tier 2 from booting on a
fresh install. This patch closes them.

### Added — files that were referenced but not shipped
- **`home-claude/bin/_run-hidden.vbs`** — generic hidden-window launcher
  for Task Scheduler. `registry.yaml` declared it via `launcher:` but the
  file wasn't in the bundle; `sync-tasks.ps1` exited early with
  "launcher missing".
- **`home-claude/cron/prompts/wiki-flush-sessions.md`**,
  **`wiki-compile-sessions.md`**, **`wiki-compile-kb.md`** — three
  generic prompts the wiki compilers `read_text()` at startup. Without
  them the scripts crashed with `FileNotFoundError`.
- **`home-claude/cron/hooks/precompact-handoff.py`** — the LLM-summarized
  handoff document referenced by `pre-compact.py` and consumed by
  `session-start.py`. The hook chain was broken without it.

### Fixed — registry / cron pipeline
- `registry.yaml`: 4 tasks (`ClaudeWikiFlush`, `ClaudeWikiCompileKB`,
  `ClaudeWikiCompileSessions`, `ClaudeWikiLint`) pointed at non-existent
  `.sh` script paths while the bundle ships `.py` scripts. Switched to
  `.py` + `kind: python`.
- `ClaudeWikiCompileKB` now ships with `enabled: false` — its source
  (`kb_news/`) is intentionally not in the bundle, so a default-on task
  generated nightly log noise. `wiki-compile-kb.py` also gained an
  early-return guard if `kb_news/` is absent.
- DPAPI credential file renamed: `boss-task-cred.dat` → `claude-bundle-cred.dat`
  in `sync-tasks.ps1`, `save-cred.ps1`, and `registry.yaml`'s comment.
  "boss" was a leftover internal project name — a sanitization miss vs.
  the bundle's cardinal rule.

### Fixed — correctness and consistency
- `home-claude/cron/hooks/utils.py::dir_to_project()` — the previous regex
  did not extract the last segment of Claude Code's dir names. Replaced
  with: lookup in `PROJECT_MAP` first, then `rsplit("-", 1)[-1]` as a
  best-effort fallback. Docstring rewritten to match.
- `scripts/claude-switch.ps1` — when invoked without `-ProjectPath`, now
  writes to `<cwd>/.claude/settings.local.json` (as the README always
  said). The previous behavior wrote into the bundle's own `scripts/`.
- `home-claude/hooks/md2pdf-on-edit.py` — removed hardcoded
  `C:\Program Files\Python314\python.exe`. Falls back to `sys.executable`
  when `$CLAUDE_HOOK_PYTHON` isn't set.
- `home-claude/settings.example-with-hooks.json` — Python path replaced
  with `<python-exe>` placeholder; non-standard `_comment` field removed
  (instructions moved to `hooks/README.md`).
- `home-claude/cron/git-push-all.sh` — added a guard that skips a repo
  if untracked `.env*` files are present, instead of blindly
  `git add -A`'ing them into a commit that gets pushed to `origin`.
- `home-claude/cron/telegram-send.sh` — now sources `<bundle>/.env`.
  Under Task Scheduler in session 0 there's no user env, so the helper
  used to silently fail without alerting.
- All three shipped `.ps1` files (`claude-switch.ps1`, `sync-tasks.ps1`,
  `save-cred.ps1`) now have a UTF-8 BOM — matches the bundle's own
  CLAUDE.md rule.
- `home-claude/cron/admin/save-cred.ps1` — renamed local variable `$pwd`
  (shadows a PowerShell automatic variable).
- `home-claude/cron/claude-task-monitor.sh` — `printf "$VAR"` →
  `printf '%s' "$VAR"` to avoid treating user data as a format string.
- `README.md` — "~9 scheduled tasks" → "9 scheduled tasks" (the registry
  has exactly 9).
- `docs/cron-architecture.md` — launcher description updated to reflect
  that it ships inside the bundle at `bin/_run-hidden.vbs`.

### Verification
- JSON: `settings.json` and `settings.example-with-hooks.json` parse.
- YAML: `registry.yaml` parses; 9 tasks, all `script:` paths resolve to
  files that exist; `ClaudeWikiCompileKB` is disabled by default.
- Sanitization grep against the established pattern list: only safe
  mentions (`192.168.x.x` in instructional context) remain.

## 2026-05-27 — full tier (wiki + cron + claude-switch + codex)

The bundle grew from a 17-file starter pack into a two-tier project:
a minimal `~/.claude/` config plus a full Karpathy-wiki + cron + LLM
routing system. All additions sanitized of private data.

### Added
- **`scripts/claude-switch.ps1`** — env-driven backend switcher for
  Claude Code (Anthropic / DeepSeek / MiniMax / OpenCode Go / CCR).
  Reads keys from env or `<bundle-root>/.env`. Writes to
  `<project>/.claude/settings.local.json`. All hardcoded keys and the
  LAN address of the source machine's CCR proxy stripped.
- **`config/llm-providers.example.env`** — template for `.env`. Lists
  every key the bundle reads, where to obtain it, which component uses it.
- **`codex/AGENTS.md`** — universal-block mirror for Codex CLI
  (Findings, tool selection, Karpathy rules, error recovery, encoding).
  Claude-specific sections (slash, plugins, hooks, auto-memory)
  deliberately omitted.
- **`codex/AGENTS-per-project.template.md`** — 15–40 line per-project
  router template.
- **`home-claude/wiki/`** — empty Karpathy-style vault skeleton
  (`index.md`, `projects/main/`, `kb/{concepts,tools,people}/`,
  `daily/.pending/`). No content shipped — it fills from your real
  sessions via the cron pipeline.
- **`home-claude/cron/`** foundation:
  - `hooks/utils.py` — shared `llm_call()` with DeepSeek → OpenCode Go
    fallback chain, JSONL parsing, frontmatter helpers, wiki utils,
    path normalizer
  - `hooks/session-start.py`, `session-end.py`, `pre-compact.py`
  - `llm-call.py` — CLI wrapper for `utils.llm_call`
  - `telegram-send.sh` — Bot API helper (env-driven, no hardcoded token)
- **`home-claude/cron/wiki/`** — 5 compilers (`wiki-flush-sessions`,
  `wiki-compile-kb`, `wiki-compile-sessions`, `wiki-build-index`,
  `wiki-lint`). LLM-prompts generalized — no project-specific examples.
- **`home-claude/cron/` task scripts**:
  - `claude-task-monitor.sh` — alert on failed Task Scheduler jobs
  - `claude-git-push-all.sh` — auto-push project repos
  - `claude-healthcheck.sh` — morning self-check
  - `memory-update.py` — JSONL → memory MD
- **`home-claude/cron/registry.yaml`** — 9 tasks declared (Wiki x5 +
  Monitor + GitPush + Memory + Healthcheck). All UNC paths replaced
  with `<bundle-install-path>` placeholders, source-machine Windows
  username replaced with `<user>`.
- **`home-claude/cron/admin/`** — `sync.cmd` (UAC-elevated idempotent
  syncer from registry to Task Scheduler) + `save-cred.cmd` (DPAPI
  password stasher for Password-mode tasks). PowerShell counterparts.
- **`docs/wiki-method.md`** — how the Karpathy wiki pipeline works
  (4 phases: flush → compile → build-index → lint)
- **`docs/cron-architecture.md`** — Task Scheduler policies (LogonType,
  UNC pathing, script kinds, idempotency)
- **`docs/llm-routing.md`** — when to use `claude-switch` vs
  `utils.py::llm_call`, why `ANTHROPIC_AUTH_TOKEN` not `_API_KEY`,
  fallback chain rationale

### Sanitization changes vs. internal version
- All hardcoded API keys in `claude-switch.ps1` (MINIMAX, OPENCODE_GO,
  DEEPSEEK, CCR) → `os.environ.get()` with required-or-exit guard
- Hardcoded CCR LAN address from the source machine → `CCR_HOST` env var
  (defaults to `127.0.0.1:3456`)
- `telegram-send.sh` hardcoded `TELEGRAM_BOT_TOKEN` + chat_id → env-only
- `utils.py::BOSS_ROOT` → `BUNDLE_ROOT`; `_load_vault_env()` →
  `_load_dotenv()` reading `<bundle-root>/.env`
- `PROJECT_MAP` and `KNOWN_PROJECTS` in `utils.py` reset to empty —
  populate with your own slugs
- `registry.yaml`: kept only 9 generic / semi-generic tasks; private
  tasks (OpenClaw monitor, SearXNG research, personal Telegram bots,
  internal infra checks) excluded
- Hook scripts: all internal incident references (dates, file paths
  to `network/_troubles/...`) generalized
- Wiki compiler LLM prompts: project-specific examples generalized

## 2026-05-27 — initial public extract

Extracted as a standalone project from an internal bundle that had
been used to deploy Claude Code onto secondary machines.

### What shipped
- Sanitized `home-claude/CLAUDE.md` — Karpathy rules, tool selection,
  Bash sandbox limits, file-encoding BOM rules, Superpowers workflow
- Sanitized `home-claude/settings.json` — permission allow-list,
  enabled plugins, language
- `INSTALL.md` (for a human) and `AGENT-INSTRUCTIONS.md` (for Claude
  Code to self-deploy)
- `home-claude/hooks/` — `block-iptables-save-to-rules.py`,
  `md2pdf-on-edit.py`
- `home-claude/skills/` — `code-review-external/SKILL.md`,
  `personal-voice/SKILL.md` (both as templates with placeholders)
- `home-claude/commands/code-review-ext.md`
- `home-claude/settings.example-with-hooks.json`
- `LICENSE` (MIT), `.gitignore`, `.gitattributes`
- Top-level `README.md` for a public audience

### Sanitization rules established
- No hostnames, IPs, domain names, drive paths from the source machine
- Real tokens removed
- Project-specific MCP servers excluded
- Hooks pointing at the source's automation scripts excluded
- Skills' references to private corpora and internal scripts replaced
  with `<placeholder>` paths and a "Setup" section
