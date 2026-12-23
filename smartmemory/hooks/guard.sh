#!/bin/sh
# SmartMemory plugin, PreToolUse guard. It runs for every tool of a SmartMemory connection except those that
# only read (the matcher in hooks.json lists them). A tool that list does not name counts as one that writes.
#   1. The session's folder, or a parent, holds a .smartmemory-off file: the call is refused (exit 2, reason on
#      stderr, which Claude Code shows the assistant). This is the user's own choice, so no setting turns it off.
#   2. The call's input contains something shaped like a key, token, private key or password: what happens is
#      the user's setting SMARTMEMORY_SECRET_CHECK (below).
#   3. Either check could not run: refused when the setting is block, otherwise let through with a warning.
# Plain local checks on the hook's own input. Sends nothing anywhere.
# SMARTMEMORY_SECRET_CHECK (Claude Code settings.json "env"):
#   warn (default): the call goes through and the assistant is told in one line what was found or not checked
#   block: the call is refused
#   off: no key and password check (the off-limits folder is still checked)
check="${SMARTMEMORY_SECRET_CHECK:-warn}"
case "$check" in
    warn|block|off) ;;
    *) check=warn ;;
esac

# Warnings are collected and printed once. They are fixed text, so they are safe inside the JSON.
notes=""
finish() {
    if [ -n "$notes" ]; then
        printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"%s"}}\n' "$notes"
    fi
    exit 0
}

# unchecked <what could not be checked> <what to do>: a check that did not run is not a pass.
unchecked() {
    if [ "$check" = "block" ]; then
        echo "SmartMemory could not check $1, so nothing was saved, changed or deleted (the SMARTMEMORY_SECRET_CHECK setting is block). Tell the user: $2" >&2
        exit 2
    fi
    notes="${notes}SmartMemory warning: it could not check $1. The call was let through. Tell the user in one line: $2 "
}

input=$(cat) || input=""
[ -n "$input" ] || unchecked "this call, because its input could not be read" "try again, and if it repeats, restart Claude Code."

case "$0" in
    */*) here=${0%/*} ;;
    *) here=. ;;
esac
if [ -r "$here/lib.sh" ] && . "$here/lib.sh" && command -v sm_off_limits >/dev/null 2>&1; then
    marker=$(sm_off_limits "$input")
    looked=$?
    if [ -n "$marker" ]; then
        echo "SmartMemory is off limits in this folder ($marker). Nothing was saved, changed or deleted. Tell the user, and that removing that file turns SmartMemory back on here." >&2
        exit 2
    fi
    [ "$looked" -eq 0 ] || unchecked "whether this folder is off limits" "start Claude Code again from a folder that exists and that you can open."
else
    unchecked "whether this folder is off limits, because part of the plugin is missing or unreadable" "update or reinstall the SmartMemory plugin."
fi

[ "$check" = "off" ] && finish
[ -n "$input" ] || finish

# The text as the user wrote it, without the hook's own path and id fields, so a folder name is never mistaken
# for a key. What could be read is still looked at when the rest could not.
body=""
if command -v sm_json >/dev/null 2>&1; then body=$(sm_json text "$input"); else false; fi ||
    unchecked "this text for passwords and keys" "check what was sent for secrets, and that the awk command works on this computer."
[ -n "$body" ] || finish

# Shapes of common keys and tokens, each starting at a word boundary.
KEY_RE='(^|[^A-Za-z0-9_])(sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_[A-Za-z0-9]{16,}|rk_live_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})|-----BEGIN [A-Z ]*PRIVATE KEY-----'
# A password written out: "password: ...", "passwd=...", "passphrase: ...", or as a named field with its value
# in quotes or digits: {"password": "..."}.
PASSWORD_RE='(password|passwd|passphrase)([[:space:]]*[:=][[:space:]]*[^[:space:]]{4,}|\\*["'\''][[:space:]]*[:=][[:space:]]*(\\*["'\''][^"'\'']{4,}|[0-9]{4,}))'

# grep: 0 found, 1 not found, anything else means it did not run.
printf '%s' "$body" | grep -Eq "$KEY_RE"
key=$?
password=1
if [ "$key" -ne 0 ]; then
    printf '%s' "$body" | grep -Eiq "$PASSWORD_RE"
    password=$?
fi

if [ "$key" -eq 0 ] || [ "$password" -eq 0 ]; then
    if [ "$check" = "block" ]; then
        echo "This looks like it contains a key, token, private key or password, so SmartMemory did not save it (the user's SMARTMEMORY_SECRET_CHECK setting is block). Tell the user it was not saved, and offer to save where the secret is kept instead (for example: in their password manager), without the secret itself." >&2
        exit 2
    fi
    notes="${notes}SmartMemory check: this text looks like it contains a key, token or password. It was sent as asked. Tell the user in one line, and that they may want it removed (you can delete it for them)."
elif [ "$key" -gt 1 ] || [ "$password" -gt 1 ]; then
    unchecked "this text for passwords and keys" "check what was sent for secrets, and that the grep command works on this computer."
fi
finish
