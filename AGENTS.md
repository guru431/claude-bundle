# claude-bundle

**Read [CLAUDE.md](CLAUDE.md) first.** It governs work on this public starter
kit for Claude Code and Codex. Keep this file a short pointer (15–40 lines).
The [project template](codex/AGENTS-per-project.template.md) and
[optional sync job](home-claude/cron/agents-md-sync-check.py) rely on that split.
The job can send both files to a provider and edit this one. Review the
[task permissions](docs/cron-architecture.md#data-cost--publishing-per-task) before enabling it.

## Start here

- For local runs, compilation, lint and tests, use [Commands](CLAUDE.md#commands)
  and the [completion checks](CLAUDE.md#local-verification).
- Before editing a guard, CI, a Git hook or `utils.py`, read the
  [maintainer guide](docs/maintaining.md). Use its [change table](docs/maintaining.md#what-lives-where)
  and [generator list](docs/maintaining.md#generated-files) to find related files.
- For data access, provider choice or deployment, check the
  [approval rules](CLAUDE.md#scope-and-approvals) and [task guides](CLAUDE.md#reading-by-task).
- Before committing or publishing, follow the [sanitization checklist](CLAUDE.md#sanitization-checklist).
  The personal denylist is local to each clone. Never push to the Gitea mirror.

## Scope traps

- [home-claude/CLAUDE.md](home-claude/CLAUDE.md) and [codex/AGENTS.md](codex/AGENTS.md)
  ship as global instructions. A project documentation edit leaves them alone.
- Keep the [privacy tests](tests/test_guards.py) intact. A permissive result
  for a broken manifest is a bug in the code.
- Never run `codex init` here. It overwrites this file.
