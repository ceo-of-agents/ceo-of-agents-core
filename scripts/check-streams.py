#!/usr/bin/env python3
"""Check an hq's streams, their index and the items that name them.

Usage: python3 check-streams.py [hq-dir] [--base <git ref>] [--today YYYY-MM-DD]
       python3 check-streams.py [hq-dir] --commit <base> <tip>
       python3 check-streams.py --app-line "<session line>"
       (default hq-dir: the current directory; default base: HEAD; default
       today: the local date)

Reads streams/ and checks it against schemas/stream.md:
- every streams/<slug>/ has a valid slug (never "none"), a valid stream/1 page
  and a valid diary (events.md);
- line_as_of is not older than the newest event;
- the index README.md has its "Last proposals" line, the sections Open, Closed
  and optionally Refused, and lists every stream once under its status;
- merged_into and split_from name another existing stream, and merged_into never
  loops;
- no event line is in two streams of one family (the streams connected by
  merged_into or split_from);
- a "stream <slug>" part in the since marker of an open item names one existing
  stream (closed is valid), and no other line carries it;
- the line of a scheduled task in company/state.md (", see company/scheduled/
  <slug>.md" right before its markers) has no stream part;
- a decision record with "- Stream: <slug>" names an existing stream and some
  diary points to the record ("- Stream: none" is valid);
- a topic card names only existing streams;
- state.md, when a stream has one, follows its format, has read no more events than
  the diary holds, and cites only events it has read; a note says when the state
  of an open stream is due for a rebuild (streams.py state);
- "## To tag", when a page has it, is its last section, not empty, and holds one
  "- topic:<slug>" or "- item:<code>" per line, each once; ids still listed
  there are counted in one note;
- a line checked before the last update of a topic card linked to its open
  stream is a warning;
- an index over its size cap is a warning.

It also compares the working tree with a commit (--base, default HEAD), event
line by event line. In a family, new lines are those in no diary of the base and
vanished lines are base lines of the family in no diary now; a moved event is
neither. Items that had a marker and are no longer open need more new lines than
vanished ones, unless their stream is closed now; a T item replaced by a new A or
D item is a promotion, not an outcome; more vanished than new lines means events
were lost. A new decision record without a Stream line is a warning; outcomes
that belong to no stream are counted in one note. A topic card new or changed
since the base that names no stream (no `streams` field, or one that is neither
a list nor `none`) is a warning; thread/1 cards, new backfill cards and cards
listed under "## To tag" are exempt. Without git or a commit this is a note and
only the static checks run.

With --commit, it compares two commits, never the working tree, and reports only
what base..tip changed: changed cards that name no stream, name an unknown one or
are newer than the line of their open stream; what the comparison above finds,
without its notes; and added decision records whose stream is unknown or has no
event pointing to them. A tip with no streams/ has nothing to report.

When a group of proposals is due it says so in a note; streams.py group gives
what the group needs.

Prints one line per problem, warning or note and a last line
"verdict: ok" or "verdict: N problem(s)". Changes nothing on disk and exits 0,
except exit 2 for a bad argument. Needs only the standard library; with PyYAML
the frontmatter is parsed as YAML.

With --app-line, prints one line and exits 0: whether markers may be written in
the session with that line (empty: a terminal session). The minimum app version
is read from schemas/stream.md, "App version guard", the only place that holds it.

The constants below must match the "Limits" table of schemas/stream.md, and
STATE_MAX the budget of company/state.md in schemas/boot-set.md;
scripts/ci/check_streams.py keeps them in sync and tests the rules.
"""
import datetime as dt
import hashlib
import importlib.util
import io
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.parse import unquote

_spec = importlib.util.spec_from_file_location("coa_check_threads", Path(__file__).resolve().parent / "check-threads.py")
threads = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(threads)

SLUG_RE, CODE_RE, PENDING_COUNT_RE = threads.SLUG_RE, threads.CODE_RE, threads.PENDING_COUNT_RE
split_card, parse_date, list_value = threads.split_card, threads.parse_date, threads.list_value
app_version, version_tuple = threads.app_version, threads.version_tuple

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "schemas" / "stream.md"
PAGE_SCHEMA = "stream/1"
STATE_SCHEMA = "stream-state/1"
STATE_SECTIONS = ("Summary", "Where it stands", "Open questions", "Marked items")
STATUSES = ("open", "closed")
SECTIONS = ("Open", "Closed")
KINDS = ("decision", "done", "delivery", "result", "position", "fact")
NEEDS_REFERENCE = ("decision", "fact")
# The "Limits" table of schemas/stream.md.
TITLE_WORDS = 4
TITLE_MAX = 60
QUESTION_MAX = 120
LINE_MAX = 160
ABOUT_MAX = 160
DONE_WHEN_MAX = 160
KEYWORDS_MAX = 8
KEYWORD_MAX = 40
EVENT_TEXT_MAX = 200
EVENT_LINE_MAX = 300
SLUG_MAX = 60
SLUG_AIM = 30
OPEN_FACTS = 5
OPEN_DAYS = 2
SOFT_OPEN = 12
PROPOSAL_DAYS = 7
SHOWN_FIRST = 30
WORD_MIN = 4
FIND_MAX = 3
OUT_BASE = 1000
OUT_PER_FACT = 40
UNFILED_DAYS = 30
UNFILED_MAX = 60
INDEX_MAX = 4096
SKILL_MAX = 5120
LIST_MAX = 61440
FIT_EVERY = 10
FIT_LAST = 10
CATCH_UP = 15
FIT_MISFITS = 4
STATE_FILE_MAX = 4096
STATE_LINE_MAX = 300
STATE_SUMMARY = 5
STATE_STANDS = 3
STATE_MARKED = 10
STATE_BEHIND = 5
STATE_MAX = 8192  # bytes of company/state.md, schemas/boot-set.md
# What --commit reads of the tip.
TIP_PATHS = ("streams", "company/threads", "company/state.md", "company/todo.md", "decisions")

EVENT_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) (" + "|".join(KINDS) + r"): (.+?)(?: \(see ([^\s()]+)\))?$")
CITED_RE = re.compile(r"(\d{4}-\d{2}-\d{2}) (" + "|".join(KINDS) + r")")
CITES_RE = re.compile(r"\((" + CITED_RE.pattern.replace("(", "(?:") + r"(?:, " + CITED_RE.pattern.replace("(", "(?:") + r")*)\)$")
MARKED_RE = re.compile(r"^.+ \([A-Za-z0-9]+-[ADT]\d+\)$")
OPEN_LINE_RE = re.compile(r"^- \[(.+?)\]\(([A-Za-z0-9_-]+)/stream\.md\): ([^|]+) \| ([^|]+) \| ([^|]+)$")
CLOSED_LINE_RE = re.compile(r"^- \[(.+?)\]\(([A-Za-z0-9_-]+)/stream\.md\)$")
REFUSED_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) (?:merge with (\S+)|split|reopen): \S.*$")
TAG_ID_RE = re.compile(r"^- (topic:" + SLUG_RE.pattern[1:-1] + r"|item:[A-Za-z0-9]+-[ADT]\d+)$")
EMPTY_TO_TAG = "the To tag section is empty: remove its heading"
INDEX_REFUSED_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) open: (\S.*)$")
LAST_RE = re.compile(r"^Last proposals: (none|\d{4}-\d{2}-\d{2})$")
ITEM_RE = re.compile(r"^(?:  )?- ([A-Za-z0-9]+-[ADT]\d+)\b")
# The since (or done) marker that ends an item line; only what may follow it is allowed after it.
MARKER_RE = re.compile(
    r"\((?:since|done) \d{4}-\d{2}-\d{2}((?:;[^;()]*)*)\)"
    r"(?:\s*\[escalate: holding\])?(?:;? history in \S+)?\s*$")
# What ends the text of the line a front end writes for a scheduled task, before its markers.
SCHEDULED_RE = re.compile(r", see company/scheduled/[^\s()/]+\.md(?: \(due [^()]*\))?\s*$")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
MINIMUM_RE = re.compile(r"^Minimum app version for stream markers: `([^`]*)`", re.M)
VERSION_RE = re.compile(r"^\d+(?:\.\d+)+$")

USAGE = ('usage: python3 check-streams.py [hq-dir] [--base <git ref>] [--today YYYY-MM-DD] '
         '| [hq-dir] --commit <base> <tip> | --app-line "<line>"')


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


# App version guard

def minimum_version(path=SCHEMA_FILE):
    """The minimum app version written in the schema; "unset" when there is none."""
    try:
        found = MINIMUM_RE.search(read(path))
    except OSError:
        return "unset"
    return found.group(1) if found and VERSION_RE.match(found.group(1)) else "unset"


def app_guard_line(line, minimum):
    """The answer for a session line (empty or None: a terminal session) and a minimum."""
    if not minimum or minimum == "unset":
        return "app guard: no markers yet (no released app reads them)"
    if not line:
        return "app guard: ok"
    version = app_version(line)
    if version is not None and version_tuple(version) >= version_tuple(minimum):
        return "app guard: ok"
    return f"app guard: update the app first (app {version or 'unknown'}, needs {minimum})"


# Pages, diaries, index

def title_problem(title):
    """What is wrong with a title as words, or None: it is a noun, never a question."""
    if len(title.split()) > TITLE_WORDS:
        return f"title must be 1 to {TITLE_WORDS} words"
    if title.rstrip().endswith(("?", "\uff1f", "\u061f")):
        return "title must not be a question"
    return None


def page_problems(text):
    """Problems of one stream.md, as a list of strings."""
    out = []
    front, body = split_card(text)
    if front is None:
        return ["no readable frontmatter"]
    if front.get("schema") != PAGE_SCHEMA:
        return [f"schema is {front.get('schema')!r}, expected {PAGE_SCHEMA}"]
    title = front.get("title")
    if not isinstance(title, str) or not 1 <= len(title) <= TITLE_MAX or "\n" in title:
        out.append(f"title must be 1 to {TITLE_MAX} characters on one line")
    elif title_problem(title):
        out.append(title_problem(title))
    if front.get("status") not in STATUSES:
        out.append(f"status must be {', '.join(STATUSES)}")
    line = front.get("line")
    if not isinstance(line, str) or not line.strip():
        out.append("line is missing or empty")
    else:
        if len(line) > LINE_MAX:
            out.append(f"line is {len(line)} characters, at most {LINE_MAX}")
        if "\n" in line or "\r" in line:
            out.append("line must be on a single line")
        if CODE_RE.search(line):
            out.append("line holds a code")
        if PENDING_COUNT_RE.search(line):
            out.append("line holds a pending count")
    words = keywords_of(front)
    if words is None or not 1 <= len(words) <= KEYWORDS_MAX:
        out.append(f"keywords must be a list of 1 to {KEYWORDS_MAX}")
    elif any(not w or len(w) > KEYWORD_MAX or "," in w or "\n" in w for w in words):
        out.append(f"each keyword must be 1 to {KEYWORD_MAX} characters with no commas")
    for field, limit, required in (("question", QUESTION_MAX, True), ("about", ABOUT_MAX, True),
                                   ("done_when", DONE_WHEN_MAX, False)):
        value = front.get(field)
        if not required and field not in front:
            continue
        if not isinstance(value, str) or not value.strip() or len(value) > limit or "\n" in value or "\r" in value:
            out.append(f"{field} must be 1 to {limit} characters on one line")
    for field, values in (("title", [title]), ("question", [front.get("question")]), ("about", [front.get("about")]),
                          ("keywords", words or [])):
        if any(isinstance(v, str) and "|" in v for v in values):
            out.append(f"{field} may not contain '|'")
    dates = {field: parse_date(front.get(field)) for field in ("line_as_of", "opened", "updated")}
    for field, value in dates.items():
        if value is None:
            out.append(f"{field} must be a YYYY-MM-DD date")
    if dates["updated"]:
        for field in ("opened", "line_as_of"):
            if dates[field] and dates["updated"] < dates[field]:
                out.append(f"updated is before {field}")
    closed = parse_date(front.get("closed"))
    if front.get("status") == "closed" and closed is None:
        out.append("a closed stream needs closed, a YYYY-MM-DD date")
    elif front.get("status") != "closed" and "closed" in front:
        out.append("closed is only for a closed stream")
    elif closed:
        if dates["opened"] and closed < dates["opened"]:
            out.append("closed is before opened")
        if dates["updated"] and closed > dates["updated"]:
            out.append("closed is after updated")
    for field in ("merged_into", "split_from"):
        if field in front and not (isinstance(front[field], str) and SLUG_RE.match(front[field])):
            out.append(f"{field} must be a stream slug")
    if "merged_into" in front and front.get("status") != "closed":
        out.append("merged_into is only for a closed stream")
    out.extend(refused_problems(body))
    out.extend(to_tag_problems(body))
    heading = re.search(r"^# (.+?)\s*$", body, re.M)
    if heading is None:
        out.append("no H1 with the title")
    elif isinstance(title, str) and heading.group(1) != title:
        out.append("the H1 differs from the title")
    return out


def refused_problems(body):
    """Problems of the "## Refused" section of a page."""
    out, headings, inside = [], [], False
    for line in body.splitlines():
        if line.startswith("## "):
            headings.append(line[3:].strip())
            inside = headings[-1] == "Refused"
        elif inside and line.strip():
            match = REFUSED_RE.match(line.rstrip())
            if not match or parse_date(match.group(1)) is None or (match.group(2) and not SLUG_RE.match(match.group(2))):
                out.append(f"Refused line {line!r} does not follow '- <YYYY-MM-DD> merge with <slug>: <words>' "
                           "or '- <YYYY-MM-DD> split|reopen: <words>'")
    if "Refused" in headings and "Links" in headings and headings.index("Refused") < headings.index("Links"):
        out.append("the Refused section comes after Links")
    return out


def refused_matches(body):
    """The well-formed lines under "## Refused" of a page, as regex matches."""
    section = re.split(r"^## Refused[ \t]*$", body, maxsplit=1, flags=re.M)
    if len(section) < 2:
        return []
    lines = re.split(r"^## ", section[1], maxsplit=1, flags=re.M)[0].splitlines()
    return [m for m in (REFUSED_RE.match(line.rstrip()) for line in lines) if m]


def is_to_tag(line):
    return line.startswith("## ") and line[3:].strip() == "To tag"


def to_tag_sections(body):
    """The lines of each "## To tag" section of a page, and whether another section follows one."""
    sections, inside, followed = [], False, False
    for line in body.splitlines():
        if line.startswith("## "):
            inside = is_to_tag(line)
            if inside:
                sections.append([])
            elif sections:
                followed = True
        elif inside and line.strip():
            sections[-1].append(line.rstrip())
    return sections, followed


def to_tag_ids(body):
    """The well-formed ids listed under "## To tag", once each, in order."""
    lines = [x for section in to_tag_sections(body)[0] for x in section]
    return list(dict.fromkeys(m.group(1) for m in map(TAG_ID_RE.match, lines) if m))


def to_tag_problems(body):
    """Problems of the "## To tag" section of a page."""
    sections, followed = to_tag_sections(body)
    if not sections:
        return []
    out = ["the To tag section appears more than once"] if len(sections) > 1 else []
    if followed:
        out.append("the To tag section is not the last one")
    seen = set()
    for section in sections:
        if not section:
            out.append(EMPTY_TO_TAG)
        for line in section:
            if not TAG_ID_RE.match(line):
                out.append(f"To tag line {line!r} is not '- topic:<slug>' or '- item:<code>'")
            elif line in seen:
                out.append(f"To tag line {line!r} is there twice")
            seen.add(line)
    return out


def keywords_of(front):
    words = list_value(front.get("keywords"))
    if words is None or any(w is None or isinstance(w, (list, dict)) for w in words):
        return None
    return [str(w) for w in words]


def reference_path(ref):
    """An hq path reference, decoded and without fragment; None for a URL."""
    if SCHEME_RE.match(ref):
        return None
    path = unquote(ref.split("#", 1)[0])
    while path.startswith("./"):
        path = path[2:]
    return path


def parse_events(text):
    """(events, problems). An event is {date, kind, text, ref, line, valid}; "valid"
    covers the format only, not whether the referenced file exists."""
    events, problems = [], []
    lines = text.splitlines()
    first = next((line for line in lines if line.strip()), "")
    if not first.startswith("# "):
        problems.append("no H1")
    previous, none_line = None, False
    for number, line in enumerate(lines, 1):
        if not line.startswith("- "):
            continue
        if line.rstrip() == "- none":
            none_line = True
            continue
        found = []
        match = EVENT_RE.match(line.rstrip())
        if not match:
            problems.append(f"line {number}: does not follow '- <YYYY-MM-DD> <kind>: <text> (see <reference>)'")
            continue
        day, kind, body, ref = match.groups()
        date = parse_date(day)
        if date is None:
            found.append(f"{day} is not a real date")
        else:
            if previous is not None and date > previous:
                found.append("not newest first")
            previous = date
        if len(body) > EVENT_TEXT_MAX:
            found.append(f"text is {len(body)} characters, at most {EVENT_TEXT_MAX}")
        if len(line) > EVENT_LINE_MAX:
            found.append(f"line is {len(line)} characters, at most {EVENT_LINE_MAX}")
        if CODE_RE.search(body):
            found.append("text holds a code")
        if ref is None:
            if "(see " in body and body.endswith(")"):
                found.append("the reference must be one path or URL, with spaces and parentheses percent-encoded")
            if kind in NEEDS_REFERENCE:
                found.append(f"a {kind} needs a reference")
        else:
            path = reference_path(ref)
            if path is not None and (path.startswith("/") or ".." in path.split("/")):
                found.append("the reference is not a path from the hq root")
            elif path is not None and path.startswith("inbox/"):
                found.append("the reference points into inbox/")
            if kind == "decision" and (path is None or not path.startswith("decisions/")):
                found.append("the reference of a decision must be a record under decisions/")
        problems.extend(f"line {number}: {item}" for item in found)
        events.append({"date": date, "kind": kind, "text": body, "ref": ref, "line": number, "raw": line.rstrip(),
                       "valid": not found})
    if none_line and events:
        problems.append("says '- none' but has events")
    return events, problems


# The derived state

def events_id(events):
    """The fingerprint of diary lines, newest first."""
    return hashlib.sha1("\n".join(e["raw"] for e in events).encode("utf-8")).hexdigest()[:8]


def split_state(text):
    """(frontmatter or None, {section: [texts of its list lines]}, problems of the shape)."""
    front, body = split_card(text)
    if front is None:
        return None, {}, ["no readable frontmatter"]
    out, sections, headings, name = [], {}, [], None
    if not re.search(r"^# \S", body, re.M):
        out.append("no H1")
    for line in body.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            headings.append(name)
            sections.setdefault(name, [])
        elif name and line.startswith("- "):
            sections[name].append(line[2:].rstrip())
        elif name and line.strip():
            out.append(f"{name}: {line!r} is not a list line")
    if tuple(headings) != STATE_SECTIONS:
        out.append(f"the sections must be {', '.join(STATE_SECTIONS)}, in this order")
    return front, sections, out


def watermark(front):
    """(events_read, events_id) of a state, or None when they are not valid."""
    count, ident = str(front.get("events_read")), str(front.get("events_id"))
    return (int(count), ident) if re.fullmatch(r"\d{1,6}", count) and re.fullmatch(r"[0-9a-f]{8}", ident) else None


def state_problems(text, events):
    """Problems of one state.md, as a list of strings; events are those of the diary."""
    front, sections, out = split_state(text)
    if front is None:
        return out
    if front.get("schema") != STATE_SCHEMA:
        return [f"schema is {front.get('schema')!r}, expected {STATE_SCHEMA}"]
    size = len(text.encode("utf-8"))
    if size > STATE_FILE_MAX:
        out.append(f"{size} bytes, at most {STATE_FILE_MAX}")
    if parse_date(front.get("as_of")) is None:
        out.append("as_of must be a YYYY-MM-DD date")
    mark = watermark(front)
    if mark is None:
        out.append("events_read must be a number and events_id 8 hexadecimal characters")
    elif mark[0] > len(events):
        out.append(f"events_read is {mark[0]} but the diary has {len(events)} events: rebuild it")
    for name, limit in (("Summary", STATE_SUMMARY), ("Where it stands", STATE_STANDS), ("Open questions", None),
                        ("Marked items", STATE_MARKED)):
        lines = sections.get(name)
        if lines is None:
            continue
        optional = name in ("Open questions", "Marked items")
        if not lines or (not optional and "none" in lines):
            out.append(f"{name} is empty" + (": write '- none'" if optional else ""))
        if limit and len(lines) > limit:
            out.append(f"{name} has {len(lines)} lines, at most {limit}")
        for line in lines:
            if len(line) + 2 > STATE_LINE_MAX:
                out.append(f"{name}: a line is {len(line) + 2} characters, at most {STATE_LINE_MAX}")
            if name == "Marked items":
                if line != "none" and not MARKED_RE.match(line):
                    out.append(f"{name}: {line!r} is not '<title> (<code>)'")
            elif CODE_RE.search(line):
                out.append(f"{name}: a line holds a code")
    if mark and mark[0] and state_reads(mark, events):
        known = {(e["date"], e["kind"]) for e in events[len(events) - mark[0]:]}
        cited = sections.get("Summary", []) + sections.get("Where it stands", [])[1:]
        for line in cited + [x for x in sections.get("Open questions", []) if x != "none"]:
            found = CITES_RE.search(line)
            if not found:
                out.append(f"{line!r} does not end with its events, '(<YYYY-MM-DD> <kind>)'")
                continue
            for day, kind in CITED_RE.findall(found.group(1)):
                if (parse_date(day), kind) not in known:
                    out.append(f"it cites {day} {kind}, which is no event it has read")
    return out


def state_reads(mark, events):
    """Whether the oldest events of the diary are still the ones the state read."""
    count, ident = mark
    return count <= len(events) and events_id(events[len(events) - count:]) == ident


def state_status(text, events, line):
    """(kind, number of new events). kind: "none" (no state), "whole" (broken, or lines it read
    changed: only a rebuild from the whole diary is right), "behind", "line" (only the line of the
    page changed) or "current"."""
    if text is None:
        return "none", len(events)
    front, sections, broken = split_state(text)
    mark = watermark(front) if front is not None and not broken else None
    if mark is None or front.get("schema") != STATE_SCHEMA or not state_reads(mark, events):
        return "whole", len(events)
    if len(events) > mark[0]:
        return "behind", len(events) - mark[0]
    return ("current" if sections["Where it stands"][:1] == [line] else "line"), 0


def state_notes(streams):
    """Open streams whose state is due for a rebuild; one with no state is never due."""
    out = []
    for slug, info in sorted(streams.items()):
        kind, new = info.get("state") or ("none", 0)
        if info["status"] == "open" and (kind == "whole" or (kind == "behind" and new >= STATE_BEHIND)):
            why = f"{new} events behind" if kind == "behind" else "no longer built on its diary"
            out.append(f"streams/{slug}/state.md is {why}: streams.py state {slug}")
    return out


def missing_references(root, events):
    """Problems for hq paths that exist neither in the hq nor under archive/."""
    out = []
    for event in events:
        path = reference_path(event["ref"]) if event["ref"] else None
        if not path or path.startswith(("/", "private/", "inbox/")) or ".." in path.split("/"):
            continue
        if not (root / path).exists() and not (root / "archive" / path).exists():
            out.append(f"line {event['line']}: the reference {path} does not exist")
    return out


def split_index(text):
    """{intro, last, headings, sections: {name: [list lines]}, loose} of the index.
    last holds the values of the "Last proposals" lines above the first section."""
    parts = {"intro": [], "last": [], "headings": [], "sections": {}, "loose": []}
    section = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            section = line[3:]
            parts["headings"].append(section)
            parts["sections"].setdefault(section, [])
        elif section is None and line.startswith("Last proposals:"):
            match = LAST_RE.match(line)
            parts["last"].append(match.group(1) if match else line)
        elif section is None:
            (parts["loose"] if line.startswith("- ") else parts["intro"]).append(line)
        elif line.startswith("- "):
            parts["sections"][section].append(line)
    return parts


def last_proposals(text):
    """The date of the last proposals, or None."""
    values = split_index(text)["last"]
    return parse_date(values[0]) if values else None


def index_problems(text, pages):
    """Problems of the index; pages is {slug: (title, status, question, about, keywords) or None}."""
    parts = split_index(text)
    out = [f"index line {line!r} is not under a section" for line in parts["loose"]]
    listed = {}
    last = parts["last"]
    if len(last) != 1 or not (last[0] == "none" or parse_date(last[0])):
        out.append("index needs one line 'Last proposals: none' or 'Last proposals: <YYYY-MM-DD>' above the sections")
    names = list(SECTIONS)
    if parts["headings"] not in (names, names + ["Refused"]):
        out.append(f"index sections must be {', '.join('## ' + s for s in names)} and optionally ## Refused, in this order")
    for line in parts["sections"].get("Refused", ()):
        match = INDEX_REFUSED_RE.match(line)
        if not match or parse_date(match.group(1)) is None:
            out.append(f"index Refused line {line!r} does not follow '- <YYYY-MM-DD> open: <subject words>'")
    for name, lines in parts["sections"].items():
        if name == "Refused":
            continue
        if not lines:
            out.append(f"index section {name} is empty: write '- none'")
        elif "- none" in lines and len(lines) > 1:
            out.append(f"index section {name} says '- none' and lists lines")
        for line in lines:
            if line == "- none":
                continue
            match = (CLOSED_LINE_RE if name == "Closed" else OPEN_LINE_RE).match(line)
            if not match:
                shape = "- [<title>](<slug>/stream.md)" + ("" if name == "Closed" else ": <question> | <about> | <keyword>, <keyword>")
                out.append(f"index line {line!r} does not follow '{shape}'")
                continue
            title, slug = match.group(1), match.group(2)
            if slug in listed:
                out.append(f"index lists {slug} more than once")
            rest = None if name == "Closed" else (match.group(3), match.group(4), [w.strip() for w in match.group(5).split(",")])
            listed[slug] = (title, name, rest)
    for slug, info in pages.items():
        if slug not in listed:
            out.append(f"index does not list {slug}")
            continue
        if info is None:
            continue
        title, status, question, about, words = info
        got_title, got_section, rest = listed[slug]
        if got_title != title:
            out.append(f"index title of {slug} differs from its page")
        if status in STATUSES and got_section != status.capitalize():
            out.append(f"index lists {slug} under {got_section} but its status is {status}")
        if rest is None:
            continue
        if isinstance(question, str) and rest[0] != question:
            out.append(f"index question of {slug} differs from its page")
        if isinstance(about, str) and rest[1] != about:
            out.append(f"index about of {slug} differs from its page")
        if words is not None and rest[2] != words:
            out.append(f"index keywords of {slug} differ from its page")
    for slug in listed:
        if slug not in pages:
            out.append(f"index lists {slug} but there is no such stream")
    return out


def resolve(streams, slug):
    """The stream a slug reads as, following merged_into; stops at a loop or an unknown slug."""
    seen = {slug}
    while slug in streams:
        target = streams[slug]["merged_into"]
        if target not in streams or target in seen:
            break
        seen.add(target)
        slug = target
    return slug


def families(streams):
    """{slug: frozenset of the slugs connected to it by merged_into or split_from}."""
    group = {slug: {slug} for slug in streams}
    for slug, info in streams.items():
        for other in (info["merged_into"], info["split_from"]):
            if other in streams and group[other] is not group[slug]:
                joined = group[slug] | group[other]
                for member in joined:
                    group[member] = joined
    return {slug: frozenset(members) for slug, members in group.items()}


def link_problems(streams, refused):
    out = []
    for slug, info in sorted(streams.items()):
        where = f"streams/{slug}/stream.md"
        for field in ("merged_into", "split_from"):
            if info[field] == slug:
                out.append(f"{where}: {field} names its own stream")
            elif info[field] and info[field] not in streams:
                out.append(f"{where}: {field} names an unknown stream {info[field]}")
        current, seen = info["merged_into"], set()
        while current in streams and current not in seen and current != slug:
            seen.add(current)
            current = streams[current]["merged_into"]
        if current == slug and info["merged_into"] != slug:
            out.append(f"{where}: merged_into loops")
        for other in refused.get(slug, ()):
            if other == slug or other not in streams:
                out.append(f"{where}: a Refused line names an unknown stream or its own: {other}")
    return out


def duplicate_problems(streams):
    out = []
    for members in sorted(set(families(streams).values()), key=sorted):
        seen = {}
        for slug in sorted(members):
            for line in {e["raw"] for e in streams[slug]["events"]}:
                seen.setdefault(line, []).append(slug)
        for line, slugs in sorted(seen.items()):
            if len(slugs) > 1:
                out.append(f"the same event is in {' and '.join(slugs)}: {line!r}")
    return out


def check_streams_dir(root):
    """(streams, problems, warnings); streams: {slug: {status, merged_into, split_from, line_as_of, events, to_tag}}."""
    folder = root / "streams"
    streams, pages, problems, warnings, refused = {}, {}, [], [], {}
    if not folder.is_dir():
        return streams, problems, warnings
    for path in sorted(folder.iterdir()):
        if not path.is_dir() or path.name.startswith(".") or not any(path.iterdir()):  # git keeps no empty folder
            continue
        slug, where = path.name, f"streams/{path.name}"
        streams[slug] = {"status": None, "merged_into": None, "split_from": None, "line_as_of": None, "events": [], "to_tag": []}
        pages[slug] = None
        if not SLUG_RE.match(slug) or slug == "none":
            problems.append(f"{where}: the folder name is not a valid slug")
        page, diary = path / "stream.md", path / "events.md"
        line_as_of = None
        if not page.is_file():
            problems.append(f"{where}/stream.md is missing")
        else:
            text = read(page)
            problems.extend(f"{where}/stream.md: {item}" for item in page_problems(text))
            front, body = split_card(text)
            if front is not None:
                streams[slug]["status"] = front.get("status")
                for field in ("merged_into", "split_from"):
                    value = front.get(field)
                    if isinstance(value, str) and SLUG_RE.match(value):
                        streams[slug][field] = value
                refused[slug] = [m.group(2) for m in refused_matches(body) if m.group(2)]
                streams[slug]["to_tag"] = to_tag_ids(body)
                line_as_of = streams[slug]["line_as_of"] = parse_date(front.get("line_as_of"))
                pages[slug] = (front.get("title"), front.get("status"), front.get("question"), front.get("about"),
                               keywords_of(front))
        if not diary.is_file():
            problems.append(f"{where}/events.md is missing")
            continue
        events, found = parse_events(read(diary))
        streams[slug]["events"] = events
        problems.extend(f"{where}/events.md: {item}" for item in found + missing_references(root, events))
        newest = max((e["date"] for e in events if e["date"]), default=None)
        if line_as_of and newest and line_as_of < newest:
            problems.append(f"{where}/stream.md: line_as_of {line_as_of} is older than the newest event {newest}: check the line")
        state = path / "state.md"
        if state.is_file():
            text = read(state)
            problems.extend(f"{where}/state.md: {item}" for item in state_problems(text, events))
            front = split_card(read(page))[0] if page.is_file() else None
            streams[slug]["state"] = state_status(text, events, (front or {}).get("line"))
    problems.extend(link_problems(streams, refused))
    problems.extend(duplicate_problems(streams))
    index = folder / "README.md"
    if index.is_file():
        problems.extend(f"streams/README.md: {item}" for item in index_problems(read(index), pages))
    elif pages:
        problems.append("streams/README.md: the index is missing")
    if index.is_file() and index.stat().st_size > INDEX_MAX:
        warnings.append(f"streams/README.md is {index.stat().st_size} bytes, over {INDEX_MAX}: shorten about or keywords")
    return streams, problems, warnings


# Items, decision records, topic cards

def parse_items(text):
    """Item lines of the sections that matter: {section, code, line, parts}. section
    is "open" (Waiting on the CEO, todo Open), "decisions" (Open decisions) or "done";
    parts are the stream parts of the trailing marker, scheduled says the line is one a
    front end writes for a scheduled task."""
    items, section = [], None
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            name = line[3:].strip()
            if name in ("Waiting on the CEO", "Open"):
                section = "open"
            elif name == "Open decisions":
                section = "decisions"
            else:
                section = "done" if name.startswith("Done") else None
            continue
        if section is None or not (line.startswith("- ") or line.startswith("  - ")):
            continue
        code = ITEM_RE.match(line)
        marker = MARKER_RE.search(line)
        parts = [p.strip() for p in marker.group(1).split(";")] if marker else []
        parts = [p for p in parts if re.match(r"stream\b", p)]
        items.append({"section": section, "code": code.group(1) if code else None, "line": number, "parts": parts,
                      "scheduled": bool(marker and SCHEDULED_RE.search(line[:marker.start()]))})
    return items


def part_slug(part):
    """The slug of a "stream <slug>" part, or None when it is not one."""
    words = part.split()
    return words[1] if len(words) == 2 and words[0] == "stream" and SLUG_RE.match(words[1]) else None


ITEM_FILES = ("company/state.md", "company/todo.md")


def filed_items(streams, texts):
    """{item: slugs}: the open items that carry the marker of an existing stream or
    are listed under its "## To tag", merged streams followed. texts holds (path,
    text) of the item files; an item is its code, else (path, line)."""
    found, still_open = {}, set()
    for rel, text in texts:
        for item in parse_items(text):
            if item["section"] != "open":
                continue
            key = item["code"] or (rel, item["line"])
            still_open.add(key)
            for slug in filter(None, map(part_slug, item["parts"])):
                if slug in streams:
                    found.setdefault(key, set()).add(resolve(streams, slug))
    for slug, info in streams.items():
        for ident in info["to_tag"]:
            kind, _, value = ident.partition(":")
            if kind == "item" and value in still_open:
                found.setdefault(value, set()).add(resolve(streams, slug))
    return found


def marker_problems(root, streams):
    """(problems, True when any line names a stream)."""
    out, named = [], False
    for rel in ITEM_FILES:
        path = root / rel
        if not path.is_file():
            continue
        for item in parse_items(read(path)):
            if not item["parts"]:
                continue
            named = True
            where = f"{rel} line {item['line']}"
            if item["section"] != "open":
                out.append(f"{where}: a stream part belongs only to an open item")
                continue
            if item["scheduled"] and rel == "company/state.md":
                out.append(f"{where}: remove the stream part: the line belongs to a scheduled task")
                continue
            if len(item["parts"]) > 1:
                out.append(f"{where}: more than one stream on one item")
            for part in item["parts"]:
                slug = part_slug(part)
                if slug is None:
                    out.append(f"{where}: {part!r} is not 'stream <slug>' with a valid slug")
                elif slug not in streams:
                    out.append(f"{where}: unknown stream {slug}")
    return out, named


def record_header(path):
    return re.split(r"^## ", read(path), maxsplit=1, flags=re.M)[0]


def record_files(root):
    return sorted((root / "decisions").glob("[0-9][0-9][0-9][0-9]-*.md"))


def record_streams(header):
    """The values of the "- Stream:" lines of a record header."""
    return re.findall(r"^- Stream:[ \t]*(.*?)[ \t]*$", header, re.M)


def pointed_paths(streams):
    """The hq paths some diary points to."""
    return {reference_path(e["ref"]) for s in streams.values() for e in s["events"] if e["ref"]}


def record_problems(root, streams, only=None):
    """only: the hq paths of the records to check, all of them by default."""
    out, named = [], False
    pointed = pointed_paths(streams)
    for path in record_files(root):
        if only is not None and f"decisions/{path.name}" not in only:
            continue
        for value in record_streams(record_header(path)):
            if value == "none" or (value.startswith("<") and value.endswith(">")):
                continue  # no stream, or a template placeholder
            named = True
            rel = f"decisions/{path.name}"
            if not SLUG_RE.match(value):
                out.append(f"{rel}: {value!r} is not a valid stream slug")
            elif value not in streams:
                out.append(f"{rel}: unknown stream {value}")
            elif rel not in pointed:
                out.append(f"{rel}: no event in streams/{resolve(streams, value)}/events.md points to this record")
    return out, named


def topic_cards(root, only=None):
    """The topic card files; only: the file names to keep."""
    return [path for path in sorted((root / "company" / "threads").glob("*.md"))
            if path.name != "README.md" and (only is None or path.name in only)]


def card_problems(root, streams, only=None):
    out, named = [], False
    for path in topic_cards(root, only):
        front, _ = split_card(read(path))
        for slug in (list_value((front or {}).get("streams")) or []):
            named = True
            if str(slug) not in streams:
                out.append(f"company/threads/{path.name}: unknown stream {slug}")
    return out, named


def line_warnings(root, streams, only=None):
    """Open streams whose line was checked before a linked topic card changed."""
    newest = {}
    for path in topic_cards(root, only):
        front, _ = split_card(read(path))
        updated = parse_date((front or {}).get("updated"))
        for value in (list_value((front or {}).get("streams")) or []) if updated else []:
            slug = resolve(streams, str(value))
            if slug in streams and (slug not in newest or updated > newest[slug][0]):
                newest[slug] = (updated, path.name)
    out = []
    for slug, (updated, name) in sorted(newest.items()):
        checked = streams[slug]["line_as_of"]
        if streams[slug]["status"] == "open" and checked and checked < updated:
            out.append(f"streams/{slug}/stream.md: line_as_of {checked} is older than company/threads/{name} "
                       f"({updated}): check the line, then streams.py line {slug}")
    return out


# Comparison with the base commit

def git(root, *args):
    """Standard output of a git command in root, or None when it fails."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.decode("utf-8", errors="replace")


def base_commit(root, ref):
    """(ref to read or None, note, error)."""
    if (git(root, "rev-parse", "--is-inside-work-tree") or "").strip() != "true":
        return None, "not a git work tree: closed items were not compared", None
    if git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}") is None:
        return None, "no commit yet: closed items were not compared", None
    if git(root, "rev-parse", "--verify", "--quiet", ref + "^{commit}") is None:
        return None, None, f"--base: git cannot resolve {ref!r}"
    return ref, None, None


def base_files(root, ref, folder):
    """Paths under a folder of the hq in the base commit, relative to the hq."""
    return (git(root, "ls-tree", "-r", "--name-only", ref, "--", folder) or "").splitlines()


def changed_cards(root, ref, tip=None):
    """{file name: is new} of the topic cards added or modified since ref, in the
    commit tip or else in the working tree, untracked ones included."""
    folder = "company/threads"
    refs = [ref] if tip is None else [ref, tip]
    names = git(root, "diff", "--relative", "--name-only", "--no-renames", "-z", *refs, "--", folder) or ""
    if tip is None:
        names += git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", folder) or ""
    known = set(base_files(root, ref, folder))
    out = {}
    for rel in filter(None, names.split("\0")):
        parent, _, name = rel.rpartition("/")
        if parent == folder and name.endswith(".md") and name != "README.md":
            out[name] = rel not in known
    return out


def untagged_warnings(root, streams, cards):
    """One warning naming the changed cards (from changed_cards) that name no stream."""
    listed = {ident for info in streams.values() for ident in info["to_tag"]}
    names = []
    for path in topic_cards(root, cards):
        front = split_card(read(path))[0]
        if front is None or front.get("schema") == threads.OLD_CARD_SCHEMA:
            continue
        value = front.get("streams")
        if value == "none" or list_value(value) is not None or f"topic:{path.stem}" in listed:
            continue
        if cards[path.name] and front.get("source") == "backfill":
            continue
        names.append(f"company/threads/{path.name}")
    if not names:
        return []
    shown = 5
    more = f", +{len(names) - shown} more" if len(names) > shown else ""
    return [f"{len(names)} changed topic card(s) name no stream: {', '.join(names[:shown])}{more}: "
            "add 'streams: [<slug>]' or 'streams: none'"]


def base_problems(root, ref, streams, tree=None, tip=None, cards=None):
    """(problems, warnings, notes) of what changed since ref: items with a marker that
    left the lists with no new event, lost events, outcomes with no stream and changed
    topic cards that name none. root is where git reads; tree holds the files of the
    present state (root itself unless given) and tip is its commit, None for the
    working tree."""
    tree = tree or root
    before, unmarked, base_codes, still_open, codes_now, promoted = [], set(), set(), set(), set(), set()
    family = families(streams)
    for rel in ITEM_FILES:
        old = parse_items(git(root, "show", f"{ref}:./{rel}") or "")
        base_codes.update(i["code"] for i in old if i["code"])
        for item in old:
            if item["section"] == "open" and item["code"]:
                slugs = list(filter(None, map(part_slug, item["parts"])))
                before.extend((slug, item["code"]) for slug in slugs)
                if not slugs:
                    unmarked.add(item["code"])
    for rel in ITEM_FILES:
        path = tree / rel
        for item in parse_items(read(path)) if path.is_file() else []:
            if not item["code"]:
                continue
            codes_now.add(item["code"])
            if item["section"] == "open":
                still_open.add(item["code"])
                if item["code"] not in base_codes and re.search(r"-[AD]\d+$", item["code"]):
                    promoted.update(family[s] for s in map(part_slug, item["parts"]) if s in family)

    old_lines = {}
    for rel in base_files(root, ref, "streams"):
        parts = rel.split("/")
        if len(parts) == 3 and parts[2] == "events.md":
            events, _ = parse_events(git(root, "show", f"{ref}:./{rel}") or "")
            old_lines[parts[1]] = {e["raw"] for e in events if e["valid"]}
    all_before = set().union(*old_lines.values()) if old_lines else set()
    all_now = {e["raw"] for s in streams.values() for e in s["events"]}

    def changes(members):
        """(new lines, vanished lines) of a family."""
        new = {e["raw"] for s in members for e in streams[s]["events"] if e["valid"]} - all_before
        vanished = set().union(*(old_lines.get(s, set()) for s in members)) - all_now
        return len(new), len(vanished)

    out, gone, missing = [], {}, {}
    for slug, code in before:
        if code in still_open:
            continue
        if slug not in streams:
            missing.setdefault(slug, set()).add(code)
            continue
        target = resolve(streams, slug)
        if streams[target]["status"] == "closed":
            continue
        if re.search(r"-T\d+$", code) and code not in codes_now and family[slug] in promoted:
            continue
        gone.setdefault(family[slug], {})[code] = target
    for slug, codes in sorted(missing.items()):
        out.append(f"{', '.join(sorted(codes))} left the list and its stream {slug} no longer exists")
    for slug in sorted(set(old_lines) - set(streams)):
        lost = len(old_lines[slug] - all_now)
        if lost:
            out.append(f"events were lost: streams/{slug} is gone and {lost} of its lines are in no diary")
    for members in sorted(set(family.values()), key=sorted):
        new, vanished = changes(members)
        if vanished > new:
            names = ", ".join(f"streams/{s}" for s in sorted(members))
            out.append(f"events were lost: {names} lost {vanished} line(s) and gained {new}")
        codes = gone.get(members)
        if codes and new <= vanished:
            out.append(f"{', '.join(sorted(codes))} left the list with no new event: "
                       f"add the outcome to streams/{codes[min(codes)]}/events.md")

    warnings, notes = [], []
    if (tree / "streams").is_dir():
        cards = changed_cards(root, ref, tip) if cards is None else cards
        warnings.extend(untagged_warnings(tree, streams, cards))
        known = set(base_files(root, ref, "decisions"))
        unfiled = {code for code in unmarked if code not in still_open}
        for path in record_files(tree):
            rel = f"decisions/{path.name}"
            if rel in known:
                continue
            header = record_header(path)
            values = record_streams(header)
            if not values:
                warnings.append(f"{rel}: a new record needs '- Stream: <slug>' or '- Stream: none'")
            elif "none" in values:
                card = re.search(r"^- Card:[ \t]*(\S+)", header, re.M)
                unfiled.add(card.group(1) if card and card.group(1) != "none" else rel)
        if unfiled:
            notes.append(f"{len(unfiled)} outcome(s) since {ref} belong to no stream")
    return out, warnings, notes


# The weekly group

def card_filed(name, front, streams):
    """A topic card tagged with an existing stream, or listed under its "## To tag", is filed."""
    return (any(str(slug) in streams for slug in list_value(front.get("streams")) or [])
            or any(f"topic:{name}" in info["to_tag"] for info in streams.values()))


def unfiled_facts(root, streams, today):
    """(date, id, title) of the last UNFILED_DAYS days with no stream, newest first:
    records that name none and that no diary points to, topic cards no existing stream files."""
    since = today - dt.timedelta(days=UNFILED_DAYS)
    pointed = pointed_paths(streams)
    facts = []
    for path in record_files(root):
        header = record_header(path)
        if f"decisions/{path.name}" in pointed or any(v != "none" for v in record_streams(header)):
            continue
        heading = re.search(r"^# (?:\d{4}\. )?(.+?)\s*$", header, re.M)
        date = re.search(r"^- Date:[ \t]*(\S+)", header, re.M)
        facts.append((parse_date(date.group(1)) if date else None, f"decision:{path.name[:4]}",
                      heading.group(1) if heading else path.stem))
    for path in topic_cards(root):
        front, _ = split_card(read(path))
        if front and not card_filed(path.stem, front, streams):
            facts.append((parse_date(front.get("updated")), f"topic:{path.stem}", str(front.get("title") or path.stem)))
    return sorted((f for f in facts if f[0] and since <= f[0] <= today), reverse=True)


def due_note(root, streams, today):
    """The note that a group of proposals is due, or None."""
    if not (root / "streams").is_dir():
        return None
    index = root / "streams" / "README.md"
    last = last_proposals(read(index)) if index.is_file() else None
    if last is not None and (today - last).days < PROPOSAL_DAYS:
        return None
    if last is None and not streams and not unfiled_facts(root, streams, today):
        return None
    return f"a proposal group is due (last: {last or 'none'}): streams.py group"


def check_hq(root, ref, today=None):
    """(problems, warnings, notes); ref is the base commit or None."""
    today = today or dt.date.today()
    streams, problems, warnings = check_streams_dir(root)
    named = False
    for check in (marker_problems, record_problems, card_problems):
        found, any_named = check(root, streams)
        problems.extend(found)
        named = named or any_named
    warnings.extend(line_warnings(root, streams))
    notes = []
    if ref is not None:
        found, warned, noted = base_problems(root, ref, streams)
        problems.extend(found)
        warnings.extend(warned)
        notes.extend(noted)
    if not (root / "streams").is_dir() and not named and not problems:
        notes.append("no streams/: nothing to check")
    listed = sum(len(info["to_tag"]) for info in streams.values())
    if listed:
        notes.append(f'{listed} id(s) still listed under "## To tag": streams.py tag')
    notes.extend(state_notes(streams))
    due = due_note(root, streams, today)
    if due:
        notes.append(due)
    return problems, warnings, notes


def output_lines(problems, warnings, notes=()):
    lines = [f"problem: {x}" for x in problems] + [f"warning: {x}" for x in warnings]
    lines += [f"note: {x}" for x in notes]
    lines.append("verdict: ok" if not problems else f"verdict: {len(problems)} problem(s)")
    return lines


# What some commits changed

def materialise(root, tip, target):
    """Write the TIP_PATHS of the commit tip, as files of the hq, under target.
    False when git cannot give them."""
    found = git(root, "ls-tree", "--name-only", tip, "--", *TIP_PATHS)
    if not found:
        return found is not None
    try:
        data = subprocess.run(["git", "-C", str(root), "archive", "--format=tar", tip, "--", *found.splitlines()],
                              capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return False
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            parts = member.name.split("/")
            if not member.isfile() or member.name.startswith("/") or ".." in parts:
                continue
            path = target.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(member).read())
    return True


def commit_report(root, base, tip):
    """(lines to print, error) for what the commits base..tip changed."""
    for ref in (base, tip):
        if git(root, "rev-parse", "--verify", "--quiet", ref + "^{commit}") is None:
            return [], f"--commit: git cannot resolve {ref!r}"
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        if not materialise(root, tip, tree):
            return [], f"--commit: git cannot read {tip!r}"
        if not (tree / "streams").is_dir():
            return output_lines([], []), None
        streams = check_streams_dir(tree)[0]
        cards = changed_cards(root, base, tip)
        added = {f"decisions/{p.name}" for p in record_files(tree)} - set(base_files(root, base, "decisions"))
        problems = card_problems(tree, streams, cards)[0] + record_problems(tree, streams, added)[0]
        found, warnings, _ = base_problems(root, base, streams, tree, tip, cards)
        return output_lines(problems + found, line_warnings(tree, streams, cards) + warnings), None


def report(root, ref, today=None):
    """(lines to print, error). ref is the base ref asked for."""
    ref, note, error = base_commit(root, ref)
    if error:
        return [], error
    problems, warnings, notes = check_hq(root, ref, today)
    if note and "no streams/: nothing to check" not in notes:
        notes.append(note)
    return output_lines(problems, warnings, notes), None


def main(argv):
    target, ref, today, commits = ".", "HEAD", None, None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--app-line" and args:
            print(app_guard_line(args.pop(0), minimum_version()))
            return 0
        if arg == "--base" and args:
            ref = args.pop(0)
        elif arg == "--commit" and len(args) >= 2:
            commits = (args.pop(0), args.pop(0))
        elif arg == "--today" and args:
            today = parse_date(args.pop(0))
            if today is None:
                print("error: --today must be YYYY-MM-DD", file=sys.stderr)
                return 2
        elif arg.startswith("-"):
            print(USAGE, file=sys.stderr)
            return 2
        else:
            target = arg
    root = Path(target)
    if not root.is_dir():
        print(USAGE, file=sys.stderr)
        print(f"error: not a directory: {target}", file=sys.stderr)
        return 2
    if ref.startswith("-"):
        print(f"error: --base must be a git ref, not {ref!r}", file=sys.stderr)
        return 2
    if commits and any(x.startswith("-") for x in commits):
        print(f"error: --commit needs two git refs, not {' '.join(commits)!r}", file=sys.stderr)
        return 2
    lines, error = commit_report(root, *commits) if commits else report(root, ref, today)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
