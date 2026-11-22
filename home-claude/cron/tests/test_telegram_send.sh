#!/bin/bash
# Test that telegram-send.sh actually sends the message TEXT.
# Run: bash cron/tests/test_telegram_send.sh
#
# Integration level, by measurement: 25 s under Git Bash (see test_push_repo.sh).
# test-level: integration
#
# Why this exists: the splitter was fed the message on a pipe while `python -`
# took its program from a heredoc on the same stdin. The heredoc won, the
# splitter read an empty string, and every alert went out with text="" — HTTP
# 400 from the Bot API, i.e. the whole alert channel silently dead. Nothing
# tested what reached curl, so nothing noticed (shellcheck SC2259 did).
set -u

SCRIPT="$(cd "$(dirname "$0")/.." && pwd)/telegram-send.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

fail() { echo "FAIL: $1"; exit 1; }

# A curl stub that captures the POST and emits a receipt and write-out metrics.
mkdir -p "$TMP/bin" "$TMP/captured"
cat > "$TMP/bin/curl" <<'STUB'
#!/bin/bash
body=""
output=""
while [ $# -gt 0 ]; do
    case "$1" in
        --data-binary) body="$2"; shift 2 ;;
        --output) output="$2"; shift 2 ;;
        *) shift ;;
    esac
done
cat > /dev/null            # drain the -K config handed to us on stdin
if [ -n "$body" ]; then
    cp "${body#@}" "$CAPTURE_DIR/$(basename "${body#@}")"
fi
printf '{"ok":true}' > "$output" || exit 1
printf '200 10'
STUB
chmod +x "$TMP/bin/curl"

export CAPTURE_DIR="$TMP/captured"
export PATH="$TMP/bin:$PATH"
export TELEGRAM_BOT_TOKEN="stub-token"
export TELEGRAM_CHAT_ID="12345"
unset MATRIX_HOMESERVER MATRIX_ACCESS_TOKEN MATRIX_ROOM_ID MATRIX_RETRY_GAPS

# --- Failed secure temp creation must stop before writing or sending ---
printf '#!/bin/bash\nexit 1\n' > "$TMP/bin/mktemp"
chmod +x "$TMP/bin/mktemp"
if bash "$SCRIPT" "private alert" > /dev/null 2> "$TMP/temp-error"; then
    fail "a failed mktemp was ignored"
fi
grep -qF 'cannot create a private temporary directory' "$TMP/temp-error" \
    || fail "mktemp failure was not explained"
[ -z "$(find "$TMP/captured" -name 'part*.json')" ] || fail "sent after mktemp failed"
rm -f "$TMP/bin/mktemp"

# --- Case 1: a short message arrives whole, not as an empty text ---
bash "$SCRIPT" "alert-line-one
alert-line-two" > /dev/null || fail "exit code non-zero on a short message"

parts=$(find "$TMP/captured" -name 'part*.json' | wc -l)
[ "$parts" -eq 1 ] || fail "expected 1 part for a short message, got $parts"
body=$(cat "$TMP/captured"/part001.json)
printf '%s' "$body" | grep -qF 'alert-line-one' || fail "message text missing: $body"
printf '%s' "$body" | grep -qF 'alert-line-two' || fail "second line missing: $body"
printf '%s' "$body" | grep -qF '"text": ""' && fail "text is EMPTY — the stdin bug is back"
printf '%s' "$body" | grep -qF '"chat_id": "12345"' || fail "chat_id missing: $body"

# --- Case 1b: with no argument the text comes from stdin (cron/lib/notify.py) ---
rm -f "$TMP/captured"/part*.json
printf 'stdin-line-one\nstdin-line-two' | bash "$SCRIPT" > /dev/null \
    || fail "exit code non-zero on a message from stdin"
body=$(cat "$TMP/captured"/part001.json)
printf '%s' "$body" | grep -qF 'stdin-line-two' || fail "stdin text missing: $body"

# --- Case 2: over the 4000-char API limit the tail is split off, not dropped ---
rm -f "$TMP/captured"/part*.json
long=$(printf 'x%.0s' $(seq 1 4200))
bash "$SCRIPT" "${long}TAILMARKER" > /dev/null || fail "exit code non-zero on a long message"

parts=$(find "$TMP/captured" -name 'part*.json' | wc -l)
[ "$parts" -eq 2 ] || fail "expected 2 parts for a 4212-char message, got $parts"
grep -qF 'TAILMARKER' "$TMP/captured"/part002.json \
    || fail "tail was truncated instead of being sent as part 2"
grep -qF '(1/2)' "$TMP/captured"/part001.json \
    || fail "parts are not numbered — a long message is indistinguishable from a lost one"

# --- Case 3: a splitter that leaves no parts is a FAILED send, not exit 0 ---
# With no part files the send loop had nothing to iterate, `status` stayed 0,
# and every caller logged "Alert sent" and wrote delivery=ok to the ledger for
# an alert that never left the machine. Two ways to get there: the program
# fails, or it "succeeds" without writing. Each stub passes runtime.sh's
# `-c pass` probe, so it is the splitter run itself that goes wrong.
for rc in 1 0; do
    mkdir -p "$TMP/py$rc"
    printf '#!/bin/bash\n[ "${1:-}" = "-c" ] && exit 0\ncat > /dev/null\nexit %s\n' "$rc" \
        > "$TMP/py$rc/python"
    chmod +x "$TMP/py$rc/python"
    rm -f "$TMP/captured"/part*.json
    if PYTHON_EXE="$TMP/py$rc/python" bash "$SCRIPT" "an alert nobody will get" \
            > /dev/null 2>&1; then
        fail "exit 0 with zero parts (splitter rc=$rc) — an undelivered alert reads as sent"
    fi
    parts=$(find "$TMP/captured" -name 'part*.json' | wc -l)
    [ "$parts" -eq 0 ] || fail "curl was called although the splitter produced nothing"
done

# --- Case 4: retries — only what certainly did not arrive, spread out in time ---
# Each stub answer is curl exit code | write-out metadata | response body.
# TELEGRAM_RETRY_GAPS=0 keeps the cases fast.
mkdir -p "$TMP/rbin"
cat > "$TMP/rbin/curl" <<'STUB'
#!/bin/bash
output=""
while [ "$#" -gt 0 ]; do
    if [ "$1" = --output ]; then
        output="$2"
        break
    fi
    shift
done
cat > /dev/null
n=$(($(cat "$CALLS" 2>/dev/null || echo 0) + 1))
echo "$n" > "$CALLS"
line=$(sed -n "${n}p" "$ANSWERS")
[ -n "$line" ] || line='0|200 10|{"ok":true}'
IFS='|' read -r rc transfer body <<< "$line"
[ "$rc" = 0 ] || echo "curl: ($rc) stub failure" >&2
printf '%s' "$body" > "$output" || exit 1
printf '%s' "$transfer"
exit "$rc"
STUB
chmod +x "$TMP/rbin/curl"
export CALLS="$TMP/calls"
export ANSWERS="$TMP/answers"

retry_case() {   # retry_case <answers, one per line> <want calls> <want rc> <label>
    printf '%s\n' "$1" > "$ANSWERS"
    rm -f "$CALLS"
    PATH="$TMP/rbin:$PATH" TELEGRAM_RETRY_GAPS="0 0" bash "$SCRIPT" "retry probe" \
        > "$TMP/stdout" 2> "$TMP/stderr"
    rc=$?
    calls=$(cat "$CALLS")
    [ "$calls" -eq "$2" ] || fail "$4: expected $2 call(s), got $calls"
    [ "$rc" -eq "$3" ] || fail "$4: expected exit $3, got $rc"
    if [ "$rc" -ne 0 ] && [ -s "$TMP/stdout" ]; then
        fail "$4: printed a receipt as though delivery succeeded"
    fi
}
retry_case '7|000 0|' 2 0 "connection failed before upload — retried"
retry_case '0|503 120|{"ok": false}' 2 0 "explicit API 5xx rejection — retried"
retry_case '28|000 120|' 1 1 "timed out after upload — one attempt"
retry_case '0|400 120|{"ok":false}' 1 1 "API refusal — one attempt"
retry_case '0|200 120|' 1 1 "empty HTTP 200 response — one attempt"
retry_case '1||' 1 1 "missing curl metadata — one attempt"
retry_case '0|200 120|<html>Error for stub-token</html>' 1 1 "non-JSON HTTP 200 — one attempt"
grep -qF '***TOKEN***' "$TMP/stderr" || fail "the response diagnostic did not mask the token"
retry_case '0|200 120|{"ok": true' 1 1 "truncated JSON — one attempt"
retry_case '0|200 120|{"ok": false}' 1 1 "JSON rejection with whitespace — one attempt"
retry_case '0|200 120|{"ok": 1}' 1 1 "numeric ok — one attempt"
retry_case '0|200 120|{"result":{"ok":true}}' 1 1 "missing top-level ok — one attempt"
retry_case '0|200 120|{"ok": false, "ok": true}' 1 1 "conflicting ok fields — one attempt"
retry_case '0|200 120|{"ok": true, "result": NaN}' 1 1 "invalid JSON constant — one attempt"
retry_case '0|200 120|{ "ok": true, "result":{"ok":false} }' 1 0 "top-level ok confirms delivery"
retry_case '18|200 120|{"ok":true}' 1 1 "incomplete transfer with HTTP 200 — one attempt"
retry_case '0|504 120|<html>Gateway timeout</html>' 1 1 "ambiguous 5xx after upload — one attempt"
retry_case "$(printf '28|000 0|\n28|000 0|\n28|000 0|')" 3 1 "the retry schedule ends"
grep -qF 'curl: (28)' "$TMP/stderr" || fail "curl's own error is not in the report"

# --- Case 5: a schedule that is not numbers is not globbed into one ---
# Split unquoted, `*` became the names of the files in the working directory.
printf '%s\n' '0|200 10|{"ok":true}' > "$ANSWERS"
rm -f "$CALLS"
long=$(printf 'glob probe %.0s' $(seq 1 900))     # ~10k chars: several parts
(cd "$TMP" && PATH="$TMP/rbin:$PATH" TELEGRAM_RETRY_GAPS='*' bash "$SCRIPT" "$long" \
    > /dev/null 2> "$TMP/stderr") || fail "TELEGRAM_RETRY_GAPS='*': the send failed"
[ "$(cat "$CALLS")" -gt 1 ] || fail "T5: the long message went out in one part"
[ "$(grep -cF "is not a list of seconds" "$TMP/stderr")" = "1" ] \
    || fail "TELEGRAM_RETRY_GAPS='*' was taken for a retry schedule, or warned once per part"

# Matrix transport, durable replay, byte limits and shell integration are
# exercised offline by tests/test_matrix_delivery.py (including a loopback server).

echo "PASS: test_telegram_send.sh"
