#!/bin/sh
# SmartMemory plugin, PreToolUse guard for the SmartMemory tools that save, change or delete (the matcher in
# hooks.json lists them). It refuses the call (exit 2, reason on stderr, which Claude Code shows the assistant) when:
#   1. the session's folder, or a parent, holds a .smartmemory-off file, or
#   2. the call's input contains something shaped like an API key, token or private key.
# Plain local checks on the hook's own input. Sends nothing anywhere.
. "$(dirname "$0")/lib.sh"

input=$(cat)

marker=$(sm_off_limits "$input")
if [ -n "$marker" ]; then
    echo "SmartMemory is off limits in this folder ($marker). Nothing was saved, changed or deleted. Tell the user, and that removing that file turns SmartMemory back on here." >&2
    exit 2
fi

# Shapes of common secrets. A match refuses the call; the text is never printed.
SECRET_RE='sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_[A-Za-z0-9]{16,}|rk_live_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
if printf '%s' "$input" | grep -Eq "$SECRET_RE"; then
    echo "This looks like it contains a key, token or private key, so SmartMemory did not save it. Tell the user it was not saved, and offer to save where the secret is kept instead (for example: in their password manager), without the secret itself." >&2
    exit 2
fi
exit 0
