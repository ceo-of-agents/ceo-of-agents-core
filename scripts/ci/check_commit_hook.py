#!/usr/bin/env python3
"""Check scripts/commit-stream-check.py, the hook that runs after a commit.

On real temporary git hqs, with real commits and the hook copied to
.claude/hooks/, run through the exact shell command of the settings entry:

- a commit that leaves a stream's outcome unrecorded gives one JSON object naming
  it; a recorded one, a failed, no-op or dry-run commit and a second run are
  silent;
- only commits made here are judged, by their net result: amend, several commits,
  merge, pull and pull --rebase, a commit in another repository, a commit the
  hook did not see;
- departments and sub-agents are silent; a command with no git commit starts no
  subprocess;
- every failure exits 0 with nothing on stdout or stderr;
- the plugin is found by project, then user scope, then version as numbers;
- the migration note has the settings entries the renderer writes, applying
  them keeps every other key and hook and is a no-op the second time, and its
  "New:" fragments are in the templates.

The developer's own plugins are never read: HOME and CLAUDE_CONFIG_DIR point to
a temporary folder whose installed_plugins.json names this repository.
"""
import copy
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "commit-stream-check.py"
WRITER = ROOT / "scripts" / "streams.py"
CMD = ('python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py" || '
       'python "${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py" || exit 0')
MARKER = "ceo-of-agents-stream-check"
CARD = "company/threads/a.md"
STALE = "streams/beta-launch/stream.md: line_as_of 2026-03-04 is older than company/threads/%s.md"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fx = load("check_streams_fixtures", Path(__file__).resolve().parent / "check_streams.py")

failures = []
total = 0
BASE_ENV = {}


def check(label, ok, detail=""):
    global total
    total += 1
    if not ok:
        failures.append((label, detail))


def card(day="2026-03-04", tag="streams: [beta-launch]\n", more=""):
    return fx.topic("Offers", day, tag) + more


GAP = card("2026-03-06")


class Hq:
    """A temporary git hq with the hook installed; its first commits are old."""

    def __init__(self, tmp, files=None, name="hq"):
        self.root = Path(tmp) / name
        self.root.mkdir()
        self.git("init", "-q")
        fx.write(self.root, dict(fx.hq(**{"org.yaml": "org: ACME\n", CARD: card()}), **(files or {})))
        hooks = self.root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(SCRIPT, hooks / SCRIPT.name)
        self.commit(old=True)

    def git(self, *args, cwd=None, old=False, fine=True):
        env = dict(BASE_ENV)
        if old:
            stamp = "%d +0000" % (time.time() - 3600)
            env.update(GIT_COMMITTER_DATE=stamp, GIT_AUTHOR_DATE=stamp)
        result = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main",
             "-c", "commit.gpgsign=false", *args], cwd=str(cwd or self.root), env=env, capture_output=True, timeout=30)
        if fine and result.returncode:
            raise RuntimeError("git %s: %s" % (args, result.stderr.decode("utf-8", "replace")))
        return result.returncode

    def commit(self, files=None, old=False, args=()):
        fx.write(self.root, files or {})
        self.git("add", "-A", old=old)
        self.git("commit", "-q", "--allow-empty", "-m", "x", *args, old=old)

    def prime(self):
        """Give the hq a marker at the present HEAD."""
        self.commit({"notes.md": "%f\n" % time.time()})
        self.fire()

    def marker(self):
        return self.root / ".git" / MARKER

    def fire(self, command='git commit -m "x"', event="PostToolUse", env=None, raw=None, direct=False, **extra):
        """(exit code, stdout, stderr) of the hook for one Bash call."""
        payload = {"hook_event_name": event, "tool_name": "Bash", "cwd": str(self.root),
                   "tool_input": {"command": command}, "duration_ms": 200}
        payload.update(extra)
        env = dict(BASE_ENV, CLAUDE_PROJECT_DIR=str(self.root), **(env or {}))
        if direct or not shutil.which("sh"):
            argv = [sys.executable, str(self.root / ".claude" / "hooks" / SCRIPT.name)]
        else:
            argv = [shutil.which("sh"), "-c", CMD]
        result = subprocess.run(argv, input=json.dumps(payload).encode() if raw is None else raw,
                                capture_output=True, env=env, cwd=str(self.root), timeout=40)
        return result.returncode, result.stdout.decode("utf-8", "replace"), result.stderr.decode("utf-8", "replace")

    def silent(self, label, **options):
        code, out, err = self.fire(**options)
        check(label + ": silent", code == 0 and out == "" and err == "", "exit %s out %r err %r" % (code, out, err))

    def warns(self, label, *fragments, absent=(), event="PostToolUse", **options):
        code, out, err = self.fire(event=event, **options)
        try:
            data = json.loads(out)["hookSpecificOutput"]
            text = data["additionalContext"]
        except (ValueError, KeyError, TypeError):
            data, text = {}, ""
        ok = (code == 0 and err == "" and out.isascii() and data.get("hookEventName") == event
              and all(f in text for f in fragments) and not any(a in text for a in absent))
        check(label + ": warns", ok, "exit %s out %r err %r" % (code, out, err))
        return text


def scenario(function):
    def run():
        with tempfile.TemporaryDirectory() as tmp:
            try:
                function(tmp)
            except Exception as e:  # a broken setup is a failure, not a crash of the run
                check(function.__name__ + " ran", False, "%s: %s" % (type(e).__name__, e))
    return run


@scenario
def test_issue_case(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP})
    text = hq.warns("1 linked card committed with no event", STALE % "a", "Stream check after your hq commit",
                    "streams.py note", "--line-unchanged")
    check("1 the message is short", len(text) < 900, str(len(text)))
    hq = Hq(tmp, name="noted")
    fx.write(hq.root, {CARD: GAP})
    result = subprocess.run([sys.executable, str(WRITER), "note", "beta-launch", "--kind", "done", "--text",
                             "The offers are compared.", "--line-unchanged", "--hq", str(hq.root), "--today",
                             "2026-03-06"], capture_output=True, env=BASE_ENV, timeout=30)
    check("2 streams.py note ran", result.returncode == 0, result.stdout.decode("utf-8", "replace"))
    hq.commit()
    hq.silent("2 the event recorded in the same commit")
    check("2 the marker is written", hq.marker().is_file())


@scenario
def test_cards(tmp):
    untagged = card(tag="")
    hq = Hq(tmp, {"company/threads/old.md": untagged})
    hq.commit({"notes.md": "x\n"})
    hq.silent("3 untouched old card with no streams field")
    hq.commit({"company/threads/new.md": untagged})
    hq.warns("3 new card with no streams field", "company/threads/new.md", absent=("old.md",))
    hq.commit({"company/threads/old.md": untagged + "More.\n"})
    hq.warns("3 changed card with no streams field", "company/threads/old.md")
    hq.commit({"company/threads/quiet.md": card(tag="streams: none\n")})
    hq.silent("3 streams: none")


@scenario
def test_no_new_head(tmp):
    for primed in (False, True):
        hq = Hq(tmp, name="primed" if primed else "first")
        hq.commit({CARD: GAP}, old=True)
        if primed:
            hq.fire()
        label = "4 %s " % ("with a marker," if primed else "first run,")
        check(label + "a commit with nothing fails", hq.git("commit", "-m", "x", fine=False) != 0)
        hq.silent(label + "failed commit", event="PostToolUseFailure", duration_ms=10)
        hq.git("commit", "-m", "x", fine=False)
        hq.silent(label + "no-op commit", command="git commit -m x || true", duration_ms=10)
        fx.write(hq.root, {"notes.md": "y\n"})
        hq.git("add", "-A")
        hq.git("commit", "--dry-run", fine=False)
        hq.silent(label + "dry run", command="git commit --dry-run", duration_ms=10)
    hq = Hq(tmp, name="twice")
    hq.commit({CARD: GAP})
    hq.warns("4 the first run", STALE % "a")
    hq.silent("4 second run on the same HEAD")
    hq = Hq(tmp, name="nodur")
    hq.commit({CARD: GAP})
    hq.warns("4 no duration_ms", STALE % "a", duration_ms=None)


@scenario
def test_several_commits(tmp):
    event = "- 2026-03-06 done: The offers are compared."
    recorded = {"streams/beta-launch/events.md": fx.diary(event, fx.OLD_EVENT),
                "streams/beta-launch/stream.md": fx.page(line_as_of="2026-03-06", updated="2026-03-06")}
    hq = Hq(tmp)
    hq.prime()
    hq.commit({CARD: GAP})
    hq.commit(recorded)
    hq.silent("5 card, then event, in one command")
    hq = Hq(tmp, name="gap")
    hq.prime()
    hq.commit({CARD: GAP})
    hq.commit({"notes.md": "z\n"})
    hq.warns("5 the first of two commits has the gap", STALE % "a")
    hq = Hq(tmp, name="missed")
    hq.prime()
    hq.commit({CARD: GAP}, old=True)
    hq.commit({"notes.md": "z\n"})
    hq.warns("5 a commit made while the hook did not run", STALE % "a")


@scenario
def test_amend(tmp):
    hq = Hq(tmp)
    hq.prime()
    hq.commit({CARD: GAP})
    hq.warns("6 before the amend", STALE % "a")
    hq.commit({CARD: GAP + "More.\n"}, args=("--amend",))
    hq.warns("6 amend without the event", STALE % "a")
    hq.commit({"streams/beta-launch/events.md": fx.diary("- 2026-03-06 done: The offers are compared.", fx.OLD_EVENT),
               "streams/beta-launch/stream.md": fx.page(line_as_of="2026-03-06", updated="2026-03-06")},
              args=("--amend",))
    hq.silent("6 the event added by amend")


@scenario
def test_first_and_merge(tmp):
    root = Path(tmp) / "fresh"
    root.mkdir()
    hq = Hq.__new__(Hq)
    hq.root = root
    hq.git("init", "-q")
    fx.write(root, fx.hq(**{"org.yaml": "org: ACME\n", CARD: GAP}))
    (root / ".claude" / "hooks").mkdir(parents=True)
    shutil.copy(SCRIPT, root / ".claude" / "hooks" / SCRIPT.name)
    hq.commit()
    hq.silent("7 first commit of a repository")

    hq = Hq(tmp)
    hq.prime()
    hq.git("checkout", "-q", "-b", "other")
    hq.commit({CARD: GAP})
    hq.git("checkout", "-q", "main")
    hq.commit({"notes.md": "main\n"})
    hq.fire()
    hq.git("merge", "-q", "--no-ff", "--no-edit", "other")
    hq.silent("7 merge commit", command="git merge other # no commit of mine")

    for rebase in (False, True):
        name = "rebase" if rebase else "ff"
        hq = Hq(tmp, name=name)
        hq.prime()
        clone = Path(tmp) / (name + "-clone")
        hq.git("clone", "-q", str(hq.root), str(clone), cwd=tmp)
        fx.write(clone, {CARD: GAP})
        hq.git("commit", "-q", "-am", "theirs", cwd=clone)
        if rebase:
            hq.commit({"company/threads/b.md": GAP})
            hq.git("pull", "-q", "--rebase", str(clone), "main")
            hq.warns("7 pull --rebase reports the local card only", STALE % "b", absent=("threads/a.md",),
                     command="git commit -m x && git pull --rebase")
        else:
            hq.git("pull", "-q", "--ff-only", str(clone), "main")
            hq.silent("7 fast-forward pull", command="git pull # then commit")
            hq.commit({"company/threads/b.md": GAP})
            hq.warns("7 a local commit after a pull", STALE % "b", absent=("threads/a.md",))


@scenario
def test_other_repo(tmp):
    hq = Hq(tmp)
    other = Path(tmp) / "product"
    other.mkdir()
    hq.git("init", "-q", cwd=other)
    hq.git("commit", "-q", "--allow-empty", "-m", "x", cwd=other)
    hq.silent("8 git -C another repository", command='git -C "%s" commit -m x' % other)
    hq.silent("8 cd to another repository", command='cd "%s" && git commit -m x' % other)


@scenario
def test_departments(tmp):
    hq = Hq(tmp)
    hq.prime()
    before = hq.marker().read_text()
    hq.commit({CARD: GAP}, old=True)
    hq.silent("9 sub-agent", agent_id="a1")
    hq.silent("9 department session", agent_type="engineering")
    check("9 the marker did not move", hq.marker().read_text() == before)
    hq.commit({"notes.md": "cos\n"})
    hq.warns("9 the chief of staff's next commit catches up", STALE % "a")


@scenario
def test_no_commit_command(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP})
    if os.name != "posix":
        return
    fake = Path(tmp) / "fake"
    fake.mkdir()
    called = Path(tmp) / "called"
    (fake / "git").write_text('#!/bin/sh\necho x >> "%s"\nexit 1\n' % called)
    (fake / "git").chmod(0o755)
    env = {"PATH": str(fake) + os.pathsep + BASE_ENV["PATH"]}
    for command in ("ls -la", "git status", "echo commit", "git log --grep=committed", "digit commit", None, 7):
        hq.silent("10 command %r" % (command,), command=command, env=env)
    hq.silent("10 no tool_input", tool_input=None, env=env)
    check("10 no subprocess started", not called.exists())
    check("10 no marker", not hq.marker().exists())
    hq.silent("10 a commit command does reach git", env=env)
    check("10 the fake git is the one found", called.exists())


@scenario
def test_failure_event(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP})
    hq.warns("11 git commit && false", STALE % "a", command="git commit -m x && false", event="PostToolUseFailure")
    hq = Hq(tmp, name="other-event")
    hq.commit({CARD: GAP})
    hq.silent("11 another event", event="PreToolUse")


def fake_plugin(folder, body):
    script = Path(folder) / "scripts" / "check-streams.py"
    script.parent.mkdir(parents=True)
    script.write_text(body, encoding="utf-8")
    return str(folder)


@scenario
def test_robustness(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP})

    def again(label, **options):
        """Silent although the last commit has a gap and no marker hides it."""
        if hq.marker().is_file():
            hq.marker().unlink()
        hq.silent("12 " + label, **options)

    again("garbage stdin", raw=b"\xff\xfe not json")
    again("empty stdin", raw=b"")
    again("stdin is a list", raw=b"[1]")
    shutil.move(str(hq.root / "streams"), str(Path(tmp) / "streams"))
    again("no streams/")
    shutil.move(str(Path(tmp) / "streams"), str(hq.root / "streams"))
    shutil.move(str(hq.root / ".git"), str(Path(tmp) / "git"))
    again("not a git repository", env={"GIT_CEILING_DIRECTORIES": tmp})
    shutil.move(str(Path(tmp) / "git"), str(hq.root / ".git"))
    empty = Path(tmp) / "empty"
    empty.mkdir()
    again("git missing from PATH", direct=True, env={"PATH": str(empty)})

    def config(label, content):
        folder = Path(tmp) / label
        (folder / "plugins").mkdir(parents=True)
        if content is not None:
            (folder / "plugins" / "installed_plugins.json").write_text(content, encoding="utf-8")
        again(label, env={"CLAUDE_CONFIG_DIR": str(folder), "HOME": str(folder)})

    config("no installed_plugins.json", None)
    config("malformed installed_plugins.json", "{not json")
    config("wrong types", '{"plugins": {"ceo-of-agents@x": [1, {"installPath": 3}], "ceo-of-agents@y": 4}}')
    config("plugins is a list", '{"plugins": []}')
    config("installPath gone", json.dumps({"plugins": {"ceo-of-agents@ceo-of-agents": [
        {"installPath": str(Path(tmp) / "gone"), "version": "1.0.0"}]}}))

    finding = "print('warning: from the fake check')\n"
    for label, body in (("a check that raises", finding + "raise ValueError('boom')\n"),
                        ("a check that exits 2", finding + "raise SystemExit(2)\n")):
        again(label, env={"CLAUDE_PLUGIN_ROOT": fake_plugin(Path(tmp) / label, body)})
    slow = fake_plugin(Path(tmp) / "slow", "import time\n" + finding + "time.sleep(20)\n")
    wrapper = ("import importlib.util, sys\n"
               "s = importlib.util.spec_from_file_location('h', sys.argv[1])\n"
               "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
               "m.CHECK_TIMEOUT = 1\nsys.exit(m.main())\n")
    if hq.marker().is_file():
        hq.marker().unlink()
    env = dict(BASE_ENV, CLAUDE_PROJECT_DIR=str(hq.root), CLAUDE_PLUGIN_ROOT=slow)
    payload = {"hook_event_name": "PostToolUse", "tool_input": {"command": "git commit"}}
    started = time.time()
    result = subprocess.run([sys.executable, "-c", wrapper, str(SCRIPT)], input=json.dumps(payload).encode(),
                            capture_output=True, env=env, timeout=30)
    check("12 a check past the timeout: silent", result.returncode == 0 and not result.stdout and not result.stderr
          and time.time() - started < 15, repr((result.returncode, result.stdout, result.stderr)))
    check("12 the marker is written although the check failed", hq.marker().is_file())


@scenario
def test_bad_markers(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP}, old=True)
    for label, content in (("corrupted", b"\xff--output=x\n"), ("vanished commit", b"0" * 40 + b"\n")):
        hq.marker().write_bytes(content)
        hq.silent("12 %s marker, old commit" % label)
        check("12 %s marker is replaced" % label, hq.marker().read_bytes() != content)
    hq.commit({CARD: GAP + "More.\n"})
    hq.marker().write_bytes(b"garbage\n")
    hq.warns("12 corrupted marker, new commit", STALE % "a")
    hq.marker().unlink()
    hq.marker().mkdir()  # a place that cannot be read or written as a file
    hq.commit({"company/threads/a.md": GAP + "Again.\n"})
    hq.warns("12 marker cannot be written: the check still runs, with no noise", STALE % "a")
    check("12 no temporary file is left", list((hq.root / ".git").glob(MARKER + "?*")) == [])
    (hq.root / ".claude" / "hooks" / SCRIPT.name).unlink()
    if shutil.which("sh"):
        code, out, _ = hq.fire()
        check("12 the hook script is missing: the command exits 0", code == 0 and out == "", str(code))


@scenario
def test_plugin_lookup(tmp):
    hook = load("commit_stream_check", SCRIPT)
    root = Path(tmp) / "hq"
    root.mkdir()

    def entry(name, version, scope="project", project="/elsewhere"):
        return {"scope": scope, "projectPath": project, "version": version,
                "installPath": fake_plugin(Path(tmp) / name, "")}

    other = entry("other", "9.0.0")
    old, new = entry("user-old", "0.9.0", "user", None), entry("user-new", "0.53.0", "user", None)
    mine = entry("mine", "0.1.0", project=str(root))
    low, high = entry("low", "0.9.0"), entry("high", "0.53.0")

    def found(*entries, folder="config", env=()):
        plugins = Path(tmp) / folder / "plugins"
        plugins.mkdir(parents=True, exist_ok=True)
        (plugins / "installed_plugins.json").write_text(json.dumps(
            {"version": 2, "plugins": {"ceo-of-agents@ceo-of-agents": list(entries),
                                       "another@market": [other]}}), encoding="utf-8")
        kept = dict(os.environ)
        os.environ.clear()
        os.environ.update(BASE_ENV, CLAUDE_CONFIG_DIR=str(Path(tmp) / "config"), **dict(env))
        try:
            script = hook.check_script(str(root))
        finally:
            os.environ.clear()
            os.environ.update(kept)
        return Path(script).parents[1].name if script else None

    for label, got, want in (
            ("this project first", found(other, new, mine), "mine"),
            ("then the user scope", found(other, old, new), "user-new"),
            ("versions compare as numbers", found(high, low), "high"),
            ("a missing script is passed over", found(dict(new, installPath="/gone"), old), "user-old"),
            ("wrong types", found(None, 5, {"installPath": None}, dict(low, version=3, projectPath=[])), "low")):
        check("13 " + label, got == want, repr(got))
    cache = Path(tmp) / "cache"
    cache.mkdir()
    (cache / "installed_plugins.json").write_text(json.dumps(
        {"plugins": {"ceo-of-agents@ceo-of-agents": [old]}}), encoding="utf-8")
    got = found(new, env={"CLAUDE_CODE_PLUGIN_CACHE_DIR": str(cache)}.items())
    check("13 the plugin cache folder first", got == "user-old", repr(got))
    got = found(new, env={"CLAUDE_PLUGIN_ROOT": high["installPath"]}.items())
    check("13 CLAUDE_PLUGIN_ROOT before the file", got == "high", repr(got))


@scenario
def test_working_tree_and_old_warnings(tmp):
    hq = Hq(tmp)
    hq.commit({CARD: GAP})
    fx.write(hq.root, {CARD: card("2026-03-04", "streams: none\n"), "company/threads/loose.md": card(tag="")})
    hq.warns("14 uncommitted fixes and new files", STALE % "a", absent=("loose.md",))
    hq = Hq(tmp, name="clean")
    hq.commit({"notes.md": "x\n"})
    fx.write(hq.root, {CARD: GAP})
    hq.silent("14 an uncommitted gap")

    hq = Hq(tmp, {CARD: GAP, "company/threads/untagged.md": card(tag=""),
                  "company/threads/bad.md": card(tag="streams: [nope]\n"),
                  "decisions/0001-x.md": fx.record("nope")}, name="old")
    hq.commit({"notes.md": "x\n"})
    hq.silent("15 old warnings elsewhere")
    hq.commit({"company/threads/b.md": GAP})
    hq.warns("15 only the new one", STALE % "b", absent=("threads/a.md", "untagged.md", "bad.md", "0001", "more"))
    hq.commit({"company/threads/t%d.md" % n: card(tag="streams: [nope%d]\n" % n) for n in range(7)})
    text = hq.warns("15 many findings are cut", "+2 more")
    check("15 five findings listed", text.count("\n- ") == 5, text)


def migration_notes():
    """(path, the note's text) of the unreleased note or, once folded, of its section in a versioned migration."""
    unreleased = ROOT / "migrations" / "unreleased" / "264-stream-check-after-commit.md"
    if unreleased.is_file():
        return [(unreleased, unreleased.read_text(encoding="utf-8"))]
    found = []
    for path in sorted((ROOT / "migrations").glob("*-to-*.md"),
                       key=lambda p: [int(n) for n in p.stem.split("-to-")[-1].split(".")]):
        sections = re.split(r"^(?=## )", path.read_text(encoding="utf-8"), flags=re.M)
        found += [(path, part) for part in sections if '"PostToolUseFailure"' in part and SCRIPT.name in part]
    return found


def templates_are_of(path):
    """True while the templates must still hold the note's text: not released yet, or released just now."""
    if path.parent.name == "unreleased":
        return True
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    return path.stem.endswith("-to-" + version) and not list((ROOT / "migrations" / "unreleased").glob("*.md"))


@scenario
def test_migration_note(tmp):
    renderer = load("render_hq", ROOT / "scripts" / "render-hq.py")
    notes = migration_notes()
    check("16 the migration note is found", bool(notes), str([str(p) for p, _ in notes]))
    if not notes:
        return
    path, text = notes[-1]
    block = json.loads(re.search(r"^```json\n(.*?)^```", text, re.M | re.S).group(1))["hooks"]
    want = {event: [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": CMD, "timeout": 30}]}]
            for event in ("PostToolUse", "PostToolUseFailure")}
    check("16 the block holds the two entries", block == want, json.dumps(block))
    written = {}
    renderer.add_hooks(written)
    check("16 the renderer writes the same entries",
          all(written["hooks"].get(event) == entries for event, entries in want.items()), json.dumps(written))

    def custom(command, **extra):
        return dict({"hooks": [{"type": "command", "command": command}]}, **extra)

    before = {"permissions": {"allow": ["Bash(ls)"]}, "myKey": 1, "hooks": {
        "PostToolUse": [custom("echo post", matcher="Edit")], "Stop": [custom("echo stop")]}}
    for event, matcher, mode in renderer.COMPACT_HOOKS:
        before["hooks"][event] = [{"matcher": matcher, "hooks": [
            {"type": "command", "command": renderer.compact_command(mode), "timeout": 10}]}]
    expected = copy.deepcopy(before)
    for event, entries in block.items():
        expected["hooks"].setdefault(event, []).extend(entries)
    merged = copy.deepcopy(before)
    renderer.add_hooks(merged)
    check("16 everything kept, one entry added per event", merged == expected, json.dumps(merged))
    first = json.dumps(merged, indent=2)
    renderer.add_hooks(merged)
    check("16 a second application gives the same bytes", json.dumps(merged, indent=2) == first)

    fragments = re.findall(r"^New:\n\n```text\n(.*?)\n```", text, re.M | re.S)
    if templates_are_of(path):
        check("16 the note quotes its four new fragments", len(fragments) == 4, str(len(fragments)))
        templates = [(ROOT / "templates" / "instance" / name).read_text(encoding="utf-8")
                     for name in ("CLAUDE.md", "operating-model.md")]
        for fragment in fragments:
            check("16 a new fragment is in the templates", any(fragment in t for t in templates), fragment[:80])


def main():
    if not shutil.which("git"):
        print("note: git not on PATH, commit hook checks skipped")
        return 0
    with tempfile.TemporaryDirectory() as home:
        plugins = Path(home, ".claude", "plugins")
        plugins.mkdir(parents=True)
        (plugins / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
            "ceo-of-agents@ceo-of-agents": [{"scope": "user", "installPath": str(ROOT), "version": "1.0.0"}]}}),
            encoding="utf-8")
        BASE_ENV.update({k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE_"))})
        BASE_ENV.update(HOME=home, USERPROFILE=home, CLAUDE_CONFIG_DIR=str(Path(home, ".claude")))
        for test in (test_issue_case, test_cards, test_no_new_head, test_several_commits, test_amend,
                     test_first_and_merge, test_other_repo, test_departments, test_no_commit_command,
                     test_failure_event, test_robustness, test_bad_markers, test_plugin_lookup,
                     test_working_tree_and_old_warnings, test_migration_note):
            test()
    if failures:
        print("FAILED %d of %d checks" % (len(failures), total))
        for label, detail in failures:
            print("  - %s %s" % (label, detail))
        return 1
    print("ok: %d checks" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
