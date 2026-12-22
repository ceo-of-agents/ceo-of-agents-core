#!/usr/bin/env python3
"""Check scripts/check-skills.py against schemas/skills.yaml.

Rules:
- schemas/skills.yaml parses and its example is valid for the script.
- The fingerprint of the script matches the byte layout documented in the schema
  (computed here a second way, from the documented steps).
- The script behaves as documented on small fixture hqs: every problem listed in
  the schema is flagged, a clean hq (or none at all) is ok, and it never fails
  with an exit code (it flags, never blocks).
- The draft-skill skill moves a draft when it adds it, so a skill is never left
  in two folders.
"""
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "skills.yaml"
SCRIPT = ROOT / "scripts" / "check-skills.py"

import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("check_skills_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

ORG = ("schema: org/5\ndepartments:\n  - id: engineering\n    agent: builder\n"
       "  - id: design-brand\n    agent: designer\n")
SKILL = "---\nname: brand-review\ndescription: Review brand work.\n---\n\nBody.\n"


def agent(skills=None):
    front = "name: designer\ndescription: Design.\n"
    if skills is not None:
        front += "skills:\n" + "".join(f"  - {item}\n" for item in skills)
    return f"---\n{front}---\n\nBody.\n"


def fp(files):
    """Fingerprint from the documented layout: path, NUL, length, NUL, bytes."""
    digest = hashlib.sha256()
    for rel in sorted(files, key=lambda item: item.encode("utf-8")):
        data = files[rel]
        digest.update(rel.encode("utf-8") + b"\x00" + str(len(data)).encode("ascii") + b"\x00" + data)
    return "sha256:" + digest.hexdigest()


BASE = {"SKILL.md": SKILL.encode(), "scripts/run.sh": b"echo hi\n"}
GOOD = fp(BASE)


def run(files):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        result = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)
        return result.returncode, result.stdout


def hq(body, extra=None, with_org=True):
    files = {"company/skills.yaml": "schema: skills/1\n" + body}
    if with_org:
        files["org.yaml"] = ORG
    files.update(extra or {})
    return files


def base_files(name="brand-review", files=None):
    return {f"company/skill-origins/{name}/{rel}": data for rel, data in (files or BASE).items()}


def copy_entry(fingerprint=GOOD, name="brand-review"):
    return (f"copies:\n  {name}:\n    origin:\n      kind: personal\n      provider: claude\n"
            f"      ref: personal/{name}\n      fingerprint: \"{fingerprint}\"\n    copied: 2026-12-05\n")


def behaviour(errors):
    org_skill = {".claude/skills/brand-review/SKILL.md": SKILL}
    skills_of_design = "roles:\n  design-brand:\n    skills: [org/brand-review]\n"
    cases = [
        ("no skills file", {"org.yaml": ORG}, ["verdict: ok"], []),
        ("clean file", hq(skills_of_design + copy_entry() + "off: [org/old, plugin/acme/intake]\n",
                          dict(org_skill, **base_files(), **{".claude/agents/designer.md": agent(["brand-review"])})),
         ["verdict: ok"], []),
        ("empty role entry", hq("roles:\n  engineering:\n    skills: []\n  cos: {}\n"), ["verdict: ok"], []),
        ("plugin skill in the agent file", hq("roles:\n  design-brand:\n    skills: [plugin/acme-tools/intake]\n",
                                              {".claude/agents/designer.md": agent(["acme-tools:intake"])}),
         ["verdict: ok"], []),
        ("junk files in a base are ignored", hq(copy_entry(), dict(base_files(), **{
            "company/skill-origins/brand-review/.DS_Store": b"x", "company/skill-origins/brand-review/sub/Thumbs.db": b"y"})),
         ["verdict: ok"], []),
        ("unknown schema", {"org.yaml": ORG, "company/skills.yaml": "schema: skills/9\n"}, ["unknown or missing schema"], []),
        ("missing schema", {"org.yaml": ORG, "company/skills.yaml": "roles: {}\n"}, ["unknown or missing schema"], []),
        ("invalid yaml", {"org.yaml": ORG, "company/skills.yaml": "schema: skills/1\nroles: [\n"}, ["not valid YAML"], []),
        ("over 64 KB", {"org.yaml": ORG, "company/skills.yaml": "schema: skills/1\n#" + "x" * 70000 + "\n"}, ["over 64 KB"], []),
        ("unknown role", hq("roles:\n  support:\n    skills: []\n"), ["no department support in org.yaml"], []),
        ("bad role id", hq("roles:\n  Bad_Id:\n    skills: []\n"), ["not a valid role id"], []),
        ("bad mode", hq("roles:\n  engineering:\n    mode: always\n"), ["mode 'always'"], []),
        ("33 skills", hq("roles:\n  engineering:\n    skills: [" + ", ".join(f"plugin/p/s{i}" for i in range(33)) + "]\n"),
         ["33 skills, more than 32"], []),
        ("32 skills", hq("roles:\n  engineering:\n    skills: [" + ", ".join(f"plugin/p/s{i}" for i in range(32)) + "]\n"),
         [], ["more than 32"]),
        ("bad skill ref", hq("roles:\n  engineering:\n    skills: [brand-review]\n"), ["is not `org/<name>`"], []),
        ("bad skill name", hq("roles:\n  engineering:\n    skills: [org/Brand_Review]\n"), ["is not `org/<name>`"], []),
        ("org skill without folder", hq("roles:\n  design-brand:\n    skills: [org/brand-review]\n"),
         ["has no .claude/skills/brand-review/ folder"], []),
        ("agent file drift", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent(["other"])})),
         [".claude/agents/designer.md: `skills:` ['other'] differs"], []),
        ("agent file has skills, role has none", hq("roles:\n  design-brand:\n    skills: []\n", {".claude/agents/designer.md": agent(["other"])}),
         ["differs from roles.design-brand"], []),
        ("agent file without key, role without skills", hq("roles:\n  design-brand:\n    skills: []\n", {".claude/agents/designer.md": agent()}),
         ["verdict: ok"], []),
        ("agent file without key, role with skills", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent()})),
         ["differs from roles.design-brand"], []),
        ("worker file drift", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent(["brand-review"]),
                                                              ".claude/agents/designer-worker.md": agent(["other"])})),
         [".claude/agents/designer-worker.md: `skills:` ['other'] differs"], []),
        ("reader file without key, role with skills", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent(["brand-review"]),
                                                                                              ".claude/agents/designer-reader.md": agent()})),
         [".claude/agents/designer-reader.md: `skills:` [] differs"], []),
        ("matching worker files", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent(["brand-review"]),
                                                                          ".claude/agents/designer-reader.md": agent(["brand-review"]),
                                                                          ".claude/agents/designer-worker.md": agent(["brand-review"])})),
         ["verdict: ok"], ["differs"]),
        ("missing worker files are not flagged", hq(skills_of_design, dict(org_skill, **{".claude/agents/designer.md": agent(["brand-review"])})),
         ["verdict: ok"], ["differs"]),
        ("copy without base", hq(copy_entry()), ["no company/skill-origins/brand-review/ folder"], []),
        ("base edited after copy", hq(copy_entry(), base_files(files=dict(BASE, **{"SKILL.md": b"edited"}))),
         ["the base was edited after the copy"], []),
        ("base file added after copy", hq(copy_entry(), dict(base_files(), **{"company/skill-origins/brand-review/new.txt": b"x"})),
         ["the base was edited after the copy"], []),
        ("bad fingerprint", hq(copy_entry("sha256:abc"), base_files()), ["origin fingerprint 'sha256:abc'"], []),
        ("bad origin kind", hq(copy_entry().replace("personal\n", "cloud\n", 1), base_files()), ["origin kind 'cloud'"], []),
        ("bad check status", hq(copy_entry() + "    check:\n      status: maybe\n", base_files()), ["check status 'maybe'"], []),
        ("bad copy name", hq(copy_entry(name="Bad_Name"), base_files("Bad_Name")), ["not a kebab-case skill name"], []),
        ("account email", hq("roles: {}\n# owner: someone@example.com\n"), ["email address"], []),
        ("home folder path", hq("roles: {}\npath: /Users/someone/skills\n"), ["home folder path"], []),
        ("home folder path in a comment", hq("roles: {}\n# see /Users/someone/x\n"), ["home folder path"], []),
        ("tilde path in a value", hq("roles: {}\npath: ~/x\n"), ["home folder path"], []),
        ("tilde path in a comment", hq("roles: {}\n# see ~/notes\noff: []  # also ~/other\n"), ["verdict: ok"], ["home folder path"]),
        ("tilde path in a quoted value with #", hq("roles: {}\npath: \"a # ~/x\"\n"), ["home folder path"], []),
        ("org.yaml missing, role id still checked by shape", hq("roles:\n  Bad_Id: {}\n", with_org=False), ["not a valid role id"], []),
    ]
    for name, files, expected, absent in cases:
        code, out = run(files)
        if code != 0:
            errors.append(f"{name}: exit code {code}, the check must never block")
        for fragment in expected:
            if fragment not in out:
                errors.append(f"{name}: expected {fragment!r} in the output:\n{out}")
        for fragment in absent:
            if fragment in out:
                errors.append(f"{name}: did not expect {fragment!r} in the output:\n{out}")
        if expected == ["verdict: ok"] and "problem:" in out:
            errors.append(f"{name}: expected no problem:\n{out}")
    return len(cases)


def fingerprint_layout(errors):
    """The script's fingerprint equals the documented layout, junk files aside."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = {"b.txt": b"two", "a/z.md": b"one", "a/é.md": "é".encode(), "empty": b""}
        for rel, data in files.items():
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_bytes(data)
        (folder / ".DS_Store").write_bytes(b"junk")
        (folder / "a" / "Thumbs.db").write_bytes(b"junk")
        (folder / "dir").mkdir()
        if script.fingerprint(folder) != fp(files):
            errors.append("the script's fingerprint differs from the layout documented in schemas/skills.yaml")
        if script.fingerprint(folder / "dir") != "sha256:" + hashlib.sha256(b"").hexdigest():
            errors.append("an empty folder must give the digest of empty input")
    text = SCHEMA.read_text(encoding="utf-8")
    for fragment in ("NUL byte", "decimal ASCII", ".DS_Store", "Thumbs.db", "sha256:"):
        if fragment not in text:
            errors.append(f"schemas/skills.yaml does not document the fingerprint part {fragment!r}")


def unreadable_file(errors):
    """A file the script cannot read is flagged; the script neither crashes nor blocks."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return  # root reads everything
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, content in hq(copy_entry(), base_files()).items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        locked = root / "company/skill-origins/brand-review/scripts/run.sh"
        locked.chmod(0)
        try:
            if os.access(locked, os.R_OK):
                return
            result = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)
        finally:
            locked.chmod(0o600)
        if result.returncode != 0 or "Traceback" in result.stderr:
            errors.append(f"unreadable file: the script crashed or blocked:\n{result.stderr}")
        if "cannot be read" not in result.stdout:
            errors.append(f"unreadable file: expected it to be flagged:\n{result.stdout}")


def schema_example(errors):
    data = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    if data.get("schema") != "skills/1":
        errors.append("schemas/skills.yaml: the example does not have `schema: skills/1`")
        return
    found = []
    script.check_data(data, {"engineering", "design-brand"}, found)
    errors.extend(f"schemas/skills.yaml example: {line}" for line in found)


def draft_is_moved(errors):
    """Adding a draft from chat moves its folder, as the desktop app does."""
    text = (ROOT / "skills" / "draft-skill" / "SKILL.md").read_text(encoding="utf-8")
    section = text.partition("## Adding a draft from chat")[2]
    for fragment in ("already exists", "Move, never copy", "supporting files", "draft folder is gone"):
        if fragment not in section:
            errors.append(f"skills/draft-skill/SKILL.md, \"Adding a draft from chat\": missing {fragment!r}")


def main():
    errors = []
    draft_is_moved(errors)
    schema_example(errors)
    fingerprint_layout(errors)
    unreadable_file(errors)
    count = behaviour(errors)
    for error in errors:
        print(f"error: {error}")
    print(f"{count} fixture hqs checked, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
