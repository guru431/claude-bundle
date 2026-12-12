# claude-switch.ps1 — switch the Claude Code backend between eight modes:
#   anthropic — Claude (default — no env override)
#   deepseek  — DeepSeek direct via api.deepseek.com/anthropic (V4-Flash / V4-Pro)
#   minimax   — MiniMax direct via api.minimax.io/anthropic (M3 / M2.7)
#   opencode  — OpenCode Go direct (minimax-m3 / qwen3.7-max) via opencode.ai/zen/go/v1
#   ollama    — local/LAN Ollama via the Anthropic-native /v1/messages API
#   ccr       — any OpenCode Go model via a local Claude Code Router proxy
#   cleaner   — a Cleaner gateway (<CLEANER_URL>/agent/anthropic): the provider
#               sees requests with sensitive values replaced, the agent gets
#               answers and tool calls with the real values back
#   cleaner-sub — the same gateway in front of your own Claude subscription:
#               Claude Code keeps its claude.ai login, the gateway key goes in
#               a header of its own (an admin-issued subscription key)
#
# Writes the env block into <project>/.claude/settings.local.json. The
# permissions block is stable across modes; only `env` changes.
#
# Keys and host:port values are NOT hardcoded — they are read from (in order):
# process env > user env > a `.env` next to this script > ~/.claude/.env, or
# $CLAUDE_CONFIG_DIR/.env when that is set (the canonical bundle .env that the
# cron pipeline reads too). One .env at
# ~/.claude/.env therefore covers both the cron side and this switcher. That
# .env is the ONLY difference between the public copy (ships with
# config/llm-providers.example.env) and a private deployment (real, gitignored
# .env). The script is identical.
#
# Usage:
#   .\claude-switch.ps1                      # interactive menu
#   .\claude-switch.ps1 anthropic            # Claude default
#   .\claude-switch.ps1 deepseek flash       # DeepSeek V4-Flash
#   .\claude-switch.ps1 minimax m3           # MiniMax-M3
#   .\claude-switch.ps1 opencode             # OpenCode Go direct (picker: minimax-m3 / qwen3.7-max)
#   .\claude-switch.ps1 opencode qwen3.7-max # OpenCode Go direct, specific model
#   .\claude-switch.ps1 ollama qwen3.5:9b    # Ollama + specific model
#   .\claude-switch.ps1 ccr glm-5.3          # CCR + specific model
#   .\claude-switch.ps1 cleaner              # Cleaner gateway, model from CLEANER_MODEL
#   .\claude-switch.ps1 cleaner <model>      # Cleaner gateway, a model the gateway key allows
#   .\claude-switch.ps1 cleaner-sub          # Cleaner gateway, your claude.ai subscription
#   .\claude-switch.ps1 status               # show current mode without changing
#
# Optional parameters:
#   -ProjectPath <path>   # path to the project (default: this .claude/ or cwd/.claude)
#   -SeedPermissions      # ALSO write a default `permissions` block when the
#                         # target settings.local.json has none yet. Off by
#                         # default: switching an LLM backend has nothing to do
#                         # with what commands Claude Code may run unattended,
#                         # and the block below allows Bash/PowerShell with no
#                         # prompt. Existing permissions are never touched.
#   -KeyHelper            # keep the key OUT of settings.local.json. Instead of
#                         # the key's VALUE in `env`, write a top-level
#                         # `apiKeyHelper` command that prints it on demand:
#                         #   powershell -NoProfile -File <dir>\get-key.ps1 DEEPSEEK_KEY
#                         # Claude Code runs it and uses stdout as the credential,
#                         # so the secret stays in the one .env and never lands in
#                         # a file inside the project working tree. No effect for
#                         # `anthropic` / `ollama` (no provider key involved).
#                         # Refused for `cleaner-sub`: its custom header needs
#                         # the key in the file; apiKeyHelper replaces OAuth.
#   -AllowInsecureHttp    # permit plaintext http:// to a NON-loopback ollama/ccr
#                         # host. Off by default: loopback uses http://, any remote
#                         # host uses https:// unless this switch is given (loud warn).
#                         # CCR_HOST / OLLAMA_HOST accept host:port, [ipv6]:port, or
#                         # a bare IPv6 literal; port must be 1..65535.
#
# Config (set in process/user env or in the .env next to this script):
#   DEEPSEEK_KEY           — DeepSeek direct (PAYG, https://platform.deepseek.com)
#   MINIMAX_API_KEY        — MiniMax direct (https://api.minimax.io)
#   OPENCODE_GO_API_KEY    — OpenCode Go subscription
#   CCR_API_KEY            — Claude Code Router shared secret (if you use CCR)
#   CCR_HOST               — host:port of your CCR proxy (default 127.0.0.1:3456)
#   OLLAMA_HOST            — host:port of your Ollama server (default 127.0.0.1:11434)
#   CLEANER_URL            — address of a Cleaner instance, https://host:port
#   CLEANER_KEY            — Cleaner gateway key (ck_…) with model access
#   CLEANER_CA_FILE        — path to the Cleaner certificate (self-signed) for Node
#   CLEANER_MODEL          — model the gateway key allows (or pass it as <model>)
#
# After switching: reload the VS Code window
#   Ctrl+Shift+P → Developer: Reload Window
# env vars are read only at process start.

param(
    [Parameter(Position=0)]
    [ValidateSet("menu","status","anthropic","minimax","opencode","ollama","deepseek","ccr","cleaner","cleaner-sub")]
    [string]$Mode = "menu",

    [Parameter(Position=1)]
    [string]$Model = $null,

    [string]$ProjectPath = $null,

    # Seed the default permissions block into a settings.local.json that has none.
    # Opt-in: see $STANDARD_PERMISSIONS below for what it grants.
    [switch]$SeedPermissions,

    # Allow plaintext http:// to a NON-loopback backend. Off by default: a remote
    # host:port would otherwise send the Bearer key, prompts and code in the clear.
    [switch]$AllowInsecureHttp,

    # Write an `apiKeyHelper` command instead of the key itself. See the header.
    [switch]$KeyHelper,

    [switch]$Preview
)

$ErrorActionPreference = "Stop"

# ─────────────────────────────────────────────────────────────────────────────
# Env loader. Order: process env > user env > <script-dir>/.env > <config root>/.env
# (the canonical bundle .env, shared with the cron pipeline). The config root is
# CLAUDE_CONFIG_DIR when set, else ~/.claude — where the installers put it.
# ─────────────────────────────────────────────────────────────────────────────
# The parser lives in scripts/lib/dotenv.ps1 — one implementation shared with
# every other PowerShell script here, matched to the bash, Python and VBScript
# ones. This file used to carry a FOURTH copy that handled `export `, quoting,
# a BOM and CRLF differently from all three.
#
# In the checkout the library is lib/ next to this script. A deployed copy sits
# in the pipeline root, where install.ps1 puts the library at cron/lib/. A copy
# placed anywhere else by hand has neither, so a self-contained fallback stays
# for that case.
$script:_dotEnvLib = @((Join-Path $PSScriptRoot 'lib/dotenv.ps1'), (Join-Path $PSScriptRoot 'cron/lib/dotenv.ps1')) |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($script:_dotEnvLib) { . $script:_dotEnvLib }

function Read-DotEnvValue([string]$envFile, [string]$name) {
    if (-not (Test-Path $envFile)) { return $null }
    if (Get-Command Get-DotEnvValue -ErrorAction SilentlyContinue) {
        return Get-DotEnvValue -Path $envFile -Name $name
    }
    $line = Get-Content $envFile -Encoding UTF8 | Where-Object { $_ -match "^\s*(export\s+)?$name\s*=" } | Select-Object -First 1
    if ($line) {
        $v = ($line -replace "^\s*(export\s+)?$name\s*=", "").Trim().Trim('"').Trim("'")
        if ($v) { return $v }
    }
    return $null
}

function Get-EnvVar($name) {
    $v = [Environment]::GetEnvironmentVariable($name, "Process")
    if (-not $v) { $v = [Environment]::GetEnvironmentVariable($name, "User") }
    if (-not $v) { $v = Read-DotEnvValue (Join-Path $PSScriptRoot ".env") $name }
    if (-not $v) {
        $configRoot = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
        $v = Read-DotEnvValue (Join-Path $configRoot ".env") $name
    }
    return $v
}

# ─────────────────────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────────────────────
function Split-HostPort([string]$value, [string]$varName, [int]$defaultPort) {
    # Bracket-aware host:port parser. Handles:
    #   [::1]:3456 / [2001:db8::1]:8080  -> host without brackets, explicit port
    #   [::1]                            -> bracketed IPv6, default port
    #   ::1 / 2001:db8::1                -> bare IPv6 (>=2 colons, no bracket)  -> default port
    #   127.0.0.1:3456 / host:3456       -> IPv4/hostname + port
    #   127.0.0.1 / host                 -> IPv4/hostname, default port
    # THROWS on a malformed value instead of exiting: switching to that backend
    # still ends with exit 2 (Set-CCR / Set-Ollama), but `status` and the menu
    # only need to say the value is broken — see Get-CcrHostPort.
    $value = $value.Trim()
    $h = $null
    $p = $null

    if ($value.StartsWith("[")) {
        $close = $value.IndexOf("]")
        if ($close -lt 0) { throw "$varName has '[' without ']' (got '$value')." }
        $h = $value.Substring(1, $close - 1)
        $rest = $value.Substring($close + 1)
        if ($rest.StartsWith(":")) { $p = $rest.Substring(1) }
        elseif ($rest -ne "")      { throw "$varName malformed after ']' (got '$value')." }
    }
    elseif (($value.ToCharArray() | Where-Object { $_ -eq ':' } | Measure-Object).Count -ge 2) {
        # Two or more colons and no brackets => bare IPv6 literal, no port given.
        # Only if it parses as one: a typo like 127.0.0.1:3456:1 has two colons
        # too, and was taken as a host, giving the URL [127.0.0.1:3456:1]:3456.
        $ip = $null
        if (-not [System.Net.IPAddress]::TryParse($value, [ref]$ip) -or
            $ip.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetworkV6) {
            throw "$varName malformed - two or more ':' but not an IPv6 address; bracket an IPv6 host with a port as [addr]:port (got '$value')."
        }
        $h = $value
    }
    else {
        $idx = $value.LastIndexOf(":")
        if ($idx -lt 0) { $h = $value }
        else { $h = $value.Substring(0, $idx); $p = $value.Substring($idx + 1) }
    }

    if ([string]::IsNullOrEmpty($h)) { throw "$varName has empty host (got '$value')." }
    if ($null -eq $p -or $p -eq "") { return @($h, $defaultPort) }

    $port = 0
    if (-not [int]::TryParse($p, [ref]$port) -or $port -lt 1 -or $port -gt 65535) {
        throw "$varName port must be 1..65535 (got '$value')."
    }
    return @($h, $port)
}

function Test-IsLoopbackHost([string]$h) {
    # Recognise loopback so plaintext http:// is only ever used locally.
    if ([string]::IsNullOrWhiteSpace($h)) { return $false }
    $hl = $h.Trim().Trim('[',']').ToLower()
    if ($hl -eq "localhost" -or $hl -eq "::1") { return $true }
    $ip = $null
    if ([System.Net.IPAddress]::TryParse($hl, [ref]$ip)) {
        return [System.Net.IPAddress]::IsLoopback($ip)
    }
    return $false
}

function New-BackendUrl([string]$h, [int]$port, [string]$varName) {
    # Build the base URL, enforcing transport policy:
    #   loopback host        -> http:// is fine (never leaves the machine)
    #   non-loopback + https  (default for remote)
    #   non-loopback + http   ONLY with -AllowInsecureHttp (loud warning)
    # IPv6 literals are re-bracketed for the URL authority.
    $isLoopback = Test-IsLoopbackHost $h
    $authorityHost = $h
    if ($h.Contains(":") -and -not $h.StartsWith("[")) { $authorityHost = "[$h]" }  # bare IPv6 -> bracket

    if ($isLoopback) {
        return "http://${authorityHost}:${port}"
    }
    if ($AllowInsecureHttp) {
        Write-Host "WARN: $varName is remote and -AllowInsecureHttp is set — key/prompts/code will go in PLAINTEXT to $authorityHost." -ForegroundColor Red
        return "http://${authorityHost}:${port}"
    }
    return "https://${authorityHost}:${port}"
}

# Parsed LAZILY, and a malformed value throws. Parsed eagerly with `exit 2`, a
# typo in CCR_HOST killed `claude-switch.ps1 status` — a read-only command that
# has nothing to do with CCR — before it could print anything, and OLLAMA_HOST,
# still parsed at the top of the script, kept doing exactly that. Only a switch
# TO that backend treats it as fatal now.
$script:_ccrHost = $null
$script:_ccrPort = $null
function Get-CcrHostPort {
    if ($null -ne $script:_ccrHost) { return @($script:_ccrHost, $script:_ccrPort) }
    $hp = Get-EnvVar "CCR_HOST"
    if (-not $hp) { $hp = "127.0.0.1:3456" }
    $script:_ccrHost, $script:_ccrPort = Split-HostPort $hp "CCR_HOST" 3456
    return @($script:_ccrHost, $script:_ccrPort)
}

# Ollama (local or LAN). Host:port from OLLAMA_HOST env (default 127.0.0.1:11434).
$script:_ollamaHost = $null
$script:_ollamaPort = $null
function Get-OllamaHostPort {
    if ($null -ne $script:_ollamaHost) { return @($script:_ollamaHost, $script:_ollamaPort) }
    $hp = Get-EnvVar "OLLAMA_HOST"
    if (-not $hp) { $hp = "127.0.0.1:11434" }
    $script:_ollamaHost, $script:_ollamaPort = Split-HostPort $hp "OLLAMA_HOST" 11434
    return @($script:_ollamaHost, $script:_ollamaPort)
}

function Test-SamePath([string]$a, [string]$b) {
    if (-not $a -or -not $b) { return $false }
    try {
        $ra = [System.IO.Path]::GetFullPath($a).TrimEnd('\', '/')
        $rb = [System.IO.Path]::GetFullPath($b).TrimEnd('\', '/')
        return $ra.Equals($rb, [System.StringComparison]::OrdinalIgnoreCase)
    } catch { return $false }
}

# The GLOBAL Claude Code config dir. It is also named `.claude`, so the
# "am I deployed inside a project?" test below must exclude it explicitly: the
# installer puts a durable copy of this script there, and the leaf-name check
# alone made that copy write %USERPROFILE%\.claude\settings.local.json instead
# of the settings of the project the user is actually in.
$globalClaudeHome = $env:CLAUDE_CONFIG_DIR
if (-not $globalClaudeHome) { $globalClaudeHome = Join-Path $HOME ".claude" }

if ($ProjectPath) {
    # ABSOLUTE. `git -C <dir> ls-files -- <pathspec>` resolves the pathspec
    # RELATIVE TO <dir>, so a relative -ProjectPath produced a pathspec that
    # matched nothing: `ls-files --error-unmatch` said "not tracked",
    # `check-ignore` said "not ignored", and the API key was written into a file
    # that could well have been in the index. The one check standing between a
    # key and a commit failed OPEN on an ordinary relative path.
    try { $ProjectPath = [System.IO.Path]::GetFullPath($ProjectPath) } catch { }
    $settingsDir = Join-Path $ProjectPath ".claude"
} elseif ((Split-Path -Leaf $PSScriptRoot) -eq ".claude" -and
          -not (Test-SamePath $PSScriptRoot $globalClaudeHome)) {
    # Per-project deployment: this script lives in <project>/.claude/ and
    # switches its own project's settings.local.json (sitting next to it).
    $settingsDir = $PSScriptRoot
} else {
    # Otherwise write into <cwd>/.claude/ — the project the user is working in.
    $settingsDir = Join-Path (Get-Location).Path ".claude"
}
$settingsPath = Join-Path $settingsDir "settings.local.json"
# NOTE: $settingsDir is created lazily, only once we know we will write
# (after the "status" branch returns). Reading the current mode tolerates a
# missing dir/file, so "status" stays a true read-only, no-side-effect command.

# OPTIONAL default permissions block, written only with -SeedPermissions.
# WARNING: "Bash(*)" / "PowerShell(*)" allow arbitrary command execution with
# no prompt. This is convenient on a single-user trusted machine but is a
# footgun on shared or public setups — narrow this allowlist (and add a deny
# list) before reusing it elsewhere.
# It is NOT written by default: choosing an LLM backend must not, as a side
# effect, widen what Claude Code is allowed to run unattended in that project.
$STANDARD_PERMISSIONS = [pscustomobject]@{
    allow = @(
        "Bash",
        "Bash(*)",
        "PowerShell",
        "PowerShell(*)",
        "WebFetch",
        "WebFetch(*)",
        "WebSearch",
        "Read",
        "Write",
        "Edit",
        "MultiEdit",
        "LS",
        "Glob",
        "Grep",
        "mcp__context7__resolve-library-id",
        "mcp__context7__query-docs",
        "mcp__exa__web_search_exa",
        "mcp__exa__crawling_exa",
        "mcp__exa__web_fetch_exa",
        "Skill(systematic-debugging)",
        "Skill(systematic-debugging:*)",
        "Skill(superpowers:*)",
        "Skill(executing-plans)",
        "Skill(executing-plans:*)",
        "Skill(code-review-ext)",
        "Skill(code-review-ext:*)"
    )
}

# CCR-routable models (order ≈ reliability + quality; adapt to your routes)
$CCR_MODELS = @(
    "deepseek-v4-flash", "deepseek-v4-pro",
    "minimax-m3",
    "glm-5.3",
    "kimi-k2.7-code",
    "mimo-v2.5-pro", "mimo-v2.5",
    "qwen3.7-plus"
)

$DEEPSEEK_MODELS = @("deepseek-v4-flash", "deepseek-v4-pro")
# --- MiniMax direct (api.minimax.io/anthropic) — M3 current, M2.7 legacy ---
$MINIMAX_DIRECT_MODELS = @("MiniMax-M3", "MiniMax-M2.7")

# --- OpenCode Go direct (Anthropic /v1/messages surface) — messages-reachable models ---
$OPENCODE_DIRECT_MODELS = @("minimax-m3", "qwen3.7-max")

# Ollama (local or LAN) — host:port comes from Get-OllamaHostPort above.
# Ollama serves the Anthropic /v1/messages API natively, so Claude Code talks to
# it directly — no proxy needed. Adjust OLLAMA_MODELS to the models you've pulled.
$OLLAMA_MODELS = @("gemma4:12b")

# Request timeout written into every backend env block. Default 3000000 ms (50 min)
# suits slow self-hosted / proxied models; override via API_TIMEOUT_MS env if you
# want a tighter ceiling. Kept high by default so long generations don't get cut off.
$apiTimeoutMs = Get-EnvVar "API_TIMEOUT_MS"
if ([string]::IsNullOrWhiteSpace($apiTimeoutMs)) { $apiTimeoutMs = "3000000" }

# ─────────────────────────────────────────────────────────────────────────────
# JSON helpers (PS 5.1 ConvertTo-Json mis-indents — roll our own)
# ─────────────────────────────────────────────────────────────────────────────
function Read-Settings {
    if (-not (Test-Path -LiteralPath $settingsPath)) { return [pscustomobject]@{} }
    try {
        $raw = Get-Content -LiteralPath $settingsPath -Raw -Encoding UTF8
        if ($raw -notmatch '^\s*\{') { throw "Expected a JSON object" }
        return $raw | ConvertFrom-Json -ErrorAction Stop
    } catch {
        # Parser errors can quote file contents, including provider credentials.
        Write-Warning "Cannot read '$settingsPath' as a JSON object. Repair it or restore a valid '$settingsPath.bak' before switching."
        return $null
    }
}

function Format-JsonString([string]$s) {
    # JSON string escaping used for BOTH values and property NAMES (an unescaped
    # key like `bad"key` would otherwise produce invalid settings.local.json).
    $s = $s.Replace('\','\\').Replace('"','\"').Replace("`b",'\b').Replace("`f",'\f').Replace("`n",'\n').Replace("`r",'\r').Replace("`t",'\t')
    # Escape any remaining control chars U+0000..U+001F as \uXXXX per the JSON
    # spec. Runs AFTER Replace('\') so the new \u sequences are not double-escaped.
    $s = [regex]::Replace($s, '[\x00-\x1f]', { param($m) '\u{0:x4}' -f [int][char]$m.Value[0] })
    return '"' + $s + '"'
}

function Format-JsonValue($obj, [int]$depth) {
    $indent      = "  " * $depth
    $childIndent = "  " * ($depth + 1)

    if ($null -eq $obj) { return "null" }
    if ($obj -is [bool])   { if ($obj) { return "true" } else { return "false" } }
    if ($obj -is [int] -or $obj -is [long] -or $obj -is [double] -or $obj -is [decimal]) {
        return $obj.ToString([System.Globalization.CultureInfo]::InvariantCulture)
    }
    if ($obj -is [string]) {
        return Format-JsonString $obj
    }
    if ($obj -is [array] -or $obj -is [System.Collections.IList]) {
        if ($obj.Count -eq 0) { return "[]" }
        $parts = foreach ($item in $obj) { $childIndent + (Format-JsonValue $item ($depth + 1)) }
        return "[`n" + ($parts -join ",`n") + "`n" + $indent + "]"
    }
    if ($obj -is [System.Collections.IDictionary]) {
        $keys = @($obj.Keys)
        if ($keys.Count -eq 0) { return "{}" }
        $parts = foreach ($k in $keys) {
            $v = Format-JsonValue $obj[$k] ($depth + 1)
            $childIndent + (Format-JsonString ([string]$k)) + ': ' + $v
        }
        return "{`n" + ($parts -join ",`n") + "`n" + $indent + "}"
    }
    if ($obj -is [psobject]) {
        $props = @($obj.PSObject.Properties)
        if ($props.Count -eq 0) { return "{}" }
        $parts = foreach ($p in $props) {
            $v = Format-JsonValue $p.Value ($depth + 1)
            $childIndent + (Format-JsonString ([string]$p.Name)) + ': ' + $v
        }
        return "{`n" + ($parts -join ",`n") + "`n" + $indent + "}"
    }
    return Format-JsonString ($obj.ToString())
}

function Save-Settings($obj, [switch]$NoBackup) {
    $json = Format-JsonValue $obj 0
    $enc  = [System.Text.UTF8Encoding]::new($false)
    # Atomic replace: write a temp file, back up the current file, then move temp
    # into place. A crash mid-write can't leave a half-written settings.local.json.
    # -NoBackup: the switch to `anthropic` exists to get a provider key OUT of the
    # project, and the file being replaced is exactly the one that holds it.
    $tmp = $settingsPath + ".tmp"
    [System.IO.File]::WriteAllText($tmp, $json, $enc)
    if ((Test-Path $settingsPath) -and -not $NoBackup) {
        Copy-Item -LiteralPath $settingsPath -Destination ($settingsPath + ".bak") -Force
    }
    # Move-Item -Force replaces the destination; on failure the temp is cleaned up.
    try {
        Move-Item -LiteralPath $tmp -Destination $settingsPath -Force
    } catch {
        if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
        throw
    }
    Write-Host "Saved:  $settingsPath" -ForegroundColor DarkGray
}

function Get-CurrentMode($obj) {
    if ($obj.PSObject.Properties.Match("env").Count -eq 0) { return "anthropic (no env override)" }
    $envObj = $obj.env
    if ($null -eq $envObj) { return "anthropic (env=null)" }
    if ($envObj.PSObject.Properties.Match("ANTHROPIC_BASE_URL").Count -eq 0) {
        return "anthropic (env exists, no BASE_URL)"
    }
    $url = $envObj.ANTHROPIC_BASE_URL
    $modelStr = ""
    if ($envObj.PSObject.Properties.Match("ANTHROPIC_MODEL").Count -gt 0) {
        $modelStr = " → $($envObj.ANTHROPIC_MODEL)"
    }
    # A malformed CCR_HOST / OLLAMA_HOST gives nothing to match against, but it
    # must not end a read-only command: the URL falls through to `custom`, which
    # still shows it.
    # End the authority at a path, query, fragment or the end of the URL.
    # Without a boundary the port was matched as a plain
    # SUBSTRING, so with CCR_PORT=3456 a URL on port 34567 read as `ccr` — and
    # status/menu named a backend the user is not on. Same for ollama.
    # A Cleaner gateway is known by its path, whatever host it runs on — checked
    # first: on loopback its port could also be the one CCR or Ollama uses. The
    # subscription mode carries the gateway key in its own header.
    if ($url -match "/agent/anthropic/?$") {
        $headers = ""
        if ($envObj.PSObject.Properties.Match("ANTHROPIC_CUSTOM_HEADERS").Count -gt 0) { $headers = [string]$envObj.ANTHROPIC_CUSTOM_HEADERS }
        if ($headers -match "(?im)^\s*X-Cleaner-Key\s*:") { return "cleaner-sub  ($url)" }
        return "cleaner$modelStr  ($url)"
    }
    $portEnd = '(?=[/?#]|$)'
    # The host as New-BackendUrl writes it into the URL: an IPv6 literal in
    # brackets. Matched bare, `::1:11434` never met `[::1]:11434` (the `]` sits
    # between them), and an IPv6 backend always read as `custom`.
    function ConvertTo-AuthorityPattern([string]$h) {
        if ($h.Contains(":")) { return [regex]::Escape("[$h]") }
        return [regex]::Escape($h)
    }
    try {
        $ccrHost, $ccrPort = Get-CcrHostPort
        $ccrPattern = "^https?://(127\.0\.0\.1|localhost|$(ConvertTo-AuthorityPattern $ccrHost)):$ccrPort$portEnd"
        if ($url -match $ccrPattern) { return "ccr$modelStr  ($url)" }
    } catch { }
    try {
        $ollamaHost, $ollamaPort = Get-OllamaHostPort
        if ($url -match "^https?://$(ConvertTo-AuthorityPattern $ollamaHost):$ollamaPort$portEnd") { return "ollama-local$modelStr  ($url)" }
    } catch { }
    if ($url -match "opencode\.ai")         { return "opencode-direct$modelStr  ($url)" }
    if ($url -match "minimax\.io|minimaxi") { return "minimax-direct$modelStr  ($url)" }
    if ($url -match "api\.deepseek\.com")   { return "deepseek-direct$modelStr  ($url)" }
    return "custom$modelStr  ($url)"
}

function Set-Permissions($obj) {
    # Seed the default block ONLY when asked for AND when no permissions exist
    # yet. Claude Code appends "Always allow" grants (and any deny/ask lists) to
    # settings.local.json — overwriting the block on every backend switch
    # would silently destroy what the user has accumulated.
    if (-not $SeedPermissions) { return $obj }
    if ($obj.PSObject.Properties.Match("permissions").Count -eq 0) {
        Write-Host "Seeding the default permissions block (-SeedPermissions): allows Bash/PowerShell with no prompt." -ForegroundColor Yellow
        $obj | Add-Member -NotePropertyName "permissions" -NotePropertyValue $STANDARD_PERMISSIONS -Force
    }
    return $obj
}

# The env keys this switcher OWNS — the union of everything the Set-* mode
# functions below write. Anything else inside `env` belongs to the project and
# must survive a backend switch untouched.
$SWITCHER_ENV_KEYS = @(
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
    "DISABLE_TELEMETRY",
    "DISABLE_COST_WARNINGS",
    "API_TIMEOUT_MS",
    "NODE_EXTRA_CA_CERTS",
    "CLAUDE_CODE_ATTRIBUTION_HEADER",
    "ANTHROPIC_CUSTOM_HEADERS"
)

# ─────────────────────────────────────────────────────────────────────────────
# -KeyHelper: the key stays in .env, settings.local.json gets a command
# ─────────────────────────────────────────────────────────────────────────────
# Claude Code's `apiKeyHelper` setting names a command and uses its stdout as
# the credential. With -KeyHelper the switcher writes that command plus the
# VARIABLE NAME instead of the key, and drops ANTHROPIC_API_KEY /
# ANTHROPIC_AUTH_TOKEN from `env` — so a plaintext third-party key never enters
# a file that lives inside the user's working tree (which is also why
# Assert-SettingsGitSafe exists: this removes the thing it guards).
#
# The switcher OWNS the top-level `apiKeyHelper` key the same way it owns
# $SWITCHER_ENV_KEYS: WITHOUT -KeyHelper a helper left by an earlier run would
# keep answering for a backend that is no longer selected, so it is removed.
# Both objects are PSObjects and are mutated in place — the callers already hold
# the references they pass in.
function Set-KeyHelper($obj, $envObj, [string]$varName) {
    if (-not $KeyHelper) {
        if ($obj.PSObject.Properties.Match("apiKeyHelper").Count -gt 0) {
            $obj.PSObject.Properties.Remove("apiKeyHelper")
        }
        return
    }
    foreach ($k in @("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")) {
        if ($envObj.PSObject.Properties.Match($k).Count -gt 0) {
            $envObj.PSObject.Properties.Remove($k)
        }
    }
    $helper = Join-Path $PSScriptRoot "get-key.ps1"
    if (-not (Test-Path $helper)) {
        Write-Host "WARN: $helper does not exist — Claude Code will run the command and get no key." -ForegroundColor Yellow
        Write-Host "      Copy scripts/get-key.ps1 next to this script, or switch without -KeyHelper." -ForegroundColor DarkYellow
    }
    $cmd = "powershell -NoProfile -File `"$helper`" $varName"
    $obj | Add-Member -NotePropertyName "apiKeyHelper" -NotePropertyValue $cmd -Force
    Write-Host "Key: apiKeyHelper -> $cmd (the key stays in .env)" -ForegroundColor DarkGray
}

function Set-Env($obj, $envObj) {
    # Merge, never replace: overwrite only the keys we own, drop the owned keys
    # this mode does not set (e.g. ANTHROPIC_API_KEY when switching to a Bearer
    # backend), and leave every foreign key exactly where it was.
    $envCur = $null
    if ($obj.PSObject.Properties.Match("env").Count -gt 0) { $envCur = $obj.env }
    if ($null -eq $envCur) { $envCur = [pscustomobject]@{} }

    foreach ($k in $SWITCHER_ENV_KEYS) {
        if ($envCur.PSObject.Properties.Match($k).Count -gt 0 -and
            $envObj.PSObject.Properties.Match($k).Count -eq 0) {
            $envCur.PSObject.Properties.Remove($k)
        }
    }
    foreach ($p in $envObj.PSObject.Properties) {
        $envCur | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value -Force
    }

    if ($obj.PSObject.Properties.Match("env").Count -gt 0) {
        $obj.env = $envCur
    } else {
        $obj | Add-Member -NotePropertyName "env" -NotePropertyValue $envCur -Force
    }
    return $obj
}

function Clear-Env($obj) {
    # Remove only the keys we own. The `env` property itself goes away only when
    # nothing is left in it — otherwise foreign keys would be destroyed.
    if ($obj.PSObject.Properties.Match("env").Count -eq 0) { return $obj }
    $envCur = $obj.env
    if ($null -eq $envCur) {
        $obj.PSObject.Properties.Remove("env")
        return $obj
    }
    foreach ($k in $SWITCHER_ENV_KEYS) {
        if ($envCur.PSObject.Properties.Match($k).Count -gt 0) {
            $envCur.PSObject.Properties.Remove($k)
        }
    }
    if (@($envCur.PSObject.Properties).Count -eq 0) {
        $obj.PSObject.Properties.Remove("env")
    }
    return $obj
}

function Require-Key([string[]]$names) {
    # Accept one or more env var names (first non-empty wins) so callers can
    # support aliases, e.g. OPENCODE_GO_API_KEY / OPENCODE_GO_KEY.
    foreach ($n in $names) {
        $k = Get-EnvVar $n
        if ($k) { return $k }
    }
    if ($Preview) { return "<configured key>" }
    Write-Host "ERROR: env var '$($names -join ' / ')' not set." -ForegroundColor Red
    Write-Host "Set it in your environment, in a .env next to this script, or in ~/.claude/.env (CLAUDE_CONFIG_DIR/.env when that is set)" -ForegroundColor DarkYellow
    Write-Host "See config/llm-providers.example.env for the full list." -ForegroundColor DarkYellow
    exit 2
}

function Invoke-GitQuiet([string[]]$gitArgs) {
    # Run git, discard all output, return its exit code. $ErrorActionPreference is
    # relaxed locally: under "Stop" PS 5.1 turns a native command's stderr into a
    # terminating error, and git writes to stderr on perfectly expected misses.
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & git @gitArgs 2>&1 | Out-Null
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Get-GitOutput([string[]]$gitArgs) {
    # First line of git's stdout, or $null if git failed. Same stderr caveat.
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = & git @gitArgs 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        return ($out | Select-Object -First 1)
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Assert-SettingsGitSafe([string]$targetPath = $settingsPath) {
    # $targetPath is about to hold (or already holds) a REAL API key. Claude Code
    # usually ignores local settings, but a tracked or hand-created file is a live
    # leak path into the user's repo — so verify instead of assuming.
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Host "WARN: git not found — cannot verify that $targetPath is git-ignored." -ForegroundColor Yellow
        return
    }
    if ((Invoke-GitQuiet @("-C", $settingsDir, "rev-parse", "--git-dir")) -ne 0) {
        return  # not a git repo at all — nothing to protect
    }

    # $targetPath is already absolute (see the -ProjectPath normalisation
    # above), which is what makes these pathspecs mean what they say.
    if ((Invoke-GitQuiet @("-C", $settingsDir, "ls-files", "--error-unmatch", "--", $targetPath)) -eq 0) {
        Write-Host ""
        Write-Host "ERROR: $targetPath is TRACKED by git." -ForegroundColor Red
        Write-Host "Writing the API key there would commit it. Config NOT changed." -ForegroundColor Red
        Write-Host "Fix: git rm --cached -- `"$targetPath`", add it to .gitignore, then re-run." -ForegroundColor DarkYellow
        exit 3
    }

    if ((Invoke-GitQuiet @("-C", $settingsDir, "check-ignore", "-q", "--", $targetPath)) -eq 0) {
        return  # already ignored — good
    }

    # Untracked but not ignored: a plain `git add .` would stage the key. Exclude
    # it locally (.git/info/exclude), which never touches the repo's own
    # .gitignore and so is safe in a repo we don't own.
    $gitDir = Get-GitOutput @("-C", $settingsDir, "rev-parse", "--absolute-git-dir")
    $prefix = Get-GitOutput @("-C", $settingsDir, "rev-parse", "--show-prefix")
    if (-not $gitDir) {
        Write-Host "WARN: $targetPath is not git-ignored and .git could not be located." -ForegroundColor Yellow
        return
    }
    $rel = "/" + $prefix + (Split-Path -Leaf $targetPath)

    $excludePath = Join-Path $gitDir "info\exclude"
    $excludeDir  = Split-Path -Parent $excludePath
    if (-not (Test-Path $excludeDir)) { New-Item -ItemType Directory -Path $excludeDir -Force | Out-Null }

    $lines = @()
    $lead  = ""
    if (Test-Path $excludePath) {
        $cur = [System.IO.File]::ReadAllText($excludePath)
        $lines = $cur -split "`r?`n"
        if ($cur -and -not $cur.EndsWith("`n")) { $lead = "`n" }
    }
    if ($lines -notcontains $rel) {
        [System.IO.File]::AppendAllText($excludePath, $lead + $rel + "`n", [System.Text.UTF8Encoding]::new($false))
        Write-Host "NOTE: '$rel' was not git-ignored — added it to $excludePath" -ForegroundColor Yellow
    }
}

function Test-TcpPort([string]$targetHost, [int]$port, [int]$timeoutMs = 3000) {
    # TCP probe: is host:port open? The socket is always closed (finally), even
    # when BeginConnect/WaitOne throws. Replaces three duplicated inline probes.
    $tcp = $null
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $iar = $tcp.BeginConnect($targetHost, $port, $null, $null)
        if ($iar.AsyncWaitHandle.WaitOne($timeoutMs, $false) -and $tcp.Connected) {
            $tcp.EndConnect($iar)
            return $true
        }
        return $false
    } catch {
        return $false
    } finally {
        if ($tcp) { $tcp.Close() }
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# Mode setters
# ─────────────────────────────────────────────────────────────────────────────
function Set-Anthropic($obj) {
    $obj = Clear-Env $obj
    # The `.bak` Save-Settings leaves behind holds EARLIER settings — and those
    # are the ones that carried a third-party API key in plaintext. Switching
    # back to Anthropic looked like "the key is gone from this project"; the key
    # sat in settings.local.json.bak indefinitely, and `.bak` is not in anybody's
    # .gitignore. The stale backup goes here, and the save for this mode writes
    # no new one (-NoBackup): it used to copy the key-bearing file straight back
    # into `.bak` a moment after this removal, right under the message saying
    # it was gone.
    $bak = $settingsPath + ".bak"
    if (-not $Preview -and (Test-Path $bak)) {
        try {
            Remove-Item -LiteralPath $bak -Force
            Write-Host "Removed: $bak (a backup of earlier settings, which can hold a provider key)" -ForegroundColor DarkGray
        } catch {
            Write-Host "WARN: could not remove $bak — it may still contain an earlier provider key." -ForegroundColor Yellow
        }
    }
    Write-Host "Mode: Anthropic (Claude default — no env override)" -ForegroundColor Green
    return $obj
}

function Set-Minimax($obj, [string]$modelName) {
    $key = Require-Key "MINIMAX_API_KEY"
    $envObj = [pscustomobject]@{
        ANTHROPIC_AUTH_TOKEN                     = $key
        ANTHROPIC_BASE_URL                       = "https://api.minimax.io/anthropic"
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Write-Host "Mode: MiniMax-direct → $modelName (api.minimax.io/anthropic, key loaded)" -ForegroundColor Green
    Set-KeyHelper $obj $envObj "MINIMAX_API_KEY"
    return Set-Env $obj $envObj
}

function Set-OpencodeDirect($obj, [string]$modelName) {
    $key = Require-Key @("OPENCODE_GO_API_KEY", "OPENCODE_GO_KEY")
    # OpenCode Go Anthropic endpoint expects x-api-key (ANTHROPIC_API_KEY), not Bearer.
    # Reachable via /v1/messages (Anthropic surface): minimax-m3, qwen3.7-max.
    # NOTE: qwen3.7-max is messages-only on OCG — it 401s on the OpenAI-compat
    # /chat/completions (oa-compat), so it works HERE but not via CCR.
    $envObj = [pscustomobject]@{
        ANTHROPIC_API_KEY                        = $key
        ANTHROPIC_BASE_URL                       = "https://opencode.ai/zen/go/v1"
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Write-Host "Mode: OpenCode-direct → $modelName (opencode.ai/zen/go/v1, key loaded)" -ForegroundColor Green
    Set-KeyHelper $obj $envObj "OPENCODE_GO_API_KEY"
    return Set-Env $obj $envObj
}

function Set-DeepseekDirect($obj, [string]$modelName) {
    $key = Require-Key "DEEPSEEK_KEY"
    # DeepSeek Anthropic endpoint: https://api.deepseek.com/anthropic.
    # IMPORTANT: use ANTHROPIC_AUTH_TOKEN (Bearer), not ANTHROPIC_API_KEY
    # (x-api-key). If you have an Anthropic OAuth session in .credentials.json,
    # Claude Code prefers that over ANTHROPIC_API_KEY env -> 401 with a foreign
    # key. ANTHROPIC_AUTH_TOKEN overrides stored OAuth and is sent as
    # `Authorization: Bearer <key>`. DeepSeek accepts both header styles, so
    # Bearer works identically to x-api-key.
    $envObj = [pscustomobject]@{
        ANTHROPIC_AUTH_TOKEN                     = $key
        ANTHROPIC_BASE_URL                       = "https://api.deepseek.com/anthropic"
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Write-Host "Mode: DeepSeek-direct → $modelName (api.deepseek.com/anthropic, key loaded)" -ForegroundColor Green
    Set-KeyHelper $obj $envObj "DEEPSEEK_KEY"
    return Set-Env $obj $envObj
}

function Get-CleanerUri {
    # CLEANER_URL checked once for both gateway modes; exits 2 before anything is
    # written when it is missing, malformed or plain http:// to a remote host.
    $url = Get-EnvVar "CLEANER_URL"
    if (-not $url) {
        Write-Host "ERROR: env var 'CLEANER_URL' not set (the Cleaner address, https://host:port)." -ForegroundColor Red
        exit 2
    }
    $uri = $null
    if (-not [Uri]::TryCreate($url.Trim(), [UriKind]::Absolute, [ref]$uri) -or $uri.Scheme -notin @("https", "http")) {
        Write-Host "ERROR: CLEANER_URL must look like https://host:port (got '$url')." -ForegroundColor Red
        exit 2
    }
    if ($uri.Scheme -eq "http" -and -not (Test-IsLoopbackHost $uri.Host)) {
        if (-not $AllowInsecureHttp) {
            Write-Host "ERROR: CLEANER_URL is plain http:// to a remote host — the gateway key and your code would go in the clear. Use https://, or pass -AllowInsecureHttp." -ForegroundColor Red
            exit 2
        }
        Write-Host "WARN: CLEANER_URL is remote and -AllowInsecureHttp is set — key/prompts/code will go in PLAINTEXT." -ForegroundColor Red
    }
    return $uri
}

function Add-CleanerCa($envObj, $uri) {
    # The Cleaner certificate is self-signed: Node trusts it through
    # NODE_EXTRA_CA_CERTS — never by switching TLS checks off.
    $ca = Get-EnvVar "CLEANER_CA_FILE"
    if ($ca) {
        $envObj | Add-Member -NotePropertyName "NODE_EXTRA_CA_CERTS" -NotePropertyValue $ca
    } elseif ($uri.Scheme -eq "https") {
        Write-Host "WARN: CLEANER_CA_FILE not set — Claude Code will reject a self-signed Cleaner certificate." -ForegroundColor Yellow
    }
}

function Set-Cleaner($obj, [string]$modelName) {
    # Cleaner gateway: the provider behind it sees every request with sensitive
    # values replaced, and the answer — text and tool calls — comes back with
    # the real values. The key is a Cleaner gateway key (ck_…) with model access,
    # sent as Bearer like DEEPSEEK_KEY; the provider key stays inside Cleaner.
    $uri = Get-CleanerUri
    $key = Require-Key "CLEANER_KEY"
    if (-not $modelName) { $modelName = Get-EnvVar "CLEANER_MODEL" }
    if (-not $modelName) {
        Write-Host "ERROR: no model — set CLEANER_MODEL or pass one: claude-switch.ps1 cleaner <model>." -ForegroundColor Red
        exit 2
    }
    $base = (Get-EnvVar "CLEANER_URL").Trim().TrimEnd("/") + "/agent/anthropic"
    $envObj = [pscustomobject]@{
        ANTHROPIC_AUTH_TOKEN                     = $key
        ANTHROPIC_BASE_URL                       = $base
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        # The attribution block in the system prompt is for Anthropic only; a
        # gateway to another provider does not need it.
        CLAUDE_CODE_ATTRIBUTION_HEADER           = "0"
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Add-CleanerCa $envObj $uri
    Write-Host "Mode: Cleaner gateway → $modelName ($base, key loaded)" -ForegroundColor Green
    Set-KeyHelper $obj $envObj "CLEANER_KEY"
    return Set-Env $obj $envObj
}

function Set-CleanerSubscription($obj) {
    # Cleaner gateway in front of your own Claude subscription: Claude Code keeps
    # its claude.ai login and sends its own Authorization, which the gateway
    # passes to Anthropic; the gateway key (an admin-issued subscription key)
    # goes as X-Cleaner-Key. ANTHROPIC_AUTH_TOKEN / ANTHROPIC_API_KEY or an
    # apiKeyHelper would replace the claude.ai login, so the mode sets none of
    # them (Set-Env drops what an earlier mode left), and no model: the
    # subscription picks its own. The attribution switch is left out too — it
    # would change what the subscription requests carry.
    $uri = Get-CleanerUri
    $key = Require-Key "CLEANER_KEY"
    $base = (Get-EnvVar "CLEANER_URL").Trim().TrimEnd("/") + "/agent/anthropic"
    $envObj = [pscustomobject]@{
        ANTHROPIC_BASE_URL                       = $base
        ANTHROPIC_CUSTOM_HEADERS                 = "X-Cleaner-Key: $key"
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Add-CleanerCa $envObj $uri
    Write-Host "Mode: Cleaner gateway → your Claude subscription ($base, key loaded)" -ForegroundColor Green
    if ($obj.PSObject.Properties.Match("apiKeyHelper").Count -gt 0) {
        $obj.PSObject.Properties.Remove("apiKeyHelper")
    }
    return Set-Env $obj $envObj
}

function Set-Ollama($obj, [string]$modelName) {
    # Ollama speaks the Anthropic /v1/messages API natively — direct, no proxy.
    # No key needed for a local Ollama, but Claude Code prefers a stored OAuth
    # session over env; a dummy ANTHROPIC_AUTH_TOKEN (Bearer) overrides it.
    try { $ollamaHost, $ollamaPort = Get-OllamaHostPort }
    catch { Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red; exit 2 }
    $ollamaUrl = New-BackendUrl $ollamaHost $ollamaPort "OLLAMA_HOST"

    # Probe — is Ollama actually reachable?
    $ollamaUp = $Preview -or (Test-TcpPort $ollamaHost $ollamaPort)

    if (-not $ollamaUp) {
        Write-Host "WARN: Ollama not reachable at $ollamaUrl" -ForegroundColor Yellow
        Write-Host "Start Ollama ('ollama serve') or set OLLAMA_HOST to your host:port." -ForegroundColor Yellow
        Write-Host "Config NOT changed (ollama mode not activated)." -ForegroundColor Red
        return $null
    }

    $envObj = [pscustomobject]@{
        ANTHROPIC_AUTH_TOKEN                     = "ollama-local"
        ANTHROPIC_BASE_URL                       = $ollamaUrl
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Write-Host "Mode: Ollama-local -> $modelName ($ollamaUrl)" -ForegroundColor Green
    return Set-Env $obj $envObj
}

function Set-CCR($obj, [string]$modelName) {
    $key = Require-Key "CCR_API_KEY"
    try { $ccrHost, $ccrPort = Get-CcrHostPort }
    catch { Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red; exit 2 }
    $ccrUrl  = New-BackendUrl $ccrHost $ccrPort "CCR_HOST"

    # Probe — is CCR actually reachable?
    $ccrUp = $Preview -or (Test-TcpPort $ccrHost $ccrPort)

    if (-not $ccrUp) {
        Write-Host "WARN: ccr not reachable at $ccrUrl" -ForegroundColor Yellow
        # Auto-launch only if ccr.cmd is locally available AND the target is loopback
        # (never try to "start" a proxy that lives on another host).
        $ccrCmd = "$env:APPDATA\npm\ccr.cmd"
        if ((Test-IsLoopbackHost $ccrHost) -and (Test-Path $ccrCmd)) {
            Write-Host "Starting CCR locally..." -ForegroundColor Yellow
            Start-Process -FilePath $ccrCmd -ArgumentList "start" -WindowStyle Hidden
            Start-Sleep -Seconds 4
            # Re-probe: if the launch failed, do NOT write a config that would
            # fail every Claude Code request.
            $ccrUp = Test-TcpPort $ccrHost $ccrPort
            if (-not $ccrUp) {
                Write-Host "CCR still not reachable after the start attempt." -ForegroundColor Red
                Write-Host "Config NOT changed (ccr mode not activated)." -ForegroundColor Red
                return $null
            }
        } else {
            Write-Host "Either start ccr manually, or set CCR_HOST to point at your proxy host." -ForegroundColor Yellow
            Write-Host "Config NOT changed (ccr mode not activated)." -ForegroundColor Red
            return $null
        }
    }

    # CCR with HOST=0.0.0.0 requires APIKEY auth. Sent as Authorization: Bearer.
    $envObj = [pscustomobject]@{
        ANTHROPIC_AUTH_TOKEN                     = $key
        ANTHROPIC_BASE_URL                       = $ccrUrl
        ANTHROPIC_MODEL                          = $modelName
        ANTHROPIC_SMALL_FAST_MODEL               = $modelName
        ANTHROPIC_DEFAULT_SONNET_MODEL           = $modelName
        ANTHROPIC_DEFAULT_OPUS_MODEL             = $modelName
        ANTHROPIC_DEFAULT_HAIKU_MODEL            = $modelName
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1"
        DISABLE_TELEMETRY                        = "true"
        DISABLE_COST_WARNINGS                    = "true"
        API_TIMEOUT_MS                           = $apiTimeoutMs
    }
    Write-Host "Mode: ccr → $modelName ($ccrUrl, APIKEY set)" -ForegroundColor Green
    Set-KeyHelper $obj $envObj "CCR_API_KEY"
    return Set-Env $obj $envObj
}

# ─────────────────────────────────────────────────────────────────────────────
# Menus
# ─────────────────────────────────────────────────────────────────────────────
function Show-Menu($currentMode) {
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host " Claude Code: backend switcher" -ForegroundColor Cyan
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    # The CCR line printed `${ccrHost}:${ccrPort}` — variables that only ever
    # existed inside other functions — so it read "via local proxy :".
    $ollamaAt = try { (Get-OllamaHostPort) -join ':' } catch { "(OLLAMA_HOST is malformed)" }
    $ccrAt    = try { (Get-CcrHostPort) -join ':' } catch { "(CCR_HOST is malformed)" }
    Write-Host " File:    $settingsPath" -ForegroundColor DarkGray
    Write-Host " Current: $currentMode" -ForegroundColor White
    Write-Host ""
    Write-Host "  1) Anthropic           — Claude (no env override)" -ForegroundColor Green
    Write-Host "  2) DeepSeek direct     — V4-Flash + V4-Pro via api.deepseek.com/anthropic" -ForegroundColor Green
    Write-Host "  3) MiniMax direct      — M3 + M2.7 via api.minimax.io/anthropic" -ForegroundColor Green
    Write-Host "  4) OpenCode Go direct  — minimax-m3 / qwen3.7-max via opencode.ai/zen/go/v1" -ForegroundColor Green
    Write-Host "  5) Ollama local        — local/LAN models via $ollamaAt (Anthropic-native)" -ForegroundColor Green
    Write-Host "  6) CCR                 — any model via local proxy $ccrAt" -ForegroundColor Green
    Write-Host "  7) Cleaner gateway     — requests cleaned of sensitive values (CLEANER_URL)" -ForegroundColor Green
    Write-Host "  8) Cleaner + Claude    — the same gateway, your claude.ai subscription" -ForegroundColor Green
    Write-Host "  0) Exit" -ForegroundColor DarkGray
    Write-Host ""
}

function Read-Choice {
    $choice = (Read-Host "Choice [1/2/3/4/5/6/7/8/0]").Trim().ToLower()
    switch ($choice) {
        "1"          { return "anthropic" }
        "anthropic"  { return "anthropic" }
        "a"          { return "anthropic" }
        "2"          { return "deepseek" }
        "deepseek"   { return "deepseek" }
        "d"          { return "deepseek" }
        "3"          { return "minimax" }
        "minimax"    { return "minimax" }
        "m"          { return "minimax" }
        "4"          { return "opencode" }
        "opencode"   { return "opencode" }
        "o"          { return "opencode" }
        "5"          { return "ollama" }
        "ollama"     { return "ollama" }
        "l"          { return "ollama" }
        "6"          { return "ccr" }
        "ccr"        { return "ccr" }
        "c"          { return "ccr" }
        "7"          { return "cleaner" }
        "cleaner"    { return "cleaner" }
        "g"          { return "cleaner" }
        "8"           { return "cleaner-sub" }
        "cleaner-sub" { return "cleaner-sub" }
        "0"          { return "exit" }
        "q"          { return "exit" }
        ""           { return "exit" }
        default      { Write-Host "Unknown: '$choice'" -ForegroundColor Red; return $null }
    }
}

function Show-CCRMenu {
    Write-Host ""
    Write-Host "── CCR: pick a model ──" -ForegroundColor Cyan
    for ($i = 0; $i -lt $CCR_MODELS.Count; $i++) {
        Write-Host ("  {0,2}) {1}" -f ($i + 1), $CCR_MODELS[$i]) -ForegroundColor Green
    }
    Write-Host "   0) Cancel" -ForegroundColor DarkGray
    Write-Host ""
}

function Read-CCRModel {
    Show-CCRMenu
    $choice = (Read-Host "Model [1-$($CCR_MODELS.Count)]").Trim()
    if ($choice -eq "0" -or $choice -eq "") { return $null }
    if ($CCR_MODELS -contains $choice) { return $choice }
    $n = 0
    if ([int]::TryParse($choice, [ref]$n) -and $n -ge 1 -and $n -le $CCR_MODELS.Count) {
        return $CCR_MODELS[$n - 1]
    }
    Write-Host "Invalid choice: '$choice'" -ForegroundColor Red
    return $null
}

function Read-ModelFromMenu([string[]]$modelList, [string]$title, [hashtable]$aliases) {
    Write-Host ""
    Write-Host "── $title ──" -ForegroundColor Cyan
    for ($i = 0; $i -lt $modelList.Count; $i++) {
        $hint = if ($i -eq 0) { " (default)" } else { "" }
        Write-Host ("  {0,2}) {1}{2}" -f ($i + 1), $modelList[$i], $hint) -ForegroundColor Green
    }
    Write-Host "   0) Cancel" -ForegroundColor DarkGray
    Write-Host ""
    $choice = (Read-Host "Model [1-$($modelList.Count), Enter=1]").Trim()
    if ($choice -eq "0") { return $null }
    if ([string]::IsNullOrWhiteSpace($choice)) { return $modelList[0] }
    if ($aliases -and $aliases.ContainsKey($choice.ToLower())) { return $aliases[$choice.ToLower()] }
    if ($modelList -contains $choice) { return $choice }
    $n = 0
    if ([int]::TryParse($choice, [ref]$n) -and $n -ge 1 -and $n -le $modelList.Count) {
        return $modelList[$n - 1]
    }
    Write-Host "Invalid choice: '$choice'" -ForegroundColor Red
    return $null
}

$DEEPSEEK_ALIASES = @{ "flash" = "deepseek-v4-flash"; "pro" = "deepseek-v4-pro"; "f" = "deepseek-v4-flash"; "p" = "deepseek-v4-pro" }
$MINIMAX_ALIASES  = @{ "m3" = "MiniMax-M3"; "m27" = "MiniMax-M2.7"; "3" = "MiniMax-M3"; "2.7" = "MiniMax-M2.7" }

# ─────────────────────────────────────────────────────────────────────────────
# main
# ─────────────────────────────────────────────────────────────────────────────
$cfg = Read-Settings
$currentMode = if ($null -eq $cfg) { "unknown (invalid settings)" }
               elseif (-not $Preview) { Get-CurrentMode $cfg }
if ($Preview -and $Mode -in @("menu", "status")) {
    Write-Error "-Preview requires a target provider mode"
}

if ($Mode -eq "menu") {
    Show-Menu $currentMode
    $action = $null
    while ($null -eq $action) { $action = Read-Choice }
    if ($action -eq "exit") {
        Write-Host "Exit without changes." -ForegroundColor DarkGray
        return
    }
    $Mode = $action
} elseif (-not $Preview) {
    Write-Host ""
    Write-Host "File:   $settingsPath"
    Write-Host "Before: $currentMode"
}

if ($Mode -eq "status") {
    if ($null -ne $cfg) {
        Write-Host ""
        Write-Host "(no changes; pass 'anthropic'/'deepseek'/'minimax'/'opencode'/'ollama'/'ccr'/'cleaner'/'cleaner-sub' to switch)" -ForegroundColor DarkGray
    }
    return
}
if ($null -eq $cfg) { exit 2 }

if ($KeyHelper -and $Mode -eq "cleaner-sub") {
    Write-Host "ERROR: -KeyHelper cannot protect cleaner-sub's X-Cleaner-Key custom header." -ForegroundColor Red
    Write-Host "       apiKeyHelper replaces the Claude subscription login. No settings were written." -ForegroundColor Red
    Write-Host "       Switching without -KeyHelper stores the gateway key in settings.local.json." -ForegroundColor Yellow
    exit 2
}

# We are going to write — create the target dir now (not earlier, so "status"
# has no side effects).
if (-not $Preview -and -not (Test-Path $settingsDir)) { New-Item -ItemType Directory -Path $settingsDir -Force | Out-Null }

# CCR / DeepSeek / MiniMax need a model — either from $Model arg or interactive
if ($Mode -eq "ccr" -and [string]::IsNullOrWhiteSpace($Model)) {
    $Model = Read-CCRModel
    if (-not $Model) {
        Write-Host "Exit without changes." -ForegroundColor DarkGray
        return
    }
}
if ($Mode -eq "ccr" -and -not ($CCR_MODELS -contains $Model)) {
    Write-Host "Unknown ccr model: '$Model'. Available: $($CCR_MODELS -join ', ')" -ForegroundColor Red
    exit 2
}

if ($Mode -eq "deepseek") {
    if ([string]::IsNullOrWhiteSpace($Model)) {
        $Model = Read-ModelFromMenu $DEEPSEEK_MODELS "DeepSeek direct: pick a model" $DEEPSEEK_ALIASES
        if (-not $Model) { Write-Host "Exit without changes." -ForegroundColor DarkGray; return }
    } elseif ($DEEPSEEK_ALIASES.ContainsKey($Model.ToLower())) {
        $Model = $DEEPSEEK_ALIASES[$Model.ToLower()]
    }
    if (-not ($DEEPSEEK_MODELS -contains $Model)) {
        Write-Host "Unknown deepseek model: '$Model'. Available: $($DEEPSEEK_MODELS -join ', ') (aliases: flash, pro)" -ForegroundColor Red
        exit 2
    }
}

if ($Mode -eq "minimax") {
    if ([string]::IsNullOrWhiteSpace($Model)) {
        $Model = Read-ModelFromMenu $MINIMAX_DIRECT_MODELS "MiniMax direct: pick a model" $MINIMAX_ALIASES
        if (-not $Model) { Write-Host "Exit without changes." -ForegroundColor DarkGray; return }
    } elseif ($MINIMAX_ALIASES.ContainsKey($Model.ToLower())) {
        $Model = $MINIMAX_ALIASES[$Model.ToLower()]
    }
    if (-not ($MINIMAX_DIRECT_MODELS -contains $Model)) {
        Write-Host "Unknown minimax model: '$Model'. Available: $($MINIMAX_DIRECT_MODELS -join ', ') (aliases: m3, m27)" -ForegroundColor Red
        exit 2
    }
}

if ($Mode -eq "opencode") {
    if ([string]::IsNullOrWhiteSpace($Model)) {
        $Model = Read-ModelFromMenu $OPENCODE_DIRECT_MODELS "OpenCode Go direct: pick a model" $null
        if (-not $Model) { Write-Host "Exit without changes." -ForegroundColor DarkGray; return }
    }
    if (-not ($OPENCODE_DIRECT_MODELS -contains $Model)) {
        Write-Host "Unknown opencode model: '$Model'. Available: $($OPENCODE_DIRECT_MODELS -join ', ')" -ForegroundColor Red
        exit 2
    }
}

if ($Mode -eq "ollama") {
    if ([string]::IsNullOrWhiteSpace($Model)) {
        $Model = Read-ModelFromMenu $OLLAMA_MODELS "Ollama local: pick a model" $null
        if (-not $Model) { Write-Host "Exit without changes." -ForegroundColor DarkGray; return }
    }
    if (-not ($OLLAMA_MODELS -contains $Model)) {
        Write-Host "Unknown ollama model: '$Model'. Available: $($OLLAMA_MODELS -join ', ')" -ForegroundColor Red
        exit 2
    }
}

function Get-SettingValues($config) {
    $values = @{}
    foreach ($prop in $config.PSObject.Properties) {
        if ($prop.Name -ne 'env') {
            $values[$prop.Name] = ConvertTo-Json -InputObject $prop.Value -Depth 100 -Compress
        }
    }
    if ($null -ne $config.env) {
        foreach ($prop in $config.env.PSObject.Properties) {
            $values["env.$($prop.Name)"] = ConvertTo-Json -InputObject $prop.Value -Depth 100 -Compress
        }
    }
    return $values
}

if ($Preview) { $beforeValues = Get-SettingValues $cfg }

# Seed default permissions if the file has none yet (existing ones are kept)
$cfg = Set-Permissions $cfg

# Apply the same in-memory settings in preview and write modes.
$selectMode = {
switch ($Mode) {
    "anthropic" { $cfg = Set-Anthropic $cfg }
    "deepseek"  { $cfg = Set-DeepseekDirect $cfg $Model }
    "minimax"   { $cfg = Set-Minimax $cfg $Model }
    "opencode"  { $cfg = Set-OpencodeDirect $cfg $Model }
    "ollama"    { $cfg = Set-Ollama $cfg $Model }
    "ccr"       { $cfg = Set-CCR $cfg $Model }
    "cleaner"   { $cfg = Set-Cleaner $cfg $Model }
    "cleaner-sub" { $cfg = Set-CleanerSubscription $cfg }
}
$cfg
}
if ($Preview) { $cfg = & $selectMode 6>$null }
else { $cfg = & $selectMode }

# `anthropic` and `ollama` involve no provider key, so neither calls
# Set-KeyHelper — but the switcher still owns `apiKeyHelper`, and one left by an
# earlier -KeyHelper switch would go on answering with another backend's key.
if ($null -ne $cfg) {
    if ($KeyHelper -and $Mode -in @("anthropic", "ollama")) {
        Write-Host "NOTE: -KeyHelper has no effect for '$Mode' (no provider key involved)." -ForegroundColor DarkGray
    }
    if ($Mode -in @("anthropic", "ollama") -and $cfg.PSObject.Properties.Match("apiKeyHelper").Count -gt 0) {
        $cfg.PSObject.Properties.Remove("apiKeyHelper")
    }
}

# Set-CCR / Set-Ollama return $null when the backend is unreachable and can't be
# activated — don't write the config then (Claude Code would fail every request).
# Exit nonzero so callers/CI can tell "backend down" from a successful switch.
if ($null -eq $cfg) { exit 4 }

if ($Preview) {
    $modelLabel = if ($cfg.env.ANTHROPIC_MODEL) { [string]$cfg.env.ANTHROPIC_MODEL } else { 'default' }
    Write-Output "File: $settingsPath"
    Write-Output "Target: $Mode, model: $modelLabel"
    $afterValues = Get-SettingValues $cfg
    foreach ($key in (@($beforeValues.Keys) + @($afterValues.Keys) | Sort-Object -Unique)) {
        $action = if (-not $beforeValues.ContainsKey($key)) { 'add' }
            elseif (-not $afterValues.ContainsKey($key)) { 'remove' }
            elseif ($beforeValues[$key] -cne $afterValues[$key]) { 'change' }
            else { 'keep' }
        Write-Output ("  {0,-6} {1}" -f $action, $key)
    }
    return
}

# A real API key is involved if the NEW env block carries one, or if the file
# already on disk does — Save-Settings copies that file to settings.local.json.bak
# before replacing it (every mode but `anthropic`), so a switch away from a
# key-based backend can leave the OLD key sitting in an untracked, unignored
# backup that `git add .` would happily stage. Both paths are therefore checked,
# and the check runs BEFORE anything is written.
$hasNewKey = $cfg.PSObject.Properties.Match("env").Count -gt 0 -and
             @($cfg.env.PSObject.Properties).Count -gt 0
$hasOldKey = $currentMode -notlike "anthropic*"
if ($hasNewKey -or $hasOldKey) {
    Assert-SettingsGitSafe $settingsPath
    Assert-SettingsGitSafe ($settingsPath + ".bak")
}

Save-Settings $cfg -NoBackup:($Mode -eq "anthropic")
$after = Get-CurrentMode (Read-Settings)
Write-Host "After:  $after" -ForegroundColor White
Write-Host ""
Write-Host "Reminder: reload your VS Code window" -ForegroundColor Yellow
Write-Host "  Ctrl+Shift+P → Developer: Reload Window" -ForegroundColor Yellow
