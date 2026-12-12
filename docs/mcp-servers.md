# Declaring MCP servers

How you *declare* an MCP server matters as much as which server you pick. The wrong
declaration costs you a process per session, a few seconds every time a window opens,
and a dependency on the network being up — none of it visible until you go looking.

## The rule

1. **HTTP url** when the project publishes a hosted endpoint.
2. **Direct path to the interpreter** for a local server.
3. **Never `npx -y` or `uv run`** inside an MCP config.

```jsonc
// bad — extra process, re-resolve, network access on every start
{ "command": "npx", "args": ["-y", "some-mcp-server"] }
{ "command": "uv",  "args": ["run", "--directory", "/path", "python", "server.py"] }
// bad — the same wrapper behind a shell (the usual Windows form): one more process
{ "command": "cmd", "args": ["/c", "npx", "-y", "some-mcp-server"] }

// good — hosted endpoint, zero local processes
{ "type": "http", "url": "https://mcp.example.com/mcp" }

// good — local server, direct interpreter path
{ "command": "/path/to/.venv/bin/python", "args": ["/path/to/server.py"] }
```

### An npm package, without `npx`

A server that ships only as an npm package still does not need a resolver: install
it once and point `node` at the JavaScript file its `package.json` names as `bin`
(or `main` — see the second trap below).

```jsonc
// good — installed once, launched directly
{ "command": "node", "args": ["/path/to/node_modules/some-mcp-server/dist/index.js"] }
```

Two places to install it, and the trade-off is who decides when it updates:

- **Globally** — `npm install -g some-mcp-server`; `npm root -g` prints the
  `node_modules` directory the path starts with. One copy for every project, and it
  changes only when you run `npm update -g some-mcp-server`.
- **Next to what uses it** — `npm install some-mcp-server` in the project (or in a
  folder of its own). The version is pinned in that `package-lock.json` and moves
  with a commit, per project. Write the path absolute: a relative one depends on the
  directory the client starts the server in.

Either way the version is fixed until you change it. `npx -y` gets you the latest
release by resolving the package on every start — at the cost described below;
without it, updating is a step you take.

## Why resolver wrappers are worse than they look

Measured on a real Windows setup with several editor windows open:

| | |
|---|---|
| `npx -y <server> --version` | **6.4 s**, of which **4.0 s** was a round-trip to the npm registry |
| Idle `npx` wrapper process | **95 MB** of commit — about twice the server it launched |
| Cost of one wrapped server on Windows | **6 processes**: wrapper + server, each with a shell and a console host |

Three separate problems:

- **The wrapper does not go away.** `npx` spawns the real server and stays alive as its
  parent. You pay for both, forever.
- **It re-resolves the package on every session start.** Not cached away: the registry
  round-trip happens each time. Open a window with several sessions in it and those
  seconds are exactly the pause you feel.
- **It needs the network.** A server that would run fine offline stops starting when the
  registry is unreachable. Worse, if the package was never installed, `npx -y` silently
  downloads it on first use — inside your editor's startup path.

The same reasoning applies to `uv run`: it resolves the environment on every launch
when the venv is already built and could be called directly.

## Two traps with local stdio servers

**stdout belongs to the protocol.** MCP stdio speaks JSON-RPC over stdout; a single
stray line breaks the session. Banners, progress, warnings — all must go to stderr.
Real example: `dotenv` v17 prints `injected env … from .env` to *stdout*, which is
enough to break a server that otherwise works. Silence it with
`DOTENV_CONFIG_QUIET=true` in the server's `env` block.

**`bin` is not always the working entry point.** A package can ship a broken CLI while
its `main` module starts fine — mismatched module formats are a common way for this to
happen. Since `npx` always launches `bin`, such a package appears completely broken via
`npx` and works when you point at `main` directly. If a server refuses to start, try the
`main` entry from its `package.json` before concluding it's dead.

## Verify with a handshake

"The process started" is not a check — a server can start and still be unusable because
its stdout is dirty or it never answers `initialize`.

```bash
python scripts/mcp-probe.py ~/.claude.json        # or any .mcp.json
python scripts/mcp-probe.py --check-wrappers      # audit declarations and running processes
```

The probe launches each declared stdio server exactly as configured, runs `initialize`
and `tools/list`, and reports stray stdout separately. `--check-wrappers` skips launching
and flags resolver wrappers in declarations and in the process inventory. Pass
`--declarations-only` to skip the process inventory, as the Windows self-test does. It reads
`~/.claude.json` — including the per-project servers `claude mcp add` keeps there by
default — plugin-provided configs, and the `.mcp.json` of every project directly under
`projects_root` (from `bundle.local.yaml`, else the `PROJECTS_ROOT` environment variable).
A server of a project's `.mcp.json` that the project's `.claude/settings.json` or
`settings.local.json` lists in `disabledMcpjsonServers` is shown as `off` — Claude Code
does not start it — and neither counted nor probed.

## When a plugin declares the server for you

Plugins can ship their own MCP config, and that config can drift from what the plugin
metadata claims. Seen in practice with `context7`: an update fetched an HTTP-based
version and recorded its commit, but `installPath` stayed pinned to an older npx-based
copy in the plugin cache. Result — a local server per session, six processes, seconds of
registry round-trip on every window open, and no indication anything was wrong.

Editing `installed_plugins.json` did not stick: the value was rewritten when a session
ended.

The same plugin later changed its endpoint to `https://mcp.context7.com/mcp?client=claude-code-plugin`,
which answers 401 without a token, so after an install `/mcp` lists the server as
needing authentication. The plugin's config sends no headers, so an API key has no way
to reach it; the plain `https://mcp.context7.com/mcp` still answers anonymously.

In either case, stop relying on the plugin for that server and declare it yourself:

1. **Disable the plugin** — set `enabledPlugins["<plugin>@<marketplace>"]` to `false` in
   `~/.claude/settings.json`. Skipping this declares the server twice.
2. **Declare the server** at user scope:
   ```bash
   claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp
   # optional, for a higher rate limit: --header "CONTEXT7_API_KEY: <key>"
   ```
   which writes this into `mcpServers` in `~/.claude.json`:
   ```json
   "context7": { "type": "http", "url": "https://mcp.context7.com/mcp" }
   ```
3. **Fix permissions.** Tool names depend on how the server is declared, so
   `mcp__plugin_<plugin>_<server>__*` becomes `mcp__<server>__*`. Update
   `permissions.allow` or Claude will ask for approval on every call.

Before doing this, check what else the plugin provides — if it ships skills or commands,
you lose those too. A plugin that contains only an `.mcp.json` is safe to replace this
way.

## What to watch after updates

Plugin and package updates can quietly reintroduce a wrapper. A cheap periodic check:

```bash
python scripts/mcp-probe.py --check-wrappers
```

Run it after updating plugins, or when a new window starts opening noticeably slower.
