"""The write guard: which tool calls reach it (the hooks.json matcher) and what guard.sh then does.

Run: python -m pytest smartmemory/tests/test_guard.py  (standard library and pytest only; nothing is sent anywhere).
"""

import json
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
    commands = {name: {"broken": name} for name in ("cat", "tr", "sed", "grep")}
    return {**commands, "helper": {"script": alone / "guard.sh"}, "folder": {"cwd": str(folder / "gone")}}


BREAKAGES = ["cat", "tr", "sed", "grep", "helper", "folder"]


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
