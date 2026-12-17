# claude-bundle

This MIT-licensed starter kit ships Claude Code settings and rules (Lite).
Full adds Python hooks, a Markdown wiki and scheduled jobs. The provider
switcher and Codex mirror are optional. See the [overview](README.md#features)
and [repository map](docs/maintaining.md#structure) when locating a component.

## Scope and approvals

- Work in the checkout. The root instructions govern development. The installers
  ship [home-claude/CLAUDE.md](home-claude/CLAUDE.md) and [codex/AGENTS.md](codex/AGENTS.md)
  as global rules. Change those only when requested. Mirror universal edits in
  both, keeping Claude-specific instructions in the Claude payload.
- Proceed with requested, reversible local work, tests and local commits.
  Ask when an ambiguity changes the outcome or the owner must decide about
  privacy, costs, publication or dropping scope. Confirm destructive actions
  and work affecting other people or production beyond the request.
  Push and deployment each need authorization. Keep decisions already made.
- Keep `FINDINGS.md`, `IDEAS.md` and their archives local and ignored. Only
  open findings and proposed ideas belong below the headers from `utils.py`
  (`findings_header()` and `ideas_header()`). Archive rejected entries locally.
  Name resolved findings in the closing commit. Review on the first of each
  month and flag entries over 90 days old. Record publishable privacy and
  routing decisions in [decisions.md](docs/decisions.md).

## Invariants

- Read [Maintaining the bundle](docs/maintaining.md) before changing checks,
  CI, sanitization hooks or [cron/hooks/utils.py](home-claude/cron/hooks/utils.py).
  Follow [What lives where](docs/maintaining.md#what-lives-where) for companion
  edits. Source shared rules once or [regenerate copies](docs/maintaining.md#generated-files).
- Ship empty `PROJECT_MAP` and `KNOWN_PROJECTS` defaults, an [empty vault](home-claude/wiki/)
  and [blank env values](config/llm-providers.example.env). Never hard-code keys.
  Wire opt-in hooks only in [the example](home-claude/settings.example-with-hooks.json).
  Keep [settings.json](home-claude/settings.json) hook-free with matching permissions.
- Preserve [fail-closed checks](tests/test_guards.py). An unreadable policy
  denies all projects. An empty `allow_projects` permits all Claude projects
  except exclusions. Codex ingestion requires explicit `session_projects`.
- Unknown `WIKI_LLM_PROVIDER` values refuse calls. `local` requires loopback
  or a host explicitly trusted in `LOCAL_LLM_ALLOWED_HOSTS`. `WIKI_ALLOW_OFFBOX=0`
  blocks external API providers in the registry. Claude CLI, alerts and Git
  pushes are separate. Use the subscription CLI only by explicit user choice.
- Declare tasks only in [registry.yaml](home-claude/cron/registry.yaml).
  Keep fields on one line. Each script's `# bundle-io: offbox=… money=… writes=…`
  must match the [data and cost matrix](docs/cron-architecture.md#data-cost--publishing-per-task).
  Use the deployed `cron/admin/sync.cmd` on Windows. Password tasks need local
  or UNC paths. Mapped drives disappear in session 0.

## Commands

Run from the repository root with Python 3.10+. Use Git Bash on Windows for
Bash commands. The bundle runs from source and has no separate package build.

| Purpose | Command |
|---|---|
| Install dependencies | `python -m pip install -r requirements.txt -r requirements-dev.txt` |
| Isolated demo, both stages exit 0 | `python home-claude/cron/wiki/wiki-pipeline.py --demo` |
| Preview configured inputs with a mock model (Bash) | `WIKI_LLM_PROVIDER=mock python home-claude/cron/wiki/wiki-pipeline.py --dry-run` |
| Compile as in CI | `python -W error::SyntaxWarning -m compileall -q -f home-claude/cron home-claude/hooks home-claude/bin scripts tests` |
| Windows offline checks | `powershell -File scripts/self-test.ps1` |
| Target a test module | `python -m pytest tests/test_pipeline.py -q` |
| Fast suite, 60 s budget | `python -m pytest -q -n auto` |
| After a guard change | `python -m pytest tests/test_guards_scripts.py -m integration -q` |
| Integration suite | `python -m pytest tests/ -q -m integration --timeout=300` |
| Full pytest run, excluding manual tests | `python -m pytest -q -m "not manual" --timeout=300` |

Use `--demo` for [synthetic data](docs/examples/README.md). A separate
`--dry-run` can read real sessions, write logs and send configured alerts.

Run the five CI guards and the generated reference check individually.

```sh
python scripts/check-registry.py
python scripts/check-doc-counts.py
python scripts/check-env-ref.py
python scripts/check-env-ref.py --check-table
python scripts/check-io-matrix.py
python scripts/check-agents-sync.py
```

Run ShellCheck and all shell tests in Bash.

```bash
(
  set -e -o pipefail
  git ls-files -z '*.sh' '.githooks/*' | xargs -0 -r shellcheck --severity=warning -e SC1091 -f gcc
  for t in home-claude/cron/tests/test_*.sh; do bash "$t"; done
)
```

## Local verification

- Run relevant tests and checks, then the fast suite on its own. On Windows
  use `-n auto` and Git for Windows. The WSL launcher cannot run these tests.
  See [Windows troubleshooting](docs/maintaining.md#local-verification--the-traps)
  for timeouts and missing ShellCheck. [pytest.ini](pytest.ini) excludes
  `integration` and `manual` by default.
  Use the [local test contract](docs/cron-architecture.md#the-test-sweep-and-the-test-contract)
  where configured. Resolve failed checks before publication.
- [conftest.py](tests/conftest.py) must find logs, state, wiki and
  `home-claude/FINDINGS.md` unchanged. Keep `claude-switch.ps1 status` read-only.
  Respect [.gitattributes](.gitattributes) and the [CI](.github/workflows/ci.yml)
  executable-bit set. Use LF without BOM for Bash, CRLF for PowerShell and
  CMD, and a UTF-8 BOM for non-ASCII PowerShell.
- Check [CI coverage](docs/maintaining.md#ci) for the secret scan and PowerShell
  5.1 and 7 parse checks. Report failures, skipped checks and unverified platforms.

## Sanitization checklist

Treat every change and commit message as public. Exclude credentials, local
paths, usernames, private domains, hostnames, LAN IPs, project names and
unpublished incident dates. Keep remote URLs and real `.env` files local.

1. Once per clone run `bash scripts/enable-guard.sh` or
   `powershell -File scripts/enable-guard.ps1`. Create the untracked
   [personal denylist](docs/maintaining.md#sanitization) in `.sanitize-patterns`.
2. Before every commit require zero matches on the staged diff. Use the
   [Windows check](docs/maintaining.md#sanitization) with Git Bash's GNU grep 3.0,
   otherwise `git diff --cached | grep -iEf .sanitize-patterns`. Run
   `bash .githooks/pre-commit`. A failed scan blocks publication.
   Keep the [Git hooks](.githooks/) active for `pre-commit`, `pre-merge-commit`,
   `commit-msg` and `pre-push`. Only a confirmed false positive permits a bypass.
3. Use Forgejo `origin` for authorized pushes to `main`. Never push to the
   Gitea pull mirror, force-push `main`, or push `main` with any denylist hit.
   Read [Publication](docs/maintaining.md#publication) before a public release.

## Reading by task

- For wiki compilation, search or [recovery](docs/wiki-method.md#recovering-a-rejected-change)
  read [wiki method](docs/wiki-method.md). For schedules, test sweeps and
  [Matrix replay](docs/cron-architecture.md#alerts) read [cron architecture](docs/cron-architecture.md).
- For provider changes read [LLM routing](docs/llm-routing.md). Look up settings in
  the [generated reference](docs/config-reference.md) and server declarations
  in [MCP servers](docs/mcp-servers.md).
- Before deployment read [agent instructions](AGENT-INSTRUCTIONS.md) for user
  choices and overwrite prompts. See [install profiles and backup previews](INSTALL.md#install-paths-at-a-glance)
  before restoring files. [Uninstallers](INSTALL.md#uninstalling) preview by
  default. Removal requires explicit confirmation, even with force enabled.
- For releases review [history](CHANGELOG.md) and [upgrade steps](UPGRADING.md).
  Document manual changes under [Unreleased](UPGRADING.md#unreleased), as
  checked by [test_upgrade_notes.py](tests/test_upgrade_notes.py).
