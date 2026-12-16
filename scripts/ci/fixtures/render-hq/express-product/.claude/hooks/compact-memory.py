#!/usr/bin/env python3
"""Keep the hq as the memory across a Claude Code compaction.

Two modes, chosen by the first argument:

  precompact  PreCompact hook. Prints plain-text instructions on stdout; Claude
              Code uses them to steer the compaction summary: keep the current
              ask, what is done and the next step, and cite the hq files for
              everything else instead of paraphrasing them.
  restore     SessionStart hook with the `compact` matcher. Prints the whole
              company/state.md read from disk, under a one-line header, so it
              is added as context right after compaction. When record files in
              the hq (company/, decisions/, initiatives/, inbox/) have
              uncommitted changes, it adds one short line saying that the chief
              of staff records and commits them, and a department leaves them
              for the chief of staff and lists them in its handoff note. It says nothing when the hq is clean, is not a
              git repository, git is missing or the check fails.

It never blocks: every error ends in exit 0 with no output (restore may print
one short note). Output is UTF-8 on every platform. The restored text is capped
at MAX_BYTES; a longer file is cut and says so.

Python 3.9+, standard library only.
"""
import json
import os
import subprocess
import sys

MAX_BYTES = 32768  # state.md normally stays within 8 KiB (its boot budget)

INSTRUCTIONS = """\
The hq files on disk are this project's memory. Write the summary so that it keeps only:
1. The current ask, in the user's words.
2. What is already done.
3. The next step.
For decisions, state, the pending list and records, do not paraphrase them: cite the hq file paths to re-read (company/state.md, company/decision-queue.md, decisions/, inbox/, initiatives/, company/strategy.md) and write only what changed since the last time those files were read, if anything.
Do not copy the content of those files into the summary.
"""

RECORD_DIRS = ("company", "decisions", "initiatives", "inbox")
MAX_PATHS = 10
GIT_TIMEOUT = 5  # seconds
UNSAVED = "Unsaved hq record changes: %s. Before anything else: the chief of staff records and commits them; a department leaves them for the chief of staff and lists them in its handoff note.\n"

HEADER = "Re-read from disk after compaction: company/state.md (current state and pending list)."
TRUNCATED = "\n[truncated: company/state.md is larger than %d bytes; read the file for the rest]\n"


def write(text):
    data = text.encode("utf-8", errors="replace")
    try:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
    except Exception:
        pass


def read_stdin():
    try:
        raw = sys.stdin.buffer.read()
        obj = json.loads(raw.decode("utf-8", errors="replace"))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def project_dir(payload):
    for cand in (os.environ.get("CLAUDE_PROJECT_DIR"), payload.get("cwd"), os.getcwd()):
        if cand and os.path.isdir(cand):
            return cand
    return None


def unsaved_note(root):
    """One short line naming uncommitted record files, or "" (also on any error)."""
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--"] + list(RECORD_DIRS),
            cwd=root, capture_output=True, timeout=GIT_TIMEOUT,
            stdin=subprocess.DEVNULL,
        )
        if r.returncode != 0:
            return ""
        paths = []
        for line in r.stdout.decode("utf-8", errors="replace").splitlines():
            p = line[3:].split(" -> ")[-1].strip().strip('"')
            if p:
                paths.append(p)
        if not paths:
            return ""
        shown = ", ".join(paths[:MAX_PATHS])
        if len(paths) > MAX_PATHS:
            shown += ", +%d more" % (len(paths) - MAX_PATHS)
        return UNSAVED % shown
    except Exception:
        return ""


def state_text(root):
    path = os.path.join(root, "company", "state.md")
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)
    except Exception:
        return ""
    cut = len(data) > MAX_BYTES
    text = data[:MAX_BYTES].decode("utf-8", errors="replace").strip()
    if not text:
        return ""
    out = HEADER + "\n\n" + text + "\n"
    if cut:
        out += TRUNCATED % MAX_BYTES
    return out


def restore():
    root = project_dir(read_stdin())
    if not root:
        return
    out = state_text(root)
    note = unsaved_note(root)
    if out and note:
        out += "\n"
    write(out + note)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if mode == "precompact":
            write(INSTRUCTIONS)
        elif mode == "restore":
            restore()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
