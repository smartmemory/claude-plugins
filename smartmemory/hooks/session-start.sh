#!/bin/sh
# SmartMemory plugin, SessionStart hook. Prints a few lines that Claude Code adds to the session's context.
# It does not call SmartMemory itself: the recall it asks for is the assistant's own call through the
# signed-in connection. Settings (environment variables, set in Claude Code's settings.json "env"):
#   SMARTMEMORY_RECALL_AT_START  on (default) | off
#   SMARTMEMORY_SESSION_SUMMARY  auto (default) | ask | off
#   SMARTMEMORY_SECRET_CHECK     warn (default) | block | off   (read by guard.sh, only checked here)
# A .smartmemory-off file in this folder or any parent turns saving off here.
. "$(dirname "$0")/lib.sh"

input=$(cat)
notes=""

recall="${SMARTMEMORY_RECALL_AT_START:-on}"
case "$recall" in
    on|off) ;;
    *) notes="${notes}SMARTMEMORY_RECALL_AT_START is \"$recall\", which is not on or off, so on is used. "; recall=on ;;
esac
summary="${SMARTMEMORY_SESSION_SUMMARY:-auto}"
case "$summary" in
    auto|ask|off) ;;
    *) notes="${notes}SMARTMEMORY_SESSION_SUMMARY is \"$summary\", which is not auto, ask or off, so auto is used. "; summary=auto ;;
esac

secret="${SMARTMEMORY_SECRET_CHECK:-warn}"
case "$secret" in
    warn|block|off) ;;
    *) notes="${notes}SMARTMEMORY_SECRET_CHECK is \"$secret\", which is not warn, block or off, so warn is used. " ;;
esac

# An older SmartMemory connection added outside this plugin (claude mcp add) gives the assistant two copies
# of the same tools. Say so once, with the command that removes it.
old=""
conns=$(sm_old_connections "$(sm_cwd_from_input "$input")")
while IFS='|' read -r scope name proj; do
    case "$scope" in
        user) one="\`claude mcp remove $name -s user\`" ;;
        local) one="\`claude mcp remove $name -s local\` (run in $proj)" ;;
        project) one="\`claude mcp remove $name -s project\`" ;;
        unknown) one="removing the SmartMemory entry from $proj" ;;
        *) continue ;;
    esac
    if [ -n "$old" ]; then old="$old and $one"; else old="$one"; fi
done <<EOF_CONNS
$conns
EOF_CONNS
old_line=""
[ -n "$old" ] && old_line="The user also has an older SmartMemory connection added outside this plugin, so SmartMemory tools may appear twice: use the ones whose names start with mcp__plugin_smartmemory_smartmemory__, and tell the user once that they can remove it with $old."

marker=$(sm_off_limits "$input")
if [ -n "$marker" ]; then
    echo "SmartMemory: this folder is marked off limits by $marker."
    echo "Do not save, update or delete anything in SmartMemory in this session. The SmartMemory plugin blocks those calls here."
    echo "If the user asks you to remember something, say in one line that SmartMemory is off for this folder and that removing that file turns it back on."
    echo "Reading memories is still allowed when the user asks for it."
    [ -n "$old_line" ] && echo "$old_line"
    [ -n "$notes" ] && echo "Tell the user once: $notes"
    exit 0
fi

echo "SmartMemory (long-term memory) is connected for this session. Follow the smartmemory skill for when to save, record decisions and recall."
echo "Always: before memory_delete, show the user the item you found (its text and id) and delete it only after they say yes. The request to forget is not a yes, however exactly it names the item. Only an explicit confirmation counts (\"yes, delete it\", \"no need to ask\"), and one given up front in the same request counts when exactly one item matches. Before recording a decision, call decision_search on the topic, and if a current decision covers it, use decision_supersede, never a second decision_create."
if [ "$recall" = "on" ]; then
    echo "Before your first answer that depends on the user, this project or earlier sessions, call memory_recall_pack with budget_tokens 1500 and a query of a few words from the user's request. Use what is relevant and do not list memories the user did not ask about."
fi
case "$summary" in
    auto) echo "When a piece of work is finished, or the user says they are stopping, save one summary with memory_save: two to four sentences on what was done, the cause of any problem, the fix and what is left, with the tag session-summary. Once per piece of work, not every turn. Say in one line that you saved it." ;;
    ask) echo "When a piece of work is finished, or the user says they are stopping, offer to save a two to four sentence summary of it to SmartMemory, and save it with memory_save (tag session-summary) only if the user says yes." ;;
    off) ;;
esac
[ -n "$old_line" ] && echo "$old_line"
[ -n "$notes" ] && echo "Tell the user once: $notes"
exit 0
