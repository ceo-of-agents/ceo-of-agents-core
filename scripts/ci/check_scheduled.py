#!/usr/bin/env python3
"""Check scripts/scheduled_report.py and the instructions template against schemas/scheduled.md.

Rules:
- The parser accepts a valid report block at the start or the end of the
  message, with its line breaks or flattened to one line as a run log gives it,
  and prints it as JSON, and answers
  "no valid report" for an unknown, missing or duplicate key, a wrong order, a
  second block, a wrong outcome, a bad or too long value, an extra line in the
  block, or text on both sides of it.
- The report block in the schema and in templates/scheduled/instructions.md is
  the same text, with the parser's opening line and keys in order, and its
  limits are the parser's. The unfilled block is not a valid report.
- The record example in the schema has every field of scheduled/1 with a valid
  value, and both body sections. `why` is optional and comes after `title`.
- Records as the desktop app writes them are valid too, and their special values
  are in the schema.
- The schema and gates/default.md both name a new source to read as widening.
- The rule about a run's words is the same sentence in the schema and in the
  procedure, and the session-start skill and the close-org skill point to them.

Needs only the standard library.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import scheduled_report  # noqa: E402

SCRIPT = ROOT / "scripts" / "scheduled_report.py"
RULE = "The hq keeps facts and the chief of staff's own words, never sentences from a run."
FIELDS = ("schema", "title", "task_id", "owner", "status", "when", "timezone", "reads", "updates", "never",
          "if_unsure", "knows", "connectors", "approved", "approval", "instructions_version", "last_recorded_run")
SOURCE = "a new source to read"
GOOD = {
    "outcome": "done", "read": "12", "period": "2026-03-02 to 2026-03-09T08:00+01:00", "changed": "3",
    "skipped": "1", "unsure": "0", "marker": "2026-03-09T07:55", "where": "https://example.com/requests#new",
    "proposes": "none", "summary": "Added three new requests.",
}
APP_RECORD = """---
schema: scheduled/1
title: Unnamed task
task_id: trig_0000example
owner: cos
status: "on"
when: see the instructions
timezone: Europe/Rome
reads: see the instructions
updates: see the instructions
never: see the instructions
if_unsure: see the instructions
knows: instructions
connectors: not known
approved: 2026-03-02
approval: added in the app
instructions_version: 1
last_recorded_run: none
---

# Unnamed task

## Instructions

List the new requests.

## Results
"""
APP_ORG_RECORD = APP_RECORD.replace("knows: instructions", "knows: org").replace(
    "approval: added in the app", "approval: created in the app")
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def lines_of(values):
    return ["%s: %s" % (k, values[k]) for k in scheduled_report.KEYS if k in values]


def message(body, before="The full report.\n\n```\ncode\n```\n\n", after="\n"):
    return before + "\n".join(["```", scheduled_report.OPENING] + body + ["```"]) + after


def check_parser():
    report = scheduled_report.parse(message(lines_of(GOOD)))
    check(report is not None and report["read"] == 12 and report["summary"] == GOOD["summary"],
          "a valid report is not read")
    for name, text in [("CRLF", message(lines_of(GOOD)).replace("\n", "\r\n")),
                       ("no text above, trailing blank lines", message(lines_of(GOOD), before="", after="\n\n\n"))]:
        check(scheduled_report.parse(text) is not None, "good example rejected: " + name)

    good = lines_of(GOOD)
    bad = {
        "unknown key": message(good[:-1] + ["note: x", good[-1]]),
        "duplicate key": message(good + [good[-1]]),
        "duplicate replacing a key": message(good[:2] + [good[1]] + good[3:]),
        "missing key": message(good[:-1]),
        "wrong order": message([good[1], good[0]] + good[2:]),
        "extra blank line": message(good[:3] + [""] + good[3:]),
        "second block": message(good) + message(good, before=""),
        "text before and after the block": message(good, after="\nBye.\n"),
        "block first and again at the end": message(good, before="") + message(good),
        "no fence": "\n".join([scheduled_report.OPENING] + good),
        "nothing": "Done.",
    }
    for key, value in [("outcome", "ok"), ("read", "-1"), ("read", "3 items"), ("changed", "07"),
                       ("period", "last week"), ("period", "2026-13-01 to 2026-03-09"),
                       ("marker", "two words"), ("where", "http://example.com"),
                       ("where", "https://example.com/a) [x](https://example.org"),
                       ("where", "https://user@example.com/"), ("proposes", "p" * 201),
                       ("summary", "s" * 301), ("summary", ""), ("summary", "a\x1b[2Jb"), ("summary", " padded")]:
        bad["%s = %r" % (key, value[:40])] = message(lines_of(dict(GOOD, **{key: value})))
    for name, text in bad.items():
        check(scheduled_report.parse(text) is None, "bad example accepted: " + name)
    for key, value in [("proposes", "p" * 200), ("summary", "s" * 300), ("where", "none"), ("marker", "none")]:
        check(scheduled_report.parse(message(lines_of(dict(GOOD, **{key: value})))) is not None,
              "value at the limit rejected: " + key)

    check_places(good)

    def run(text):
        return subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True, timeout=30)

    done = run(message(good))
    check(done.returncode == 0 and json.loads(done.stdout or "{}").get("changed") == 3,
          "command line: valid report is not printed as JSON")
    done = run("Done.")
    check(done.returncode == 1 and done.stdout.strip() == "no valid report",
          "command line: missing report is not 'no valid report'")


def flat(text):
    """A message as a run log gives it: every run of whitespace is one space."""
    return " ".join(text.split())


def cut(text, size):
    return "%s\u2026 [+%d chars]" % (text[:size], len(text) - size)


def check_places(good):
    first = message(good, before="", after="\n\n# The full report\n\n```\ncode\n```\nMore.\n")
    last = message(good)
    whole = scheduled_report.parse(last)
    for name, text in [("first", first), ("first, blank lines before", "\n\n" + first),
                       ("flattened, alone", flat(message(good, before=""))),
                       ("flattened, first", flat(first)), ("flattened, last", flat(last)),
                       ("flattened, first, cut below the block", cut(flat(first), flat(first).index("# The") + 3))]:
        check(scheduled_report.parse(text) == whole, "good example rejected: " + name)

    def summary(value):
        return lines_of(dict(GOOD, summary=value))

    log = "tool_result: %s\nassistant: Done.\nresult: Done.\n" % flat(message(good, before=""))
    bad = {
        "flattened, text on both sides": flat(message(good, after="\nBye.\n")),
        "flattened, key in the summary": flat(message(summary("Found changed: 2 items."), before="")),
        "flattened, two openings": flat(message(good, before="") + message(good, before="")),
        "flattened, opening named below": flat(first + scheduled_report.OPENING),
        "flattened, cut inside the block": cut(flat(first), flat(first).index("summary: ") + 12),
        "flattened, block at the end cut": cut(flat(last), len(flat(last)) - 8),
        "flattened, unknown key": flat(message(good[:4] + ["note: x"] + good[4:], before="")),
        "flattened, missing key": flat(message(good[:-1], before="")),
        "flattened, wrong order": flat(message([good[1], good[0]] + good[2:], before="")),
        "flattened, empty value": flat(message(good[:8] + ["proposes: "] + good[9:], before="")),
        "flattened, no closing fence": flat("\n".join(["```", scheduled_report.OPENING] + good)),
        "fake block in a tool_result line of a log": log,
    }
    for name, text in bad.items():
        check(scheduled_report.parse(text) is None, "bad example accepted: " + name)


def block(text):
    """The fenced block of a file that opens with the report's opening line."""
    found = re.findall(r"^```\n(%s\n.*?)^```$" % re.escape(scheduled_report.OPENING), text, re.M | re.S)
    return found[0] if len(found) == 1 else None


def check_record(name, text):
    record = re.search(r"\A---\n(.*?)^---\n(.*)\Z", text, re.M | re.S)
    check(record is not None, "%s: no frontmatter" % name)
    if not record:
        return
    fields = dict(line.split(": ", 1) for line in record.group(1).splitlines())
    expected = FIELDS
    if "why" in fields:
        expected = FIELDS[:2] + ("why",) + FIELDS[2:]
        check(fields["why"] != "", "%s: empty why" % name)
    check(tuple(fields) == expected, "%s: fields differ from scheduled/1" % name)
    check(fields.get("schema") == "scheduled/1", "%s: schema" % name)
    check(fields.get("status") in ('"on"', "paused", "ended", "removed"), "%s: status" % name)
    check(fields.get("knows") in ("instructions", "org"), "%s: knows" % name)
    check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields.get("approved", "")) is not None, "%s: approved" % name)
    check(re.fullmatch(r"[1-9]\d*", fields.get("instructions_version", "")) is not None,
          "%s: instructions_version" % name)
    for heading in ("## Instructions", "## Results"):
        check(heading in record.group(2), "%s: no %s" % (name, heading))


def check_texts():
    schema = read("schemas/scheduled.md")
    template = read("templates/scheduled/instructions.md")
    procedure = read("skills/session-start/scheduled-results.md")
    in_schema, in_template = block(schema), block(template)
    check(in_schema is not None, "schemas/scheduled.md: no single report block")
    check(in_schema == in_template, "the report block of the template differs from the schema's")
    if in_schema:
        keys = tuple(line.split(":")[0] for line in in_schema.splitlines()[1:])
        check(keys == scheduled_report.KEYS, "the report block's keys differ from the parser's")
        check(" | ".join(scheduled_report.OUTCOMES) in in_schema, "the outcomes differ from the parser's")
        for limit in (scheduled_report.MAX_PROPOSES, scheduled_report.MAX_SUMMARY):
            check("at most %d characters" % limit in in_schema, "limit %d is not in the block" % limit)
        check(scheduled_report.parse("```\n%s```" % in_schema) is None, "the unfilled block reads as a report")

    for rel, text in [("schemas/scheduled.md", schema), ("scheduled-results.md", procedure)]:
        check(RULE in text, "%s: the rule about a run's words is missing or reworded" % rel)

    example = re.search(r"^```\n(---\n.*?)^```$", schema, re.M | re.S)
    check(example is not None, "schemas/scheduled.md: no record example")
    if example:
        check_record("record example", example.group(1))
        check("\nwhy: " in example.group(1), "record example: no why")
        check("\nknows: instructions\n" in example.group(1), "record example: knows must be instructions")
        check_record("record example without why", re.sub(r"(?m)^why: .*\n", "", example.group(1)))
    check_record("app record", APP_RECORD)
    check_record("app record that knows the org", APP_ORG_RECORD)
    for name in FIELDS + ("why",):
        check("| `%s` |" % name in schema, "schemas/scheduled.md: field %s is not in the table" % name)
    rows = {line.split("`")[1]: line for line in schema.splitlines() if line.startswith("| `")}
    for field, value in [("title", "Unnamed task"), ("connectors", "not known"),
                         ("approval", "added in the app"), ("approval", "approved in the app"),
                         ("approval", "created in the app"), ("approval", "withdrawn YYYY-MM-DD"),
                         ("knows", "instructions"), ("knows", "org"), ("why", "optional")]:
        found = value if value == "optional" else "`%s`" % value
        check(found in rows.get(field, ""), "schemas/scheduled.md: %s is not in the row of %s" % (value, field))
    check("`see the instructions`" in schema, "schemas/scheduled.md: see the instructions is not documented")

    wider = [line for line in schema.splitlines() if line.startswith("A wider task (")]
    check(len(wider) == 1 and SOURCE in wider[0], "schemas/scheduled.md: the wider task list lacks: " + SOURCE)
    row = [line for line in read("gates/default.md").splitlines() if line.startswith("| `schedule-task` |")]
    check(len(row) == 1 and SOURCE in row[0], "gates/default.md: the schedule-task row lacks: " + SOURCE)

    skill = read("skills/session-start/SKILL.md")
    check("skills/session-start/scheduled-results.md" in skill, "session-start does not point to the procedure")
    close = read("skills/close-org/SKILL.md")
    check("company/scheduled/" in close, "close-org does not handle scheduled tasks")
    check("RemoteTrigger" not in close.split("---")[1], "close-org must not pre-allow RemoteTrigger")


def main():
    check_parser()
    check_texts()
    for error in errors:
        print("error: " + error)
    print("scheduled tasks: %s" % ("%d problem(s)" % len(errors) if errors else "ok"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
