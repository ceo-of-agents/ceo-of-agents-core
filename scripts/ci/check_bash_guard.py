#!/usr/bin/env python3
"""Check scripts/department-bash-guard.py on a table of commands.

Rules:
- Allowed commands print nothing and exit 0.
- Blocked commands print a deny decision with the expected short reason and
  the worker name, and exit 0.
- Bad input never blocks: invalid JSON gives a system message, other tools are
  allowed silently.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "department-bash-guard.py"

ALLOW = "allow"

BASH = [
    (ALLOW, c) for c in [
        "git status",
        "git -C /x/y push -u origin HEAD",
        "git log --oneline | head -5",
        "gh pr view 3 -R o/r",
        "gh issue comment 5 -R o/r --body 'uses > and $(x) inside single quotes'",
        "npm test",
        "npm run build",
        "pnpm -r test",
        "cargo test",
        "go test ./...",
        "make check",
        "python3 scripts/ci/check_syntax.py",
        "python3 -m pytest -q",
        "pytest tests/test_x.py",
        "cd sub && npm test",
        "CI=1 npm test",
        "ls -la",
        "pwd",
        "wc -l a.txt",
        "head -n 20 a.txt",
        "cat a.txt",
        "grep -n foo a.txt",
        "git diff | grep -c '^+'",
        "sed -n '1,20p' a.txt",
        "npm test 2>&1",
        "npm test > /dev/null 2>&1",
        "jq .name a.txt",
        "diff a.txt b.txt",
        "claude plugin validate .",
        "bash scripts/run.sh",
        "echo hi | tr a-z A-Z",
        "uv run pytest",
        "node --test",
        "cat < a.txt",
    ]
] + [
    ("`sed -i` edits files in place", "sed -i 's/a/b/' a.txt"),
    ("`sed -i` edits files in place", "sed -i.bak 's/a/b/' a.txt"),
    ("heredoc", "cat <<EOF > x.md\nhi\nEOF"),
    ("output redirect to a file", "echo hi > out.txt"),
    ("output redirect to a file", "echo hi >> out.txt"),
    ("`tee` is not allowed here", "printf x | tee out.txt"),
    ("`cat` of more than one file", "cat a.txt b.txt"),
    ("`cat` of more than one file", "cat a.txt b.txt sub/c.txt"),
    ("`find` sweeps the tree", "find . -name '*.md'"),
    ("`grep -r` searches the tree", "grep -rn foo ."),
    ("`grep` across a folder is a sweep", "grep -n foo sub"),
    ("`grep` of more than one file", "grep foo a.txt b.txt"),
    ("`rg` without a single file sweeps the tree", "rg foo"),
    ("recursive listing is a sweep", "ls -R"),
    ("`rm` is not allowed here", "rm a.txt"),
    ("`mv` is not allowed here", "mv a.txt b.txt"),
    ("`cp` is not allowed here", "cp a.txt c.txt"),
    ("`mkdir` is not allowed here", "mkdir x"),
    ("`touch` is not allowed here", "touch x"),
    ("inline code is not allowed here", "python3 -c 'open(\"x\",\"w\")'"),
    ("inline code is not allowed here", "node -e 'x'"),
    ("inline shell is not allowed here", "bash -c 'echo hi'"),
    ("inline shell is not allowed here", "sh -c 'ls'"),
    ("`awk` is not allowed here", "awk '{print}' a.txt"),
    ("`xargs` is not allowed here", "xargs cat"),
    ("`curl` is not allowed here", "curl -o x https://example.com"),
    ("command substitution", "git log $(echo x)"),
    ("`rm` is not allowed here", "git status; rm a.txt"),
    ("`rm` is not allowed here", "npm test && rm -rf sub"),
    ("`eval` is not allowed here", "eval ls"),
    ("`sudo` is not allowed here", "sudo ls"),
    ("command substitution", "echo \"`date`\""),
    ("process substitution", "diff <(ls) a.txt"),
    ("unknown command `foo`", "foo bar"),
    ("`sort -o` writes a file", "sort -o out.txt a.txt"),
    ("`diff -r` sweeps the tree", "diff -r sub sub2"),
]

POWERSHELL = [
    (ALLOW, "git status"),
    (ALLOW, "npm test"),
    (ALLOW, "Get-Location"),
    (ALLOW, "Get-Content a.txt"),
    ("`set-content` is not allowed here", "Set-Content x.txt hi"),
    ("recursive listing is a sweep", "Get-ChildItem -Recurse"),
    ("output redirect to a file", "echo hi > out.txt"),
    ("`remove-item` is not allowed here", "Remove-Item a.txt"),
    ("`invoke-expression` is not allowed here", "Invoke-Expression 'ls'"),
]


def run_guard(payload, raw=None):
    data = raw if raw is not None else json.dumps(payload)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=data.encode("utf-8"),
        capture_output=True,
        timeout=30,
    )
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


HOOK_LINE = (
    "          command: 'python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/department-bash-guard.py\""
    " || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/department-bash-guard.py\" || exit 1'"
)
GUARDED = [
    "catalog/engineering/agent.md",
    "catalog/design-brand/agent.md",
    "catalog/business/agent.md",
    "catalog/growth-social/agent.md",
    "catalog/operations/agent.md",
    "templates/department/agent.md",
]
ADVISORY = {"legal", "finance", "tax", "health", "money", "paperwork"}


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i]
    return None


def check_agent_files():
    errors = []
    for rel in GUARDED:
        fm = frontmatter(ROOT / rel)
        if fm is None:
            errors.append("%s: no frontmatter" % rel)
            continue
        if fm.count(HOOK_LINE) != 1:
            errors.append("%s: hook command line not exactly once in frontmatter" % rel)
        if "hooks:" not in [l.rstrip() for l in fm]:
            errors.append("%s: no `hooks:` in frontmatter" % rel)
        if "PreToolUse:" not in [l.strip() for l in fm]:
            errors.append("%s: no `PreToolUse:` in frontmatter" % rel)
        if not any(l.strip().lstrip('- ') == 'matcher: "Bash|PowerShell"' for l in fm):
            errors.append("%s: no matcher \"Bash|PowerShell\"" % rel)
        if (ROOT / rel).read_text(encoding="utf-8").count(HOOK_LINE) != 1:
            errors.append("%s: hook command line appears outside the frontmatter" % rel)
    advisory = set()
    others = []
    for f in sorted((ROOT / "catalog").glob("*/agent.md")):
        rel = f.relative_to(ROOT).as_posix()
        if rel in GUARDED:
            continue
        fm = frontmatter(f) or []
        tools = [l for l in fm if l.startswith("tools:")]
        if tools and "Agent(" not in tools[0]:
            advisory.add(f.parent.name)
        others.append((rel, fm))
    if advisory != ADVISORY:
        errors.append("advisory catalog set is %s, expected %s" % (sorted(advisory), sorted(ADVISORY)))
    for rel, fm in others:
        if any(l.startswith("hooks:") for l in fm):
            errors.append("%s: advisory agent must have no `hooks:`" % rel)
    for f in sorted((ROOT / "templates" / "workers").glob("*")):
        fm = frontmatter(f) or []
        if any(l.startswith("hooks:") for l in fm):
            errors.append("%s: worker file must have no `hooks:`" % f.relative_to(ROOT).as_posix())
    return errors

def check_hook_command():
    """Run the exact hook command through sh. Returns (count, failures)."""
    if not shutil.which("sh"):
        print("note: sh not on PATH, hook command test skipped")
        return 0, []
    cmd = HOOK_LINE.split("command: ", 1)[1][1:-1]
    fails = []
    stdin = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}).encode()

    def run(proj, data):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=proj)
        return subprocess.run(["sh", "-c", cmd], input=data, capture_output=True, env=env, timeout=30)

    with tempfile.TemporaryDirectory() as proj:
        r = run(proj, stdin)
        if r.returncode == 2 or b"deny" in r.stdout:
            fails.append(("hook command", "missing script", "not exit 2, no deny", "%d %s" % (r.returncode, r.stdout[:200])))
        hooks = Path(proj, ".claude", "hooks")
        hooks.mkdir(parents=True)
        shutil.copy(SCRIPT, hooks / "department-bash-guard.py")
        data = json.dumps({"tool_name": "Bash", "tool_input": {"command": "find ."}, "cwd": proj, "agent_type": "eng"}).encode()
        r = run(proj, data)
        if b"deny" not in r.stdout:
            fails.append(("hook command", "find . with script", "deny", "%d %s" % (r.returncode, r.stdout[:200])))
    return 2, fails


def main():
    failures = []
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("a.txt", "b.txt"):
            Path(tmp, name).write_text("x\n", encoding="utf-8")
        os.mkdir(os.path.join(tmp, "sub"))

        def payload(tool, command, agent="eng"):
            p = {"tool_name": tool, "tool_input": {"command": command}, "cwd": tmp}
            if agent is not None:
                p["agent_type"] = agent
            return p

        def check(label, tool, expect, command, agent="eng"):
            nonlocal total
            total += 1
            code, out = run_guard(payload(tool, command, agent))
            if code != 0:
                failures.append((label, command, "exit 0", "exit %d" % code))
                return
            if expect == ALLOW:
                if out.strip():
                    failures.append((label, command, "allow", out.strip()[:200]))
                return
            try:
                dec = json.loads(out)["hookSpecificOutput"]
                assert dec["permissionDecision"] == "deny"
                assert dec["hookEventName"] == "PreToolUse"
                reason = dec["permissionDecisionReason"]
            except Exception:
                failures.append((label, command, "deny: " + expect, out.strip()[:200] or "(allowed)"))
                return
            worker = "`eng-worker`" if agent else "your worker"
            if expect not in reason or worker not in reason:
                failures.append((label, command, "deny: %s + %s" % (expect, worker), reason[:200]))

        for expect, cmd in BASH:
            check("bash", "Bash", expect, cmd)
        for expect, cmd in POWERSHELL:
            check("powershell", "PowerShell", expect, cmd)

        # Missing agent type: generic wording.
        check("no agent", "Bash", "`rm` is not allowed here", "rm a.txt", agent=None)

        # Fail open.
        total += 1
        code, out = run_guard(None, raw="{not json")
        if code != 0 or "systemMessage" not in out or "permissionDecision" in out:
            failures.append(("fail-open", "invalid JSON", "exit 0 + systemMessage", "%d %s" % (code, out[:200])))
        total += 1
        code, out = run_guard({"tool_name": "Bash", "tool_input": {}, "cwd": tmp})
        if code != 0 or "systemMessage" not in out or "permissionDecision" in out:
            failures.append(("fail-open", "missing command", "exit 0 + systemMessage", "%d %s" % (code, out[:200])))
        total += 1
        code, out = run_guard({"tool_name": "Read", "tool_input": {"file_path": "x"}, "cwd": tmp})
        if code != 0 or out.strip():
            failures.append(("other tool", "Read", "allow, empty stdout", "%d %s" % (code, out[:200])))

    n, hook_fails = check_hook_command()
    total += n
    failures.extend(hook_fails)

    agent_errors = check_agent_files()
    for e in agent_errors:
        print("FAIL [agent files] "+e)
    if agent_errors:
        return 1

    if failures:
        for label, cmd, expected, actual in failures:
            print("FAIL [%s] %r\n  expected: %s\n  actual:   %s" % (label, cmd, expected, actual))
        print("%d of %d cases failed" % (len(failures), total))
        return 1
    print("OK: department Bash guard, %d cases, agent files" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
