#!/usr/bin/env python3
"""Check an hq's connected skills (company/skills.yaml) against schemas/skills.yaml.

Usage: python3 check-skills.py [hq-dir]      (default: the current directory)

Flags, never blocks. Reports: a file over 64 KB, invalid YAML, an unknown or
missing schema value, an account email or a home folder path in the file (`~/` in YAML comments is ignored);
fields that break the schema (bad modes, names, refs, fingerprints, dates);
roles that are neither `cos` nor a department of org.yaml; more than 32 skills in
a role; drift between a role's skills and the `skills:` of its department's agent
file (compared only when the agent file has a `skills:` key or the role has
skills) and of its `<agent>-reader.md` and `<agent>-worker.md` (compared only when
those files exist); `org/<name>` references with no .claude/skills/<name>/ folder; `copies`
entries with no company/skill-origins/<name>/ folder; bases whose fingerprint
differs from the recorded one (edited after the copy). Prints one line per
problem and a last line "verdict: ok" or "verdict: N problem(s)". Changes nothing
on disk and exits 0, except exit 2 when the argument is not a directory. Without
PyYAML the YAML-dependent checks are skipped and a line says so. A missing
company/skills.yaml is valid. The fingerprint layout is defined in
schemas/skills.yaml.
"""
import hashlib
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # the YAML checks are skipped
    yaml = None

MAX_FILE = 64 * 1024
MAX_SKILLS = 32
MAX_NAME = 64
ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FINGERPRINT = re.compile(r"^sha256:[0-9a-f]{64}$")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
HOME_PATH = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)")
TILDE_PATH = re.compile(r"~/")
MODES = {"assigned-plus-on-demand", "only-assigned"}
KINDS = {"personal", "computer", "plugin", "link", "folder", "org"}
CHECK_STATUS = {"passed", "allowed"}
CHECK_BY = {"app-check", "user"}
IGNORED = {".DS_Store", "Thumbs.db"}
FILE = "company/skills.yaml"


def fingerprint(folder):
    """The fingerprint of a folder, as defined in schemas/skills.yaml.

    Returns None when a file cannot be read: the caller flags it.
    """
    files = []
    for path in folder.rglob("*"):
        if path.name in IGNORED or path.is_symlink() or not path.is_file():
            continue
        files.append((path.relative_to(folder).as_posix(), path))
    digest = hashlib.sha256()
    for rel, path in sorted(files, key=lambda item: item[0].encode("utf-8")):
        try:
            data = path.read_bytes()
        except OSError:
            return None
        digest.update(rel.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0" + data)
    return "sha256:" + digest.hexdigest()


def strip_yaml_comments(text):
    """The text without YAML comments: a `#` at line start or after whitespace, outside quotes."""
    lines = []
    for line in text.splitlines():
        quote = None
        for i, ch in enumerate(line):
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                line = line[:i]
                break
        lines.append(line)
    return "\n".join(lines)


def valid_name(value):
    return isinstance(value, str) and len(value) <= MAX_NAME and bool(KEBAB.match(value))


def valid_ref(value):
    """`org/<name>` or `plugin/<plugin>/<name>`."""
    if not isinstance(value, str):
        return False
    parts = value.split("/")
    if len(parts) == 2 and parts[0] == "org":
        return valid_name(parts[1])
    if len(parts) == 3 and parts[0] == "plugin":
        return bool(ID.match(parts[1])) and valid_name(parts[2])
    return False


def agent_name(ref):
    """The name a skill ref has in an agent file's `skills:`."""
    parts = ref.split("/")
    return parts[1] if parts[0] == "org" else f"{parts[1]}:{parts[2]}"


def check_data(data, known, problems):
    """Structure of a parsed file. `known` is the set of department ids, or None."""
    if not isinstance(data, dict) or data.get("schema") != "skills/1":
        problems.append(f"{FILE} has an unknown or missing schema (expected `schema: skills/1`)")
        return
    roles = data.get("roles")
    if roles is not None and not isinstance(roles, dict):
        problems.append(f"{FILE}: roles is not a mapping")
        roles = None
    for key, role in (roles or {}).items():
        label = f"roles.{key}"
        if key != "cos" and not (isinstance(key, str) and ID.match(key)):
            problems.append(f"{FILE}: {label}: not a valid role id")
            continue
        if key != "cos" and known is not None and key not in known:
            problems.append(f"{FILE}: {label}: no department {key} in org.yaml")
        if role is None:
            continue
        if not isinstance(role, dict):
            problems.append(f"{FILE}: {label} is not a mapping")
            continue
        mode = role.get("mode")
        if mode is not None and mode not in MODES:
            problems.append(f"{FILE}: {label}: mode {mode!r} is not assigned-plus-on-demand or only-assigned")
        skills = role.get("skills")
        if skills is None:
            continue
        if not isinstance(skills, list):
            problems.append(f"{FILE}: {label}: skills is not a list")
            continue
        if len(skills) > MAX_SKILLS:
            problems.append(f"{FILE}: {label}: {len(skills)} skills, more than {MAX_SKILLS}")
        for ref in skills:
            if not valid_ref(ref):
                problems.append(f"{FILE}: {label}: skill {ref!r} is not `org/<name>` or `plugin/<plugin>/<name>`")
    copies = data.get("copies")
    if copies is not None and not isinstance(copies, dict):
        problems.append(f"{FILE}: copies is not a mapping")
        copies = None
    for key, entry in (copies or {}).items():
        label = f"copies.{key}"
        if not valid_name(key):
            problems.append(f"{FILE}: {label}: not a kebab-case skill name of at most {MAX_NAME} characters")
        if entry is None:
            continue
        if not isinstance(entry, dict):
            problems.append(f"{FILE}: {label} is not a mapping")
            continue
        origin = entry.get("origin")
        if origin is not None:
            if not isinstance(origin, dict):
                problems.append(f"{FILE}: {label}: origin is not a mapping")
            else:
                kind = origin.get("kind")
                if kind is not None and kind not in KINDS:
                    problems.append(f"{FILE}: {label}: origin kind {kind!r} is not one of {', '.join(sorted(KINDS))}")
                value = origin.get("fingerprint")
                if value is not None and not (isinstance(value, str) and FINGERPRINT.match(value)):
                    problems.append(f"{FILE}: {label}: origin fingerprint {value!r} is not `sha256:` and 64 lowercase hex digits")
        seen = entry.get("seen")
        if seen is not None and not (isinstance(seen, str) and FINGERPRINT.match(seen)):
            problems.append(f"{FILE}: {label}: seen {seen!r} is not `sha256:` and 64 lowercase hex digits")
        check = entry.get("check")
        if check is not None:
            if not isinstance(check, dict):
                problems.append(f"{FILE}: {label}: check is not a mapping")
            else:
                if check.get("status") is not None and check.get("status") not in CHECK_STATUS:
                    problems.append(f"{FILE}: {label}: check status {check.get('status')!r} is not passed or allowed")
                if check.get("by") is not None and check.get("by") not in CHECK_BY:
                    problems.append(f"{FILE}: {label}: check by {check.get('by')!r} is not app-check or user")
    off = data.get("off")
    if off is not None:
        if not isinstance(off, list):
            problems.append(f"{FILE}: off is not a list")
        else:
            for ref in off:
                if not valid_ref(ref):
                    problems.append(f"{FILE}: off: {ref!r} is not `org/<name>` or `plugin/<plugin>/<name>`")


def read_org(root):
    """Department ids and agent names of org.yaml, or (None, {}) when unreadable."""
    if yaml is None:
        return None, {}
    try:
        org = yaml.safe_load((root / "org.yaml").read_text(encoding="utf-8"))
        items = [i for i in org.get("departments") or [] if isinstance(i, dict) and "id" in i]
        return {i["id"] for i in items}, {i["id"]: i.get("agent") or i["id"] for i in items}
    except (OSError, yaml.YAMLError, AttributeError):
        return None, {}


def agent_skills(path):
    """The `skills:` list of an agent file's frontmatter: (has_key, list)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False, []
    match = re.match(r"^---\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", text, re.DOTALL)
    if not match:
        return False, []
    try:
        front = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return False, []
    if not isinstance(front, dict) or "skills" not in front:
        return False, []
    value = front["skills"]
    if isinstance(value, str):
        value = [part for part in re.split(r"[,\s]+", value) if part]
    return True, [str(item) for item in value] if isinstance(value, list) else []


def check_files(root, data, agents, problems):
    """Folders and agent files an hq holds for a valid file."""
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    for key, role in roles.items():
        listed_refs = role.get("skills") if isinstance(role, dict) else None
        refs = [r for r in listed_refs if valid_ref(r)] if isinstance(listed_refs, list) else []
        for ref in refs:
            parts = ref.split("/")
            if parts[0] == "org" and not (root / ".claude" / "skills" / parts[1]).is_dir():
                problems.append(f"{FILE}: roles.{key}: {ref} has no .claude/skills/{parts[1]}/ folder")
        if key == "cos" or key not in agents or (role is not None and not isinstance(role, dict)):
            continue
        agent = agents[key]
        if not isinstance(agent, str) or not ID.match(agent):
            continue
        path = root / ".claude" / "agents" / f"{agent}.md"
        if not path.is_file():
            continue
        has_key, listed = agent_skills(path)
        if has_key or refs:
            wanted = [agent_name(r) for r in refs]
            if listed != wanted:
                problems.append(f".claude/agents/{agent}.md: `skills:` {listed} differs from roles.{key} in {FILE} {wanted}")
        wanted = [agent_name(r) for r in refs]
        for kind in ("reader", "worker"):
            worker_path = root / ".claude" / "agents" / f"{agent}-{kind}.md"
            if not worker_path.is_file():
                continue
            _, worker_listed = agent_skills(worker_path)
            if worker_listed != wanted:
                problems.append(f".claude/agents/{agent}-{kind}.md: `skills:` {worker_listed} differs from roles.{key} in {FILE} {wanted}")
    copies = data.get("copies") if isinstance(data.get("copies"), dict) else {}
    for key, entry in copies.items():
        if not valid_name(key):
            continue
        base = root / "company" / "skill-origins" / key
        if not base.is_dir():
            problems.append(f"{FILE}: copies.{key}: no company/skill-origins/{key}/ folder")
            continue
        origin = entry.get("origin") if isinstance(entry, dict) else None
        recorded = origin.get("fingerprint") if isinstance(origin, dict) else None
        if isinstance(recorded, str) and FINGERPRINT.match(recorded):
            current = fingerprint(base)
            if current is None:
                problems.append(f"company/skill-origins/{key}/: a file in the base cannot be read, so its fingerprint was not checked")
            elif current != recorded:
                problems.append(f"company/skill-origins/{key}/: the base was edited after the copy (its fingerprint differs from the record)")


def check(root):
    problems = []
    notes = []
    path = root / "company" / "skills.yaml"
    if not path.is_file():
        return problems, notes
    if path.stat().st_size > MAX_FILE:
        return [f"{FILE} is over 64 KB: it is not read"], notes
    text = path.read_text(encoding="utf-8", errors="replace")
    if EMAIL.search(text):
        problems.append(f"{FILE} holds what looks like an email address: no personal data in this file")
    if HOME_PATH.search(text) or TILDE_PATH.search(strip_yaml_comments(text)):
        problems.append(f"{FILE} holds what looks like a home folder path: no personal data in this file")
    if yaml is None:
        notes.append(f"note: PyYAML is not installed: the YAML checks of {FILE} were skipped")
        return problems, notes
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        problems.append(f"{FILE} is not valid YAML")
        return problems, notes
    known, agents = read_org(root)
    check_data(data, known, problems)
    if isinstance(data, dict) and data.get("schema") == "skills/1":
        check_files(root, data, agents, problems)
    return problems, notes


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else ".")
    if not root.is_dir():
        print("usage: python3 check-skills.py [hq-dir]", file=sys.stderr)
        return 2
    problems, notes = check(root)
    for line in notes:
        print(line)
    for line in problems:
        print(f"problem: {line}")
    print("verdict: ok" if not problems else f"verdict: {len(problems)} problem(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
