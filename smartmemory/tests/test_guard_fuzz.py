"""Generated hook input: guard.sh, which reads JSON with awk, against Python's json with the same patterns.

It runs with every awk on this computer. Damaged input may be told apart in other ways than Python does (the guard
then warns or refuses, or reads what is there), but a password in it is never passed over in silence.
"""

import itertools
import json
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

COUNT, SEED = 60, 20261224
HOOKS = Path(__file__).resolve().parents[1] / "hooks"
AWKS = [name for name in ("awk", "mawk", "gawk", "busybox", "original-awk") if shutil.which(name)]
OWN = ["cwd", "transcript_path", "agent_transcript_path", "session_id", "tool_use_id"]
FOLDERS = ["plain", "a b", 'q"q', "b\\s", "caf\u00e9", "\U0001f600", "t\tt", "n\nn", "%s $HOME `id`", "u0041", "\\0101", "gone", "gone\ud83d"]
KEYS = ["sk-" + "a1B2" * 6, "ghp_" + "a1B2" * 9, "AKIA" + "ABCD" * 4, "-----BEGIN " + "PRIVATE KEY-----"]
GAPS = [" ", "", "\n", "\t", "\r\n", "\u00a0", "\u2028", "\u2003", "\u202f", "\u3000", ' "', " '", "\x00"]
SECRETS = KEYS + [w + ":" + g + "sample1234" for w in ("password", "Passwd", "passphrase") for g in GAPS]
PLAIN = ["CSV writer done", "He said \"no\"", "C:\\new\\table", "{", "}]", "[", ":", ",", "\n", "\t\b\f\r", "/", "caf\u00e9", "\U0001f600"]
PLAIN += ["\ud83d", "\ude00", "\ude00\ud83d", "\u2028", "\x00", "\x01", "\x7f", "\\", '"', "\\u0022", '"cwd": "/x"', "password", "a password: no", "\u4e2d\u6587", "\u2003", "no\u202f"]
SHORT = {"\n": "\\n", "\t": "\\t", "\r": "\\r", "\b": "\\b", "\f": "\\f", '"': '\\"', "\\": "\\\\", "/": "\\/"}
SAID = {"input": "this call, because", "off": "is off limits in this folder", "folder": "check whether this folder"}
SAID |= {"text": "check this text", "secret": "looks like it contains"}
ESCAPE = re.compile(r'\\(?:u[0-9a-fA-F]{4}|["\\/bfnrt])')
Number = type("Number", (str,), {})  # a number as it was written


def written(r, s, odd):
    """A JSON string. Each character is plain or one of its escapes."""
    out = ""
    for c in s:
        units = c.encode("utf-16-be", "surrogatepass").hex()
        number = "".join("\\u" + units[i : i + 4] for i in range(0, len(units), 4))
        must = c < " " or c in '"\\' or "\ud800" <= c <= "\udfff"
        ways = [SHORT.get(c, number), number, number.upper().replace("U", "u")]
        out += r.choice(ways) if r.random() < odd else ways[0] if must else c
    return '"' + out + '"'


def make(r, folder):
    """One hook input: usually whole, sometimes damaged."""
    odd, gap, secret = r.choice([0, 0, 0.1, 1]), r.choice(["", " ", "\n  ", "\r\n\t"]), r.random() < 0.4
    damaged = r.random() < 0.25

    def text():
        s = "".join(r.choice(PLAIN) for _ in range(r.choice([0, 1, 3, 6])))
        if secret and r.random() < 0.4:
            s += r.choice(["", " ", '"', "\n", "\u00e9", "x"]) + r.choice(SECRETS) + r.choice(["", " ", '"', "\n"])
        return s + r.choice(["ab \n"] * 30 + ["word, " * 5000])

    def value(depth):
        kind = r.random()
        if kind < 0.6 or depth > 6:
            return written(r, text(), odd)
        if kind < 0.7:
            return r.choice(["1", "-2.5e3", "12345678", "true", "null", "{}", "[" * 40 + "]" * 40])
        if kind < 0.85:
            return "[" + ("," + gap).join(value(depth + 1) for _ in range(r.randint(0, 3))) + gap + "]"
        return fields([(r.choice([*OWN, "k", "k", "password", text()]), value(depth + 1)) for _ in range(r.randint(0, 3))])

    def fields(items):
        return "{" + gap + ("," + gap).join(written(r, k, odd) + ":" + gap + v for k, v in items) + gap + "}"

    items = [("session_id", written(r, "0b1c", odd)), ("transcript_path", '"/t"' if damaged else written(r, text(), odd))]
    items += [("cwd", written(r, folder, odd)), ("tool_name", '"memory_save"')]
    items += [("tool_input", fields([("content", value(0)), (text(), value(0)), ("metadata", value(0))])), ("tool_use_id", '"t"')]
    if r.random() < 0.1:
        items.append(("cwd", r.choice(['"/no/such"', "null", '""'])))  # twice: the first one counts
    if r.random() < 0.05:
        items[2] = ("cwd", r.choice(['""', "null", "7", '["/x"]']))
    if r.random() < 0.3:
        r.shuffle(items)
    whole = fields(items)
    if not damaged:
        return whole + r.choice(["", "\n", "\r\n"])
    at = r.randrange(len(whole))
    cut = [whole[:at], whole[at:], whole[:at] + whole[at + 1 :], whole[:-1] + ",}", whole + "}", whole + whole, "[" + whole + "]"]
    return r.choice([*cut, whole[:at] + r.choice('"\\{}[]:,x\n\t\x01') + whole[at:], "", "\n", " ", "{}", "null", "\ufeff" + whole])


def judge(text, patterns):
    """What Python finds: whether the input is whole, the session's folder, and whether there is a secret."""
    try:
        pairs = json.loads(text, object_pairs_hook=lambda p: ("object", p), parse_int=Number, parse_float=Number)
    except ValueError:
        pairs = None
    if not isinstance(pairs, tuple):
        return False, None, any(p.search(ESCAPE.sub(lambda m: json.loads(f'"{m[0]}"'), text)) for p in patterns)

    def texts(v, before=""):  # each text by itself, a named one with its name
        if isinstance(v, tuple):
            return [before] + [t for k, w in v[1] for t in texts(w, f'"{k}": ')]
        if isinstance(v, list):
            return [before] + [t for w in v for t in texts(w)]
        return [before + ("" if isinstance(v, Number) or not isinstance(v, str) else '"') + str(v)]

    named = [v for k, v in pairs[1] if k == "cwd" and isinstance(v, str) and not isinstance(v, Number)]
    rest = [(k, "" if k in OWN and isinstance(v, str) else v) for k, v in pairs[1]]
    found = any(p.search(t) for t in texts(("object", rest)) for p in patterns)
    return True, (named or [None])[0] or None, found


def expected(text, folder, whole, secret, marked, check):
    if not text.strip("\n"):
        found = ["input", "folder"]
    elif marked and folder:
        return 2, ["off"]
    else:
        found = ["folder"] * (not folder) + (["text"] * (not whole) + ["secret"] * secret) * (check != "off")
    return (2, found[:1]) if check == "block" and found else (0, found)


def runs(awk, count, seed, base):
    """Each input with each setting, without and with a marker: what Python would decide and what guard.sh did."""
    r = random.Random(seed)
    (base / "bin").mkdir()
    (base / "bin" / "awk").symlink_to(shutil.which(awk))
    lines = [x for x in (HOOKS / "guard.sh").read_text().splitlines() if re.match("(KEY|PASSWORD)_RE=", x)]
    script = "\n".join([*lines, 'printf "%s\\n%s" "$KEY_RE" "$PASSWORD_RE"'])
    shown = subprocess.run(["/bin/sh", "-c", script], capture_output=True, text=True).stdout.split("\n")
    key, password = (x.replace("[:space:]", r"\s\x00-\x20\x7f") for x in shown)
    patterns = [re.compile(key), re.compile(password, re.I)]
    assert not re.search(r"\[:\w+:", key + password) and all(any(p.search(s) for p in patterns) for s in SECRETS)
    for i in range(count):
        folder = base / f"s{i}" / r.choice(FOLDERS)
        text, there = make(r, str(folder)), not folder.name.startswith("gone")
        whole, named, secret = judge(text, patterns)
        real = there and named == str(folder)
        if there:
            folder.mkdir(parents=True)
        env = {"PATH": f"{base / 'bin'}:/usr/bin:/bin", "LC_ALL": r.choice(["C", "C.UTF-8", "en_US.UTF-8"])}
        for marked, check in itertools.product((False, True), ("block", "warn", "off")):
            if marked and there:
                (folder / ".smartmemory-off").touch()
            env["SMARTMEMORY_SECRET_CHECK"] = check
            call = ["/bin/sh", str(HOOKS / "guard.sh")]
            run = subprocess.run(call, input=text.encode(), capture_output=True, cwd=base, env=env)
            said = (run.stdout + run.stderr).decode()
            got = run.returncode, [k for k, v in SAID.items() if v in said]
            want = expected(text, real, whole, secret, marked, check)
            same = got == want if whole else bool(got[1]) or not secret or check == "off"
            yield same, whole, secret, real, check, marked, want, got, env["LC_ALL"], text
        shutil.rmtree(base / f"s{i}", ignore_errors=True)


@pytest.mark.parametrize("awk", AWKS)
def test_the_guard_decides_what_python_would(awk):
    with tempfile.TemporaryDirectory(dir="/tmp") as base:  # always as long, so the seed gives the same input everywhere
        assert [ascii(row) for row in runs(awk, COUNT, SEED, Path(base)) if not row[0]][:1] == []
