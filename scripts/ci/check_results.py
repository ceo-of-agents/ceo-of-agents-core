#!/usr/bin/env python3
"""Check the finished-result mark: schemas/results.md and the templates that state it.

Rules:
- Every row of the schema's "Examples" table has the validity the reference
  parser below gives it, with at least 6 valid and 8 invalid links.
- The schema's table of forms has its two rows: the link form for a session
  whose app line names coa:result, the plain form for any other session.
- The schema's front end section says that a result from an earlier turn is
  valid, and no longer asks that the file was written in that turn.
- The bullet in the template CLAUDE.md and the one in the template
  operating-model.md hold both forms and the condition on coa:result.
- No other line of the template CLAUDE.md repeats the forms.

Needs only the standard library.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "schemas/results.md"
CLAUDE = "templates/instance/CLAUDE.md"
MODEL = "templates/instance/operating-model.md"
LINK = re.compile(r"\[([^\[\]\n]{1,80})\]\(coa:result/([^\s()#?]+)\)")
BAD_PERCENT = re.compile(r"%(?![0-9A-Fa-f]{2})")
DRIVE = re.compile(r"[A-Za-z]:/")
SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
MIN_VALID, MIN_INVALID = 6, 8
FORMS = ("(coa:result/<path>)", "`Launch plan (<path>)`")
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def parse(text):
    """Return (title, path) for a valid result link, else None."""
    found = LINK.fullmatch(text)
    if not found or BAD_PERCENT.search(found.group(2)):
        return None
    title, path = found.group(1), unquote(found.group(2))
    if not title.strip() or "\\" in path or "\n" in path:
        return None
    if path.startswith("//") or path.endswith("/") or ".." in path.split("/"):
        return None
    if SCHEME.match(path) and not DRIVE.match(path):
        return None
    if title == path.split("/")[-1]:
        return None
    return title, path


def check_examples(schema):
    section = schema.split("\n## Examples\n")
    check(len(section) == 2, "%s: no single 'Examples' section" % SCHEMA)
    rows = re.findall(r"^\| `(.*)` \| (yes|no) \| (.+) \|$", section[-1], re.M)
    lines = [line for line in section[-1].splitlines() if line.startswith("| `")]
    check(len(rows) == len(lines), "%s: an example row is not '| `text` | yes or no | why |'" % SCHEMA)
    for text, valid, _why in rows:
        check((parse(text) is not None) == (valid == "yes"),
              "%s: the parser disagrees with 'Valid: %s' for %s" % (SCHEMA, valid, text))
    for wanted, least in (("yes", MIN_VALID), ("no", MIN_INVALID)):
        count = sum(1 for row in rows if row[1] == wanted)
        check(count >= least, "%s: %d examples with 'Valid: %s', at least %d wanted" % (SCHEMA, count, wanted, least))


def check_forms(schema):
    rows = dict(re.findall(r"^\| (.+?) \| `(.+)` \|$", schema, re.M))
    link = next((v for k, v in rows.items() if "names `coa:result`" in k), None)
    plain = rows.get("Any other session")
    parsed = parse(link) if link else None
    check(parsed is not None, "%s: no row with a valid link form for a session that names coa:result" % SCHEMA)
    check(plain is not None, "%s: no row for any other session" % SCHEMA)
    if parsed and plain:
        check(plain == "%s (%s)" % parsed, "%s: the two form rows do not name the same result" % SCHEMA)


def check_front_end(schema):
    section = schema.partition("\n## What a front end does\n")[2].partition("\n## ")[0]
    check("A result from an earlier turn is valid" in section,
          "%s: the front end section does not say that a result from an earlier turn is valid" % SCHEMA)
    check("written in that turn" not in schema,
          "%s: a result must not have to be written in that turn" % SCHEMA)


def bullet(rel, start):
    found = [line for line in read(rel).splitlines() if line.startswith(start)]
    check(len(found) == 1, "%s: no single bullet that starts '%s'" % (rel, start))
    return found[0] if len(found) == 1 else ""


def check_templates():
    for rel, start in ((CLAUDE, "- Name items by title"), (MODEL, "- **Finished results.**")):
        line = bullet(rel, start)
        for form in FORMS:
            check(form in line, "%s: the bullet lacks the form %s" % (rel, form))
        check(re.search(r"line names `coa:result`", line) is not None,
              "%s: the bullet lacks the condition on coa:result" % rel)
    others = [line for line in read(CLAUDE).splitlines() if not line.startswith("- Name items by title")]
    check(not any("coa:result" in line or FORMS[1] in line for line in others),
          "%s: the forms are repeated outside the 'Name items by title' bullet" % CLAUDE)


def main():
    schema = read(SCHEMA)
    check_examples(schema)
    check_forms(schema)
    check_front_end(schema)
    check_templates()
    for error in errors:
        print("error: " + error)
    print("finished results: %s" % ("%d problem(s)" % len(errors) if errors else "ok"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
