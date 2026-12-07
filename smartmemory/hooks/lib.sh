# SmartMemory plugin hook helpers. Sourced by session-start.sh and guard.sh, never run.
# Plain POSIX sh. Reads only local files and the hook's own input. Sends nothing anywhere.

# The marker file that turns SmartMemory saves off for a folder and every folder under it.
SM_OFF_MARKER=".smartmemory-off"

# sm_cwd_from_input <hook json>: the "cwd" field of the hook input, or nothing.
sm_cwd_from_input() {
    printf '%s' "$1" | tr '\n' ' ' | sed -n 's/.*"cwd"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'
}

# sm_find_marker <dir>: print the path of the nearest off-limits marker at or above <dir>, or nothing.
sm_find_marker() {
    d="$1"
    [ -n "$d" ] || return 0
    [ -d "$d" ] || return 0
    d=$(cd "$d" 2>/dev/null && pwd -P) || return 0
    while :; do
        if [ -e "$d/$SM_OFF_MARKER" ]; then
            printf '%s\n' "$d/$SM_OFF_MARKER"
            return 0
        fi
        [ "$d" = "/" ] && return 0
        d=$(dirname "$d")
    done
}

# sm_off_limits <hook json>: print the marker that applies to this session, checking the session's
# folder from the input, the project folder and the hook's own folder. Nothing printed = not off limits.
sm_off_limits() {
    for dir in "$(sm_cwd_from_input "$1")" "${CLAUDE_PROJECT_DIR:-}" "$PWD"; do
        m=$(sm_find_marker "$dir")
        if [ -n "$m" ]; then
            printf '%s\n' "$m"
            return 0
        fi
    done
}

# The address of the SmartMemory service this plugin connects to. A connection outside the plugin with the
# same address gives the assistant a second copy of the same tools.
SM_URL_RE='"url"[[:space:]]*:[[:space:]]*"https://mcp\.smartmemory\.ai/mcp/?"'

# sm_servers_in <file> <top scope>: print "scope|name|project" for each server with the SmartMemory address
# in a Claude Code config file (.claude.json or .mcp.json, as Claude Code writes them, two-space indented).
# Top-level servers get <top scope>, and servers under "projects" get "local" and their project folder.
sm_servers_in() {
    [ -f "$1" ] || return 0
    awk -v top="$2" -v re="$SM_URL_RE" '
        /^  "mcpServers": \{/ { blk = "top"; next }
        /^  "projects": \{/ { inproj = 1; next }
        blk == "top" && /^  \}/ { blk = ""; next }
        inproj && /^  \}/ { inproj = 0; next }
        inproj && /^    "[^"]*": \{/ { p = $0; sub(/^    "/, "", p); sub(/": \{.*/, "", p); next }
        inproj && /^      "mcpServers": \{/ { blk = "local"; next }
        blk == "local" && /^      \}/ { blk = ""; next }
        blk == "top" && /^    "[^"]*": \{/ { n = $0; sub(/^    "/, "", n); sub(/".*/, "", n); next }
        blk == "local" && /^        "[^"]*": \{/ { n = $0; sub(/^        "/, "", n); sub(/".*/, "", n); next }
        blk == "top" && $0 ~ re { print top "|" n "|" }
        blk == "local" && $0 ~ re { print "local|" n "|" p }
    ' "$1" 2>/dev/null
}

# sm_old_connections <session folder>: print "scope|name|project" for each SmartMemory connection added
# outside this plugin that this session loads: user scope, local scope for the session's folder or a folder
# above it, and the project's .mcp.json. Prints "unknown||<file>" when a file names the address in a layout
# this reader does not know. Reads local files only.
sm_old_connections() {
    here="$1"
    real="$here"
    [ -n "$here" ] && [ -d "$here" ] && real=$(cd "$here" 2>/dev/null && pwd -P)
    if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then cfg="$CLAUDE_CONFIG_DIR/.claude.json"; else cfg="$HOME/.claude.json"; fi
    for f in "$cfg" "${CLAUDE_PROJECT_DIR:-$here}/.mcp.json"; do
        [ -f "$f" ] || continue
        scope=user
        [ "$f" = "$cfg" ] || scope=project
        found=$(sm_servers_in "$f" "$scope")
        if [ -z "$found" ]; then
            grep -Eq "$SM_URL_RE" "$f" 2>/dev/null && [ "$scope" = project ] && printf 'unknown||%s\n' "$f"
            continue
        fi
        printf '%s\n' "$found" | while IFS='|' read -r s n p; do
            if [ "$s" = local ]; then
                case "$here/" in "$p"/*) ;; *) case "$real/" in "$p"/*) ;; *) continue ;; esac ;; esac
            fi
            printf '%s|%s|%s\n' "$s" "$n" "$p"
        done
    done
}
