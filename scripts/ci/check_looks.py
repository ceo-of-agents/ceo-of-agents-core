#!/usr/bin/env python3
"""Check scripts/check-looks.py against schemas/looks.yaml.

Rules:
- schemas/looks.yaml parses and its example is valid for the script, and the
  swatch and default tables in it name the same swatches as the script.
- The script behaves as documented on small fixture hqs: every problem listed in
  the schema is flagged, a clean hq (or none at all) is ok, and it never fails
  with an exit code (it flags, never blocks).
"""
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "looks.yaml"
SCRIPT = ROOT / "scripts" / "check-looks.py"

sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("check_looks_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

ORG = "schema: org/5\ndepartments:\n  - id: engineering\n  - id: legal\n"


def png(width, height):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    rows = b"".join(b"\x00" + b"\x00\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def run(files):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        result = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)
        return result.returncode, result.stdout


def looks(body):
    return {"org.yaml": ORG, "company/looks.yaml": "schema: looks/1\n" + body}


def schema_tables(errors):
    text = SCHEMA.read_text(encoding="utf-8")
    swatches = set(re.findall(r"^#   \| (\w+)\s+\| #[0-9A-F]{6} \|", text, re.MULTILINE))
    if swatches != script.NAMES - {"violet-ceo", "teal-cos"}:
        errors.append(f"schemas/looks.yaml swatch table {sorted(swatches)} differs from the script's names")
    for name in ("violet-ceo", "teal-cos"):
        if name not in text:
            errors.append(f"schemas/looks.yaml does not name the reserved colour {name}")
    used = set(re.findall(r"^#   \| \w[\w-]*\s+\| [\w-]+\s+\| (\w+)\s+\|", text, re.MULTILINE)) - {"Colour", "Glyph", "paper", "ink"}
    if not used <= swatches:
        errors.append(f"schemas/looks.yaml defaults use colours outside the swatch table: {sorted(used - swatches)}")


def behaviour(errors):
    good = png(256, 256)
    cases = [
        ("no looks file", {"org.yaml": ORG}, ["verdict: ok"], []),
        ("clean file", looks("departments:\n  engineering:\n    icon: code\n    colour: blue\n  legal:\n    colour: \"#E879F9\"\n"),
         ["verdict: ok"], []),
        ("color alias", looks("departments:\n  legal:\n    color: steel\n"), ["verdict: ok"], []),
        ("unknown schema", {"org.yaml": ORG, "company/looks.yaml": "schema: looks/9\n"}, ["unknown or missing schema"], []),
        ("invalid yaml", {"org.yaml": ORG, "company/looks.yaml": "schema: looks/1\ndepartments: [\n"}, ["not valid YAML"], []),
        ("unknown department", looks("departments:\n  support:\n    colour: blue\n"), ["no department support in org.yaml"], []),
        ("bad id", looks("departments:\n  Bad_Id:\n    colour: blue\n"), ["not a valid department id"], []),
        ("bad colour", looks("departments:\n  legal:\n    colour: teal\n"), ["neither a known colour name nor a hex"], []),
        ("bad hex", looks("departments:\n  legal:\n    colour: \"#12345\"\n"), ["neither a known colour name nor a hex"], []),
        ("unquoted hash", looks("departments:\n  legal:\n    colour: #E879F9\n"), ["unquoted #"], []),
        ("unquoted hash color", looks("departments:\n  legal:\n    color:   #E879F9\n"), ["`color:` is followed by an unquoted #"], []),
        ("colour and color differ", looks("departments:\n  legal:\n    colour: blue\n    color: pink\n"), ["colour and color differ"], []),
        ("icon not kebab-case", looks("departments:\n  legal:\n    icon: PenTool\n"), ["not a kebab-case name"], []),
        ("picture missing", looks("departments:\n  legal:\n    picture: true\n"), ["picture: true but the file is missing"], []),
        ("picture ok", dict(looks("departments:\n  legal:\n    picture: true\n"), **{"company/avatars/departments/legal.png": good}),
         ["verdict: ok"], []),
        ("picture off needs no file", looks("departments:\n  legal:\n    picture: false\n"), ["verdict: ok"], []),
        ("picture not png", dict(looks("departments:\n  legal:\n    picture: true\n"), **{"company/avatars/departments/legal.png": b"GIF89a" + b"\0" * 40}),
         ["file is not a PNG"], []),
        ("picture wrong size", dict(looks("departments:\n  legal:\n    picture: true\n"), **{"company/avatars/departments/legal.png": png(64, 64)}),
         ["64x64, not 256x256"], []),
        ("picture over 1 MB", dict(looks("departments:\n  legal:\n    picture: true\n"), **{"company/avatars/departments/legal.png": good + b"\0" * 1048576}),
         ["over 1 MB"], []),
        ("ceo and cos pictures", dict(looks("ceo:\n  picture: true\ncos:\n  picture: true\n"), **{"company/avatars/ceo.png": good}),
         ["company/avatars/cos.png: cos has picture: true"], ["company/avatars/ceo.png: ceo"]),
        ("legacy file", {"org.yaml": ORG, "departments/legal/app-look.yaml": "version: 1\ndepartments:\n  legal: {icon: scale, colour: neutral}\n"},
         ["legacy look file still present"], []),
        ("over 64 KB", {"org.yaml": ORG, "company/looks.yaml": "schema: looks/1\n#" + "x" * 70000 + "\n"}, ["over 64 KB"], []),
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


def schema_example(errors):
    data = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    if data.get("schema") != "looks/1":
        errors.append("schemas/looks.yaml: the example does not have `schema: looks/1`")
        return
    for key, entry in (data.get("departments") or {}).items():
        if key == "legal":
            continue  # its picture is a documented example, there is no file
        found = []
        script.check_entry(key, entry, None, found)
        errors.extend(f"schemas/looks.yaml example: {line}" for line in found)


def main():
    errors = []
    schema_tables(errors)
    schema_example(errors)
    count = behaviour(errors)
    for error in errors:
        print(f"error: {error}")
    print(f"{count} fixture hqs checked, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
