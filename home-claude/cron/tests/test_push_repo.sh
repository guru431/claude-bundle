#!/bin/bash
# Test push_repo() from git-push-all.sh on temp git repos (each with its own
# bare origin). Covers the security invariants (.env exclusion, protected-
# deletion guard) and push behaviour (including already-committed-but-unpushed
# commits, which the old copy-pasted blocks skipped).
# Run: bash cron/tests/test_push_repo.sh
#
# Integration level, by measurement: 172 s under Git Bash, where every process
# costs 40-100 ms, and seconds on Linux. The publication gate (ci-precheck.py)
# leaves it to CI, which runs every suite.
# test-level: integration
#
# File-scope SC2034: this harness drives a SOURCED script, so several of the
# globals it sets (DRY_RUN, the counters) are read there and never here. The
# resets after each scenario have no reader at all by design — leaving a flag
# set would silently neuter every test appended below.
# shellcheck disable=SC2034
set -u

SCRIPT="$(cd "$(dirname "$0")/.." && pwd)/git-push-all.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

export BUNDLE_ROOT="$TMP/bundle"
mkdir -p "$BUNDLE_ROOT/cron"
printf '#!/bin/bash\nexit 0\n' > "$BUNDLE_ROOT/cron/telegram-send.sh"  # stub
chmod +x "$BUNDLE_ROOT/cron/telegram-send.sh"
export LOG_FILE="$TMP/test.log"
export GIT_PUSH_ALL_DRY_RUN=0   # real commit/push into a local bare origin

# The path is computed at runtime, so shellcheck can't follow it.
# shellcheck source=/dev/null
GIT_PUSH_ALL_LIB=1 source "$SCRIPT"

# Without the secret-scan lib, guard_secrets fail-closed skips EVERY repo — the
# tests below would then exercise a fiction and fail with an opaque
# "pushed != 1". Fail immediately, and on the real cause.
if ! command -v secret_scan_diff >/dev/null 2>&1; then
    echo "FAIL: secret_scan_diff not loaded — cron/lib/secret-scan.sh was not picked up by 'source $SCRIPT'"
    exit 1
fi

fail() { echo "FAIL: $1"; echo "--- log ---"; cat "$LOG_FILE" 2>/dev/null; exit 1; }

mkrepo() {  # <dir> — repo with its own bare origin and an initial pushed commit
    local d="$1" o="$1.origin.git"
    git init -q --bare "$o"
    git init -q "$d"; git -C "$d" config user.email t@t; git -C "$d" config user.name t
    git -C "$d" remote add origin "$o"
    echo init > "$d/app.py"; git -C "$d" add -A; git -C "$d" commit -qm init
    git -C "$d" push -q origin "$(git -C "$d" rev-parse --abbrev-ref HEAD)"
}
br() { git -C "$1" rev-parse --abbrev-ref HEAD; }
# failed_repos is read by push_repo() in the sourced script, not here.
# shellcheck disable=SC2034
reset_counters() { pushed=0; skipped=0; failed=0; failed_repos=""; }

# === Test 1: .env excluded from the auto-commit; code committed and pushed ===
R1="$TMP/r1"; mkrepo "$R1"
echo "SECRET=abc" > "$R1/.env"; echo "code2" > "$R1/app2.py"
reset_counters; push_repo "$R1" "r1" "Auto-commit: test"
git -C "$R1" show --name-only --format= HEAD | grep -qx '.env'   && fail "T1: .env reached the commit"
git -C "$R1" show --name-only --format= HEAD | grep -qx 'app2.py' || fail "T1: app2.py not committed"
[ -f "$R1/.env" ] || fail "T1: .env vanished from the working tree"
[ "$pushed" = "1" ] || fail "T1: pushed != 1 (got $pushed)"

# === Test 2: up to date → skip, no push ===
R2="$TMP/r2"; mkrepo "$R2"
reset_counters; push_repo "$R2" "r2" "Auto-commit: test"
{ [ "$skipped" = "1" ] && [ "$pushed" = "0" ] && [ "$failed" = "0" ]; } || fail "T2: expected a skip (skipped=$skipped pushed=$pushed failed=$failed)"

# === Test 3: an already-committed, unpushed commit is pushed when the working
#             tree holds nothing but .env ===
R3="$TMP/r3"; mkrepo "$R3"
echo b > "$R3/b.txt"; git -C "$R3" add -A; git -C "$R3" commit -qm second   # not pushed
echo "SECRET=x" > "$R3/.env"
reset_counters; push_repo "$R3" "r3" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T3: unpushed commit was not sent (pushed=$pushed)"
[ "$(git -C "$R3" rev-parse HEAD)" = "$(git -C "$R3" rev-parse "origin/$(br "$R3")")" ] || fail "T3: origin did not catch up with local"

# === Test 4: detached HEAD → skip, no commit ===
R4="$TMP/r4"; mkrepo "$R4"
echo b > "$R4/app.py"; git -C "$R4" add -A; git -C "$R4" commit -qm two
git -C "$R4" checkout -q HEAD~1   # detached
echo c > "$R4/dirty.txt"
reset_counters; push_repo "$R4" "r4" "Auto-commit: test"
{ [ "$skipped" = "1" ] && [ "$pushed" = "0" ]; } || fail "T4: detached HEAD must be skipped (skipped=$skipped pushed=$pushed)"

# === Test 5: deletion of a protected file is not committed (guard) ===
R5="$TMP/r5"; mkrepo "$R5"
echo data > "$R5/FINDINGS.md"; git -C "$R5" add -A; git -C "$R5" commit -qm addfind
git -C "$R5" push -q origin "$(br "$R5")"
rm "$R5/FINDINGS.md"; echo more >> "$R5/app.py"
reset_counters; push_repo "$R5" "r5" "Auto-commit: test"
git -C "$R5" show --name-only --format= HEAD | grep -qx 'FINDINGS.md' && fail "T5: FINDINGS.md deletion was committed (guard broken)"
git -C "$R5" show --name-only --format= HEAD | grep -qx 'app.py'      || fail "T5: app.py not committed"

# === Test 6: a secret in an ALREADY-COMMITTED, unpushed commit blocks the push ==
# The staged-diff guard never sees this one: the tree is clean, the commit was
# made earlier (by hand, by a previous run, or with --no-verify). Before the
# outgoing scan this went straight to `git push`.
R6="$TMP/r6"; mkrepo "$R6"
printf 'token = "ghp_%s"\n' "0123456789abcdefghij0123456789" > "$R6/leak.py"
git -C "$R6" add -A; git -C "$R6" commit -qm "oops" >/dev/null 2>&1
reset_counters; push_repo "$R6" "r6" "Auto-commit: test"
[ "$pushed" = "0" ] || fail "T6: a secret in an unpushed commit was PUSHED (pushed=$pushed)"
[ "$failed" = "1" ] || fail "T6: repo not counted as failed (failed=$failed)"
[ "$(git -C "$R6" rev-parse "origin/$(br "$R6")")" != "$(git -C "$R6" rev-parse HEAD)" ] \
    || fail "T6: origin received the leaking commit"

# === Test 7: a rejecting pre-commit hook fails the repo (no phantom success) ===
# The commit fails, the tree stays dirty, local == remote — which used to read as
# "up to date" and let the whole sweep exit 0 with the work never leaving the box.
R7="$TMP/r7"; mkrepo "$R7"
mkdir -p "$R7/.git/hooks"
printf '#!/bin/sh\nexit 1\n' > "$R7/.git/hooks/pre-commit"
chmod +x "$R7/.git/hooks/pre-commit"
echo change >> "$R7/app.py"
reset_counters; push_repo "$R7" "r7" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T7: rejected commit not counted as failed (failed=$failed)"
[ "$pushed" = "0" ] || fail "T7: pushed despite a failed commit (pushed=$pushed)"
[ -n "$(git -C "$R7" status --porcelain)" ] || fail "T7: tree should still be dirty"

# === Test 8: a secret in the WORKING TREE fails the repo (staged-diff guard) ===
# Same event class as T6, one step earlier. It used to count as `skipped`, so a
# blocked secret left the sweep exiting 0 — green in the monitor, with Telegram
# (optional by design) as the only signal.
R8="$TMP/r8"; mkrepo "$R8"
printf 'token = "ghp_%s"\n' "0123456789abcdefghij0123456789" > "$R8/leak.py"
reset_counters; push_repo "$R8" "r8" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T8: staged secret not counted as failed (failed=$failed)"
[ "$pushed" = "0" ] || fail "T8: pushed despite a staged secret (pushed=$pushed)"
git -C "$R8" log --oneline | grep -q oops && fail "T8: leaking change was committed"
[ "$(git -C "$R8" rev-list --count HEAD)" = "1" ] || fail "T8: an extra commit was created"

# === Test 9: dry-run REPORTS a secret it would have blocked ===
# Dry-run leaves the index alone (no `git add`), so the staged guard had nothing
# to look at and the preview reported a clean night for a repo the real sweep
# refuses. A preview that disagrees with the run in exactly the gate the run
# exists for is worse than no preview.
R9="$TMP/r9"; mkrepo "$R9"
printf 'token = "ghp_%s"\n' "0123456789abcdefghij0123456789" > "$R9/leak.py"
: > "$LOG_FILE"
DRY_RUN=1
reset_counters; push_repo "$R9" "r9" "Auto-commit: test"
DRY_RUN=0
grep -q "REPO WOULD BE BLOCKED" "$LOG_FILE" || fail "T9: dry-run did not report the secret it would block"
[ "$(git -C "$R9" rev-list --count HEAD)" = "1" ] || fail "T9: dry-run created a commit"
[ -z "$(git -C "$R9" diff --cached --name-only)" ] || fail "T9: dry-run left files staged"

# === Test 10: a clean dry-run states BOTH verdicts and still pushes nothing ===
# The outgoing scan needs something outgoing, so this repo carries an unpushed
# commit as well as a dirty tree — the state that exercises both previews.
R10="$TMP/r10"; mkrepo "$R10"
echo committed > "$R10/b.txt"; git -C "$R10" add -A; git -C "$R10" commit -qm second  # not pushed
echo ok >> "$R10/app.py"
: > "$LOG_FILE"
DRY_RUN=1
reset_counters; push_repo "$R10" "r10" "Auto-commit: test"
DRY_RUN=0
grep -q "staged secret-scan: clean" "$LOG_FILE"   || fail "T10: no staged-scan verdict in the preview"
grep -q "outgoing secret-scan: clean" "$LOG_FILE" || fail "T10: no outgoing-scan verdict in the preview"
[ "$(grep -c "would push" "$LOG_FILE")" = "1" ] || fail "T10: the dry-run push is not logged exactly once"
[ "$(git -C "$R10" rev-list --count HEAD)" = "2" ] || fail "T10: dry-run created a commit"
[ "$(git -C "$R10" rev-parse "origin/$(br "$R10")")" != "$(git -C "$R10" rev-parse HEAD)" ] \
    || fail "T10: dry-run actually pushed"

# === Test 11: an UNTRACKED sensitive file is not swept into the auto-commit ===
# The name table only ever looked at what the user had staged by hand, BEFORE
# `git add --all`; the add's pathspec excludes the .env family and nothing else.
# `credentials.json` holding `password=hunter2` has no token shape either, so it
# was committed and pushed with pushed=1 failed=0.
R11="$TMP/r11"; mkrepo "$R11"
printf '{"password": "hunter2"}\n' > "$R11/credentials.json"
echo code > "$R11/app3.py"
: > "$LOG_FILE"
DRY_RUN=1
reset_counters; push_repo "$R11" "r11" "Auto-commit: test"
DRY_RUN=0
grep -q "WOULD FAIL this repo" "$LOG_FILE" || fail "T11: the dry-run preview did not report the sensitive file"
reset_counters; push_repo "$R11" "r11" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T11: an untracked credentials.json did not fail the repo (failed=$failed pushed=$pushed)"
[ "$pushed" = "0" ] || fail "T11: pushed (pushed=$pushed)"
git -C "$R11" log --all --name-only --format= | grep -qx 'credentials.json' && fail "T11: credentials.json reached a commit"
[ "$(git -C "$R11" rev-list --count HEAD)" = "1" ] || fail "T11: a commit was created"
# Left staged, the file would stay in the index after the user gitignores it,
# and the repo would keep failing on a fix that looked complete.
[ -z "$(git -C "$R11" diff --cached --name-only -- credentials.json)" ] \
    || fail "T11: the sweep left credentials.json staged"

# === Test 12: the name table sees a path under a non-ASCII folder ===
# git C-quotes such a path by default ("\320\277…/.env"), and the anchored table
# never matched the quoted form: a hand-staged .env there was committed.
R12="$TMP/r12"; mkrepo "$R12"
mkdir -p "$R12/проект"
printf 'DB_PASSWORD=hunter2\n' > "$R12/проект/.env"
git -C "$R12" add -- "проект/.env"
echo more >> "$R12/app.py"
reset_counters; push_repo "$R12" "r12" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T12: a staged .env under a Cyrillic folder did not fail the repo (failed=$failed pushed=$pushed)"
git -C "$R12" -c core.quotePath=false log --all --name-only --format= | grep -q '\.env$' \
    && fail "T12: the .env reached a commit"

# === Test 13: a protected deletion under a non-ASCII folder is still held back ===
R13="$TMP/r13"; mkrepo "$R13"
mkdir -p "$R13/проект"
echo data > "$R13/проект/FINDINGS.md"
git -C "$R13" add -A; git -C "$R13" commit -qm addfind
git -C "$R13" push -q origin "$(br "$R13")"
rm "$R13/проект/FINDINGS.md"; echo more >> "$R13/app.py"
reset_counters; push_repo "$R13" "r13" "Auto-commit: test"
git -C "$R13" -c core.quotePath=false ls-tree -r --name-only HEAD | grep -qx 'проект/FINDINGS.md' \
    || fail "T13: the deletion of a protected file under a Cyrillic folder was committed"
git -C "$R13" show --name-only --format= HEAD | grep -qx 'app.py' || fail "T13: app.py not committed"

# === Test 14: md2pdf's temp directory is never swept into a commit ===
# bin/md2pdf.py prints into `.md2pdf-XXXX/` next to the PDF; a killed converter
# leaves it behind, at the top of a project or deep inside it.
R14="$TMP/r14"; mkrepo "$R14"
mkdir -p "$R14/.md2pdf-a1b2" "$R14/docs/.md2pdf-c3d4"
echo '%PDF-1.4 partial' > "$R14/.md2pdf-a1b2/out.pdf"
echo '%PDF-1.4 partial' > "$R14/docs/.md2pdf-c3d4/out.pdf"
echo more >> "$R14/app.py"
reset_counters; push_repo "$R14" "r14" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T14: the regular change was not pushed (pushed=$pushed failed=$failed)"
git -C "$R14" show --name-only --format= HEAD | grep -q 'md2pdf-' && fail "T14: an .md2pdf-* temp directory was committed"
git -C "$R14" show --name-only --format= HEAD | grep -qx 'app.py' || fail "T14: app.py not committed"

# === Test 15: a token inside a BINARY file is stopped before the commit ===
# The staged guard reads a diff, and a diff shows a binary file as "Binary files
# differ": the key was committed, and only the outgoing scan stopped the push —
# with the leaking commit already in the local history.
R15="$TMP/r15"; mkrepo "$R15"
printf 'SQLite format 3\000\001k=ghp_%s\000\n' "0123456789abcdefghij0123456789" > "$R15/cache.db"
reset_counters; push_repo "$R15" "r15" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T15: a token in a new binary file did not fail the repo (failed=$failed pushed=$pushed)"
[ "$(git -C "$R15" rev-list --count HEAD)" = "1" ] || fail "T15: the binary file carrying a token was committed"

# === Test 16: the dry-run preview reads a modified TRACKED binary file too ===
R16="$TMP/r16"; mkrepo "$R16"
printf 'SQLite format 3\000\001clean\000\n' > "$R16/cache.db"
git -C "$R16" add -A; git -C "$R16" commit -qm cache
git -C "$R16" push -q origin "$(br "$R16")"
printf 'SQLite format 3\000\001k=ghp_%s\000\n' "0123456789abcdefghij0123456789" > "$R16/cache.db"
: > "$LOG_FILE"
DRY_RUN=1
reset_counters; push_repo "$R16" "r16" "Auto-commit: test"
DRY_RUN=0
grep -q "REPO WOULD BE BLOCKED" "$LOG_FILE" || fail "T16: the preview did not report the token in a tracked binary file"

# === Test 17: a sensitive file committed BY HAND is not pushed either ===
# The sweep refuses to commit a .env, but the outgoing check read contents only:
# `DB_PASSWORD=hunter2` has no token shape, so a hand commit of .env was pushed.
R17="$TMP/r17"; mkrepo "$R17"
printf 'DB_PASSWORD=hunter2\n' > "$R17/.env"
git -C "$R17" add .env; git -C "$R17" commit -qm config
reset_counters; push_repo "$R17" "r17" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T17: a hand-committed .env did not fail the repo (failed=$failed pushed=$pushed)"
[ "$(git -C "$R17" rev-parse "origin/$(br "$R17")")" != "$(git -C "$R17" rev-parse HEAD)" ] \
    || fail "T17: origin received the .env"

# === Test 18: a sensitive file the remote ALREADY has does not block a new branch ===
# The outgoing range used to be the whole branch on its first push, so with file
# names in the check a repository that has tracked an .npmrc for years would fail
# on every new branch. Only what the remote lacks is outgoing.
R18="$TMP/r18"; mkrepo "$R18"
printf 'registry=https://registry.example.invalid/\n' > "$R18/.npmrc"
git -C "$R18" add -A; git -C "$R18" commit -qm npmrc
git -C "$R18" push -q origin "$(br "$R18")"
git -C "$R18" checkout -q -b feature
echo feature > "$R18/feature.txt"; git -C "$R18" add -A; git -C "$R18" commit -qm feature
reset_counters; push_repo "$R18" "r18" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T18: a new branch was blocked by a file the remote already had (failed=$failed)"

# === Test 19: one blob over 1 MiB is a note, not a blocked push ===
# The outgoing guard gated on "the scan printed something", and the scan prints a
# NOTE for a blob it skips by size: a repository with one large asset was FAILED
# every night.
R19="$TMP/r19"; mkrepo "$R19"
head -c 1100000 /dev/zero | tr '\000' 'a' > "$R19/asset.dat"
git -C "$R19" add -A; git -C "$R19" commit -qm asset
: > "$LOG_FILE"
reset_counters; push_repo "$R19" "r19" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T19: a clean repository with one large blob was not pushed (failed=$failed)"
grep -q "NOT scanned" "$LOG_FILE" || fail "T19: the note about the unscanned blob is missing from the log"

# === Test 19b: a key VALUE from .env blocks by NAME; a published one does not; no file is silent ===
# Values with no key shape: only the detection by value sees them.
vv1="Zq9Zq9Zq9Zq9Zq9Zq9Zq9Zq9"; vv2="Wk4-Wk4-Wk4-Wk4-Wk4-Wk4-"
printf 'ALPHA_API_KEY=%s\nBETA_TOKEN=%s\n' "$vv1" "$vv2" > "$TMP/vault.env"
export SECRET_VAULT_FILE="$TMP/vault.env"
R19b="$TMP/r19b"; mkrepo "$R19b"
printf 'a = %s\n' "$vv2" > "$R19b/app.cfg"; git -C "$R19b" add -A; git -C "$R19b" commit -qm legacy
git -C "$R19b" push -q origin "$(br "$R19b")"                       # already published
printf 'b = 1\n' >> "$R19b/app.cfg"; git -C "$R19b" commit -qam edit
: > "$LOG_FILE"
reset_counters; push_repo "$R19b" "r19b" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T19b: an edit next to an already-published value was blocked (failed=$failed)"
printf 'c = %s\n' "$vv1" > "$R19b/new.cfg"; git -C "$R19b" add -A; git -C "$R19b" commit -qm new
: > "$LOG_FILE"
reset_counters; push_repo "$R19b" "r19b" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T19b: a new .env value was pushed"
grep -q "vault value ALPHA_API_KEY: new.cfg" "$LOG_FILE" || fail "T19b: the log does not name the key"
grep -qF "$vv1" "$LOG_FILE" && fail "T19b: the log carries the value itself"
export SECRET_VAULT_FILE="$TMP/no-such.env"
reset_counters; push_repo "$R19b" "r19b" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T19b: with no vault file the push was blocked (failed=$failed)"
unset SECRET_VAULT_FILE

# === Test 20: what .env sets reaches the sweep — a whole run, not the lib ===
# The helpers resolve their settings when the script starts, and the main body
# loads .env only after them — while dotenv_load never overrides a variable that
# is already set. GIT_NET_TIMEOUT got its default first, so a .env line was
# ignored; PYTHON was resolved before the PYTHON_EXE that have_python tells a
# session-0 install to put in .env. Stubs record what the run actually used.
B="$TMP/deployed"
P="$TMP/projects"
S="$TMP/stubs"
mkdir -p "$B/cron" "$P" "$S"
cp "$SCRIPT" "$B/cron/"; cp -r "$(dirname "$SCRIPT")/lib" "$B/cron/"
mkrepo "$P/app"; echo more >> "$P/app/app.py"
printf '#!/bin/bash\necho "timeout $1" >> "$STUB_LOG"\nshift\nexec "$@"\n' > "$S/timeout"
printf '#!/bin/bash\n[ "${1:-}" = "-c" ] && exit 0\necho "python $*" >> "$STUB_LOG"\n' > "$S/python-stub"
chmod +x "$S/timeout" "$S/python-stub"
printf 'PROJECTS_ROOT=%s\nGIT_NET_TIMEOUT=77\nPYTHON_EXE=%s\n' "$P" "$S/python-stub" > "$B/.env"
( unset GIT_NET_TIMEOUT PYTHON_EXE
  export STUB_LOG="$TMP/stubs.log" PATH="$S:$PATH"
  bash "$B/cron/git-push-all.sh" ) || fail "T20: the sweep failed ($(cat "$B"/cron/logs/git-push-all_*.log 2>/dev/null))"
grep -qx "timeout 77" "$TMP/stubs.log" \
    || fail "T20: GIT_NET_TIMEOUT from .env did not reach git ($(cat "$TMP/stubs.log" 2>/dev/null))"
grep -q "^python .*runs\.py record" "$TMP/stubs.log" \
    || fail "T20: PYTHON_EXE from .env was not the python the run used ($(cat "$TMP/stubs.log" 2>/dev/null))"
[ "$(git -C "$P/app" rev-parse HEAD)" = "$(git -C "$P/app" rev-parse "origin/$(br "$P/app")")" ] \
    || fail "T20: the change was not pushed"

# === Test 20b: a dry run of the whole sweep alerts nobody ===
# The guard for a hand-staged .env runs ahead of the dry-run branch and sent its
# Telegram line from a preview; so did the closing "N failed repos".
printf '#!/bin/bash\necho "$1" >> "%s"\n' "$TMP/tg.log" > "$B/cron/telegram-send.sh"
printf 'DB_PASSWORD=hunter2\n' > "$P/app/.env"; git -C "$P/app" add .env
: > "$TMP/tg.log"
( unset GIT_NET_TIMEOUT PYTHON_EXE
  export STUB_LOG="$TMP/stubs.log" PATH="$S:$PATH" GIT_PUSH_ALL_DRY_RUN=1
  bash "$B/cron/git-push-all.sh" ) && fail "T20b: a dry run over a staged .env exited 0"
grep -q "SENSITIVE path already staged" "$B"/cron/logs/git-push-all_*.log \
    || fail "T20b: the preview did not report the staged .env"
[ -s "$TMP/tg.log" ] && fail "T20b: a dry run sent a Telegram alert ($(cat "$TMP/tg.log"))"
git -C "$P/app" reset -q -- .env; rm -f "$P/app/.env"

# === Test 20c: a lock that has no pid yet is not a stale lock ===
# The owner writes its pid in the statement after its mkdir. A second sweep that
# looked in between found no pid file, called the lock stale and removed it —
# two sweeps at once. It waits for the pid now; the `sleep` stub stands for the
# owner writing it meanwhile.
L="$B/cron/logs/.git-push-all.lock"
mkdir -p "$L" "$TMP/stubs-lock"
printf '#!/bin/bash\necho %s > "%s"\n' "$$" "$L/pid" > "$TMP/stubs-lock/sleep"
chmod +x "$TMP/stubs-lock/sleep"
echo again >> "$P/app/app.py"
( unset GIT_NET_TIMEOUT PYTHON_EXE
  export STUB_LOG="$TMP/stubs.log" PATH="$TMP/stubs-lock:$S:$PATH"
  bash "$B/cron/git-push-all.sh" ) || fail "T20c: the second sweep did not exit cleanly"
grep -q "another sweep is running (pid $$)" "$B"/cron/logs/git-push-all_*.log \
    || fail "T20c: the lock of a sweep that was still starting was taken over"
[ -n "$(git -C "$P/app" status --porcelain)" ] || fail "T20c: the second sweep committed beside the first"
rm -rf "$L"

# === Test 21: an unfinished merge fails the repo; nothing is committed ===
# `git add --all` marks conflicted files resolved, so the auto-commit used to
# publish the conflict markers; an unfinished rebase detaches HEAD and slid into
# a quiet "skipped" instead.
R21="$TMP/r21"; mkrepo "$R21"
B21=$(br "$R21")
git -C "$R21" checkout -qb side; echo side > "$R21/app.py"; git -C "$R21" commit -qam side
git -C "$R21" checkout -q "$B21"; echo main > "$R21/app.py"; git -C "$R21" commit -qam main
git -C "$R21" merge -q side >/dev/null 2>&1 && fail "T21: the merge was meant to conflict"
HEAD21=$(git -C "$R21" rev-parse HEAD)
reset_counters; push_repo "$R21" "r21" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T21: an unfinished merge was not FAILED (failed=$failed skipped=$skipped)"
[ "$(git -C "$R21" rev-parse HEAD)" = "$HEAD21" ] || fail "T21: a commit was made on top of the conflict"
grep -q "unfinished git operation (merge)" "$LOG_FILE" || fail "T21: the log does not name the merge"

# === Test 22: a blocked commit gives the index back as it was before the run ===
# Without it, what the script staged waited for the user's next manual commit:
# `git commit` for one file took the secret the guard had just refused with it.
R22="$TMP/r22"; mkrepo "$R22"
echo mine > "$R22/mine.py"; git -C "$R22" add mine.py      # staged by hand
printf 'token = "ghp_%s"\n' "0123456789abcdefghij0123456789" > "$R22/leak.py"
reset_counters; push_repo "$R22" "r22" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T22: the staged secret did not fail the repo (failed=$failed)"
STAGED22=$(git -C "$R22" diff --cached --name-only)
[ "$STAGED22" = "mine.py" ] || fail "T22: index not restored — staged now: $(echo "$STAGED22" | tr '\n' ' ')"
[ -f "$R22/.git/index.git-push-all" ] && fail "T22: the index backup was left behind"

# === Test 23: a repository git cannot open is FAILED, not skipped ===
# A `.git` that git refuses (dubious ownership under another account, a broken
# repo) gave an empty branch name and a quiet "no branch, skipping" every night.
R23="$TMP/r23"; mkdir -p "$R23/.git"
reset_counters; push_repo "$R23" "r23" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T23: an unopenable repo was not FAILED (failed=$failed skipped=$skipped)"

# === Test 24: a directory the sweep cannot enter is FAILED, not skipped ===
reset_counters; push_repo "$TMP/no-such-dir" "r24" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T24: cd failure was not FAILED (failed=$failed skipped=$skipped)"
cd "$TMP" || exit 1

# === Test 25: a gitignored .env is the normal case, not a failed stage ===
# An exclusion with no wildcard (':!.env') is an explicit mention of an ignored
# path to git: `git add` staged everything else and exited 1, and since the exit
# code is checked every repo with .env in .gitignore went FAILED.
R25="$TMP/r25"; mkrepo "$R25"
echo .env > "$R25/.gitignore"; git -C "$R25" add -A; git -C "$R25" commit -qm gi
git -C "$R25" push -q origin "$(br "$R25")"
echo "SECRET=abc" > "$R25/.env"; echo code25 > "$R25/app25.py"
: > "$LOG_FILE"
reset_counters; push_repo "$R25" "r25" "Auto-commit: test"
[ "$failed" = "0" ] || fail "T25: a gitignored .env failed the stage (failed=$failed)"
[ "$pushed" = "1" ] || fail "T25: the repo was not pushed (pushed=$pushed)"
git -C "$R25" show --name-only --format= HEAD | grep -qx 'app25.py' || fail "T25: app25.py not committed"

# === Test 26: an edit of a TRACKED sensitive-named file is committed and pushed ===
# The full name table on every staged state failed, every night, a repository
# that legitimately tracks a `*.key`: an edit is an M, not a new name.
R26="$TMP/r26"; mkrepo "$R26"
echo "public test key" > "$R26/site.key"; git -C "$R26" add -A; git -C "$R26" commit -qm key
git -C "$R26" push -q origin "$(br "$R26")"
echo "rotated test key" > "$R26/site.key"
reset_counters; push_repo "$R26" "r26" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T26: an edit of a tracked .key was blocked (failed=$failed)"
# A NEW sensitive name is still refused.
echo "another" > "$R26/other.key"
reset_counters; push_repo "$R26" "r26" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T26: a new .key was not refused (failed=$failed pushed=$pushed)"

# === Test 27: tracked .env templates are committed; the real .env is not ===
# The `.env.*` pathspec excluded the templates too, and their edits stayed
# uncommitted for good.
R27="$TMP/r27"; mkrepo "$R27"; mkdir -p "$R27/sub"
echo 'KEY=' > "$R27/.env.example"; echo 'KEY=' > "$R27/sub/.env.template"
git -C "$R27" add -A; git -C "$R27" commit -qm tpl; git -C "$R27" push -q origin "$(br "$R27")"
echo 'KEY=changeme' > "$R27/.env.example"; git -C "$R27" add .env.example    # by hand
echo 'KEY=changeme' > "$R27/sub/.env.template"                               # not staged
echo 'SECRET=abc' > "$R27/.env"
reset_counters; push_repo "$R27" "r27" "Auto-commit: test"
{ [ "$failed" = "0" ] && [ "$pushed" = "1" ]; } || fail "T27: templates failed the repo (failed=$failed pushed=$pushed)"
F27=$(git -C "$R27" show --name-only --format= HEAD)
printf '%s\n' "$F27" | grep -qx '.env.example'      || fail "T27: .env.example not committed"
printf '%s\n' "$F27" | grep -qx 'sub/.env.template' || fail "T27: sub/.env.template not committed"
printf '%s\n' "$F27" | grep -qx '.env'              && fail "T27: .env reached the commit"

# === Test 28: a token the remote already holds does not block an edit ===
# The outgoing walk sees every new blob of a file, so one edit of a file that has
# carried a token on the remote for months failed the repo every night.
R28="$TMP/r28"; mkrepo "$R28"
printf 'a = 1\ntoken = "ghp_%s"\n' "0123456789abcdefghij0123456789" > "$R28/legacy.py"
git -C "$R28" add -A; git -C "$R28" commit -qm legacy
git -C "$R28" push -q origin "$(br "$R28")"                      # already published
printf 'b = 2\n' >> "$R28/legacy.py"; git -C "$R28" commit -qam edit
: > "$LOG_FILE"
reset_counters; push_repo "$R28" "r28" "Auto-commit: test"
[ "$pushed" = "1" ] || fail "T28: an edit next to a published token was blocked (failed=$failed)"
grep -q "already on origin/" "$LOG_FILE" || fail "T28: the log does not say the token was already published"
# A NEW token next to it still blocks.
printf 'token2 = "ghp_%s"\n' "9876543210abcdefghij9876543210" >> "$R28/legacy.py"
git -C "$R28" commit -qam new
reset_counters; push_repo "$R28" "r28" "Auto-commit: test"
[ "$failed" = "1" ] || fail "T28: a new token was pushed (pushed=$pushed)"
cd "$TMP" || exit 1

# === Test 29: a git that fails is not a clean preview ===
# The preview read `git diff` through a pipe: a git that failed handed the
# scanner nothing, and the dry run said "clean" for a tree nobody had scanned —
# the failure guard_secrets closes for the real run.
R29="$TMP/r29"; mkrepo "$R29"; echo change >> "$R29/app.py"
# A PATH stub, not a git() function: the CI shellcheck flags every git call above
# a function defined this far down (SC2218); the subshell scopes the stub.
mkdir -p "$TMP/stubs-git"
printf '#!/bin/bash\ncase "$*" in *"diff HEAD --unified=0"*) exit 128 ;; esac\nexec %q "$@"\n' \
    "$(command -v git)" > "$TMP/stubs-git/git"
chmod +x "$TMP/stubs-git/git"
: > "$LOG_FILE"
( export PATH="$TMP/stubs-git:$PATH"; DRY_RUN=1
  reset_counters; push_repo "$R29" "r29" "Auto-commit: test" )
grep -q "scan-error: git diff HEAD failed" "$LOG_FILE" || fail "T29: the preview did not report the failed diff"
grep -q "staged secret-scan: clean" "$LOG_FILE" && fail "T29: the preview called an unscanned tree clean"
cd "$TMP" || exit 1

# === Test 30: a failed listing of untracked files is not a clean preview either ===
# The list of untracked files was taken with no look at git's exit code: a git
# that failed gave an empty list, and the dry run said "clean" about files it
# had never read.
R30="$TMP/r30"; mkrepo "$R30"; echo new > "$R30/new.py"
mkdir -p "$TMP/stubs-git-ls"
printf '#!/bin/bash\ncase "$*" in *"ls-files -z --others"*) exit 128 ;; esac\nexec %q "$@"\n' \
    "$(command -v git)" > "$TMP/stubs-git-ls/git"
chmod +x "$TMP/stubs-git-ls/git"
: > "$LOG_FILE"
( export PATH="$TMP/stubs-git-ls:$PATH"; DRY_RUN=1
  reset_counters; push_repo "$R30" "r30" "Auto-commit: test" )
grep -q "scan-error: git ls-files failed" "$LOG_FILE" || fail "T30: the preview did not report the failed listing"
grep -q "staged secret-scan: clean" "$LOG_FILE" && fail "T30: the preview called unread files clean"
cd "$TMP" || exit 1

# === Test 31: ... and neither is a failed listing of the NEW file names ===
# Those names went through one pipe with `2>/dev/null`: a git that failed handed
# the name table nothing, while the real run fails the repo on the same failure.
R31="$TMP/r31"; mkrepo "$R31"; echo change >> "$R31/app.py"
mkdir -p "$TMP/stubs-git-names"
printf '#!/bin/bash\ncase "$*" in *"diff -z HEAD --name-only"*) exit 128 ;; esac\nexec %q "$@"\n' \
    "$(command -v git)" > "$TMP/stubs-git-names/git"
chmod +x "$TMP/stubs-git-names/git"
: > "$LOG_FILE"
( export PATH="$TMP/stubs-git-names:$PATH"; DRY_RUN=1
  reset_counters; push_repo "$R31" "r31" "Auto-commit: test" )
grep -q "scan-error: git diff --name-only failed" "$LOG_FILE" || fail "T31: the preview did not report the failed name listing"
grep -q "staged secret-scan: clean" "$LOG_FILE" && fail "T31: the preview called unchecked names clean"
cd "$TMP" || exit 1

# === Test 32: an auto-add that cancels staging must restore the user's index ===
R32="$TMP/r32"; mkrepo "$R32"
echo staged-only > "$R32/app.py"
git -C "$R32" add app.py
git -C "$R32" show HEAD:app.py > "$R32/app.py"
before=$(git -C "$R32" show :app.py)
reset_counters; push_repo "$R32" "r32" "Auto-commit: test"
[ "$(git -C "$R32" show :app.py)" = "$before" ] || fail "T32: empty sweep erased staging"
cd "$TMP" || exit 1

# === Test 33: a missing original index is restored as absence ===
R33="$TMP/r33"; mkrepo "$R33"
rm "$R33/.git/index"
reset_counters; push_repo "$R33" "r33" "Auto-commit: test"
[ "$failed" = 0 ] || fail "T33: a missing index produced FAILED"
[ ! -e "$R33/.git/index" ] || fail "T33: the sweep left its own index behind"
cd "$TMP" || exit 1

# === Test 34: either scanner can fail without printing a result ===
R34="$TMP/r34"; mkrepo "$R34"; echo new > "$R34/new.py"
: > "$LOG_FILE"
( cd "$R34" || exit 1
  secret_scan_paths() { return 2; }
  guard_secrets_preview "r34-paths" )
grep -q "scan-error: secret_scan_paths failed" "$LOG_FILE" || fail "T34: no path scanner error"
grep -q "staged secret-scan: REPO WOULD BE BLOCKED" "$LOG_FILE" || fail "T34: an unscanned path did not block"
grep -q "staged secret-scan: clean" "$LOG_FILE" && fail "T34: unchecked paths appeared clean"
: > "$LOG_FILE"
( cd "$R34" || exit 1
  secret_scan_text() { return 2; }
  guard_secrets_preview "r34-text" )
grep -q "new.py: scan-error: secret_scan_text failed" "$LOG_FILE" || fail "T34: no content scanner error"
grep -q "staged secret-scan: REPO WOULD BE BLOCKED" "$LOG_FILE" || fail "T34: unscanned content did not block"
grep -q "staged secret-scan: clean" "$LOG_FILE" && fail "T34: unchecked content appeared clean"
cd "$TMP" || exit 1

echo "PASS: push_repo (38 scenarios)"
