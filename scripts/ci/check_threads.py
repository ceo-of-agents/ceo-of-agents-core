#!/usr/bin/env python3
"""Check scripts/check-threads.py against schemas/threads.md.

Rules:
- The numbers and the key regex in the script (line length, card words, new
  topics per session, topics per month, period key regex) match the text of
  schemas/threads.md, and the card and period examples in the schema are valid.
- The files the plugin ships for the topic timeline follow the schema: the
  empty period summaries file, the threads index template, the wording in the
  instance CLAUDE.md and operating-model.md, the session-start step, and no
  leftover of thread/1 (states, "Still open", the 30 open threads and 5 new
  chapters limits) outside the schema's own compatibility notes.
- The fixture hqs in scripts/ci/fixtures/threads/: "before" holds thread/1 cards
  in the old index format, "after" is the same hq as the migration leaves it. The
  "after" hq passes the script with no problem and no warning, even with
  --complete; the cards keep title, opened, updated and source and lose state,
  theme, closed, pending and "Still open".
- App version guard: the minimum app version in the script matches the one
  number in schemas/threads.md (written once there), the migration note refers to
  the section "App version guard" and does not repeat the number, the function
  that decides if thread/2 may be written gives the right answer on terminal,
  no-version, lower, equal and higher versions, and --app-line prints its line.
- The script flags each problem on small in-memory cards, indexes and period
  files (schema, line, dates, legacy fields, key regex, text length and shape,
  codes, open and empty periods, missing entries), accepts an optional streams
  list of distinct slugs, with and without PyYAML, warns at the cost-guard limits
  (400 words, 3 new topics per session, 40 topics per month) and never blocks.
- Period summaries are written once: planning the missing entries on a complete
  file gives nothing.
An LLM step (the migration, the session-start step) cannot run here; the fixtures
and the validators pin down what its output must look like.
"""
import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "threads.md"
SCRIPT = ROOT / "scripts" / "check-threads.py"
FIXTURES = ROOT / "scripts" / "ci" / "fixtures" / "threads"
TODAY = dt.date(2026, 12, 14)  # a Monday: the fixtures are written for this day

spec = importlib.util.spec_from_file_location("check_threads_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

CHAPTER_BULLET_MAX = 700  # characters, in the instance CLAUDE.md template (boot-set budget)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


# The note is folded into the versioned migration at release; this phrase finds it there.
TOPIC_TIMELINE_SUBJECT = "chat topics without states, with a line and period summaries"


def topic_timeline_notes():
    """(relative path, text) of every place the topic timeline migration note lives."""
    found = []
    unreleased = ROOT / "migrations" / "unreleased" / "199-topic-timeline.md"
    if unreleased.is_file():
        found.append((unreleased.relative_to(ROOT).as_posix(), unreleased.read_text(encoding="utf-8")))
    for path in sorted((ROOT / "migrations").glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        if TOPIC_TIMELINE_SUBJECT in text.lower():
            found.append((path.relative_to(ROOT).as_posix(), text))
    return found


def card(**changes):
    """A valid thread/2 card; a changed field set to None is removed."""
    front = {"schema": "thread/2", "title": "Price for the beta",
             "line": "You are leaning towards a flat price.", "line_as_of": "2026-03-04",
             "opened": "2026-03-02", "updated": "2026-03-04", "source": "chat"}
    body = changes.pop("_body", None)
    for key, value in changes.items():
        if value is None:
            front.pop(key, None)
        else:
            front[key] = value
    lines = "".join(f"{key}: {value}\n" for key, value in front.items())
    default = ("\n# Price for the beta\n\n## Summary\nWe choose a price.\n\n"
               "## Where it stands\nFlat looks simplest.\n\n## Links\n- decisions/0007-beta-price.md\n")
    return f"---\n{lines}---\n" + (body if body is not None else default)


def with_body(body, **changes):
    text = card(**changes)
    return text[:text.index("\n# ")] + body


def schema_sync(errors):
    text = SCHEMA.read_text(encoding="utf-8")
    must = [
        (script.KEY_RE.pattern, "the period key regex"),
        ("At most 3 new topics per session", "the 3 new topics per session limit"),
        ("a session starts more than 3 new topics", "the 3 new topics cost-guard warning"),
        ("more than 40 topics were started in one calendar month", "the 40 topics per month warning"),
        ("a card goes over 400 words", "the 400 words warning"),
        ("1 to 160 characters", "the line length"),
        ("1 to 200 characters", "the period text hard limit"),
        ("at most 100 characters", "the period text target"),
        ("14 or more days of silence", "the 14 day rule"),
        ("`resumed_from`", "resumed_from"),
        ("`periods/1`", "the periods/1 schema"),
        ("company/threads/period-summaries.json", "the period summaries path"),
        ("`YYYY-Www`", "the week key form"),
    ]
    for fragment, what in must:
        if fragment not in text:
            errors.append(f"schemas/threads.md does not state {what}: {fragment!r}")
    if (script.TITLE_MAX, script.LINE_MAX, script.TEXT_TARGET, script.TEXT_HARD) != (80, 160, 100, 200):
        errors.append("check-threads.py length limits differ from schemas/threads.md (80, 160, 100, 200)")
    if (script.CARD_MAX_WORDS, script.MAX_NEW_TOPICS_PER_SESSION, script.MAX_TOPICS_PER_MONTH) != (400, 3, 40):
        errors.append("check-threads.py cost-guard limits differ from schemas/threads.md (400, 3, 40)")
    blocks = re.findall(r"```\n(---\nschema: thread/2.*?)```", text, re.S)
    if len(blocks) != 1:
        errors.append("schemas/threads.md: expected exactly one thread/2 card example")
    else:
        for item in script.card_problems("price-for-the-beta", blocks[0]):
            errors.append(f"schemas/threads.md card example: {item}")
    examples = re.findall(r"```json\n(.*?)```", text, re.S)
    if len(examples) != 1:
        errors.append("schemas/threads.md: expected exactly one periods/1 example")
    else:
        problems, _ = script.periods_problems(
            examples[0], [dt.date(2026, 12, 2), dt.date(2026, 11, 10)], dt.date(2027, 1, 5))
        errors.extend(f"schemas/threads.md periods example: {item}" for item in problems)


def app_guard_cases(errors):
    text = SCHEMA.read_text(encoding="utf-8")
    found = re.findall(r"Minimum app version for `thread/2`: `(\d+(?:\.\d+)+)`", text)
    if len(found) != 1:
        errors.append("schemas/threads.md: expected exactly one 'Minimum app version for `thread/2`' line")
        return
    minimum = found[0]
    if "## App version guard" not in text:
        errors.append("schemas/threads.md has no section 'App version guard'")
    if script.MIN_APP_VERSION != minimum:
        errors.append(f"check-threads.py MIN_APP_VERSION {script.MIN_APP_VERSION} differs from schemas/threads.md {minimum}")
    if text.count(minimum) != 1:
        errors.append(f"schemas/threads.md: the minimum app version {minimum} must appear exactly once")
    notes = topic_timeline_notes()
    if not notes:
        errors.append("migration note for the topic timeline (199) not found in migrations/unreleased/ or a versioned migration")
    for path, note in notes:
        if "App version guard" not in note:
            errors.append(f"{path}: migration note 199 does not refer to 'App version guard'")
        if minimum in note:
            errors.append(f"{path}: migration note 199 repeats the minimum app version")
    prefix = "[ceo-of-agents] app session"
    cases = [
        (None, True), (f"{prefix}: x", False), (f"{prefix} (app 0.1.13): x", False),
        (f"{prefix} (app 0.1.9): x", False), (f"{prefix} (app 0.1.14): x", True),
        (f"{prefix} (app 0.2.0): x", True), (f"{prefix} (app 1.0.0): x", True),
    ]
    for line, expected in cases:
        if script.MIN_APP_VERSION != "0.1.14":
            break  # the cases are written for 0.1.14; the sync check above covers a changed number
        if script.thread2_allowed(line) is not expected:
            errors.append(f"app guard: {line!r} should give {expected}")

    def run(*args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    result = run("--app-line", f"{prefix} (app 0.1.13): x")
    want = f"app guard: update the app first (app 0.1.13, needs {script.MIN_APP_VERSION})"
    if result.returncode != 0 or result.stdout.strip() != want:
        errors.append(f"cli --app-line (old app): {result.stdout!r}")
    result = run("--app-line", f"{prefix}: x")
    if result.returncode != 0 or "app unknown" not in result.stdout:
        errors.append(f"cli --app-line (no version): {result.stdout!r}")
    result = run("--app-line", f"{prefix} (app {script.MIN_APP_VERSION}): x")
    if result.returncode != 0 or result.stdout.strip() != "app guard: ok":
        errors.append(f"cli --app-line (new app): {result.stdout!r}")


def shipped_files(errors):
    empty = json.loads(read("templates/instance/company/threads/period-summaries.json"))
    if empty != {"schema": "periods/1", "summaries": {}}:
        errors.append("templates/instance/company/threads/period-summaries.json must be the empty periods/1 file")
    readme = read("templates/instance/company/threads/README.md")
    for fragment in ("## YYYY-MM", "<opened> to <updated>", "- none"):
        if fragment not in readme:
            errors.append(f"threads README template lacks {fragment!r}")
    for word in ("theme", "<state>", "state"):
        if re.search(rf"\b{re.escape(word)}\b", readme.replace("no state", "")):
            errors.append(f"threads README template still mentions {word!r}")

    claude = read("templates/instance/CLAUDE.md")
    bullets = [b for b in claude.splitlines() if b.startswith("- In an app session, when the subject of the chat changes")]
    if len(bullets) != 1:
        errors.append("templates/instance/CLAUDE.md: expected one chapter bullet (the subject of the chat changes)")
    elif len(bullets[0]) > CHAPTER_BULLET_MAX:
        errors.append(f"templates/instance/CLAUDE.md: the chapter bullet is {len(bullets[0])} characters, over {CHAPTER_BULLET_MAX} (boot-set budget)")
    elif "`line`" not in bullets[0] or "schemas/threads.md" not in bullets[0]:
        errors.append("templates/instance/CLAUDE.md: the chapter bullet must mention the line and schemas/threads.md")

    model = read("templates/instance/operating-model.md")
    start = model.find("## Chat chapters (app sessions)")
    section = model[start:model.find("\n## ", start + 1)] if start >= 0 else ""
    if not section:
        errors.append('templates/instance/operating-model.md: no section "Chat chapters (app sessions)"')
    for fragment in ("more than 3 new topics", "more than 40 topics", "400 words", "14 days", "period-summaries.json", "no state"):
        if section and fragment not in section.replace("has no state", "no state"):
            errors.append(f'operating-model.md "Chat chapters": lacks {fragment!r}')

    session = read("skills/session-start/SKILL.md")
    if "**Period summaries**" not in session:
        errors.append("skills/session-start/SKILL.md: no Period summaries step")
    for fragment in ("period-summaries.json", "periods/1", "at most 100 characters", "Once:", "Cost bound:", "same commit"):
        if fragment not in session:
            errors.append(f"skills/session-start/SKILL.md: the Period summaries step lacks {fragment!r}")
    if re.search(r"reopen|set to open|state: open", session.split("## Resume chapter")[1].split("## Rules")[0], re.I):
        errors.append("skills/session-start/SKILL.md: the resume section still reopens a card")

    state = read("schemas/state.md")
    for heading in ("### Language of CEO-facing lines", "### Voice of CEO-facing lines"):
        if heading not in state:
            errors.append(f"schemas/state.md lacks {heading}")
    if "Topic cards in `company/threads/`" not in state:
        errors.append("schemas/state.md: no fourth group for topic cards in the CEO-facing lines")
    if "thread/2" not in read("docs/design.md"):
        errors.append("docs/design.md does not list thread/2")


def no_leftovers(errors):
    """thread/1 states and the old limits are gone outside the schema's compatibility notes."""
    files = subprocess.run(["git", "ls-files", "-z", "--", "schemas", "skills", "templates", "docs", "README.md", "tips", "catalog"],
                           cwd=ROOT, check=True, capture_output=True, text=True).stdout.split("\0")
    patterns = {
        r"more than 30 (?:open )?threads|passes 30 open|30 open \(not closed\)": "the old 30 open threads limit",
        r"at most 5 new chapters|more than 5 chapters|adds more than 5": "the old 5 new chapters limit",
        r"closed (?:card|chapter) (?:is set to open|reopens)|reopens when you resume": "reopening a closed card",
        r"`state: (?:open|waiting|closed)`": "a thread state",
    }
    for rel in files:
        if not rel.endswith((".md", ".yaml", ".yml", ".json")):
            continue
        text = read(rel)
        for pattern, what in patterns.items():
            if re.search(pattern, text):
                errors.append(f"{rel}: still mentions {what}")
        if rel != "schemas/threads.md" and "thread/1" in text:
            errors.append(f"{rel}: still mentions thread/1")


def fixtures(errors):
    after = FIXTURES / "after" / "company" / "threads"
    before = FIXTURES / "before" / "company" / "threads"
    problems, warnings, notes = script.check_dir(after, TODAY, complete=True)
    for item in problems + warnings + notes:
        errors.append(f"fixture after: {item}")
    # The "before" hq is a thread/1 hq: old schema, old index, nothing written for periods.
    problems, _, _ = script.check_dir(before, TODAY, complete=True)
    if not any("thread/1" in item for item in problems):
        errors.append("fixture before: the script does not flag thread/1 cards")
    if not any("README.md" in item for item in problems):
        errors.append("fixture before: the script does not flag the old index format")
    old_front = {}
    for path in sorted(before.glob("*.md")):
        if path.name == "README.md":
            continue
        front, body = script.split_card(path.read_text(encoding="utf-8"))
        old_front[path.stem] = front
        if front.get("schema") != "thread/1" or front.get("state") not in ("open", "waiting", "closed") or not front.get("theme"):
            errors.append(f"fixture before/{path.name}: not a thread/1 card with state and theme")
        if "## Still open" not in body:
            errors.append(f"fixture before/{path.name}: has no 'Still open' section")
    # Migration: the same topics, same title, dates and source, no state; line_as_of is the card's updated date.
    after_cards = {p.stem for p in after.glob("*.md") if p.name != "README.md"}
    if after_cards != set(old_front):
        errors.append(f"fixture: card sets differ: {sorted(after_cards ^ set(old_front))}")
    for slug, old in old_front.items():
        new, body = script.split_card((after / f"{slug}.md").read_text(encoding="utf-8"))
        for field in ("title", "opened", "updated", "source"):
            if str(new.get(field)) != str(old.get(field)):
                errors.append(f"fixture {slug}: {field} changed by the migration")
        if str(new.get("line_as_of")) != str(old.get("updated")):
            errors.append(f"fixture {slug}: line_as_of is not the card's updated date")
        for field in script.LEGACY_FIELDS:
            if field in new:
                errors.append(f"fixture {slug}: {field} not removed")
        if "Still open" in body:
            errors.append(f"fixture {slug}: Still open not removed")
        if re.search(r"\bACME-", new.get("line", "")):
            errors.append(f"fixture {slug}: the line holds a code")
    # Periods: exactly one entry per closed period with cards, none for open or empty periods.
    opened = [script.parse_date(str(f["opened"])) for f in old_front.values()]
    expected = script.expected_keys(opened, TODAY)
    data = json.loads((after / "period-summaries.json").read_text(encoding="utf-8"))
    if set(data["summaries"]) != expected:
        errors.append(f"fixture periods: entries {sorted(data['summaries'])} differ from the closed periods with cards {sorted(expected)}")
    for open_key in ("2026-W51", "2026-12", "2026-Q4", "2026", "2026-W42"):
        if open_key in data["summaries"]:
            errors.append(f"fixture periods: {open_key} is open or empty and must have no entry")
    if len(data["summaries"]) > 70:
        errors.append("fixture periods: more than 70 entries")
    # Written once: nothing is planned on a complete file, and an emptied file plans every key.
    if expected - set(data["summaries"]):
        errors.append("fixture periods: a second run would write entries")
    if expected_after_removing(data, "2026-W45", opened) != {"2026-W45"}:
        errors.append("fixture periods: removing one entry must plan exactly that entry")


def expected_after_removing(data, key, opened):
    kept = {k for k in data["summaries"] if k != key}
    return script.expected_keys(opened, TODAY) - kept


def card_cases(errors):
    ok = script.card_problems("price-for-the-beta", card())
    if ok:
        errors.append(f"a valid card is flagged: {ok}")
    resumed = script.card_problems("start-again", card(resumed_from="price-for-the-beta"))
    if resumed:
        errors.append(f"a valid resumed_from is flagged: {resumed}")
    cases = [
        ("thread/1 schema", card(schema="thread/1"), "not migrated"),
        ("unknown schema", card(schema="thread/9"), "expected thread/2"),
        ("no frontmatter", "# Title\n", "no readable frontmatter"),
        ("missing line", card(line=None), "line is missing"),
        ("empty line", card(line="''"), "line is missing"),
        ("line over 160", card(line="x" * 161), "at most 160"),
        ("line with a code", card(line="You wait for ACME-A12."), "holds a code"),
        ("line with a pending count", card(line="You have 3 pending items."), "pending count"),
        ("missing line_as_of", card(line_as_of=None), "line_as_of"),
        ("bad line_as_of", card(line_as_of="2026-13-40"), "line_as_of"),
        ("bad opened", card(opened="soon"), "opened"),
        ("updated before opened", card(updated="2026-03-01"), "updated is before opened"),
        ("bad resumed_from", card(resumed_from="Not A Slug"), "resumed_from"),
        ("resumed from itself", card(resumed_from="price-for-the-beta"), "resumed_from"),
        ("bad source", card(source="web"), "source"),
        ("state written", card(state="open"), "state is no longer written"),
        ("closed written", card(closed="2026-03-04"), "closed is no longer written"),
        ("pending written", card(pending="[ACME-A12]"), "pending is no longer written"),
        ("theme written", card(theme="Second topic"), "theme is no longer written"),
        ("title over 80", card(title="t" * 81), "title must be"),
    ]
    for name, text, fragment in cases:
        found = script.card_problems("price-for-the-beta", text)
        if not any(fragment in item for item in found):
            errors.append(f"card case {name!r}: expected {fragment!r}, got {found}")
    bodies = [
        ("Still open section", "\n# Price for the beta\n\n## Summary\nA.\n\n## Where it stands\nB.\n\n## Still open\n- x\n", "Still open"),
        ("missing Where it stands", "\n# Price for the beta\n\n## Summary\nA.\n", "Where it stands"),
        ("sections out of order", "\n# Price for the beta\n\n## Where it stands\nB.\n\n## Summary\nA.\n", "order"),
        ("unknown section", "\n# Price for the beta\n\n## Summary\nA.\n\n## Where it stands\nB.\n\n## Notes\nx\n", "unknown section"),
        ("H1 differs", "\n# Another title\n\n## Summary\nA.\n\n## Where it stands\nB.\n", "H1 differs"),
        ("no H1", "\n## Summary\nA.\n\n## Where it stands\nB.\n", "no H1"),
    ]
    for name, body, fragment in bodies:
        found = script.card_problems("price-for-the-beta", with_body(body))
        if not any(fragment in item for item in found):
            errors.append(f"card body case {name!r}: expected {fragment!r}, got {found}")
    optional = "\n# Price for the beta\n\n## Summary\nA.\n\n## Where it stands\nB.\n\n## Branches\n- option: x. Outcome: dropped.\n\n## Links\n- y\n"
    if script.card_problems("price-for-the-beta", with_body(optional)):
        errors.append("a card with the optional Branches section is flagged")


def streams_field_cases(errors):
    """The optional streams field: `none` or a list of distinct slugs, with and without PyYAML."""
    wanted = "streams"
    cases = [("one slug", "[beta-launch]", False), ("two slugs", "[beta-launch, hiring]", False),
             ("empty list", "[]", False), ("not a list", "beta-launch", True),
             ("no stream", "none", False), ("list of none", "[none]", True), ("none and a slug", "[hiring, none]", True),
             ("empty value", "", True),
             ("bad slug", "[Beta Launch]", True), ("repeated slug", "[hiring, hiring]", True),
             ("slug over 60", "[" + "a" * 61 + "]", True)]
    loader = script.yaml
    try:
        for mode in (loader, None):
            script.yaml = mode
            for name, value, flagged in cases:
                found = script.card_problems("price-for-the-beta", card(streams=value))
                if any(wanted in item for item in found) is not flagged or (not flagged and found):
                    errors.append(f"streams case {name!r} (yaml {mode is not None}): got {found}")
                if "none" in value and flagged and not any("says 'streams: none'" in i for i in found):
                    errors.append(f"streams case {name!r}: it does not say to write 'streams: none': {found}")
    finally:
        script.yaml = loader


def index_cases(errors):
    cards = {"a": ("First topic", "2026-11-02", "2026-11-04"), "b": ("Second topic", "2026-12-01", "2026-12-03")}
    good = "# Threads\n\n## 2026-12\n- [Second topic](b.md): 2026-12-01 to 2026-12-03\n\n## 2026-11\n- [First topic](a.md): 2026-11-02 to 2026-11-04\n"
    if script.index_problems(good, cards):
        errors.append(f"a valid index is flagged: {script.index_problems(good, cards)}")
    if script.index_problems("# Threads\n\n- none\n", {}):
        errors.append("an empty index with '- none' is flagged")
    cases = [
        ("old format", good.replace(": 2026-12-01 to 2026-12-03", ": open"), "does not follow"),
        ("theme heading", good.replace("## 2026-12", "## Beta launch"), "is not '## YYYY-MM'"),
        ("oldest first", "# T\n\n## 2026-11\n- [First topic](a.md): 2026-11-02 to 2026-11-04\n\n## 2026-12\n- [Second topic](b.md): 2026-12-01 to 2026-12-03\n", "newest first"),
        ("wrong month", good.replace("## 2026-12", "## 2026-10"), "opened 2026-12-01"),
        ("missing card", good.replace("- [First topic](a.md): 2026-11-02 to 2026-11-04\n", ""), "does not list a"),
        ("duplicate", good + "- [First topic](a.md): 2026-11-02 to 2026-11-04\n", "more than once"),
        ("unknown card", good + "- [Third topic](c.md): 2026-11-01 to 2026-11-01\n", "no such card"),
        ("none with cards", "# T\n\n- none\n", "says '- none'"),
        ("dates differ", good.replace("2026-11-04", "2026-11-09"), "differs from its card"),
    ]
    for name, text, fragment in cases:
        found = script.index_problems(text, cards)
        if not any(fragment in item for item in found):
            errors.append(f"index case {name!r}: expected {fragment!r}, got {found}")


def periods_cases(errors):
    opened = [dt.date(2026, 11, 3), dt.date(2026, 12, 9), dt.date(2026, 12, 14)]
    # closed with cards: 2026-W45, 2026-11, 2026-W50; open: 2026-W51, 2026-12, 2026-Q4, 2026
    full = {"2026-W45": "You chose the beta price.", "2026-11": "You chose the beta price.", "2026-W50": "You drafted the press kit."}
    def build(entries):
        return json.dumps({"schema": "periods/1", "summaries": {k: {"text": v, "written": "2026-12-14"} for k, v in entries.items()}})
    problems, notes = script.periods_problems(build(full), opened, TODAY, complete=True)
    if problems or notes:
        errors.append(f"periods: a complete valid file is flagged: {problems} {notes}")
    problems, _ = script.periods_problems(build({}), opened, TODAY, complete=True)
    if not any("3 closed period(s)" in item for item in problems):
        errors.append(f"periods: --complete must flag the 3 missing entries: {problems}")
    problems, notes = script.periods_problems(build({}), opened, TODAY)
    if problems or not notes:
        errors.append("periods: missing entries are a note, not a problem, without --complete")
    if script.periods_problems(json.dumps({"schema": "periods/1", "summaries": {}}), [], TODAY, complete=True) != ([], []):
        errors.append("periods: the empty file with no cards is flagged")
    cases = [
        ("open week", dict(full, **{"2026-W51": "You started the week."}), "not closed yet"),
        ("open month", dict(full, **{"2026-12": "You did a lot."}), "not closed yet"),
        ("open year", dict(full, **{"2026": "You did a lot."}), "not closed yet"),
        ("open quarter", dict(full, **{"2026-Q4": "You did a lot."}), "not closed yet"),
        ("empty week", dict(full, **{"2026-W44": "You rested."}), "no card was opened"),
        ("empty year", dict(full, **{"2025": "You rested."}), "no card was opened"),
        ("bad key", dict(full, **{"2026-W54": "x."}), "not a period key"),
        ("week 53 in a 52 week year", dict(full, **{"2025-W53": "x."}), "not a period key"),
        ("bad month key", dict(full, **{"2026-13": "x."}), "not a period key"),
        ("text over 100", dict(full, **{"2026-W45": "You " + "x" * 98 + "."}), "target is at most 100"),
        ("text over 200", dict(full, **{"2026-W45": "You " + "x" * 200}), "hard limit"),
        ("multi-line text", dict(full, **{"2026-W45": "You chose.\nYou did more."}), "single line"),
        ("empty text", dict(full, **{"2026-W45": "  "}), "text is missing"),
        ("code in text", dict(full, **{"2026-W45": "You approved ACME-A12."}), "holds a code"),
        ("pending count", dict(full, **{"2026-W45": "You have 2 pending items."}), "pending count"),
    ]
    for name, entries, fragment in cases:
        problems, _ = script.periods_problems(build(entries), opened, TODAY)
        if not any(fragment in item for item in problems):
            errors.append(f"periods case {name!r}: expected {fragment!r}, got {problems}")
    raw = [
        ("not JSON", "{", "not valid JSON"),
        ("unknown schema", json.dumps({"schema": "periods/2", "summaries": {}}), "schema must be"),
        ("no summaries", json.dumps({"schema": "periods/1"}), "summaries must be an object"),
        ("bad written", json.dumps({"schema": "periods/1", "summaries": {"2026-W45": {"text": "You did.", "written": "later"}}}), "written must be"),
        ("entry not an object", json.dumps({"schema": "periods/1", "summaries": {"2026-W45": "You did."}}), "must be an object"),
    ]
    for name, text, fragment in raw:
        problems, _ = script.periods_problems(text, opened, TODAY)
        if not any(fragment in item for item in problems):
            errors.append(f"periods case {name!r}: expected {fragment!r}, got {problems}")
    # Period keys of a day, edge cases: ISO week-year differs from the calendar year around New Year.
    if script.period_keys(dt.date(2026, 12, 31)) != ["2026-W53", "2026-12", "2026-Q4", "2026"]:
        errors.append(f"period keys of 2026-12-31: {script.period_keys(dt.date(2026, 12, 31))}")
    if script.period_keys(dt.date(2027, 1, 1))[0] != "2026-W53":
        errors.append("2027-01-01 belongs to ISO week 2026-W53")
    if script.period_end("2026-W53") != dt.date(2027, 1, 3) or script.period_end("2026-Q3") != dt.date(2026, 9, 30) \
            or script.period_end("2026-02") != dt.date(2026, 2, 28) or script.period_end("2025") != dt.date(2025, 12, 31):
        errors.append("period_end is wrong for a week, quarter, month or year")
    for key in ("2026-W50", "2026-11", "2026-Q3", "2025"):
        if not script.KEY_RE.match(key):
            errors.append(f"the key regex rejects {key}")
    for key in ("2026-W00", "2026-W54", "2026-00", "2026-13", "2026-Q5", "26-11", "2026-1", "2026-W5"):
        if script.KEY_RE.match(key):
            errors.append(f"the key regex accepts {key}")


def cost_guard_cases(errors):
    words = {"a": 400, "b": 401}
    found = script.cost_guard_warnings(words, [])
    if found != ["b: the card is 401 words, over 400"]:
        errors.append(f"cost guard words: {found}")
    for count, flagged in ((40, False), (41, True)):
        dates = [dt.date(2026, 11, 1 + i % 28) for i in range(count)] + [dt.date(2026, 12, 1)]
        found = script.cost_guard_warnings({}, dates)
        if bool(found) != flagged:
            errors.append(f"cost guard topics per month: {count} topics, got {found}")
    for count, flagged in ((3, False), (4, True)):
        found = script.cost_guard_warnings({}, [], count)
        if bool(found) != flagged:
            errors.append(f"cost guard new topics per session: {count}, got {found}")
    if script.cost_guard_warnings({}, [], None):
        errors.append("cost guard: no session count must give no warning")
    long_card = card(_body="\n# Price for the beta\n\n## Summary\n" + "word " * 401 + "\n\n## Where it stands\nB.\n")
    if script.body_words(long_card) <= 400:
        errors.append("body_words does not count the body")


def cli_cases(errors):
    def run(*args):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
        return result.returncode, result.stdout
    code, out = run(str(FIXTURES / "after"), "--today", "2026-12-14", "--complete")
    if code != 0 or "verdict: ok" not in out:
        errors.append(f"cli: fixture after must be ok:\n{out}")
    code, out = run(str(FIXTURES / "before"), "--today", "2026-12-14", "--complete")
    if code != 0 or "problem(s)" not in out:
        errors.append("cli: fixture before must report problems and still exit 0")
    with tempfile.TemporaryDirectory() as tmp:
        code, out = run(tmp)
        if code != 0 or "verdict: ok" not in out:
            errors.append("cli: an hq without company/threads/ must be ok")
    code, _ = run(str(FIXTURES / "nope"))
    if code != 2:
        errors.append("cli: a missing directory must exit 2")
    code, _ = run(".", "--today", "soon")
    if code != 2:
        errors.append("cli: a bad --today must exit 2")


def touched_cases(errors):
    """--touched flags a changed card that was not refreshed, and skips unchanged ones."""
    def git(root, *args):
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True)

    def run(root):
        result = subprocess.run([sys.executable, str(SCRIPT), str(root), "--touched", "--today", "2026-12-16"],
                                capture_output=True, text=True)
        return result.returncode, result.stdout

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        threads = root / "company" / "threads"
        threads.mkdir(parents=True)
        (threads / "beta-price.md").write_text(card(), encoding="utf-8")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "init")
        code, out = run(root)
        if code != 0 or "beta-price" in out:
            errors.append(f"touched: an unchanged old card must not be flagged:\n{out}")
        (threads / "beta-price.md").write_text(card() + "\nMore.\n", encoding="utf-8")
        code, out = run(root)
        if code != 0 or "beta-price.md: the card changed but updated is 2026-03-04" not in out:
            errors.append(f"touched: a changed card with an old updated must be flagged:\n{out}")
        (threads / "beta-price.md").write_text(card(updated="2026-12-16"), encoding="utf-8")
        code, out = run(root)
        if "line_as_of 2026-03-04 is older than updated 2026-12-16" not in out or "the card changed" in out:
            errors.append(f"touched: a stale line_as_of must be the only finding:\n{out}")
        (threads / "beta-price.md").write_text(card(updated="2026-12-16", line_as_of="2026-12-16"), encoding="utf-8")
        code, out = run(root)
        if "beta-price.md:" in out:
            errors.append(f"touched: a refreshed card must not be flagged:\n{out}")
        (threads / "new-topic.md").write_text(card(opened="2026-12-16", updated="2026-12-10", line_as_of="2026-12-10"), encoding="utf-8")
        code, out = run(root)
        if "new-topic.md: the card changed" not in out:
            errors.append(f"touched: a new card with an old updated must be flagged:\n{out}")
        # A merge or split of streams retags a card: its `streams` field alone does not touch the topic.
        tagged = card().replace("source:", "streams: [beta-launch]\nsource:")
        (threads / "new-topic.md").unlink()
        for text in (card(), tagged):
            (threads / "beta-price.md").write_text(text, encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--allow-empty", "-m", "base")
        retagged = tagged.replace("[beta-launch]", "[hiring]")
        for name, text in (("retagged", retagged), ("untagged", card())):
            (threads / "beta-price.md").write_text(text, encoding="utf-8")
            code, out = run(root)
            if code != 0 or "beta-price.md" in out:
                errors.append(f"touched: a card {name} with no other change must not be flagged:\n{out}")
        (threads / "beta-price.md").write_text(retagged + "\nMore.\n", encoding="utf-8")
        code, out = run(root)
        if "beta-price.md: the card changed" not in out:
            errors.append(f"touched: a retagged card with a changed body must be flagged:\n{out}")


def main():
    errors = []
    for check in (schema_sync, app_guard_cases, shipped_files, no_leftovers, fixtures, card_cases, streams_field_cases, index_cases,
                  periods_cases, cost_guard_cases, cli_cases, touched_cases):
        check(errors)
    for error in errors:
        print(f"error: {error}")
    print(f"thread/2 cards, topic index and period summaries checked; {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
