#!/usr/bin/env python3
"""Check scripts/department-worker-guard.py and its wiring.

Rules:
- A background start (or one that does not say) by a dispatched department is
  rewritten to the foreground: the whole tool input, no permission decision.
- A direct session, another tool and a start already in the foreground print
  nothing.
- Bad input never blocks: exit 0 and no rewrite.
- The hook line is in the non-advisory agent files only.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "department-worker-guard.py"

HOOK_LINE = (
    "          command: 'python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py\""
    " || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py\" || exit 1'"
)
GUARDED = [
    "catalog/engineering/agent.md",
    "catalog/design-brand/agent.md",
    "catalog/business/agent.md",
    "catalog/growth-social/agent.md",
    "catalog/operations/agent.md",
    "templates/department/agent.md",
]
failures = []
total = 0


def check(label, ok, detail=""):
    global total
    total += 1
    if not ok:
        failures.append("%s %s" % (label, detail))


def run_guard(raw):
    proc = subprocess.run([sys.executable, str(SCRIPT)], input=raw.encode("utf-8"), capture_output=True, timeout=30)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def payload(tool="Agent", agent_id="a1b2c3", background=True, **extra):
    """A PreToolUse payload as captured; background=None omits the key."""
    tool_input = {"subagent_type": "eng-worker", "prompt": "Do the work", "description": "work", "model": "sonnet"}
    if background is not None:
        tool_input["run_in_background"] = background
    tool_input.update(extra)
    data = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
    if agent_id is not None:
        data.update(agent_id=agent_id, agent_type="eng")
    return data


def rewritten(label, data):
    code, out = run_guard(json.dumps(data, ensure_ascii=False))
    want = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "updatedInput": dict(data["tool_input"], run_in_background=False)}}
    try:
        got = json.loads(out)
    except ValueError:
        got = None
    check(label, code == 0 and got == want and "permissionDecision" not in out, "%d %s" % (code, out[:300]))


def untouched(label, data):
    code, out = run_guard(json.dumps(data))
    check(label, code == 0 and not out.strip(), "%d %s" % (code, out[:300]))


def test_issue_case():
    rewritten("department starts a background worker and would hand back before it ends", payload())


def test_script():
    test_issue_case()
    rewritten("run_in_background omitted", payload(background=None))
    for n in (1, 2):
        rewritten("two calls, call %d" % n, payload(description="work %d" % n, prompt="Part %d" % n))
    rewritten("tool Task", payload(tool="Task"))
    rewritten("unknown and non-ASCII fields kept", payload(prompt="Ubersicht: \u00fcber \u00e8 \u65e5\u672c", extra_field={"k": [1, None, True]}))
    untouched("already foreground", payload(background=False))
    untouched("direct session, no agent_id", payload(agent_id=None))
    untouched("empty agent_id", payload(agent_id=""))
    untouched("agent_id not a string", payload(agent_id=7))
    untouched("other tool", payload(tool="Bash"))
    untouched("tool_input not a dict", {"tool_name": "Agent", "agent_id": "a1", "tool_input": "x"})
    for label, raw in (("bad JSON", "{not json"), ("empty stdin", ""), ("JSON list", "[1]")):
        code, out = run_guard(raw)
        check(label, code == 0 and "systemMessage" in out and "hookSpecificOutput" not in out, "%d %s" % (code, out[:300]))


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    if not lines or lines[0].strip() != "---":
        return []
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i]
    return []


def test_agent_files():
    for rel in GUARDED:
        fm = frontmatter(ROOT / rel)
        text = (ROOT / rel).read_text(encoding="utf-8")
        check(rel + ": hook line exactly once, in the frontmatter", fm.count(HOOK_LINE) == 1 and text.count(HOOK_LINE) == 1)
        items = [l.strip() for l in fm if l.startswith("    - matcher:")]
        check(rel + ": second PreToolUse item after the Bash guard",
              items == ['- matcher: "Bash|PowerShell"', '- matcher: "Agent|Task"'], str(items))
        if HOOK_LINE in fm:
            at = fm.index(HOOK_LINE)
            check(rel + ": matcher and timeout",
                  fm[at - 3] == '    - matcher: "Agent|Task"' and fm[at + 1] == "          timeout: 10")
    others = [f for f in sorted((ROOT / "catalog").glob("*/agent.md")) if f.relative_to(ROOT).as_posix() not in GUARDED]
    others += sorted((ROOT / "templates" / "workers").glob("*"))
    for f in others:
        check(f.relative_to(ROOT).as_posix() + ": no worker guard",
              "department-worker-guard" not in f.read_text(encoding="utf-8"))


def test_hook_command():
    """Run the exact hook command through sh."""
    if not shutil.which("sh"):
        print("note: sh not on PATH, hook command test skipped")
        return
    cmd = HOOK_LINE.split("command: ", 1)[1][1:-1]
    data = json.dumps(payload()).encode()

    def run(proj):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=proj)
        return subprocess.run(["sh", "-c", cmd], input=data, capture_output=True, env=env, timeout=30)

    with tempfile.TemporaryDirectory() as proj:
        r = run(proj)
        check("hook command, script missing: not exit 2, no output", r.returncode != 2 and not r.stdout.strip(),
              "%d %s" % (r.returncode, r.stdout[:200]))
        hooks = Path(proj, ".claude", "hooks")
        hooks.mkdir(parents=True)
        shutil.copy(SCRIPT, hooks / "department-worker-guard.py")
        r = run(proj)
        check("hook command, script present: rewrite", r.returncode == 0 and b"updatedInput" in r.stdout,
              "%d %s" % (r.returncode, r.stdout[:200]))


def main():
    test_script()
    test_agent_files()
    test_hook_command()
    if failures:
        for f in failures:
            print("FAIL " + f)
        print("%d of %d cases failed" % (len(failures), total))
        return 1
    print("OK: department worker guard, %d cases" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
