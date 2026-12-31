#!/usr/bin/env python3
"""Golden tests for scripts/render-hq.py.

Renders every sample of examples/setup-answers/ (render.date pinned to 2026-01-01)
into a temporary folder and compares the tree with scripts/ci/fixtures/render-hq/<sample>/
byte for byte (a holding also renders its policies repo, kept under policies-repo/).
The framework version is replaced by 0.0.0-golden before comparing and storing, so a
release does not change the fixtures. On each rendered tree it also runs
scripts/check-dry-run.py, `sh scripts/check-boot-set.sh` (last line `verdict: ok`)
and the leftover search. Negative tests: invalid answers write nothing and exit 1; a
non-empty target is refused; a non-English chat without the required render strings
fails and lists the keys; a simulated write failure leaves no file; an existing
.claude/settings.json keeps its extra keys.

Usage: python3 scripts/ci/check_render_hq.py [--update]
`--update` rewrites the fixtures from the current output.
"""
import argparse
import contextlib
import copy
import io
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "examples" / "setup-answers"
FIXTURES = ROOT / "scripts" / "ci" / "fixtures" / "render-hq"
SCRIPT = ROOT / "scripts" / "render-hq.py"
PIN_DATE = "2026-01-01"
LEFTOVER = re.compile(r"\{\{|<!-- (IF|END IF)|# (IF|END IF)|<[A-Z]|[^(]\.\.\.|^\.\.\.", re.M)
VERSION = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]

GOLDEN_VERSION = "0.0.0-golden"  # a valid YAML string that cannot occur naturally

errors = []


def fail(msg):
    errors.append(msg)
    print("error: " + msg)


def load_sample(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def pinned(doc):
    doc = copy.deepcopy(doc)
    doc.setdefault("render", {})["date"] = PIN_DATE
    return doc


def write_json(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_render(answers, out, policies=None, extra=()):
    cmd = [sys.executable, str(SCRIPT), "--answers", str(answers), "--out", str(out)]
    if policies is not None:
        cmd += ["--policies-out", str(policies)]
    cmd += list(extra)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))


def tree(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts}


def norm(data):
    return data.replace(VERSION.encode(), GOLDEN_VERSION.encode())


def compare(name, rendered_files, fixture_dir, update):
    """rendered_files: relative path -> Path (hq files, and policies-repo/... for a holding)."""
    got = {rel: norm(p.read_bytes()) for rel, p in rendered_files.items()}
    if update:
        if fixture_dir.exists():
            shutil.rmtree(fixture_dir)
        for rel, data in got.items():
            target = fixture_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return
    want = {rel: p.read_bytes() for rel, p in tree(fixture_dir).items()} if fixture_dir.exists() else {}
    for rel in sorted(set(got) - set(want)):
        fail("%s: %s is rendered but has no fixture (run with --update)" % (name, rel))
    for rel in sorted(set(want) - set(got)):
        fail("%s: fixture %s is not rendered any more" % (name, rel))
    for rel in sorted(set(got) & set(want)):
        if got[rel] != want[rel]:
            fail("%s: %s differs from its fixture (run with --update to review the change)" % (name, rel))


def check_tree(name, hq, policies, answers):
    work = Path(tempfile.mkdtemp(prefix="render-check-"))
    try:
        copy_hq = work / "hq"
        shutil.copytree(hq, copy_hq)
        if policies is not None:
            shutil.copytree(policies, copy_hq / "policies-repo.dry-run")
        res = subprocess.run([sys.executable, str(ROOT / "scripts" / "check-dry-run.py"), str(copy_hq), str(answers)], capture_output=True, text=True, cwd=str(ROOT))
        last = (res.stdout.strip().splitlines() or [""])[-1]
        if res.returncode != 0 or last != "verdict: ok":
            fail("%s: check-dry-run.py: %s" % (name, " | ".join(res.stdout.strip().splitlines()[-4:] + res.stderr.strip().splitlines()[-2:])))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    res = subprocess.run(["sh", str(ROOT / "scripts" / "check-boot-set.sh"), str(hq)], capture_output=True, text=True)
    last = (res.stdout.strip().splitlines() or [""])[-1]
    if last != "verdict: ok":
        fail("%s: check-boot-set.sh: %s" % (name, res.stdout.strip()[-300:]))
    for base in (hq, policies):
        if base is None:
            continue
        for rel, p in tree(base).items():
            if p.suffix == ".json":
                continue
            text = p.read_text(encoding="utf-8")
            hit = LEFTOVER.search(text)
            if hit and not rel.endswith("operating-model.md"):
                fail("%s: leftover text in %s near %r" % (name, rel, text[max(0, hit.start() - 12):hit.end() + 12]))


def wanted_hooks():
    """(event, matcher, script name, command, timeout) of the hooks every rendered hq holds."""
    def command(script, args, fallback):
        path = '"${CLAUDE_PROJECT_DIR}/.claude/hooks/%s"' % script
        return "python3 %s%s || python %s%s || exit %d" % (path, args, path, args, fallback)

    out = [(event, matcher, "compact-memory.py", command("compact-memory.py", " " + mode, 1), 10)
           for event, matcher, mode in (("PreCompact", "auto|manual", "precompact"), ("SessionStart", "compact", "restore"))]
    return out + [(event, "Bash|PowerShell", "commit-stream-check.py", command("commit-stream-check.py", "", 0), 30)
                  for event in ("PostToolUse", "PostToolUseFailure")]


def check_hooks(name, hq):
    """Every tree holds the two hook scripts and their four entries; the guard script exists exactly when an agent file has Agent(."""
    hq = Path(hq)
    for script in ("compact-memory.py", "commit-stream-check.py"):
        copy_path = hq / ".claude" / "hooks" / script
        if not copy_path.is_file() or copy_path.read_bytes() != (ROOT / "scripts" / script).read_bytes():
            fail("%s: .claude/hooks/%s is missing or differs from scripts/%s" % (name, script, script))
    try:
        hooks = json.loads((hq / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
    except ValueError as exc:
        fail("%s: .claude/settings.json does not parse: %s" % (name, exc))
        return
    for event, matcher, script, want, timeout in wanted_hooks():
        found = [(e.get("matcher"), h) for e in hooks.get(event, []) for h in e.get("hooks", []) if script in h.get("command", "")]
        if len(found) != 1 or found[0][0] != matcher or found[0][1].get("command") != want or found[0][1].get("timeout") != timeout:
            fail("%s: the %s hook of %s must be present exactly once with matcher %s and the documented command"
                 % (name, event, script, matcher))
    agents = hq / ".claude" / "agents"
    has_agent_tool = any(re.search(r"^tools: .*\bAgent\(", p.read_text(encoding="utf-8"), re.M) for p in agents.glob("*.md")) if agents.is_dir() else False
    for script in ("department-bash-guard.py", "department-worker-guard.py"):
        guard = (hq / ".claude" / "hooks" / script).is_file()
        if guard != has_agent_tool:
            fail("%s: %s must exist exactly when an agent file has Agent( (script: %s, Agent(: %s)" % (name, script, guard, has_agent_tool))


def positive(update, tmp):
    n = 0
    for sample in sorted(SAMPLES.glob("*.yaml")):
        name = sample.stem
        doc = load_sample(sample)
        answers = tmp / (name + ".json")
        write_json(answers, pinned(doc))
        hq, pol = tmp / ("hq-" + name), tmp / ("pol-" + name)
        holding = (doc.get("org") or {}).get("level") == "holding"
        res = run_render(answers, hq, pol if holding else None)
        if res.returncode != 0:
            fail("%s: render failed: %s" % (name, res.stderr.strip()))
            continue
        n += 1
        files = dict(tree(hq))
        if holding:
            files.update({"policies-repo/" + rel: p for rel, p in tree(pol).items()})
        compare(name, files, FIXTURES / name, update)
        check_tree(name, hq, pol if holding else None, answers)
        check_hooks(name, hq)
    return n


def negative(tmp):
    first = SAMPLES / "startup.yaml"
    base = pinned(load_sample(first))

    # invalid answers: nothing written, exit 1
    bad = copy.deepcopy(base)
    bad["purpose"] = "not-a-purpose"
    f = tmp / "bad.json"
    write_json(f, bad)
    out = tmp / "neg-bad"
    res = run_render(f, out)
    if res.returncode != 1 or out.exists() and any(out.rglob("*")):
        fail("negative: invalid answers must exit 1 and write nothing (exit %s)" % res.returncode)
    if not res.stderr.strip():
        fail("negative: invalid answers must print their errors")

    # non-empty target refused
    good = tmp / "good.json"
    write_json(good, base)
    out = tmp / "neg-nonempty"
    out.mkdir()
    (out / "keep.txt").write_text("keep\n", encoding="utf-8")
    res = run_render(good, out)
    if res.returncode != 1 or (out / "CLAUDE.md").exists() or (out / "keep.txt").read_text(encoding="utf-8") != "keep\n":
        fail("negative: a non-empty target must be refused and left unchanged")

    # non-English chat without render strings fails and lists the keys
    it = copy.deepcopy(load_sample(SAMPLES / "personal.yaml"))
    it.pop("render", None)
    it.setdefault("render", {})["date"] = PIN_DATE
    f = tmp / "it.json"
    write_json(f, it)
    out = tmp / "neg-it"
    res = run_render(f, out)
    if res.returncode != 1 or "render.setup_summary" not in res.stderr or out.exists() and any(out.rglob("*")):
        fail("negative: a non-English chat without render strings must fail and list render.setup_summary")

    # simulated write failure leaves no file
    spec = importlib.util.spec_from_file_location("render_hq_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    real = mod.write_text
    count = {"n": 0}

    def flaky(path, text):
        count["n"] += 1
        if count["n"] == 5:
            raise OSError("simulated write failure")
        return real(path, text)

    mod.write_text = flaky
    out = tmp / "neg-write"
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            code = mod.main(["--answers", str(good), "--out", str(out)])
    except SystemExit as exc:
        code = exc.code
    finally:
        mod.write_text = real
    left = [p for p in out.rglob("*") if p.is_file()] if out.exists() else []
    if code != 1 or left:
        fail("negative: a write failure must exit 1 and leave no file (exit %s, %d left)" % (code, len(left)))

    # an existing settings file keeps its extra keys
    out = tmp / "neg-settings"
    (out / ".claude").mkdir(parents=True)
    (out / ".claude" / "settings.json").write_text(json.dumps({"myKey": {"a": 1}, "permissions": {"allow": ["Bash(ls)"]}}), encoding="utf-8")
    res = run_render(good, out)
    if res.returncode != 0:
        fail("negative: render into a folder with only .claude/settings.json failed: %s" % res.stderr.strip())
    else:
        merged = json.loads((out / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if merged.get("myKey") != {"a": 1} or "Bash(ls)" not in merged.get("permissions", {}).get("allow", []):
            fail("negative: the existing settings keys were not kept")
        if "enabledPlugins" not in merged:
            fail("negative: the merged settings lack enabledPlugins")

    # an existing custom PostToolUse hook is kept next to the framework one, and applying the hooks again changes nothing
    out = tmp / "neg-hooks"
    (out / ".claude").mkdir(parents=True)
    custom = {"matcher": "Edit", "hooks": [{"type": "command", "command": "echo custom"}]}
    (out / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [custom]}}), encoding="utf-8")
    res = run_render(good, out)
    if res.returncode != 0:
        fail("negative: render into a folder with a custom hook failed: %s" % res.stderr.strip())
    else:
        merged = json.loads((out / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if merged["hooks"]["PostToolUse"][:1] != [custom] or len(merged["hooks"]["PostToolUse"]) != 2:
            fail("negative: the custom PostToolUse hook must be kept, with one framework entry added")
        check_hooks("neg-hooks", out)
        again = copy.deepcopy(merged)
        mod.add_hooks(again)
        if again != merged:
            fail("negative: adding the hooks a second time must change nothing")
        older = copy.deepcopy(merged)
        older["hooks"]["PostToolUse"][1]["hooks"][0]["command"] = "python3 commit-stream-check.py"
        mod.add_hooks(older)
        if older != merged:
            fail("negative: an older command of a framework hook must be replaced, not added next to it")

    # --check writes nothing
    out = tmp / "neg-check"
    res = run_render(good, out, extra=["--check"])
    if res.returncode != 0 or out.exists() and any(out.rglob("*")):
        fail("negative: --check must exit 0 and write nothing")

    # --check prints every validation error, one per line
    many = copy.deepcopy(base)
    many["org"]["purpose"] = "not-a-purpose"
    many["org"]["name"] = ""
    many.setdefault("models", {})["cos"] = "not-a-tier"
    f = tmp / "many.json"
    write_json(f, many)
    res = run_render(f, tmp / "neg-many", extra=["--check"])
    lines = [l for l in res.stderr.splitlines() if l.startswith("error: ")]
    if res.returncode != 1 or len(lines) < 3 or not all(k in res.stderr for k in ("org.purpose", "org.name", "models.cos")):
        fail("negative: --check must print every validation error (got %d line(s))" % len(lines))

    # the wizard's answers file: accepted in an otherwise empty target, never rendered, deleted after a successful write
    out = tmp / "neg-answers-file"
    out.mkdir()
    kept = out / ".setup-answers.json"
    write_json(kept, base)
    res = run_render(kept, out, extra=["--check"])
    if res.returncode != 0 or not kept.exists():
        fail("negative: --check with the answers file in the target must pass and keep the file: %s" % res.stderr.strip())
    res = run_render(kept, out)
    if res.returncode != 0:
        fail("negative: the answers file in an otherwise empty target must be accepted: %s" % res.stderr.strip())
    else:
        if kept.exists():
            fail("negative: the answers file must be deleted after a successful write")
        if ".setup-answers.json" in json.loads(res.stdout)["files"] or not (out / "CLAUDE.md").exists():
            fail("negative: the answers file must not be rendered as part of the hq")
    # on failure the file stays, so the wizard can fix it and run again
    out = tmp / "neg-answers-kept"
    out.mkdir()
    kept = out / ".setup-answers.json"
    write_json(kept, bad)
    res = run_render(kept, out)
    if res.returncode != 1 or not kept.exists():
        fail("negative: the answers file must stay after a failed run")
    # another file next to it still makes the target non-empty
    (out / "keep.txt").write_text("keep\n", encoding="utf-8")
    write_json(kept, base)
    res = run_render(kept, out)
    if res.returncode != 1 or not kept.exists():
        fail("negative: a non-empty target must still be refused when the answers file is there")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    args = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="render-hq-"))
    try:
        n = positive(args.update, tmp)
        if not args.update:
            negative(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d sample(s) rendered%s; %d error(s)" % (n, " and fixtures updated" if args.update else "", len(errors)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
