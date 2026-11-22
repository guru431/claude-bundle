#!/bin/bash
# Shared helper: send a message to Telegram via Bot API.
# Usage: bash telegram-send.sh "your message text"   (or: ... | bash telegram-send.sh)
# Plain text only (no Markdown).
#
# Required env vars:
#   TELEGRAM_BOT_TOKEN  — Bot API token from @BotFather
#   TELEGRAM_CHAT_ID    — numeric chat id (use @userinfobot to discover)
# Optional Matrix mirror: MATRIX_HOMESERVER, MATRIX_ACCESS_TOKEN, MATRIX_ROOM_ID.
# Telegram still decides the exit code; a Matrix failure is reported on stderr.
#
# Set these in a .env file at the bundle root (see config/llm-providers.example.env)
# or export them in your shell profile. Task Scheduler in session 0 has no
# user env, so we read .env explicitly when running under cron.

BUNDLE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# Safe parser (cron/lib/dotenv.sh): well-formed KEY=VALUE lines only, no
# `source`, and env > dotenv. One shared implementation instead of a copy per
# script — see the library's header for what the copies had drifted into.
if [ -f "$(dirname "$0")/lib/dotenv.sh" ]; then
    # shellcheck source=lib/dotenv.sh
    . "$(dirname "$0")/lib/dotenv.sh"
    dotenv_load "$BUNDLE_ROOT/.env"
fi
# One interpreter resolution for every shell task (cron/lib/runtime.sh).
if [ -f "$(dirname "$0")/lib/runtime.sh" ]; then
    # shellcheck source=lib/runtime.sh
    . "$(dirname "$0")/lib/runtime.sh"
fi
have_python || exit 1

if [ -z "$TELEGRAM_BOT_TOKEN" ] || [ -z "$TELEGRAM_CHAT_ID" ]; then
    echo "ERROR: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set" >&2
    echo "       see config/llm-providers.example.env for the .env template" >&2
    exit 1
fi

# The message from argv ($1) OR, with no argument, from stdin. stdin is what
# Python callers use (cron/lib/notify.py): argv is visible in the process list
# (ps / tasklist) for as long as the send takes, like the bot token that curl
# -K - already keeps out of it.
if [ -n "$1" ]; then
    MSG="$1"
else
    MSG=$(cat)
fi
# Checked AFTER whitespace is stripped, because that is what the splitter below
# sends (`fh.read().strip()`). A message of only spaces or newlines passed a bare
# `-z "$MSG"` guard, came out of the splitter as chunks=[''], and reached the Bot
# API as text:"" — a guaranteed HTTP 400 and status=1 instead of this Usage line.
if [ -z "$(printf '%s' "$MSG" | tr -d '[:space:]')" ]; then
    echo "Usage: telegram-send.sh 'message'  (or the text on stdin)" >&2
    exit 1
fi

# Split into 4000-character PARTS rather than truncating at 4000. A stale-task
# list or a findings digest is routinely longer than one Telegram message, and
# silent truncation dropped exactly the tail — where the newest entries are.
# Each part is numbered so a reader can tell a long message from a lost one.
#
# Reading is done with errors="replace": callers hand LLM output to this script,
# and `head -c` upstream cut a multi-byte character in half often enough that a
# UnicodeDecodeError here — an empty body, HTTP 400, no alert — was the normal
# outcome for a Cyrillic disk-space warning.
#
# The message goes to the splitter as a FILE, not on stdin. `python -` takes its
# program from stdin, so the heredoc holding that program IS stdin: a
# `printf "$MSG" |` pipe in front of it was silently overridden, the splitter
# read an empty string, and every alert went out as an empty text — HTTP 400
# from the Bot API, i.e. the whole alert channel dead (shellcheck SC2259).
PARTS_DIR=$(mktemp -d 2>/dev/null) || {
    echo "telegram-send: cannot create a private temporary directory — nothing sent" >&2
    exit 1
}
trap 'rm -rf "$PARTS_DIR"' EXIT INT TERM
printf '%s' "$MSG" > "$PARTS_DIR/message.txt"

PYTHONIOENCODING=utf-8 PARTS_DIR="$PARTS_DIR" \
  TELEGRAM_CHAT_ID="$TELEGRAM_CHAT_ID" "$PYTHON" - <<'PY'
import json, os

out = os.environ["PARTS_DIR"]
with open(os.path.join(out, "message.txt"), encoding="utf-8", errors="replace") as fh:
    text = fh.read().strip()
limit = 4000
chunks = [text[i:i + limit] for i in range(0, len(text), limit)] or [""]
for n, chunk in enumerate(chunks, 1):
    if len(chunks) > 1:
        chunk = f"({n}/{len(chunks)})\n{chunk}"
    body = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": chunk,
            "disable_web_page_preview": True}
    with open(os.path.join(out, f"part{n:03d}.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(body))
PY
split_rc=$?

# No parts means nothing can be sent — and the loop below would then find no
# file, keep status=0 and exit 0. Every caller logged "Alert sent" and wrote
# delivery=ok to the ledger for an alert that never left the machine; an
# interpreter that could not run (see cron/lib/runtime.sh) got here every time.
# A splitter that failed part-way is refused too: half a message sent as if it
# were whole is the truncation the parts exist to prevent.
if [ "$split_rc" -ne 0 ] || [ ! -f "$PARTS_DIR/part001.json" ]; then
    echo "telegram-send: splitting the message failed (rc=$split_rc) — nothing sent" >&2
    exit 1
fi

GAPS="${TELEGRAM_RETRY_GAPS-30,90}"
# Numbers only: the list below is split unquoted, so a `*` in .env was globbed
# into the names of the files here, and each became a "gap". Anything else falls
# back to the default, as cron/lib/notify.py does. Once, not once per part.
case "$GAPS" in
    *[!0-9,[:space:]]*)
        echo "telegram-send: TELEGRAM_RETRY_GAPS='$GAPS' is not a list of seconds — using 30,90" >&2
        GAPS="30,90" ;;
esac

# A receipt is a UTF-8 JSON object with one unambiguous, boolean ok field.
# Parse the file directly so Bash cannot discard invalid bytes before validation.
receipt_has_ok() {
    "$PYTHON" -c '
import json
import sys

def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj

def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")

try:
    receipt = json.loads(sys.stdin.buffer.read().decode("utf-8"),
                         object_pairs_hook=unique_object, parse_constant=reject_constant)
except (ValueError, OSError, RecursionError):
    sys.exit(1)

expected = sys.argv[1] == "true"
sys.exit(0 if isinstance(receipt, dict) and receipt.get("ok") is expected else 1)
' "$2" < "$1"
}

RECEIPT="$PARTS_DIR/receipt.json"
status=0
for part in "$PARTS_DIR"/part*.json; do
    [ -f "$part" ] || continue
    # Feed the token-bearing URL through a curl config on stdin (-K -) so the bot
    # token never appears in the process arg list (ps / tasklist) or shell history.
    # Telegram Bot API only accepts the token in the URL path (no header auth),
    # so keeping the URL out of argv is the way to hide it.
    # Keep the response bytes and curl's transfer metrics separate.
    #
    # Timeouts are mandatory here. In session 0 there is no terminal and no user
    # to notice: a curl with no --max-time can hang on a black-holed connection
    # until Task Scheduler's own timeout, which for the tasks that call this is
    # measured in hours, and the monitor reads "still running" as OK.
    #
    # Disable curl's retries: sendMessage is a POST and is NOT idempotent. curl counts an
    # operation timeout among its transient errors, so a request that reached
    # Telegram but whose reply missed --max-time 30 was posted a second time —
    # the message went out twice.
    #
    # The retries this script does make are SPREAD OUT IN TIME, and only for a
    # message that certainly did not arrive. A machine's outbound link that
    # blinks for a minute or two failed every attempt curl could fit into half a
    # minute, and the alert — often the only report of a failed night — was
    # lost while the channel itself was fine. The gaps between attempts are
    # TELEGRAM_RETRY_GAPS (seconds, comma- or space-separated; default 30,90;
    # empty = one attempt). cron/lib/notify.py sizes its wait from the same
    # variable.
    #
    # curl's stderr goes to its own file to keep stdout limited to -w metrics.
    # (GAPS is read and checked above the loop.)
    ATTEMPT=0
    for gap in ${GAPS//,/ } ""; do
        ATTEMPT=$((ATTEMPT + 1))
        : > "$RECEIPT" || exit 1
        TRANSFER=$(curl -sS --retry 0 --connect-timeout 10 --max-time 30 -X POST \
          -H "Content-Type: application/json; charset=utf-8" \
          --data-binary "@$part" \
          --output "$RECEIPT" -w '%{http_code} %{size_upload}' \
          -K - <<CURL_CFG 2>"$PARTS_DIR/curl.err"
url = "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage"
CURL_CFG
)
        CURL_RC=$?
        HTTP_CODE=${TRANSFER%% *}
        # Retry a failed transfer with no response and a measured zero upload,
        # or a 5xx before upload or with an explicit Bot API rejection. A gateway
        # error or an incomplete response after upload may conceal a delivery.
        case "$TRANSFER" in
            '000 0') [ "$CURL_RC" -ne 0 ] || break ;;
            5[0-9][0-9]' 0') : ;;
            5[0-9][0-9]' '*)
                [ "$CURL_RC" -eq 0 ] && receipt_has_ok "$RECEIPT" false || break ;;
            *) break ;;
        esac
        [ -n "$gap" ] || break
        echo "telegram-send: attempt $ATTEMPT failed (HTTP $HTTP_CODE), retrying in ${gap}s" >&2
        sleep "$gap"
    done
    BODY=$(cat "$RECEIPT")
    CURL_ERR=$(cat "$PARTS_DIR/curl.err" 2>/dev/null)
    # Mask the bot token before anything is printed. Keeping it out of argv is only
    # half the job: curl's own diagnostics quote the URL — token included — and
    # they go straight into a cron log that is not treated as a secret store. Bash
    # substitution, not sed: the token is substituted as a literal, whereas sed
    # would treat / & \ inside it as syntax and leave it intact.
    BODY="${BODY//"$TELEGRAM_BOT_TOKEN"/***TOKEN***}"
    CURL_ERR="${CURL_ERR//"$TELEGRAM_BOT_TOKEN"/***TOKEN***}"

    if [ "$CURL_RC" -ne 0 ] || [ "$HTTP_CODE" != "200" ] || ! receipt_has_ok "$RECEIPT" true; then
        echo "telegram-send: Bot API error (HTTP ${HTTP_CODE:-?}): $BODY${CURL_ERR:+ [$CURL_ERR]}" >&2
        status=1
        continue
    fi
    printf '%s\n' "$BODY"
done

# The Matrix helper persists every part before sending and retains failed parts
# for explicit replay. Credentials travel in the environment, never argv.
if [ -n "$MATRIX_HOMESERVER$MATRIX_ACCESS_TOKEN$MATRIX_ROOM_ID" ]; then
    MATRIX_HOMESERVER="$MATRIX_HOMESERVER" MATRIX_ACCESS_TOKEN="$MATRIX_ACCESS_TOKEN" \
      MATRIX_ROOM_ID="$MATRIX_ROOM_ID" MATRIX_RETRY_GAPS="${MATRIX_RETRY_GAPS-10,30}" \
      PYTHONIOENCODING=utf-8 "$PYTHON" "$(dirname "$0")/lib/matrix_delivery.py" \
      --send "$PARTS_DIR/message.txt" || :
fi

exit "$status"
