#!/usr/bin/env python3
"""Check an hq's department looks (company/looks.yaml) against schemas/looks.yaml.

Usage: python3 check-looks.py [hq-dir]      (default: the current directory)

Flags, never blocks. Reports: a file over 64 KB, invalid YAML or an unknown
schema value; entries for ids not in org.yaml or not matching the id rule; a
`colour:` or `color:` line followed by an unquoted # (YAML reads it as a
comment, so the value is empty); colour values that are neither a known name nor
a hex; `colour` and `color` that differ; icon names that are not kebab-case;
`picture: true` with a missing file, a file that is not a PNG, not 256x256 or
over 1 MB; a legacy departments/*/app-look.yaml still present. Prints one line
per problem and a last line "verdict: ok" or "verdict: N problem(s)". Changes
nothing on disk and exits 0, except exit 2 when the argument is not a
directory. Without PyYAML the YAML-dependent checks are skipped and a line says
so; the line-based checks still run. A missing company/looks.yaml is valid.
"""
import re
import struct
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # the line-based checks still run
    yaml = None

MAX_FILE = 64 * 1024
MAX_PICTURE = 1024 * 1024
SIZE = 256
NAMES = {"neutral", "steel", "silver", "blue", "navy", "pink", "fuchsia", "plum", "lime", "moss",
         "violet-ceo", "teal-cos"}
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
UNQUOTED_HASH = re.compile(r"^\s*(colou?r)\s*:\s*#")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def picture_problem(path):
    """Return why a picture file is not valid, or None."""
    if not path.is_file():
        return "file is missing"
    size = path.stat().st_size
    if size > MAX_PICTURE:
        return f"file is {size} bytes, over 1 MB"
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != PNG_MAGIC or head[12:16] != b"IHDR":
        return "file is not a PNG"
    width, height = struct.unpack(">II", head[16:24])
    if (width, height) != (SIZE, SIZE):
        return f"picture is {width}x{height}, not {SIZE}x{SIZE}"
    return None


def check_entry(label, entry, picture_path, problems):
    if entry is None:
        return
    if not isinstance(entry, dict):
        problems.append(f"company/looks.yaml: {label} is not a mapping")
        return
    values = {key: entry[key] for key in ("colour", "color") if key in entry and entry[key] is not None}
    for key, value in values.items():
        if not isinstance(value, str) or not (value.lower() in NAMES or HEX.match(value)):
            problems.append(f"company/looks.yaml: {label}: {key} {value!r} is neither a known colour name nor a hex")
    if len(values) == 2 and values["colour"] != values["color"]:
        problems.append(f"company/looks.yaml: {label}: colour and color differ (colour wins)")
    icon = entry.get("icon")
    if icon is not None and not (isinstance(icon, str) and KEBAB.match(icon)):
        problems.append(f"company/looks.yaml: {label}: icon {icon!r} is not a kebab-case name")
    picture = entry.get("picture")
    if picture is not None and not isinstance(picture, bool):
        problems.append(f"company/looks.yaml: {label}: picture {picture!r} is not true or false")
    if picture is True and picture_path is not None:
        why = picture_problem(picture_path[0])
        if why:
            problems.append(f"{picture_path[1]}: {label} has picture: true but the {why}")


def department_ids(root):
    """Department ids of org.yaml, or None when they cannot be read."""
    if yaml is None:
        return None
    try:
        org = yaml.safe_load((root / "org.yaml").read_text(encoding="utf-8"))
        return {item["id"] for item in org.get("departments") or [] if isinstance(item, dict) and "id" in item}
    except (OSError, yaml.YAMLError, AttributeError):
        return None


def check(root):
    problems = []
    notes = []
    path = root / "company" / "looks.yaml"
    if path.is_file():
        if path.stat().st_size > MAX_FILE:
            problems.append("company/looks.yaml is over 64 KB: it is not read")
        else:
            text = path.read_text(encoding="utf-8", errors="replace")
            for number, line in enumerate(text.splitlines(), 1):
                match = UNQUOTED_HASH.match(line)
                if match:
                    problems.append(f"company/looks.yaml:{number}: `{match.group(1)}:` is followed by an unquoted # "
                                    "(read as a YAML comment, so the value is empty): quote the hex, \"#RRGGBB\"")
            if yaml is None:
                notes.append("note: PyYAML is not installed: the YAML checks of company/looks.yaml were skipped")
            else:
                try:
                    data = yaml.safe_load(text)
                except yaml.YAMLError:
                    data = None
                    problems.append("company/looks.yaml is not valid YAML")
                else:
                    if not isinstance(data, dict) or data.get("schema") != "looks/1":
                        problems.append("company/looks.yaml has an unknown or missing schema (expected `schema: looks/1`)")
                    else:
                        avatars = root / "company" / "avatars"
                        check_entry("ceo", data.get("ceo"), (avatars / "ceo.png", "company/avatars/ceo.png"), problems)
                        check_entry("cos", data.get("cos"), (avatars / "cos.png", "company/avatars/cos.png"), problems)
                        departments = data.get("departments") or {}
                        if not isinstance(departments, dict):
                            problems.append("company/looks.yaml: departments is not a mapping")
                            departments = {}
                        known = department_ids(root)
                        for key, entry in departments.items():
                            label = f"departments.{key}"
                            if not isinstance(key, str) or not ID.match(key):
                                problems.append(f"company/looks.yaml: {label}: not a valid department id")
                                continue
                            if known is not None and key not in known:
                                problems.append(f"company/looks.yaml: {label}: no department {key} in org.yaml")
                            rel = f"company/avatars/departments/{key}.png"
                            check_entry(label, entry, (root / rel, rel), problems)
    for legacy in sorted(root.glob("departments/*/app-look.yaml")):
        problems.append(f"{legacy.relative_to(root)}: legacy look file still present (moved into company/looks.yaml by the migration)")
    return problems, notes


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else ".")
    if not root.is_dir():
        print("usage: python3 check-looks.py [hq-dir]", file=sys.stderr)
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
