#!/usr/bin/env python3
"""PostToolUse and PostToolUseFailure hook on Bash, copied into an hq as
.claude/hooks/commit-stream-check.py: after a commit in the hq, tell the chief of
staff when a stream's outcome was not recorded.

The check itself is the plugin's `check-streams.py --commit <base> <tip>`; this
file only finds which commits were just made here:

- it acts on a command that mentions git and commit, in the chief of staff's
  session (no agent_id, no agent_type), in an hq (org.yaml and streams/);
- a marker in the git folder holds the last checked HEAD, so a failed or no-op
  commit is silent and a commit made while the hook did not run is caught later;
- only commits the HEAD reflog shows as made here count (commit, cherry-pick,
  revert, am, rebase steps), never pulled or merged work of others. Several
  commits are judged by their net result.

It never blocks: it exits 0 whatever happens, and on any failure prints nothing.
It is registered on PostToolUseFailure too, because `git commit && git push` with
a failing push raises only that event.

Python 3.9+, standard library only, no import from the plugin.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

EVENTS = ("PostToolUse", "PostToolUseFailure")
GIT_TIMEOUT = 3  # seconds
CHECK_TIMEOUT = 6  # seconds; the entry has 30, over the worst case here (about 21): the script ends by itself
DEPTH = "300"  # commits and reflog entries read
MARKER = "ceo-of-agents-stream-check"
PLUGIN = "ceo-of-agents@"
CHECK = os.path.join("scripts", "check-streams.py")
# Reflog subjects of commits made here.
LOCAL_RE = re.compile(r"^(?:commit|cherry-pick|revert|am)\b"
                      r"|^(?:rebase|pull)\b.*?\((?:pick|reword|edit|squash|fixup|continue)\):")
SHOWN = 5
FINDING_MAX = 300
HEADER = "Stream check after your hq commit (a warning; the commit stands):"
FOOTER = ("In your next commit: note the outcome with `streams.py note` (`streams` skill), or "
          "`streams.py line <slug> --line-unchanged` when nothing changed for the stream's question; "
          "give a topic card its `streams` field (`streams: [<slug>]` or `streams: none`).")


def git(root, *args):
    """Standard output of a git command in root, stripped; None when git says no."""
    result = subprocess.run(["git", "-C", root, *args], capture_output=True, stdin=subprocess.DEVNULL,
                            timeout=GIT_TIMEOUT)
    return result.stdout.decode("utf-8", errors="replace").strip() if result.returncode == 0 else None


def read_marker(root, path):
    """The sha of the marker when it still names a commit, else None."""
    try:
        with open(path, encoding="ascii") as f:
            sha = f.read(100).strip()
    except (OSError, UnicodeError):
        return None
    if not re.fullmatch(r"[0-9a-f]{40,64}", sha) or git(root, "cat-file", "-e", sha + "^{commit}") is None:
        return None
    return sha


def write_marker(path, sha):
    temp = None
    try:
        handle, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=MARKER)
        with os.fdopen(handle, "w", encoding="ascii") as f:
            f.write(sha + "\n")
        os.replace(temp, path)
    except OSError:
        try:
            if temp:
                os.remove(temp)
        except OSError:
            pass


def local_commits(root, since):
    """The shas the HEAD reflog shows as made here, at or after since (None: any time)."""
    log = git(root, "log", "-g", "-n", DEPTH, "--no-show-signature", "--format=%H%x09%gd%x09%gs",
              "--date=unix", "HEAD")
    out = set()
    for line in (log or "").splitlines():
        sha, when, action = (line.split("\t", 2) + ["", ""])[:3]
        stamp = re.search(r"\{(\d+)", when)
        if LOCAL_RE.match(action) and (since is None or (stamp and int(stamp.group(1)) >= since)):
            out.add(sha)
    return out


def commit_range(root, marker, since):
    """(base, tip) of the newest run of commits made here, or None."""
    args = ["rev-list", "--first-parent", "--parents", "-n", DEPTH, "HEAD"]
    chain = [line.split() for line in (git(root, *args, *(["^" + marker] if marker else [])) or "").splitlines()]
    local = local_commits(root, None if marker else since)
    while chain and len(chain[0]) > 2:  # leading merge commits
        chain.pop(0)
    run = []
    for entry in chain:
        if len(entry) > 2 or entry[0] not in local:
            break
        run.append(entry)
    if not run:
        return None
    tip, oldest = run[0][0], run[-1]
    base = oldest[1] if len(oldest) == 2 else oldest[0]  # the first commit imports the hq
    return (base, tip) if base != tip else None


def as_dict(value):
    return value if isinstance(value, dict) else {}


def real(path):
    return os.path.normcase(os.path.realpath(path))


def installed_entries(path):
    """The entries of this plugin in an installed_plugins.json."""
    try:
        with open(path, encoding="utf-8") as f:
            plugins = as_dict(as_dict(json.load(f)).get("plugins"))
    except (OSError, ValueError, RecursionError):
        return []
    return [entry for key, entries in plugins.items() if key.startswith(PLUGIN) and isinstance(entries, list)
            for entry in entries if isinstance(entry, dict) and isinstance(entry.get("installPath"), str)]


def preference(entry, root):
    """The sort key of an entry, best last: this hq's, then user scope, then the version."""
    project = entry.get("projectPath")
    if isinstance(project, str) and real(project) == real(root):
        group = 2
    else:
        group = 1 if entry.get("scope") == "user" else 0
    version = entry.get("version")
    numbers = re.findall(r"\d{1,9}", version) if isinstance(version, str) else []
    return group, tuple(int(n) for n in numbers)


def check_script(root):
    """The path of the plugin's check-streams.py, or None."""
    env = os.environ.get
    given = env("CLAUDE_PLUGIN_ROOT")
    if given and os.path.isfile(os.path.join(given, CHECK)):
        return os.path.join(given, CHECK)
    config = env("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    for folder in filter(None, (env("CLAUDE_CODE_PLUGIN_CACHE_DIR"), os.path.join(config, "plugins"))):
        entries = installed_entries(os.path.join(folder, "installed_plugins.json"))
        for entry in sorted(entries, key=lambda e: preference(e, root), reverse=True):
            script = os.path.join(entry["installPath"], CHECK)
            if os.path.isfile(script):
                return script
    return None


def message(lines):
    """The text for the model from the lines of the check, or None when it found nothing."""
    found = [line.split(": ", 1)[1] for line in lines if line.startswith(("problem: ", "warning: "))]
    if not found:
        return None
    out = [HEADER]
    out += ["- " + (x if len(x) <= FINDING_MAX else x[:FINDING_MAX - 3] + "." * 3) for x in found[:SHOWN]]
    if len(found) > SHOWN:
        out.append("+%d more" % (len(found) - SHOWN))
    return "\n".join(out + [FOOTER])


def run():
    payload = as_dict(json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace")))
    command = as_dict(payload.get("tool_input")).get("command")
    if not isinstance(command, str) or not (re.search(r"\bgit\b", command) and re.search(r"\bcommit\b", command)):
        return None
    event = payload.get("hook_event_name")
    if event not in EVENTS or payload.get("agent_id") or payload.get("agent_type"):
        return None
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd")
    if not (isinstance(root, str) and os.path.isfile(os.path.join(root, "org.yaml"))
            and os.path.isdir(os.path.join(root, "streams"))):
        return None
    path = git(root, "rev-parse", "--git-path", MARKER)
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    if not path or not head:
        return None
    path = os.path.join(root, path)
    marker = read_marker(root, path)
    if marker == head:
        return None
    duration = payload.get("duration_ms")
    window = duration / 1000 + 5 if isinstance(duration, (int, float)) and duration >= 0 else 120
    found = commit_range(root, marker, int(time.time() - window))
    write_marker(path, head)
    script = check_script(root) if found else None
    if not script:
        return None
    result = subprocess.run([sys.executable, script, root, "--commit", *found], capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=CHECK_TIMEOUT,
                            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if result.returncode != 0:  # an older plugin has no --commit and exits 2
        return None
    text = message(result.stdout.decode("utf-8", errors="replace").splitlines())
    return text and {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def main():
    try:
        out = run()
        if out:
            sys.stdout.write(json.dumps(out, ensure_ascii=True))
            sys.stdout.flush()
    except BaseException:  # never block, never make noise
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
