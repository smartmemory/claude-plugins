# SmartMemory plugin hook helpers. Sourced by session-start.sh and guard.sh, never run.
# Plain POSIX sh. Reads only local files and the hook's own input. Sends nothing anywhere.

# The marker file that turns SmartMemory saves off for a folder and every folder under it.
SM_OFF_MARKER=".smartmemory-off"

# sm_json <cwd|text> <hook json>: read the hook input as JSON, with awk only (no jq, no python).
#   cwd:  print the hook's own "cwd", with every byte that is not plain written so that printf %b restores it.
#         Fails when the input has none.
#   text: print the input with the escapes in its strings undone (a line break becomes a space), so a key or
#         password looks the way the user wrote it. The hook's own path and id fields are left out, and fields
#         of the same name inside the data being saved stay in. Fails when the input is not one whole JSON object.
# A record is what stands between two quotes, so a long text is read in pieces and never character by character.
sm_json() {
    printf '%s' "$2" 2>/dev/null | LC_ALL=C awk -v mode="$1" '
        BEGIN {
            RS = "\""; ORS = ""
            split("cwd transcript_path agent_transcript_path session_id tool_use_id", names, " ")
            for (i in names) own[names[i]] = 1
        }
        # The number written as four hex digits, or -1.
        function hex(s,    i, d, v) {
            if (length(s) < 4) return -1
            for (i = 1; i <= 4; i++) {
                d = index("0123456789abcdef", tolower(substr(s, i, 1)))
                if (d == 0) return -1
                v = v * 16 + d - 1
            }
            return v
        }
        function byte(b) { return sprintf("\\0%03o", b) }
        # One character given by its number: for the folder its UTF-8 bytes, for names and text something to match on.
        # Only the folder itself can be spoiled by a character no folder name has, not the text around it.
        function character(v) {
            if (!is_cwd) {
                # The second half of a pair belongs to the character right before it.
                second = (high && v >= 56320 && v < 57344)
                high = (v >= 55296 && v < 56320)
                if (v < 33 || (v > 8191 && v < 8203) || index(" 127 133 160 5760 8232 8233 8239 8287 12288 ", " " v " ")) return " "
                return v < 127 ? sprintf("%c", v) : second ? "" : "?"
            }
            if (v == 0 || (high && (v < 56320 || v > 57343))) bad = 1
            if (v >= 55296 && v < 56320) { high = v; return "" }
            if (high && v >= 56320 && v < 57344) {
                v = 65536 + (high - 55296) * 1024 + v - 56320
                high = 0
            }
            if (v < 128) return byte(v)
            if (v < 2048) return byte(192 + int(v / 64)) byte(128 + v % 64)
            if (v < 65536) return byte(224 + int(v / 4096)) byte(128 + int(v / 64) % 64) byte(128 + v % 64)
            return byte(240 + int(v / 262144)) byte(128 + int(v / 4096) % 64) byte(128 + int(v / 64) % 64) byte(128 + v % 64)
        }
        # Something else came after the first half of a pair, so its second half can no longer follow.
        function alone() {
            if (high && is_cwd) bad = 1
            high = 0
        }
        function put(s) {
            if (keep) held = held s
            if (mode == "text" && !drop) print s
        }
        # A piece of a string. Returns 1 when it ends in a lone backslash: the quote after it is part of the text.
        function piece(s,    n, i, c, v, part) {
            if (mode == "text") {
                # The same for characters that are not escaped: one of them is one "?" or a space, in every language setting.
                # Four or more in a row stay four, which is as far as the patterns count, so a long text takes one step.
                gsub(/[\001-\037\177]|\302[\205\240]|\341\232\200|\342\200[\200-\212\250\251\257]|\342\201\237|\343\200\200/, " ", s)
                gsub(/[\300-\377][\200-\277]*[\300-\377][\200-\277]*[\300-\377][\200-\277]*[\300-\377][\200-\377]*/, "????", s)
                gsub(/[\300-\377][\200-\277]*/, "?", s)
            }
            n = split(s, part, /\\/)
            if (n > 0) put(part[1])
            for (i = 2; i <= n; i++) {
                c = substr(part[i], 1, 1)
                if (c != "u") alone()
                if (c == "") {
                    if (i == n) { put("\""); return 1 }
                    put(mode == "cwd" ? "\\\\" : "\\")
                    put(part[++i])
                } else if (c == "u") {
                    v = hex(substr(part[i], 2, 4))
                    if (v < 0) bad = 1
                    else put(character(v))
                    if (length(part[i]) > 5) alone()
                    put(substr(part[i], 6))
                } else {
                    v = index("btnfr", c)
                    put(v ? character(substr("0809101213", 2 * v - 1, 2) + 0) : c)
                    put(substr(part[i], 2))
                }
            }
            return 0
        }
        # Outside a string: follow the depth, and note what the next string is.
        !inside {
            gsub(/[ \t\r\n]+/, " ")
            # The quote that ends the last string. A text that is not a name ends its line here, so the quote and the
            # brackets after it are not counted as part of a password.
            if (open) print ($0 ~ /^ ?:/ ? "\"" : "\n\"")
            open = 0
            if (NR == 1 ? $0 !~ /^ ?[{]/ : depth == 0) bad = 1
            depth += gsub(/[{[]/, "&") - gsub(/[]}]/, "&")
            if (mode == "text") print
            last = $0
            sub(/ $/, "", last)
            last = substr(last, length(last))
            inside = 1
            is_name = (depth == 1 && last != ":")
            drop = (depth == 1 && last == ":" && (name in own))
            is_cwd = (drop && mode == "cwd" && name == "cwd")
            keep = (is_name || is_cwd)
            held = ""
            high = 0
            if (mode == "text" && !drop) print "\""
            next
        }
        {
            if (piece($0)) next
            inside = 0
            open = (mode == "text" && !drop)
            if (is_name) name = held
            if (is_cwd) {
                # The shell drops a line break at the end of a name, and the folder would be mistaken for another.
                if (!bad && !high && held !~ /\\0012$/) { print held; found = 1 }
                exit
            }
        }
        END {
            if (mode == "cwd") exit(found ? 0 : 3)
            exit((!bad && inside && depth == 0) ? 0 : 3)
        }
    '
}

# sm_cwd_from_input <hook json>: the session's folder, or nothing. Fails when the input names none.
# It is the first "cwd" among the hook's own fields. One inside the data being saved is the user's text.
sm_cwd_from_input() {
    cwd=$(sm_json cwd "$1") || return 2
    [ -n "$cwd" ] || return 2
    printf '%b' "$cwd"
}

# sm_find_marker <dir>: print the path of the nearest off-limits marker at or above <dir>, or nothing.
# Returns 2 when a folder was named and could not be looked at, which is not the same as "no marker".
sm_find_marker() {
    d="$1"
    [ -n "$d" ] || return 0
    d=$(cd "$d" 2>/dev/null && pwd -P) || return 2
    while :; do
        if [ -e "$d/$SM_OFF_MARKER" ]; then
            printf '%s\n' "$d/$SM_OFF_MARKER"
            return 0
        fi
        [ "$d" = "/" ] && return 0
        d=${d%/*}
        [ -n "$d" ] || d=/
    done
}

# sm_off_limits <hook json>: print the marker that applies to this session, checking the session's
# folder from the input, the project folder and the hook's own folder. Nothing printed and status 0 = not off
# limits. Status 2 = no marker was found, but one of those folders could not be checked or the input names no
# session folder.
sm_off_limits() {
    looked=0
    seen=""
    session=$(sm_cwd_from_input "$1") || looked=2
    for dir in "$session" "${CLAUDE_PROJECT_DIR:-}" "$PWD"; do
        # The three are usually the same folder: look once.
        [ "$dir" = "$seen" ] && continue
        seen="$dir"
        m=$(sm_find_marker "$dir") || looked=2
        if [ -n "$m" ]; then
            printf '%s\n' "$m"
            return 0
        fi
    done
    return $looked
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
