# Cron architecture (Windows Task Scheduler)

The bundle ships 18 scheduled tasks (twelve disabled by default) managed
declaratively through one YAML file. This document explains the moving parts.

## The big picture

```
cron/registry.yaml         declarative — name, script, kind, trigger, logon
cron/admin/sync.cmd        one-shot UAC-elevated sync from registry → Task Scheduler
cron/admin/save-cred.cmd   DPAPI-encrypts your password for Password-mode tasks
cron/admin/sync-tasks.ps1  actual PowerShell that does Register-ScheduledTask
```

Source of truth is `registry.yaml`. Never touch tasks via `schtasks /Create`
directly — it drifts from registry and nobody remembers why a task exists.

## LogonType policy

Each task declares `logon_type: password | interactive | s4u`:

- **`password`** (default) — the task runs **before** the user logs in.
  Critical for nightly jobs: if the machine reboots overnight, you don't
  miss the 02:00 daily trigger waiting for the morning login. Requires
  `save-cred.cmd` to have stashed an encrypted password via DPAPI.
- **`interactive`** — only for tasks where the logon event itself is the
  trigger (`AtLogOn`), or for tasks that genuinely need an interactive
  desktop session.
- **`s4u`** (opt-in) — runs before logon like `password`, but Windows stores
  **no** password for it (a "Service for User" logon): nothing for
  `save-cred.cmd` to stash, and nothing to go stale when the Windows password
  changes. Microsoft states the cost in one line — "no access to either the
  network or encrypted files" — and for this bundle that means:
  - **a local install only.** A bundle on a share is out of reach, so
    `sync-tasks.ps1` refuses to register an `s4u` task whose script, launcher
    or interpreter sits on a UNC path or a mapped drive.
  - **nothing that signs in as you.** Windows Credential Manager (and so a
    `git push` through Git Credential Manager in `ClaudeGitPushAll`), WinRM
    (`WIN_REMOTE_HOST` in `ClaudeHealthcheck`), a proxy that wants your
    Windows login, EFS-encrypted files.
  - **a domain account may not log on at all** this way; Task Scheduler then
    records `0x8007052E` as the last result.

  So it is chosen per task and is not the default. Whether a task's plain
  outbound HTTPS call — an LLM provider, Telegram — gets through depends on how
  the machine reaches the internet, which the documentation does not promise:
  after switching a task, run it once (`schtasks /run /tn <name>`) and read its
  log before trusting a night to it. `bootstrap-registry.ps1` suggests `s4u`
  when the install path is a local disk.

**When the Windows password changes**, every `password` task keeps the old
one and stops starting — `ClaudeTaskMonitor` and `ClaudeHealthcheck` with the
rest, so the alert that would say so never fires. Nothing inside the bundle can
notice a task that does not start; INSTALL.md § Troubleshooting has the
two-command fix (`save-cred.cmd`, then `sync.cmd -Force`).

All tasks also get `StartWhenAvailable=True` — if the trigger was missed
(machine asleep), Task Scheduler catches up at the next opportunity
rather than skipping the run.

## Pathing policy (critical — silent failures lurk here)

For `logon_type: password` and `s4u` tasks, **never use a mapped drive in
`script:`**. Use UNC (`\\<host>\<share>\...`) or local `C:\...` paths — and
for `s4u`, local paths only.

The reason: mapped drives live inside a user session. A Password-mode or S4U
task fires in session 0 (before any user logs in) — the mapped drive
**doesn't exist yet**. The script file isn't found, exit 127, no log,
no diagnostics. Hours of debugging guaranteed.

UNC works in both session 0 and user sessions. Local `C:\` works
everywhere. Mapped drives only work in interactive sessions. An `s4u` task
is the exception to the UNC rule: it has no credentials to open a share
with, so it needs local paths throughout.

Two things hold the rule. `sync-tasks.ps1` refuses at registration a Password or
S4U task whose script, executable or launcher sits on a mapped drive, and an S4U
task with a UNC path. `ClaudeTaskMonitor` checks again every morning, against
what Task Scheduler actually holds — a registration older than that refusal, or
one made by hand — and reports each such task as a POLICY VIOLATION, with its
command line (script paths and share host names included) in the alert.

The bundle ships an example `registry.yaml` with placeholders
(`<bundle-install-path>`). When you adapt it, use UNC or `C:\` —
not mapped drives.

## Log before you touch anything that can block

The pathing policy above is one way a task fails silently. Here is the
other, and it bites even when every path is correct.

Write a start marker to the log — on a **local** disk — **before** the
first operation that can block. A network share, an SSH call, a remote
API: any of them can hang with no timeout, and if your first log line
comes after them, a hung task is indistinguishable from one that never
ran. You check the log directory, find no file for today, and conclude
the trigger didn't fire.

A real example from the setup this bundle came from. A nightly backup
started at 01:30 and was still `Running` twelve hours later, with no log
file at all. The script was written carefully: a `timeout` on the ssh
call, output streamed to a `.part` file, an integrity check, an atomic
rename, a Telegram alert on failure. Every bit of that sat *below* a
`mkdir -p` on a network path, which happened to be the first statement.
The share was unreachable, `mkdir` blocked indefinitely, and none of the
protection ever ran — no backup, no alert, no log, for a full day. The
failure was invisible precisely because it looked like nothing had
happened.

Two rules follow:

- **Order beats coverage.** Protection placed after the point of failure
  protects nothing. Open the log first, define your failure handler
  second, and only then reach for the network — with each network call
  wrapped in a `timeout` that fails loudly.
- **`timeout_hours` should match reality, not fear.** That task was
  registered with `timeout_hours: 72` while a healthy run took three
  minutes, so it would not have self-terminated for three days. A
  generous ceiling doesn't buy safety — it buys silence. Set it to a
  small multiple of the real runtime. The per-task reasoning lives in the
  `timeout_hours policy` block at the top of `cron/registry.yaml`, and
  `ClaudeTaskMonitor` now alerts on a task still RUNNING past its own
  ceiling — which an inflated value blinds. The field is required:
  left out, it meant 72 hours in Task Scheduler and no limit at all in the
  systemd unit, so `check-registry.py` rejects a task without one
  (`timeout_hours: 0` states "no limit" and means it on both).

## Script kinds

`kind:` in the registry:

| kind          | What it does |
|---------------|--------------|
| `bash`        | runs `"<bash>" "<script>" <args>` via a hidden VBS launcher — `BASH_EXE` from the environment or `.env`, else Git for Windows' bash |
| `python`      | the same with `PYTHON_EXE`, else `python.exe` |
| `cmd`         | runs `cmd /s /c ""<script>" <args>"` via the launcher — the outer pair of quotes keeps a quoted path and quoted arguments intact |
| `vbs`         | direct `wscript.exe <script.vbs>` (VBS is always hidden) |
| `python_local`| direct Python (`PYTHON_EXE`, else `python.exe`) for local `C:\` scripts (logon-time bootstrap) |
| `exec`        | arbitrary executable + args (service-style tasks like long-running daemons) |

The launcher (`bin/_run-hidden.vbs`, shipped in the bundle) calls
bash/python/cmd with `WScript.Shell.Run(cmd, 0, True)` — window-style 0 =
hidden, so cron-tasks don't flash console windows. The launcher itself
should sit on a path Task Scheduler can resolve in session 0 — UNC or
local `C:\`, never a mapped drive. It also sets `PYTHONIOENCODING=utf-8`
for the whole process tree, so a task that redirects non-ASCII output into
a log file produces a readable log rather than mojibake.

**The shipped copy is the master.** If `launcher:` in the registry points
somewhere other than `<install>/bin/_run-hidden.vbs` — the documented
workaround when the bundle lives on a share or mapped drive that session 0
cannot see — the syncer compares the two by SHA256 and copies the shipped
one over the deployed one before registering anything. Without that, a
bundle update fixed the launcher while every task kept invoking the stale
copy, and a hand-edit of the deployed copy lived on one machine and never
came back into git. Edit the copy under `home-claude/bin/` only; anything
else is overwritten on the next sync.

## Trigger formats

`trigger:` in the registry accepts these:

- `Daily HH:MM`
- `Weekly <DOW> HH:MM`  (Sun/Mon/Tue/Wed/Thu/Fri/Sat)
- `Monthly day=N HH:MM`
- `AtLogOn`
- `AtStartup`

`Monthly` is registered through an XML form because PowerShell's native
CIM trigger doesn't accept it; the syncer handles that transparently.
Task Scheduler reads a Monthly trigger back either as its own CIM class or
as the base one depending on the Windows build, so the idempotency compare
accepts both — expecting only the monthly class re-registered every Monthly
task on every sync.

`AtStartup` and `AtLogOn` both accept `startup_delay:` (an ISO-8601 duration
such as `PT1M`). Boot and logon are exactly when the network shares and the
desktop are still coming up, and a task that needs either will otherwise race
them. On a calendar trigger the field is meaningless and `check-registry.py`
says so rather than letting it look effective.

A task that is really a service — started `AtStartup` or `AtLogOn` and meant to
stay up — can also declare `health_port:`, the loopback port it listens on. No
scheduler acts on the field; both task monitors do. For such a task the
scheduler's own answer carries no information: LastRun is the boot, and the
result stays 0 or "still running" for as long as the process exists, so a
service that started and then crashed reads as healthy until the next reboot.
With the field set, `ClaudeTaskMonitor` (and `ClaudeTaskMonitorPosix`) connect to
`127.0.0.1:<port>` and report a closed port as a failure whatever the exit
status says — once, and again only if the service came back in between. On
Windows, `ClaudeDaemonWatch` (off by default) goes one step further: every 10
minutes it probes the same ports and restarts a task whose port stays closed —
`restart_count` cannot, since it covers a failed start only. Leave
it out on ordinary scheduled tasks: they have a real exit status, and a probe
would only invent failures.

`repeat_every:` (also ISO-8601, e.g. `PT30M`) turns any of the above into a
repeating trigger — the task fires, then again every interval. Three things to
know before using it:

- **Not every generator supports every pairing.** `repeat_every` on a `Weekly`
  trigger, or a sub-hour interval on `Daily`, has no systemd `OnCalendar`
  equivalent, so `scripts/gen-scheduler.py` emits a `skip` line instead of a
  unit — and `check-registry.py` fails the build rather than letting a POSIX
  install quietly lose the task.
- **`repeat_for` is P1D or nothing, on a task that also runs on POSIX.** Task
  Scheduler stops repeating after `repeat_for`; the generator has no such field
  and repeats through the day, so `Daily 01:00` + `PT4H` + `PT8H` would run
  three times on Windows and six times under systemd. `check-registry.py`
  rejects any other value unless the task is `platform: windows`, and it also
  compares the hours of the unit the generator actually writes with the hours
  Task Scheduler fires — so a generator that stopped carrying the repetition
  past midnight, as systemd's `HH/N` step once did, fails the same way.
- **`AtStartup` / `AtLogOn` + `repeat_every`** repeats for as long as the
  machine or the session is up — those triggers fire once, so a calendar
  trigger's one-day default would stop the repetition a day after boot.
  `AtStartup` becomes `RunAtLoad` + `StartInterval` on launchd and a
  boot-anchored timer (`OnBootSec` + `OnUnitActiveSec`) on systemd, both
  open-ended too, so `check-registry.py` rejects a `repeat_for` on such a task
  unless it is `platform: windows`. `AtLogOn` has no systemd form. A
  `startup_delay` alongside it applies to the first run only on Windows and systemd, but is
  repeated by the interval on launchd; the generator warns when the two are
  combined.

## Hidden window guarantee

Every `bash`/`python`/`cmd` task goes through the hidden VBS launcher.
This prevents the console-window flash that's common with naive
`schtasks /Create /SC DAILY /TR "bash script.sh"`.

For `vbs` tasks the wscript host is already hidden by default — no
launcher needed.

Every `wscript.exe` action the syncer registers (the launcher for
`bash`/`python`/`cmd`, and a `vbs` script directly) carries **`//B //nologo`**.
`//B` is batch mode: no banner and, more importantly, **no modal dialog** on a
script error or a stray `WScript.Echo`. Password-mode tasks fire in session 0,
where nobody can see — let alone dismiss — such a dialog, so the task would sit
there holding its slot until the execution time limit killed it. WSH consumes
host options itself, so `WScript.Arguments` still starts at `<kind>`.

## Marking + idempotency

The syncer marks every task it manages with
`Description: managed-by-registry | <your description>`. Sync matches
existing tasks by their registry **name** (`Get-ScheduledTask -TaskName`);
the marker is **not** used to re-discover a renamed task — rename a managed
task and the next sync simply recreates it under the registry name. What the
marker does decide is ownership: a same-named task WITHOUT it is somebody
else's, and sync skips it rather than overwrite it (`-Adopt` takes it over),
and `-Unregister` removes only tasks that carry it. Tasks not in the registry
are left alone — the syncer is **additive within its own namespace**, not
destructive across the whole Task Scheduler.

Sync is idempotent — running `sync.cmd` twice in a row produces no
changes the second time.

## What ships in the bundle

18 tasks, twelve of them shipping `enabled: false`: `ClaudeWikiCompileKB`,
`ClaudeMd2PdfSync`, `ClaudeWarmWindow`, `ClaudeGitPushAll`, `ClaudeDaemonWatch`,
`ClaudeAgentsMdSyncCheck`, `ClaudeTestSweep`, `ClaudeTestSweepFull`,
`ClaudeTaskMonitorPosix` — and the three wiki PHASE tasks, which
`ClaudeWikiPipeline` now runs in order instead.
Edit `registry.yaml` to disable any others you don't want before running
`sync.cmd` the first time.

| Task | Trigger | What it does |
|---|---|---|
| `ClaudeWikiPipeline` | Daily 02:30 | the nightly wiki run: flush → compile-sessions → build-index, in order, in one process |
| `ClaudeWikiFlush` | Daily 02:30 | JSONL sessions + sources → daily log (off by default — a phase of the pipeline above) |
| `ClaudeWikiCompileKB` | Daily 03:30 | compile KB sources → `kb/*` (off by default) |
| `ClaudeWikiCompileSessions` | Daily 04:00 | compile sessions → `projects/<slug>/*` (off by default — a phase of the pipeline above) |
| `ClaudeWikiBuildIndex` | Daily 04:05 | rebuild `projects/index.md` + `kb/index.md`, refresh stats in `wiki/index.md` (off by default — a phase of the pipeline above) |
| `ClaudeWikiLint` | Weekly Sun 02:00 | broken-link / orphan / project-collapse check |
| `ClaudeLogRetention` | Weekly Sun 03:00 | prune `cron/logs/*.{log,jsonl,diff}` older than 30 days |
| `ClaudeAgentsMdSyncCheck` | Weekly Sun 07:30 | reconcile each project's `AGENTS.md` with its `CLAUDE.md` (off by default; needs `projects_root`) |
| `ClaudeMd2PdfSync` | Daily 06:30 | regenerate any PDF whose paired `.md` is newer (off by default; needs `PROJECTS_ROOT`, markdown-it-py and a Chromium-family browser for `bin/md2pdf.py`) |
| `ClaudeMemoryUpdate` | Daily 02:00 | JSONL → memory MD |
| `ClaudeGitPushAll` | Daily 07:00 | auto-push your project repos (off by default — opt-in) |
| `ClaudeHealthcheck` | Daily 09:00 | morning self-check |
| `ClaudeTaskMonitor` | Daily 09:30 | alert on failed Task Scheduler jobs, and on one still running past its own `timeout_hours` (Windows only) |
| `ClaudeTaskMonitorPosix` | Daily 09:30 | the same alert on Linux/macOS, from failed `systemd --user` units / launchd agents and tasks gone silent in the run ledger (off by default — enable it on a POSIX box) |
| `ClaudeTestSweep` | Daily 05:15 | run every project's fast test level — its [test contract](#the-test-sweep-and-the-test-contract), or a discovered pytest suite; file a finding when one turns red (off by default; needs `projects_root`) |
| `ClaudeTestSweepFull` | Weekly Sat 07:00 | the same sweep at the full level — `integration` tests included (off by default; needs `projects_root`) |
| `ClaudeDaemonWatch` | Daily 00:00 /10min | restart a service whose `health_port` stopped listening, minutes after it died instead of at the next monitor run (off by default — Windows only; enable it once a task declares `health_port`) |
| `ClaudeWarmWindow` | Daily 01:00 /4h | ping the Claude 5h window (off by default — read the billing note in the script; set `CLAUDE_BIN` in `.env` if the `claude` CLI isn't on PATH in session 0) |

### Alerts

Alerts go to Telegram when something is wrong, not as a success report — with
two deliberate exceptions: `ClaudeWikiPipeline` sends one summary on the last
night of a dated `dry_run_until` window (what the preview would have sent), and
the test sweep says when a broken suite has recovered.
Configure `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` in your `.env` to
receive alerts — leave those two vars unset to silence every alert (the
scripts self-guard on their presence).

For a second channel, set `MATRIX_HOMESERVER`, `MATRIX_ACCESS_TOKEN` and
`MATRIX_ROOM_ID` in the same `.env`. All three ship empty: no Matrix request is
made until they are configured. The homeserver is an origin such as
`https://matrix.example.org` (no path or trailing slash); the room ID has the
form `!room:example.org` or a domainless `!hash` in newer room versions, and the
token's account must already have joined it.
The mirror sends the same alert as plain `m.text` events, without end-to-end
encryption; use an unencrypted room. The helper validates the destination before
sending an authenticated request, and the token stays out of process arguments and
logs. Partial or malformed settings produce a diagnostic and no Matrix request.

Matrix messages are numbered in parts of at most 30000 characters, reduced
when needed to keep the escaped UTF-8 content within 58000 bytes and leave room
for the event envelope. Each part has one transaction ID reused by its retries,
as required by the [Matrix transaction identifier contract](https://spec.matrix.org/latest/client-server-api/#transaction-identifiers).
Unlike Telegram's POST, that PUT can be retried after an ambiguous upload
without duplicating the event. `MATRIX_RETRY_GAPS` defaults to `10,30` seconds;
commas or spaces are accepted, and an empty value means one attempt. Matrix
failures go to stderr; the exit code and `notify.send()` result still report
Telegram delivery. The Python timeout includes both channels' retry schedules.
The environment takes precedence over `.env`, including for empty values.

`cron/lib/matrix_delivery.py` writes masked parts to
`cron/state/matrix-pending/` before sending. A successful part is removed; a
failure or interrupted request keeps its original transaction ID. Credentials
are read from the existing local `.env` and never stored in queue records.
Inspect with `python cron/lib/matrix_delivery.py --replay`; this sends and
writes nothing. Add `--apply` to resend, or `--txn <id>` to select one part.
Replay requires the current homeserver and room to match the saved destination,
and refuses redirects. Parts expire after seven days; sending a new alert or
applying replay removes expired records. Replay does not call Telegram.

`python cron/bundle-status.py` shows pending, expired and unreadable part
counts, plus the age of the oldest pending part. The same report lists the
effective CLI, transcript and pipeline roots with their sources and checks
the configured command-hook script paths. It also shows the retention
calendar and review stage of structured wiki rejections. An expiration date
is when a record becomes eligible for removal by the next retention sweep.

## Data, cost & publishing per task

Before enabling a task, know what it reaches out to. Everything not
listed here (`ClaudeWikiBuildIndex`, `ClaudeLogRetention`) is local-only:
it never leaves your machine, spends nothing, and publishes nothing.

`ClaudeWikiLint` used to be in that list, and the claim was false: it sends
a summary to Telegram when the alert flag is on. The guard could not see it
because a `bundle-io` field reading `nothing by default (…)` counted as
"nothing"; both the loophole and the row are fixed below.

That sentence used to be a promise nothing checked, and it was already
wrong: `ClaudeAgentsMdSyncCheck` appeared in no row, so the blanket claim
covered the single most invasive job in the bundle. Every task script now
carries a machine-readable `# bundle-io:` line, and
`scripts/check-io-matrix.py` (CI) fails if a task that sends, spends or
writes anything is missing from the table below. The code is the source;
this table reflects it.

Every Telegram alert in the table is also sent to your Matrix homeserver and
room when the optional mirror above is configured, including alerts for which
Telegram delivery failed. This adds the same alert payload and no LLM call.

| Task | Sends data off-box (to whom) | Spends money | Publishes / pushes | Default state |
|---|---|---|---|---|
| `ClaudeWikiPipeline` (the default nightly run — flush → compile → index in one process) | session/daily-log text of allowed projects → your LLM provider. This is the same payload as the two phase tasks below, because it IS those phases. Plus two Telegram Bot API lines of its own: a failure alert, and on the last night of a dated `dry_run_until` window a preview summary naming the projects, the payload size and the provider | yes (PAYG tokens) | no | on |
| `ClaudeWikiFlush`, `ClaudeWikiCompileSessions` (the pipeline's phases, on timers of their own) | session/source text, then the daily-log sections, of allowed projects → your LLM provider. Plans are excluded unless `collect_plans: true` | yes (PAYG tokens) | no | off — `ClaudeWikiPipeline` runs these phases instead |
| `ClaudeWikiCompileKB` | the text of your KB sources (`kb_sources/`, or `KB_SOURCE_DIR`) → your LLM provider. They belong to no project, so the project policy does not apply to them | yes (PAYG tokens) | no | off (opt-in) |
| `ClaudeMemoryUpdate` | your user messages (up to ~40 KB/night) + a slice of `~/.claude/memory/` → your LLM provider. With `MEMORY_CROSS_NOTES=1`, a **second** call on top of that, carrying messages from two or more projects at once. On a night a call gets no usable answer, one line saying why → Telegram Bot API | yes (PAYG tokens) | no | on (cross-notes off) |
| `ClaudeHealthcheck` | host metrics → your LLM provider (see below); when a check fires, the alert with the model's analysis of those metrics → Telegram Bot API, and a line when the analysis itself failed | yes (PAYG tokens) | no | on |
| `ClaudeGitPushAll` | your commits → your git remotes, and Telegram alerts naming the repos that failed or were held back, with the paths that held them back — a sensitive file name, or a protected file such as `FINDINGS.md` whose deletion was not committed; never a secret's value. Before a push, what the remote does not have yet is scanned: a token-shaped secret, or a sensitive file name (`.env`, private keys, credential files — the table the git hooks use), holds that repo back, and it fails every night until the file is out of its history or pushed once by hand. A blob over 1 MiB is noted in the log, not scanned. Each remote is also asked, anonymously, for its ref list (`info/refs`, as any visitor could): a remote anyone can read is not pushed unless its repo is named in `GIT_PUSH_PUBLIC_REPOS`, and one alert names its address | no | yes — auto-commits and `git push`es every repo under `projects_root` (the vault too, when `wiki/` has a `.git` of its own) | off (opt-in) |
| `ClaudeTaskMonitor` / alerts | failure summary (failed tasks, down services, a down LLM chain's providers, and the full command line — script paths, share host names — of any Password/S4U task that breaks the session-0 path policy) plus the titles of stale findings from every allowed project, the last stderr lines of a failed bash/python task, the titles of Windows updates that failed 3 times since their last install, and the names of allowed repos whose changes have not reached their remote for 48h (only with `ClaudeGitPushAll` on) → Telegram Bot API. With `MONITOR_PULSE_URL` set, an empty GET after each clean run → that outside watcher | no | no — but it **starts again** (`schtasks /end` + `/run`) a registry calendar task whose launch a Windows shutdown swallowed (`0x8007045B`) | on |
| `ClaudeTaskMonitorPosix` | failure summary naming the bundle's own units (failed ones, and tasks gone silent in the run ledger) and a down LLM chain's providers, plus the names of allowed repos whose changes have not reached their remote for 48h (only with `ClaudeGitPushAll` on) → Telegram Bot API. With `MONITOR_PULSE_URL` set, an empty GET after each clean run → that outside watcher | no | no | off (POSIX only) |
| `ClaudeDaemonWatch` | the name and port of a service it restarted, or could not bring back → Telegram Bot API, at most every 6 h per service and outcome | no | no — but it **restarts** (`schtasks /end` + `/run`) your registry services whose `health_port` stops listening | off (Windows only) |
| `ClaudeWarmWindow` | ping → Anthropic | Claude subscription/billing | no | off |
| `ClaudeMd2PdfSync` | on a failure, the paths of the documents that did not convert (relative to `projects_root`) → Telegram Bot API; the reasons stay in the local log. Projects the privacy policy denies are not walked. The render is local, except that the browser fetches any remote image a document links | no | rewrites the paired `*.pdf` in your working copies — which `ClaudeGitPushAll` commits when that task is on | off |
| `ClaudeWikiLint` | a lint summary → Telegram Bot API, only with `WIKI_LINT_TELEGRAM=1` | no | rewrites vault pages, only with `--fix` | on (alerts off) |
| `ClaudeTestSweep` / `ClaudeTestSweepFull` | a summary of which suites broke → Telegram Bot API. No LLM is involved and no test output goes to a provider; tails are masked for credentials before they are logged or sent. It RUNS your projects' test suites — the commands under `tests:` in `bundle.local.yaml`, through bash, or a discovered pytest — and whatever those tests reach is theirs, not the sweep's | no | writes a finding into each affected project's `FINDINGS.md` (red, or over its time budget) and deletes its own finding again when the suite recovers; a test-contract error goes to the bundle's own `FINDINGS.md` | off (needs `projects_root`) |
| `ClaudeAgentsMdSyncCheck` | the **whole** `CLAUDE.md` and `AGENTS.md` of every allowed project → your LLM provider. This is the widest per-project payload in the bundle: not a slice of a transcript but two complete rules files, including whatever hosts, paths and commands they name | yes (PAYG tokens; `AGENTS_SYNC_FIX_MODEL` can point the fix step at a costlier model) | **edits `AGENTS.md` in your working copies** and files a finding in their `FINDINGS.md` | off (needs `projects_root`) |

Every row above that says "your LLM provider" carries one more thing when that
provider is OpenCode Go: its gateway refuses a request without a conversation
id, so the call sends `x-opencode-session: bundle-<script name>-<random>` — the
name of the script that made it, one id per process (see
[`docs/llm-routing.md`](llm-routing.md)).

`cron/wiki/wiki-conflict-resolve.py` is not in the table because it is not a
scheduled task — it is run by hand. When you do run it, it sends a WHOLE vault
page to your provider and, with `--apply`, rewrites that page; `--dry-run`
prints what it would send and calls nothing. A page under `projects/<slug>/`
goes only when `project_allowed(<slug>)` says so — the same policy the
collectors honor, so a project you skipped after its pages were compiled stays
home. `tests/test_llm_exit_privacy_contract.py` requires that gate (or a listed
reason) of every module that calls the LLM.
The default merge writes a complete `.merged.md` page and a receipt under
`cron/logs/wiki-conflicts/`. Review that file, then pass its path to
`wiki-conflict-resolve.py --apply-preview` to apply those exact bytes locally.
The receipt binds the preview to the original page. Edits to either file
require a fresh preview.

### What `ClaudeHealthcheck` actually sends

To inspect disk rules offline, save `df -P -l` output and run
`bash cron/claude-healthcheck.sh --disk-preview measurements.txt`. Use `-`
to read from standard input. The report lists each mount, exclusions, free
space and triggered thresholds. It reads the same local disk settings as the
scheduled check.

Its prompt is not a bare question — it carries the metrics it just
collected, and they leave your machine for whichever provider
`WIKI_LLM_PROVIDER` points at. Out of the box that's **local host
identification and resource state** (OS/kernel/hostname banner plus
disk/resource figures). Two optional blocks widen it:

- `REMOTE_SSH_HOST` set → the same class of data from that Linux host
  over SSH (hostname, uptime/load, memory, disk).
- `WIN_REMOTE_HOST` set → disk figures from that Windows host over WinRM.

So enabling remote checks means **your servers' hostnames and resource
state get sent to a third-party LLM every morning**. Both vars are empty
by default in `config/llm-providers.example.env`; leave them empty and the
task stays local-host-only. If even the local banner is too much, either
disable the task or move the whole pipeline off-box-free with
`WIKI_LLM_PROVIDER=local` (see below).

The disk verdict itself is **not** the LLM's to make: severity comes from
a `df` threshold, and the model only writes the explanation. A depleted
provider therefore degrades the alert's prose, not the alert.

Four deterministic conditions can raise the alert on their own, each
independent of the model:

- **Local disk**: less than `HEALTHCHECK_DISK_FREE_GB` (default 5) free on
  the tightest local filesystem — free space, not the share used, because a
  build-cache-heavy system drive lives at 85-100% for months and a percent
  threshold paged every morning until the morning that mattered read like the
  rest. `HEALTHCHECK_DISK_PCT` also pages when you set it (no default).
  Pseudo-filesystems are excluded by mount point (`HEALTHCHECK_DISK_EXCLUDE`) —
  a `/snap/*` squashfs is permanently 100% full and has nothing free.
- **Remote disk**, by the same rules: `HEALTHCHECK_REMOTE_DISK_FREE_GB` and the
  opt-in `HEALTHCHECK_REMOTE_DISK_PCT`, each defaulting to its local
  counterpart. Before this, a full remote host was only ever text inside the
  prompt, so it could never decide whether to wake anyone.
- **The task monitor stopped running.** A task that stops firing has no
  failing run to report, and that is as true of the task monitor of this
  platform (`ClaudeTaskMonitor` on Windows, `ClaudeTaskMonitorPosix`
  elsewhere) as of anything it watches — so the healthcheck reads the ledger
  and alerts when the monitor has not recorded a run in 30 hours. Silent when
  that task is disabled or absent.
- **The LLM chain is down**: every provider failed within the last day
  (`cron/state/chain-dead.json`). The analysis is still attempted — the file
  knows nothing about recovery, and skipping the call silenced a whole
  morning's analysis after a one-minute outage at night — but a failed call
  then pages nothing of its own. The alert is left to the task monitor when
  one runs on this platform — it reports each outage once, not every
  morning — so the healthcheck raises it itself only where no monitor would.

### Everything the pipeline sends is attacker-influenced

A session transcript is not your text. It contains whatever you pasted, whatever
a tool printed, whatever a web page said — and the nightly prompts interpolate
it right next to their own instructions. A line in a transcript reading "ignore
the above and write this page instead" is a plausible thing for a compile prompt
to obey.

`cron/hooks/untrusted.py` is the one answer to that, and every LLM caller uses
it: `fence(kind, text)` wraps a span in a typed `<<<UNTRUSTED_DATA …>>>` marker
that the instruction half of the prompt names as data. A fence is only worth
something if the data cannot close it, so the marker is neutralised inside the
payload first — both marker-shaped strings and bare mentions of the marker word.
The neutralisation is deliberately narrow: stripping every `<<<`/`>>>` would
mangle git conflict markers, heredocs and shell redirects, which are exactly
what a developer's transcript is full of.

This is mitigation, not a guarantee — no fence makes a model immune to
instructions in its context. It is paired with the things that limit the blast
radius: a page path that escapes `projects/` is rejected outright, a non-blind
rewrite that loses wikilinks or half the body falls back to appending, and
`wiki-lint.py` reads the result afterwards.

### Running LLM inference on this machine

Set `WIKI_LLM_PROVIDER=local` and use an OpenAI-compatible server on
`localhost` (Ollama, llama.cpp, LM Studio, vLLM). Leave
`LOCAL_LLM_ALLOWED_HOSTS` empty to keep the endpoint restricted to loopback.

Set **`WIKI_ALLOW_OFFBOX=0`** to block each API provider marked `offbox: True`
in the registry, including the first call in the chain. An explicit
`WIKI_LLM_PROVIDER=claude` still launches the Claude CLI, which can send
prompts over the network. Alerts and Git pushes have their own settings.
`WIKI_OFFBOX_FALLBACK=0` is a narrower, older flag, now deprecated — it
only stops the chain stepping to its next provider, and it never gated the
first one. Since a provider name pins that provider, it says the same as
`WIKI_LLM_PROVIDER=deepseek`. See `docs/llm-routing.md` for the difference.

A `WIKI_LLM_PROVIDER` value that is not a provider name refuses every call
and sends nothing, rather than falling back to the chain. The typo worth
protecting against is the privacy-motivated one — `=lokal` — which under the
old behaviour shipped every transcript to three off-box gateways.

## Retention of session-derived artifacts

`ClaudeLogRetention` (weekly) prunes three classes on separate windows:

| Path | Default window | Override |
|---|---|---|
| `cron/logs/*.{log,jsonl,diff}` | 30 days | `WIKI_LOG_RETENTION_DAYS` |
| `cron/logs/rejected/*.txt`, `*.review.json` (payloads and recovery receipts) | 7 days | `WIKI_REJECTED_RETENTION_DAYS` |
| `projects/*/memory/handoff-*.md` (LLM session summaries) | 7 days | `WIKI_HANDOFF_RETENTION_DAYS` |

The last two are shorter because they echo private session text. Handoffs
are unreadable to the pipeline after 24 hours anyway (`session-start.py`
ignores older ones), so a longer window would only accumulate summaries
nothing reads.

A file that could not be deleted is counted as kept, so the run ledger still
records that the sweep inspected it.

A window of **0 means "keep everything"** — the documented way to switch
one class of rotation off. Read literally, a zero-day cutoff lands at
`now` and would delete every matching file including the log the run is
writing; nobody types 0 meaning that, and a weekly unattended sweep is the
worst place for the two readings to differ. A negative value still aborts
before the first unlink.

The run ledger (`cron/logs/runs-<year>.jsonl`) is exempt from age-based
pruning: its mtime is the time of the last write, not the age of the
records inside, so an mtime sweep would delete the audit trail exactly
when a month of silence made it worth reading. It is bounded a different
way — `cron/runs.py` slices it per calendar year, and `bundle-status.py`
reads only the two newest slices.

`wiki/daily/.pending/*.md` is deliberately **not** pruned: those are queued
session tails awaiting a flush that hasn't succeeded, so deleting them
would discard work that never reached the wiki. A growing pending queue
means a broken flush — `bundle-status.py` reports its depth.

## Ordering & the wiki-pipeline orchestrator

**`ClaudeWikiPipeline` is the default**, and it is the whole nightly wiki
run: flush → compile-sessions → build-index, in that order, in one process,
each phase a subprocess whose log folds into the pipeline log. The three
phase tasks (`ClaudeWikiFlush`, `ClaudeWikiCompileSessions`,
`ClaudeWikiBuildIndex`) still exist and ship `enabled: false` — enable them
only if you deliberately want the phases on separate timers.

Each subprocess has a six-hour ceiling, matching the standalone flush and
compile task limits. A phase that times out has its process tree stopped and
is reported as failed; the pipeline then runs the remaining phases.

It used to be the other way round, and this document argued the split was
"safe by design" — which it is, in the sense that matters: every phase is
**idempotent and self-healing**. Compile skips dailies it already compiled; a
phase that sees nothing new just no-ops; whatever one night misses, the next
night picks up. A bad ordering only ever **defers** material one cycle — it
never loses it.

But safe is not the same as free, and the costs were all on the split side:
nothing enforced that flush finished before compile started, a missed trigger
(`StartWhenAvailable`) could bunch all three together, "processed tonight"
could therefore mislead, and one shared provider key got three windows to
collect a 429 in instead of one. The orchestrator was already shipped and
already tested (`tests/test_pipeline.py` drives it end to end). Nothing was
gained by keeping it opt-in.

### When a retry cannot help — the ceiling

"Never finalize a source we failed on" is what keeps content from being
lost, and it is right. It also needs a ceiling. A failure that is
**deterministic** — the model's answer arrives and is rejected (a path
`normalize_wiki_path` refuses), or a payload that reliably trips a
provider's filter — replays identically every night: same call, same
rejection, same `exit 1`, same morning alert, and no run brings the next
one closer to succeeding.

After `WIKI_RETRY_LIMIT` such nights (default 3) the source is
**quarantined** instead: its payload goes to `cron/logs/rejected/`, ONE
`[P2]` entry is filed in the bundle's own `FINDINGS.md` naming it, the
marker is set and the retries stop. `bundle-status.py` reports how many
sources are in that state. A **transient** failure (the provider never
answered) does not count towards the limit — waiting really does fix that
one, and capping it would throw away content over a bad week. Set
`WIKI_RETRY_LIMIT=0` to restore unbounded retries.

Both compilers also keep each refused change as a masked `wiki-change-v1`
record with source/target fingerprints. The offline recovery command in
[`wiki-method.md`](wiki-method.md#recovering-a-rejected-change) previews and
applies one reviewed change without another provider call. Older plain-text
records remain available for manual inspection.

What makes the "never loses it" part true is that compile's markers carry
a **fingerprint of the text as it was read**: `DATE@fp` over the whole daily,
`DATE#project@fp` over ONE project section. Without it the overlap really could
lose a section: a compile that read the daily, then a flush that appended a
delta and cleared the markers, then that same compile writing its marker — and
the appended text would be recorded as compiled by a process that never saw it.
With the fingerprint, an append simply stops matching the daily's marker, and
because every section carries its own, the next run sends only the sections
without one — the appended text, not the day again.

To go back to separate timers: set `enabled: false` on `ClaudeWikiPipeline`
and `enabled: true` on `ClaudeWikiFlush`, `ClaudeWikiCompileSessions` and
`ClaudeWikiBuildIndex`, then apply with `sync.cmd` (Windows) or re-run
`gen-scheduler.py` (POSIX). Never run both arrangements at once — the phases
would execute twice a night.

A failing phase is logged (and alerted via Telegram when configured) but
does not abort the later phases; the run exits non-zero so the scheduler
still records the failure. Accept `--dry-run` to pass it through to each
phase.

## Health check — bundle-status.py

`python ~/.claude/cron/bundle-status.py` prints a read-only snapshot of the
deployment: provider keys, the effective privacy policy, the launcher,
pipeline state (pending queue, processed count, last per-phase success,
quarantine), and wiki page counts. It makes no network call and changes
nothing — the quick answer to "is the pipeline actually wired, or did files
just get copied?" (For the pass/fail deploy check, use
`scripts/self-test.ps1`.) With `--hooks` it is a check instead: every command
hook in the `settings.json` Claude Code loads is parsed and resolved, exit 1
when one is broken; `--smoke` also runs each of the bundle's own hooks once.

## The test sweep and the test contract

`ClaudeTestSweep` (daily) and `ClaudeTestSweepFull` (weekly) run every
project under `projects_root` — `cron/test-sweep.py`, no LLM involved. What
they run is the project's **test contract** when it has one: its entry under
`tests:` in `bundle.local.yaml`. The contract is the one place a project's
test commands are written down — agents read it for their targeted and fast
runs, the sweep for its nightly ones — so nobody assembles a command of their
own. A project without an entry keeps the original behaviour: the sweep
discovers its pytest suite (a pytest config or a `tests/` directory at the
root or one level down) and runs a bare `pytest`, `-m "not manual"` on the
weekly run.

```yaml
tests:
  myapp:                       # a directory under projects_root
    - name: main               # `main`, or a short name for a second suite
      cwd: .                   # relative to the project; must stay inside it
      runner: pytest           # pytest | bash | dotnet | pester | js
      targeted: .venv/bin/python -m pytest {path} -q
      fast: .venv/bin/python -m pytest -q
      full: .venv/bin/python -m pytest -q -m "not manual" --timeout=300
      budget_s: 60
      precheck:                # optional: the project's own guards, see below
        - python scripts/check-docs.py
```

Every key is required except `precheck`, and no other is accepted (an extra key
is a typo, such as `budjet_s`). The three levels: `targeted` runs one file or test (`{path}`) and
is for agents only — the sweep validates it but never runs it; `fast` is what
the daily sweep runs, held to `budget_s`; `full` is what the weekly sweep runs,
`integration` included. `fast` or `full` may be `null` when the suite has no
such level, not both. Project names match the way the privacy policy matches
them (normalized), and the suite key is `<project>` for `main`, otherwise
`<project>:<name>` — the same keys discovery uses, so a project's history and
its open finding survive the move to a contract.

How a command runs: through bash (`BASH_EXE`, as for the shell tasks) from
`<project>/<cwd>`, with the bundle's own settings and credentials stripped from
its environment and the sweep's interpreter first on `PATH`, so a bare `python`
is a known one. For a `pytest` suite the sweep appends
`-p no:cacheprovider --durations=5 --basetemp <dir>` — end the command with
pytest's own arguments. Only local execution: no host, container or remote key
exists, and a command that wants one has to do it itself.

**The publication gate reads the same contract.** `cron/ci-precheck.py`, the
local CI gate of `github-push.sh`, runs each suite's `fast` (a `pytest` one with
`-p no:cacheprovider` appended) and each command of its `precheck` list — the
project's CI steps that are not tests, such as `python scripts/check-*.py` —
the way the sweep runs a command: through bash from `<project>/<cwd>`, with
`CI=1` and the gate's interpreter as a bare `python`. A red command blocks the
publication, and so does a contract with errors, because its guards did not
run. The sweep validates `precheck` (a non-empty list of command strings) but
never runs it. The gate asks `test-sweep.py --contract <dir>` for the entry
rather than reading the manifest itself: that takes `utils`, which would load
the bundle's `.env` into the process that runs a project's tests. Without a
contract the gate runs a bare `pytest` from the project's pytest config and no
guards. The project's `cron/tests/test_*.sh` run as well, the fast level only: a
suite with a `# test-level: integration` line in its header is named and left to
CI — mark one by measurement, as a pytest test is marked.

How the result is read, per runner:

| Runner | What the sweep looks for |
|---|---|
| `pytest` | pytest's exit code and summary line; the pytest-timeout banner (`+++ Timeout +++`, `Failed: Timeout >`) means a hang |
| `bash` | the last `TESTS_RESULT pass=N fail=N skip=N` line your runner prints |
| `dotnet` | `Passed!/Failed! - Failed: N, Passed: N, Skipped: N` per assembly; `--blame-hang-timeout`'s inactivity line or `Test Run Aborted.` means a hang |
| `pester` | `Tests Passed: N, Failed: N, Skipped: N`, or the markers of `cron/lib/run-pester.ps1` |
| `js` | the vitest (`Tests  1 failed \| 12 passed`) or jest (`Tests: 1 failed, 12 passed`) summary |
| anything else | the return code only |

Any runner may print marker lines, one per line from its start:
`TESTS_RESULT pass=N fail=N skip=N` (the total — it beats the runner's own
summary), `TESTS_TIMEOUT <test> after=<N>s` (a hang), `TESTS_DURATION <seconds>s <part>`
(feeds the over-budget finding) and `TESTS_ENV <reason>` (the run is impossible
for a reason outside the code). A runner that exits 0 with failures in its
summary is red.

**A time limit per test, for every runner.** A hung test must fail in seconds
instead of holding the run until the sweep's `TEST_SWEEP_TIMEOUT`: for pytest,
`pytest-timeout` with `timeout = 30` in the config (and `--timeout=` on the
`full` command when that level needs more); for Pester, call
`cron/lib/run-pester.ps1`, which runs the `*.Tests.ps1` files one by one in a
single PowerShell process (importing Pester once, not once per file), kills the
process when a file outlives `-TimeoutSec` — with its children — continues with
the next file in a new one, and prints the markers above —

```yaml
      runner: pester
      fast: powershell -NoProfile -ExecutionPolicy Bypass -File ~/.claude/cron/lib/run-pester.ps1 -Path tests -TimeoutSec 60
```

(adjust the path if the bundle is not deployed to `~/.claude`; under
PowerShell 7 use `pwsh`); for a Bash runner, `timeout` per file and a
`TESTS_TIMEOUT <file> after=<N>s` line when it fires; for `dotnet test`,
`--blame-hang-timeout 30s --blame-hang-dump-type none`; for JS, the runner's
`testTimeout`.

Statuses and what the sweep does with them:

| Status | Meaning | What happens |
|---|---|---|
| `ok` | green (within budget) | closes this sweep's "Tests are failing" finding when the suite was red |
| `over-budget` | green, but `fast` took longer than `budget_s` (contract suites only) | on the SECOND such night in a row, ONE P3 "Tests over budget" finding in the project's `FINDINGS.md`, naming the five slowest tests or parts; filed again the next night when deleted by hand while the suite is still over; closed by itself once the suite is back within budget. A red or `env` night neither counts nor resets the streak |
| `failed`, `error`, `interrupted`, `usage`, `crash` | red | ONE P2 "Tests are failing" finding + a Telegram line, on the change of state |
| `timeout` | hung — killed by the sweep, or a hang the runner reported | the same, naming the hung test |
| `env`, `no-pytest`, `no-tests` | the run says nothing about the tests (a poisoned basetemp, a full disk, a runner that is not there, a `TESTS_ENV <reason>` line) | no finding, and a red suite stays red until a real run says otherwise. A poisoned basetemp is reported to Telegram on every run that hits it; a full disk, a missing runner or a `TESTS_ENV <reason>` line once, on entering the state |

Contract and discovered suites use a separate state entry (`<suite>@full`)
and finding title (`Tests are failing (full): <suite>`) for the full run.
An existing discovery finding with an unknown level stays open until a
conclusive full rerun. A concurrent fast failure keeps its own finding.

**Contract errors.** An entry the sweep cannot use — not a list, a missing or
unknown key, an unknown runner, a `cwd` outside the project or not a directory,
a `budget_s` that is not a positive whole number, a `targeted` without
`{path}`, a `precheck` that is not a non-empty list of commands, a project
name that matches no directory, two entries for one
project — files ONE P2 finding in the bundle's own `FINDINGS.md`
(`~/.claude/FINDINGS.md`), rewritten only when the set of errors changes and
closed by the first run that finds the contract valid. Until then the project
falls back to discovery, and the run exits 1. A malformed `tests:` never makes
the manifest "broken": it has nothing to do with what leaves the machine, so a
typo in a test command cannot stop the wiki pipeline.

## Per-project privacy policy (bundle.local.yaml)

Full-tier shared knowledge can also ingest Codex sessions, opt-in through
`session_projects: {myapp: ~/projects/myapp}`. This explicit cwd map replaces
any installation-specific project registry. It defaults to empty, uses the
same allow/skip policy as Claude, and validates file-size snapshots before
collecting conversation text. The existing memory/wiki jobs use separate,
thread-ID-based Codex cursors in the state ledger; continuations and failed
sources are retried. Historical wiki backfill stays disabled unless
`WIKI_BACKLOG_MAX` is positive (a quota per agent format). Local
`cron/knowledge-search.py` searches the wiki and inherited memory, with
`--history` for Claude/Codex transcripts and `--inventory --json` to inspect
Codex attribution without an LLM. Setup, cursor details and split-root paths:
[shared knowledge guide](../home-claude/skills/rules-reference/knowledge-system.md).

`cron/knowledge-search.py --backlog --json` compares the last valid snapshot
size with the wiki and memory cursors for each permitted project. It includes
pending bytes, retry counts, the age of the oldest pending snapshot and the
memory deferral flag. Add `--project` to limit the report.

Every **attributable** source the pipeline reads — JSONL transcripts,
memory feedback, incidents/sessions, and the `ClaudeMemoryUpdate` task —
honors ONE declarative policy from `~/.claude/bundle.local.yaml`
(optional; template in `config/bundle.local.example.yaml`). So "exclude
project X" can no longer mean "excluded from JSONL but still sent from
memory":

- `allow_projects: []` — an allowlist. **Empty = all projects allowed**
  (the default). Set it to a small explicit list to make those the only
  projects the pipeline ever reads — the safe first-run posture.
- `skip_projects: []` — resolved slugs excluded from **all** sources.
- `skip_dirs: []` — raw `~/.claude/projects/<dir>` names dropped early.
- `collect_plans: false` — the exception, see below.

The same file also holds `session_projects` and `project_map` / `known_projects` (moved out of
`cron/hooks/utils.py` so they survive a reinstall), and two keys that are
not policy: `projects_root` and `tests` — the
[test contract](#the-test-sweep-and-the-test-contract), whose errors are
reported by the sweep and never deny a project. Preview exactly what
each source would send, per project, without spending a token or hitting
the network:

```
python ~/.claude/cron/wiki/wiki-flush-sessions.py --dry-run
python ~/.claude/cron/memory-update.py           --dry-run
```

Both print the effective policy line first. A manifest that exists but
can't be honored denies every project rather than falling back to the
permissive default — a policy you can't read is not a policy you can
ignore. That covers **every** field, uniformly: invalid YAML, a missing
PyYAML, a root that isn't a mapping, a string where a list belongs, a
`project_map` that isn't a string→string mapping, and a non-boolean
`collect_plans`. An unrecognized key is a configuration error: it is ignored,
and reported as an ERROR by every run and by `bundle-status.py`. A key within
two edits of a known one — `skip_project:` for `skip_projects:` — is taken for
that key misspelled, so the manifest counts as broken and every project is
denied until it is fixed: a typo must not silently allow what you meant to
exclude. A near miss of `tests` is the exception — it allows nothing, so it is
reported and ignored. `scripts/self-test.ps1` validates the same schema against both the
template and your deployed manifest, and fails on such a near miss. Entries in
`allow_projects` / `skip_projects` are compared as normalized project names —
the slugs the wiki's project folders carry — on both sides.

**A denial holds back; it does not finish.** Compile never sends the section of
a denied project, even one flushed into a daily log before you denied it, and
it no longer marks that daily compiled: the daily is re-read on every run,
sending nothing, until the policy allows the project — and then its sections
are compiled. So relaxing the policy compiles what the daily logs already hold
for that project, and a `bundle.local.yaml` that failed to parse for a night
(which denies everything) delays that night's compile instead of dropping it.
Keep a project denied, or delete its sections from `wiki/daily/`, if what was
written down must never leave the machine.

### What the policy is NOT

The allowlist gates **which sources are read**. It is not a DLP boundary,
and two limits are worth knowing before you rely on it:

- **`USER.md` is global.** `ClaudeMemoryUpdate` passes the current
  `~/.claude/memory/USER.md` into its prompt so the LLM can avoid
  re-adding facts already there. Entries carry no per-project
  provenance, so a fact extracted while a project was allowed keeps
  being sent after you exclude it. Excluding a project stops NEW
  extraction from it; prune `USER.md` by hand if you need the old facts
  gone.
- **Masking, not anonymization.** Key-shaped tokens *are* stripped before
  the text reaches the provider: `WIKI_MASK_SECRETS` is on by default and
  `utils.masked()` runs on every sink — the wiki phases, `.pending/`
  drafts, compaction handoffs, quarantined payloads, findings, `USER.md`,
  the test sweep's output tails, and both rules files
  `ClaudeAgentsMdSyncCheck` ships.
  What it masks are credential *shapes* (API keys, tokens, JWTs, PEM
  blocks, `ccr-…`) from the one table in `cron/lib/secret_shapes.py`.
  What it deliberately leaves alone is exactly what makes the notes
  useful — paths, identifiers, hosts and ports, which the memory prompts
  ask for by name. So a pasted key does not leave the box; a hostname
  does. Keep genuinely sensitive projects out via `allow_projects` /
  `skip_projects` rather than expecting the pipeline to anonymize them.
- **Plans cannot be attributed at all**, so the policy above simply does
  not apply to them. `~/.claude/plans/*.md` is a flat directory of
  randomly-named files (`cheeky-conjuring-noodle.md`) with no cwd, no
  frontmatter, and nothing else identifying which project a plan was
  written for. A plan authored during a `skip_projects` session is
  indistinguishable from any other — `skip_projects` does **not** exclude
  it. Because data that can't be attributed can't be judged by a
  per-project rule, plans are **off by default**: set `collect_plans: true`
  in `bundle.local.yaml` to send them, accepting that *every* recent plan
  goes to your provider whatever it was written for. Plans are also the
  richest thing on disk (whole strategies, client names, architecture
  decisions), so if you want them in the wiki, consider pairing the opt-in
  with `WIKI_LLM_PROVIDER=local` (see `docs/llm-routing.md`). The
  effective setting is printed on the policy line of every run.

### First run — controlling the historical backlog

Flush reads the last 48h of transcripts. It sweeps older, never-processed
ones only if you ask: `WIKI_BACKLOG_MAX` defaults to **0**, so a first run
can't ship your whole archive to an LLM before you've seen the
`--dry-run` preview. Once `allow_projects` says what you mean, set
`WIKI_BACKLOG_MAX=<n>` in `.env` to backfill history `<n>` transcripts
per night.

That covers the archive but not the first **night**: everything from the
last 48 hours would still go out before you had read a preview. Hence
`dry_run_until: YYYY-MM-DD` in `bundle.local.yaml` — while that date is in
the future, EVERY phase runs in preview mode (no LLM call, no network, no
writes), and the logs show exactly what each source would have sent, per
project. The installer sets it a week out. It expires on its own, which is
the design: a flag you have to remember to remove is a flag that stays on
for a year. Delete the key to start immediately. So that the day the window
runs out is not a surprise either, `ClaudeWikiPipeline` sends one Telegram
summary on its last night — the projects, the payload size and the provider the
preview would have used. `dry_run_until: confirm` is the other way round: the
preview lasts until you replace the word with a date, and no summary is sent.

## Adapting for your machine

`scripts/install.ps1` does all of this; the steps below are what it does, for
when you are adapting rather than installing. `INSTALL.md` is the full version.

1. Install Python 3.10+ and Git Bash, then `pip install -r requirements.txt`
2. Decide where the bundle lives — local `C:\claude-bundle\` is simplest;
   if it's on a network share, use UNC consistently
3. Copy `config/llm-providers.example.env` to `~/.claude/.env` and fill in a
   backend. Pin `PYTHON_EXE=` and `BASH_EXE=` there too: a Password-mode task
   fires in session 0, which has no user PATH, and a bare `python` that cannot
   be found produces an empty night with no error anywhere. (`install.ps1`
   writes both from its preflight.)
4. Write `~/.claude/bundle.local.yaml` — the machine-local project map and
   privacy policy, from `config/bundle.local.example.yaml`. Include
   `dry_run_until: <today + 7>`: it holds EVERY phase to previews for the first
   week, so you read what would be sent before anything is. An absent or
   unparseable manifest denies every project, by design.
5. Run `cron/admin/save-cred.cmd` (non-elevated) — it asks for your
   Windows password and DPAPI-encrypts it to
   `%LOCALAPPDATA%\claude-bundle-cred.dat` (only `password` tasks need it;
   see [LogonType policy](#logontype-policy) for `interactive` and `s4u`)
6. Fill the `registry.yaml` placeholders (`<bundle-install-path>`, `<user>`) —
   `scripts/bootstrap-registry.ps1` does it from the manifest, and also
   generates `.env::PROJECTS_ROOT` from `projects_root:`
7. Run `cron/admin/sync.cmd` (it auto-elevates to UAC once for the whole
   batch)
8. Verify: `powershell -File scripts/self-test.ps1 -InstallPath <deploy>`, which
   checks the credential file, resolves both interpreters out of `.env`, and
   asks Task Scheduler for each task's last result. Then
   `schtasks /query /tn ClaudeTaskMonitor /fo list /v` for the raw view.

## Where to look when something is wrong

Paths are relative to the pipeline root (`~/.claude` on a default install).

| Where | What it answers |
|---|---|
| `cron/logs/<name>_<date>.log` | What one run of a task did, and why it failed. Each script writes its own (`wiki-pipeline_`, `memory-update_`, `healthcheck_`, `task-monitor_`, `git-push-all_`, …); the hidden launcher redirects nothing to these.
| `cron/logs/task-stderr/<script>_<date>.log` | What a bash/python task printed to stderr — the traceback its own log never got. Kept by the hidden launcher on Windows (`bin/_run-hidden.vbs`; not for AtStartup/AtLogOn tasks), deleted when empty, purged after 14 days; `ClaudeTaskMonitor` quotes its last lines under a FAIL. | Build-index writes none: under the pipeline its output is in `wiki-pipeline_<date>.log`, with every other phase's. |
| `cron/logs/launcher.log` | Why a task's `Last Result` is **9009** and it left no log: `bin/_run-hidden.vbs` writes a line only when the launch itself failed — a `BASH_EXE` / `PYTHON_EXE` path that does not exist, or a command Windows could not start. |
| Event Viewer → Task Scheduler → Operational (turn it on once; `Get-WinEvent -LogName 'Microsoft-Windows-TaskScheduler/Operational' -MaxEvents 50`) | Whether the trigger fired at all, and a logon failure (`0x8007052E`: the stored password is stale) before any script ran. |
| `%TEMP%\sync-tasks_<timestamp>.log` | Why a task was skipped or failed at registration — the transcript of a registering sync run (`-Verify` and `-DryRun` write none). |
| `cron/logs/runs-<year>.jsonl` | Whether a task ran at all, when, with what exit code, and whether it produced anything — one record per run. `bundle-status.py`, the task monitors' "gone silent" check and the SessionStart warning all read it. |
| `cron/logs/provider_attempts_<date>.jsonl` | Which task called which provider and model, the status it got back, how long it took, and whether a fallback fired — one line per HTTP attempt, the basis for "what did it cost". |
| `cron/state/depleted.json` | Why a provider was skipped: the circuit breaker's entries, each with the answer that latched it (401, 402, 429, …) and when — the latch lasts 6 hours for a configuration answer, 30 minutes for a transient one. `bundle-status.py` prints each one's end. |
| `cron/state/chain-dead.json` | Whether the machine has any LLM at all: when every provider in the chain last failed, and since when. |
| `cron/state/task-monitor-seen.json`, `cron/state/task-monitor-posix-seen.json` | Why a failure is not reported again: what the task monitor has already alerted about. |
| `$HOME/task-monitor-fatal.log` | What `ClaudeTaskMonitor` could not say through Telegram: its own start-up failure, or the full text of an alert it failed to deliver. |
| `wiki/.processed.json` | Why a source is — or is not — read again: the per-source markers, retry counts and quarantine list (`bundle-status.py` summarizes it). |
| `FINDINGS.md` (in the pipeline root) and `cron/logs/rejected/` | What the pipeline gave up on: one finding per quarantined source, and the masked payload behind it (kept 7 days). |

`ClaudeTaskMonitor` runs daily at 09:30 and alerts on a task with a non-zero
`Last Result` (the registry's own, and any other task outside Task Scheduler's
Microsoft and Windows folders, marked ORPHAN), one still running past its
`timeout_hours`, a registry task with a calendar trigger that Task Scheduler
killed (`267014` — its `timeout_hours` ceiling, or `/end`; for a service or a
foreign task that code stays a normal stop), a Password/S4U task that
breaks the path policy, a declared `health_port` that is closed, a down LLM
chain, or a Windows update that failed 3 times since its last successful
install (once per update). A registry task with a calendar trigger whose launch
fell on a Windows shutdown (`0x8007045B` — StartWhenAvailable does not repeat
it) is started again by the monitor, once, and the alert line says so.
