#!/usr/bin/env python3
"""Check scripts/scheduled_report.py and the instructions template against schemas/scheduled.md.

Rules:
- The parser accepts a valid report block and prints it as JSON, and answers
  "no valid report" for an unknown, missing or duplicate key, a wrong order, a
  second block, a wrong outcome, a bad or too long value, an extra line in the
  block, or text after it.
- The report block in the schema and in templates/scheduled/instructions.md is
  the same text, with the parser's opening line and keys in order, and its
  limits are the parser's. The unfilled block is not a valid report.
- The record example in the schema has every field of scheduled/1 with a valid
  value, and both body sections.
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
GOOD = {
    "outcome": "done", "read": "12", "period": "2026-03-02 to 2026-03-09T08:00+01:00", "changed": "3",
    "skipped": "1", "unsure": "0", "marker": "2026-03-09T07:55", "where": "https://example.com/requests#new",
    "proposes": "none", "summary": "Added three new requests.",
}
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
        "text after the block": message(good, after="\nBye.\n"),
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

    def run(text):
        return subprocess.run([sys.executable, str(SCRIPT)], input=text, capture_output=True, text=True, timeout=30)

    done = run(message(good))
    check(done.returncode == 0 and json.loads(done.stdout or "{}").get("changed") == 3,
          "command line: valid report is not printed as JSON")
    done = run("Done.")
    check(done.returncode == 1 and done.stdout.strip() == "no valid report",
          "command line: missing report is not 'no valid report'")


def block(text):
    """The fenced block of a file that opens with the report's opening line."""
    found = re.findall(r"^```\n(%s\n.*?)^```$" % re.escape(scheduled_report.OPENING), text, re.M | re.S)
    return found[0] if len(found) == 1 else None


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

    example = re.search(r"^```\n---\n(.*?)^---\n(.*?)^```$", schema, re.M | re.S)
    check(example is not None, "schemas/scheduled.md: no record example")
    if example:
        fields = dict(line.split(": ", 1) for line in example.group(1).splitlines())
        check(tuple(fields) == FIELDS, "record example: fields differ from scheduled/1")
        check(fields.get("schema") == "scheduled/1", "record example: schema")
        check(fields.get("status") in ('"on"', "paused", "ended", "removed"), "record example: status")
        check(fields.get("knows") == "instructions", "record example: knows must be instructions")
        check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields.get("approved", "")) is not None, "record example: approved")
        check(re.fullmatch(r"[1-9]\d*", fields.get("instructions_version", "")) is not None,
              "record example: instructions_version")
        for heading in ("## Instructions", "## Results"):
            check(heading in example.group(2), "record example: no %s" % heading)
        for name in FIELDS:
            check("| `%s` |" % name in schema, "schemas/scheduled.md: field %s is not in the table" % name)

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
