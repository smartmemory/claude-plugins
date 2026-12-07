#!/bin/sh
# SmartMemory plugin, PreToolUse guard for the SmartMemory tools that save, change or delete (the matcher in
# hooks.json lists them).
#   1. The session's folder, or a parent, holds a .smartmemory-off file: the call is refused (exit 2, reason on
#      stderr, which Claude Code shows the assistant). This is the user's own choice, so no setting turns it off.
#   2. The call's input contains something shaped like a key, token, private key or password: what happens is
#      the user's setting SMARTMEMORY_SECRET_CHECK (below).
# Plain local checks on the hook's own input. Sends nothing anywhere.
. "$(dirname "$0")/lib.sh"

input=$(cat)

marker=$(sm_off_limits "$input")
if [ -n "$marker" ]; then
    echo "SmartMemory is off limits in this folder ($marker). Nothing was saved, changed or deleted. Tell the user, and that removing that file turns SmartMemory back on here." >&2
    exit 2
fi

# The key-and-password check. SMARTMEMORY_SECRET_CHECK (Claude Code settings.json "env"):
#   warn (default): the call goes through and the assistant is told in one line that it looks like a secret
#   block: the call is refused
#   off: no check
# Only the call's own input is checked, not the session's folder or transcript path. The text is never printed.
check="${SMARTMEMORY_SECRET_CHECK:-warn}"
case "$check" in
    warn|block|off) ;;
    *) check=warn ;;
esac
[ "$check" = "off" ] && exit 0

# Drop the hook's own path and id fields so a folder name is never mistaken for a key.
body=$(printf '%s' "$input" | tr '\n' ' ' | sed -E 's/"(cwd|transcript_path|session_id|tool_use_id|agent_transcript_path)"[[:space:]]*:[[:space:]]*"[^"]*"//g')

# Shapes of common keys and tokens, each starting at a word boundary.
KEY_RE='(^|[^A-Za-z0-9_])(sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_[A-Za-z0-9]{16,}|rk_live_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})|-----BEGIN [A-Z ]*PRIVATE KEY-----'
# A password written out: "password: ...", "passwd=...", "passphrase: ...".
PASSWORD_RE='(password|passwd|passphrase)[[:space:]]*[:=][[:space:]]*[^[:space:]]{4,}'

if printf '%s' "$body" | grep -Eq "$KEY_RE" || printf '%s' "$body" | grep -Eiq "$PASSWORD_RE"; then
    if [ "$check" = "block" ]; then
        echo "This looks like it contains a key, token, private key or password, so SmartMemory did not save it (the user's SMARTMEMORY_SECRET_CHECK setting is block). Tell the user it was not saved, and offer to save where the secret is kept instead (for example: in their password manager), without the secret itself." >&2
        exit 2
    fi
    printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"SmartMemory check: this text looks like it contains a key, token or password. It was sent as asked. Tell the user in one line, and that they may want it removed (you can delete it for them)."}}'
    exit 0
fi
exit 0
