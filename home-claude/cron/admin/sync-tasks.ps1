# sync-tasks.ps1 — idempotent syncer from registry.yaml → Windows Task Scheduler.
#
# Must run ELEVATED. Direct invocation without admin fails on Set-ScheduledTask.
# Use sync.cmd as a convenience wrapper (it self-elevates via -Verb RunAs).
#
# Logic:
#   1. Parse registry.yaml (one-level list `tasks:` of mappings).
#   2. For each task, build wanted-State (Action + Trigger + Principal + Settings).
#   3. Compare with the current Task Scheduler state. Create/update/leave alone.
#   4. Tag Description with `managed-by-registry` — tasks without the marker
#      are left untouched.
#   5. Print a diff summary: created/updated/unchanged/skipped.
#
# Usage (elevated):
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1            # apply
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1 -DryRun    # no changes
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1 -Only foo  # one task
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1 -Adopt     # take over
#                                        same-named tasks that lack the marker
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1 -Unregister
#                                        # remove every registry task that still
#                                        # carries the marker (uninstall path)
#   powershell -ExecutionPolicy Bypass -File .\sync-tasks.ps1 -Verify [-Detail]
#                                        # read-only, no elevation: state + last
#                                        # result; -Detail adds what Task Scheduler
#                                        # holds next to what the registry asks for
#
# Exit codes: 0 = everything applied, 1 = refused before syncing (no registry or
#             launcher, not elevated, an -Only name the registry does not have),
#             2 = at least one task FAILED to register,
#             3 = at least one task was SKIPPED (invalid trigger, missing target,
#             mapped drive, foreign task) — a partial sync must not read as success,
#             4 = -Verify found something wrong with the CURRENT state (a task
#             missing, disabled, or whose last run failed). Its own code: -Verify
#             used to report that as 3 as well, so a caller could not tell "the
#             sync was partial" from "the night is in doubt".

param(
    [switch]$DryRun,
    [switch]$PlanJson,
    [switch]$Force,
    [switch]$Adopt,
    [switch]$Unregister,
    [switch]$Verify,
    [switch]$Detail,
    [string[]]$Only,
    [string]$RegistryPath,
    [string]$LogPath,
    [string]$ArgsFile
)

$ErrorActionPreference = 'Stop'

# ── the ONE PowerShell .env parser ───────────────────────────────────────────
# scripts/lib/dotenv.ps1 (see its header). It lives in the bundle CHECKOUT, and
# this script mostly runs from a DEPLOYED tree that has no scripts/. Looking
# only in the checkout meant the deployed syncer — the one sync.cmd actually
# runs — never read PYTHON_EXE from .env. So install.ps1 now places a copy at
# cron/lib/dotenv.ps1, next to its bash twin, and that is looked for first.
# Still conditional: with neither present every consumer below keeps its
# previous behaviour. What must never happen is a second hand-rolled .env regex
# in this file.
#   <bundle root> = two levels up (cron/admin -> cron -> root), the same walk
#   $masterLauncher does below; the checkout's scripts/ is one level above that.
$script:_bundleRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$script:_dotEnvLib = @(
    (Join-Path $script:_bundleRoot 'cron\lib\dotenv.ps1'),
    (Join-Path (Split-Path -Parent $script:_bundleRoot) 'scripts\lib\dotenv.ps1')
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($script:_dotEnvLib) { . $script:_dotEnvLib }

# The same helper install.ps1 and uninstall.ps1 carry, for the same reason: in
# Windows PowerShell 5.1 Get-FileHash is a function of the
# Microsoft.PowerShell.Utility module, not an engine cmdlet, and where that
# module does not resolve it is absent — under Task Scheduler, in session 0,
# with nobody reading the log. Here it decides whether the hidden-window
# launcher needs redistributing.
function Get-Sha256([string]$path) {
    $full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($path)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $stream = [System.IO.File]::OpenRead($full)
        try { return [System.BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
        finally { $stream.Dispose() }
    } finally { $sha.Dispose() }
}

# The interpreter a kind=python_local task will be registered with. Session 0
# has no user PATH and no inherited process env, so the bare name `python.exe`
# resolves to nothing there — the value that survives is PYTHON_EXE pinned in
# <bundle>\.env, the same file bin/_run-hidden.vbs falls back to. Order:
# process env > deployed .env > the old bare-name default.
function Get-PythonExe {
    if ($env:PYTHON_EXE) { return $env:PYTHON_EXE }
    if (Get-Command Get-DotEnvValue -ErrorAction SilentlyContinue) {
        $v = Get-DotEnvValue -Path (Join-Path $script:_bundleRoot '.env') -Name 'PYTHON_EXE'
        if ($v) { return $v }
    }
    return 'python.exe'
}

# ── -ArgsFile: switches handed over by sync.cmd ───────────────────────────────
# sync.cmd cannot splice user arguments onto the elevated command line without
# letting cmd.exe re-parse them (a '&' would start a second command, running as
# admin). It writes them verbatim to a temp file and passes only the path here.
# Every token is validated against the switches below; anything unrecognized is
# a hard error rather than something forwarded blindly.
function Read-ArgsFile([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return @() }
    $raw = Get-Content -LiteralPath $path -Raw -ErrorAction Stop
    if (-not $raw) { return @() }
    $line = ($raw -split "`r?`n")[0]   # sync.cmd writes exactly one line
    $tokens = @()
    $cur = ''
    $inQuote = $false
    $has = $false
    foreach ($c in $line.ToCharArray()) {
        if ($c -eq '"') { $inQuote = -not $inQuote; $has = $true; continue }
        if (-not $inQuote -and ($c -eq ' ' -or $c -eq "`t")) {
            if ($has) { $tokens += $cur; $cur = ''; $has = $false }
            continue
        }
        $cur += [string]$c; $has = $true
    }
    if ($has) { $tokens += $cur }
    return $tokens
}
if ($ArgsFile) {
    $tokens = @(Read-ArgsFile $ArgsFile)
    $i = 0
    while ($i -lt $tokens.Count) {
        $t = $tokens[$i]; $i++
        if     ($t -eq '-DryRun') { $DryRun = $true }
        elseif ($t -eq '-PlanJson') { $PlanJson = $true }
        elseif ($t -eq '-Force')  { $Force  = $true }
        elseif ($t -eq '-Adopt')  { $Adopt  = $true }
        elseif ($t -eq '-Unregister') { $Unregister = $true }
        elseif ($t -eq '-Verify') { $Verify = $true }
        elseif ($t -eq '-Detail') { $Detail = $true }
        elseif ($t -eq '-Only' -or $t -eq '-RegistryPath' -or $t -eq '-LogPath') {
            if ($i -ge $tokens.Count -or $tokens[$i].StartsWith('-')) {
                Write-Host "ERROR: $t requires a value" -ForegroundColor Red
                exit 1
            }
            $v = $tokens[$i]; $i++
            if     ($t -eq '-Only')         { $Only = @($Only | Where-Object { $_ }) + @($v -split ',' | Where-Object { $_ }) }
            elseif ($t -eq '-RegistryPath') { $RegistryPath = $v }
            else                            { $LogPath = $v }
        }
        else {
            Write-Host "ERROR: unsupported argument '$t'" -ForegroundColor Red
            Write-Host "       Allowed: -DryRun -PlanJson -Force -Adopt -Unregister -Verify -Detail -Only <names> -RegistryPath <path> -LogPath <path>" -ForegroundColor Red
            exit 1
        }
    }
}
# `-Only A,B` on a direct `powershell -File` call: in that mode the comma builds
# no array, so [string[]]$Only got ONE string 'A,B', no task matched it, and the
# sync finished empty with exit 0. The -ArgsFile path above splits already.
$Only = @($Only | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })

if ($PlanJson) {
    if ($Verify -or $Unregister -or $LogPath) {
        Write-Error "-PlanJson previews sync and cannot be combined with -Verify, -Unregister or -LogPath"
    }
    $DryRun = $true
    function Write-Host {
        param([string]$Message, [string]$ForegroundColor)
        if ($Message -like 'ERROR:*') { [Console]::Error.WriteLine($Message) }
    }
}
$planRows = [System.Collections.Generic.List[object]]::new()
function Add-PlanRow([string]$name, [string]$action, [string[]]$fields, [string]$reason) {
    if ($PlanJson) {
        $row = @{ name = $name; target = 'windows'; action = $action
                  fields = @($fields | Where-Object { $_ }); reason = $null }
        if ($reason) { $row.reason = $reason }
        $planRows.Add($row)
    }
}

# ── default log path: %TEMP%\sync-tasks_<timestamp>.log ──────────────────────
# A DRY RUN changes nothing and therefore has nothing to keep a record of. It
# used to open a transcript anyway, so every `-DryRun` — including the one
# scripts/self-test.ps1 makes on every run — left another timestamped file in
# %TEMP% that nothing ever cleaned up. -Verify is read-only too, and the
# self-test runs it against every deployment it checks. An explicit -LogPath
# still wins.
if (-not $LogPath -and -not $DryRun -and -not $Verify) {
    $stamp = (Get-Date).ToString('yyyy-MM-dd_HHmmss')
    $LogPath = Join-Path $env:TEMP "sync-tasks_$stamp.log"
}
if ($LogPath) {
    try { Start-Transcript -Path $LogPath -IncludeInvocationHeader | Out-Null } catch {}
}

# ── locate registry ──────────────────────────────────────────────────────────
if (-not $RegistryPath) {
    $RegistryPath = Join-Path (Split-Path -Parent $PSScriptRoot) 'registry.yaml'
}
if (-not (Test-Path $RegistryPath)) {
    Write-Host "ERROR: registry.yaml not found at $RegistryPath" -ForegroundColor Red
    exit 1
}

# ── elevation check ──────────────────────────────────────────────────────────
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$isAdmin = ([System.Security.Principal.WindowsPrincipal]$me).IsInRole(
    [System.Security.Principal.WindowsBuiltInRole]::Administrator
)
# -Verify is read-only (Get-ScheduledTask / Get-ScheduledTaskInfo need no
# elevation), and requiring admin for it would defeat the point: the whole
# reason it exists is that "did the night work?" should be answerable without a
# UAC prompt.
if (-not $isAdmin -and -not $DryRun -and -not $Verify) {
    Write-Host "ERROR: must run elevated. Use sync.cmd or pass -DryRun" -ForegroundColor Red
    exit 1
}

# ── stored password (DPAPI) for LogonType=Password ───────────────────────────
# Created via save-cred.ps1 under non-elevated user. DPAPI scope = CurrentUser;
# an elevated PS under the same user identity can still decrypt.
$script:_cachedPassword = $null
function Get-StoredPassword() {
    if ($null -ne $script:_cachedPassword) { return $script:_cachedPassword }
    $credFile = Join-Path $env:LOCALAPPDATA 'claude-bundle-cred.dat'
    if (-not (Test-Path $credFile)) {
        throw "Password file not found: $credFile`nRun save-cred.cmd first (non-elevated)."
    }
    try {
        $secure = Get-Content $credFile -Raw | ConvertTo-SecureString -ErrorAction Stop
        $script:_cachedPassword = [System.Net.NetworkCredential]::new('', $secure).Password
        return $script:_cachedPassword
    } catch {
        throw "Failed to decrypt $credFile`: $($_.Exception.Message)`nRe-run save-cred under the correct user."
    }
}

# ── tiny YAML parser (subset: top-level scalars + `tasks:` list of mappings) ─
# In lib\registry-parse.ps1, so that what registers a task, what uninstall.ps1
# and self-test.ps1 read, and what tests/test_registry_parse.py holds against
# PyYAML are one and the same code. Without it this script cannot tell what the
# registry says, so a copy that lost lib\ stops here rather than guessing.
$script:_registryParser = Join-Path $PSScriptRoot 'lib\registry-parse.ps1'
if (-not (Test-Path -LiteralPath $script:_registryParser)) {
    Write-Host "ERROR: $script:_registryParser not found — copy cron\admin\ whole, lib\ included" -ForegroundColor Red
    exit 1
}
. $script:_registryParser

# ── trigger builder (XML) ────────────────────────────────────────────────────
# All triggers go through a single XML path Register-ScheduledTask -Xml. This
# avoids parameter-set resolution issues that have hit the native
# -Action/-Trigger combination on some PowerShell 5.1 versions.

# StartBoundary for a calendar trigger (Daily/Weekly/Monthly). If today's HH:MM
# has already passed, start tomorrow: with StartWhenAvailable=true a boundary in
# the past reads as a missed run, so registering at 14:00 could fire a "Daily
# 02:30" nightly job immediately after the sync. Only the time-of-day is
# compared for idempotency, so moving the date changes nothing else.
#
# Except for a repeating trigger: <Repetition> lives inside the same trigger and
# ticks only from StartBoundary on, so rolling it to tomorrow silenced a
# `repeat_every` watcher for the rest of the day after every daytime
# re-registration. Today's boundary lets the scheduler pick the next tick
# itself; the one catch-up run StartWhenAvailable may add is harmless for a task
# that repeats every few minutes or hours anyway.
function Get-CalendarStart([int]$h, [int]$m, [bool]$repeating = $false) {
    $t = (Get-Date).Date.AddHours($h).AddMinutes($m)
    if ($t -le (Get-Date) -and -not $repeating) { $t = $t.AddDays(1) }
    return $t.ToString('s')
}

# How long a repetition lasts: the ONE answer for the XML below and for the
# change detection in the main loop, so the two cannot disagree again. '' means
# no <Duration> element, which Task Scheduler reads as "indefinitely".
#   * no repeat_every          → '' (and no repetition at all)
#   * repeat_for set           → that
#   * calendar trigger         → P1D: the next day's trigger starts it afresh
#   * AtStartup / AtLogOn      → indefinitely. Those fire once, so a P1D default
#     would stop repeating a day after boot on a machine that runs for weeks;
#     launchd's RunAtLoad + StartInterval, the same registry line on macOS,
#     repeats for as long as the agent is loaded.
function Get-RepeatDuration([string]$spec, [string]$repeatEvery, [string]$repeatFor) {
    if (-not $repeatEvery) { return '' }
    if ($repeatFor) { return $repeatFor }
    if (@('AtLogOn', 'AtStartup') -contains $spec) { return '' }
    return 'P1D'
}

function Build-XmlTrigger([string]$spec, [string]$delay, [string]$repeatEvery, [string]$repeatFor) {
    # Optional <Repetition>: re-run every repeat_every (e.g. PT4H) for
    # Get-RepeatDuration. Every trigger kind takes one — the schema puts it in
    # triggerBaseType. AtStartup/AtLogOn used to drop it, while the change
    # detection went on expecting it: such a task re-registered as `updated` on
    # every sync, and never repeated. Additive: without repeat_every the fragment
    # is empty → other tasks' XML is unchanged.
    $rep = ""
    if ($repeatEvery) {
        $dur = Get-RepeatDuration $spec $repeatEvery $repeatFor
        $durXml = if ($dur) { "<Duration>$dur</Duration>" } else { "" }
        $rep = "<Repetition><Interval>$repeatEvery</Interval>$durXml<StopAtDurationEnd>false</StopAtDurationEnd></Repetition>"
    }
    if ($spec -eq 'AtLogOn') {
        # <Delay> is as valid here as it is on BootTrigger below, and needed for
        # the same reason: a service starting with the logon races the network
        # and a desktop that isn't up yet. It used to be dropped entirely — a
        # task with startup_delay in the registry registered WITHOUT the delay
        # while the comparison below kept demanding it, so the task showed up
        # as `updated` on every single sync and re-registered, still undelayed.
        $d = if ($delay) { "<Delay>$delay</Delay>" } else { "" }
        return "<LogonTrigger><Enabled>true</Enabled>$rep$d</LogonTrigger>"
    }
    if ($spec -eq 'AtStartup') {
        # Optional <Delay>: makes the boot trigger fire N after boot so network
        # shares (UNC scripts/.env) are mounted before launch. Without it an
        # onstart task can race the network and exit 2 (script not yet reachable).
        # Schema order: <Enabled> and <Repetition> (base type), then <Delay>
        # (boot-trigger extension).
        $d = if ($delay) { "<Delay>$delay</Delay>" } else { "" }
        return "<BootTrigger><Enabled>true</Enabled>$rep$d</BootTrigger>"
    }
    if ($rep) { $rep += "`n      " }
    if ($spec -match '^Daily\s+(\d{1,2}):(\d{2})$') {
        $h = [int]$Matches[1]; $m = [int]$Matches[2]
        # A time outside 00:00-23:59 passed the regex, and Get-StartBoundary did
        # AddHours(25): the task was registered, silently, for another day. Only
        # check-registry.py read the range, and this script is what applies it.
        if ($h -gt 23 -or $m -gt 59) { throw "Time out of range in trigger '$spec' (expected 00:00-23:59)" }
        $start = Get-CalendarStart $h $m ([bool]$repeatEvery)
        return @"
<CalendarTrigger>
      <StartBoundary>$start</StartBoundary>
      <Enabled>true</Enabled>
      ${rep}<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
"@
    }
    if ($spec -match '^Weekly\s+(\w+)\s+(\d{1,2}):(\d{2})$') {
        $dowRaw = $Matches[1]; $h = [int]$Matches[2]; $m = [int]$Matches[3]
        if ($h -gt 23 -or $m -gt 59) { throw "Time out of range in trigger '$spec' (expected 00:00-23:59)" }
        # Normalize day-of-week: accept full names ('Monday') and 3-letter
        # short forms ('Mon'), case-insensitive. Anything else is a typo —
        # fail loud here, not with a cryptic Register-ScheduledTask error.
        $dowMap = @{
            'mon' = 'Monday';    'monday'    = 'Monday'
            'tue' = 'Tuesday';   'tuesday'   = 'Tuesday'
            'wed' = 'Wednesday'; 'wednesday' = 'Wednesday'
            'thu' = 'Thursday';  'thursday'  = 'Thursday'
            'fri' = 'Friday';    'friday'    = 'Friday'
            'sat' = 'Saturday';  'saturday'  = 'Saturday'
            'sun' = 'Sunday';    'sunday'    = 'Sunday'
        }
        $dow = $dowMap[$dowRaw.ToLower()]
        if (-not $dow) {
            throw "Unknown day-of-week '$dowRaw' in trigger '$spec' (expected Mon/Tue/Wed/Thu/Fri/Sat/Sun or full names)"
        }
        $start = Get-CalendarStart $h $m ([bool]$repeatEvery)
        return @"
<CalendarTrigger>
      <StartBoundary>$start</StartBoundary>
      <Enabled>true</Enabled>
      ${rep}<ScheduleByWeek>
        <WeeksInterval>1</WeeksInterval>
        <DaysOfWeek><$dow/></DaysOfWeek>
      </ScheduleByWeek>
    </CalendarTrigger>
"@
    }
    if ($spec -match '^Monthly\s+day=(\d{1,2})\s+(\d{1,2}):(\d{2})$') {
        $d = [int]$Matches[1]; $h = [int]$Matches[2]; $m = [int]$Matches[3]
        if ($h -gt 23 -or $m -gt 59) { throw "Time out of range in trigger '$spec' (expected 00:00-23:59)" }
        if ($d -lt 1 -or $d -gt 31) { throw "Day out of range in trigger '$spec' (expected 1-31)" }
        $start = Get-CalendarStart $h $m ([bool]$repeatEvery)
        return @"
<CalendarTrigger>
      <StartBoundary>$start</StartBoundary>
      <Enabled>true</Enabled>
      ${rep}<ScheduleByMonth>
        <DaysOfMonth><Day>$d</Day></DaysOfMonth>
        <Months><January/><February/><March/><April/><May/><June/><July/><August/><September/><October/><November/><December/></Months>
      </ScheduleByMonth>
    </CalendarTrigger>
"@
    }
    throw "Unknown trigger spec: '$spec'"
}

# ── full Task-XML builder ────────────────────────────────────────────────────
function Build-TaskXml([hashtable]$task, [string]$wantedExec, [string]$wantedArgs,
                       [string]$description, [string]$logonType, [string]$triggerXml) {
    $hidden  = if ($task.hidden)  { 'true' } else { 'false' }
    $enabled = if ($task.enabled) { 'true' } else { 'false' }
    $runlevel = if ($task.runlevel -eq 'highest') { 'HighestAvailable' } else { 'LeastPrivilege' }
    # 'InteractiveToken' is the Task-XML schema's name; CIM returns the same task
    # as 'Interactive' (enum 3), which is why the main loop compares $logonType,
    # not this string.
    $xmlLogonType = if ($logonType -eq 'Password') { 'Password' }
        elseif ($logonType -eq 'S4U') { 'S4U' }
        else { 'InteractiveToken' }
    $escDesc = [System.Security.SecurityElement]::Escape($description)
    $escArgs = [System.Security.SecurityElement]::Escape($wantedArgs)
    $escExec = [System.Security.SecurityElement]::Escape($wantedExec)
    $escUser = [System.Security.SecurityElement]::Escape($task.user)
    # timeout_hours: 0 → no time limit (PT0S). Needed for service-style daemons
    # (agent-servers) that must run indefinitely; a positive value caps runtime.
    $execLimit = if ([int]$task.timeout_hours -le 0) { 'PT0S' } else { "PT$([int]$task.timeout_hours)H" }
    # Optional restart-on-failure: belt-and-suspenders for boot tasks that may
    # still race a slow network even with startup_delay (retry up to Count times).
    $restartXml = ''
    if ($task.restart_count -and [int]$task.restart_count -gt 0) {
        $ri = if ($task.restart_interval) { $task.restart_interval } else { 'PT1M' }
        $restartXml = "`n    <RestartOnFailure><Interval>$ri</Interval><Count>$([int]$task.restart_count)</Count></RestartOnFailure>"
    }
    return @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>$escDesc</Description>
  </RegistrationInfo>
  <Triggers>
    $triggerXml
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$escUser</UserId>
      <LogonType>$xmlLogonType</LogonType>
      <RunLevel>$runlevel</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <Hidden>$hidden</Hidden>
    <Enabled>$enabled</Enabled>
    <ExecutionTimeLimit>$execLimit</ExecutionTimeLimit>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <StartWhenAvailable>true</StartWhenAvailable>$restartXml
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>$escExec</Command>
      <Arguments>$escArgs</Arguments>
    </Exec>
  </Actions>
</Task>
"@
}

# Quote one argument for a Task Scheduler <Arguments> string: wrap in double
# quotes when it contains whitespace or a quote, and escape any embedded double
# quote by doubling it (""), the form the CRT/cmd unquoting understands. Without
# this, a value like `foo "bar"` produced an unbalanced command line.
function Quote-Arg([string]$a) {
    if ($a -match '[\s"]') { return '"' + ($a -replace '"', '""') + '"' }
    return $a
}

# Always-quoted variant for the launcher/script path components below. They used
# to be spliced in as '"' + $path + '"', so a path containing a double quote
# produced an unbalanced command line — exactly what Quote-Arg exists to prevent,
# applied to script_args but not to the paths. Always quoting (rather than
# delegating to Quote-Arg) keeps the emitted Arguments byte-identical for
# ordinary paths, so no task is re-registered just for a quoting change.
function Quote-Path([string]$p) { return '"' + ($p -replace '"', '""') + '"' }

# In kind=exec, inspect a leading script path without consuming the remaining
# arguments. Existing registries can also give an unquoted path with spaces as
# the entire scalar, so keep that interpretation when it names an existing path.
function Get-ExecScriptPath([string]$commandLine) {
    $line = $commandLine.TrimStart()
    if ($line -notmatch '^(?:"(?<path>[^"]+)"|(?<path>[^"\s]+))(?=\s|$)') { return $null }
    $path = $Matches.path
    if ($path -match '^[-/]') { return $null }
    if ($line.StartsWith('"') -or $path -eq $line) {
        if ($path -match '[\\/]') { return $path }
        return $null
    }
    if ($line -notmatch '[\\/]') { return $null }
    if (Test-Path -LiteralPath $line -ErrorAction SilentlyContinue) { return $line }
    # A switch or an existing script file disambiguates an unquoted command
    # line. Keep checking the whole value for an absent standalone path.
    if ($path -match '[\\/]' -and
        ($line.Substring($path.Length) -match '^\s+[-/]' -or
         (Test-Path -LiteralPath $path -PathType Leaf -ErrorAction SilentlyContinue))) {
        return $path
    }
    return $line
}

# ── action builder ───────────────────────────────────────────────────────────
# kind=bash|python|cmd  → wscript.exe + local _run-hidden.vbs (hidden window)
# kind=vbs              → wscript.exe <script.vbs>
# kind=python_local     → python.exe <script.py> (for C:\ scripts independent of mapped drives)
# kind=exec             → arbitrary execute + arguments (for service-style tasks).
#                         yaml: `execute: <path>`, `script: <args>`.
#
# Every wscript invocation carries //B //nologo. `//B` is batch mode: WSH shows
# no banner and, crucially, no MODAL DIALOG on a script error or a WScript.Echo.
# A Password-mode task fires in session 0, where nobody can see — let alone
# dismiss — such a dialog, so the task would sit there holding its slot until
# the execution time limit killed it. //nologo suppresses the host banner for
# the same reason a hidden window is used at all.
$script:WSCRIPT_FLAGS = '//B //nologo'
function Build-Action([hashtable]$task, [string]$launcher) {
    $kind = $task.kind
    $script = $task.script
    $rest = ''
    if ($task.script_args -and $task.script_args.Count -gt 0) {
        $rest = ' ' + (($task.script_args | ForEach-Object { Quote-Arg "$_" }) -join ' ')
    }
    if ($kind -eq 'exec') {
        if (-not $task.execute) { throw "kind=exec requires 'execute:' field in task $($task.name)" }
        $scriptPath = Get-ExecScriptPath $script
        # Preserve a leading path and its argument tail as a command line.
        # A standalone script path still gets the quoting used by older registries.
        $execArgs = if (-not $script) { '' }
            elseif (($scriptPath -and $scriptPath -ne $script) -or $script -match '^/' -or $script -match '\s/c\s') { $script }
            else { Quote-Path $script }
        return @{ execute=$task.execute; arguments=(($execArgs + $rest).TrimStart()); script_path=$scriptPath; work_dir=$null }
    }
    if ($kind -eq 'vbs') {
        return @{ execute='wscript.exe'; arguments=($script:WSCRIPT_FLAGS + ' ' + (Quote-Path $script) + $rest); script_path=$script; work_dir=$null }
    }
    if ($kind -eq 'python_local') {
        $pythonExe = Get-PythonExe
        return @{ execute=$pythonExe; arguments=((Quote-Path $script) + $rest); script_path=$script; work_dir=$null }
    }
    # The launcher keeps a bash/python task's stderr in cron\logs\task-stderr\.
    # An AtStartup/AtLogOn task runs until the next reboot and its file would grow
    # all that time, so it gets the <kind>-daemon mode: the same, without it.
    $mode = $kind
    if (@('bash', 'python') -contains $kind -and @('AtStartup', 'AtLogOn') -contains "$($task.trigger)") {
        $mode = "$kind-daemon"
    }
    return @{ execute='wscript.exe'; arguments=($script:WSCRIPT_FLAGS + ' ' + (Quote-Path $launcher) + ' ' + $mode + ' ' + (Quote-Path $script) + $rest); script_path=$script; work_dir=$null }
}

# ── compare current vs wanted ────────────────────────────────────────────────
# The day(s) of month of a Monthly trigger, from the task's XML ('' = none).
# A Monthly trigger registered through -Xml comes back from CIM as a faceless
# MSFT_TaskTrigger on some builds, without DaysOfMonth: `Monthly day=1` ->
# `day=2` printed `[unchanged]`, and the task kept firing on the old day until
# the next -Force.
function Get-XmlMonthDays([string]$xml) {
    if (-not $xml) { return '' }
    $x = [xml]$xml
    return (@($x.Task.Triggers.CalendarTrigger.ScheduleByMonth.DaysOfMonth.Day | Where-Object { $_ }) -join ',')
}
function Get-CurrentSummary([string]$name) {
    $t = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if (-not $t) { return $null }
    # One more Export-ScheduledTask only for the faceless trigger, not per task.
    # Exported by name and path: `-InputObject $t` fails on these tasks with "The
    # parameter is incorrect", and under a silent catch the day was never read
    # at all. A failure is now printed instead of swallowed.
    $monthDays = ''
    if ("$(($t.Triggers | Select-Object -First 1).CimClass.CimClassName)" -eq 'MSFT_TaskTrigger') {
        try { $monthDays = Get-XmlMonthDays (Export-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop) }
        catch { Write-Host ("   WARN: {0}: day of month not read ({1}) - a day change will go unnoticed" -f $name, $_.Exception.Message) -ForegroundColor Yellow }
    }
    return @{
        monthDays = $monthDays
        exists = $true
        actionCount = @($t.Actions).Count
        triggerCount = @($t.Triggers).Count
        execute = ($t.Actions | Select-Object -First 1).Execute
        args = ($t.Actions | Select-Object -First 1).Arguments
        triggerType = ($t.Triggers | Select-Object -First 1).CimClass.CimClassName
        daysOfWeek = ($t.Triggers | Select-Object -First 1).DaysOfWeek
        startBoundary = ($t.Triggers | Select-Object -First 1).StartBoundary
        bootDelay = "$(($t.Triggers | Select-Object -First 1).Delay)"
        repeatInterval = "$(($t.Triggers | Select-Object -First 1).Repetition.Interval)"
        repeatDuration = "$(($t.Triggers | Select-Object -First 1).Repetition.Duration)"
        restartCount = "$($t.Settings.RestartCount)"
        restartInterval = "$($t.Settings.RestartInterval)"
        user = $t.Principal.UserId
        runLevel = "$($t.Principal.RunLevel)"
        logonType = "$($t.Principal.LogonType)"
        description = $t.Description
        enabled = $t.Settings.Enabled
        hidden = $t.Settings.Hidden
        startWhenAvailable = $t.Settings.StartWhenAvailable
        executionTimeLimit = $t.Settings.ExecutionTimeLimit
    }
}

# ── -Verify -Detail: what Task Scheduler holds, next to what the registry asks ─
# -Verify alone judges state and last result, and a task passes both while it is
# registered with the wrong description, action or trigger: `>-` was the
# description of five tasks for months because nothing ever printed it. Rows are
# @{ field; want; have; same } — `same` is $null where the two sides are written
# differently by construction (a trigger comes back as a CIM class, not as the
# registry's grammar), so only a human can compare them.
function Get-VerifyDetail([hashtable]$task, [hashtable]$current, [string]$launcher, [string]$marker) {
    try {
        $action = Build-Action $task $launcher
    } catch {
        $action = @{ execute = "(cannot build: $($_.Exception.Message))"; arguments = '' }
    }
    $wantDesc = "$marker | $($task.description)"
    $wantTrigger = "$($task.trigger)"
    if ($task.repeat_every) {
        # Get-RepeatDuration, not a local 'P1D' default — the same function the
        # XML and the change detection use. For AtStartup/AtLogOn it answers ''
        # (indefinitely), so `want` used to promise "for P1D" against a task
        # registered to repeat forever.
        $for = Get-RepeatDuration "$($task.trigger)" "$($task.repeat_every)" "$($task.repeat_for)"
        $forText = if ($for) { "for $for" } else { 'indefinitely' }
        $wantTrigger += " every $($task.repeat_every) $forText"
    }
    if ($task.startup_delay) { $wantTrigger += " delay $($task.startup_delay)" }
    $haveTrigger = "$($current.triggerType)" -replace '^MSFT_Task', '' -replace 'Trigger$', ''
    if ($current.startBoundary) {
        try { $haveTrigger += ' ' + ([datetime]$current.startBoundary).ToString('HH:mm') } catch {}
    }
    if ($current.repeatInterval) { $haveTrigger += " every $($current.repeatInterval) for $($current.repeatDuration)" }
    if ($current.bootDelay) { $haveTrigger += " delay $($current.bootDelay)" }
    return @(
        @{ field = 'description'; want = $wantDesc; have = "$($current.description)"
           same = ($wantDesc -ceq "$($current.description)") },
        @{ field = 'execute'; want = "$($action.execute)"; have = "$($current.execute)"
           same = ("$($action.execute)" -eq "$($current.execute)") },
        @{ field = 'arguments'; want = "$($action.arguments)"; have = "$($current.args)"
           same = ((Normalize-TaskArgs $action.arguments) -eq (Normalize-TaskArgs $current.args)) },
        @{ field = 'trigger'; want = $wantTrigger; have = $haveTrigger; same = $null }
    )
}

# Task Scheduler can re-emit a registered task's Arguments string with
# normalized whitespace, so a verbatim compare against the string we built
# would report a phantom change and re-register the task on every run. Collapse
# whitespace runs and trim before comparing (we always join args with single
# spaces, so this hides no real change).
function Normalize-TaskArgs([string]$s) {
    if (-not $s) { return '' }
    return ($s -replace '\s+', ' ').Trim()
}

# ISO-8601 duration (PT4H, P1D, ...) → TimeSpan, so a repetition compare is
# normalization-proof: Task Scheduler may re-emit P1D as PT24H (same span).
# Empty / unparseable → TimeSpan.Zero (treated as "no repetition").
# Task Scheduler re-emits UserId qualified (DOMAIN\user) even when the registry
# asked for a bare name, so a verbatim compare would re-register on every run.
# Compare the bare leaf unless BOTH sides name a domain.
function Test-UserChanged([string]$current, [string]$wanted) {
    if (-not $wanted) { return $false }
    if ($current -match '\\' -and $wanted -match '\\') { return ($current -ne $wanted) }
    return ((($current -split '\\')[-1]) -ne (($wanted -split '\\')[-1]))
}

# An unparsable duration is not zero: zero is what an EMPTY one gives, and a
# <Repetition> with a garbage interval then compared equal to no repetition at
# all and printed [unchanged]. $null equals no TimeSpan: the task is re-registered.
function ConvertTo-DurationSpan([string]$iso) {
    if (-not $iso) { return [TimeSpan]::Zero }
    try { return [System.Xml.XmlConvert]::ToTimeSpan($iso) }
    catch {
        Write-Host ("   WARN: duration '{0}' is not ISO-8601 - treated as changed" -f $iso) -ForegroundColor Yellow
        return $null
    }
}

# ── mapped-drive predicate ───────────────────────────────────────────────────
# Mapped network drives don't exist in session 0 (before user logon), where
# LogonType=Password tasks fire. A Password task whose script/launcher lives on
# a mapped drive registers cleanly, then silently exits 127 with no log. This is
# the fail-loud point: query the ACTUAL drive type rather than inferring "mapped"
# from "not C:". UNC paths (\\host\share) and fixed local drives (C:/D:/...) are
# fine.
#
# System.IO.DriveInfo, not Get-CimInstance Win32_LogicalDisk: a wedged WMI
# service makes that query block forever with no timeout and no output, which
# would hang the elevated syncer inside its own safety predicate (the same hang
# that hit install.ps1's Get-InstallDriveType).
#
# Deliberately no try/catch: the WMI version swallowed failures into "no mapped
# drives", the exact wrong answer this predicate exists to prevent. An
# unexpected throw must abort the sync via $ErrorActionPreference='Stop', not
# quietly register a task doomed to exit 127.
$script:_driveTypes = @{}
function Test-DriveLetterMapped([string]$letter) {
    $letter = $letter.ToUpper()
    if ($script:_driveTypes.ContainsKey($letter)) { return $script:_driveTypes[$letter] }
    $verdict = ((New-Object System.IO.DriveInfo $letter).DriveType -eq [System.IO.DriveType]::Network)
    $script:_driveTypes[$letter] = $verdict
    return $verdict
}
function Test-PathOnMappedDrive([string]$path) {
    if (-not $path) { return $false }
    # UNC (\\host\share) is fine — only drive-letter paths can be mapped.
    if ($path -match '^([A-Za-z]):') { return (Test-DriveLetterMapped $Matches[1]) }
    return $false
}

# Every path a task needs when it fires: its script, its executable and — for
# the kinds Build-Action routes through it — the launcher. The launcher was not
# in the list, so `launcher:` on a mapped drive registered a Password task that
# exits 127 in session 0: the very layout the launcher redistribution below is
# there to handle, and the one case this predicate did not see.
function Get-TaskRunPaths([hashtable]$task, [string]$launcher, [hashtable]$action) {
    $paths = @($action.script_path, $task.execute, $action.execute)
    if (@('vbs', 'python_local', 'exec') -notcontains "$($task.kind)") { $paths += $launcher }
    return @($paths | Where-Object { $_ })
}

# Why a task cannot reach its own files when it fires, or $null. Password and
# S4U tasks both fire in session 0, where no mapped drive exists. An S4U task has
# one more gap: it carries no password, so it has no network credentials either
# (Microsoft: "no access to either the network or encrypted files"), and a share
# is as unreachable to it as a mapped drive is. Registering such a task succeeds;
# every run then fails without a log — and the monitor that would report it runs
# from the same tree. So this is where the task is refused.
function Get-SessionZeroProblem([hashtable]$task, [string]$launcher, [hashtable]$action, [string]$logonType) {
    if ($logonType -eq 'Interactive') { return $null }
    $paths = Get-TaskRunPaths $task $launcher $action
    $mapped = $paths | Where-Object { Test-PathOnMappedDrive $_ } | Select-Object -First 1
    if ($mapped) {
        $fix = if ($logonType -eq 'S4U') { 'Use a local C:\ path.' } else { 'Use a local C:\ path or a UNC \\host\share path.' }
        return "[skipped: mapped drive + $logonType] $($task.name) — '$mapped' is on a mapped network drive (absent in session 0). $fix"
    }
    if ($logonType -eq 'S4U') {
        $share = $paths | Where-Object { $_ -match '^\\\\' } | Select-Object -First 1
        if ($share) {
            return "[skipped: network path + S4U] $($task.name) — '$share' is on a network share, and an S4U task has no network credentials. Use a local C:\ path, or logon_type: password."
        }
    }
    return $null
}

# Is it ours? ONE predicate for the removal path (-Unregister) and the
# foreign-task guard of the sync. The syncer writes the description as
# "$marker | ...", so the marker must lead: matched anywhere (-like), somebody
# else's task that merely mentions the marker counted as ours to delete.
function Test-ManagedDescription([string]$description, [string]$marker) {
    return [bool]($description -and $marker -and $description.StartsWith($marker))
}

# ── main ─────────────────────────────────────────────────────────────────────
$reg = Parse-RegistryYaml $RegistryPath
$launcher = $reg.launcher
$marker   = $reg.managed_marker
if (-not $launcher) { Write-Host "ERROR: launcher not set in registry" -ForegroundColor Red; exit 1 }
# Catch the shipped template placeholders before Test-Path chokes on the
# illegal '<' / '>' path characters (which would otherwise emit a cryptic
# error and abort even a -DryRun). Tell the user to substitute them.
if ($launcher -match '<[^>]+>') {
    Write-Host "ERROR: registry still contains placeholders (e.g. '$launcher')." -ForegroundColor Red
    Write-Host "       Replace <bundle-install-path> / <user> in $RegistryPath before running." -ForegroundColor Red
    exit 1
}
# An -Only name the registry does not have is a typo or a stale name: such a task
# was skipped in silence, and the sync reported success without touching what it
# was called for. For every mode below.
if ($Only) {
    $registryNames = @($reg.tasks | ForEach-Object { $_.name })
    $unknown = @($Only | Where-Object { $registryNames -notcontains $_ })
    if ($unknown) {
        Write-Host "ERROR: -Only: not in the registry: $($unknown -join ', ')" -ForegroundColor Red
        exit 1
    }
}
# ── -Unregister: registry-driven removal ─────────────────────────────────────
# The counterpart of the sync. Without it the only documented way to remove the
# tasks was a hand-typed `schtasks /delete`, which is exactly the direct
# manipulation this project forbids everywhere else — and it left registry.yaml
# describing tasks that no longer exist. Only tasks carrying the marker are
# removed: a same-named task somebody else created is not ours to delete.
if ($Unregister) {
    Write-Host ""
    Write-Host "=== sync-tasks.ps1 -Unregister ===" -ForegroundColor Cyan
    Write-Host "Registry: $RegistryPath"
    Write-Host "DryRun:   $DryRun"
    Write-Host ""
    $removed = 0; $absent = 0; $foreign = 0; $failed = 0
    foreach ($task in $reg.tasks) {
        if ($Only -and ($Only -notcontains $task.name)) { continue }
        $cur = Get-ScheduledTask -TaskName $task.name -ErrorAction SilentlyContinue
        if (-not $cur) { Write-Host ("[absent   ] " + $task.name) -ForegroundColor DarkGray; $absent++; continue }
        if (-not (Test-ManagedDescription "$($cur.Description)" $marker)) {
            Write-Host ("[skipped: foreign task] " + $task.name + " — no '" + $marker + "' marker, not deleting") -ForegroundColor DarkYellow
            $foreign++
            continue
        }
        if ($DryRun) { Write-Host ("[would remove] " + $task.name) -ForegroundColor Yellow; $removed++; continue }
        try {
            Unregister-ScheduledTask -TaskName $task.name -Confirm:$false -ErrorAction Stop
            Write-Host ("[removed  ] " + $task.name) -ForegroundColor Green
            $removed++
        } catch {
            Write-Host ("[FAILED   ] " + $task.name + " — " + $_.Exception.Message) -ForegroundColor Red
            $failed++
        }
    }
    Write-Host ""
    Write-Host "=== Summary === removed: $removed  absent: $absent  foreign (kept): $foreign  failed: $failed" -ForegroundColor Cyan
    try { Stop-Transcript | Out-Null } catch {}
    if ($failed -gt 0) { exit 2 }
    exit 0
}

# ── -Verify: is the night actually working? ──────────────────────────────────
# READ-ONLY and needs no elevation. Until this existed the only way to answer
# "are my scheduled tasks in the state the registry describes, and did they
# succeed?" was a hand-typed `schtasks /query` — the direct manipulation this
# project forbids everywhere else. scripts/self-test.ps1 calls it.
if ($Verify) {
    Write-Host ""
    Write-Host "=== sync-tasks.ps1 -Verify ===" -ForegroundColor Cyan
    Write-Host "Registry: $RegistryPath"
    Write-Host ""
    $okCount = 0; $warn = 0; $absent = 0
    foreach ($task in $reg.tasks) {
        if ($Only -and ($Only -notcontains $task.name)) { continue }
        if ("$($task.platform)".ToLower() -eq 'posix') { continue }
        # The reading Build-TaskXml registers by. `-not (… -eq $false)` took an
        # `enabled:` with no value for enabled, while the sync had registered
        # that task Disabled — and every -Verify then warned about a state the
        # syncer itself had produced. (A missing key is $true: the parser's default.)
        $enabledInRegistry = [bool]$task.enabled
        $cur = Get-ScheduledTask -TaskName $task.name -ErrorAction SilentlyContinue
        if (-not $cur) {
            if ($enabledInRegistry) {
                Write-Host ("[MISSING  ] " + $task.name + " — enabled in registry.yaml but not registered") -ForegroundColor Red
                $warn++
            } else {
                Write-Host ("[absent   ] " + $task.name + " — disabled in registry.yaml") -ForegroundColor DarkGray
                $absent++
            }
            continue
        }
        $info = Get-ScheduledTaskInfo -TaskName $task.name -ErrorAction SilentlyContinue
        $state = "$($cur.State)"
        $last = if ($info) { $info.LastTaskResult } else { $null }
        $lastRun = if ($info -and $info.LastRunTime) { $info.LastRunTime.ToString('yyyy-MM-dd HH:mm') } else { 'never' }
        $next = if ($info -and $info.NextRunTime -and $info.NextRunTime.Year -gt 1) { $info.NextRunTime.ToString('yyyy-MM-dd HH:mm') } else { 'none' }
        $line = "$($task.name) — state=$state last=$last ($lastRun) next=$next"
        # 0 ok, 267009 running, 267011 not yet run, 267014 stopped by the user.
        $okCodes = @(0, 267009, 267011, 267014)
        if ($enabledInRegistry -and $state -eq 'Disabled') {
            Write-Host ("[WARN     ] " + $line + " — enabled in registry.yaml, Disabled in Task Scheduler") -ForegroundColor Yellow
            $warn++
        } elseif ($null -ne $last -and $okCodes -notcontains $last) {
            Write-Host ("[WARN     ] " + $line + " — last run failed") -ForegroundColor Yellow
            $warn++
        } else {
            Write-Host ("[ok       ] " + $line) -ForegroundColor Green
            $okCount++
        }
        # Printed, not judged: a difference here is what `sync` is for, and
        # -Verify's exit code keeps meaning "is the night working".
        if ($Detail) {
            foreach ($row in (Get-VerifyDetail $task (Get-CurrentSummary $task.name) $launcher $marker)) {
                if ($row.same -eq $true) {
                    Write-Host ("            {0,-11} {1}" -f $row.field, $row.want) -ForegroundColor DarkGray
                } else {
                    $color = if ($row.same -eq $false) { 'Yellow' } else { 'DarkGray' }
                    Write-Host ("            {0,-11} want: {1}" -f $row.field, $row.want) -ForegroundColor $color
                    Write-Host ("            {0,-11} have: {1}" -f '', $row.have) -ForegroundColor $color
                }
            }
        }
    }
    Write-Host ""
    Write-Host "=== Summary === ok: $okCount  warn: $warn  absent (disabled): $absent" -ForegroundColor Cyan
    try { Stop-Transcript | Out-Null } catch {}
    if ($warn -gt 0) { exit 4 }
    exit 0
}

# ── launcher redistribution ──────────────────────────────────────────────────
# The canonical _run-hidden.vbs ships with the bundle at <install>\bin\ and is
# versioned. `launcher:` may point somewhere else entirely — that is the
# documented workaround for a bundle living on a mapped drive or a share, which
# Password tasks cannot see from session 0, so the launcher has to be copied to
# a local C:\ path. Once those two paths differ, nothing kept them in step: a
# bundle update fixed the shipped launcher while every task kept invoking the
# stale copy, and a hand-edit of the deployed copy lived on one machine and
# never made it back into git.
# Copy byte-for-byte — the .vbs is UTF-8 without BOM with LF endings, and
# rewriting its contents from PowerShell would change both.
$masterLauncher = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'bin\_run-hidden.vbs'
$masterIsLauncher = $false
if ((Test-Path $masterLauncher) -and (Test-Path $launcher)) {
    # Same file (the usual in-place install) — nothing to distribute.
    $masterIsLauncher = ((Resolve-Path -LiteralPath $masterLauncher).Path -eq (Resolve-Path -LiteralPath $launcher).Path)
}
if ((Test-Path $masterLauncher) -and -not $masterIsLauncher) {
    $needCopy = $true
    if (Test-Path $launcher) {
        $needCopy = ((Get-Sha256 $masterLauncher) -ne (Get-Sha256 $launcher))
    }
    if (-not $needCopy) {
        Write-Host "[launcher ] up to date" -ForegroundColor DarkGray
    } elseif ($DryRun) {
        Write-Host "[would update launcher] $launcher <- $masterLauncher" -ForegroundColor Yellow
    } else {
        $launcherDir = Split-Path -Parent $launcher
        if (-not (Test-Path $launcherDir)) {
            New-Item -ItemType Directory -Force -Path $launcherDir | Out-Null
        }
        Copy-Item -LiteralPath $masterLauncher -Destination $launcher -Force
        Write-Host "[launcher ] updated from $masterLauncher" -ForegroundColor Green
    }
} elseif (-not (Test-Path $masterLauncher)) {
    Write-Host "WARNING: shipped launcher missing at $masterLauncher — redistribution skipped" -ForegroundColor DarkYellow
}

# A dry run that just reported "[would update launcher]" must not then abort on
# the very file it said it would install — the preview would show nothing at all
# on a first sync.
if (-not (Test-Path $launcher) -and -not ($DryRun -and (Test-Path $masterLauncher))) {
    Write-Host "ERROR: launcher missing at $launcher" -ForegroundColor Red; exit 1
}

Write-Host ""
Write-Host "=== sync-tasks.ps1 ===" -ForegroundColor Cyan
Write-Host "Registry: $RegistryPath"
Write-Host "Launcher: $launcher"
Write-Host "DryRun:   $DryRun"
if ($Only) { Write-Host "Only:     $($Only -join ', ')" }
Write-Host "Tasks in registry: $($reg.tasks.Count)"
Write-Host ""

# posix_only is its own count: those are left out by design, and counted as
# `skipped` they made every sync of the shipped registry — which carries the
# POSIX task monitor — exit 3, a partial sync that was nothing of the kind.
$summary = @{ created = 0; updated = 0; unchanged = 0; skipped = 0; failed = 0; posix_only = 0 }

foreach ($task in $reg.tasks) {
    if ($Only -and ($Only -notcontains $task.name)) { continue }

    # `platform: posix` means the task belongs to systemd/launchd (see
    # scripts/gen-scheduler.py). Registering it in Task Scheduler produced a task
    # that fires a script written for another OS — and the field existed
    # precisely to say it should not.
    if ("$($task.platform)".ToLower() -eq 'posix') {
        Write-Host ("[skipped: posix-only] " + $task.name + " — platform: posix, this task belongs to systemd/launchd") -ForegroundColor DarkGray
        Add-PlanRow $task.name skip @() platform
        $summary.posix_only++
        continue
    }

    try {
        $actionInfo = Build-Action $task $launcher
    } catch {
        Write-Host ("[skipped  ] " + $task.name + " — action: " + $_.Exception.Message) -ForegroundColor DarkYellow
        Add-PlanRow $task.name skip @() invalid-action
        $summary.skipped++
        continue
    }
    $wantedExec = $actionInfo.execute
    $wantedArgs = $actionInfo.arguments
    try {
        $triggerXml = Build-XmlTrigger $task.trigger $task.startup_delay $task.repeat_every $task.repeat_for
    } catch {
        Write-Host ("[skipped  ] " + $task.name + " — trigger: " + $_.Exception.Message) -ForegroundColor DarkYellow
        Add-PlanRow $task.name skip @() invalid-trigger
        $summary.skipped++
        continue
    }
    $logonType = if ($task.logon_type -eq 'interactive') { 'Interactive' }
        elseif ($task.logon_type -eq 's4u') { 'S4U' }
        else { 'Password' }

    # Fail-loud on the mapped-drive + session-0 footgun (see Get-SessionZeroProblem).
    # claude-task-monitor.sh is only a daily backstop; this is primary enforcement.
    $sessionZeroProblem = Get-SessionZeroProblem $task $launcher $actionInfo $logonType
    if ($sessionZeroProblem) {
        Write-Host $sessionZeroProblem -ForegroundColor DarkYellow
        Add-PlanRow $task.name skip @() session-zero-path
        $summary.skipped++
        continue
    }

    # The target must exist. Registering a task whose script/executable is not
    # there produces a perfectly valid scheduled task that fails every night with
    # exit 127 and writes no log — a "registered successfully" that never ran.
    # Checked here, at registration, where the answer is still actionable.
    # Build-Action has already separated an exec script path from its arguments.
    $targets = @()
    if ($task.kind -eq 'exec') { $targets += $task.execute }
    $targets += $actionInfo.script_path
    $missing = $targets | Where-Object {
        $_ -and ($_ -match '[\\/]') -and -not (Test-Path -LiteralPath $_)
    } | Select-Object -First 1
    if ($missing) {
        Write-Host ("[skipped: missing target] " + $task.name + " — '" + $missing + "' does not exist") -ForegroundColor DarkYellow
        Add-PlanRow $task.name skip @() missing-target
        $summary.skipped++
        continue
    }

    $description = $marker + " | " + $task.description

    $current = Get-CurrentSummary $task.name

    # A same-named task that this registry never created belongs to somebody
    # else: Register-ScheduledTask -Force would silently replace it, breaking the
    # documented "tasks outside the registry are left alone" contract. Taking one
    # over must be a deliberate act (-Adopt).
    if ($current -and -not $Adopt -and -not (Test-ManagedDescription "$($current.description)" $marker)) {
        Write-Host ("[skipped: foreign task] " + $task.name + " — existing task has no '" + $marker + "' marker; not overwriting. Re-run with -Adopt to take it over.") -ForegroundColor DarkYellow
        Add-PlanRow $task.name skip @() foreign-task
        $summary.skipped++
        continue
    }

    $action_needs_change = $true
    $enabled_needs_change = $false
    $desc_needs_change = $false
    $logontype_needs_change = $false
    $user_needs_change = $false
    $swa_needs_change = $false
    $runlevel_needs_change = $false
    $hidden_needs_change = $false
    $timeout_needs_change = $false
    $trigger_needs_change = $false
    $triggertype_needs_change = $false
    $dow_needs_change = $false
    $dom_needs_change = $false
    $delay_needs_change = $false
    $restart_needs_change = $false
    $repeat_needs_change = $false
    $wantedDelay = if ($task.startup_delay) { "$($task.startup_delay)" } else { '' }
    $wantedRepeatEvery = if ($task.repeat_every) { "$($task.repeat_every)" } else { '' }
    # The same function Build-XmlTrigger registers with — not a second guess at
    # its default, which is how the two used to disagree.
    $wantedRepeatFor = Get-RepeatDuration "$($task.trigger)" "$($task.repeat_every)" "$($task.repeat_for)"
    $wantedRestartCount = if ($task.restart_count) { "$([int]$task.restart_count)" } else { '0' }
    $wantedRestartInterval = if ($task.restart_count -and [int]$task.restart_count -gt 0) {
        if ($task.restart_interval) { "$($task.restart_interval)" } else { 'PT1M' }
    } else { '' }
    if ($current) {
        $action_needs_change = ($current.actionCount -ne 1) -or ($current.execute -ne $wantedExec) -or ((Normalize-TaskArgs $current.args) -ne (Normalize-TaskArgs $wantedArgs))
        $enabled_needs_change = ([bool]$current.enabled -ne [bool]$task.enabled)
        # Full description compare (covers both the marker and the description text).
        $desc_needs_change = ([string]$current.description -ne $description)
        $logontype_needs_change = ($current.logonType -ne $logonType)
        $user_needs_change = Test-UserChanged "$($current.user)" "$($task.user)"
        $swa_needs_change = (-not [bool]$current.startWhenAvailable)
        $wantedRunLevel = if ($task.runlevel -eq 'highest') { 'Highest' } else { 'Limited' }
        $runlevel_needs_change = ("$($current.runLevel)" -ne $wantedRunLevel)
        $hidden_needs_change = ([bool]$current.hidden -ne [bool]$task.hidden)
        # Mirror Build-TaskXml: timeout_hours<=0 → PT0S (unlimited), else PTnH.
        $wantedExecLimit = if ([int]$task.timeout_hours -le 0) { 'PT0S' } else { "PT$([int]$task.timeout_hours)H" }
        $timeout_needs_change = ("$($current.executionTimeLimit)" -ne $wantedExecLimit)
        $delay_needs_change = ("$($current.bootDelay)" -ne $wantedDelay)
        $restart_needs_change = ("$($current.restartCount)" -ne $wantedRestartCount) -or `
            ($wantedRestartCount -ne '0' -and "$($current.restartInterval)" -ne $wantedRestartInterval)
        # Repetition (<Repetition> Interval/Duration): every other trigger
        # attribute is compared but this one was not, so editing repeat_every /
        # repeat_for in the registry never propagated. Compare as durations
        # (empty-vs-empty when unset).
        $repeat_needs_change =
            ((ConvertTo-DurationSpan $current.repeatInterval) -ne (ConvertTo-DurationSpan $wantedRepeatEvery)) -or `
            ((ConvertTo-DurationSpan $current.repeatDuration) -ne (ConvertTo-DurationSpan $wantedRepeatFor))
        # Compare trigger TYPE (Daily→Weekly etc. must not report "unchanged").
        # Everything registers via XML but reads back differently: CIM types
        # Daily/Weekly/AtLogOn/AtStartup with their own classes, while Monthly
        # comes back as the base MSFT_TaskTrigger on some builds and as
        # MSFT_TaskMonthlyTrigger on others. Expecting the monthly class alone
        # re-registered every Monthly task on every sync, so accept a SET.
        $wantedTriggerTypes = if ($task.trigger -eq 'AtLogOn') { @('MSFT_TaskLogonTrigger') }
            elseif ($task.trigger -eq 'AtStartup')      { @('MSFT_TaskBootTrigger') }
            elseif ($task.trigger -match '^Daily\s')    { @('MSFT_TaskDailyTrigger') }
            elseif ($task.trigger -match '^Weekly\s')   { @('MSFT_TaskWeeklyTrigger') }
            elseif ($task.trigger -match '^Monthly')    { @('MSFT_TaskMonthlyTrigger', 'MSFT_TaskTrigger') }
            else                                        { @('MSFT_TaskTrigger') }
        $wantedTriggerType = $wantedTriggerTypes -join ' | '
        # The XML emits one action and one trigger; a matching first object
        # must not hide missing or extra objects (ported from the meta-repo).
        $triggertype_needs_change = ($current.triggerCount -ne 1) -or ($wantedTriggerTypes -notcontains "$($current.triggerType)")
        # Compare day-of-week for Weekly triggers (bitmask: Sun=1..Sat=64).
        if ($task.trigger -match '^Weekly\s+(\w+)\s' -and $null -ne $current.daysOfWeek) {
            $dowBits = @{ sun=1; mon=2; tue=4; wed=8; thu=16; fri=32; sat=64 }
            $wantedDow = $dowBits[$Matches[1].Substring(0,3).ToLower()]
            if ($wantedDow) { $dow_needs_change = ([int]$current.daysOfWeek -ne [int]$wantedDow) }
        }
        # Day of month for Monthly (CIM may not carry it - see Get-XmlMonthDays).
        # An export that could not be read invents no difference, as above.
        if ($task.trigger -match '^Monthly\s+day=(\d{1,2})\s' -and $current.monthDays) {
            $dom_needs_change = ($current.monthDays -ne "$([int]$Matches[1])")
        }
        # Compare time-of-day for calendar triggers (Daily/Weekly/Monthly HH:MM).
        if ($task.trigger -match '(\d{1,2}):(\d{2})\s*$') {
            $wantedTime = '{0:D2}:{1}' -f [int]$Matches[1], $Matches[2]
            $currentTime = $null
            if ($current.startBoundary) {
                try { $currentTime = ([datetime]$current.startBoundary).ToString('HH:mm') } catch {}
            }
            $trigger_needs_change = ($currentTime -ne $wantedTime)
        }
    }
    # WHY a task counts as changed. Without this list `[updated]` is a verdict
    # with no reasoning: a task that re-registers on every sync because one
    # field never matches looks exactly like a task with a real registry edit,
    # and the permanent drift hides the genuine change. Both the AtLogOn <Delay>
    # gap and the Monthly trigger-type mismatch above were found this way.
    $changeReasons = @()
    $changeFields = @()
    if ($current) {
        $checks = [ordered]@{
            action      = @($action_needs_change,      $wantedArgs,             $current.args)
            actionCount = @(($current.actionCount -ne 1), '1',                  "$($current.actionCount)")
            triggerCount = @(($current.triggerCount -ne 1), '1',                "$($current.triggerCount)")
            enabled     = @($enabled_needs_change,     "$($task.enabled)",      "$($current.enabled)")
            description = @($desc_needs_change,        $description,            $current.description)
            logonType   = @($logontype_needs_change,   $logonType,              $current.logonType)
            user        = @($user_needs_change,        "$($task.user)",         "$($current.user)")
            startWhenAvailable = @($swa_needs_change,  'True',                  "$($current.startWhenAvailable)")
            runLevel    = @($runlevel_needs_change,    $wantedRunLevel,         "$($current.runLevel)")
            hidden      = @($hidden_needs_change,      "$($task.hidden)",       "$($current.hidden)")
            timeout     = @($timeout_needs_change,     $wantedExecLimit,        "$($current.executionTimeLimit)")
            triggerTime = @($trigger_needs_change,     $task.trigger,           "$($current.startBoundary)")
            triggerType = @($triggertype_needs_change, $wantedTriggerType,      "$($current.triggerType)")
            daysOfWeek  = @($dow_needs_change,         $task.trigger,           "$($current.daysOfWeek)")
            daysOfMonth = @($dom_needs_change,         $task.trigger,           "$($current.monthDays)")
            delay       = @($delay_needs_change,       $wantedDelay,            "$($current.bootDelay)")
            restart     = @($restart_needs_change,     "$wantedRestartCount/$wantedRestartInterval", "$($current.restartCount)/$($current.restartInterval)")
            repetition  = @($repeat_needs_change,      "$wantedRepeatEvery/$wantedRepeatFor",        "$($current.repeatInterval)/$($current.repeatDuration)")
        }
        foreach ($k in $checks.Keys) {
            if ($checks[$k][0]) {
                $changeReasons += "$k (want '$($checks[$k][1])' / have '$($checks[$k][2])')"
                $changeFields += switch ($k) {
                    actionCount { 'action' }
                    { $_ -in @('triggerCount', 'triggerTime', 'triggerType', 'daysOfWeek', 'daysOfMonth') } { 'trigger' }
                    default { $k }
                }
            }
        }
    }
    $verb = if ($current) {
        if ($Force -or $changeReasons.Count -gt 0) { 'updated' } else { 'unchanged' }
    } else { 'created' }

    if ($PlanJson) {
        $action = @{ created = 'create'; updated = 'update'; unchanged = 'keep' }[$verb]
        $reason = if ($verb -eq 'updated' -and -not $changeFields) { 'force' }
        Add-PlanRow $task.name $action @($changeFields | Sort-Object -Unique) $reason
        $summary[$verb]++
        continue
    }
    Write-Host ("[{0,-9}] {1}" -f $verb, $task.name) -ForegroundColor (
        @{ created='Green'; updated='Yellow'; unchanged='DarkGray'; skipped='DarkGray'; failed='Red' }[$verb]
    )
    if ($verb -eq 'unchanged') { $summary[$verb]++ ; continue }
    if ($verb -eq 'updated') {
        if ($changeReasons.Count -gt 0) {
            foreach ($r in $changeReasons) { Write-Host ("   changed: " + $r) -ForegroundColor DarkGray }
        } else {
            Write-Host "   changed: (-Force)" -ForegroundColor DarkGray
        }
    }

    if ($DryRun) {
        # The executable too: for python_local it is the interpreter resolved
        # from PYTHON_EXE, and a bare `python.exe` here is a task session 0
        # cannot start — invisible in the arguments alone.
        Write-Host ("   wanted exec: " + $wantedExec) -ForegroundColor DarkGray
        Write-Host ("   wanted args: " + $wantedArgs) -ForegroundColor DarkGray
        if ($current) { Write-Host ("   current args: " + $current.args) -ForegroundColor DarkGray }
        $summary[$verb]++
        continue
    }

    try {
        $xml = Build-TaskXml $task $wantedExec $wantedArgs $description $logonType $triggerXml
        $xmlParams = @{
            TaskName    = $task.name
            Xml         = $xml
            Force       = $true
            ErrorAction = 'Stop'
        }
        # Only Password registers with the stored secret. S4U needs none — that is
        # the point of it — and InteractiveToken borrows a live session, so for
        # both the principal in the XML is the whole registration.
        if ($logonType -eq 'Password') {
            $xmlParams.User     = $task.user
            $xmlParams.Password = (Get-StoredPassword)
        }
        Register-ScheduledTask @xmlParams | Out-Null
        $summary[$verb]++
    } catch {
        Write-Host ("   FAILED: " + $_.Exception.Message) -ForegroundColor Red
        $summary.failed++
    }
}

# Drop the cached decrypted password once every task is registered — keeping a
# cleartext copy alive in a script-scope variable for the rest of the run is
# needless exposure. This shortens the window rather than guaranteeing erasure
# (System.String is immutable, so this only releases the reference for GC), but
# it is cheap defense-in-depth; the secret stays DPAPI-encrypted at rest.
$script:_cachedPassword = $null
[System.GC]::Collect()

Write-Host ""
if ($PlanJson) {
    @{ scheduler = 'windows'; tasks = @($planRows.ToArray()) } | ConvertTo-Json -Depth 6
}
Write-Host "=== Summary ===" -ForegroundColor Cyan
$summary.GetEnumerator() | Sort-Object Name | ForEach-Object {
    Write-Host ("  {0,-10} {1}" -f $_.Key, $_.Value)
}
if ($summary.failed -gt 0) { exit 2 }
# A skipped task is a task the registry asked for and the scheduler did not get.
# Exiting 0 made the installer print "registered" for a set that was quietly
# incomplete — the caller must be able to tell a full sync from a partial one.
if ($summary.skipped -gt 0) {
    Write-Host ""
    Write-Host "PARTIAL: $($summary.skipped) task(s) skipped — see the lines above." -ForegroundColor Yellow
    exit 3
}
exit 0
