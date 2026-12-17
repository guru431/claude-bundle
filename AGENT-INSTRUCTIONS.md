# AGENT-INSTRUCTIONS — for Claude Code

Addressed to you, Claude Code. The user has given you access to a new
machine and wants you to deploy the bundle. Execute in order.

The bundle has two install profiles — figure out which one the user wants:
- **Lite** (config only, *no extra software*): CLAUDE.md, settings.json,
  skill templates, slash command. = Tier 1 below **minus** the Python
  hooks. Deployable on a machine with no Python/Git/Node.
- **Full**: Lite + Python hooks + wiki vault + cron pipeline +
  claude-switch + AGENTS.md mirror (the last two are optional companions).
  = Tier 1 + Tier 2. Needs Python 3.10+, Git, and an LLM backend for the
  nightly jobs — one of: `WIKI_LLM_PROVIDER=local` (an OpenAI-compatible
  server on loopback for local inference), a DeepSeek / OpenCode Go
  key, **or** `WIKI_LLM_PROVIDER=claude`, which needs no key (it calls the
  already signed-in `claude` CLI, spending the user's subscription). Telegram
  is optional — alerts only.

  Offer `local` FIRST when the user mentions privacy, confidential work, an
  air-gapped machine, or asks what leaves the box. Review [routing](docs/llm-routing.md#local-only-runs)
  and [the task matrix](docs/cron-architecture.md#data-cost--publishing-per-task)
  with them. Alerts and Git pushes have separate settings.

If the user said "lite", "minimal", "just the config", "no software", or
just "set up Claude Code" — do **Lite** (Tier 1, but skip copying
`hooks/` in step 1). If they said "wiki", "cron", "the full thing",
"Karpathy", or "all of it" — do **Full** (all of Tier 1 + Tier 2).

Before committing to Full, confirm the target has the prerequisites:
```bash
command -v git; command -v python; python --version 2>&1
```
If Git or a real Python are missing (on Windows, a `python` that resolves
to `...\WindowsApps\python.exe` is the Microsoft Store stub, **not** a
real Python) — Full can't run. Deploy Lite and tell the user exactly
what to install before Full is possible.

> If you cloned this repo to extend it (rather than only deploy it),
> activate the secret-guard first: `scripts/enable-guard.sh` (or `.ps1`).
> It sets `core.hooksPath` and seeds a `.sanitize-patterns.md` reference.
> Create the [local denylist](docs/maintaining.md#sanitization) separately.

---

## 0. Identify the machine

```bash
echo "USER=$USER  USERPROFILE=$USERPROFILE  HOST=$(hostname 2>/dev/null || echo unknown)"
test -d "$USERPROFILE/.claude" && echo "claude-dir-exists" || echo "claude-dir-missing"
```

If `~/.claude/` already exists and is non-empty — **STOP**. Ask:
> This machine already has Claude Code config in `~/.claude/`. Should I
> overwrite `CLAUDE.md` + `settings.json`? Memory (`memory/`), session
> history (`projects/`), and credentials (`.credentials.json`) will NOT
> be touched regardless.

---

## Tier 1 — minimal

### 1. Copy configs

```bash
SRC="<abs-path-to-bundle>/home-claude"
DST="$USERPROFILE/.claude"
mkdir -p "$DST"
cp "$SRC/CLAUDE.md"     "$DST/CLAUDE.md"
cp "$SRC/settings.json" "$DST/settings.json"
# Lite — skills + commands are markdown only, safe with no extra software.
# Only /code-review-ext: /wiki searches the vault the full tier builds (step 5).
cp -r "$SRC/skills"   "$DST/" 2>/dev/null
mkdir -p "$DST/commands" && cp "$SRC/commands/code-review-ext.md" "$DST/commands/"
# The implementer subagent CLAUDE.md sends code edits to:
cp -r "$SRC/agents"   "$DST/"
# Full only — hooks are Python scripts; they need a real Python on PATH:
cp -r "$SRC/hooks"    "$DST/" 2>/dev/null
```

Don't Edit/Write `~/.claude/*` directly via your tools — use `cp`.
If the user explicitly asks to "merge, not replace": read existing
`settings.json`, union `permissions.allow` and `enabledPlugins`,
preserve their `hooks`, add the template's `env` variables they lack
(theirs win), write back.

### 2. Ask the user to reload Claude Code

> Reload Claude Code (Ctrl+Shift+P → Developer: Reload Window) so the
> new `CLAUDE.md` and `settings.json` are picked up.

### 3. Plugins

User runs in the chat:
```
/plugin marketplace add anthropics/claude-plugins-official
/plugin install superpowers
```

You can't invoke `/plugin` yourself — it's an interactive shell command.

The library-docs server you add yourself, as a user-scope HTTP server — not the
`context7` plugin, whose endpoint answers 401 until the user authenticates in
`/mcp`:
```bash
claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp
```

### 4. Verify

```bash
test -f "$USERPROFILE/.claude/CLAUDE.md" && wc -c "$USERPROFILE/.claude/CLAUDE.md"
test -f "$USERPROFILE/.claude/settings.json" && echo "settings.json present"
```

Validate the JSON without hard-requiring Python (Lite targets may have
none). On Windows, PowerShell's `ConvertFrom-Json` is always available:
```powershell
Get-Content "$env:USERPROFILE\.claude\settings.json" -Raw | ConvertFrom-Json | Out-Null; "json-ok"
```
On POSIX, guard `python` (skip validation gracefully if it's absent):
```bash
command -v python >/dev/null \
  && python -c "import json,sys; json.load(open(sys.argv[1]))" "$HOME/.claude/settings.json" && echo json-ok \
  || echo "settings.json present (install Python to validate JSON)"
```

Then ask the user:
> Type `/skills` in the chat and confirm the list contains `brainstorming`,
> `systematic-debugging`, `writing-plans`. If yes — Tier 1 done.

---

## Tier 2 — wiki + cron + companions

Only proceed after Tier 1 is verified.

### 5. Copy the additional components

```bash
SRC="<abs-path-to-bundle>"
DST="$USERPROFILE/.claude"
cp -r "$SRC/home-claude/wiki" "$DST/"
cp -r "$SRC/home-claude/cron" "$DST/"
cp -r "$SRC/home-claude/bin"  "$DST/"   # launcher + md2pdf — REQUIRED
cp "$SRC/home-claude/commands/wiki.md" "$DST/commands/"   # /wiki searches this vault
```

Do not skip `bin/`: every Password-mode `bash`/`python` task runs through
`bin/_run-hidden.vbs`, and the syncer aborts if it's missing. It also holds
`bin/md2pdf.py`, the converter the `md2pdf-on-edit` hook and `ClaudeMd2PdfSync`
both call (it needs `markdown-it-py` and an Edge/Chrome/Chromium to print
through; `self-test.ps1` warns when either is absent). (On a POSIX target you
can omit `bin/` — `gen-scheduler.py` runs bash/python directly — but then the
md2pdf feature goes with it.)

### 6. Create `.env` and ask for keys

The pipeline reads `.env` from the DEPLOYED location — `$DST/.env`
(i.e. `~/.claude/.env`, next to the copied `cron/`), not from the
bundle repository root:

Never overwrite an existing `.env` — it holds the user's real keys and
the template would blank them:

```bash
[ -f "$DST/.env" ] || cp "$SRC/config/llm-providers.example.env" "$DST/.env"
```

Ask the user (use AskUserQuestion):
> Which LLM provider should the wiki + cron pipeline use?
>   1) Local inference (needs an
>      OpenAI-compatible server on loopback: Ollama, llama.cpp, vLLM, LM Studio)
>   2) DeepSeek (cheapest reliable, PAYG)
>   3) OpenCode Go (flat subscription, more model variety)
>   4) Claude (consumes your subscription — opt-in only)

For options 2–3, check for the chosen key in the target's `~/.claude/.env`
before asking the user for it. Pin their provider choice there. Leaving
`WIKI_LLM_PROVIDER` blank selects the [fallback chain](docs/llm-routing.md#utilspyllm_call--fallback-chain).
- Local: `WIKI_LLM_PROVIDER=local`, plus `LOCAL_LLM_BASE_URL=http://localhost:11434/v1`
  and `LOCAL_LLM_MODEL=<the model your server serves>`. Leave
  `LOCAL_LLM_ALLOWED_HOSTS` empty for loopback only. Add `WIKI_ALLOW_OFFBOX=0`
  to block off-box providers in the API registry.
- DeepSeek uses `WIKI_LLM_PROVIDER=deepseek` and `DEEPSEEK_KEY`.
- OpenCode Go uses `WIKI_LLM_PROVIDER=opencode` and `OPENCODE_GO_API_KEY`.
- Claude opt-in: `WIKI_LLM_PROVIDER=claude` — no key; calls the `claude`
  CLI already authenticated in Tier 1, even with `WIKI_ALLOW_OFFBOX=0`.

Also ask about Telegram (optional):
> Do you want Telegram alerts on cron failures? If yes — paste your
> bot token and chat_id. If no — skip and the cron tasks just log
> failures without alerting.

Write `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` if provided.

### 7. Stash the Windows password (DPAPI)

```cmd
"<abs-path-to-bundle>\home-claude\cron\admin\save-cred.cmd"
```

This is **interactive** — the user must type their Windows password.
You can't bypass that. Tell them:
> Run this command in a regular CMD window (non-elevated):
> `<path-to-bundle>\home-claude\cron\admin\save-cred.cmd`
> It will ask for your Windows login password and DPAPI-encrypt it
> for Password-mode scheduled tasks.

If the user wants to skip it, there are two ways — edit `cron/registry.yaml`
and change `logon_type: password` on each task to:
- `interactive` — warn them tasks won't run before they log in;
- `s4u` — only for a bundle on a local disk. Tasks still run before logon and
  no password is stored, but they have no network credentials: no UNC/share
  paths (the syncer refuses those), no `git push` through Git Credential
  Manager, no proxy that wants the Windows login. Suggest a test run of each
  switched task before relying on it.

### 8. Populate project map + privacy policy

Create it if this manual path hasn't (only `install.ps1` copies it), then
edit `$DST/bundle.local.yaml` — NOT `cron/hooks/utils.py`. The manifest
is reinstall-safe; edits to `utils.py` are overwritten by a future
reinstall.

```bash
[ -f "$DST/bundle.local.yaml" ] || cp "$SRC/config/bundle.local.example.yaml" "$DST/bundle.local.yaml"
```

Ask the user:
> List the project slugs you want in the wiki — one short slug per
> repo you care about (e.g. `myapp`, `infra`, `docs-site`). Also: should
> the pipeline read ALL your projects, or only an allowlist? (The nightly
> jobs send session text to an LLM, so an allowlist is the safe choice.)

Then look at `~/.claude/projects/` for the actual directory names Claude
Code uses (they look like `C--Users-user-projects-myapp`). Write into
`bundle.local.yaml`:
- `project_map:` — each real directory name → the user's chosen slug
- `known_projects:` — the slug list
- `allow_projects:` — the allowlist if the user wants one (empty = all)
- `skip_projects:` — any slugs to exclude from all sources
- `session_projects:` — only if Codex ingestion is wanted, each chosen slug →
  an absolute working-copy root (`~/projects/myapp` is expanded). Leave empty
  otherwise. Keep any matching `project_map` entry on the same slug; preview
  attribution with `python "$DST/cron/knowledge-search.py" --inventory --json`.

**On a fresh manual install, set `dry_run_until` to seven days from today**
in `bundle.local.yaml`, as the installers do. Preserve an existing choice.
The [preview](INSTALL.md#the-first-week) reads sources and estimates token
counts without calling the model. The pipeline can log and send configured
[alerts](docs/cron-architecture.md#alerts), including a summary on the last
preview night. The date expires automatically. For a user-controlled start,
set `dry_run_until: confirm` until the user chooses a date.

Before enabling tasks, preview what would be sent without spending a
token: `python "$DST/cron/wiki/wiki-flush-sessions.py" --dry-run` (prints
the effective policy and the effective configuration first).

### 9. Edit `registry.yaml` placeholders

Read `~/.claude/cron/registry.yaml`. Replace:
- `<bundle-install-path>` → the absolute install path. **Must be**
  UNC (`\\<host>\<share>\...`) or local (`C:\...`). NOT a mapped
  drive (mapped drives don't exist in session 0 where Password-mode
  tasks fire).
- `<user>` → user's Windows username (from `echo $USER` earlier)

### 10. Run the syncer

Run the DEPLOYED syncer — it reads the `registry.yaml` next to itself,
so the bundle checkout's copy would ignore the placeholders from step 9.

```cmd
"%USERPROFILE%\.claude\cron\admin\sync.cmd"
```

It auto-elevates to UAC once for the whole batch. Watch
`%TEMP%\sync-tasks_<timestamp>.log` for errors.

### 11. Verify

```cmd
schtasks /query /tn ClaudeTaskMonitor /fo list /v
schtasks /query /tn ClaudeWikiPipeline /fo list /v
```

Both should show `Status: Ready`. Force a test run:
```cmd
schtasks /run /tn ClaudeTaskMonitor
```

Then check `~/.claude/cron/logs/task-monitor_<today>.log` for
success.

### 12. (Optional) claude-switch

Ask the user if they want the provider switcher wired:
> Should I make `claude-switch.ps1` easy to invoke? Options:
>   1) Leave as-is in `scripts/claude-switch.ps1` — invoke by full path
>   2) Add a PowerShell alias to your profile (`switch-claude`)
>   3) Skip — you don't need it

For option 2:
```powershell
Add-Content $PROFILE @"
function switch-claude { & "<bundle-root>\scripts\claude-switch.ps1" @args }
"@
```

### 13. (Optional) Codex CLI mirror

If Codex CLI is installed (`Test-Path "$env:USERPROFILE\.codex"`):
```bash
cp "$SRC/codex/AGENTS.md" "$USERPROFILE/.codex/AGENTS.md"
```

For per-project AGENTS.md, ask the user which projects they want.

---

## What NOT to do

- ❌ Do NOT copy `~/.claude/memory/` from any other machine — personal
  facts, infra notes, incident history
- ❌ Do NOT copy `~/.claude/projects/` — session history, may be sensitive
- ❌ Do NOT copy `.credentials.json` / `.openclaude-profile.json` — tokens
- ❌ Do NOT carry hooks pointing at another machine's `cron/hooks/`
- ❌ Do NOT carry MCP permissions for services the new machine doesn't
  expose (zabbix, n8n, mikrotik, custom MCPs from the source)
- ❌ Do NOT use a mapped drive (`S:\`, `Z:\`, ...) in `registry.yaml`
  `script:` paths for Password-mode tasks — silent failure in session 0
- ❌ Do NOT set `WIKI_LLM_PROVIDER=claude` unless the user picked it
  explicitly. It is the one option that spends a Claude subscription on
  unattended nightly jobs, so it must be a choice, never a default. (The rule
  used to read "not if the user has a paid subscription", which excluded the
  only situation the option applies in — it needs a signed-in `claude` CLI.)
- ❌ Do NOT run `codex init` if Codex CLI is installed — it overwrites
  `AGENTS.md` and discards the split with `CLAUDE.md`

## Report at the end

```
Profile: <lite | full>
Lite:   deployed CLAUDE.md, settings.json, skills (templates — paths
        still need filling), commands (/code-review-ext; /wiki on full),
        agents (implementer).
        Hooks: <skipped / X-of-Y enabled>.
Full:   deployed wiki/ skeleton, cron/ pipeline. Registered N/18 tasks
        with Task Scheduler. LLM provider: <provider>. Telegram alerts:
        <yes/no>.   (omit this line for a lite-only deploy)
Open items: <list of placeholders that still need real values, e.g.
        "project_map: in ~/.claude/bundle.local.yaml still empty — add your
        slugs">.
```

## Edge cases

### No Git Bash on the target
PowerShell substitute for the `cp` commands:
```powershell
Copy-Item -Recurse "<src>\home-claude\<sub>" "$env:USERPROFILE\.claude\" -Force
```

### `~/.claude/CLAUDE.md` already modified by the user
Back up first: `cp ~/.claude/CLAUDE.md ~/.claude/CLAUDE.md.bak-YYYY-MM-DD`.
Tell the user before overwriting.

### Linux / macOS target
- Use the POSIX installer rather than the `cp` steps: `bash scripts/install.sh`
  for Lite (no `/wiki`), `bash scripts/install.sh --profile full --install-units`
  for Full. It merges `settings.json`, writes a manifest `scripts/uninstall.sh`
  can reverse, creates `.env` and `bundle.local.yaml` (with `dry_run_until`) only
  when absent, and installs + enables systemd user units or launchd agents
  generated from the deployed `registry.yaml` — don't hand-translate the registry
  to crontab. Add `--enable-linger` on Linux so timers fire without a login.
  Windows-only kinds (`cmd`/`vbs`/`exec`) and `platform: windows` tasks are
  skipped; DPAPI / `save-cred` isn't needed on POSIX. The Python compilers and
  Bash hooks are portable.

### Remote deployment via SSH/WinRM
Push the bundle (`scp` / `Copy-Item -ToSession`), then run steps 1–11
remotely. The user still needs to type the password locally for
`save-cred.cmd`.
