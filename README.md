<p align="center">
  <img src="docs/images/claude-bundle.svg" alt="claude-bundle" width="88" height="88">
</p>

<h1 align="center">claude-bundle</h1>

<p align="center">
  <strong>A portable Claude Code setup with an optional project wiki.</strong><br>
  Reuse your coding rules across machines and find past decisions in Claude Code and Codex sessions.
</p>

<p align="center">
  <a href="README.md"><strong>English</strong></a> · <a href="README.ru.md">Русский</a><br>
  <a href="#features">Features</a>&nbsp;·&nbsp;<a href="#offline-demo">Offline&nbsp;demo</a> ·
  <a href="#getting-started">Getting&nbsp;started</a>&nbsp;·&nbsp;<a href="#documentation">Documentation</a>
</p>

<p align="center">
  <img src="docs/images/badges.svg" alt="Lite and Full · Windows, macOS and Linux · Markdown wiki · MIT license">
</p>

[![Offline demo showing the command and the resulting wiki page about an empty nightly export](docs/images/wiki-demo.svg)](docs/examples/projects/demo/incident-empty-export-2026-03-14.md)

*Why does the exporter write a `.part` file?* In the [sample project](docs/examples/README.md), a slow network mount left an empty file that still passed validation. Now the exporter checks the row count before renaming the file. With that decision in your wiki, `/wiki empty export` finds the explanation months later.

Start with **Lite** for the coding workflow. You can upgrade to **Full** at any time.

| Profile | What you get | Choose it when |
| --- | --- | --- |
| **Lite** | Rules, settings, skills, an implementation subagent and a review command template | You want Claude Code to follow the same workflow in every repository. |
| **Full** | Everything in Lite plus optional hooks, a searchable Markdown wiki and scheduled jobs | You want to pick up where you left off, even in a different session or agent. |

## Features

### Coding rules and reviews

- Share [coding rules](home-claude/CLAUDE.md) across projects. They cover when to ask for approval, how to keep a change focused, which tests to run and where to record bugs (`FINDINGS.md`) and proposals (`IDEAS.md`).
- Give Codex CLI the same conventions with [`codex/AGENTS.md`](codex/AGENTS.md). Use the [project template](codex/AGENTS-per-project.template.md) to point both agents to a repository's own instructions.
- Delegate a scoped change to the [implementer](home-claude/agents/implementer.md). Adapt the [skill templates](home-claude/skills/README.md) for self-review, a second opinion or your writing style. [`/code-review-ext`](home-claude/commands/code-review-ext.md) needs your own reviewer script.

### A wiki you can read in any editor

- **Full** turns new session text into a daily log, then extracts incidents, solutions, feedback and architecture decisions. Each page links back to its source. The index groups pages by project and topic.
- Use [`/wiki`](home-claude/commands/wiki.md) in Claude Code or [`wiki-grep.py`](home-claude/cron/wiki/wiki-grep.py) in a terminal. The search runs on local Markdown files without a model, embeddings or a database.
- [`knowledge-search.py`](home-claude/cron/knowledge-search.py) also searches saved memory. Add `--history` to include conversation text. To collect Codex sessions, explicitly map project folders in [`session_projects`](home-claude/skills/rules-reference/knowledge-system.md#configure-codex-collection).
- Enable [session hooks](docs/wiki-method.md#how-sessions-get-into-the-wiki--the-hooks) to bring recent project notes into a new chat and save a handoff before context compaction.

### Hooks and scheduled work

- Choose individual [hooks](home-claude/hooks/README.md) to check shell commands, prompt before opening sensitive files, flag credentials in prompts or fix script encodings. **Hooks are off by default.** The [example settings](home-claude/settings.example-with-hooks.json) show where to connect them.
- One [registry](home-claude/cron/registry.yaml) defines 18 scheduled tasks, 12 disabled by default. The nightly wiki job runs the stages in order. Other jobs update memory, check links and report failures. Automatic Git pushes are opt-in.
- Enable the [test sweep](docs/cron-architecture.md#the-test-sweep-and-the-test-contract) to run fast suites daily and full suites weekly. It opens a finding when a suite fails and removes its own finding when the suite recovers.
- Inspect queues, recent runs and hook configuration with [`bundle-status.py`](home-claude/cron/bundle-status.py). [Telegram alerts and a Matrix mirror](docs/cron-architecture.md#alerts) are optional.

### Model selection

The [PowerShell switcher](scripts/claude-switch.ps1) changes the provider for Claude Code in one project. It supports Anthropic, DeepSeek, MiniMax, OpenCode Go, Ollama, Claude Code Router and Cleaner. Use `-KeyHelper` with supported modes to keep the key in `.env`.

<details>
<summary>Optional Cleaner gateway</summary>

Cleaner replaces sensitive values before sending requests to the model and restores them in the reply. Set `CLEANER_URL` and `CLEANER_KEY` in `.env`. Use `CLEANER_CA_FILE` for a self-signed certificate and `CLEANER_MODEL` for the model in `cleaner` mode. The `cleaner-sub` mode uses your Claude subscription, stores a custom header in `settings.local.json` and cannot use `-KeyHelper`.

</details>

Background jobs use [separate settings](docs/llm-routing.md). The default fallback chain is DeepSeek → OpenCode Go → DeepInfra.

Set `WIKI_LLM_PROVIDER` to a single provider, `local` for your own OpenAI-compatible server or `claude` to use your signed-in Claude CLI and its subscription.

## Offline demo

Run the demo from the repository root with Python 3.10 or later. Use `python3` if that is the Python command on your system.

```bash
python home-claude/cron/wiki/wiki-pipeline.py --demo
```

The demo uses a synthetic [daily log](docs/examples/daily/2026-03-14.md) and a [saved model response](docs/examples/mock-response.json). It builds the [incident page](docs/examples/projects/demo/incident-empty-export-2026-03-14.md) and [project index](docs/examples/projects/index.md) in a temporary directory, prints both and removes the directory. Both stages should report `exit 0`.

The demo works without installation, an API key or access to your sessions. It leaves your own wiki untouched. The illustration above shows an excerpt of the output and the rendered Markdown.

## Getting started

Sign in to Claude Code, clone or download this repository and run the commands from its root. Review the [rules](home-claude/CLAUDE.md) and [permissions](home-claude/settings.json) first. The default destination is `~/.claude/`.

### Install Lite

**Windows · PowerShell**

```powershell
powershell -File .\scripts\install.ps1 -Profile lite
```

**macOS and Linux · Bash**

```bash
bash scripts/install.sh --profile lite
```

Add `-DryRun` on Windows or `--dry-run` on macOS and Linux to preview the steps. On macOS and Linux, use Python 3.9+ to merge existing settings and record installed files. Without it, the installer backs up and replaces `settings.json` and skips the installation manifest.

The template sets `"language": "ru"`. Change it in `~/.claude/settings.json` if you prefer another language. Follow the [plugin instructions](INSTALL.md#3-install-plugins) for Superpowers and Context7, then restart Claude Code and check `/skills`.

### Install Full

Full needs Python 3.10+, Git, Bash and a model for background processing. Git for Windows includes Bash. Install the [Python dependencies](requirements.txt) with `python -m pip install -r requirements.txt`, then choose the command for your system.

| Platform | Install command | Scheduling |
| --- | --- | --- |
| Windows | `powershell -File .\scripts\install.ps1 -Profile full` | Register tasks in the wizard or [run the sync tool](INSTALL.md#13-run-the-syncer) later. |
| Linux | `bash scripts/install.sh --profile full` | Preview systemd user timers. Add `--install-units` to install them. |
| macOS | `bash scripts/install.sh --profile full` | Preview launchd agents. Add `--install-units` to load them. |

You can keep the wiki and background jobs on a separate disk with `-PipelineRoot` or `--pipeline-root`. The following paths assume the default location.

### Before the first scheduled run

> **A new Full installation sets a seven-day preview for wiki and memory processing.** The date expires automatically. An empty `allow_projects: []` permits all Claude projects unless you exclude them. Codex collection starts with no folders selected.

1. Edit [`~/.claude/bundle.local.yaml`](config/bundle.local.example.yaml). Start with one project, for example `allow_projects: [demo]`. Set `dry_run_until: confirm` to keep previewing until you change it. An unreadable project policy blocks collection.
2. Choose a provider in [`~/.claude/.env`](config/llm-providers.example.env). For [local processing](docs/llm-routing.md#local-only-runs), set `WIKI_LLM_PROVIDER=local`, point `LOCAL_LLM_BASE_URL` at your server on `localhost` and set `LOCAL_LLM_MODEL`. Use `WIKI_ALLOW_OFFBOX=0` to block external providers in the API registry. The Claude CLI, alerts and Git pushes have separate settings.
3. Preview the projects and input sizes with `python cron/wiki/wiki-flush-sessions.py --dry-run` and `python cron/memory-update.py --dry-run` from the pipeline root. Check [what each task sends, spends or publishes](docs/cron-architecture.md#data-cost--publishing-per-task) before enabling the schedule.

### Updating and troubleshooting

Preview a reinstall with `powershell -File .\scripts\install.ps1 -Diff` or `bash scripts/install.sh --diff`. Review [upgrade notes](UPGRADING.md) for settings you need to change yourself. Both [Windows](scripts/uninstall.ps1) and [POSIX](scripts/uninstall.sh) uninstallers preview removals by default.

| Symptom | First check |
| --- | --- |
| Tasks will not register | Resolve the placeholders in `registry.yaml` with [`bootstrap-registry.ps1`](scripts/bootstrap-registry.ps1). Use a local or UNC path for Windows password tasks. |
| The wiki is empty | Check `dry_run_until` and the last 48 hours of activity. Run `python cron/bundle-status.py` from the pipeline root to inspect pending work. |
| Pages end up under `main` | Set `known_projects` for ambiguous names, especially when headings have no ASCII letters. |
| A hook fails at startup | Run `python cron/bundle-status.py --hooks --smoke` from the pipeline root to check the script paths and interpreter. |

## Architecture

```mermaid
flowchart LR
    C["Claude Code sessions"] --> P["Project filter"]
    X["Codex sessions (opt-in)"] --> P
    P -->|Summarize| D["Daily log"]
    D -->|Extract| W["Markdown pages"]
    W --> I["Project index"]
    W --> S["Local search"]
```

The first two wiki stages use the selected model. Indexing and search run locally. The bundle ships with an empty wiki, blank credential templates and no personal project list.

### Layout

```
claude-bundle/
├── home-claude/   Rules, settings, skills, hooks, wiki and scheduled jobs
├── codex/         Shared rules and a per-project template
├── config/        Example environment and project policy
├── scripts/       Installers, provider switcher and repository checks
├── docs/          Guides, examples and reference material
├── tests/         Python tests
├── .githooks/     Local checks for sensitive files and credentials
└── .github/       CI workflows
```

### Development

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q -n auto
```

The fast suite runs offline with a mock model. See [Maintaining the bundle](docs/maintaining.md) for Git hooks, documentation checks and CI.

## Documentation

| Guide | What it covers |
| --- | --- |
| [Русское описание](README.ru.md) | The complete overview in Russian |
| [Installation](INSTALL.md) · [Agent instructions](AGENT-INSTRUCTIONS.md) | Guided and manual setup, verification and removal |
| [The first week](INSTALL.md#the-first-week) · [Troubleshooting](INSTALL.md#troubleshooting) | Previews, logs, costs and failed jobs |
| [Wiki method](docs/wiki-method.md) · [Worked example](docs/examples/README.md) | Sources, compilation, indexes and recovery of rejected changes |
| [Shared project knowledge](home-claude/skills/rules-reference/knowledge-system.md) | Claude and Codex session mapping, search and history |
| [Scheduled tasks](docs/cron-architecture.md) · [Configuration](docs/config-reference.md) | Schedules, project access, alerts and environment variables |
| [Model routing](docs/llm-routing.md) · [MCP servers](docs/mcp-servers.md) | Session providers, background models and tool connections |
| [Design decisions](docs/decisions.md) · [Changelog](CHANGELOG.md) · [Upgrading](UPGRADING.md) | Design rationale, releases and migration steps |

## License

[MIT](LICENSE).
