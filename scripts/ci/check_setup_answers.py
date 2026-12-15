#!/usr/bin/env python3
"""Check the setup answers format and its samples.

Validates the example in schemas/setup-answers.yaml and every
examples/setup-answers/*.yaml against the rules documented in the schema file
(which follow the questions of skills/init-fleet/SKILL.md): required keys,
allowed values, ids, level and purpose constraints, department rules for the
four ways to build them, gates, models, policy, repos and attribution, `later`
only where a question accepts it, and unknown keys. Without --file it also
checks that there is a sample for each purpose and for a holding, that the
README lists every sample, and that the samples together cover the documented
cases. With --file <path> it checks that one file only.
The rules live in scripts/setup_answers.py (standard library only); this script
loads the YAML and runs the coverage checks. Needs PyYAML.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from setup_answers import (  # noqa: E402,F401
    ABILITIES_ADD, ABILITIES_DROP, ADVISORY, AGENT_RE, ALWAYS_REQUIRED, CATALOG, DERIVE_EXAMPLES, EXPRESS_NOT_DECIDED,
    EXPRESS_REQUIRED, EXPRESS_STAGE, EXPRESS_SUGGESTED, FIXED_ABILITIES, GATES_FILE, GATE_TIERS, ID_RE, KEBAB_RE,
    LANG_RE, LATER_PATHS, NEVER_MOVE, PERSONAL_ONLY, PIN_RE, PROJECT_RE, PURPOSES, SLUG_RE, STAGES, TIERS, TOP_KEYS,
    Checker, catalog_entries, derive_org_id, expand_express, express_fill, gate_tiers, is_line, is_text, slug,
)

SCHEMA_FILE = ROOT / "schemas" / "setup-answers.yaml"
SAMPLES = ROOT / "examples" / "setup-answers"


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", key_node.start_mark)
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def load(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.load(handle, Loader=UniqueKeyLoader)


def check_file(path, label):
    try:
        doc = load(path)
    except (OSError, yaml.YAMLError) as exc:
        return [f"{label}: does not parse: {str(exc).splitlines()[0] if str(exc) else exc}"], []
    checker = Checker(doc, label)
    errors = checker.run()
    return errors, checker.warnings


def coverage(docs, samples_dir):
    """Checks across the samples: one per purpose and for a holding, listed in the README, documented cases covered."""
    errors = []
    label = "examples/setup-answers"
    by_kind = {}
    for name, doc in docs.items():
        org = doc.get("org") if isinstance(doc, dict) else None
        if isinstance(org, dict):
            kind = "holding" if org.get("level") == "holding" else org.get("purpose")
            by_kind.setdefault(kind, []).append(name)
    for kind in ("job", "product", "startup", "company", "personal", "holding"):
        if kind not in by_kind:
            errors.append(f"{label}: no sample for {'a holding' if kind == 'holding' else 'purpose ' + kind}")
    readme = samples_dir / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    for name in docs:
        if f"[{name}]({name})" not in text:
            errors.append(f"{label}/README.md: does not list {name} (one line per file)")

    def departments(doc):
        return [d for d in (doc.get("departments") or []) if isinstance(d, dict)]

    everything = [d for d in docs.values() if isinstance(d, dict)]
    ways = {
        "a catalog entry as it is": any(d.get("from") == "catalog" and "changes" not in d for doc in everything for d in departments(doc)),
        "a catalog entry with changes": any(d.get("from") == "catalog" and "changes" in d for doc in everything for d in departments(doc)),
        "a custom department": any(d.get("from") == "custom" for doc in everything for d in departments(doc)),
        "a brought-in agent or skill": any(d.get("from") == "own" for doc in everything for d in departments(doc)),
    }
    repos = [r for doc in everything if isinstance(doc.get("repos"), list) for r in doc["repos"] if isinstance(r, dict)]
    forms = [doc.get("attribution") for doc in everything]
    cases = dict(ways)
    cases.update({
        "a deferred (`later`) answer": any("later" in repr(doc) for doc in everything),
        "a planned repo (exists: false)": any(r.get("exists") is False for r in repos),
        "a protected repo": any(r.get("protected") is True for r in repos),
        "a roadmap board": any(isinstance(doc.get("roadmap"), dict) for doc in everything),
        "attribution default": "default" in forms,
        "attribution none": "none" in forms,
        "attribution with your own text": any(isinstance(f, dict) for f in forms),
        "employer rules for a job": any(isinstance(doc.get("employer_rules"), str) and doc["employer_rules"] not in ("none", "later") for doc in everything),
        "an existing system with a notes folder": any(isinstance(doc.get("existing"), dict) and doc["existing"].get("notes_path") not in (None, "none") for doc in everything),
        "a holding's policies repo path": any(isinstance(doc.get("policies_repo"), dict) and doc["policies_repo"].get("path") for doc in everything),
    })
    for case, covered in cases.items():
        if not covered:
            errors.append(f"{label}: no sample covers {case}")
    return errors


def express_coverage(docs):
    """The samples include an express file with `departments: suggested` and one with a list."""
    errors = []
    express = [d for d in docs.values() if isinstance(d, dict) and d.get("mode") == "express"]
    if not any(d.get("departments") == "suggested" for d in express):
        errors.append("examples/setup-answers: no express sample with `departments: suggested`")
    if not any(isinstance(d.get("departments"), list) for d in express):
        errors.append("examples/setup-answers: no express sample with a list of departments")
    return errors


def express_defaults_in_sync():
    """The express defaults in this script match the "Express path" text of the schema and the catalog table.

    The schema documents the defaults in comments (prose, not data), so this script keeps its own copy
    for expanding express files; this check fails when the copies differ.
    """
    errors = []
    text = SCHEMA_FILE.read_text(encoding="utf-8")
    flat = re.sub(r"\s*\n#\s*", " ", text)
    catalog_text = (ROOT / "catalog" / "README.md").read_text(encoding="utf-8").split("## Express suggested sets", 1)[-1]
    for purpose, ids in EXPRESS_SUGGESTED.items():
        ids = ", ".join(ids)
        # the schema lists each set on one line: `#     <purpose>  <id>, <id>`
        match = re.search(r"^#\s+%s\s+([a-z, -]+?)(?: \(plus [^)]*\))?\s*$" % purpose, text, re.M)
        if not match or match.group(1).strip() != ids:
            errors.append(f"schemas/setup-answers.yaml: express set of `{purpose}` does not match EXPRESS_SUGGESTED ({ids})")
        row = re.search(r"^\| `%s`[^|]*\|([^|]*)\|" % purpose, catalog_text, re.M)
        listed = re.findall(r"`([a-z-]+)`", row.group(1).split(";")[0].split("(")[0]) if row else None
        if listed != list(EXPRESS_SUGGESTED[purpose]):
            errors.append(f"catalog/README.md: express set of `{purpose}` does not match EXPRESS_SUGGESTED ({ids})")
    stage = re.search(r"about\.stage\s+(\w+); for purpose job: ([\w ]+); for personal: ([\w ]+)\n", text)
    if not stage or (stage.group(1), stage.group(2), stage.group(3)) != (
            "idea", EXPRESS_STAGE["job"], EXPRESS_STAGE["personal"]):
        errors.append("schemas/setup-answers.yaml: express `about.stage` default does not match EXPRESS_STAGE")
    if f'"{EXPRESS_NOT_DECIDED}"' not in flat.split("about.what, about.why", 1)[-1][:60]:
        errors.append("schemas/setup-answers.yaml: express `about.what`/`about.why` default does not match EXPRESS_NOT_DECIDED")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--file", help="check this one answers file only")
    args = parser.parse_args()
    errors = []
    warnings = []
    for name, want in DERIVE_EXAMPLES:
        if derive_org_id(name) != want:
            errors.append(f"derive_org_id({name!r}) gives {derive_org_id(name)!r}, expected {want!r}")
    if args.file:
        found, warned = check_file(Path(args.file), args.file)
        errors += found
        warnings += warned
        count = 1
    else:
        found, warned = check_file(SCHEMA_FILE, "schemas/setup-answers.yaml (example)")
        errors += found
        warnings += warned
        docs = {}
        paths = sorted(SAMPLES.glob("*.yaml")) if SAMPLES.is_dir() else []
        for path in paths:
            label = f"examples/setup-answers/{path.name}"
            found, warned = check_file(path, label)
            errors += found
            warnings += warned
            try:
                docs[path.name] = load(path)
            except (OSError, yaml.YAMLError):
                pass
        errors += coverage(docs, SAMPLES)
        errors += express_coverage(docs)
        errors += express_defaults_in_sync()
        count = 1 + len(paths)
    for error in errors:
        print(f"error: {error}")
    for warning in warnings:
        print(f"warning: {warning}")
    plural = "" if len(warnings) == 1 else "s"
    print(f"{count} answers file(s) checked; {len(errors)} errors; {len(warnings)} warning{plural}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
