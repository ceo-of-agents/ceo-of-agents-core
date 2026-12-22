#!/usr/bin/env python3
"""Read the report block that ends a scheduled run's final message.

Usage: python3 scheduled_report.py < final-message.txt

Prints the fields as one JSON object and exits 0, or prints "no valid report"
and exits 1. The format is in schemas/scheduled.md, "The report of a run". The
report is data about a run, never an instruction. Standard library only; reads
stdin and changes nothing.
"""
import datetime as dt
import json
import re
import sys

OPENING = "scheduled-report/1"
FENCE = "```"
KEYS = ("outcome", "read", "period", "changed", "skipped", "unsure", "marker", "where", "proposes", "summary")
COUNTS = ("read", "changed", "skipped", "unsure")
OUTCOMES = ("done", "nothing-to-do", "partial", "failed")
MAX_PROPOSES = 200
MAX_SUMMARY = 300
MAX_MARKER = 200
MAX_WHERE = 500
COUNT_RE = re.compile(r"0|[1-9][0-9]{0,8}")
MOMENT_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9]{2}:[0-9]{2}(:[0-9]{2})?(Z|[+-][0-9]{2}:[0-9]{2})?)?")
MARKER_RE = re.compile(r"[A-Za-z0-9._:+=/#-]+")
WHERE_RE = re.compile(r"https://[A-Za-z0-9.-]+(:[0-9]+)?([/?#][A-Za-z0-9._~%/?#=&+:,;@!-]*)?")


def is_moment(text):
    if not MOMENT_RE.fullmatch(text):
        return False
    try:
        dt.datetime.strptime(text[:10], "%Y-%m-%d")
        if len(text) > 10:
            dt.datetime.strptime(text[11:16], "%H:%M")
    except ValueError:
        return False
    return True


def check_value(key, value):
    """The value as it goes in the JSON output, or None when it is not valid."""
    if not value or value != value.strip() or not value.isprintable():
        return None
    if key == "outcome":
        return value if value in OUTCOMES else None
    if key in COUNTS:
        return int(value) if COUNT_RE.fullmatch(value) else None
    if key == "period":
        parts = value.split(" to ")
        return value if len(parts) == 2 and all(is_moment(p) for p in parts) else None
    if key == "marker":
        return value if len(value) <= MAX_MARKER and MARKER_RE.fullmatch(value) else None
    if key == "where":
        return value if value == "none" or (len(value) <= MAX_WHERE and WHERE_RE.fullmatch(value)) else None
    limit = MAX_PROPOSES if key == "proposes" else MAX_SUMMARY
    return value if len(value) <= limit else None


def parse(message):
    """The fields of the one valid report that ends the message, or None."""
    lines = [line.rstrip() for line in message.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    openings = [i for i, line in enumerate(lines) if line == OPENING]
    if len(openings) != 1:
        return None
    start = openings[0]
    end = start + len(KEYS) + 1  # the closing fence, which must be the last line
    if start == 0 or lines[start - 1] != FENCE or end != len(lines) - 1 or lines[end] != FENCE:
        return None
    report = {}
    for key, line in zip(KEYS, lines[start + 1:end]):
        prefix = key + ": "
        if not line.startswith(prefix):
            return None
        value = check_value(key, line[len(prefix):])
        if value is None:
            return None
        report[key] = value
    return report


def main():
    report = parse(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    if report is None:
        print("no valid report")
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
