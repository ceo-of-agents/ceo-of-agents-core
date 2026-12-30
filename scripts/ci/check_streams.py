#!/usr/bin/env python3
"""Check scripts/check-streams.py and scripts/streams.py against schemas/stream.md.

Rules:
- The page, events and index line examples in schemas/stream.md are valid under
  the check script; its "Limits" table equals the script's constants; the kinds,
  the event pattern and the slug regex match the text. The slug regex is the same
  in schemas/stream.md, schemas/threads.md and the scripts, and the boot-set
  check caps the slug at 60 too. skills/streams/SKILL.md is under its size cap
  and every limit it repeats equals its constant; STATE_MAX equals the budget of
  company/state.md in schemas/boot-set.md.
- App version guard: schemas/stream.md holds exactly one "Minimum app version"
  line, `unset` or a version, and the version appears nowhere else in it; no other
  file under schemas/, skills/, scripts/ or templates/ states one; the function
  and --app-line give the right answer, with the shipped version too.
- The index template the plugin ships is a valid empty index.
- schemas/stream.md and the streams skill name only the statuses open and closed.
- Behaviour on temporary hqs in git repositories: each rule flags what it should
  and nothing else, including the comparison with the base, the stale line warning,
  the note that a proposal group is due and the title rule.
- The writer: every command gives a result that passes the check, a refused input
  changes nothing (a slug that is not one included), a note on a closed stream
  leaves it closed, a refused reopen is noted, a failed write changes nothing,
  unknown frontmatter fields and the body survive; group lists the unfiled facts,
  the open streams, room and refusals and writes nothing. The one-off list: parts
  with the subjects found so far, the estimate, the output bound, a cut answer,
  no proposal, more than are shown first. find: accents, closed streams, weights.
  "## To tag": its format, the tag command, merge, split and how readers count
  the listed cards and items. All of it also without PyYAML.
- Groups of the waiting list: every item line survives, a second run changes
  nothing and check-boot-set.sh accepts the result.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "stream.md"
THREADS_SCHEMA = ROOT / "schemas" / "threads.md"
SCRIPT = ROOT / "scripts" / "check-streams.py"
WRITER = ROOT / "scripts" / "streams.py"
TEMPLATE = ROOT / "templates" / "instance" / "streams" / "README.md"
SKILL = ROOT / "skills" / "streams" / "SKILL.md"
ABOUT = "The first public beta: price and testers; not the paid version."
QUESTION = "Is the beta ready for its first users?"
TODAY = "2026-03-10"

spec = importlib.util.spec_from_file_location("check_streams_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


def page(**changes):
    """A valid stream.md; a changed field set to None is removed."""
    front = {"schema": "stream/1", "title": "Beta launch", "status": "open", "question": QUESTION,
             "about": f'"{ABOUT}"',
             "line": "You chose a flat price; the store listing is next.", "line_as_of": "2026-03-04",
             "keywords": "[beta, price]", "opened": "2026-02-16", "updated": "2026-03-04"}
    body = changes.pop("_body", None)
    for key, value in changes.items():
        if value is None:
            front.pop(key, None)
        else:
            front[key] = value
    lines = "".join(f"{key}: {value}\n" for key, value in front.items())
    return f"---\n{lines}---\n" + (body if body is not None else f"\n# {front.get('title')}\n")


OLD_EVENT = "- 2026-02-20 done: The test accounts are ready."
NEW_EVENT = "- 2026-03-04 done: The store copy was approved."


def diary(*lines):
    return "# Events: Beta launch\n\nNewest first, one line per event.\n\n" + "".join(x + "\n" for x in lines or (OLD_EVENT,))


def row(slug="beta-launch", title="Beta launch", about=ABOUT, words="beta, price", question=QUESTION):
    return f"- [{title}]({slug}/stream.md): {question} | {about} | {words}"


def closed_row(slug="beta-launch", title="Beta launch"):
    return f"- [{title}]({slug}/stream.md)"


def index(open_=(row(),), closed=("- none",), last="none", refused=()):
    parts = [("Open", open_), ("Closed", closed)] + ([("Refused", refused)] if refused else [])
    return f"# Streams\n\nLast proposals: {last}\n\n" + "\n".join(
        f"## {name}\n" + "".join(x + "\n" for x in lines) for name, lines in parts)


def state(*pending, decisions=("- none",)):
    return ("---\nschema: state/1\n---\n## Open decisions\n" + "".join(x + "\n" for x in decisions)
            + "\n## Waiting on the CEO\n" + "".join(x + "\n" for x in pending or ("- none",)))


def todo(open_lines=("- none",), done=("- none",)):
    return "## Open\n" + "".join(x + "\n" for x in open_lines) + "\n## Done (last 7 days)\n" + "".join(x + "\n" for x in done)


def item(code="ACME-A1", text="approve the listing", marker="; stream beta-launch", kind="ok", indent=""):
    return f"{indent}- {code} [normal] {{{kind}}}: {text} (due 2026-03) (since 2026-03-02{marker})"


def stream(slug="beta-launch", events=None, **changes):
    return {f"streams/{slug}/stream.md": page(**changes), f"streams/{slug}/events.md": events or diary()}


def hq(*pending, **files):
    base = {"streams/README.md": index(), "company/state.md": state(*pending)}
    base.update(stream())
    base.update(files)
    return base


def record(value="beta-launch", body="## Decision\n- Stream: in-the-body\n"):
    return f"# 0007. Flat price\n- Date: 2026-03-04\n- Stream: {value}\n- Status: accepted\n\n{body}"


def card(value):
    return f"---\nschema: thread/2\nstreams: {value}\n---\n# T\n"


def card_full(streams):
    return (f"---\nschema: thread/2\ntitle: T\nline: You started.\nline_as_of: 2026-03-04\nopened: 2026-03-04\n"
            f"updated: 2026-03-04\nsource: chat\nstreams: {streams}\n---\n# T\n\n## Summary\nx\n\n## Where it stands\ny\n")


def write(root, files):
    for rel, content in files.items():
        path = root / rel
        if content is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "x")


def run(*args, env=None, today=TODAY, script_path=SCRIPT, text=None):
    extra = ["--today", today] if today else []
    result = subprocess.run([sys.executable, str(script_path), *map(str, args), *extra], capture_output=True,
                            text=True, env=env, input=text)
    return result.returncode, result.stdout


class Cases:
    def __init__(self, errors, env=None, label=""):
        self.errors, self.env, self.label = errors, env, label

    def check(self, name, before, after=None, want=(), absent=(), present=()):
        """Commit `before`, apply `after` (None content removes a file), run. No
        `want` means a clean verdict; otherwise exactly len(want) problems."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git(root, "init", "-q")
            write(root, before)
            commit(root)
            write(root, after or {})
            code, out = run(root, env=self.env)
        problems = [x for x in out.splitlines() if x.startswith("problem: ")]
        ok = code == 0 and len(problems) == len(want) and all(any(w in p for p in problems) for w in want)
        ok = ok and ("verdict: ok" in out) is (not want) and not any(a in out for a in absent)
        ok = ok and all(x in out for x in present)
        if not ok:
            self.errors.append(f"{self.label}case {name!r}: expected {list(want)}, got exit {code}:\n{out}")


def schema_sync(errors):
    text = SCHEMA.read_text(encoding="utf-8")
    table = text.split("## Limits", 1)[-1].split("\n## ", 1)[0]
    stated = {name: int(value) for name, value in re.findall(r"^\| `([A-Z_]+)` \| (\d+) \|", table, re.M)}
    constants = {name: value for name, value in vars(script).items()
                 if re.fullmatch(r"[A-Z_]+", name) and type(value) is int and name != "STATE_MAX"}
    boot = (ROOT / "schemas" / "boot-set.md").read_text(encoding="utf-8")
    budget = re.findall(r"^\| `company/state\.md` \| \d+ KiB \(([\d,]+) bytes\)", boot, re.M)
    if [int(n.replace(",", "")) for n in budget] != [script.STATE_MAX]:
        errors.append(f"STATE_MAX {script.STATE_MAX} differs from the state.md budget of schemas/boot-set.md: {budget}")
    if stated != constants:
        differ = sorted(set(stated.items()) ^ set(constants.items()))
        errors.append(f"the Limits table of schemas/stream.md differs from check-streams.py: {differ}")
    for fragment, what in ((f"`{script.EVENT_RE.pattern}`", "the event pattern"),
                           (f"`{script.SLUG_RE.pattern}`", "the slug regex")):
        if fragment not in text:
            errors.append(f"schemas/stream.md does not state {what}: {fragment!r}")
    if SKILL.is_file() and SKILL.stat().st_size > script.SKILL_MAX:
        errors.append(f"skills/streams/SKILL.md is {SKILL.stat().st_size} bytes, at most {script.SKILL_MAX}")
    skill = SKILL.read_text(encoding="utf-8")
    for pattern, names in ((r"at least (\d+) facts on (\d+) days", ("OPEN_FACTS", "OPEN_DAYS")),
                           (r"top (\d+) events", ("CATCH_UP",)), (r"a noun, 1 to (\d+) words", ("TITLE_WORDS",)),
                           (r"finds (\d+) or more events", ("FIT_MISFITS",)), (r"over (\d+) open", ("SOFT_OPEN",)),
                           (r"show (\d+) first", ("SHOWN_FIRST",))):
        found = [m.groups() for m in re.finditer(pattern, skill)]
        want = tuple(str(getattr(script, n)) for n in names)
        if found != [want]:
            errors.append(f"skills/streams/SKILL.md must state {', '.join(names)} as {want} once: found {found}")
    kinds = tuple(re.findall(r"^\| `([a-z]+)` \| (?!`stream)[^|]+\| [^|]+\|$", text, re.M))
    if kinds != script.KINDS:
        errors.append(f"event kinds in schemas/stream.md {kinds} differ from the script {script.KINDS}")
    slug = "`" + script.SLUG_RE.pattern + "`"
    for path in (SCHEMA, THREADS_SCHEMA):
        found = set(re.findall(r"`\^\[a-z0-9\][^`]*\$`", path.read_text(encoding="utf-8")))
        if found != {slug}:
            errors.append(f"{path.name}: the slug regex {found} differs from SLUG_RE")
    if not script.SLUG_RE.match("a" * script.SLUG_MAX) or script.SLUG_RE.match("a" * (script.SLUG_MAX + 1)):
        errors.append("SLUG_RE must accept SLUG_MAX characters and refuse one more")
    if f'length("; stream )") > {script.SLUG_MAX}' not in (ROOT / "scripts" / "check-boot-set.sh").read_text(encoding="utf-8"):
        errors.append("check-boot-set.sh does not cap the stream slug at SLUG_MAX")

    pages = re.findall(r"```markdown\n(---\nschema: stream/1.*?)```", text, re.S)
    diaries = re.findall(r"```markdown\n(# Events: .*?)```", text, re.S)
    lines = re.findall(r"^`(- \[<title>\][^`]*)`$", text, re.M)
    if len(pages) != 1 or len(diaries) != 1 or len(lines) != 2:
        errors.append("schemas/stream.md: expected one page example, one events example and two index lines")
        return
    errors.extend(f"schemas/stream.md page example: {x}" for x in script.page_problems(pages[0]))
    events, problems = script.parse_events(diaries[0])
    errors.extend(f"schemas/stream.md events example: {x}" for x in problems)
    for path in (SCHEMA, SKILL):
        body = path.read_text(encoding="utf-8")
        for banned in ("dormant", "status: active"):
            if banned in body.lower():
                errors.append(f"{path.relative_to(ROOT)}: says {banned!r}; a stream is open or closed")
    if len(events) < 4:
        errors.append("schemas/stream.md events example: expected at least 4 events")
    front, _ = script.split_card(pages[0])
    words = script.keywords_of(front)

    def filled(line):
        return (line.replace("<title>", front["title"]).replace("<slug>", "beta-launch")
                .replace("<question>", front["question"]).replace("<about>", front["about"])
                .replace("<keyword>, <keyword>", ", ".join(words)))

    for entry, status in zip(lines, ("open", "closed")):
        sample = index(open_=(filled(entry),)) if status == "open" else index(open_=("- none",), closed=(filled(entry),))
        info = (front["title"], status, front["question"], front["about"], words)
        errors.extend(f"schemas/stream.md index line: {x}" for x in script.index_problems(sample, {"beta-launch": info}))


def app_guard_cases(errors):
    values = script.MINIMUM_RE.findall(SCHEMA.read_text(encoding="utf-8"))
    if len(values) != 1 or not (values[0] == "unset" or script.VERSION_RE.match(values[0])):
        errors.append(f"schemas/stream.md: expected exactly one 'Minimum app version' line, unset or a version: {values}")
        return
    minimum = values[0]
    if minimum != "unset" and SCHEMA.read_text(encoding="utf-8").count(minimum) != 1:
        errors.append("schemas/stream.md: the minimum app version appears more than once")
    if minimum == "unset":
        print("note: the minimum app version for stream markers is unset: no markers are written yet")
    stated = re.compile(r"(?i)minimum app version for stream markers[^\n]*(?:`unset`|\d+\.\d+)"
                        r"|stream markers?\b[^\n]*\bapp v?\d+\.\d+\.\d+")
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
                             "schemas", "skills", "scripts", "templates"],
                            cwd=ROOT, check=True, capture_output=True, text=True).stdout.split("\0")
    for rel in filter(None, listed):
        path = ROOT / rel
        if path in (SCHEMA, Path(__file__).resolve()) or not path.is_file():
            continue
        if stated.search(path.read_text(encoding="utf-8", errors="replace")):
            errors.append(f"{rel}: states a minimum app version for stream markers; only schemas/stream.md does")
    prefix = "[ceo-of-agents] app session"
    needs = "app guard: update the app first (app %s, needs 0.3.0)"
    cases = [
        ("", "0.3.0", "app guard: ok"), (None, "0.3.0", "app guard: ok"),
        (f"{prefix} (app 0.3.0): x", "0.3.0", "app guard: ok"), (f"{prefix} (app 0.10.0): x", "0.3.0", "app guard: ok"),
        (f"{prefix} (app 0.2.9): x", "0.3.0", needs % "0.2.9"), (f"{prefix}: x", "0.3.0", needs % "unknown"),
    ]
    for line in ("", f"{prefix} (app 9.9.9): x", f"{prefix}: x"):
        cases.append((line, "unset", "app guard: no markers yet (no released app reads them)"))
    for line, low, want in cases:
        got = script.app_guard_line(line, low)
        if got != want:
            errors.append(f"app guard ({line!r}, {low}): {got!r}, expected {want!r}")
    for line in ("", f"{prefix} (app 0.0.1): x"):
        code, out = run("--app-line", line)
        if code != 0 or out.strip() != script.app_guard_line(line, minimum):
            errors.append(f"cli --app-line {line!r}: exit {code}, {out!r}")
    if minimum != "unset":  # the shipped version: one patch below refuses, itself and a later minor pass
        parts = [int(n) for n in minimum.split(".")]
        below = ".".join(map(str, parts[:-1] + [parts[-1] - 1])) if parts[-1] else f"{parts[0]}.{parts[1] - 1}.99"
        later = f"{parts[0]}.{parts[1] + 4}.0"
        for line, ok in ((f"{prefix} (app {below}): x", False), (f"{prefix} (app {minimum}): x", True),
                         (f"{prefix} (app {later}): x", True), (f"{prefix}: x", False), ("", True)):
            _, out = run("--app-line", line)
            if (out.strip() == "app guard: ok") is not ok:
                errors.append(f"shipped guard, {line!r}: {out!r}")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "stream.md"
        for content, want in (("Minimum app version for stream markers: `1.2.3`\n", "1.2.3"),
                              ("Minimum app version for stream markers: `unset`\n", "unset"), ("nothing\n", "unset")):
            path.write_text(content, encoding="utf-8")
            if script.minimum_version(path) != want:
                errors.append(f"minimum_version of {content!r}: {script.minimum_version(path)!r}")


def template(errors):
    if not TEMPLATE.is_file():
        errors.append("templates/instance/streams/README.md is missing")
        return
    text = TEMPLATE.read_text(encoding="utf-8")
    errors.extend(f"templates/instance/streams/README.md: {x}" for x in script.index_problems(text, {}))


def static_cases(errors, c):
    clean = hq(item())
    c.check("valid hq with a marked item", clean)
    c.check("no streams at all", {"company/state.md": state(item(marker=""))}, absent=("unknown stream",))
    c.check("empty index, no stream", {"streams/README.md": index(open_=("- none",))})
    c.check("empty diary", hq(**stream(events=diary("- none"))))
    pages = [
        ("schema", {"schema": "stream/2"}, "expected stream/1"), ("status", {"status": "paused"}, "status must be"),
        ("old status dormant", {"status": "dormant"}, "status must be"), ("old status active", {"status": "active"}, "status must be"),
        ("closed without the date", {"status": "closed"}, "needs closed"),
        ("closed with a bad date", {"status": "closed", "closed": "soon"}, "needs closed"),
        ("closed on an open stream", {"closed": "2026-03-04"}, "only for a closed stream"),
        ("closed before opened", {"status": "closed", "closed": "2026-02-15"}, "closed is before opened"),
        ("closed after updated", {"status": "closed", "closed": "2026-03-05"}, "closed is after updated"),
        ("merged_into on an open stream", {"merged_into": "hiring"}, "only for a closed stream"),
        ("merged_into not a slug", {"status": "closed", "closed": "2026-03-04", "merged_into": "No Pe"}, "merged_into must be"),
        ("split_from not a slug", {"split_from": "No Pe"}, "split_from must be"),
        ("bad Refused line", {"_body": "\n# Beta launch\n\n## Refused\n- merge with hiring\n"}, "Refused line"),
        ("unknown Refused kind", {"_body": "\n# Beta launch\n\n## Refused\n- 2026-03-04 rename: no.\n"}, "Refused line"),
        ("Refused bad date", {"_body": "\n# Beta launch\n\n## Refused\n- 2026-02-30 split: no.\n"}, "Refused line"),
        ("Refused before Links", {"_body": "\n# Beta launch\n\n## Refused\n\n## Links\n- y\n"}, "comes after Links"),
        ("no about", {"about": None}, "about must be"), ("long about", {"about": "a" * 161}, "about must be"),
        ("title over 60", {"title": "t" * 61}, "title must be 1 to 60"),
        ("five title words", {"title": "The beta launch next spring", "_body": "\n# The beta launch next spring\n"}, "1 to 4 words"),
        ("title is a question", {"title": "Launch now?", "_body": "\n# Launch now?\n"}, "not be a question"),
        ("fullwidth question mark", {"title": "Launch\uff1f", "_body": "\n# Launch\uff1f\n"}, "not be a question"),
        ("arabic question mark", {"title": "Launch\u061f", "_body": "\n# Launch\u061f\n"}, "not be a question"), ("no line", {"line": None}, "line is missing"),
        ("line over 160", {"line": "x" * 161}, "at most 160"), ("line with a code", {"line": "You wait for ACME-A1."}, "holds a code"),
        ("pending count", {"line": "You have 3 pending items."}, "pending count"),
        ("no keywords", {"keywords": "[]"}, "list of 1 to 8"), ("nine keywords", {"keywords": "[a,b,c,d,e,f,g,h,i]"}, "list of 1 to 8"),
        ("keywords not a list", {"keywords": "beta"}, "list of 1 to 8"), ("long keyword", {"keywords": f"[{'k' * 41}]"}, "each keyword"),
        ("comma in a keyword", {"keywords": "['a, b']"}, "each keyword"),
        ("bad opened", {"opened": "soon"}, "opened must be"), ("updated before opened", {"opened": "2026-03-05"}, "updated is before opened"),
        ("updated before line_as_of", {"line_as_of": "2026-03-05"}, "updated is before line_as_of"),
        ("H1 differs", {"_body": "\n# Other\n"}, "H1 differs"), ("no H1", {"_body": "\n"}, "no H1"),
        ("no question", {"question": None}, "question must be"), ("long question", {"question": "q" * 121}, "question must be"),
        ("long done_when", {"done_when": "d" * 161}, "done_when must be"),
        ("bar in title", {"title": "a | b", "_body": "\n# a | b\n"}, "title may not contain"),
        ("bar in question", {"question": "a | b?"}, "question may not contain"),
        ("bar in about", {"about": '"a | b"'}, "about may not contain"),
        ("bar in a keyword", {"keywords": "['a|b']"}, "keywords may not contain"),
        ("reopen refusal without words", {"_body": "\n# Beta launch\n\n## Refused\n- 2026-03-04 reopen:\n"}, "Refused line"),
        ("split refusal with a count", {"_body": "\n# Beta launch\n\n## Refused\n- 2026-03-04 split at 9 events: no.\n"}, "Refused line"),
    ]
    for name, changes, fragment in pages:
        found = script.page_problems(page(**changes))
        if not any(fragment in x for x in found):
            errors.append(f"{c.label}page case {name!r}: expected {fragment!r}, got {found}")
    ok_page = page(about="a" * 160, split_from="hiring", keywords=f"[{'k' * 40}, store listing]", line="x" * 160,
                   title="t" * 60, _body=f"\n# {'t' * 60}\n\n## Links\n- y\n\n## Refused\n- 2026-03-04 merge with hiring: two subjects.\n"
                                           "- 2026-03-04 split: one subject.\n- 2026-03-04 reopen: it is over.\n")
    if script.page_problems(ok_page):
        errors.append(f"{c.label}a valid page at the limits is flagged: {script.page_problems(ok_page)}")
    for title in ("Scheduled tasks", "A four word title"):
        found = script.page_problems(page(title=title, _body=f"\n# {title}\n"))
        if found:
            errors.append(f"{c.label}the title {title!r} is flagged: {found}")
    events = [
        ("unknown kind", "- 2026-02-20 note: x.", "does not follow"), ("bad date", "- 2026-02-30 done: x.", "not a real date"),
        ("text over 200", "- 2026-02-20 done: " + "x" * 201, "at most 200"),
        ("line over 300", f"- 2026-02-20 done: x. (see https://example.com/{'p' * 280})", "at most 300"),
        ("code", "- 2026-02-20 done: You closed ACME-A1.", "holds a code"),
        ("decision without reference", "- 2026-02-20 decision: x.", "needs a reference"),
        ("fact without reference", "- 2026-02-20 fact: x.", "needs a reference"),
        ("decision elsewhere", "- 2026-02-20 decision: x. (see https://example.com/d)", "under decisions/"),
        ("inbox reference", "- 2026-02-20 done: x. (see inbox/note.md)", "into inbox/"),
        ("reference with a space", "- 2026-02-20 done: x. (see a b.md)", "percent-encoded"),
        ("missing file", "- 2026-02-20 done: x. (see departments/engineering/nope.md)", "does not exist"),
        ("path outside", "- 2026-02-20 done: x. (see ../x.md)", "not a path from the hq root"),
    ]
    for name, line, fragment in events:
        c.check(f"event: {name}", hq(**stream(events=diary(line))), want=(fragment,))
    c.check("events: valid references", hq(**stream(events=diary(
        "- 2026-02-20 delivery: a. (see departments/engineering/store%20copy%20%282%29.md)",
        "- 2026-02-20 delivery: b. (see departments/engineering/old.md)",
        "- 2026-02-20 fact: c. (see https://example.com/review-times)",
        "- 2026-02-20 done: d. (see private/notes.md)", "- 2026-02-20 position: " + "x" * 200)),
        **{"departments/engineering/store copy (2).md": "x\n", "archive/departments/engineering/old.md": "x\n"}))
    c.check("events: oldest first", hq(**stream(events=diary(OLD_EVENT, "- 2026-02-21 done: later."))), want=("not newest first",))
    c.check("events: none beside lines", hq(**stream(events=diary(OLD_EVENT, "- none"))), want=("says '- none'",))
    c.check("events: no H1", hq(**stream(events=OLD_EVENT + "\n")), want=("no H1",))
    c.check("events missing", hq(), {"streams/beta-launch/events.md": None},
            want=("events.md is missing", "events were lost"))
    c.check("events older than opened", hq(**stream(events=diary("- 2025-11-03 done: The idea was tried once."))))
    c.check("page missing", hq(), {"streams/beta-launch/stream.md": None}, want=("stream.md is missing",))
    c.check("stale line", hq(**stream(events=diary("- 2026-03-05 done: x."))), want=("older than the newest event",))
    c.check("other files are ignored", hq(**{"streams/beta-launch/2026-03-01-notes.md": "- free text\n"}))
    c.check("bad folder name", hq(**stream("Bad_Name"), **{"streams/README.md": index()}),
            want=("not a valid slug", "does not list Bad_Name"))

    entry = row()
    indexes = [
        ("title differs", index(open_=(row(title="Beta"),)), ("title of beta-launch differs",)),
        ("about differs", index(open_=(row(about="Something else."),)), ("about of beta-launch differs",)),
        ("keywords differ", index(open_=(row(words="beta"),)), ("keywords of beta-launch differ",)),
        ("question differs", index(open_=(row(question="Why?"),)), ("question of beta-launch differs",)),
        ("no Last proposals line", index().replace("Last proposals: none\n", ""), ("Last proposals",)),
        ("bad Last proposals", index(last="soon"), ("Last proposals",)),
        ("bad index Refused", index(refused=("- 2026-03-04 no",)), ("Refused line",)),
        ("closed line with text", index(open_=("- none",), closed=(row(),)),
         ("does not follow", "does not list beta-launch")),
        ("no keywords part", index(open_=("- [Beta launch](beta-launch/stream.md): beta, price",)),
         ("does not follow", "does not list beta-launch")),
        ("wrong section", index(open_=("- none",), closed=(closed_row(),)), ("under Closed but its status is open",)),
        ("listed twice", index(open_=(entry, entry)), ("more than once",)),
        ("unknown stream", index(open_=(entry, row("x", "X"))), ("no such stream",)),
        ("not listed", index(open_=("- none",)), ("does not list beta-launch",)),
        ("empty section", index(closed=()), ("Closed is empty",)),
        ("valid Refused section", index(refused=("- 2026-03-04 open: supplier",)), ()),
        ("none beside lines", index(open_=(entry, "- none")), ("says '- none' and lists",)),
        ("bad line", index(closed=("- something",)), ("does not follow",)),
        ("missing section", index().split("## Closed")[0], ("in this order",)),
        ("old sections", index().replace("## Open", "## Active"), ("in this order", "under Active")),
    ]
    for name, text, want in indexes:
        c.check(f"index: {name}", hq(**{"streams/README.md": text}), want=want)
    c.check("index missing", hq(), {"streams/README.md": None}, want=("index is missing",))
    c.check("marker: unknown stream", hq(item(marker="; stream nope")), want=("unknown stream nope",))
    c.check("marker: closed stream is valid", hq(item(), **stream(status="closed", closed="2026-03-04"), **{
        "streams/README.md": index(open_=("- none",), closed=(closed_row(),))}))
    closed_hq = dict(stream(status="closed", closed="2026-03-04", line_as_of="2026-03-09", updated="2026-03-09",
                            events=diary("- 2026-03-09 decision: You chose. (see decisions/0007-flat-price.md)", OLD_EVENT)),
                     **{"streams/README.md": index(open_=("- none",), closed=(closed_row(),)),
                        "decisions/0007-flat-price.md": record(), "company/threads/a.md": card("[beta-launch]")})
    c.check("closed stream: later event, marker, record and card are valid", hq(item(), **closed_hq),
            absent=("problem:", "warning:"))
    c.check("marker: two streams", hq(item(marker="; stream beta-launch; stream beta-launch")), want=("more than one stream",))
    c.check("marker: invalid slug", hq(item(marker="; stream Beta Launch")), want=("valid slug",))
    c.check("marker: slug over 60", hq(item(marker="; stream " + "a" * 61)), want=("valid slug",))
    c.check("marker: any order, history suffix", hq(item(marker="; stream beta-launch; by engineering"),
            item("ACME-A2", marker="; by cos; stream beta-launch") + "; history in company/log.md"))
    c.check("marker: child item", hq(item(marker=""), item("ACME-A2", marker="; stream nope", indent="  ")), want=("unknown stream",))
    c.check("marker: text elsewhere", hq(item(text="approve (stream nope) and ; stream x (since 2026-01-01; stream y) later", marker="")))
    c.check("marker: in the todo list", hq(**{"company/todo.md": todo(
        ("- ACME-T1 [low]: Call (since 2026-03-02; stream nope)", "  - ACME-T2 [low]: Sub (since 2026-03-02; stream beta-launch)"))}),
        want=("company/todo.md line 2: unknown stream",))
    c.check("marker: on Open decisions", hq(**{"company/state.md": state(decisions=(
        "- ACME-D1: **Price**: which price? (since 2026-03-02; proposed by cos; stream beta-launch) [escalate: holding]",))}),
        want=("only to an open item",))
    c.check("marker: in Done", hq(**{"company/todo.md": todo(done=("- ACME-T1 [low]: Call (done 2026-03-02; stream beta-launch)",))}),
            want=("only to an open item",))
    sched = 'A scheduled run proposes: "Renew it", see company/scheduled/weekly-report.md'
    for name, marker in (("before by cos", "; stream beta-launch; by cos"), ("after by cos", "; by cos; stream beta-launch")):
        c.check(f"marker: scheduled task line, {name}", hq(item(text=sched, marker=marker)), want=("remove the stream part",))
    c.check("marker: scheduled task line, no due, child", hq(item(marker=""),
            f"  - ACME-A2 [normal] {{do}}: {sched} (since 2026-03-02; stream beta-launch; by cos)"),
            want=("remove the stream part",))
    c.check("marker: scheduled task line without a stream", hq(item(text=sched, marker="; by cos")))
    c.check("marker: scheduled path mentioned elsewhere", hq(
        item(text="approve, see company/scheduled/weekly-report.md and reply"),
        item("ACME-A2", text="read company/scheduled/weekly-report.md"),
        item("ACME-A3", text="approve, see company/scheduled/weekly-report.md (due soon) then reply")))
    c.check("marker without streams/", {"company/state.md": state(item())}, want=("unknown stream",), absent=("nothing to check",))

    pointing = stream(events=diary("- 2026-03-04 decision: You chose. (see decisions/0007-flat-price.md)"))
    c.check("record with its event", hq(**pointing, **{"decisions/0007-flat-price.md": record()}))
    c.check("record without event", hq(**{"decisions/0007-flat-price.md": record()}), want=("points to this record",))
    c.check("record: unknown stream", hq(**{"decisions/0007-flat-price.md": record("nope")}), want=("unknown stream nope",))
    c.check("record: invalid slug", hq(**{"decisions/0007-flat-price.md": record("No Pe")}), want=("not a valid stream slug",))
    c.check("record: template placeholder", hq(**{"decisions/0007-flat-price.md": record("<slug>")}))
    c.check("card: known streams", hq(**{"company/threads/a.md": card("[beta-launch]")}))
    c.check("card: unknown stream", hq(**{"company/threads/a.md": card("[beta-launch, nope]")}), want=("unknown stream nope",))

    c.check("merged_into: unknown", hq(**stream(status="closed", closed="2026-03-04", merged_into="nope"), **{
        "streams/README.md": index(open_=("- none",), closed=(closed_row(),))}), want=("unknown stream nope",))
    c.check("merged_into: itself", hq(**stream(status="closed", closed="2026-03-04", merged_into="beta-launch"), **{
        "streams/README.md": index(open_=("- none",), closed=(closed_row(),))}), want=("names its own stream",))
    loop = hq(item(), **dict(
        stream(status="closed", closed="2026-03-04", merged_into="hiring", events=diary("- none")),
        **stream("hiring", status="closed", closed="2026-03-04", merged_into="beta-launch", events=diary("- none"))),
        **{"streams/README.md": index(open_=("- none",), closed=(closed_row(), closed_row("hiring", "Beta launch")))})
    c.check("merged_into: loop of two", loop, want=("streams/beta-launch/stream.md: merged_into loops",
                                                    "streams/hiring/stream.md: merged_into loops"))
    c.check("split_from: unknown", hq(**stream(split_from="nope")), want=("unknown stream nope",))
    c.check("split_from: itself", hq(**stream(split_from="beta-launch")), want=("names its own stream",))
    c.check("Refused: unknown stream", hq(**stream(_body="\n# Beta launch\n\n## Refused\n- 2026-03-04 merge with nope: no.\n")),
            want=("Refused line names an unknown stream",))

    c.check("record: none is valid", hq(**{"decisions/0007-flat-price.md": record("none")}))
    c.check("reserved slug", hq(**stream("none"), **{"streams/README.md": index(open_=(row(), row("none")))}),
            want=("not a valid slug",))
    c.check("index over its cap", hq(**{"streams/README.md": index().replace("# Streams", "# Streams\n\n" + "x" * 4100)}),
            present=("warning: streams/README.md",))


def closing_cases(errors, c):
    """The comparison with the base commit."""
    two = hq(item(), item("ACME-A2"))
    grown = {"streams/beta-launch/events.md": diary(NEW_EVENT, OLD_EVENT)}
    missing = "ACME-A1 left the list with no new event"
    c.check("closed without event", hq(item()), {"company/state.md": state()}, want=(missing,))
    c.check("closed with event", hq(item()), dict(grown, **{"company/state.md": state()}))
    c.check("two closed, one event", two, dict(grown, **{"company/state.md": state()}))
    c.check("two closed, no event: one problem", two, {"company/state.md": state()},
            want=("ACME-A1, ACME-A2 left the list",))
    c.check("reworded", hq(item()), {"company/state.md": state(item(text="approve the new listing"))})
    c.check("marker removed, item open", hq(item()), {"company/state.md": state(item(marker=""))})
    other = dict(stream("hiring", events=diary("- 2026-02-20 done: The first interview happened.")),
                 **{"streams/README.md": index(open_=(row(), row("hiring")))})
    c.check("marker moved", hq(item(), **other), {"company/state.md": state(item(marker="; stream hiring"))})
    c.check("turned wait", hq(item()), {"company/state.md": state(
        item(kind="wait"), item("ACME-A2", marker="", indent="  "))})
    c.check("unmarked item closed", hq(item(marker="")), {"company/state.md": state()})
    c.check("moved between the lists", hq(item()), {"company/state.md": state(), "company/todo.md": todo((item(),))})
    child = hq(item(marker=""), item("ACME-A2", indent="  "))
    c.check("child closed without event", child, {"company/state.md": state(item(marker=""))}, want=("ACME-A2 left",))
    call = "- ACME-T1 [low]: Call (since 2026-03-02; stream beta-launch)"
    before = hq(**{"company/todo.md": todo((call,))})
    done = {"company/todo.md": todo(done=("- ACME-T1 [low]: Call (done 2026-03-04)",))}
    c.check("todo done without event", before, done, want=("ACME-T1 left",))
    c.check("todo done with event", before, dict(grown, **done))
    answered = {
        "company/state.md": state(), "decisions/0007-flat-price.md": record(),
        "streams/beta-launch/events.md": diary("- 2026-03-04 decision: You chose. (see decisions/0007-flat-price.md)", OLD_EVENT)}
    c.check("decision answered with record and event", hq(item("ACME-D1", kind="decide")), answered)
    c.check("event corrected, nothing closed", hq(item()), {"streams/beta-launch/events.md": diary(
        "- 2026-02-20 done: The test accounts work.")})
    c.check("invalid event does not count", hq(item()), {
        "company/state.md": state(), "streams/beta-launch/events.md": diary("- 2026-03-04 note: x.", OLD_EVENT)},
        want=(missing, "does not follow"))
    c.check("stream removed", hq(item()), {
        "company/state.md": state(), "streams/beta-launch/stream.md": None, "streams/beta-launch/events.md": None,
        "streams/README.md": index(open_=("- none",))}, want=("no longer exists", "events were lost"))
    moved_out = dict(stream(events=diary("- none")), **stream("hiring", title="Hiring", _body="\n# Hiring\n"),
                     **{"streams/README.md": index(open_=(row(), row("hiring", "Hiring")))})
    c.check("event moved to an unrelated new stream", hq(), moved_out)
    c.check("a moved event is no outcome", hq(item()), dict(moved_out, **{"company/state.md": state()}), want=(missing,))
    c.check("a lost event", hq(**stream(events=diary(NEW_EVENT, OLD_EVENT))),
            {"streams/beta-launch/events.md": diary(NEW_EVENT)}, want=("events were lost",))
    unmarked = hq(item(marker=""))
    c.check("outcomes with no stream are one note", unmarked,
            {"company/state.md": state(), "decisions/0008-x.md": record("none")},
            present=("note: 2 outcome(s) since HEAD belong to no stream",))
    c.check("new record without a Stream line", hq(), {"decisions/0008-x.md": "# 0008. X\n- Date: 2026-03-04\n"},
            present=("warning: decisions/0008-x.md",))
    old_record = hq(**{"decisions/0008-x.md": "# 0008. X\n- Date: 2026-03-04\n"})
    c.check("old record without a Stream line", old_record, absent=("warning:",))


def topic(title, day, extra=""):
    return (f"---\nschema: thread/2\ntitle: {title}\nline: Ok.\nline_as_of: {day}\nopened: {day}\n"
            f"updated: {day}\nsource: chat\n{extra}---\n# {title}\n\n## Summary\nx\n\n## Where it stands\ny\n")


def decided(number, day, value="none", title=None):
    stream_line = f"- Stream: {value}\n" if value else ""
    return {f"decisions/{number:04d}-x.md": f"# {number:04d}. {title or f'Supplier {number}'}\n- Date: {day}\n{stream_line}"}


def due_cases(errors, c):
    """The check asks for no proposal itself: it only says when a group is due."""
    want = "note: a proposal group is due (last: %s): streams.py group"
    big = stream(events=diary(*[f"- 2026-03-04 done: Step {n}." for n in range(40)]))
    c.check("due: never proposed", hq(**big), present=(want % "none", "verdict: ok"), absent=("proposal:", "split"))
    c.check("due: a week old", hq(**{"streams/README.md": index(last="2026-03-03")}), present=(want % "2026-03-03",))
    c.check("due: not yet", hq(**{"streams/README.md": index(last="2026-03-04")}), absent=("is due",))
    empty = {"streams/README.md": index(open_=("- none",)), "company/state.md": state()}
    c.check("due: nothing to group", empty, absent=("is due",))
    c.check("due: an unfiled fact", dict(empty, **decided(1, "2026-03-04")), present=(want % "none",))
    c.check("due: an old unfiled fact", dict(empty, **decided(1, "2026-01-04")), absent=("is due",))
    c.check("due: no streams/", {"company/state.md": state()}, absent=("is due",))


def stale_cases(errors, c):
    """A line checked before a linked topic card changed."""
    want = "warning: streams/beta-launch/stream.md: line_as_of 2026-03-04 is older than company/threads/a.md (2026-03-06)"

    def linked(value="[beta-launch]", day="2026-03-06"):
        return {"company/threads/a.md": topic("Offers", day, f"streams: {value}\n")}

    c.check("stale: newer card", hq(**linked()), present=(want, "verdict: ok"))
    c.check("stale: same day", hq(**linked(day="2026-03-04")), absent=("is older than",))
    c.check("stale: unlinked card", hq(**linked("[]")), absent=("is older than",))
    closed = dict(shut(), **{"streams/README.md": index(open_=("- none",), closed=(closed_row(),))})
    c.check("stale: closed stream", hq(**closed, **linked()), absent=("is older than",))
    merged = dict(shut("old", merged_into="beta-launch", events=diary("- none")),
                  **{"streams/README.md": index(closed=(closed_row("old"),))})
    c.check("stale: card of a merged stream", hq(**merged, **linked("[old]")), present=(want,))


def crowd(count=13, share=(), refs=(), tails=None, closed=(), last="none"):
    """count streams that share nothing but what is given: share is (number, word)
    pairs added to the keywords, refs (number, url) pairs, tails {number: page end}."""
    files, open_, shut_ = {}, [], []
    for n in range(count):
        slug, word = f"s{n:02d}", "abcdefghijklmnop"[n] * 6
        words = [word] + [w for m, w in share if m == n]
        events = diary(*[f"- 2026-02-20 fact: Seen. (see {url})" for m, url in refs if m == n])
        extra = {"status": "closed", "closed": "2026-03-04"} if n in closed else {}
        files.update(stream(slug, events=events, title=word, question=f"{word}?", about=word,
                            keywords=f"[{', '.join(words)}]", _body=f"\n# {word}\n" + (tails or {}).get(n, ""), **extra))
        if n in closed:
            shut_.append(closed_row(slug, word))
        else:
            open_.append(row(slug, word, about=word, words=", ".join(words), question=f"{word}?"))
    return {**files, "streams/README.md": index(open_=open_, closed=shut_ or ("- none",), last=last),
            "company/state.md": state()}


def group_cases(errors, env, label):
    """What `streams.py group` prints, and that it writes nothing."""
    def out_of(files, name):
        with tempfile.TemporaryDirectory() as tmp:
            w = Writer(errors, Path(tmp), env, label, files)
            before = snapshot(w.root)
            code, out = w.cli("group")
            if code != 0 or snapshot(w.root) != before:
                errors.append(f"{label}group {name!r}: exit {code}, changed {snapshot(w.root) != before}:\n{out}")
            return out

    def expect(name, out, present=(), absent=()):
        if not all(x in out for x in present) or any(x in out for x in absent):
            errors.append(f"{label}group {name!r}: expected {present} and not {absent}:\n{out}")

    pointing = stream(events=diary("- 2026-03-04 decision: You chose. (see decisions/0004-x.md)"),
                      done_when="The first users are in.",
                      _body="\n# Beta launch\n\n## Refused\n- 2026-03-04 split: one subject\n")
    files = hq(item(), item("ACME-A2"), item("ACME-A3", marker="; stream old"), item("ACME-A4", marker=""), **pointing,
               **shut("old", merged_into="beta-launch", events=diary("- none"), title="Old", _body="\n# Old\n"))
    files.update({"streams/README.md": index(closed=(closed_row("old", "Old"),), last="2026-03-01",
                                             refused=("- 2026-03-04 open: office move",)),
                  "company/threads/free.md": topic("Offers for ACME-A9", "2026-03-06"),
                  "company/threads/filed.md": topic("Filed card", "2026-03-06", "streams: [beta-launch]\n"),
                  "company/threads/stale.md": topic("Stale card", "2026-01-06")})
    for part in (decided(1, "2026-03-05"), decided(2, "2026-02-08", None), decided(3, "2026-02-07"),
                 decided(4, "2026-03-04"), decided(5, "2026-03-04", "beta-launch"), decided(6, "2026-03-11")):
        files.update(part)
    out = out_of(files, "full")
    expect("facts, newest first", out, present=(
        "Last proposals: 2026-03-01\n",
        "Unfiled facts of the last 30 days (id | date | title), newest first:\ntopic:free | 2026-03-06 | Offers for\n"
        "decision:0001 | 2026-03-05 | Supplier 1\ndecision:0002 | 2026-02-08 | Supplier 2\n\nOpen streams:\n",),
        absent=("decision:0003", "decision:0004", "decision:0005", "decision:0006", "topic:filed", "topic:stale",
                "left out", "room:", "ACME-"))
    expect("open streams and refusals", out, present=(
        f"- Beta launch (beta-launch)\n  question: {QUESTION}\n  line (as of 2026-03-04): You chose a flat price; "
        "the store listing is next.\n  done when: The first users are in.\n  open items: 3\n",
        "Refused, not proposed again without new facts:\n- 2026-03-04 open: office move\n"
        "- beta-launch: 2026-03-04 split: one subject\n"), absent=("- Old (old)",))
    empty = {"streams/README.md": index(open_=("- none",)), "company/state.md": state()}
    expect("empty", out_of(empty, "empty"), present=("Last proposals: none", "newest first:\n- none\n",
                                                      "Open streams:\n- none\n", "new facts:\n- none\n"))
    many = dict(empty, **{f"company/threads/t{n:02d}.md": topic(f"Card {n}", "2026-03-06") for n in range(62)})
    out = out_of(many, "capped")
    expect("capped", out, present=("(2 older facts left out)",))
    if out.count("topic:") != 60:
        errors.append(f"{label}group cap: {out.count('topic:')} facts")

    head = "room: 13 open, over 12: include one merge or one close"
    expect("at the soft limit", out_of(crowd(12), "12"), absent=("room:",))
    expect("closed streams do not count", out_of(crowd(13, closed=(0,)), "closed"), absent=("room:",))
    expect("nothing shared", out_of(crowd(), "alone"), present=(head + "\n",), absent=("closest pair",))
    shared = dict(share=((3, "harbor"), (7, "harbor"), (8, "quartz"), (9, "quartz"), (8, "maple"), (9, "maple")))
    expect("closest pair", out_of(crowd(**shared), "pair"), present=(head + "; closest pair: s08 and s09\n",))
    expect("tie by slug", out_of(crowd(share=((5, "harbor"), (6, "harbor"), (1, "quartz"), (9, "quartz"))), "tie"),
           present=("closest pair: s01 and s09",))
    expect("shared references", out_of(crowd(refs=((2, "https://example.com/a"), (4, "https://example.com/a"))), "refs"),
           present=("closest pair: s02 and s04",))
    for number, other in ((8, "s09"), (9, "s08")):
        tail = {number: f"\n## Refused\n- 2026-03-04 merge with {other}: two subjects.\n"}
        expect("refused pair", out_of(crowd(tails=tail, **shared), "refused"), present=("closest pair: s03 and s07",))

    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, {"company/state.md": state()})
        w.refused("group without streams/", "group", fragment="update the hq")


def shut(slug="beta-launch", events=None, **changes):
    """A closed stream."""
    return stream(slug, events=events, status="closed", closed="2026-03-04", **changes)


def lifecycle_cases(errors, c):
    """Front end writes, reopening, merging, splitting and promotion."""
    none = ("- none",)
    created = {"streams/hiring/stream.md": page(title="Hiring", line="You want a first hire.", opened="2026-03-04",
                                                _body="\n# Hiring\n"),
               "streams/hiring/events.md": "# Events: Hiring\n\n- none\n",
               "streams/README.md": index(open_=(row(), row("hiring", "Hiring")))}
    c.check("front end create with no items", hq(), created)

    closing = dict(shut(events=diary("- 2026-03-04 position: You closed Beta launch: the beta is out.", OLD_EVENT)),
                   **{"streams/README.md": index(open_=none, closed=(closed_row(),))})
    c.check("front end close with items still open", hq(item(), item("ACME-A2")), closing)
    closed_hq = hq(item(), **closing)
    c.check("item of a closed stream closed later", closed_hq, {"company/state.md": state()})
    c.check("closed in the same commit as the item", hq(item()), dict(closing, **{"company/state.md": state()}))
    reopened = dict(stream(events=diary("- 2026-03-04 position: You reopened Beta launch.",
                                        "- 2026-03-04 position: You closed Beta launch: the beta is out.", OLD_EVENT)),
                    **{"streams/README.md": index()})
    c.check("reopen", closed_hq, reopened)
    c.check("reopen keeping closed", closed_hq, dict(reopened, **stream(
        closed="2026-03-04", events=reopened["streams/beta-launch/events.md"])), want=("only for a closed stream",))

    # merge: beta-launch (A) into hiring (B); an old record keeps naming A
    decided = "- 2026-02-18 decision: You chose. (see decisions/0007-flat-price.md)"
    own = "- 2026-02-19 done: The first interview happened."
    merge_before = hq(item(), **stream(events=diary(OLD_EVENT, decided)), **stream("hiring", events=diary(own)),
                      **{"streams/README.md": index(open_=(row(), row("hiring"))),
                         "decisions/0007-flat-price.md": record(), "company/threads/a.md": card("[beta-launch]")})
    said = "- 2026-03-04 position: You joined Beta launch into hiring."
    merged = dict(shut(merged_into="hiring", events=diary("- none")),
                  **stream("hiring", events=diary(said, OLD_EVENT, own, decided)),
                  **{"streams/README.md": index(open_=(row("hiring"),), closed=(closed_row(),)),
                     "company/state.md": state(item(marker="; stream hiring")), "company/threads/a.md": card("[hiring]")})
    c.check("merge", merge_before, merged)
    c.check("merge leaving the old marker and card", merge_before, dict(merged, **{
        "company/state.md": state(item()), "company/threads/a.md": card("[beta-launch]")}))
    merged_base = dict(merge_before, **merged)
    c.check("old marker on a merged stream, item closed with its event", dict(merged_base, **{"company/state.md": state(item())}),
            dict(stream("hiring", events=diary(NEW_EVENT, said, OLD_EVENT, own, decided)), **{"company/state.md": state()}))
    c.check("old marker on a merged stream, outcome missing", dict(merged_base, **{"company/state.md": state(item())}),
            {"company/state.md": state()}, want=("ACME-A1 left the list with no new event: add the outcome to streams/hiring/",))
    c.check("merge that loses events", merge_before, dict(merged, **stream("hiring", events=diary(said, decided))),
            want=("events were lost",))
    c.check("merge leaving a duplicate", merge_before,
            dict(merged, **shut(merged_into="hiring", events=diary(OLD_EVENT))), want=("the same event",))
    if not script.threads.card_problems("a", card_full("[hiring, hiring]")):
        errors.append(f"{c.label}a card listing a stream twice is not flagged")

    # split: store-page out of beta-launch
    moved = "- 2026-02-24 done: The store page is drafted."
    split_before = hq(item(), item("ACME-A2"), **stream(events=diary(moved, decided)),
                      **{"decisions/0007-flat-price.md": record()})
    kept_said = "- 2026-03-04 position: You split the store page out of Beta launch."
    born_said = "- 2026-03-04 position: The store page started from Beta launch."
    split = dict(stream(events=diary(kept_said, decided)),
                 **stream("store-page", split_from="beta-launch", events=diary(born_said, moved)),
                 **{"streams/README.md": index(open_=(row(), row("store-page"))),
                    "company/state.md": state(item(), item("ACME-A2", marker="; stream store-page"))})
    c.check("split", split_before, split)
    split_base = dict(split_before, **split)
    c.check("split with an event in both", split_before, dict(split, **stream(events=diary(kept_said, moved, decided))),
            want=("the same event",))
    c.check("split that loses events", split_before, {
        **split, **stream(events=diary(decided)), **stream("store-page", split_from="beta-launch", events=diary("- none"))},
        want=("events were lost",))
    c.check("record whose event moved in a split", split_base, dict(
        stream(events=diary(kept_said)), **stream("store-page", split_from="beta-launch", events=diary(born_said, moved, decided))))
    c.check("record with no event in any diary", split_base, stream(events=diary(kept_said, OLD_EVENT)),
            want=("points to this record",))
    after = dict(stream("store-page", split_from="beta-launch",
                        events=diary("- 2026-03-04 done: The store page is live.", born_said, moved)),
                 **{"company/state.md": state(item())})
    spanning_split(errors, c, split_before, split, after)
    c.check("split family, outcome missing", split_base, {"company/state.md": state(item())},
            want=("ACME-A2 left the list with no new event: add the outcome to streams/store-page/",))

    task = "- ACME-T1 [low]: Call (since 2026-03-02; stream beta-launch)"
    before = hq(**{"company/todo.md": todo((task,))})
    promoted = {"company/todo.md": todo(), "company/state.md": state(item("ACME-A3"))}
    c.check("promotion", before, promoted)
    c.check("promotion to a decision", before, {"company/todo.md": todo(), "company/state.md": state(item("ACME-D3", kind="decide"))})
    c.check("promotion into a split stream", {**before, **split, "company/state.md": state(), "decisions/0007-flat-price.md": record()},
            {"company/todo.md": todo(), "company/state.md": state(item("ACME-A3", marker="; stream store-page"))})
    c.check("new item of another family is no promotion", dict(before, **stream(
        "hiring", events=diary(own)), **{"streams/README.md": index(open_=(row(), row("hiring")))}),
        {"company/todo.md": todo(), "company/state.md": state(item("ACME-A3", marker="; stream hiring"))},
        want=("ACME-T1 left",))
    c.check("an existing item is no promotion", hq(item(), **{"company/todo.md": todo((task,))}),
            {"company/todo.md": todo()}, want=("ACME-T1 left",))
    c.check("a task done is no promotion", before, {
        "company/todo.md": todo(done=("- ACME-T1 [low]: Call (done 2026-03-04)",)),
        "company/state.md": state(item("ACME-A3"))}, want=("ACME-T1 left",))


def spanning_split(errors, c, start, split, after):
    """An item closed after a split, its event in the new stream, checked from before the split."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        write(root, start)
        commit(root)
        write(root, split)
        commit(root)
        write(root, after)
        commit(root)
        code, out = run(root, "--base", "HEAD~2", env=c.env)
    if code != 0 or "verdict: ok" not in out:
        errors.append(f"{c.label}--base from before a split: exit {code}: {out}")


def git_cases(errors, c):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        write(root, hq(item()))
        code, out = run(root, env=c.env)
        if code != 0 or "note: not a git work tree" not in out or "verdict: ok" not in out:
            errors.append(f"{c.label}not a repository: {out}")
        git(root, "init", "-q")
        code, out = run(root, "--base", "HEAD", env=c.env)
        if code != 0 or "note: no commit yet" not in out or "verdict: ok" not in out:
            errors.append(f"{c.label}no commit: {out}")
        commit(root)
        write(root, {"company/state.md": state()})
        commit(root)
        code, out = run(root, env=c.env)
        if "verdict: ok" not in out:
            errors.append(f"{c.label}committed closing against HEAD: {out}")
        code, out = run(root, "--base", "HEAD~1", env=c.env)
        if code != 0 or "ACME-A1 left the list" not in out:
            errors.append(f"{c.label}--base HEAD~1: exit {code}: {out}")
        for bad in ("--output=x", "-x", "nope"):
            code, _ = run(root, "--base", bad, env=c.env)
            if code != 2:
                errors.append(f"{c.label}--base {bad}: exit {code}, expected 2")
    with tempfile.TemporaryDirectory() as tmp:  # an hq in a subfolder of a repository
        root = Path(tmp)
        git(root, "init", "-q")
        write(root / "hq", hq(item()))
        commit(root)
        write(root / "hq", {"company/state.md": state()})
        _, out = run(root / "hq", env=c.env)
        if "ACME-A1 left the list" not in out:
            errors.append(f"{c.label}hq in a subfolder: {out}")
    with tempfile.TemporaryDirectory() as tmp:
        code, out = run(tmp, env=c.env)
        if code != 0 or "note: no streams/: nothing to check" not in out or "verdict: ok" not in out:
            errors.append(f"{c.label}an hq without streams/: {out}")
    for args in (("nope-dir",), ("--nope",), ("--app-line",)):
        code, _ = run(*args, env=c.env, today=None)
        if code != 2:
            errors.append(f"{c.label}arguments {args}: exit {code}, expected 2")


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts}


class Writer:
    """A temporary git hq on which scripts/streams.py runs."""

    def __init__(self, errors, root, env, label, files):
        self.errors, self.root, self.env, self.label = errors, root, env, label
        git(root, "init", "-q")
        write(root, files)
        commit(root)

    def cli(self, *args, text=None):
        return run(*args, "--hq", self.root, env=self.env, script_path=WRITER, text=text)

    def ok(self, name, *args, text=None, present=()):
        code, out = self.cli(*args, text=text)
        if code != 0 or "verdict: ok" not in out or not all(x in out for x in present):
            self.errors.append(f"{self.label}writer {name!r}: exit {code}:\n{out}")
        commit(self.root)
        return out

    def refused(self, name, *args, text=None, fragment=""):
        before = snapshot(self.root)
        code, out = self.cli(*args, text=text)
        one = out.startswith("refused: ") and out.count("\n") == 1 and fragment in out
        if code != 1 or not one or snapshot(self.root) != before:
            self.errors.append(f"{self.label}writer refusal {name!r}: exit {code}, changed {snapshot(self.root) != before}:\n{out}")

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def expect(self, name, rel, *fragments, absent=()):
        text = self.read(rel)
        if not all(f in text for f in fragments) or any(a in text for a in absent):
            self.errors.append(f"{self.label}writer {name!r}: unexpected {rel}:\n{text}")


def proposal(title="Supplier choice", facts=(), **extra):
    return dict({"title": title, "question": "Which supplier do we pick?", "about": "Choosing the supplier: price and dates.",
                 "line": "You are comparing two offers.", "keywords": ["supplier", "offer"], "facts": list(facts)}, **extra)


def as_json(*proposals):
    return json.dumps({"proposals": list(proposals)})


def writer_cases(errors, env, label):
    decided = "# 0007. Flat price\n- Date: 2026-03-04\n- Summary: Flat price for the beta\n- Stream: none\n"
    topic = card_full("[]").replace("title: T", "title: Offers").replace("line: You started.",
                                                                        "line: You compared ACME-A9 offers.")
    base = hq(item(), **stream(_body="\n# Beta launch\n\nKept body.\n", owner="someone"),
              **{"decisions/0007-flat-price.md": decided, "company/threads/offers.md": topic})
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, base)
        note = ("note", "beta-launch", "--kind", "done", "--text", "The testers are invited.")
        w.ok("note", *note, "--line", "You wait for the testers: two said yes.", "--show", present=(f"question: {QUESTION}",))
        w.expect("note keeps unknown fields", "streams/beta-launch/stream.md", "owner: someone", "Kept body.",
                 'line: "You wait for the testers: two said yes."', f"line_as_of: {TODAY}", f"updated: {TODAY}")
        w.expect("note on top", "streams/beta-launch/events.md", f"- {TODAY} done: The testers are invited.\n{OLD_EVENT}")
        w.refused("same event twice", *note, "--line-unchanged", fragment="already")
        w.refused("no line option", *note)
        w.refused("bad kind", "note", "beta-launch", "--kind", "note", "--text", "x.", "--line-unchanged")
        w.refused("code in text", "note", "beta-launch", "--kind", "done", "--text", "ACME-A1 done.", "--line-unchanged")
        w.refused("fact without ref", "note", "beta-launch", "--kind", "fact", "--text", "x.", "--line-unchanged")
        w.refused("missing ref", "note", "beta-launch", "--kind", "done", "--text", "x.", "--ref", "nope.md",
                  "--line-unchanged", fragment="does not exist")
        w.refused("long line", *note[:-1], "Other.", "--line", "x" * 161)
        w.refused("unknown stream", "note", "nope", "--kind", "done", "--text", "x.", "--line-unchanged")
        for n in range(6):
            w.ok("older note", "note", "beta-launch", "--kind", "done", "--text", f"Step {n}.", "--date", "2026-02-21",
                 "--line-unchanged")
        code, out = w.cli("note", "beta-launch", "--kind", "done", "--text", "Ninth.", "--date", "2026-02-21",
                          "--line-unchanged")
        if code != 0 or "fit check" in out:
            errors.append(f"{label}writer ninth event: exit {code}:\n{out}")
        commit(w.root)
        w.ok("tenth event", "note", "beta-launch", "--kind", "done", "--text", "Tenth.", "--line-unchanged",
             present=("fit check: does each event help to answer the question? 4 or more that do not: propose a split",
                      f"question: {QUESTION}"))
        w.expect("date order", "streams/beta-launch/events.md",
                 "- 2026-02-21 done: Step 5.\n- 2026-02-21 done: Step 4.", "Step 0.\n" + OLD_EVENT)

        w.ok("refuse split", "refuse", "split", "beta-launch", "--words", "one subject")
        w.expect("refuse split", "streams/beta-launch/stream.md", f"## Refused\n- {TODAY} split: one subject")
        w.ok("refuse open", "refuse", "open", "--words", "office move")
        w.ok("proposed", "proposed")
        w.expect("index keeps", "streams/README.md", f"Last proposals: {TODAY}", f"## Refused\n\n- {TODAY} open: office move")

        event = "event:beta-launch:" + hashlib.sha1(OLD_EVENT.encode()).hexdigest()[:8]
        offers = as_json(proposal("Ignored"), proposal(facts=["decision:0007", "topic:offers", event, "item:ACME-A1"],
                                                        done_when="A contract is signed."))
        w.refused("bad pick", "open", "--from", "-", "--pick", "3", text=offers)
        w.refused("not json", "open", "--from", "-", text="x")
        w.refused("unknown fact", "open", "--from", "-", text=as_json(proposal(facts=["decision:0099"])))
        taken_slug(errors, w)
        w.refused("slug none", "open", "--from", "-", text=as_json(proposal("None")))
        w.refused("bar", "open", "--from", "-", text=as_json(proposal(question="a | b?")))
        w.refused("no question", "open", "--from", "-", text=as_json(proposal(question="")))
        out = w.ok("open", "open", "--from", "-", "--pick", "1", text=offers, present=("item of supplier-choice: ACME-A1",))
        w.expect("open events", "streams/supplier-choice/events.md",
                 "- 2026-03-04 decision: Flat price for the beta (see decisions/0007-flat-price.md)",
                 OLD_EVENT, absent=("position:", "company/threads/"))
        w.expect("event moved", "streams/beta-launch/events.md", "Tenth.", absent=(OLD_EVENT,))
        w.expect("card tagged", "company/threads/offers.md", "streams: [supplier-choice]", "updated: 2026-03-04")
        w.expect("page", "streams/supplier-choice/stream.md", "done_when: A contract is signed.", "question: Which supplier",
                 'about: "Choosing the supplier: price and dates."')
        for bad, why in (("The new supplier we pick", "1 to 4 words"), ("Which supplier?", "not be a question"),
                         ("s" * 61, "at most 60")):
            w.refused(f"title {bad!r}", "open", "--from", "-", text=as_json(proposal(bad)), fragment=why)
        long = "Straordinariamente lunghissima denominazione fornitrice"
        w.ok("slug cut", "open", "--from", "-", text=as_json(proposal(long)))
        if not (w.root / "streams/straordinariamente-lunghissima/stream.md").is_file():
            errors.append(f"{label}writer slug cut: {sorted(p.name for p in (w.root / 'streams').iterdir())}")

        split = proposal("Store page", split_from="beta-launch", split_text="The store page started from the beta.",
                         split_text_from="You split the store page out.")
        w.refused("split without texts", "open", "--from", "-", text=as_json(proposal("X", split_from="beta-launch")))
        w.ok("split", "open", "--from", "-", text=as_json(split))
        w.expect("split page", "streams/store-page/stream.md", "split_from: beta-launch")
        w.expect("split old", "streams/beta-launch/events.md", "You split the store page out.")

        w.ok("refuse merge", "refuse", "merge", "store-page", "--with", "supplier-choice", "--words", "two subjects")
        w.ok("merge", "merge", "beta-launch", "--into", "supplier-choice", "--text", "You joined the two.",
             "--question", "Is the beta supplied?", "--about", "Beta and supplier.")
        w.expect("merged source", "streams/beta-launch/stream.md", "status: closed", "merged_into: supplier-choice")
        w.expect("merged diary", "streams/beta-launch/events.md", "- none")
        w.expect("merged target", "streams/supplier-choice/stream.md", "keywords: [supplier, offer, beta, price]",
                 "question: Is the beta supplied?")
        w.expect("retagged item", "company/state.md", "stream supplier-choice)")
        w.refused("reopen of a merged one", "reopen", "beta-launch", "--text", "Again.", fragment="merged")
        w.ok("note on a merged slug", "note", "beta-launch", "--kind", "done", "--text", "Merged note.", "--line-unchanged")
        w.expect("resolved", "streams/supplier-choice/events.md", "Merged note.")

        w.ok("close", "close", "supplier-choice", "--text", "You closed the supplier choice.", "--line", "You picked one.")
        w.expect("closed line", "streams/README.md", "- [Supplier choice](supplier-choice/stream.md)\n")
        w.refused("close twice", "close", "supplier-choice", "--text", "x.")
        w.refused("bad note on closed", "note", "supplier-choice", "--kind", "fact", "--text", "x.", "--line-unchanged")
        w.refused("refuse reopen of an open one", "refuse", "reopen", "store-page", "--words", "no", fragment="not closed")
        out = w.ok("note on closed, by the merged slug", "note", "beta-launch", "--kind", "done", "--text", "A new offer came.",
                   "--line", "You are comparing again.", present=("closed stream: noted, it stays closed",))
        w.expect("stays closed", "streams/supplier-choice/stream.md", "status: closed", f"closed: {TODAY}",
                 "You are comparing again.")
        w.expect("noted on closed", "streams/supplier-choice/events.md", "A new offer came.")
        w.expect("index line stays", "streams/README.md", "- [Supplier choice](supplier-choice/stream.md)\n")
        w.expect("source stays closed", "streams/beta-launch/stream.md", "status: closed")
        w.ok("line on closed", "line", "supplier-choice", "--line", "You are still comparing.")
        w.expect("line on closed", "streams/supplier-choice/stream.md", "status: closed", "You are still comparing.")
        w.ok("refuse reopen", "refuse", "reopen", "supplier-choice", "--words", "it is over")
        w.expect("reopen refused", "streams/supplier-choice/stream.md", f"- {TODAY} reopen: it is over", "status: closed")
        w.ok("reopen", "reopen", "supplier-choice", "--text", "You reopened it.")
        w.expect("reopened", "streams/supplier-choice/stream.md", "status: open", absent=("closed: ",))
        w.expect("reopened diary", "streams/supplier-choice/events.md", "You reopened it.", "A new offer came.")
        out = w.ok("note on open", "note", "supplier-choice", "--kind", "done", "--text", "Another.", "--line-unchanged")
        if "closed stream" in out:
            errors.append(f"{label}writer note on an open stream says closed: {out}")
        w.refused("reopen an open one", "reopen", "supplier-choice", "--text", "x.", fragment="not closed")
        (w.root / "streams/README.md").write_text("# Streams\n\nMy intro.\n\n## Open\n\n- none\n", encoding="utf-8")
        w.ok("index", "index")
        w.expect("index rebuilt", "streams/README.md", "My intro.", "Last proposals: none", "## Closed", "store-page/stream.md")

        code, out = w.cli("list", "--events", "store-page")
        facts = ("decision:0007", "event:store-page:", "Existing streams:", "Store page")
        if code != 0 or not all(f in out for f in facts) or "item:ACME-A1" in out or "ACME-A9" in out or "topic:offers" in out:
            errors.append(f"{label}writer list: exit {code}:\n{out}")

    line_cases(errors, env, label)
    split_cases(errors, env, label)
    topic_cases(errors, env, label)
    tag_cases(errors, env, label)
    listed_cases(errors, env, label)
    split_left_cases(errors, env, label)
    fit_cases(errors, env, label)
    instruction_cases(errors, env, label)
    part_cases(errors, env, label)
    cut_cases(errors, env, label)
    find_cases(errors, env, label)
    slug_cases(errors, env, label)

    with tempfile.TemporaryDirectory() as tmp:  # a write that fails half way changes nothing
        w = Writer(errors, Path(tmp), env, label, hq())
        folder = w.root / "streams" / "beta-launch"
        folder.chmod(0o500)
        try:
            if not os.access(folder, os.W_OK):
                w.refused("unwritable folder", "close", "beta-launch", "--text", "You closed it.", fragment="cannot write")
                new = as_json(proposal(facts=["event:beta-launch:" + hashlib.sha1(OLD_EVENT.encode()).hexdigest()[:8]]))
                w.refused("unwritable source", "open", "--from", "-", text=new, fragment="cannot write")
        finally:
            folder.chmod(0o755)

    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, {"company/state.md": state()})
        w.refused("no streams/", "note", "x", "--kind", "done", "--text", "x.", "--line-unchanged", fragment="update the hq")


def line_cases(errors, env, label):
    """`line` checks a line without an event."""
    card_ = {"company/threads/a.md": topic("Offers", "2026-03-06", "streams: [beta-launch]\n")}
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, hq(**card_))
        diary_before = w.read("streams/beta-launch/events.md")
        w.refused("line without an answer", "line", "beta-launch")
        w.refused("both answers", "line", "beta-launch", "--line", "x.", "--line-unchanged")
        w.refused("long answer", "line", "beta-launch", "--line", "x" * 161)
        out = w.ok("line unchanged", "line", "beta-launch", "--line-unchanged")
        if "is older than" in out:
            errors.append(f"{label}writer line leaves the warning: {out}")
        w.expect("checked", "streams/beta-launch/stream.md", f"line_as_of: {TODAY}", f"updated: {TODAY}",
                 "You chose a flat price")
        w.ok("new line", "line", "beta-launch", "--line", "The listing is live.")
        w.expect("rewritten", "streams/beta-launch/stream.md", "line: The listing is live.")
        if w.read("streams/beta-launch/events.md") != diary_before:
            errors.append(f"{label}writer line added an event")


def split_cases(errors, env, label):
    """A split or a move that leaves small streams is not flagged or folded."""
    lines = [f"- 2026-02-20 done: Step {n}." for n in range(3)]
    fact = "event:beta-launch:" + hashlib.sha1(lines[0].encode()).hexdigest()[:8]
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, hq(**stream(events=diary(*lines))))
        out = w.ok("small split", "open", "--from", "-", text=as_json(proposal(
            "Price", facts=[fact], split_from="beta-launch", split_text="Price started.", split_text_from="You split it.")))
        if "warning:" in out or "fold" in out:
            errors.append(f"{label}writer small split: {out}")


def topic_cases(errors, env, label):
    """A topic card is tagged, gives no event, and a tagged one is filed."""
    bare = topic("Bare card", "2026-03-06").replace("line: Ok.\n", "")
    files = dict(EMPTY, **{"company/threads/bare.md": bare,
                           "company/threads/offers.md": topic("Offers", "2026-03-06"),
                           "company/threads/free.md": topic("Free card", "2026-03-06")})
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        out = w.ok("only topics", "open", "--from", "-", text=as_json(proposal(facts=["topic:bare", "topic:offers"])))
        if "skipped" in out:
            errors.append(f"{label}writer only topics: {out}")
        w.expect("no line card tagged", "company/threads/bare.md", "streams: [supplier-choice]")
        w.expect("card tagged", "company/threads/offers.md", "streams: [supplier-choice]")
        w.expect("empty diary", "streams/supplier-choice/events.md", "- none", absent=("position:",))
        for name, args, present, absent in (
                ("list", ("list",), ("topic:free",), ("topic:bare", "topic:offers")),
                ("list estimate", ("list", "--estimate"), ("facts: 1\n",), ()),
                ("list with events", ("list", "--events", "supplier-choice"),
                 ("topic:free", "topic:bare", "topic:offers"), ()),
                ("group", ("group",), ("topic:free",), ("topic:bare", "topic:offers"))):
            code, out = w.cli(*args)
            if code != 0 or not all(x in out for x in present) or any(x in out for x in absent):
                errors.append(f"{label}writer {name} of tagged cards: exit {code}:\n{out}")


def to_tag(*ids):
    """The body of the Beta launch page with these ids under "## To tag"."""
    return "\n# Beta launch\n\n## To tag\n\n" + "".join(f"- {x}\n" for x in ids)


def format_cases(errors, c):
    """The "## To tag" section and the note about what it still lists."""
    refused = "\n## Refused\n- 2026-03-04 split: no.\n"
    good = to_tag("topic:offers", "item:ACME-A1", "item:ACME-T2", "item:ACME-D3")
    for name, body in (("plain", good), ("after Links and Refused", "\n# Beta launch\n\n## Links\n- y\n" + refused
                        + "\n## To tag\n\n- topic:offers\n\n- item:ACME-A1\n\n")):
        found = script.page_problems(page(_body=body))
        if found:
            errors.append(f"{c.label}To tag {name!r} is flagged: {found}")
    bad = [("other line", to_tag("topic:offers") + "some text\n", "is not '- topic:"),
           ("other kind", to_tag("decision:0007"), "is not '- topic:"),
           ("bad slug", to_tag("topic:No Pe"), "is not '- topic:"), ("bad code", to_tag("item:ACME-X1"), "is not '- topic:"),
           ("duplicate", to_tag("topic:offers", "topic:offers"), "is there twice"),
           ("empty", "\n# Beta launch\n\n## To tag\n\n", "is empty"),
           ("not last", to_tag("topic:offers") + refused, "is not the last one"),
           ("twice", to_tag("topic:offers") + "\n## To tag\n- item:ACME-A1\n", "more than once")]
    for name, body, fragment in bad:
        found = script.page_problems(page(_body=body))
        if not any(fragment in x for x in found):
            errors.append(f"{c.label}To tag case {name!r}: expected {fragment!r}, got {found}")
    note = 'note: 3 id(s) still listed under "## To tag": streams.py tag'
    both = hq(**stream(_body=to_tag("topic:offers", "item:ACME-A1")),
              **stream("hiring", events=diary("- none"), _body=to_tag("item:ACME-A2")),
              **{"streams/README.md": index(open_=(row(), row("hiring")))})
    c.check("To tag: one note", both, present=(note, "verdict: ok"))
    c.check("To tag: no note without ids", hq(), absent=("To tag",))
    c.check("To tag: a problem in the hq", hq(**stream(_body=to_tag("topic:offers") + "x\n")), want=("is not '- topic:",))


def tag_hq(*ids, lines=(), today_page=None, **files):
    """A hq whose Beta launch stream lists these ids."""
    extra = {"updated": today_page} if today_page else {}
    return hq(*lines, **dict(stream(_body=to_tag(*ids), **extra), **files))


def tag_cases(errors, env, label):
    """`tag` tags the cards, marks the items and keeps only what may be tagged later."""
    minimum = script.minimum_version()
    prefix = "[ceo-of-agents] app session"
    offers = {"company/threads/offers.md": topic("Offers", "2026-03-06")}
    plain = item(marker="")

    def writer(tmp, files):
        return Writer(errors, Path(tmp), env, label, files)

    def said(name, out, *fragments):
        if not all(x in out for x in fragments):
            errors.append(f"{label}tag {name}: expected {fragments} in:\n{out}")

    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, tag_hq(
            "topic:offers", "topic:gone", "item:ACME-A1", "item:ACME-A2", "item:ACME-A3", "item:ACME-A9", "item:ACME-A4",
            "item:ACME-A5", "item:ACME-T1", lines=(
                item(marker="; by engineering"),
                item("ACME-A2", marker="", indent="  ") + " [escalate: holding]; history in company/log.md",
                item("ACME-A3", text="approve, see company/scheduled/weekly-report.md", marker="; by cos"),
                item("ACME-A4", marker="; stream hiring"), item("ACME-A5")),
            **offers, **{"company/todo.md": todo(("- ACME-T1 [low]: Call (since 2026-03-02)",))},
            **stream("hiring", events=diary("- none"), title="Hiring", _body="\n# Hiring\n"),
            **{"streams/README.md": index(open_=(row(), row("hiring", "Hiring")))}))
        out = w.ok("tag", "tag", "--terminal", present=("tagged: 1 card(s), 3 item(s); left: 0",))
        said("messages", out, "dropped topic:gone: no readable topic card",
             "dropped item:ACME-A3: the line belongs to a scheduled task",
             "dropped item:ACME-A9: not open any more: note its outcome if the diary lacks it",
             "dropped item:ACME-A4: already marked with another stream (stream hiring)",
             "dropped item:ACME-A5: already marked with stream beta-launch")
        w.expect("markers", "company/state.md", "(since 2026-03-02; by engineering; stream beta-launch)",
                 "  - ACME-A2 [normal] {ok}: approve the listing (due 2026-03) (since 2026-03-02; stream beta-launch)"
                 " [escalate: holding]; history in company/log.md", "(since 2026-03-02; by cos)", "; stream hiring)")
        w.expect("todo marker", "company/todo.md", "(since 2026-03-02; stream beta-launch)")
        w.expect("card", "company/threads/offers.md", "streams: [beta-launch]", "updated: 2026-03-06")
        w.expect("section gone", "streams/beta-launch/stream.md", f"updated: {TODAY}", "line_as_of: 2026-03-04",
                 "# Beta launch\n", absent=("To tag", "item:"))
        before = snapshot(w.root)
        code, out = w.cli("tag", "--terminal")
        if code != 0 or out != "nothing to tag\n" or snapshot(w.root) != before:
            errors.append(f"{label}tag second run: exit {code}:\n{out}")

    below = minimum.split(".")
    below = ".".join(below[:-1] + [str(int(below[-1]) - 1)]) if int(below[-1]) else f"{int(below[0]) - 1}.99.99"
    for name, args, reason in (("neither", (), "pass --app-line or --terminal"),
                               ("old app", ("--app-line", f"{prefix} (app {below}): x"), "update the app first")):
        with tempfile.TemporaryDirectory() as tmp:
            w = writer(tmp, tag_hq("topic:offers", "item:ACME-A1", lines=(plain,), today_page="2026-03-20", **offers))
            out = w.ok(f"tag {name}", "tag", *args, present=("tagged: 1 card(s), 0 item(s); left: 1",))
            said(name, out, "kept item:ACME-A1 listed for beta-launch: ", reason)
            w.expect("kept", "streams/beta-launch/stream.md", "## To tag\n\n- item:ACME-A1\n", "updated: 2026-03-20",
                     absent=("topic:offers",))
            w.expect("unmarked", "company/state.md", plain, absent=("stream ",))
            w.expect("card", "company/threads/offers.md", "streams: [beta-launch]")
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, tag_hq("item:ACME-A1", lines=(item(marker="; stream gone"),)))
        code, out = w.cli("tag", "--terminal")
        if code != 0 or "already marked with another stream (stream gone)" not in out:
            errors.append(f"{label}tag unknown marker: exit {code}:\n{out}")
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, tag_hq("item:ACME-A1", lines=(plain,)))
        w.ok("tag app at the minimum", "tag", "--app-line", f"{prefix} (app {minimum}): x",
             present=("tagged: 0 card(s), 1 item(s); left: 0",))
        w.refused("both options", "tag", "--terminal", "--app-line", "x")
        w.refused("unknown slug", "tag", "nope", "--terminal", fragment="no readable stream")
        w.refused("bad slug", "tag", "../x", "--terminal", fragment="valid stream slug")
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, tag_hq("item:ACME-A1", "note", lines=(plain,)))
        w.refused("malformed section", "tag", "--terminal", fragment="is not '- topic:")

    # The budget of company/state.md, in bytes: the second marker does not fit, a later one in todo.md does.
    wide = item(text="\u00e9" * 100, marker="")
    short = item("ACME-A2", marker="")
    base = state(wide, short)
    room = len("; stream beta-launch".encode())
    pad = script.STATE_MAX - len(base.encode()) - room - 5
    padded = base + "\n## Notes\n" + "x" * (pad - len("\n## Notes\n") - 1) + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, tag_hq("item:ACME-A1", "item:ACME-A2", "item:ACME-T1", **{
            "company/state.md": padded, "company/todo.md": todo(("- ACME-T1 [low]: Call (since 2026-03-02)",))}))
        out = w.ok("tag budget", "tag", "--terminal", present=("tagged: 0 card(s), 2 item(s); left: 1",))
        said("budget", out, "kept item:ACME-A2 listed for beta-launch: company/state.md would be over 8192 bytes")
        w.expect("first fits", "company/state.md", "(since 2026-03-02; stream beta-launch)")
        w.expect("left", "streams/beta-launch/stream.md", "- item:ACME-A2", absent=("item:ACME-A1", "item:ACME-T1"))
        if len(w.read("company/state.md").encode()) > script.STATE_MAX:
            errors.append(f"{label}tag budget: state.md is over its budget")
    with tempfile.TemporaryDirectory() as tmp:
        long = item(text="x" * 225, marker="")
        w = writer(tmp, tag_hq("item:ACME-A1", "item:ACME-A2", lines=(long, "- ACME-A2 [low] {do}: no marker")))
        out = w.ok("tag too long", "tag", "--terminal", present=("left: 2",))
        said("too long", out, "does not fit in 300 characters", "no since marker")

    # One slug or all, a closed stream and a merged one.
    files = dict(tag_hq("topic:offers", lines=(plain, item("ACME-A2", marker="")), **offers),
                 **stream("hiring", events=diary("- none"), title="Hiring", _body="\n# Hiring\n\n## To tag\n- item:ACME-A2\n"),
                 **stream("old", events=diary("- none"), title="Old", status="closed", closed="2026-03-04",
                          merged_into="hiring", _body="\n# Old\n"))
    files["streams/README.md"] = index(open_=(row(), row("hiring", "Hiring")), closed=(closed_row("old", "Old"),))
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, files)
        w.ok("tag one merged slug", "tag", "old", "--terminal", present=("tagged: 0 card(s), 1 item(s); left: 0",))
        w.expect("target's item", "company/state.md", "ACME-A2 [normal] {ok}: approve the listing (due 2026-03) "
                 "(since 2026-03-02; stream hiring)")
        w.expect("other untouched", "streams/beta-launch/stream.md", "- topic:offers")
        w.ok("tag the rest", "tag", present=("tagged: 1 card(s), 0 item(s); left: 0",))
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, dict(tag_hq("topic:offers", "item:ACME-A1", lines=(plain,), **offers),
                             **stream(status="closed", closed="2026-03-04", _body=to_tag("topic:offers", "item:ACME-A1")),
                             **{"streams/README.md": index(open_=("- none",), closed=(closed_row(),))}))
        out = w.ok("tag a closed stream", "tag", "--terminal", present=("tagged: 1 card(s), 0 item(s); left: 0",))
        said("closed", out, "dropped item:ACME-A1: stream beta-launch is closed, no new marker")
        w.expect("no marker", "company/state.md", plain)


def listed_cases(errors, env, label):
    """Listed cards and items count as filed; merge carries the list, split leaves it."""
    cards = {f"company/threads/{n}.md": topic(f"{n.title()} card", "2026-03-06") for n in ("offers", "free", "moved")}
    items = (item(marker=""), item("ACME-A2"), item("ACME-A3", marker=""))
    base = tag_hq("topic:offers", "item:ACME-A1", "item:ACME-A2", lines=items, **cards)
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, base)
        for name, args, present, absent in (
                ("list", ("list",), ("topic:free", "item:ACME-A3"), ("topic:offers", "item:ACME-A1", "item:ACME-A2")),
                ("list events", ("list", "--events", "beta-launch"),
                 ("topic:free", "topic:offers", "item:ACME-A1", "item:ACME-A2", "item:ACME-A3"), ()),
                ("group", ("group",), ("topic:free", "open items: 2\n"), ("topic:offers",))):
            code, out = w.cli(*args)
            if code != 0 or not all(x in out for x in present) or any(x in out for x in absent):
                errors.append(f"{label}writer {name} of listed ids: exit {code}:\n{out}")

    other = stream("hiring", events=diary("- none"), title="Hiring",
                   _body="\n# Hiring\n\n## To tag\n\n- topic:free\n- item:ACME-A1\n")
    tagged = {"company/threads/moved.md": topic("Moved card", "2026-03-06", "streams: [hiring]\n")}
    files = dict(tag_hq("topic:free", "topic:moved", "topic:offers", "item:ACME-A1", "item:ACME-A3", lines=items, **cards),
                 **other, **{"streams/README.md": index(open_=(row(), row("hiring", "Hiring")))})
    files.update(tagged)
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        w.ok("merge with lists", "merge", "beta-launch", "--into", "hiring", "--text", "You joined the two.")
        w.expect("carried", "streams/hiring/stream.md",
                 "## To tag\n\n- topic:free\n- item:ACME-A1\n- topic:offers\n- item:ACME-A3\n", absent=("topic:moved",))
        w.expect("removed", "streams/beta-launch/stream.md", "merged_into: hiring", absent=("To tag",))

    files = tag_hq("topic:moved", "topic:offers", "item:ACME-A1", "item:ACME-A2", "item:ACME-A9", lines=items, **cards)
    split = proposal("Store page", facts=["topic:moved"], split_from="beta-launch", split_text="The page started.",
                     split_text_from="You split the store page out.")
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        out = w.ok("split with a list", "open", "--from", "-", text=as_json(split))
        left = [x for x in out.splitlines() if x.startswith("still on beta-launch: ")]
        want = [f"still on beta-launch: item {x}" for x in
                ("ACME-A1 approve the listing", "ACME-A2 approve the listing", "ACME-A9")]
        want.append("still on beta-launch: topic company/threads/offers.md Offers card")
        if left != want:
            errors.append(f"{label}writer split leftovers of a list: {left}")
        w.expect("list kept", "streams/beta-launch/stream.md",
                 "## To tag\n\n- topic:offers\n- item:ACME-A1\n", absent=("topic:moved",))
        w.expect("card tagged", "company/threads/moved.md", "streams: [store-page]")

    with tempfile.TemporaryDirectory() as tmp:  # a new Refused section goes before To tag; close and reopen keep it
        w = Writer(errors, Path(tmp), env, label, tag_hq("topic:offers", **cards))
        section = "## To tag\n\n- topic:offers\n"
        w.ok("refuse with a list", "refuse", "split", "beta-launch", "--words", "one subject")
        w.expect("Refused first", "streams/beta-launch/stream.md",
                 f"## Refused\n- {TODAY} split: one subject\n\n{section}")
        w.ok("close with a list", "close", "beta-launch", "--text", "You closed it.")
        w.ok("reopen with a list", "reopen", "beta-launch", "--text", "You reopened it.")
        w.expect("list untouched", "streams/beta-launch/stream.md", section)


def split_left_cases(errors, env, label):
    """A split prints what still names the old stream."""
    files = hq(item(), item("ACME-A2", marker=""),
               **{"company/threads/moved.md": topic("Moved card", "2026-03-06", "streams: [beta-launch]\n"),
                  "company/threads/kept.md": topic("Kept card", "2026-03-06", "streams: [beta-launch]\n")})
    split = proposal("Store page", facts=["topic:moved"], split_from="beta-launch", split_text="The page started.",
                     split_text_from="You split the store page out.")
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        out = w.ok("split with leftovers", "open", "--from", "-", text=as_json(split), present=(
            "still on beta-launch: item ACME-A1 approve the listing\n",
            "still on beta-launch: topic company/threads/kept.md Kept card\n"))
        if "topic company/threads/moved.md" in out or "ACME-A2" in out:
            errors.append(f"{label}writer split prints too much:\n{out}")
        w.expect("card moved", "company/threads/moved.md", "streams: [store-page]")


def fit_cases(errors, env, label):
    """The fit check comes at every 10th event only."""
    for count, due in ((10, False), (19, True)):
        lines = [f"- 2026-02-20 done: Step {n}." for n in range(count)]
        with tempfile.TemporaryDirectory() as tmp:
            w = Writer(errors, Path(tmp), env, label, hq(**stream(events=diary(*lines))))
            out = w.ok("fit", "note", "beta-launch", "--kind", "done", "--text", "Next.", "--line-unchanged")
            if ("fit check" in out) is not due:
                errors.append(f"{label}writer fit check at event {count + 1}:\n{out}")


def taken_slug(errors, w):
    """A used slug is refused and the matches of find for that title are printed."""
    before = snapshot(w.root)
    code, out = w.cli("open", "--from", "-", text=as_json(proposal("Beta launch")))
    if (code != 1 or snapshot(w.root) != before or not out.startswith("refused: ") or "taken" not in out
            or "- Beta launch (beta-launch), open\n  question: " not in out):
        errors.append(f"{w.label}writer taken slug: exit {code}:\n{out}")


EMPTY = {"streams/README.md": index(open_=("- none",)), "company/state.md": state()}


def instruction_cases(errors, env, label):
    """The one-off list states the rules and the output bound; no proposal is valid, any number opens."""
    files = dict(EMPTY, **{"streams/README.md": index(open_=("- none",), refused=("- 2026-03-04 open: office move",))},
                 **decided(1, "2026-03-04"), **decided(2, "2026-03-05"))
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        before = snapshot(w.root)
        _, out = w.cli("list")
        text = " ".join(out.split())
        bound = script.OUT_BASE + 2 * script.OUT_PER_FACT
        for want in (f"Keep the answer under {bound} tokens.", "Read all the titles before you propose",
                     "Each text is on one line and within its limit",
                     f"1 to {script.TITLE_WORDS} words, at most {script.TITLE_MAX} characters",
                     f"two joined by \"and\", at most {script.QUESTION_MAX} characters",
                     f"what belongs and what does not, at most {script.ABOUT_MAX} characters",
                     f"today's answer to the question, at most {script.LINE_MAX} characters",
                     f"keywords: 1 to {script.KEYWORDS_MAX}, each at most {script.KEYWORD_MAX} characters, with no commas",
                     f"done_when: at most {script.DONE_WHEN_MAX} characters",
                     f"split_text and split_text_from: at most {script.EVENT_TEXT_MAX} characters each",
                     "Same end, same stream", "at least 5 facts on at least 2 different days",
                     "Never add one to fill a list; none is a valid answer", "by number of facts", "similar_to",
                     "Never a stream for the upkeep of the org itself", "unless that is what the org makes",
                     "Refused, not proposed again without new facts: - 2026-03-04 open: office move"):
            if want not in text:
                errors.append(f"{label}list instructions miss {want!r}")
        for gone in ("month", "weeks that", "different weeks", "At most", "part 1 of", "dropped"):
            if gone in text:
                errors.append(f"{label}list instructions still say {gone!r}")

        for name, extra in (("zero", ()), ("zero shown", ("--show",))):
            code, out = w.cli("open", "--from", "-", *extra, text=as_json())
            if code != 0 or "no proposals" not in out or snapshot(w.root) != before:
                errors.append(f"{label}writer {name}: exit {code}:\n{out}")
        w.refused("pick of none", "open", "--from", "-", "--pick", "1", text=as_json())
        w.refused("not a list", "open", "--from", "-", text='{"proposals": {}}')

        facts = ["decision:0001", "decision:0002"]
        many = [proposal(f"Supplier {n}") for n in range(33)] + [proposal("Second", facts=facts[:1]),
                                                                 proposal("First", facts=facts)]
        many[34]["facts"] = ["item:ACME-A1", "item:ACME-A2"]
        answer = as_json(*many)
        code, out = w.cli("open", "--from", "-", "--show", text=answer)
        want = ("1. First (2 facts)\n   line: You are comparing two offers.\n   question: Which supplier do we pick?\n"
                "2. Second (1 facts)\n", "3. Supplier 0 (0 facts)", "35. Supplier 32 (0 facts)")
        if code != 0 or not all(x in out for x in want) or snapshot(w.root) != before:
            errors.append(f"{label}writer show: exit {code}:\n{out}")
        w.refused("show with pick", "open", "--from", "-", "--show", "--pick", "1", text=answer)
        w.refused("pick past the list", "open", "--from", "-", "--pick", "36", text=answer)
        w.ok("pick after sorting", "open", "--from", "-", "--pick", "2,35", text=answer,
             present=("opened: second", "opened: supplier-32"))
        if (w.root / "streams/first").exists() or (w.root / "streams/supplier-0").exists():
            errors.append(f"{label}writer pick: an unticked proposal was created")
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, EMPTY)
        w.ok("thirty five", "open", "--from", "-", text=as_json(*[proposal(f"Supplier {n}") for n in range(35)]),
             present=("opened: supplier-34",))


def scheduled_item_cases(errors, env, label):
    """open suggests no marker for the line of a scheduled task."""
    files = dict(EMPTY, **{"company/state.md": state(
        item(text="approve, see company/scheduled/weekly-report.md", marker="; by cos"), item("ACME-A2", marker=""))})
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        w.ok("items of a new stream", "open", "--from", "-",
             text=as_json(proposal(facts=["item:ACME-A1", "item:ACME-A2"])),
             present=("ACME-A1 approve, see company/scheduled/weekly-report.md "
                      "(no marker, the line belongs to a scheduled task)", "(marker: stream supplier-choice)"))


def part_cases(errors, env, label):
    """A long history is read in parts, oldest first, and no fact is left out."""
    files = dict(EMPTY)
    for n in range(1, 401):
        files.update(decided(n, f"2026-{1 + (n - 1) // 200:02d}-10", title=f"Offer {n} " + "x" * 140))
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        before = snapshot(w.root)
        code, first = w.cli("list")
        found = re.search(r"^part 1 of (\d+)$", first, re.M)
        total = int(found.group(1)) if found else 0
        if code != 0 or total < 2:
            errors.append(f"{label}writer parts: exit {code}, {total} parts")
            return
        found_so_far = as_json(proposal("Offers", facts=["decision:0001"]))
        seen, days, outputs = [], [], [first]
        for number in range(2, total + 1):
            code, out = w.cli("list", "--part", number, "--found", "-", text=found_so_far)
            want = (f"part {number} of {total}\n", "Subjects found so far, with their fact ids:\n", '"decision:0001"',
                    "whole updated list")
            if code != 0 or not all(x in out for x in want):
                errors.append(f"{label}writer part {number}: exit {code}:\n{out[:2000]}")
            outputs.append(out)
        for number, out in enumerate(outputs, 1):
            ids = re.findall(r"^decision:(\d{4}) \|", out, re.M)
            seen += map(int, ids)
            dates = sorted(re.findall(r"^decision:\d{4} \| (\S+) \|", out, re.M))
            days += dates
            bound = script.OUT_BASE + script.OUT_PER_FACT * len(seen)
            if f"Keep the answer under {bound} tokens." not in out:
                errors.append(f"{label}writer part {number}: no bound {bound}")
            listed = re.sub(r"Subjects found so far.*\n.*\n", "", out)  # the cap leaves the found list out
            if len(listed.encode()) > script.LIST_MAX:
                errors.append(f"{label}writer part {number}: {len(listed.encode())} bytes")
            last = "This is the last part" in out
            if last is not (number == total) or ("More parts follow" in out) is (number == total):
                errors.append(f"{label}writer part {number}: wrong last part line")
        if sorted(seen) != list(range(1, 401)) or days != sorted(days):
            errors.append(f"{label}writer parts: {len(seen)} facts, or not oldest period first")
        code, out = w.cli("list", "--estimate")
        estimate = re.fullmatch(rf"parts: {total}\nfacts: 400\ninput tokens: about (\d+)\noutput tokens: at most (\d+)\n", out)
        size = sum(len(x.encode()) for x in outputs) // 4
        if code != 0 or not estimate or int(estimate.group(1)) < size * 0.9 or int(estimate.group(2)) < 400 * script.OUT_PER_FACT:
            errors.append(f"{label}writer estimate: exit {code}, parts read {size} tokens:\n{out}")
        w.refused("part 0", "list", "--part", "0", fragment="from 1 to")
        w.refused("part past the end", "list", "--part", total + 1, fragment="from 1 to")
        w.refused("found without part", "list", "--found", "-", text=found_so_far, fragment="--part")
        w.refused("estimate with part", "list", "--estimate", "--part", "1")
        w.refused("found not json", "list", "--part", "2", "--found", "-", text="x", fragment="JSON")
        code, out = w.cli("list", "--part", "2", "--found", "-", text=found_so_far[:-2])
        if code != 0 or "incomplete: the answer was cut, 1 complete proposals kept" not in out:
            errors.append(f"{label}writer cut found list: exit {code}:\n{out[:500]}")
        if snapshot(w.root) != before:
            errors.append(f"{label}writer list wrote something")


def cut_cases(errors, env, label):
    """A cut answer keeps its complete proposals and says so."""
    one, two = proposal("Alpha", facts=["x:1", "x:2"]), proposal("Bravo {braces] \"quoted\"", facts=["x:3"])
    two["title"] = "Bravo {] box"
    answer = as_json(one, two)
    end_one = answer.index(json.dumps(one)) + len(json.dumps(one))
    end_two = answer.index(json.dumps(two)) + len(json.dumps(two))
    cuts = [(end_one, 1), (end_one + 2, 1), (end_one + 30, 1), (end_two - 1, 1), (end_two, 2), (end_two + 1, 2)]
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, EMPTY)
        before = snapshot(w.root)
        for at, kept in cuts:
            code, out = w.cli("open", "--from", "-", "--show", text=answer[:at])
            want = f"incomplete: the answer was cut, {kept} complete proposals kept\n1. Alpha (2 facts)"
            if code != 0 or not out.startswith(want) or ("2. Bravo" in out) is not (kept == 2):
                errors.append(f"{label}writer cut at {at}: exit {code}:\n{out}")
        for name, text in (("whole", answer), ("fenced", f"```json\n{answer}\n```\n")):
            code, out = w.cli("open", "--from", "-", "--show", text=text)
            if code != 0 or "incomplete" in out or "2. Bravo" not in out:
                errors.append(f"{label}writer {name} answer: exit {code}:\n{out}")
        for at in (0, 1, answer.index("["), answer.index("[") + 1, end_one - 1):
            w.refused(f"cut at {at}", "open", "--from", "-", text=answer[:at], fragment="JSON")
        if snapshot(w.root) != before:
            errors.append(f"{label}writer cut: --show wrote something")
        alpha = proposal("Alpha")
        cut = as_json(alpha, proposal("Bravo"))[:-30]
        w.ok("open a cut answer", "open", "--from", "-", text=cut,
             present=("incomplete: the answer was cut, 1 complete proposals kept", "opened: alpha"))
        if (w.root / "streams/bravo").exists():
            errors.append(f"{label}writer cut: the incomplete proposal was created")


def find_cases(errors, env, label):
    """find compares words with every stream, closed ones included; similar_to links."""
    def named(slug, title, words, question, **extra):
        return stream(slug, events=diary("- none"), title=title, keywords=words, question=question, about="Nothing else.",
                      _body=f"\n# {title}\n", **extra)

    files = dict(EMPTY, **named("cafe", "Caf\u00e9 supplier", "[r\u00f6ster]", "Which one now?", status="closed",
                                closed="2026-03-04"))
    for n in range(4):
        files.update(named(f"s{n}", f"Other {n}", "[zzzz]", "Is the harbor ready?"))
    files.update(named("pier", "Harbor", "[dock]", "Is it built?"))
    rows = [row(f"s{n}", f"Other {n}", "Nothing else.", "zzzz", "Is the harbor ready?") for n in range(4)]
    rows.append(row("pier", "Harbor", "Nothing else.", "dock", "Is it built?"))
    files["streams/README.md"] = index(open_=rows, closed=(closed_row("cafe", "Caf\u00e9 supplier"),))
    files.update(decided(1, "2026-03-04", title="New CAFE offer"))
    files.update(decided(2, "2026-03-05", title="Harbor works"))
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        before = snapshot(w.root)

        def find(words):
            code, out = w.cli("find", "--words", words)
            if code != 0:
                errors.append(f"{label}find {words!r}: exit {code}:\n{out}")
            return out

        closed = ("- Caf\u00e9 supplier (cafe), closed on 2026-03-04\n  question: Which one now?\n"
                  "  line: You chose a flat price; the store listing is next.\n")
        for words in ("cafe", "CAF\u00c9", "roster"):
            if find(words) != closed:
                errors.append(f"{label}find {words!r}:\n{find(words)}")
        out = find("the harbor")
        if not out.startswith("- Harbor (pier), open\n") or out.count("\n- ") != script.FIND_MAX - 1:
            errors.append(f"{label}find weights and cap:\n{out}")
        for words in ("unrelated thing", "one", ""):
            if find(words) != "no match\n":
                errors.append(f"{label}find {words!r} should not match:\n{find(words)}")
        _, out = w.cli("group")
        if ("Harbor works\ndecision:0001 | 2026-03-04 | New CAFE offer\n  maybe closed: Caf\u00e9 supplier (cafe)\n" not in out
                or out.count("maybe closed") != 1):
            errors.append(f"{label}group maybe closed:\n{out}")
        if snapshot(w.root) != before:
            errors.append(f"{label}find or group wrote something")
        w.refused("similar to nothing", "open", "--from", "-", text=as_json(proposal("Tea", similar_to="nope")))
        w.refused("similar to a path", "open", "--from", "-", text=as_json(proposal("Tea", similar_to="../x")),
                  fragment="valid stream slug")
        w.ok("similar_to", "open", "--from", "-", text=as_json(proposal("Tea supplier", similar_to="cafe")))
        w.expect("link", "streams/tea-supplier/stream.md", "## Links\n- [Caf\u00e9 supplier](../cafe/stream.md)\n")
        w.expect("old stays closed", "streams/cafe/stream.md", "status: closed")
        w.ok("refuse split after links", "refuse", "split", "tea-supplier", "--words", "one subject")
        w.ok("close linked", "close", "tea-supplier", "--text", "You closed it.")
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, {"company/state.md": state()})
        w.refused("find without streams/", "find", "--words", "beta", fragment="update the hq")


def slug_cases(errors, env, label):
    """No argument or field becomes a path before it is checked as a slug."""
    files = hq(**stream("hiring", status="closed", closed="2026-03-04", merged_into="../../outside",
                        events=diary("- none")))
    files["streams/README.md"] = index(closed=(closed_row("hiring"),))
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, files)
        why = "is not a valid stream slug"
        for bad in ("../beta-launch", "beta-launch\n", "none", "", "/tmp/x", "Beta"):
            w.refused(f"slug {bad!r}", "close", bad, "--text", "x.", fragment=why)
        w.refused("note", "note", "../x", "--kind", "done", "--text", "x.", "--line-unchanged", fragment=why)
        w.refused("reopen", "reopen", "../x", "--text", "x.", fragment=why)
        w.refused("into", "merge", "beta-launch", "--into", "../x", "--text", "x.", fragment=why)
        w.refused("merge source", "merge", "../x", "--into", "beta-launch", "--text", "x.", fragment=why)
        w.refused("line", "line", "../x", "--line-unchanged", fragment=why)
        w.refused("refused split", "refuse", "split", "../x", "--words", "no", fragment=why)
        w.refused("with", "refuse", "merge", "beta-launch", "--with", "../x", "--words", "no", fragment=why)
        w.refused("list events", "list", "--events", "../x", fragment=why)
        w.refused("merged_into target", "note", "hiring", "--kind", "done", "--text", "x.", "--line-unchanged",
                  fragment=why)
        w.refused("split_from", "open", "--from", "-", text=as_json(proposal(split_from="../x")), fragment=why)
        w.refused("new slug", "open", "--from", "-", text=as_json(proposal(slug="ok\n")), fragment="invalid")


# Groups in the waiting list

def waiting(*lines, nxt=9):
    return (f"---\nschema: state/1\norg_id: ACME\nnext_action: {nxt}\n---\n## Open decisions\n- none\n\n"
            "## Waiting on the CEO\n" + "".join(x + "\n" for x in lines or ("- none",)))


def ask(n, stream_="beta-launch", urgency="normal", due="2026-03", title="Store copy", kind="ok", code="A"):
    part = f"; stream {stream_}" if stream_ else ""
    due = f"(due {due}) " if due else ""
    return (f"- ACME-{code}{n} [{urgency}] {{{kind}}}: **{title} {n}**: approve it "
            f"{due}(since 2026-03-02{part})")


def head(code, title="Beta launch", urgency="normal", due="2026-03", since=TODAY):
    due = f"(due {due}) " if due else ""
    return f"- ACME-A{code} [{urgency}] {{wait}}: **{title}**: {due}(since {since})"


def under(*lines):
    return [f"  {x}" for x in lines]


def groups_hq(*lines, pages=(("beta-launch", "Beta launch"), ("supplier-choice", "Supplier choice")), extra=None,
              state_text=None, **kwargs):
    files = {"company/state.md": state_text or waiting(*lines, **kwargs),
             "streams/README.md": index(open_=tuple(row(slug, title) for slug, title in pages))}
    for slug, title in pages:
        files.update(stream(slug, events=diary("- none"), title=title, _body=f"\n# {title}\n"))
    files.update(extra or {})
    return files


ITEM_LINE_RE = re.compile(r"^\s*- ACME-[AD]\d+ \[\w+\] \{(?:ok|do|decide)\}")


def asks(text):
    return sorted(x.strip() for x in text.split("\n") if ITEM_LINE_RE.match(x))


def grouping(errors, w, name, *args, lines=None, nxt=None, present=(), absent=()):
    """Run a command (default: index). Every item line survives once, the list
    keeps the boot format and a second run changes no byte of it."""
    path, order = w.root / "company" / "state.md", w.root / "company" / "pending-order.md"

    def bytes_():
        return path.read_bytes(), order.read_bytes() if order.is_file() else None

    def fail(what):
        errors.append(f"{w.label}groups {name!r}: {what}")

    before = path.read_bytes().decode("utf-8")
    out = w.ok(f"groups {name}", *(args or ("index",)))
    text = path.read_bytes().decode("utf-8")
    if (args[:1] != ("tag",)) and asks(before) != asks(text):
        fail(f"item lines were lost or changed:\n{text}")
    codes = re.findall(r"^\s*- (ACME-[AD]\d+)", text, re.M)
    if len(codes) != len(set(codes)):
        fail(f"a code appears twice:\n{text}")
    if lines is not None:
        got = text.replace("\r", "").split("## Waiting on the CEO\n", 1)[1].split("\n## ", 1)[0].rstrip("\n").split("\n")
        if got != list(lines):
            fail("the list is\n" + "\n".join(got) + "\nexpected\n" + "\n".join(lines) + f"\n{out}")
    if nxt is not None and f"\nnext_action: {nxt}" not in text:
        fail(f"next_action is not {nxt}:\n{text}")
    if not all(x in out for x in present) or any(x in out for x in absent):
        fail(f"unexpected output:\n{out}")
    boot = subprocess.run(["sh", str(ROOT / "scripts" / "check-boot-set.sh"), str(w.root)],
                          capture_output=True, text=True).stdout
    for what in ("pending lines nested wrongly", "pending lines not in the line format",
                 "pending lines with a malformed due marker"):
        if f"{what}: 0" not in boot:
            fail(f"check-boot-set.sh reports {what}:\n{boot}")
    first = bytes_()
    again = w.ok(f"groups {name} again", "index")
    if bytes_() != first or "grouped:" in again:
        fail(f"a second run changed the list:\n{again}\n{path.read_text(encoding='utf-8')}")
    return out


def put(w, text, rel="company/state.md"):
    """Change a file by hand and commit, as the CoS or a front end would."""
    write(w.root, {rel: text})
    commit(w.root)


def head_cases(errors, env, label):
    """The waiting list groups two or more items of one open stream under a head."""
    a1, a3 = ask(1), ask(3, urgency="high", due="2026-02-20")
    other = ask(2, "", "low", "2026-04", "Call the bank", "do")

    def writer(tmp, files):
        return Writer(errors, Path(tmp), env, label, files)

    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(a1, other, a3))
        code, out = run(w.root, env=env)
        if "warning: the groups of the waiting list are out of date: run streams.py index" not in out or "verdict: ok" not in out:
            errors.append(f"{label}groups: no warning before index:\n{out}")
        grouping(errors, w, "two items", lines=[head(9, urgency="high"), *under(a1, a3), other], nxt=10,
                 present=("grouped: Beta launch", ", company/state.md\n"), absent=("groups of the waiting list",))
        _, out = run(w.root, env=env)
        if "groups of the waiting list" in out:
            errors.append(f"{label}groups: still a warning after index:\n{out}")

        a4 = ask(4, due="2026-Q2")
        put(w, w.read("company/state.md") + a4 + "\n")
        grouping(errors, w, "a third joins", lines=[head(9, urgency="high", due="2026-Q2"), *under(a1, a3, a4), other], nxt=10)
        # Refresh: the only high and latest child leaves.
        put(w, w.read("company/state.md").replace(f"  {a3}\n", "").replace(f"  {a4}\n", "") + ask(5, due="") + "\n")
        a5 = ask(5, due="")
        grouping(errors, w, "refresh", lines=[head(9), *under(a1, a5), other], nxt=10)
        put(w, w.read("company/state.md").replace(f"  {a5}\n", ""))
        grouping(errors, w, "down to one", lines=[a1, other], present=("ungrouped: Beta launch",))
        if w.read("company/state.md") != waiting(a1, other, nxt=10):
            errors.append(f"{label}groups down to one is not byte for byte:\n{w.read('company/state.md')}")
        put(w, waiting(head(9), other, nxt=10))
        grouping(errors, w, "down to zero", lines=[other])
        put(w, waiting(head(9), nxt=10))
        grouping(errors, w, "only a childless head", lines=["- none"])

    # Not moved, not counted, never touched.
    parent, child = ask(1), ask(4, "", title="Legal text")
    hand = "- ACME-A7 [high] {wait}: **Beta launch**: approved, runs when the items below are done (due 2026-03) (since 2026-03-01)"
    mixed = "- ACME-A8 [high] {wait}: **Office move**: (since 2026-03-01)"
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(parent, *under(child), ask(3), hand, *under(ask(5)), mixed,
                                  *under(ask(6), ask(10, "supplier-choice"))))
        before = w.read("company/state.md")
        grouping(errors, w, "children and hand-made parents")
        if w.read("company/state.md") != before:
            errors.append(f"{label}groups touched parents:\n{w.read('company/state.md')}")

    # A head with something else in its block is left alone, and its stream gets no second one.
    with tempfile.TemporaryDirectory() as tmp:
        frozen = [head(9), *under(ask(1), ask(3, "")), "    a note by hand"]
        w = writer(tmp, groups_hq(*frozen, ask(5), ask(6), nxt=10))
        grouping(errors, w, "hand-edited block", lines=[*frozen, ask(5), ask(6)])

    # Close loosens, reopen regroups; neither is an outcome problem.
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(a1, a3))
        grouping(errors, w, "before close")
        grouping(errors, w, "close", "close", "beta-launch", "--text", "You closed it.", lines=[a1, a3],
                 present=("ungrouped: Beta launch",), absent=("problem:",))
        grouping(errors, w, "closed stays loose", lines=[a1, a3])
        grouping(errors, w, "reopen", "reopen", "beta-launch", "--text", "You reopened it.",
                 lines=[head(10, urgency="high"), *under(a1, a3)], nxt=11)
    with tempfile.TemporaryDirectory() as tmp:  # a front end's close writes no To tag: tag still loosens
        w = writer(tmp, groups_hq(head(9), *under(a1, a3), nxt=10))
        shut_ = {"streams/beta-launch/stream.md": page(status="closed", closed="2026-03-04"),
                 "streams/README.md": index(open_=(row("supplier-choice", "Supplier choice"),), closed=(closed_row(),))}
        write(w.root, shut_)
        commit(w.root)
        grouping(errors, w, "front end close", "tag", lines=[a1, a3], present=("nothing to tag",))
        before = snapshot(w.root)
        code, out = w.cli("tag")
        if out != "nothing to tag\n" or snapshot(w.root) != before:
            errors.append(f"{label}groups: tag with nothing to do wrote: {out}")

    # A stream a front end creates by hand after the fact: tag and index group it.
    b1, b2 = ask(1, ""), ask(3, "")
    for args in (("tag", "--terminal"), ("index",)):
        with tempfile.TemporaryDirectory() as tmp:
            w = writer(tmp, groups_hq(b1, b2, pages=()))
            made = stream(events=diary("- none"), _body=to_tag("item:ACME-A1", "item:ACME-A3"))
            made["streams/README.md"] = index()
            write(w.root, made)
            commit(w.root)
            marked = [x.replace("2026-03-02)", "2026-03-02; stream beta-launch)") for x in (b1, b2)]
            grouping(errors, w, f"by hand then {args[0]}", *args,
                     lines=[head(9), *under(*(marked if args[0] == "tag" else (b1, b2)))])

    # Membership: To tag, a marker wins over To tag, two listings give none.
    both = ("item:ACME-A1", "item:ACME-A3", "item:ACME-A5", "item:ACME-A9")
    extra = {**stream(events=diary("- none"), _body=to_tag(*both)),
             **stream("supplier-choice", events=diary("- none"), title="Supplier choice",
                      _body="\n# Supplier choice\n\n## To tag\n\n- item:ACME-A5\n")}
    m1, m3, m5 = ask(1, ""), ask(3, "supplier-choice"), ask(5, "")
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(m1, m3, m5, ask(6, "supplier-choice"), extra=extra))
        grouping(errors, w, "membership", lines=[m1, head(9, "Supplier choice"), *under(m3, ask(6, "supplier-choice")), m5])

    # A head is never a fact, an item or a mark.
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(head(9, "Supplier choice"), *under(ask(1, "supplier-choice"), ask(3, "supplier-choice")),
                                  nxt=10, extra=stream(events=diary("- none"), _body=to_tag("item:ACME-A9"))))
        code, out = w.cli("list", "--events", "supplier-choice")
        if "item:ACME-A9" in out or "item:ACME-A1" not in out:
            errors.append(f"{label}groups: a head in list:\n{out}")
        _, out = w.cli("group")
        if "open items: 2\n" not in out or "open items: 1\n" in out:
            errors.append(f"{label}groups: a head is counted:\n{out}")
        grouping(errors, w, "tag a head", "tag", "--terminal",
                 present=("dropped item:ACME-A9: the head of a group, never marked",))

    # Scheduled lines stay top level; 298 characters go in, 299 stay.
    scheduled = ("- ACME-A5 [normal] {do}: **Weekly report**: read it, see company/scheduled/weekly-report.md "
                 "(due 2026-03) (since 2026-03-02; by cos)")
    listed_ = stream(events=diary("- none"), _body=to_tag("item:ACME-A5"))
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(scheduled, ask(1), extra=listed_))
        grouping(errors, w, "scheduled not counted", lines=[scheduled, ask(1)])
        put(w, waiting(head(9), *under(ask(1), scheduled, ask(3)), nxt=10))
        grouping(errors, w, "scheduled goes back", lines=[head(9), *under(ask(1), ask(3)), scheduled])
    long = {n: ask(1, title="x" * (n - len(ask(1, title="")))) for n in (298, 299)}
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(long[299], ask(3)))
        grouping(errors, w, "299 characters", lines=[long[299], ask(3)])
        put(w, waiting(long[298], ask(3)))
        grouping(errors, w, "298 characters", lines=[head(9), *under(long[298], ask(3))])

    # Merge joins two groups; a D item is a child like the others.
    s1, s2 = ask(4, "supplier-choice"), ask(6, "supplier-choice", code="D", kind="decide")
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(ask(1), s1, ask(3), s2))
        grouping(errors, w, "two groups", lines=[head(9), *under(ask(1), ask(3)),
                                                 head(10, "Supplier choice"), *under(s1, s2)], nxt=11)
        w.ok("merge grouped", "merge", "supplier-choice", "--into", "beta-launch", "--text", "You joined the two.")
        moved = [x.replace("stream supplier-choice", "stream beta-launch") for x in (s1, s2)]
        grouping(errors, w, "merged", lines=[head(9), *under(ask(1), ask(3), *moved)], nxt=11)
    with tempfile.TemporaryDirectory() as tmp:  # a second head of one stream is dissolved
        w = writer(tmp, groups_hq(head(9), *under(ask(1), ask(3)), ask(2, ""), head(10), *under(ask(4), ask(5)), nxt=11))
        grouping(errors, w, "second head", lines=[head(9), *under(ask(1), ask(3), ask(4), ask(5)), ask(2, "")])
    with tempfile.TemporaryDirectory() as tmp:  # a renamed stream keeps its head, with the new title
        w = writer(tmp, groups_hq(head(9, "Old name", since="2026-03-01"), *under(ask(1), ask(3)), nxt=10))
        grouping(errors, w, "renamed", lines=[head(9, since="2026-03-01"), *under(ask(1), ask(3))])

    # CRLF survives, and a code never goes back.
    with tempfile.TemporaryDirectory() as tmp:
        crlf = waiting(ask(1), ask(12), nxt=3).replace("\n", "\r\n")
        w = writer(tmp, groups_hq(state_text=crlf))
        grouping(errors, w, "crlf", nxt=14)
        got = (w.root / "company" / "state.md").read_bytes().decode("utf-8")
        want = crlf.replace("next_action: 3", "next_action: 14").replace(
            ask(1) + "\r\n" + ask(12), "\r\n".join([head(13), *under(ask(1), ask(12))]))
        if got != want:
            errors.append(f"{label}groups crlf: {got!r}")

    head_budget_cases(errors, env, label)
    head_order_cases(errors, env, label)


def padded(lines, size):
    """A state.md of exactly this many bytes."""
    base = waiting(*lines) + "\n## Notes\n"
    return base + "x" * (size - len(base.encode("utf-8")) - 1) + "\n"


def head_budget_cases(errors, env, label):
    long_title = "Extraordinarily complicated marketplace relaunch"
    pages = (("relaunch", long_title), ("pens", "Pens"))
    r1, r2, p1, p2 = ask(1, "relaunch"), ask(2, "relaunch"), ask(3, "pens"), ask(4, "pens")
    note = f"note: the items of {long_title} stay loose: grouping them would put company/state.md over 8192 bytes"
    small = len(f"{head(9, 'Pens')}\n".encode()) + 4

    def writer(tmp, files):
        return Writer(errors, Path(tmp), env, label, files)

    with tempfile.TemporaryDirectory() as tmp:
        text = padded((r1, r2, p1, p2), script.STATE_MAX - small - 5)
        w = writer(tmp, groups_hq(pages=pages, state_text=text))
        grouping(errors, w, "a smaller stream still fits", lines=[r1, r2, head(9, "Pens"), *under(p1, p2)],
                 present=(note,))
    with tempfile.TemporaryDirectory() as tmp:
        text = padded((r1, r2), script.STATE_MAX - 20)
        w = writer(tmp, groups_hq(pages=pages, state_text=text))
        grouping(errors, w, "over budget", present=(note,))
        if w.read("company/state.md") != text:
            errors.append(f"{label}groups over budget changed the file")
    with tempfile.TemporaryDirectory() as tmp:  # a group already there stays in a file over its budget
        text = padded((head(9, "Pens"), *under(p1, p2), r1), script.STATE_MAX + 200)
        w = writer(tmp, groups_hq(pages=pages, state_text=text))
        grouping(errors, w, "kept over budget")
        if w.read("company/state.md") != text:
            errors.append(f"{label}groups: an over budget file lost its group")
    with tempfile.TemporaryDirectory() as tmp:  # one child and a loose one that does not fit: no head
        text = padded((head(9, "Pens"), *under(p1), p2), script.STATE_MAX - 1)
        w = writer(tmp, groups_hq(pages=pages, state_text=text))
        grouping(errors, w, "one child, no room", lines=[p1, p2], present=("stay loose",))

    # `tag` groups before it marks: the head and the indents fit, only one of the two markers does too.
    a1, a3 = ask(1, ""), ask(3, "")
    listed_ = stream(events=diary("- none"), _body=to_tag("item:ACME-A1", "item:ACME-A3"))
    marker = len("; stream beta-launch")
    taken = len(f"{head(9)}\n".encode()) + 4 + 1  # the head, two indents, next_action 9 -> 10
    text = padded((a1, a3), script.STATE_MAX - taken - marker - 5)
    with tempfile.TemporaryDirectory() as tmp:
        w = writer(tmp, groups_hq(state_text=text, extra=listed_))
        out = grouping(errors, w, "tag groups before it marks", "tag", "--terminal", nxt=10,
                       lines=[head(9), *under(ask(1), a3)],
                       present=("grouped: Beta launch", "left: 1", "kept item:ACME-A3 listed for beta-launch: "
                                "company/state.md would be over 8192 bytes"))
        wrote = next((x for x in out.split("\n") if x.startswith("wrote: ")), "")
        if wrote.count("company/state.md") != 1 or len(w.read("company/state.md").encode("utf-8")) > script.STATE_MAX:
            errors.append(f"{label}groups tag: state.md listed twice or over its budget:\n{out}")
        w.expect("still listed", "streams/beta-launch/stream.md", "- item:ACME-A3", absent=("item:ACME-A1",))
        first = snapshot(w.root)
        out = w.ok("tag groups again", "tag", "--terminal", present=("wrote: nothing", "left: 1"))
        if snapshot(w.root) != first:
            errors.append(f"{label}groups tag: a second run changed the hq:\n{out}")

    # A company/ that cannot be written: said once, by `tag` too, and nothing in it changes.
    if os.name == "posix" and os.geteuid() != 0:
        with tempfile.TemporaryDirectory() as tmp:
            w = writer(tmp, groups_hq(a1, a3, extra=listed_))
            before = w.read("company/state.md")
            (w.root / "company").chmod(0o555)
            try:
                code, out = w.cli("tag")
            finally:
                (w.root / "company").chmod(0o755)
            if code != 0 or out.count("groups not updated: cannot write") != 1 or w.read("company/state.md") != before:
                errors.append(f"{label}groups not updated: exit {code}:\n{out}")


def head_order_cases(errors, env, label):
    order = ("---\nschema: pending-order/1\nlast_updated: 2026-03-01\n---\n\n# Order of the pending list\n\n"
             "- ACME-A2\n- ACME-A3 (by ceo)\n- ACME-A1 (by cos)\n")
    a1, a2, a3 = ask(1), ask(2, ""), ask(3)
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(errors, Path(tmp), env, label, groups_hq(a1, a2, a3, extra={"company/pending-order.md": order}))
        grouping(errors, w, "order: grouped")
        w.expect("head takes the place", "company/pending-order.md", f"last_updated: {TODAY}",
                 "- ACME-A2\n- ACME-A9 (by ceo)\n", absent=("ACME-A1", "ACME-A3"))
        put(w, w.read("company/pending-order.md").replace(TODAY, "2026-03-01"), "company/pending-order.md")
        a4 = ask(4)
        put(w, w.read("company/state.md") + a4 + "\n")
        grouping(errors, w, "order: a third joins")
        w.expect("unchanged", "company/pending-order.md", "last_updated: 2026-03-01")
        grouping(errors, w, "order: closed", "close", "beta-launch", "--text", "You closed it.")
        w.expect("children back", "company/pending-order.md", f"last_updated: {TODAY}",
                 "- ACME-A2\n- ACME-A1 (by ceo)\n- ACME-A3 (by ceo)\n- ACME-A4 (by ceo)\n", absent=("ACME-A9",))


def main():
    errors = []
    schema_sync(errors)
    app_guard_cases(errors)
    template(errors)
    loader = script.threads.yaml
    with tempfile.TemporaryDirectory() as shim:
        # A yaml module that cannot be imported: the scripts run as on a machine without PyYAML.
        (Path(shim) / "yaml.py").write_text("raise ImportError('no PyYAML')\n", encoding="utf-8")
        for mode, env, label in ((loader, None, ""), (None, dict(os.environ, PYTHONPATH=shim), "without PyYAML: ")):
            script.threads.yaml = mode
            cases = Cases(errors, env, label)
            static_cases(errors, cases)
            format_cases(errors, cases)
            closing_cases(errors, cases)
            lifecycle_cases(errors, cases)
            due_cases(errors, cases)
            stale_cases(errors, cases)
            group_cases(errors, env, label)
            git_cases(errors, cases)
            writer_cases(errors, env, label)
            scheduled_item_cases(errors, env, label)
            head_cases(errors, env, label)
    script.threads.yaml = loader
    for error in errors:
        print(f"error: {error}")
    print(f"streams schema, check script and writer checked; {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
