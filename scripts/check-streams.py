#!/usr/bin/env python3
"""Check an hq's streams, their index and the items that name them.

Usage: python3 check-streams.py [hq-dir] [--base <git ref>] [--today YYYY-MM-DD]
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
that belong to no stream are counted in one note. Without git or a commit this is
a note and only the static checks run.

When a group of proposals is due it says so in a note; streams.py group gives
what the group needs.

group_plan() plans the groups of the waiting list ("Groups in the waiting
list"): the check only warns when they are out of date, and notes a group left
loose for the budget of company/state.md. streams.py writes them.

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
import importlib.util
import re
import subprocess
import sys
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
STATE_MAX = 8192  # bytes of company/state.md, schemas/boot-set.md

EVENT_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) (" + "|".join(KINDS) + r"): (.+?)(?: \(see ([^\s()]+)\))?$")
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
URGENCIES = ("low", "normal", "high")
# A generated head: nothing after the bold title but the due and since markers.
HEAD_RE = re.compile(r"^- (?P<code>[A-Za-z0-9]+-A\d+) \[(?P<urgency>high|normal|low)\] \{wait\}: \*\*(?P<title>[^*:]+)\*\*: "
                     r"(?:\(due (?P<due>[^()]*)\) )?\(since (?P<since>\d{4}-\d{2}-\d{2})\)\s*$")
MOVABLE_RE = re.compile(r"^- [A-Za-z0-9]+-[AD]\d+ \[(?:high|normal|low)\] \{(?:ok|do|decide)\}: ")
CHILD_RE = re.compile(r"^  - [A-Za-z0-9]+-[AD]\d+\b")
DUE_RE = re.compile(r"\(due ([^()]*)\) \(since ")
PERIOD_RE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?|-Q([1-4]))?$")
RANK_RE = re.compile(r"^- ([A-Za-z0-9]+-[ADT]\d+)( \(by (?:ceo|cos)\))?\s*$")
WAITING = "## Waiting on the CEO"
CHILD_MAX = 298  # characters of a line that two more spaces keep within 300
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
MINIMUM_RE = re.compile(r"^Minimum app version for stream markers: `([^`]*)`", re.M)
VERSION_RE = re.compile(r"^\d+(?:\.\d+)+$")

USAGE = 'usage: python3 check-streams.py [hq-dir] [--base <git ref>] [--today YYYY-MM-DD] | --app-line "<line>"'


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
    """(streams, problems, warnings); streams: {slug: {title, status, merged_into, split_from, line_as_of, events, to_tag}}."""
    folder = root / "streams"
    streams, pages, problems, warnings, refused = {}, {}, [], [], {}
    if not folder.is_dir():
        return streams, problems, warnings
    for path in sorted(folder.iterdir()):
        if not path.is_dir() or path.name.startswith(".") or not any(path.iterdir()):  # git keeps no empty folder
            continue
        slug, where = path.name, f"streams/{path.name}"
        streams[slug] = {"title": None, "status": None, "merged_into": None, "split_from": None, "line_as_of": None, "events": [], "to_tag": []}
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
                streams[slug]["title"] = front.get("title")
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
    front end writes for a scheduled task, head that it has the shape of a group's head."""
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
        parts, scheduled = marker_of(line)
        items.append({"section": section, "code": code.group(1) if code else None, "line": number, "parts": parts,
                      "scheduled": scheduled, "head": bool(HEAD_RE.match(line))})
    return items


def marker_of(line):
    """(stream parts of the trailing marker, True on the line of a scheduled task)."""
    marker = MARKER_RE.search(line)
    parts = [p.strip() for p in marker.group(1).split(";")] if marker else []
    return ([p for p in parts if re.match(r"stream\b", p)],
            bool(marker and SCHEDULED_RE.search(line[:marker.start()])))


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
            if item["section"] != "open" or item["head"]:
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


def record_problems(root, streams):
    out, named = [], False
    pointed = pointed_paths(streams)
    for path in record_files(root):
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


def card_problems(root, streams):
    out, named = [], False
    for path in sorted((root / "company" / "threads").glob("*.md")):
        if path.name == "README.md":
            continue
        front, _ = split_card(read(path))
        for slug in (list_value((front or {}).get("streams")) or []):
            named = True
            if str(slug) not in streams:
                out.append(f"company/threads/{path.name}: unknown stream {slug}")
    return out, named


def line_warnings(root, streams):
    """Open streams whose line was checked before a linked topic card changed."""
    newest = {}
    for path in sorted((root / "company" / "threads").glob("*.md")):
        if path.name == "README.md":
            continue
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


def base_problems(root, ref, streams):
    """(problems, warnings, notes) of what changed since ref: items with a marker that
    left the lists with no new event, lost events, and outcomes with no stream."""
    before, unmarked, base_codes, still_open, codes_now, promoted = [], set(), set(), set(), set(), set()
    family = families(streams)
    for rel in ITEM_FILES:
        old = parse_items(git(root, "show", f"{ref}:./{rel}") or "")
        base_codes.update(i["code"] for i in old if i["code"])
        for item in old:
            if item["section"] == "open" and item["code"] and not item["head"]:
                slugs = list(filter(None, map(part_slug, item["parts"])))
                before.extend((slug, item["code"]) for slug in slugs)
                if not slugs:
                    unmarked.add(item["code"])
    for rel in ITEM_FILES:
        path = root / rel
        for item in parse_items(read(path)) if path.is_file() else []:
            if not item["code"]:
                continue
            codes_now.add(item["code"])
            if item["section"] == "open":
                still_open.add(item["code"])
                if item["code"] not in base_codes and not item["head"] and re.search(r"-[AD]\d+$", item["code"]):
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
    if (root / "streams").is_dir():
        known = set(base_files(root, ref, "decisions"))
        unfiled = {code for code in unmarked if code not in still_open}
        for path in record_files(root):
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


# Groups in the waiting list

def group_title(streams, slug):
    """The title of a stream's head: no '*' or ':', the slug when nothing is left."""
    title = streams[slug]["title"]
    title = " ".join(title.replace("*", "").replace(":", "").split()) if isinstance(title, str) else ""
    return title or slug


def member_of(streams, line):
    """The stream an item line belongs to (marker, else "## To tag"), or None."""
    parts, _ = marker_of(line)
    if parts:
        slug = part_slug(parts[0]) if len(parts) == 1 else None
        return resolve(streams, slug) if slug in streams else None
    code = ITEM_RE.match(line)
    found = {resolve(streams, s) for s, info in streams.items() if code and f"item:{code.group(1)}" in info["to_tag"]}
    return found.pop() if len(found) == 1 else None


def head_stream(streams, block):
    """The stream a block's top line is the head of, or None when it is no head."""
    head = HEAD_RE.match(block[0])
    if not head:
        return None
    kids = [member_of(streams, x[2:]) for x in block[1:] if CHILD_RE.match(x)]
    if kids and kids[0] and kids.count(kids[0]) == len(kids):
        return kids[0]
    found = {resolve(streams, s) for s in streams if group_title(streams, s) == head.group("title")}
    return min(found, key=lambda s: (streams[s]["status"] != "open", s not in kids, s)) if found else None


def due_end(value):
    """The last day of a due period, or None."""
    match = PERIOD_RE.match(value)
    if not match:
        return None
    year, month, day, quarter = match.groups()
    try:
        if day:
            return dt.date(int(year), int(month), int(day))
        month = int(month) if month else 3 * int(quarter or 4)
        return dt.date(int(year) + month // 12, month % 12 + 1, 1) - dt.timedelta(days=1)
    except ValueError:
        return None


def head_line(code, title, children, since, eol):
    """The head of these child lines: the highest urgency, the latest due date."""
    urgency, due, latest = "low", None, None
    for line in children:
        found = re.search(r"\[(high|normal|low)\]", line)
        urgency = max(urgency, found.group(1) if found else "normal", key=URGENCIES.index)
        dues = DUE_RE.findall(line)
        end = due_end(dues[-1]) if dues else None
        if end and (latest is None or end > latest):
            due, latest = dues[-1], end
    due = f"(due {due}) " if due else ""
    return f"- {code} [{urgency}] {{wait}}: **{title}**: {due}(since {since}){eol}"


def to_blocks(lines):
    """The lines of a section: a list item with the indented lines under it is a
    list of lines, anything else a string."""
    nodes, number = [], 0
    while number < len(lines):
        if not lines[number].startswith("- "):
            nodes.append(lines[number])
            number += 1
            continue
        end = number + 1
        for at in range(number + 1, len(lines)):
            if lines[at].strip():
                if lines[at][0] not in " \t":
                    break
                end = at + 1
        nodes.append(lines[number:end])
        number = end
    return nodes


def block_lines(nodes):
    return [x for node in nodes for x in ([node] if isinstance(node, str) else node)]


def heads_of(text):
    """{code: (title, child codes)} of the head-shaped lines of the waiting list."""
    out, lines = {}, text.split("\n")
    for node in to_blocks(lines):
        head = None if isinstance(node, str) else HEAD_RE.match(node[0])
        if head:
            codes = [ITEM_RE.match(x).group(1) for x in node[1:] if CHILD_RE.match(x)]
            out[head.group("code")] = (head.group("title"), codes)
    return out


def rank_plan(text, before, after, today):
    """pending-order.md after the groups changed; before and after are heads_of()."""
    front, _ = split_card(text)
    if (front or {}).get("schema") != "pending-order/1":
        return text
    lines = text.split("\n")

    def ranked():
        return {m.group(1): i for i, m in enumerate(map(RANK_RE.match, lines)) if m}

    for code, (_, children) in before.items():  # a head that goes: its children take its place
        at = ranked().get(code)
        if code in after or at is None:
            continue
        by, eol = RANK_RE.match(lines[at]).group(2) or "", "\r" if lines[at].endswith("\r") else ""
        lines[at:at + 1] = [f"- {x}{by}{eol}" for x in children if x not in ranked()]
    for code, (_, children) in after.items():
        found = sorted(i for c, i in ranked().items() if c in children)
        if not found:
            continue
        if code not in ranked():  # the head takes the place of its first ranked member
            first = found.pop(0)
            lines[first] = lines[first].replace(RANK_RE.match(lines[first]).group(1), code, 1)
        for at in reversed(found):
            del lines[at]
    if "\n".join(lines) == text:
        return text
    return re.sub(r"^(last_updated:[ \t]*)[^\r\n]*", rf"\g<1>{today.isoformat()}", "\n".join(lines), count=1, flags=re.M)


def group_plan(root, today):
    """({path: new text}, notes) that bring the groups of the waiting list up to
    date (schemas/stream.md, "Groups in the waiting list"). Writes nothing."""
    state = root / "company" / "state.md"
    if not (root / "streams").is_dir() or not state.is_file():
        return {}, []
    try:
        text = state.read_bytes().decode("utf-8")
    except (OSError, UnicodeError):
        return {}, []
    lines = text.split("\n")
    front_end = next((i for i, x in enumerate(lines[1:], 1) if x.rstrip() == "---"), 0)
    if lines[0].rstrip() != "---" or not front_end:
        return {}, []
    front = "\n".join(lines[1:front_end])
    org = re.search(r"""^org_id:[ \t]*["']?([A-Za-z0-9]+)["']?[ \t]*(?:#.*)?\r?$""", front, re.M)
    counter = [i for i in range(1, front_end) if re.match(r"next_action:[ \t]*\d+[ \t]*(?:#.*)?\r?$", lines[i])]
    at = [i for i, x in enumerate(lines) if x.rstrip() == WAITING]
    if not org or not counter or len(at) != 1:
        return {}, []
    counter, start = counter[0], at[0] + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    org, eol = org.group(1), "\r" if lines[at[0]].endswith("\r") else ""
    streams = check_streams_dir(root)[0]
    used = [int(n) for n in re.findall(rf"\b{org}-A(\d+)\b", text)]
    stored = int(re.search(r"\d+", lines[counter]).group())
    code_number = max([stored] + [n + 1 for n in used])
    nodes = to_blocks(lines[start:end])
    notes = []

    def is_open(slug):
        return slug in streams and streams[slug]["status"] == "open"

    def position(node):
        return next(i for i, x in enumerate(nodes) if x is node)

    def assemble():
        out = lines[:start] + block_lines(nodes) + lines[end:]
        if created:
            out[counter] = re.sub(r"\d+", str(code_number), out[counter], count=1)
        return "\n".join(out)

    def size():
        return len(assemble().encode("utf-8"))

    created = False

    # 1. Shrink.
    heads, blocked = {}, set()
    for node in [x for x in nodes if not isinstance(x, str)]:
        slug = head_stream(streams, node)
        if slug is None:
            continue
        if not all(CHILD_RE.match(x) for x in node[1:]):
            blocked.add(slug)  # hand-edited: left as it is
            continue
        keep = is_open(slug) and slug not in heads
        stay, leave = [], []
        for child in node[1:]:
            stays = keep and member_of(streams, child[2:]) == slug and not marker_of(child)[1]
            (stay if stays else leave).append(child)
        back = [[child[2:]] for child in leave]
        where = position(node)
        if keep:
            node[1:] = stay
            nodes[where + 1:where + 1] = back
            heads[slug] = node
        else:
            nodes[where:where + 1] = back

    def movable(node):
        if isinstance(node, str) or len(node) != 1 or not MOVABLE_RE.match(node[0]):
            return None
        line = node[0].rstrip("\r")
        marker = MARKER_RE.search(line)
        if not marker or not marker.group(0).startswith("(since ") or marker_of(line)[1] or len(line) > CHILD_MAX:
            return None
        slug = member_of(streams, line)
        return slug if is_open(slug) and slug not in blocked else None

    # 2. Refresh, 3. grow, 4. drop the groups of one; dropping one frees room, so go round again.
    limit = 0
    while True:
        for slug, head in heads.items():
            match = HEAD_RE.match(head[0])
            line = head_line(match.group("code"), group_title(streams, slug), head[1:], match.group("since"), eol)
            if line != head[0]:
                before, previous = size(), head[0]
                head[0] = line
                if before <= STATE_MAX < size():
                    head[0] = previous
        limit = limit or max(STATE_MAX, len(text.encode("utf-8")), size())  # an already larger file does not grow
        notes, loose = [], {}
        for node in nodes:
            slug = movable(node)
            if slug:
                loose.setdefault(slug, []).append(node)
        where = {slug: position(found[0]) for slug, found in loose.items()}
        for slug in sorted(loose, key=lambda s: min(where[s], position(heads[s]) if s in heads else where[s])):
            head, found = heads.get(slug), loose[slug]
            if head is None and len(found) < 2:
                continue
            children = (head[1:] if head else []) + [f"  {node[0]}" for node in found]
            old, was = list(nodes), (code_number, created)
            title = group_title(streams, slug)
            if head is None:
                code, since = f"{org}-A{code_number}", today.isoformat()
                code_number, created = code_number + 1, True
                new = []
                nodes[position(found[0])] = new
            else:
                match = HEAD_RE.match(head[0])
                code, since, new = match.group("code"), match.group("since"), head
            kept = list(new)
            new[:] = [head_line(code, title, children, since, eol)] + children
            nodes[:] = [x for x in nodes if not any(x is node for node in found)]
            if size() > limit:
                nodes[:], new[:], (code_number, created) = old, kept, was
                notes.append(f"the items of {title} stay loose: grouping them would put company/state.md "
                             f"over {STATE_MAX} bytes")
                continue
            heads[slug] = new
        single = [slug for slug, head in heads.items() if len(head) < 3]
        if not single:
            break
        for slug in single:
            head = heads.pop(slug)
            where_head = position(head)
            nodes[where_head:where_head + 1] = [[child[2:]] for child in head[1:]]
            if not any(not isinstance(x, str) for x in nodes):
                nodes.insert(where_head, [f"- none{eol}"])

    planned = assemble()
    if planned == text:
        return {}, notes
    changes = {"company/state.md": planned}
    order = root / "company" / "pending-order.md"
    if order.is_file():
        try:
            old = order.read_bytes().decode("utf-8")
        except (OSError, UnicodeError):
            old = None
        if old is not None:
            new = rank_plan(old, heads_of(text), heads_of(planned), today)
            if new != old:
                changes["company/pending-order.md"] = new
    return changes, notes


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
    for path in sorted((root / "company" / "threads").glob("*.md")):
        if path.name == "README.md":
            continue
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
    due = due_note(root, streams, today)
    if due:
        notes.append(due)
    changes, loose = group_plan(root, today)
    if changes:
        warnings.append("the groups of the waiting list are out of date: run streams.py index")
    notes.extend(loose)
    return problems, warnings, notes


def report(root, ref, today=None):
    """(lines to print, error). ref is the base ref asked for."""
    ref, note, error = base_commit(root, ref)
    if error:
        return [], error
    problems, warnings, notes = check_hq(root, ref, today)
    if note and "no streams/: nothing to check" not in notes:
        notes.append(note)
    lines = [f"problem: {x}" for x in problems] + [f"warning: {x}" for x in warnings]
    lines += [f"note: {x}" for x in notes]
    lines.append("verdict: ok" if not problems else f"verdict: {len(problems)} problem(s)")
    return lines, None


def main(argv):
    target, ref, today = ".", "HEAD", None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--app-line" and args:
            print(app_guard_line(args.pop(0), minimum_version()))
            return 0
        if arg == "--base" and args:
            ref = args.pop(0)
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
    lines, error = report(root, ref, today)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
