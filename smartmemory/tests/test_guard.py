"""The write guard: which tool calls reach it (the hooks.json matcher) and what guard.sh then does.

Run: python -m pytest smartmemory/tests/test_guard.py  (standard library and pytest only; nothing is sent anywhere).
"""

import ast
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
MATCHER = HOOKS["PreToolUse"][0]["matcher"]
# Every tool of the SmartMemory MCP server and whether it only reads. Made by gen_mcp_tools.py, which says how.
TOOLS = json.loads((Path(__file__).with_name("mcp_tools.json")).read_text())
MADE_FROM = TOOLS.pop("made_from")
WRITE_TOOLS = sorted({n for surface in TOOLS.values() for n, reads in surface.items() if not reads})
READ_TOOLS = sorted({n for surface in TOOLS.values() for n in surface} - set(WRITE_TOOLS))
OUR_SERVERS = ["smartmemory", "plugin_smartmemory_smartmemory", "smartmemory-local", "my-smartmemory_2", "claude_ai_SmartMemory"]
OUR_SERVERS += ["claude_ai_Smart_Memory", "smartmemory-company"]


def test_the_tool_list_has_both_surfaces_and_the_hosted_decision_writes():
    assert MADE_FROM.startswith("smartmemory-mcp ")
    assert {"local", "hosted"} == set(TOOLS)
    assert {"decision_retract", "evidence_record", "decision_try_activate"} <= set(WRITE_TOOLS)
    assert "memory_search" in READ_TOOLS


@pytest.mark.parametrize("server", OUR_SERVERS)
def test_every_tool_that_writes_is_guarded(server):
    assert [t for t in WRITE_TOOLS if not re.search(MATCHER, f"mcp__{server}__{t}")] == []


@pytest.mark.parametrize("server", OUR_SERVERS)
def test_no_tool_that_only_reads_is_matched(server):
    assert [t for t in READ_TOOLS if re.search(MATCHER, f"mcp__{server}__{t}")] == []


def test_a_tool_that_does_not_exist_yet_is_guarded():
    assert re.search(MATCHER, "mcp__smartmemory__memory_brand_new_write")
    assert re.search(MATCHER, "mcp__smartmemory__memory_search_and_delete")


def test_the_reading_list_is_exactly_the_tools_that_only_read():
    listed = re.search(r"\(\?!\.\*__\(\?:(.*?)\)\$\)", MATCHER).group(1).split("|")
    assert listed == READ_TOOLS


def test_a_tool_marked_as_reading_that_changes_stored_data_is_guarded():
    source = ast.parse(Path(__file__).with_name("gen_mcp_tools.py").read_text())
    named = [n.value for n in source.body if isinstance(n, ast.Assign) and n.targets[0].id == "NOT_ONLY_READING"]
    reasons = ast.literal_eval(named[0])
    assert {"memory_anchor_check_drift", "evolution_dream"} <= set(reasons)
    assert all(reasons.values())
    assert [t for t in reasons if not re.search(MATCHER, f"mcp__smartmemory-local__{t}")] == []


@pytest.mark.parametrize(
    "name",
    [
        "mcp__notes__memory_save",  # another product's tool
        "mcp__notes__memory_delete",
        "mcp__smartmemory__memory_search",
        "mcp__smartmemory-crm__note_add",  # the CRM is another service, with its own records
        "mcp__claude_ai_SmartMemory_CRM__note_add",
    ],
)
def test_other_tools_are_left_alone(name):
    assert not re.search(MATCHER, name)


def guard(folder: Path, content: str, check: str = "block", **fields) -> subprocess.CompletedProcess:
    call = {
        "cwd": str(folder),
        "tool_name": "mcp__smartmemory__memory_save",
        "tool_input": {"content": content, **fields},
    }
    env = {"PATH": "/usr/bin:/bin", "HOME": str(folder), "SMARTMEMORY_SECRET_CHECK": check}
    return subprocess.run(
        ["sh", str(PLUGIN / "hooks" / "guard.sh")],
        input=json.dumps(call),
        capture_output=True,
        text=True,
        cwd=folder,
        env=env,
    )


@pytest.mark.parametrize("check", ["warn", "block", "off"])
def test_guard_refuses_a_save_in_a_marked_folder_and_below(tmp_path, check):
    (tmp_path / ".smartmemory-off").touch()
    (tmp_path / "a" / "b").mkdir(parents=True)
    result = guard(tmp_path / "a" / "b", "CSV writer done", check)
    assert result.returncode == 2
    assert "off limits" in result.stderr


def test_guard_refuses_a_password_in_block_mode_without_printing_it(tmp_path):
    result = guard(tmp_path, "password: sample1234")
    assert result.returncode == 2
    assert "sample1234" not in result.stdout + result.stderr


def test_guard_warns_about_a_password_without_printing_it(tmp_path):
    result = guard(tmp_path, "password: sample1234", "warn")
    assert (result.returncode, result.stderr) == (0, "")
    assert "looks like it contains" in json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "sample1234" not in result.stdout


def test_guard_does_not_look_for_passwords_when_the_check_is_off(tmp_path):
    result = guard(tmp_path, "password: sample1234", "off")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_a_folder_named_in_the_saved_fields_is_not_the_session_folder(tmp_path):
    result = guard(tmp_path, "ok", metadata={"cwd": "/no/such/folder"})
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_guard_lets_an_ordinary_save_through(tmp_path):
    result = guard(tmp_path, "CSV writer done")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def broken_guard(folder: Path, check: str | None, broken: str = "", script: Path | None = None, cwd: str = ""):
    """Run guard.sh with one thing wrong. ``broken`` names a system command that fails in this run."""
    bin_dir = folder / "bin"
    bin_dir.mkdir(exist_ok=True)
    if broken:
        (bin_dir / broken).write_text("#!/bin/sh\nexit 2\n")
        (bin_dir / broken).chmod(0o755)
    call = {"cwd": cwd or str(folder), "tool_name": "mcp__smartmemory__memory_save", "tool_input": {"content": "ok"}}
    env = {"PATH": f"{bin_dir}:/usr/bin:/bin", "HOME": str(folder)}
    if check:
        env["SMARTMEMORY_SECRET_CHECK"] = check
    return subprocess.run(
        ["/bin/sh", str(script or PLUGIN / "hooks" / "guard.sh")],
        input=json.dumps(call),
        capture_output=True,
        text=True,
        cwd=folder,
        env=env,
    )


def breakages(folder: Path) -> dict[str, dict]:
    alone = folder / "alone"
    alone.mkdir()
    shutil.copy(PLUGIN / "hooks" / "guard.sh", alone / "guard.sh")
    commands = {name: {"broken": name} for name in ("cat", "awk", "grep")}
    return {**commands, "helper": {"script": alone / "guard.sh"}, "folder": {"cwd": str(folder / "gone")}}


BREAKAGES = ["cat", "awk", "grep", "helper", "folder"]


@pytest.mark.parametrize("what", BREAKAGES)
def test_a_check_that_could_not_run_refuses_in_block_mode(tmp_path, what):
    result = broken_guard(tmp_path, "block", **breakages(tmp_path)[what])
    assert result.returncode == 2, result.stdout + result.stderr
    assert "could not check" in result.stderr and "Tell the user:" in result.stderr


@pytest.mark.parametrize("what", BREAKAGES)
def test_a_check_that_could_not_run_warns_without_any_setting(tmp_path, what):
    result = broken_guard(tmp_path, None, **breakages(tmp_path)[what])
    assert result.returncode == 0, result.stderr
    assert "could not check" in json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def test_nothing_broken_is_a_silent_pass(tmp_path):
    for check in (None, "warn", "block", "off"):
        result = broken_guard(tmp_path, check)
        assert (result.returncode, result.stdout, result.stderr) == (0, "", ""), check


def test_a_marker_still_refuses_when_another_folder_cannot_be_checked(tmp_path):
    (tmp_path / ".smartmemory-off").touch()
    result = broken_guard(tmp_path, None, cwd=str(tmp_path / "gone"))
    assert result.returncode == 2
    assert "off limits" in result.stderr


@pytest.mark.parametrize("name", ["with space", "caf\u00e9", "back\\slash"])
def test_an_unusual_folder_name_can_still_be_checked(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    call = {"cwd": str(folder), "tool_name": "mcp__smartmemory__memory_save", "tool_input": {"content": "ok"}}
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "SMARTMEMORY_SECRET_CHECK": "block"}
    run = ["/bin/sh", str(PLUGIN / "hooks" / "guard.sh")]
    text = json.dumps(call, ensure_ascii=False)
    result = subprocess.run(run, input=text, capture_output=True, text=True, cwd=tmp_path, env=env)
    assert (result.returncode, result.stderr) == (0, "")
    (folder / ".smartmemory-off").touch()
    result = subprocess.run(run, input=text, capture_output=True, text=True, cwd=tmp_path, env=env)
    assert result.returncode == 2 and "off limits" in result.stderr


def raw_guard(folder: Path, text: str, check: str | None = "block") -> subprocess.CompletedProcess:
    """guard.sh on this exact input, run from a folder with no marker."""
    env = {"PATH": "/usr/bin:/bin", "HOME": str(folder)}
    if check:
        env["SMARTMEMORY_SECRET_CHECK"] = check
    run = ["/bin/sh", str(PLUGIN / "hooks" / "guard.sh")]
    return subprocess.run(run, input=text, capture_output=True, text=True, cwd=folder, env=env)


def hook_input(folder, tool_input, **fields) -> dict:
    """The fields in the order Claude Code sends them, the session's folder before what is being saved."""
    ids = {"session_id": "0b1c", "transcript_path": "/home/me/.claude/projects/x/0b1c.jsonl"}
    call = {"hook_event_name": "PreToolUse", "tool_name": "mcp__smartmemory__memory_save", "tool_input": tool_input}
    return {**ids, "cwd": str(folder), **call, "tool_use_id": "toolu_01", **fields}


def no_folder(folder: Path) -> dict[str, str]:
    call = hook_input(folder, {"content": "ok"})
    without = {k: v for k, v in call.items() if k != "cwd"}
    return {
        "missing": json.dumps(without),
        "empty": json.dumps({**call, "cwd": ""}),
        "null": json.dumps({**call, "cwd": None}),
        "only in the saved fields": json.dumps({**without, "tool_input": {"content": "ok", "cwd": str(folder)}}),
        "only in the saved text": json.dumps({**without, "tool_input": {"content": f'"cwd": "{folder}"'}}),
        "not JSON": "hello",
        "blank": " \n ",
        "cut off before it": json.dumps(call)[:40],
    }


@pytest.mark.parametrize(
    "what",
    ["missing", "empty", "null", "only in the saved fields", "only in the saved text", "not JSON", "blank", "cut off before it"],
)
def test_input_that_names_no_session_folder_was_not_checked(tmp_path, what):
    text = no_folder(tmp_path)[what]
    for check in ("block", None, "off"):
        result = raw_guard(tmp_path, text, check)
        said = result.stderr if check == "block" else json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        assert result.returncode == (2 if check == "block" else 0)
        assert "could not check whether this folder is off limits" in said


def test_a_marker_still_refuses_when_the_input_names_no_folder(tmp_path):
    (tmp_path / ".smartmemory-off").touch()
    for text in no_folder(tmp_path).values():
        result = raw_guard(tmp_path, text, None)
        assert result.returncode == 2 and "is off limits in this folder" in result.stderr


def test_the_session_folder_is_the_first_one_among_the_hooks_own_fields(tmp_path):
    # Claude Code writes the session's folder before what is being saved. A "cwd" in the saved data is the user's
    # text: taken for the session's, it could hide a marker or name a folder that is not there.
    off = tmp_path / "off"
    off.mkdir()
    (off / ".smartmemory-off").touch()
    clean = hook_input(tmp_path, {"content": "ok", "cwd": str(off), "metadata": {"cwd": "/no/such/folder"}})
    result = raw_guard(tmp_path, json.dumps(clean))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    marked = hook_input(off, {"content": "ok", "cwd": str(tmp_path)})
    assert "is off limits in this folder" in raw_guard(tmp_path, json.dumps(marked)).stderr
    # The same when the saved data comes first.
    moved = {"tool_input": clean["tool_input"], **{k: v for k, v in clean.items() if k != "tool_input"}}
    result = raw_guard(tmp_path, json.dumps(moved))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_input_that_stops_halfway_was_not_checked_for_passwords(tmp_path):
    text = json.dumps(hook_input(tmp_path, {"content": "ok"}))[:-30]
    result = raw_guard(tmp_path, text)
    assert result.returncode == 2
    assert "could not check this text for passwords and keys" in result.stderr


OWN_FIELDS = ["cwd", "transcript_path", "agent_transcript_path", "session_id", "tool_use_id"]


@pytest.mark.parametrize("field", OWN_FIELDS)
def test_a_saved_field_named_like_one_of_the_hooks_own_is_checked(tmp_path, field):
    for saved in ({field: "password: sample1234"}, {"metadata": {"list": [{field: "password: sample1234"}]}}):
        result = raw_guard(tmp_path, json.dumps(hook_input(tmp_path, {"content": "ok", **saved})))
        assert result.returncode == 2 and "looks like it contains" in result.stderr


def test_the_hooks_own_paths_and_ids_are_not_mistaken_for_a_password(tmp_path):
    folder = tmp_path / 'my "password: sample1234'
    folder.mkdir()
    own = {name: "/x/password: sample1234" for name in OWN_FIELDS if name != "cwd"}
    result = raw_guard(tmp_path, json.dumps(hook_input(folder, {"content": "ok"}, **own)))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


KEY = "sk-" + "a1B2" * 6
ESCAPED = {  # what stands in the JSON, between the quotes of the saved text
    "key after a quote": rf"the key is \"{KEY}\"",
    "key after a line break": rf"the key:\n{KEY}",
    "key after a tab": rf"key\t{KEY}",
    "key after a quote written as a number": rf"the key is \u0022{KEY}\u0022",
    "key after a line break written as a number": rf"the key:\u000a{KEY}",
    "key with a letter written as a number": rf"\u0073{KEY[1:]}",
    "password after a line break": r"notes\npassword: sample1234",
    "password on the next line": r"password:\nsample1234",
    "password with its colon written as a number": r"password\u003a sample1234",
    "password in quotes": r"password: \"sample1234\"",
    "password as a field in the text": r"{\"password\": \"sample1234\"}",
    "password as a field with numbered quotes": r"{\u0022password\u0022:\u0022sample1234\u0022}",
    "password as a field, escaped twice": r"{\\\"password\\\": \\\"sample1234\\\"}",
    "password as a field in single quotes": r"{'password': 'sample1234'}",
    "password as a number": r"{\"password\": 12345678}",
}


@pytest.mark.parametrize("shape", list(ESCAPED))
def test_a_key_or_password_behind_an_escape_is_seen(tmp_path, shape):
    text = json.dumps(hook_input(tmp_path, {"content": "TEXT"})).replace("TEXT", ESCAPED[shape])
    json.loads(text)
    result = raw_guard(tmp_path, text)
    assert result.returncode == 2 and "looks like it contains" in result.stderr


def test_a_password_in_a_saved_field_of_that_name_is_seen(tmp_path):
    saved = {"content": "the router", "metadata": {"password": "sample1234"}}
    assert "looks like it contains" in raw_guard(tmp_path, json.dumps(hook_input(tmp_path, saved))).stderr


CLEAN = [
    'He said "use pnpm".\n\n\tThen: C:\\new\\table, 100% \\o/ caf\u00e9 \U0001f600 \u2028 {"a": [1, {"b": "}"}]}',
    '{"password": null, "passwords": [], "passwd": "", "password_hint": true}',
    "The password field is required.\nNo password is stored.",
    "\\",
    '"',
    "",
]


@pytest.mark.parametrize("ascii_only", [True, False])
def test_ordinary_text_with_escapes_is_a_silent_pass(tmp_path, ascii_only):
    for content in CLEAN:
        saved = {"content": content, "tags": ["a", 1, None, {"x": []}], content or "k": {}}
        for indent in (None, 2):
            text = json.dumps(hook_input(tmp_path, saved), ensure_ascii=ascii_only, indent=indent)
            result = raw_guard(tmp_path, text)
            assert (result.returncode, result.stdout, result.stderr) == (0, "", ""), text


FOLDER_NAMES = ['with"quote', 'a\\"b', "back\\slash", "C:\\new", "caf\u00e9", "\U0001f600", "tab\there", "%s $HOME `id`", "u0041"]


@pytest.mark.parametrize("name", FOLDER_NAMES)
@pytest.mark.parametrize("ascii_only", [True, False])
def test_a_folder_name_with_an_escape_is_read_as_it_is(tmp_path, name, ascii_only):
    folder = tmp_path / name
    folder.mkdir()
    text = json.dumps(hook_input(folder, {"content": "ok"}), ensure_ascii=ascii_only)
    result = raw_guard(tmp_path, text)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    (folder / ".smartmemory-off").touch()
    result = raw_guard(tmp_path, text)
    assert result.returncode == 2 and "is off limits in this folder" in result.stderr


@pytest.mark.parametrize("escape", ["\\u0000", "\\ud83d", "\\ude00"])
def test_a_character_no_folder_name_has_does_not_hide_the_folder_after_it(tmp_path, escape):
    call = {"tool_input": {"content": "TEXT"}, "cwd": str(tmp_path)}
    result = raw_guard(tmp_path, json.dumps(call).replace("TEXT", escape))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_half_a_pair_is_not_joined_to_the_other_half_later_in_the_text(tmp_path):
    # Each half is a character of its own when something stands between them: four after "password:", not three.
    for between in ("x ", "\\n", '\\"'):
        content = "\\ud83d" + between + "password: no\\ude00!"
        text = json.dumps(hook_input(tmp_path, {"content": "TEXT"})).replace("TEXT", content)
        result = raw_guard(tmp_path, text)
        assert result.returncode == 2 and "looks like it contains" in result.stderr, between


@pytest.mark.parametrize("name", ["a\\ud83db\\ude00", "ab\\ud83d\\ud83d\\ude00", "ab\\ud83d\\/..\\/ab\\ud83d\\ude00"])
def test_a_folder_name_with_half_a_pair_is_not_read_as_another_folder(tmp_path, name):
    (tmp_path / "ab\U0001f600").mkdir()
    text = json.dumps(hook_input(tmp_path / "NAME", {"content": "ok"})).replace("NAME", name)
    result = raw_guard(tmp_path, text)
    assert result.returncode == 2 and "could not check whether this folder is off limits" in result.stderr


def test_a_marked_folder_is_not_mistaken_for_one_without_the_line_break_that_ends_its_name(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a\n").mkdir()
    (tmp_path / "a\n" / ".smartmemory-off").touch()
    result = raw_guard(tmp_path, json.dumps(hook_input(tmp_path / "a\n", {"content": "ok"})))
    assert result.returncode == 2 and "could not check whether this folder is off limits" in result.stderr


def test_the_folder_is_read_when_the_name_of_its_field_is_escaped(tmp_path):
    result = raw_guard(tmp_path, json.dumps(hook_input(tmp_path, {"content": "ok"})).replace('"cwd"', '"c\\u0077d"'))
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize("ascii_only", [True, False])
@pytest.mark.parametrize("word", ["", "yes", "\u4e2d\u6587", "n\u00e9e", "\U0001f600\U0001f600", "no\u00a0ok", "no\u3000ok", "no\u2028ok", "no\u202f!"])
def test_a_short_word_after_password_is_counted_by_its_own_characters(tmp_path, word, ascii_only):
    # Not by its bytes (raw_guard sets no language), nor with the quote and brackets that end the saved text.
    text = json.dumps(hook_input(tmp_path, {"content": f"password: {word}"}), ensure_ascii=ascii_only)
    result = raw_guard(tmp_path, text)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_a_password_after_a_line_break_that_is_not_escaped_is_seen(tmp_path):
    text = json.dumps(hook_input(tmp_path, {"content": "password:TEXT"})).replace("TEXT", "\nsample1234")
    assert "looks like it contains" in raw_guard(tmp_path, text).stderr


def test_the_guard_runs_without_a_json_parser(tmp_path):
    # Only the commands the scripts name are on the path: no jq, no python.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("cat", "awk", "grep"):
        os.symlink(shutil.which(name, path="/usr/bin:/bin"), bin_dir / name)
    env = {"PATH": str(bin_dir), "HOME": str(tmp_path), "SMARTMEMORY_SECRET_CHECK": "block"}
    for content, code in (("ok", 0), ('"password": "sample1234"', 2)):
        result = subprocess.run(
            ["/bin/sh", str(PLUGIN / "hooks" / "guard.sh")],
            input=json.dumps(hook_input(tmp_path, {"content": content})),
            capture_output=True,
            text=True,
            cwd=tmp_path,
            env=env,
        )
        assert result.returncode == code and "could not check" not in result.stderr


def test_a_large_save_is_checked_well_within_the_time_limit(tmp_path):
    limit = HOOKS["PreToolUse"][0]["hooks"][0]["timeout"]
    text = json.dumps(hook_input(tmp_path, {"content": 'A line, "quoted".\n' * 50_000 + "password: sample1234"}))
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "SMARTMEMORY_SECRET_CHECK": "block"}
    run = ["/bin/sh", str(PLUGIN / "hooks" / "guard.sh")]
    result = subprocess.run(run, input=text, capture_output=True, text=True, cwd=tmp_path, env=env, timeout=limit)
    assert result.returncode == 2 and "looks like it contains" in result.stderr
