#!/usr/bin/env python3
"""Check an hq's topic cards, their index and the period summaries file.

Usage: python3 check-threads.py [hq-dir] [--today YYYY-MM-DD] [--complete]
       python3 check-threads.py [hq-dir] --touched [--today YYYY-MM-DD]
       python3 check-threads.py --app-line "<session line>"
       (default hq-dir: the current directory; default today: the local date)

Reads company/threads/ and checks it against schemas/threads.md:
- every card (company/threads/<slug>.md, not README.md) is a valid thread/2
  card: schema line, title, line (one sentence on one line, at most 160
  characters, no codes), line_as_of, opened, updated, optional resumed_from,
  source, optional streams (the word `none` for a topic of no stream, or a list
  of distinct stream slugs, `[]` included, never one holding `none`; whether
  they exist is checked by check-streams.py, and so is a missing field on a
  changed card), the body sections in order, no "Still open" section, and none
  of the fields that are no longer written (state, closed, pending, theme);
- the index README.md lists every card once, under "## YYYY-MM" headings
  (month of `opened`) newest first, as "- [<title>](<slug>.md): <opened> to
  <updated>", with no state and no theme;
- company/threads/period-summaries.json, when present, is a valid periods/1
  file: known schema, keys that match the key regex, a single-line text of at
  most 100 characters (200 is the reader's hard limit) with no code, a
  `written` date, and entries only for closed periods that have at least one
  card whose `opened` date falls in them (none for open or empty periods);
- cost guard: a card over 400 words, and more than 40 topics started in one
  calendar month, are reported as warnings.
With --complete, a closed period with cards and no entry is a problem (use it
right after a migration). Without it, such periods are a note: the next session
start writes them.

Prints one line per problem, warning or note and a last line "verdict: ok" or
"verdict: N problem(s)". Changes nothing on disk and exits 0, except exit 2 when
the argument is not a directory. Needs only the standard library; with PyYAML
the card frontmatter is parsed as YAML, without it a flat "key: value" reader
is used. A missing company/threads/ is valid.

With --touched (run before the commit), checks only the cards that git reports as
changed or new in company/threads/: `updated` must be today and `line_as_of` must
not be older than `updated`, so a resumed topic is refreshed in the same turn
(schemas/threads.md, "Line rewrite rule"). A card whose only change against HEAD
is its `streams` field is not a touched topic: a merge or split of streams retags
old cards, and `updated` must not move them in the timeline. Same output and exit
code as above.

With --app-line, prints one line, "app guard: ok" or "app guard: update the app
first (app <version or unknown>, needs <min>)", and exits 0: an app session whose
line has no "(app X.Y.Z)", or a version below MIN_APP_VERSION, must not get
thread/2 cards (schemas/threads.md, "App version guard").

The numbers below must match schemas/threads.md; scripts/ci/check_threads.py
keeps them in sync and tests the rules on fixture hqs.
"""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml

    class _Loader(yaml.SafeLoader):
        """SafeLoader that leaves dates as strings, so a bad date is a finding, not a crash."""

    _Loader.yaml_implicit_resolvers = {
        key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
        for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
except ImportError:  # a flat "key: value" reader is used instead
    yaml = None

CARD_SCHEMA = "thread/2"
OLD_CARD_SCHEMA = "thread/1"
PERIODS_SCHEMA = "periods/1"
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?$")
KEY_RE = re.compile(r"^\d{4}(-W(0[1-9]|[1-4]\d|5[0-3])|-(0[1-9]|1[0-2])|-Q[1-4])?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INDEX_LINE_RE = re.compile(r"^- \[(.+)\]\(([a-z0-9-]+)\.md\): (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})$")
MONTH_HEADING_RE = re.compile(r"^## (\d{4}-(?:0[1-9]|1[0-2]))$")
# A pending code such as ACME-A12, ACME-D3 or ACME-T7, and a count of pending things.
CODE_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,9}-[ADT]\d+\b")
PENDING_COUNT_RE = re.compile(r"\b\d+\s+(?:pending|waiting|open\s+(?:items?|points?|threads?|topics?))\b", re.I)

TITLE_MAX = 80
LINE_MAX = 160
TEXT_TARGET = 100  # the writing target for a period summary
TEXT_HARD = 200  # what a reader accepts
CARD_MAX_WORDS = 400  # cost guard: a card over this is reported
MAX_NEW_TOPICS_PER_SESSION = 3  # cost guard
MAX_TOPICS_PER_MONTH = 40  # cost guard
MIN_APP_VERSION = "0.1.14"  # the first app that reads thread/2; schemas/threads.md, "App version guard"
APP_VERSION_RE = re.compile(r"^\[ceo-of-agents\] app session \(app (\d+(?:\.\d+){1,3})\)")
LEGACY_FIELDS = ("state", "closed", "pending", "theme")
SECTIONS = ["Summary", "Where it stands", "Branches", "Links"]
REQUIRED_SECTIONS = ["Summary", "Where it stands"]


def version_tuple(text):
    """'0.1.14' to (0, 1, 14), compared per part as numbers."""
    return tuple(int(part) for part in text.split("."))


def app_version(line):
    """The version in an app session line, or None."""
    found = APP_VERSION_RE.match(line.strip()) if line else None
    return found.group(1) if found else None


def thread2_allowed(line):
    """True when thread/2 may be written: a terminal session (line None), or an app
    session line whose version is at least MIN_APP_VERSION. No version: not allowed."""
    if line is None:
        return True
    version = app_version(line)
    return version is not None and version_tuple(version) >= version_tuple(MIN_APP_VERSION)


def app_guard_line(line):
    if thread2_allowed(line):
        return "app guard: ok"
    return f"app guard: update the app first (app {app_version(line) or 'unknown'}, needs {MIN_APP_VERSION})"


def parse_date(value):
    """A YYYY-MM-DD string or a date object to a date, or None."""
    if isinstance(value, dt.datetime):
        return None
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and DATE_RE.match(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def list_value(value):
    """A frontmatter list, or None. Without PyYAML "[a, b]" arrives as a string."""
    if isinstance(value, list):
        return value
    if yaml is None and isinstance(value, str) and value.startswith("[") and value.endswith("]"):
        items = re.findall(r""" *("[^"]*"|'[^']*'|[^,]+) *(?:,|$)""", value[1:-1])
        return [item.strip().strip("\"'") for item in items]
    return None


def unquote_value(value):
    """A quoted frontmatter value without PyYAML: a double-quoted one reads as JSON."""
    if value[0] == '"':
        try:
            return json.loads(value)
        except ValueError:
            pass
    return value[1:-1]


def split_card(text):
    """(frontmatter dict, body) or (None, text) when there is no readable frontmatter."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    block, body = text[4:end], text[end + 4:].lstrip("\n")
    if yaml is not None:
        try:
            data = yaml.load(block, Loader=_Loader)  # noqa: S506 (the loader is a SafeLoader)
        except yaml.YAMLError:
            return None, text
        return (data if isinstance(data, dict) else None), body
    data = {}
    for line in block.splitlines():
        if ": " in line or line.endswith(":"):
            key, _, value = line.partition(":")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = unquote_value(value)
            data[key.strip()] = value
    return data, body


def card_problems(slug, text):
    """Problems of one card as a thread/2 card, as a list of strings."""
    out = []
    front, body = split_card(text)
    if front is None:
        return ["no readable frontmatter"]
    schema = front.get("schema")
    if schema == OLD_CARD_SCHEMA:
        return [f"schema is {OLD_CARD_SCHEMA}: the card is not migrated to {CARD_SCHEMA}"]
    if schema != CARD_SCHEMA:
        return [f"schema is {schema!r}, expected {CARD_SCHEMA}"]
    title = front.get("title")
    if not isinstance(title, str) or not 1 <= len(title) <= TITLE_MAX or "\n" in title:
        out.append(f"title must be 1 to {TITLE_MAX} characters on one line")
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
    opened, updated = parse_date(front.get("opened")), parse_date(front.get("updated"))
    for field in ("line_as_of", "opened", "updated"):
        if parse_date(front.get(field)) is None:
            out.append(f"{field} must be a YYYY-MM-DD date")
    if opened and updated and updated < opened:
        out.append("updated is before opened")
    resumed = front.get("resumed_from")
    if resumed is not None and (not isinstance(resumed, str) or not SLUG_RE.match(resumed) or resumed == slug):
        out.append("resumed_from must be the slug of another topic")
    if "streams" in front and front["streams"] != "none":
        streams = list_value(front["streams"])
        if streams is not None and "none" in streams:
            out.append("a topic of no stream says 'streams: none', not a list holding none")
        elif streams is None or not all(isinstance(s, str) and SLUG_RE.match(s) for s in streams) or len(set(streams)) != len(streams):
            out.append("streams must be a list of distinct stream slugs, or 'none'")
    if front.get("source") not in ("chat", "backfill"):
        out.append("source must be chat or backfill")
    for field in LEGACY_FIELDS:
        if field in front:
            out.append(f"{field} is no longer written in {CARD_SCHEMA}")
    headings = [m.group(1).strip() for m in re.finditer(r"^## (.+)$", body, re.M)]
    if re.search(r"^# .+$", body, re.M) is None:
        out.append("no H1 with the title")
    elif isinstance(title, str) and not re.search(rf"^# {re.escape(title)}\s*$", body, re.M):
        out.append("the H1 differs from the title")
    if "Still open" in headings:
        out.append('the section "Still open" is dropped in thread/2')
    unknown = [h for h in headings if h not in SECTIONS and h != "Still open"]
    if unknown:
        out.append(f"unknown section(s): {', '.join(unknown)}")
    known = [h for h in headings if h in SECTIONS]
    for needed in REQUIRED_SECTIONS:
        if needed not in known:
            out.append(f'missing section "{needed}"')
    if known != sorted(known, key=SECTIONS.index):
        out.append("sections are not in the order Summary, Where it stands, Branches, Links")
    return out


def body_words(text):
    _, body = split_card(text)
    return len(body.split())


# Period helpers: keys are ISO week "YYYY-Www", month "YYYY-MM", quarter "YYYY-Qn", year "YYYY".

def period_keys(day):
    year, week, _ = day.isocalendar()
    return [f"{year}-W{week:02d}", f"{day.year}-{day.month:02d}", f"{day.year}-Q{(day.month - 1) // 3 + 1}", f"{day.year}"]


def month_end(year, month):
    first_next = dt.date(year + (month == 12), month % 12 + 1, 1)
    return first_next - dt.timedelta(days=1)


def period_end(key):
    """Last day of a period key, or None when the key names no real period."""
    try:
        year = int(key[:4])
        if "W" in key:
            return dt.date.fromisocalendar(year, int(key[6:]), 7)
        if "Q" in key:
            return month_end(year, int(key[6]) * 3)
        if len(key) == 7:
            return month_end(year, int(key[5:]))
        return dt.date(year, 12, 31)
    except ValueError:
        return None


def expected_keys(opened_dates, today):
    """Keys of the closed periods that hold at least one card opened in them."""
    keys = set()
    for day in opened_dates:
        for key in period_keys(day):
            end = period_end(key)
            if end is not None and end < today:
                keys.add(key)
    return keys


def periods_problems(text, opened_dates, today, complete=False):
    """(problems, notes) for the text of a period-summaries.json."""
    problems, notes = [], []
    try:
        data = json.loads(text)
    except ValueError as exc:
        return [f"period-summaries.json is not valid JSON: {exc}"], notes
    if not isinstance(data, dict) or data.get("schema") != PERIODS_SCHEMA:
        return [f"period-summaries.json: schema must be {PERIODS_SCHEMA}"], notes
    summaries = data.get("summaries")
    if not isinstance(summaries, dict):
        return ["period-summaries.json: summaries must be an object"], notes
    expected = expected_keys(opened_dates, today)
    for key, entry in summaries.items():
        where = f"period-summaries.json {key}"
        if not KEY_RE.match(key) or period_end(key) is None:
            problems.append(f"{where}: not a period key")
            continue
        if not isinstance(entry, dict):
            problems.append(f"{where}: the value must be an object")
            continue
        value = entry.get("text")
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{where}: text is missing or empty")
        else:
            if "\n" in value or "\r" in value:
                problems.append(f"{where}: text must be on a single line")
            if len(value) > TEXT_HARD:
                problems.append(f"{where}: text is {len(value)} characters, the hard limit is {TEXT_HARD}")
            elif len(value) > TEXT_TARGET:
                problems.append(f"{where}: text is {len(value)} characters, the target is at most {TEXT_TARGET}")
            if CODE_RE.search(value):
                problems.append(f"{where}: text holds a code")
            if PENDING_COUNT_RE.search(value):
                problems.append(f"{where}: text holds a pending count")
        if parse_date(entry.get("written")) is None:
            problems.append(f"{where}: written must be a YYYY-MM-DD date")
        if period_end(key) >= today:
            problems.append(f"{where}: the period is not closed yet, no entry is written for it")
        elif key not in expected:
            problems.append(f"{where}: no card was opened in this period, no entry is written for it")
    missing = sorted(expected - set(summaries))
    if missing:
        message = f"{len(missing)} closed period(s) with cards have no summary yet: {', '.join(missing)}"
        (problems if complete else notes).append(message)
    return problems, notes


def index_problems(text, cards):
    """Problems of the index; cards is {slug: (title, opened, updated)} as strings."""
    out = []
    listed = {}
    months, heading = [], None
    last_opened = None
    for raw in text.splitlines():
        line = raw.rstrip()
        match = MONTH_HEADING_RE.match(line)
        if match:
            heading, last_opened = match.group(1), None
            months.append(heading)
            continue
        if line.startswith("## "):
            out.append(f"index heading {line!r} is not '## YYYY-MM'")
            heading = None
            continue
        if not line.startswith("- "):
            continue
        if line == "- none":
            if cards:
                out.append("index says '- none' but there are cards")
            continue
        match = INDEX_LINE_RE.match(line)
        if not match:
            out.append(f"index line {line!r} does not follow '- [<title>](<slug>.md): <opened> to <updated>'")
            continue
        title, slug, opened, updated = match.groups()
        if heading is None:
            out.append(f"index line for {slug} is not under a '## YYYY-MM' heading")
        elif opened[:7] != heading:
            out.append(f"index line for {slug} is under {heading} but opened {opened}")
        if last_opened is not None and opened > last_opened:
            out.append(f"index: {slug} is not newest first within {heading}")
        last_opened = opened
        if slug in listed:
            out.append(f"index lists {slug} more than once")
        listed[slug] = (title, opened, updated)
    if months != sorted(months, reverse=True):
        out.append("index months are not newest first")
    for slug, info in cards.items():
        if slug not in listed:
            out.append(f"index does not list {slug}")
        elif listed[slug] != info:
            out.append(f"index line for {slug} differs from its card")
    for slug in listed:
        if slug not in cards:
            out.append(f"index lists {slug} but there is no such card")
    return out


def cost_guard_warnings(words, opened_dates, new_topics_in_session=None):
    """Warnings of the cost guard. words: {slug: word count}; opened_dates: date list."""
    out = []
    for slug, count in sorted(words.items()):
        if count > CARD_MAX_WORDS:
            out.append(f"{slug}: the card is {count} words, over {CARD_MAX_WORDS}")
    per_month = {}
    for day in opened_dates:
        per_month[f"{day.year}-{day.month:02d}"] = per_month.get(f"{day.year}-{day.month:02d}", 0) + 1
    for month, count in sorted(per_month.items()):
        if count > MAX_TOPICS_PER_MONTH:
            out.append(f"{count} topics were started in {month}, over {MAX_TOPICS_PER_MONTH}")
    if new_topics_in_session is not None and new_topics_in_session > MAX_NEW_TOPICS_PER_SESSION:
        out.append(f"{new_topics_in_session} new topics in one session, over {MAX_NEW_TOPICS_PER_SESSION}")
    return out


def check_dir(threads, today, complete=False):
    """(problems, warnings, notes) for a company/threads folder."""
    problems, warnings, notes = [], [], []
    if not threads.is_dir():
        return problems, warnings, ["no company/threads/: nothing to check"]
    cards, words, opened_dates = {}, {}, []
    for path in sorted(threads.glob("*.md")):
        if path.name == "README.md":
            continue
        slug = path.stem
        text = path.read_text(encoding="utf-8")
        if not SLUG_RE.match(slug):
            problems.append(f"{path.name}: the file name is not a valid slug")
        found = card_problems(slug, text)
        problems.extend(f"{path.name}: {item}" for item in found)
        front, _ = split_card(text)
        words[slug] = body_words(text)
        if front is not None:
            opened, updated = parse_date(front.get("opened")), parse_date(front.get("updated"))
            if opened:
                opened_dates.append(opened)
            if isinstance(front.get("title"), str) and opened and updated:
                cards[slug] = (front["title"], opened.isoformat(), updated.isoformat())
    readme = threads / "README.md"
    if readme.is_file():
        problems.extend(f"README.md: {item}" for item in index_problems(readme.read_text(encoding="utf-8"), cards))
    elif cards:
        problems.append("README.md: the index is missing")
    periods = threads / "period-summaries.json"
    if periods.is_file():
        more, more_notes = periods_problems(periods.read_text(encoding="utf-8"), opened_dates, today, complete)
        problems.extend(more)
        notes.extend(more_notes)
    elif complete and expected_keys(opened_dates, today):
        problems.append("period-summaries.json is missing")
    warnings.extend(cost_guard_warnings(words, opened_dates))
    return problems, warnings, notes


def only_streams_changed(root, name, front, body):
    """True when the card differs from HEAD in its `streams` field only. name is the
    path git status prints, from the repository root."""
    try:
        old = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{name}"],
                             capture_output=True, check=True).stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.CalledProcessError):
        return False
    old_front, old_body = split_card(old.replace("\r\n", "\n"))
    if old_front is None or old_body != body or old_front.get("streams") == front.get("streams"):
        return False
    return {k: v for k, v in old_front.items() if k != "streams"} == {k: v for k, v in front.items() if k != "streams"}


def touched_problems(root, today):
    """Problems of the cards git reports as changed or new under company/threads/.
    A touched card must have updated == today and line_as_of not before updated."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all", "--", "company/threads"],
            capture_output=True, text=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return [], ["not a git work tree: --touched checked nothing"]
    out = []
    for entry in result.stdout.splitlines():
        name = entry[3:].split(" -> ")[-1].strip().strip('"')
        path = root / name
        if not name.endswith(".md") or path.name == "README.md" or not path.is_file():
            continue
        front, body = split_card(path.read_text(encoding="utf-8"))
        if not front or only_streams_changed(root, name, front, body):
            continue
        updated, as_of = parse_date(front.get("updated")), parse_date(front.get("line_as_of"))
        if updated != today:
            out.append(f"{path.name}: the card changed but updated is {front.get('updated')}, not {today.isoformat()}")
        if updated and as_of and as_of < updated:
            out.append(f"{path.name}: line_as_of {as_of.isoformat()} is older than updated {updated.isoformat()}: rewrite the line")
    return out, []


def main(argv):
    today, complete, target, touched = dt.date.today(), False, ".", False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--complete":
            complete = True
        elif arg == "--touched":
            touched = True
        elif arg == "--app-line" and args:
            print(app_guard_line(args.pop(0)))
            return 0
        elif arg == "--today" and args:
            today = parse_date(args.pop(0))
            if today is None:
                print("usage: --today needs YYYY-MM-DD", file=sys.stderr)
                return 2
        else:
            target = arg
    root = Path(target)
    if not root.is_dir():
        print("usage: python3 check-threads.py [hq-dir] [--today YYYY-MM-DD] [--complete] [--touched] | --app-line LINE", file=sys.stderr)
        print(f"error: not a directory: {target}", file=sys.stderr)
        return 2
    problems, warnings, notes = check_dir(root / "company" / "threads", today, complete)
    if touched:
        more, more_notes = touched_problems(root, today)
        problems.extend(more)
        notes.extend(more_notes)
    for item in problems:
        print(f"problem: {item}")
    for item in warnings:
        print(f"warning: {item}")
    for item in notes:
        print(f"note: {item}")
    print("verdict: ok" if not problems else f"verdict: {len(problems)} problem(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
