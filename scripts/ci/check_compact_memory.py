#!/usr/bin/env python3
"""Check scripts/compact-memory.py and the two compaction hooks.

- precompact prints plain-text instructions (not JSON, under 10,000 chars) that
  name the hq files and say to keep ask, done and next step.
- restore prints a header and the whole company/state.md; a missing or
  unreadable file, empty file or bad stdin gives exit 0 and no crash; a huge file
  is capped with a note; non-UTF-8 bytes do not crash.
- restore adds one short line naming uncommitted record files (company/,
  decisions/, initiatives/, inbox/; capped list) and nothing when the hq is
  clean, not a git repo, git is missing, or the changes are outside those folders.
- The exact hook commands, run through `sh -c`, never exit 2, with and without
  the script present.
- The migration note's settings block (unreleased or folded into a versioned
  migration) has both hooks exactly once (the renderer's output is checked by
  check_render_hq.py).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "compact-memory.py"

CMD = {
    mode: 'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py" %s || python "${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py" %s || exit 1' % (mode, mode)
    for mode in ("precompact", "restore")
}

failures = []
total = 0


def check(label, ok, detail=""):
    global total
    total += 1
    if not ok:
        failures.append((label, detail))


def run(args, stdin=b"", env=None, cwd=None):
    return subprocess.run([sys.executable] + args, input=stdin, capture_output=True,
                          env=env, cwd=cwd, timeout=30)


def run_restore(proj, stdin=b"{}", use_env=True):
    env = dict(os.environ)
    env.pop("CLAUDE_PROJECT_DIR", None)
    if use_env:
        env["CLAUDE_PROJECT_DIR"] = proj
    return run([str(SCRIPT), "restore"], stdin, env, cwd=proj if not use_env else None)


def make_state(proj, data):
    d = Path(proj, "company")
    d.mkdir(parents=True, exist_ok=True)
    (d / "state.md").write_bytes(data)


def test_precompact():
    r = run([str(SCRIPT), "precompact"], json.dumps({"trigger": "auto", "custom_instructions": None}).encode())
    out = r.stdout.decode("utf-8")
    check("precompact exit 0", r.returncode == 0, str(r.returncode))
    check("precompact is plain text", not out.lstrip().startswith("{"), out[:80])
    check("precompact under 10,000 chars", 0 < len(out) < 10000, str(len(out)))
    for needle in ("current ask", "already done", "next step", "company/state.md",
                   "company/decision-queue.md", "decisions/", "inbox/", "initiatives/"):
        check("precompact mentions " + needle, needle in out, out[:200])
    r = run([str(SCRIPT), "precompact"], b"not json")
    check("precompact ignores bad stdin", r.returncode == 0 and r.stdout.strip() != b"")


def test_restore():
    with tempfile.TemporaryDirectory() as proj:
        marker = "MARKER-ünï-7f3a"
        make_state(proj, ("---\nschema: state/2\n---\n# State\n- %s\n" % marker).encode("utf-8"))
        r = run_restore(proj)
        out = r.stdout.decode("utf-8")
        check("restore exit 0", r.returncode == 0, str(r.returncode))
        check("restore has one-line header", out.split("\n", 1)[0].startswith("Re-read from disk after compaction"), out[:100])
        check("restore has the state text", marker in out and "schema: state/2" in out, out[:200])
        check("restore is not JSON-looking", not out.lstrip().startswith("{"))
        r = run_restore(proj, use_env=False, stdin=json.dumps({"cwd": proj}).encode())
        check("restore falls back to cwd", marker in r.stdout.decode("utf-8"))

        make_state(proj, b"")
        r = run_restore(proj)
        check("empty state: exit 0, no output", r.returncode == 0 and r.stdout == b"")

        make_state(proj, b"a" * 200000)
        r = run_restore(proj)
        out = r.stdout.decode("utf-8")
        check("huge state: exit 0", r.returncode == 0)
        check("huge state: capped", 30000 < len(out.encode("utf-8")) < 40000, str(len(out)))
        check("huge state: says truncated", "[truncated" in out)

        make_state(proj, b"ok line\n\xff\xfe\x80 bad bytes \xc3\n" + "é".encode("utf-8") * 20000)
        r = run_restore(proj)
        check("non-UTF-8: exit 0, output", r.returncode == 0 and b"ok line" in r.stdout, r.stderr.decode("utf-8", "replace")[:200])
        r.stdout.decode("utf-8")  # must be valid UTF-8

    with tempfile.TemporaryDirectory() as proj:
        r = run_restore(proj)
        check("missing state: exit 0, no output", r.returncode == 0 and r.stdout == b"" and r.stderr == b"")
        os.makedirs(os.path.join(proj, "company", "state.md"))
        r = run_restore(proj)
        check("state.md is a folder: exit 0, no output", r.returncode == 0 and r.stdout == b"")
    r = run_restore("/nonexistent-folder-for-test")
    check("missing project folder: exit 0", r.returncode == 0)
    r = run([str(SCRIPT), "restore"], b"\xff\xfe garbage")
    check("garbage stdin: exit 0", r.returncode == 0)
    for mode in ("", "unknown"):
        r = run([str(SCRIPT)] + ([mode] if mode else []))
        check("no or unknown mode: exit 0, no output", r.returncode == 0 and r.stdout == b"")


def git(proj, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com"] + list(args),
                          cwd=proj, capture_output=True, timeout=30)


def test_unsaved():
    if not shutil.which("git"):
        return
    marker = "Unsaved hq record changes"
    with tempfile.TemporaryDirectory() as proj:
        git(proj, "init", "-q")
        make_state(proj, b"# State\n")
        Path(proj, "README.md").write_text("x")
        git(proj, "add", "-A")
        git(proj, "commit", "-q", "-m", "init")
        out = run_restore(proj).stdout.decode("utf-8")
        check("clean hq: no unsaved text", marker not in out and "# State" in out, out[:200])

        make_state(proj, b"# State\nchanged\n")
        Path(proj, "README.md").write_text("changed outside record dirs")
        Path(proj, "notes").mkdir()
        Path(proj, "notes", "a.md").write_text("x")
        out = run_restore(proj).stdout.decode("utf-8")
        check("dirty hq: names the changed record", marker in out and "company/state.md" in out, out[-300:])
        check("dirty hq: chief of staff commits, department leaves them",
              "the chief of staff records and commits them" in out and "a department leaves them for the chief of staff" in out)
        check("dirty hq: no blanket commit instruction", "commit the hq" not in out)
        check("paths outside record dirs ignored", "README.md" not in out and "notes/" not in out, out[-300:])
        check("dirty hq: state still printed first", out.startswith("Re-read from disk"))
        note = out[out.index(marker):]
        check("unsaved note is short", len(note) < 300, str(len(note)))

        Path(proj, "inbox").mkdir()
        for i in range(13):
            Path(proj, "inbox", "n%02d.md" % i).write_text("x")
        out = run_restore(proj).stdout.decode("utf-8")
        check("untracked record files listed", "inbox/n00.md" in out)
        check("long list is capped with a count", "+4 more" in out and "inbox/n12.md" not in out, out[-300:])

        make_state(proj, b"")
        out = run_restore(proj).stdout.decode("utf-8")
        check("empty state still reports unsaved", out.startswith(marker), out[:100])

        git(proj, "add", "-A")
        git(proj, "commit", "-q", "-m", "save")
        out = run_restore(proj)
        check("after commit: silent", out.returncode == 0 and marker not in out.stdout.decode("utf-8"))

    with tempfile.TemporaryDirectory() as proj:
        make_state(proj, b"# State\n")
        r = run_restore(proj)
        out = r.stdout.decode("utf-8")
        check("non-git dir: no unsaved text", r.returncode == 0 and marker not in out and "# State" in out, out[:200])

    with tempfile.TemporaryDirectory() as proj:
        make_state(proj, b"# State\n")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=proj, PATH=os.path.dirname(sys.executable))
        r = run([str(SCRIPT), "restore"], b"{}", env)
        check("git missing: exit 0, no unsaved text", r.returncode == 0 and marker not in r.stdout.decode("utf-8"))


def test_commands():
    if not shutil.which("sh"):
        print("note: sh not on PATH, hook command test skipped")
        return
    for mode, cmd in CMD.items():
        with tempfile.TemporaryDirectory() as proj:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=proj)

            def go():
                return subprocess.run(["sh", "-c", cmd], input=b"{}", capture_output=True, env=env, timeout=30)

            r = go()
            check(mode + " command without the script never exits 2", r.returncode != 2, str(r.returncode))
            check(mode + " command without the script prints no instructions", b"company/state.md" not in r.stdout)
            hooks = Path(proj, ".claude", "hooks")
            hooks.mkdir(parents=True)
            shutil.copy(SCRIPT, hooks / "compact-memory.py")
            make_state(proj, b"# State\nMARKER-cmd\n")
            r = go()
            check(mode + " command with the script exits 0", r.returncode == 0, str(r.returncode))
            want = b"company/state.md" if mode == "precompact" else b"MARKER-cmd"
            check(mode + " command with the script prints its output", want in r.stdout, r.stdout[:100].decode("utf-8", "replace"))
            if mode == "restore":
                os.remove(Path(proj, "company", "state.md"))
                r = go()
                check("restore command, missing state: exit 0", r.returncode == 0 and r.stdout == b"")


def migration_notes():
    """(relative path, path) of every place the compaction hooks migration note lives."""
    found = []
    unreleased = ROOT / "migrations" / "unreleased" / "213-compact-memory-hooks.md"
    if unreleased.is_file():
        found.append((unreleased.relative_to(ROOT).as_posix(), unreleased))
    for path in sorted((ROOT / "migrations").glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        if re.search(r"```json\n[^`]*PreCompact", text):
            found.append((path.relative_to(ROOT).as_posix(), path))
    return found


def hooks_block(text, label):
    """Find the JSON object that has a PreCompact key in a Markdown file."""
    for m in re.finditer(r"```json\n(.*?)```", text, re.S):
        if "PreCompact" in m.group(1):
            try:
                return json.loads(m.group(1))
            except ValueError as e:
                check(label + ": hooks block parses as JSON", False, str(e))
    check(label + ": has a hooks block", False)
    return None


def test_settings_blocks():
    notes = migration_notes()
    check("migration note for the compaction hooks found in migrations/unreleased/ or a versioned migration", bool(notes))
    # the init-fleet skill calls the renderer, which writes the hooks (check_render_hq.py checks them)
    places = [(path, "migration note (%s)" % rel) for rel, path in notes]
    for path, label in places:
        if not path.exists():
            check(label + " exists", False, str(path))
            continue
        text = path.read_text(encoding="utf-8")
        obj = hooks_block(text, label)
        if obj is None:
            continue
        hooks = obj.get("hooks", {})
        pre = hooks.get("PreCompact", [])
        ss = hooks.get("SessionStart", [])
        check(label + ": PreCompact entry exactly once", len(pre) == 1)
        check(label + ": SessionStart entry exactly once", len(ss) == 1)
        if len(pre) == 1:
            check(label + ": PreCompact matcher", pre[0].get("matcher") == "auto|manual")
            cmds = [h.get("command") for h in pre[0].get("hooks", [])]
            check(label + ": PreCompact command", cmds == [CMD["precompact"]], str(cmds))
        if len(ss) == 1:
            check(label + ": SessionStart matcher", ss[0].get("matcher") == "compact")
            cmds = [h.get("command") for h in ss[0].get("hooks", [])]
            check(label + ": SessionStart command", cmds == [CMD["restore"]], str(cmds))
        for e in pre + ss:
            for h in e.get("hooks", []):
                check(label + ": hook type command with timeout", h.get("type") == "command" and isinstance(h.get("timeout"), int))
        for mode, cmd in CMD.items():
            check(label + ": %s command written exactly as JSON" % mode, text.count(json.dumps(cmd)) == 1)


def main():
    test_precompact()
    test_restore()
    test_unsaved()
    test_commands()
    test_settings_blocks()
    if failures:
        print("FAILED %d of %d checks" % (len(failures), total))
        for label, detail in failures:
            print("  - %s %s" % (label, detail))
        return 1
    print("ok: %d checks" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
