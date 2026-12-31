#!/usr/bin/env python3
"""Render a whole hq from one setup answers file, in one call.

Usage:
  python3 render-hq.py --answers <file.json> --out <hq dir> [--policies-out <dir>] [--check] [--allow-nonempty]

The answers have the structure of schemas/setup-answers.yaml (setup-answers/1) plus one optional
top-level key, `render`, for values the wizard decides in the chat that are not setup answers (the
date, the one-line summary, the titles of the pending items, routing phrases). A .json file is
read with the standard library; a .yaml or .yml file only when PyYAML is installed.

The script validates the answers first (every error is printed, one per line, and nothing is written),
builds every file in memory, checks the result, and only then writes. If a write fails it removes the
files it created and restores `.claude/settings.json`, and exits 1. It never runs git and writes only
into `--out` and the policies repo folder (holding). With `--check` it validates and renders in memory
and writes nothing. Standard library only; Python 3.9 or later; macOS, Linux and Windows.

The wizard keeps its answers in `<hq>/.setup-answers.json`: that one file does not make the target
non-empty, is never rendered, and is deleted after a successful write (not with `--check`, not on failure).

On success it prints a JSON report: the files written, the pending items, the tasks left to the model,
warnings. Exit code 0 on success, 1 for invalid answers or a refused target or a failed write.
"""
import argparse
import datetime
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import permission_rules as pr  # noqa: E402
import setup_answers as sa  # noqa: E402

try:  # optional: the self-checks parse YAML when it is available
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

TIERS = list(sa.TIERS)
CLAUDE_BUDGET = 24576
PLACEHOLDER = re.compile(r"( ?)\{\{([A-Z][A-Z0-9_]*)\}\}")
LEFTOVER = re.compile(r"\{\{|<!-- (IF|END IF)|# (IF|END IF)|<[A-Z]|[^(]\.\.\.|^\.\.\.")
HTML_IF = re.compile(r"^\s*<!-- IF ([a-z-]+) -->\s*$")
HTML_END = re.compile(r"^\s*<!-- END IF -->\s*$")
HASH_IF = re.compile(r"^\s*# IF ([a-z-]+)\s*$")
HASH_END = re.compile(r"^\s*# END IF\s*$")
RULES = {"free": "Do it and mention it", "notice": "One line before acting", "ok": "The CEO's explicit OK"}
# Default look of each catalog department (schemas/looks.yaml, "Defaults") and the picker order of the swatches.
LOOK_DEFAULTS = {
    "engineering": ("code", "blue"), "design-brand": ("palette", "pink"), "business": ("briefcase", "navy"),
    "growth-social": ("megaphone", "fuchsia"), "legal": ("scale", "steel"), "finance": ("wallet", "moss"),
    "tax": ("calculator", "silver"), "operations": ("workflow", "lime"), "health": ("heart-pulse", "plum"),
    "money": ("piggy-bank", "moss"), "paperwork": ("folder-open", "steel"),
}
SWATCHES = ("steel", "silver", "blue", "navy", "pink", "fuchsia", "plum", "lime", "moss")  # picker order, neutral left out
HOOK_SCRIPT = ".claude/hooks/department-bash-guard.py"
WORKER_HOOK_SCRIPT = ".claude/hooks/department-worker-guard.py"
COMPACT_SCRIPT = ".claude/hooks/compact-memory.py"
COMPACT_HOOKS = (("PreCompact", "auto|manual", "precompact"), ("SessionStart", "compact", "restore"))
STREAM_SCRIPT = ".claude/hooks/commit-stream-check.py"
STREAM_EVENTS = ("PostToolUse", "PostToolUseFailure")
STOP_WORDS = {"the", "a", "an", "of", "and", "or", "in", "to", "for", "with", "that", "on", "by", "at", "from", "as"}
ARTICLES = {"the", "a", "an"}
VAGUE = {"anything", "everything", "something", "any", "all"}
CUT_BEFORE = {"of", "in", "that", "for", "to", "with", "on", "by", "at", "from", "as", "such", "and", "or"}


class RenderError(Exception):
    """One or more problems that stop the run before anything is written."""

    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


# ---------------------------------------------------------------------------------------------
# small helpers

def read_text(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read().replace("\r\n", "\n")


def template(rel):
    return read_text(ROOT / "templates" / rel)


def yaml_scalar(value):
    """A YAML scalar for `value`: plain when that is safe, else a double-quoted JSON string."""
    text = str(value)
    plain = re.match(r"^[A-Za-z0-9/_.~][A-Za-z0-9 _./@:~+\-]*$", text) and not text.endswith(" ") and ": " not in text
    lowered = text.lower()
    if plain and lowered not in ("y", "n", "yes", "no", "on", "off", "true", "false", "null", "~"):
        if not re.match(r"^[-+]?(\d[\d_]*)(\.\d*)?([eE][-+]?\d+)?$", text) and not re.match(r"^0[xob]", lowered) and text not in (".", ".."):
            return text
    return json.dumps(text, ensure_ascii=False)


def dq(value):
    """A double-quoted YAML string."""
    return json.dumps(str(value), ensure_ascii=False)


def inner_dq(value):
    """The inside of a double-quoted YAML string (the template adds the quotes)."""
    return json.dumps(str(value), ensure_ascii=False)[1:-1]


def one_line(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def bullets(items):
    """Markdown bullet lines for a list of texts, each kept as given (continuation lines indented)."""
    out = []
    for item in items:
        text = str(item).strip("\n").rstrip()
        text = text if text.startswith("- ") else "- " + text
        out.append(text.replace("\n", "\n  "))
    return "\n".join(out)


def owner_bullets(entries):
    return "\n".join("- %s (owner: %s)" % (one_line(e["item"]), one_line(e["owner"])) for e in entries)


def trim_phrase(text, limit=12):
    """At most `limit` words, no trailing period; a cut is made before a preposition or conjunction when it can be."""
    text = one_line(text).rstrip(".").replace("|", "/")
    words = text.split()
    if len(words) <= limit:
        return text
    best = None
    for end in range(limit, 2, -1):  # a prefix of `end` words
        last = words[end - 1].lower().rstrip(",")
        tail = [w.lower().rstrip(",") for w in words[max(0, end - 3):end]]
        if words[end].lower() in CUT_BEFORE and last not in STOP_WORDS and words[end - 2].lower() not in ARTICLES and not VAGUE.intersection(tail):
            best = end
            break
    end = best or limit
    while end > 1 and words[end - 1].lower().rstrip(",") in STOP_WORDS:
        end -= 1
    return " ".join(words[:end]).rstrip(",")


def lower_first(text):
    if len(text) > 1 and text[0].isupper() and not text[1].isupper():
        return text[0].lower() + text[1:]
    return text


def tier_below(model):
    return TIERS[min(TIERS.index(model) + 1, len(TIERS) - 1)]


def split_tools(line):
    """The tools of a `tools:` value, split on top-level commas (Agent(a, b) stays one item)."""
    out, depth, current = [], 0, ""
    for ch in line:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(current.strip())
            current = ""
        else:
            current += ch
    if current.strip():
        out.append(current.strip())
    return out


# ---------------------------------------------------------------------------------------------
# templates: conditional blocks and placeholders

def condition_values(ctx):
    purpose, level = ctx["purpose"], ctx["level"]
    portfolio = level == "company" and purpose in ("product", "startup", "company")
    return {
        "holding": level == "holding",
        "job": purpose == "job",
        "not-job": purpose != "job",
        "personal": purpose == "personal",
        "not-personal": purpose != "personal",
        "product-repos": level == "company" and purpose != "personal",
        "portfolio-company": portfolio,
        "policy": portfolio and isinstance(ctx["answers"].get("policy"), dict),
        "departments": bool(ctx["depts"]),
        "no-departments": not ctx["depts"],
    }


def conditionals(text, style, conditions, where):
    """Keep or drop the conditional blocks; the marker lines always go. Blocks are not nested."""
    start, end = (HTML_IF, HTML_END) if style == "html" else (HASH_IF, HASH_END)
    out, keep, open_name = [], True, None
    for line in text.split("\n"):
        m = start.match(line)
        if m:
            if open_name:
                raise RenderError(["%s: nested conditional block `%s`" % (where, m.group(1))])
            name = m.group(1)
            if name not in conditions:
                raise RenderError(["%s: unknown condition `%s`" % (where, name)])
            open_name, keep = name, conditions[name]
            continue
        if end.match(line):
            if not open_name:
                raise RenderError(["%s: END IF without IF" % where])
            open_name, keep = None, True
            continue
        if keep:
            out.append(line)
    if open_name:
        raise RenderError(["%s: IF %s is never closed" % (where, open_name)])
    return "\n".join(out)


def fill(text, values, where):
    def replace(match):
        name = match.group(2)
        if name not in values:
            raise RenderError(["%s: placeholder {{%s}} has no value (internal error)" % (where, name)])
        value = values[name]
        return value if value.startswith("\n") else match.group(1) + value
    return PLACEHOLDER.sub(replace, text)


def render_template(text, ctx, values, where, style="html"):
    return fill(conditionals(text, style, ctx["conditions"], where), values, where)


# ---------------------------------------------------------------------------------------------
# answers

def load_answers(path):
    path = Path(path)
    if not path.is_file():
        raise RenderError(["cannot read %s: no such file" % path])
    suffix = path.suffix.lower()
    if suffix in (".yaml", ".yml"):
        if yaml is None:
            raise RenderError(["%s is a YAML file and PyYAML is not installed: install it (python3 -m pip install pyyaml) or pass the answers as a .json file" % path])
        try:
            return yaml.safe_load(read_text(path))
        except yaml.YAMLError as exc:
            raise RenderError(["%s does not parse: %s" % (path, str(exc).splitlines()[0] if str(exc) else exc)])

    def no_duplicates(pairs):
        seen = {}
        for key, value in pairs:
            if key in seen:
                raise ValueError("duplicate key %r" % key)
            seen[key] = value
        return seen
    try:
        return json.loads(read_text(path), object_pairs_hook=no_duplicates)
    except (ValueError, OSError) as exc:
        raise RenderError(["%s does not parse as JSON: %s" % (path, exc)])


def leaves(value, path):
    """(path, value) for every leaf of a mapping; a list or a scalar is one leaf."""
    if isinstance(value, dict):
        found = []
        for key, item in value.items():
            found += leaves(item, "%s.%s" % (path, key))
        return found  # an empty mapping adds nothing
    return [(path, value)]


def express_defaults(raw, full, path=""):
    """Every key the express expansion added, as (path, value) pairs (one pair per leaf)."""
    found = []
    if isinstance(raw, dict) and isinstance(full, dict):
        for key, value in full.items():
            here = "%s.%s" % (path, key) if path else str(key)
            if key not in raw:
                found += leaves(value, here)
            else:
                found += express_defaults(raw[key], value, here)
    elif raw != full:
        found.append((path, full))
    return found


def show(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list) and value and all(isinstance(v, dict) and "id" in v for v in value):
        return ", ".join(str(v["id"]) for v in value)
    return json.dumps(value, ensure_ascii=False)


# ---------------------------------------------------------------------------------------------
# context: everything derived from the answers

def hq_slug(url):
    match = re.search(r"github\.com[:/]([A-Za-z0-9-]+/[A-Za-z0-9._-]+?)(?:\.git)?/?$", url or "")
    return match.group(1) if match else None


def catalog_use_for(dept_id):
    """A routing phrase for a catalog department, from the first sentence of its agent description."""
    text = read_text(ROOT / "catalog" / dept_id / "agent.md")
    match = re.search(r"^description: (.*)$", text, re.M)
    sentence = (match.group(1) if match else dept_id)
    sentence = re.sub(r"^Dispatch for ", "", sentence)
    sentence = re.split(r"\. |, such as ", sentence)[0]
    return trim_phrase(sentence)


def build_depts(answers, catalog, errors):
    """The departments in answers order, each a dict of everything the files need."""
    models = answers["models"]
    overrides = models.get("overrides") or {}
    top = models.get("top_workers") or []
    display = answers["names"]["departments"]
    agent_names = answers["names"].get("agents") or {}
    depts = []
    for spec in answers["departments"]:
        dept_id = spec["id"]
        way = spec["from"]
        info = {"id": dept_id, "way": way, "spec": spec, "display": display[dept_id].strip()}
        if way == "catalog":
            entry = catalog[dept_id]
            info["role"] = entry["role"]
            info["tools"] = split_tools(entry["tools"])
            info["changes"] = spec.get("changes")
        elif way == "custom":
            info["role"] = spec["role"].strip()
            info["tools"] = split_tools("Read, Grep, Glob, Bash, Agent({{AGENT_NAME}}-reader, {{AGENT_NAME}}-worker)")
        else:
            info["role"] = "Own agent" if spec["kind"] == "agent" else "Own skill"
            info["tools"] = None
        if way == "own":
            info["agent"] = spec["name"]
        elif dept_id in agent_names:
            info["agent"] = agent_names[dept_id]
        elif info["display"].lower() == info["role"].lower():
            info["agent"] = dept_id
        else:
            info["agent"] = sa.slug(info["display"])
        info["has_agent"] = bool(info["tools"]) and any(t.startswith("Agent(") for t in info["tools"])
        info["advisory"] = way == "catalog" and not info["has_agent"]
        if way == "own":
            info["model"] = None
            info["same"] = False
            info["worker_model"] = None
        else:
            info["same"] = dept_id in top
            info["model"] = TIERS[0] if info["same"] else overrides.get(dept_id, models["departments"])
            info["worker_model"] = info["model"] if info["same"] else tier_below(info["model"])
        if way == "custom":
            job = one_line(spec["core_job"])
            if ": " in job:
                errors.append("departments.%s.core_job: must not contain `: ` (it breaks the one-line description of the agent file)" % dept_id)
            info["core_job"] = job if job.endswith(".") else job + "."
        elif way == "own":
            purpose = one_line(spec["purpose"])
            if ": " in purpose:
                errors.append("departments.%s.purpose: must not contain `: ` (it lands in the one-line core job of the charter)" % dept_id)
            info["core_job"] = purpose if purpose.endswith(".") else purpose + "."
        for key in ("display", "role"):
            if "|" in info[key]:
                errors.append("departments.%s: the %s name must not contain `|` (it lands in a table cell)" % (dept_id, "display" if key == "display" else "role"))
        if "|" in info["agent"] or "\n" in info["agent"]:
            errors.append("departments.%s: the agent name must not contain `|` or a newline" % dept_id)
        depts.append(info)
    return depts


def apply_changes(dept):
    """Tools of a changed catalog department: catalog order, additions at the end, drops removed. Returns the changes record."""
    changes = dept["changes"] or {}
    tools = list(dept["tools"])
    notes = []
    for add in changes.get("abilities_add") or []:
        ability = add["ability"]
        if ability in sa.FIXED_ABILITIES:
            continue
        tools.append(ability)
        notes.append("- added %s: %s" % (ability, one_line(add["reason"])))
    for ability in changes.get("abilities_drop") or []:
        if ability in ("Bash", "Agent"):
            continue
        tools = [t for t in tools if t != ability]
        notes.append("- dropped %s" % ability)
    dept["tools"] = tools
    dept["tool_notes"] = "\n".join(notes) if notes else "- none"


def gate_lists(answers):
    """Final gate lists, in the order of the default table, and the moves in the order given."""
    default = sa.gate_tiers()
    final = dict(default)
    moves = []
    gates = answers["gates"]
    if isinstance(gates, dict):
        for key in ("stricter", "looser"):
            for action, tier in (gates.get(key) or {}).items():
                moves.append("%s %s -> %s" % (action, default[action], tier))
                final[action] = tier
    return {tier: [a for a in default if final[a] == tier] for tier in sa.GATE_TIERS}, moves


def colours(depts):
    """company/looks.yaml entries: the default look of each catalog department, duplicates resolved."""
    defaults = {d["id"]: LOOK_DEFAULTS[d["id"]][1] for d in depts if d["way"] == "catalog"}
    resolved, entries = {}, []
    for dept in depts:
        if dept["way"] != "catalog":
            entries.append((dept["id"], None, "neutral"))
            continue
        icon, colour = LOOK_DEFAULTS[dept["id"]]
        if colour in resolved.values():
            taken = set(resolved.values()) | set(defaults.values())
            colour = next(c for c in SWATCHES if c not in taken)
        resolved[dept["id"]] = colour
        entries.append((dept["id"], icon, colour))
    return entries


def build_context(raw, answers, render, errors):
    """Everything derived from the validated answers."""
    org = answers["org"]
    purpose = org["purpose"]
    level = org.get("level", "company")
    catalog = sa.catalog_entries()
    ctx = {"answers": answers, "raw": raw, "render": render, "purpose": purpose, "level": level, "catalog": catalog}
    ctx["express"] = raw.get("mode") == "express"
    ctx["org_name"] = org["name"].strip()
    ctx["org_id"] = org.get("id") or sa.derive_org_id(ctx["org_name"])
    ctx["chat"] = answers["language"]["chat"]
    ctx["files_lang"] = answers["language"]["files"]
    ctx["english"] = ctx["chat"] == "en"
    date = render.get("date") or datetime.date.today().isoformat()
    ctx["date"] = date.isoformat() if isinstance(date, datetime.date) else str(date)
    ctx["model_cos"] = answers["models"]["cos"]
    ctx["model_depts"] = answers["models"]["departments"]
    ctx["model_workers"] = tier_below(ctx["model_depts"])
    ctx["depts"] = build_depts(answers, catalog, errors)
    for dept in ctx["depts"]:
        if dept["way"] == "catalog" and dept["changes"]:
            apply_changes(dept)
    ctx["conditions"] = condition_values(ctx)
    ctx["gates"], ctx["gate_moves"] = gate_lists(answers)
    ctx["any_agent_tool"] = any(d["has_agent"] for d in ctx["depts"])
    for key in ("org_name",):
        if "|" in ctx[key]:
            errors.append("org.name: must not contain `|` (it lands in a table cell)")
    cos = answers["names"]["cos"].strip()
    ctx["cos"] = cos
    ceo = answers["names"]["ceo"]
    ctx["ceo_later"] = ceo == "later"
    ctx["ceo"] = "" if ctx["ceo_later"] else ceo.strip()
    for label, value in (("names.cos", cos), ("names.ceo", ctx["ceo"])):
        if "|" in value or "\n" in value:
            errors.append("%s: must not contain `|` or a newline (it lands in a table cell and in org.yaml)" % label)
    # repos and tracker
    repos = answers.get("repos")
    ctx["repos"] = []
    if isinstance(repos, list):
        for repo in repos:
            item = {"slug": repo["slug"], "role": repo["role"].strip(), "visibility": repo["visibility"],
                    "issues_home": answers.get("issues_home") == repo["slug"], "protected": repo["protected"]}
            if repo["exists"] is False:
                item["planned"] = True
            ctx["repos"].append(item)
        if answers.get("issues_home") == "hq":
            ctx["repos"].append({"slug": hq_slug(answers["remote"]["hq"]), "role": "hq", "visibility": "private",
                                 "issues_home": True, "protected": False})
    roadmap = answers.get("roadmap")
    ctx["tracker"] = "none"
    if isinstance(roadmap, dict):
        parts = roadmap["url"].rstrip("/").split("/")
        ctx["tracker"] = {"kind": "github-project", "owner": parts[-3], "number": int(parts[-1]),
                          "status_field": roadmap["status_field"].strip()}
    # deferred answers (`later`), in the order of the questions
    deferred = []
    portfolio = ctx["conditions"]["portfolio-company"]
    if ctx["ceo_later"]:
        deferred.append("names.ceo")
    if portfolio and answers.get("policy") == "later":
        deferred.append("policy")
    if purpose == "job" and answers.get("employer_rules") == "later":
        deferred.append("employer_rules")
    if answers["remote"]["hq"] == "later":
        deferred.append("remote.hq")
    if level == "holding" and answers["policies_repo"]["remote"] == "later":
        deferred.append("policies_repo.remote")
    if answers.get("repos") == "later":
        deferred.append("repos")
    if answers.get("roadmap") == "later":
        deferred.append("roadmap")
    if answers["attribution"] == "later":
        deferred.append("attribution")
    ctx["deferred"] = deferred
    ctx["ceilings"] = None
    if level == "holding":
        repo = answers["policies_repo"]
        given = repo.get("ceiling") or render.get("ceilings")
        if given:
            ctx["ceilings"] = dict(given)
        else:
            depts_ceiling = ctx["model_depts"]
            ctx["ceilings"] = {"cos": ctx["model_cos"], "departments": depts_ceiling, "workers": tier_below(depts_ceiling)}
    return ctx


# ---------------------------------------------------------------------------------------------
# pending items (company/state.md, "Waiting on the CEO")

DEFERRED_DEFAULTS = {
    "names.ceo": ("Set your display name", "the CEO display name; it goes to org.yaml ceo.display_name"),
    "policy": ("Add the holding policy", "whether this company follows a holding policy; if it does, tell the CoS the policies repo remote, your local clone path and the pin, which go to org.yaml policy"),
    "employer_rules": ("Add the employer rules link", "the pointer to the employer's rules on data, AI tools and accounts; it goes to org.yaml employer_rules"),
    "remote.hq": ("Add the hq remote URL", "the hq remote URL; when you have it, tell the CoS, who runs git remote add origin <url>"),
    "policies_repo.remote": ("Add the policies remote URL", "the policies repo remote URL; when you have it, tell the CoS, who runs git -C <path> remote add origin <url> and records it in org.yaml policies_repo.remote"),
    "repos": ("Add your product repos", "the product repos and the one that holds cross-cutting issues; tell the CoS, who records them in org.yaml repos"),
    "roadmap": ("Add your roadmap board", "the GitHub Project board of your roadmap and its status field; tell the CoS, who records it in org.yaml tracker"),
    "attribution": ("Choose commit signing", "how commits and pull requests made in this hq are signed; tell the CoS, who writes the attribution key of .claude/settings.json"),
}


def planned_default(repo, repos):
    role = one_line(repo["role"])
    name = repo["slug"].split("/")[1]
    same = [r for r in repos if r.get("planned") and r["role"] == repo["role"]]
    for label in ((role,) if len(same) == 1 else ()) + (name,):
        title = "Create the %s repo" % label
        if len(title) <= 60 and "*" not in title and ":" not in title and 3 <= len(title.split()) <= 6:
            return title
    return "Create a planned repo"


def due_for(date, urgency):
    """The due date of a setup item, as loose as schemas/state.md ("Due marker") says: a day this week for high, this month for normal, this quarter for low."""
    day = datetime.date.fromisoformat(date)
    if urgency == "high":
        return (day + datetime.timedelta(days=7)).isoformat()
    if urgency == "normal":
        return day.strftime("%Y-%m")
    return "%d-Q%d" % (day.year, (day.month - 1) // 3 + 1)


def build_items(ctx, errors):
    """The pending items in the order of the wizard: kept loosenings, planned repos, deferred answers."""
    answers, render = ctx["answers"], ctx["render"]
    given = render.get("items") or {}
    org_id, date = ctx["org_id"], ctx["date"]
    wanted, items, missing = set(), [], []

    def text_for(key, default_title, default_text):
        entry = given.get(key)
        wanted.add(key)
        if entry:
            return entry["title"].strip(), entry["text"].strip()
        if not ctx["english"]:
            missing.append((key, default_title, default_text))
            return default_title, default_text
        return default_title, default_text

    n = 0

    def add(kind, urgency, key, title, text, deferred_path=None, repo=None):
        nonlocal n
        n += 1
        code = "%s-A%d" % (org_id, n)
        line = "- %s [%s] {%s}: **%s**: %s (due %s) (since %s)" % (code, urgency, kind, title, text, due_for(date, urgency), date)
        items.append({"code": code, "urgency": urgency, "kind": kind, "key": key, "title": title, "text": text,
                      "line": line, "deferred_path": deferred_path})

    check = (render.get("policy_check") or {})
    for i, entry in enumerate(check.get("kept") or [], 1):
        key = "loosening:%d" % i
        over = given.get(key)
        wanted.add(key)
        title, text = (over["title"].strip(), over["text"].strip()) if over else (entry["title"].strip(), entry["text"].strip())
        add("ok", "high", key, title, text)
    for repo in ctx["repos"]:
        if not repo.get("planned"):
            continue
        key = "planned:%s" % repo["slug"]
        text_default = "create the GitHub repo %s (%s): run gh repo create %s --%s, then tell the CoS" % (
            repo["slug"], repo["visibility"], repo["slug"], repo["visibility"])
        title, text = text_for(key, planned_default(repo, ctx["repos"]), text_default)
        add("do", "normal", key, title, text)
    for path in ctx["deferred"]:
        key = "deferred:%s" % path
        title0, what = DEFERRED_DEFAULTS[path]
        if path == "policies_repo.remote":
            what = what.replace("<path>", answers["policies_repo"]["path"])
        text0 = "answer the setup question deferred at setup: %s" % what
        title, text = text_for(key, title0, text0)
        add("do", "low", key, title, text, deferred_path=path)
    if missing:
        for key, title, text in missing:
            errors.append('render.items["%s"]: required when language.chat is not en (title and text, in the chat language). English default: title "%s", text "%s"' % (key, title, text))
    for key in given:
        if key not in wanted:
            errors.append('render.items["%s"]: no pending item needs this key' % key)
    for item in items:
        if len(item["line"]) > 300:
            errors.append("pending item %s is %d characters: at most 300 (shorten render.items text)" % (item["code"], len(item["line"])))
        words = len(item["title"].split())
        if ctx["english"] and not 3 <= words <= 6:
            ctx.setdefault("warnings", []).append("pending item %s: the title has %d words (3 to 6 expected)" % (item["code"], words))
    return items


# ---------------------------------------------------------------------------------------------
# placeholder values

def mark(ctx, path, items):
    """`deferred (<code>)` for a deferred answer, else None."""
    for item in items:
        if item["deferred_path"] == path:
            return "deferred (%s)" % item["code"]
    return None


def departments_yaml(ctx):
    if not ctx["depts"]:
        return "[]"
    lines = []
    for d in ctx["depts"]:
        lines.append("  - id: %s" % yaml_scalar(d["id"]))
        lines.append("    agent: %s" % yaml_scalar(d["agent"]))
        if d["way"] == "catalog":
            lines.append("    from_catalog: %s" % d["id"])
            if d["changes"]:
                lines.append("    adapted: true")
        elif d["way"] == "custom":
            lines.append("    from_catalog: custom")
        else:
            lines.append("    from_catalog: own")
            lines.append("    kind: %s" % d["spec"]["kind"])
            lines.append("    location: %s" % dq(one_line(d["spec"]["location"])))
        lines.append("    display_name: %s" % yaml_scalar(d["display"]))
        if d["way"] != "own":
            lines.append("    model: %s" % d["model"])
            if d["same"]:
                lines.append("    workers: same")
        lines.append("    connectors: []")
    return "\n" + "\n".join(lines)


def repos_yaml(ctx):
    if not ctx["repos"]:
        return "[]"
    lines = []
    for r in ctx["repos"]:
        lines += ["  - slug: %s" % yaml_scalar(r["slug"]), "    role: %s" % yaml_scalar(r["role"]),
                  "    visibility: %s" % r["visibility"], "    issues_home: %s" % str(r["issues_home"]).lower(),
                  "    protected: %s" % str(r["protected"]).lower()]
        if r.get("planned"):
            lines.append("    planned: true")
    return "\n" + "\n".join(lines)


def tracker_yaml(ctx):
    t = ctx["tracker"]
    if t == "none":
        return "none"
    return "\n  kind: github-project\n  owner: %s\n  number: %d\n  status_field: %s" % (yaml_scalar(t["owner"]), t["number"], dq(t["status_field"]))


def policy_yaml(ctx):
    policy = ctx["answers"].get("policy")
    if not isinstance(policy, dict):
        return "null"
    return "\n  repo: %s\n  local: %s\n  pin: %s" % (yaml_scalar(policy["repo"]), yaml_scalar(policy["local"]), yaml_scalar(str(policy["pin"])))


def policies_repo_yaml(ctx):
    if ctx["level"] != "holding":
        return "null"
    repo = ctx["answers"]["policies_repo"]
    remote = repo["remote"]
    return "\n  local: %s\n  remote: %s" % (yaml_scalar(repo["path"]), dq("" if remote in ("none", "later") else remote))


def gates_table(ctx):
    rows = ["| Tier | Rule | Action ids |", "|---|---|---|"]
    for tier in sa.GATE_TIERS:
        ids = ", ".join("`%s`" % a for a in ctx["gates"][tier]) or "none"
        rows.append("| %s | %s | %s |" % (tier, RULES[tier], ids))
    return "\n".join(rows)


def departments_table(ctx):
    rows = ["| Agent | Name | Role | Id | Use for |", "|---|---|---|---|---|"]
    use_for = ctx["render"].get("use_for") or {}
    for d in ctx["depts"]:
        phrase = use_for.get(d["id"])
        if phrase is None:
            if d["way"] == "catalog":
                phrase = catalog_use_for(d["id"])
            else:
                phrase = lower_first(trim_phrase(d["core_job"]))
        rows.append("| %s | %s | %s | %s | %s |" % (d["agent"], d["display"], d["role"], d["id"], phrase.strip()))
    return "\n".join(rows)


def attribution_text(ctx, items):
    value = ctx["answers"]["attribution"]
    if value == "later":
        return mark(ctx, "attribution", items)
    if value == "default":
        return "Claude Code default"
    if value == "none":
        return "none"
    return "custom"


def setup_values(ctx, items):
    answers = ctx["answers"]
    purpose, level = ctx["purpose"], ctx["level"]
    # departments
    parts = []
    for d in ctx["depts"]:
        if d["way"] == "own":
            inner = "own %s %s" % (d["spec"]["kind"], d["spec"]["name"])
            if d["spec"]["replaces"] != "none":
                inner += ", replaces %s" % d["spec"]["replaces"]
        else:
            inner = d["model"]
            if d["same"]:
                inner += ", workers on %s" % d["model"]
            if d["way"] == "catalog" and d["changes"]:
                inner += ", changed"
        parts.append("%s (%s)" % (d["id"], inner))
    departments = ", ".join(parts) or "none"
    # personas
    personas = ["CoS: %s" % ctx["cos"]]
    for d in ctx["depts"]:
        if d["display"].lower() != d["role"].lower():
            personas.append("%s: %s (agent %s)" % (d["id"], d["display"], d["agent"]))
    if ctx["ceo_later"]:
        personas.append("CEO: %s" % mark(ctx, "names.ceo", items))
    elif ctx["ceo"]:
        personas.append("CEO: %s" % ctx["ceo"])
    gates = "framework table" if not ctx["gate_moves"] else "framework table with changes: %s" % "; ".join(ctx["gate_moves"])
    # policy
    if level == "holding":
        policy = "not applicable (holding)"
    elif purpose == "personal":
        policy = "not applicable (personal)"
    elif purpose == "job":
        rules = answers["employer_rules"]
        shown = mark(ctx, "employer_rules", items) if rules == "later" else rules
        policy = "not applicable (job); employer rules: %s" % shown
    else:
        value = answers["policy"]
        if value == "none":
            policy = "none"
        elif value == "later":
            policy = mark(ctx, "policy", items)
        else:
            check = ctx["render"].get("policy_check") or {}
            result = check.get("result", "skipped")
            kept = len(check.get("kept") or [])
            verdict = {"ok": "OK", "skipped": "skipped", "loosenings": "%d loosening(s) kept" % kept}[result]
            policy = "%s @ %s (check: %s)" % (value["repo"] or value["local"], str(value["pin"])[:7], verdict)
    # repositories
    hq = answers["remote"]["hq"]
    shown_hq = mark(ctx, "remote.hq", items) if hq == "later" else hq
    repos = "hq remote: %s" % shown_hq
    if level == "holding":
        pr_remote = answers["policies_repo"]["remote"]
        shown = mark(ctx, "policies_repo.remote", items) if pr_remote == "later" else pr_remote
        repos += "; policies repo: %s, remote: %s" % (answers["policies_repo"]["path"], shown)
    if purpose == "job":
        repos += ", hosted on: %s" % {"personal": "personal account", "employer": "employer account", "undecided": "not decided"}[answers["remote"]["hosted_on"]]
    if level == "company" and purpose != "personal":
        if answers["repos"] == "later":
            listed, home = mark(ctx, "repos", items), "none"
        else:
            listed = ", ".join("%s (%s, %s, %s%s)" % (r["slug"], r["role"], r["visibility"], "protected" if r["protected"] else "not protected",
                                                    ", planned" if r.get("planned") else "") for r in ctx["repos"]) or "none"
            home = next((r["slug"] for r in ctx["repos"] if r["issues_home"]), "none")
        if answers["roadmap"] == "later":
            tracker = mark(ctx, "roadmap", items)
        elif ctx["tracker"] == "none":
            tracker = "none"
        else:
            tracker = "%s project %d" % (ctx["tracker"]["owner"], ctx["tracker"]["number"])
        repos += "; product repos: %s; issues home: %s; tracker: %s" % (listed, home, tracker)
    repos += "; attribution: %s" % attribution_text(ctx, items)
    services = ctx["render"].get("services") or []
    count = 3 if ctx["express"] else (9 if level == "holding" or purpose == "personal" else 10)
    return {
        "SETUP_DEPARTMENTS": departments, "SETUP_PERSONAS": "; ".join(personas), "SETUP_GATES": gates,
        "SETUP_POLICY": policy, "SETUP_REPOS": repos, "SETUP_SERVICES": ", ".join(s.strip() for s in services) or "none",
        "SETUP_QUESTION_COUNT": str(count),
    }


def default_summary(ctx):
    return "Org set up with its first departments" if ctx["depts"] else "Org set up"


def org_values(ctx, items, version):
    answers = ctx["answers"]
    purpose = ctx["purpose"]
    summary = ctx["render"].get("setup_summary")
    if summary is None:
        summary = default_summary(ctx)
    gates = ctx["gates"]
    employer = answers.get("employer_rules")
    values = {
        "ORG_NAME": ctx["org_name"], "ORG_ID": ctx["org_id"], "PURPOSE": purpose, "LEVEL": ctx["level"],
        "COS_DISPLAY_NAME": ctx["cos"], "EMPLOYER_RULES": dq(employer.strip()) if purpose == "job" and employer not in ("none", "later") else "null",
        "CHAT_LANGUAGE": ctx["chat"], "FILE_LANGUAGE": ctx["files_lang"], "CEO_ROLE_ID": "ceo", "CEO_DISPLAY_NAME": ctx["ceo"],
        "CEO_PROFILE": answers["ceo"]["profile"], "FRAMEWORK_VERSION": version, "DATE": ctx["date"],
        "SETUP_SUMMARY": summary.strip(), "MODEL_COS": ctx["model_cos"], "MODEL_DEPARTMENTS": ctx["model_depts"],
        "MODEL_WORKERS": ctx["model_workers"], "DEPARTMENTS_TABLE": departments_table(ctx) if ctx["depts"] else "",
        "GATES_TABLE": gates_table(ctx), "DEPARTMENTS_YAML": departments_yaml(ctx),
        "GATES_FREE": "[%s]" % ", ".join(gates["free"]), "GATES_NOTICE": "[%s]" % ", ".join(gates["notice"]),
        "GATES_OK": "[%s]" % ", ".join(gates["ok"]), "GATES_DESTRUCTIVE": answers.get("destructive", "deny"),
        "VISION_WHAT": str(answers["about"]["what"]).strip("\n").rstrip(), "VISION_WHY": str(answers["about"]["why"]).strip("\n").rstrip(),
        "STAGE": answers["about"]["stage"], "POLICY_YAML": policy_yaml(ctx), "POLICIES_REPO_YAML": policies_repo_yaml(ctx),
        "REPOS_YAML": repos_yaml(ctx), "TRACKER_YAML": tracker_yaml(ctx),
        "ADVISORY_DEPARTMENTS": "health, money, paperwork, legal, finance, tax" if purpose == "personal" else "legal, finance, tax",
        "OTHER_ACCOUNTS_EXAMPLE": ("for example the CEO's personal accounts; the employer's accounts used for this job are this org's accounts"
                                   if purpose == "job" else "for example an employer's"),
    }
    values.update(setup_values(ctx, items))
    if ctx["ceilings"]:
        values.update(CEILING_COS=ctx["ceilings"]["cos"], CEILING_DEPARTMENTS=ctx["ceilings"]["departments"],
                      CEILING_WORKERS=ctx["ceilings"]["workers"])
    return values


# ---------------------------------------------------------------------------------------------
# files

def instance_files(ctx, values):
    """Every file of templates/instance, rendered."""
    files = {}
    base = ROOT / "templates" / "instance"
    org_values_yaml = dict(values)
    org_values_yaml.update(ORG_NAME=yaml_scalar(ctx["org_name"]), COS_DISPLAY_NAME=inner_dq(ctx["cos"]),
                           CEO_DISPLAY_NAME=inner_dq(ctx["ceo"]))
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base).as_posix()
        if rel == "company/todo.md":
            continue  # opt-in: the CoS creates it on the first request
        if rel == "portfolio.yaml" and ctx["level"] != "holding":
            continue
        out_rel = {"gitignore": ".gitignore", "ignore": ".ignore"}.get(rel, rel)
        text = read_text(path)
        style = "html" if rel.endswith(".md") else "hash"
        if rel.endswith(".json") or rel.endswith(".gitkeep"):
            files[out_rel] = text
            continue
        use = org_values_yaml if rel == "org.yaml" else values
        files[out_rel] = render_template(text, ctx, use, rel, style)
    return files


def seed_state(text, items, ctx):
    """company/state.md: the pending items under "Waiting on the CEO" and next_action."""
    if items:
        marker = "## Waiting on the CEO\n\n- none"
        if marker not in text:
            raise RenderError(["company/state.md: the template has no empty `Waiting on the CEO` section"])
        text = text.replace(marker, "## Waiting on the CEO\n\n" + "\n".join(i["line"] for i in items), 1)
        text = text.replace("next_action: 1\n", "next_action: %d\n" % (len(items) + 1), 1)
    return text


def seed_decision(text, ctx):
    """decisions/0001-setup.md: on the express path, say so and list every default taken."""
    if not ctx["express"]:
        return text
    taken = express_defaults(ctx["raw"], ctx["answers"])
    lines = ["The express path was used: four answers were given (language, purpose, name, departments) and every other answer took its documented default (`schemas/setup-answers.yaml`, \"Express path\"). Defaults taken:", ""]
    lines += ["- `%s`: %s" % (path, show(value)) for path, value in taken if path != "mode"]
    block = "\n".join(lines)
    marker = "\n\n## Options"
    if marker not in text:
        raise RenderError(["decisions/0001-setup.md: the template has no Options section"])
    return text.replace(marker, "\n\n" + block + marker, 1)


def add_inputs(charter, lines, dept_id):
    """Append `- <line>` to the end of the `## Inputs` list of a charter."""
    rows = charter.split("\n")
    try:
        start = rows.index("## Inputs")
    except ValueError:
        raise RenderError(["departments/%s/charter.md: no `## Inputs` section to add render.inputs to" % dept_id])
    end = next((i for i in range(start + 1, len(rows)) if rows[i].startswith("## ")), len(rows))
    last = max((i for i in range(start + 1, end) if rows[i].startswith("- ")), default=None)
    if last is None:
        last = max(i for i in range(start, end) if rows[i].strip()) if any(rows[i].strip() for i in range(start, end)) else start
    for offset, line in enumerate(lines, 1):
        rows.insert(last + offset, "- " + line.strip())
    return "\n".join(rows)


def custom_line(ctx, dept, key, default_items):
    value = (ctx["render"].get(key) or {}).get(dept["id"])
    if value is not None:
        return value.strip()
    text = ", ".join(lower_first(one_line(i).rstrip(".")) for i in default_items)
    return text.replace(": ", " - ").replace("|", "/")


def department_files(ctx, values):
    files = {}
    inputs = ctx["render"].get("inputs") or {}
    for d in ctx["depts"]:
        dv = dict(values)
        agent_tools = ", ".join(d["tools"]) if d["tools"] else ""
        dv.update(DEPT_ID=d["id"], AGENT_NAME=d["agent"], DISPLAY_NAME=d["display"], ROLE_NAME=d["role"],
                  MODEL=d["model"] or "", WORKER_MODEL=d["worker_model"] or "",
                  WORKER_TIER="on your own tier (top model, workers included)" if d["same"] else "one tier down")
        spec = d["spec"]
        if d["way"] == "catalog":
            charter = read_text(ROOT / "catalog" / d["id"] / "charter.md")
            agent = read_text(ROOT / "catalog" / d["id"] / "agent.md")
            if d["changes"]:
                ch = d["changes"]
                cv = dict(dv)
                cv.update(FROM_CATALOG=d["id"],
                          ADAPT_SCOPE_ADDED=bullets(ch["scope_add"]) if ch.get("scope_add") else "- none",
                          ADAPT_SCOPE_REMOVED=owner_bullets(ch["scope_drop"]) if ch.get("scope_drop") else "- none",
                          ADAPT_EXCLUSIONS_ADDED=owner_bullets(ch["never"]) if ch.get("never") else "- none",
                          ADAPT_TOOLS=d["tool_notes"])
                block = render_template(template("department/changes.md"), ctx, cv, "templates/department/changes.md")
                agent, count = re.subn(r"^tools:.*$", lambda m: "tools: " + agent_tools, agent, count=1, flags=re.M)
                charter = charter.rstrip("\n") + "\n" + block
                agent = agent.rstrip("\n") + "\n" + block
        elif d["way"] == "custom":
            charter = template("department/charter.md")
            agent = template("department/agent.md")
            dv.update(DEPT_SCOPE=bullets(spec["scope"]), DEPT_TRIGGERS=bullets(spec["triggers"]),
                      DEPT_EXCLUSIONS=owner_bullets(spec["exclusions"]), DEPT_CORE_JOB=d["core_job"],
                      DEPT_TOOLS=agent_tools.replace("{{AGENT_NAME}}", d["agent"]),
                      DEPT_TRIGGERS_LINE=custom_line(ctx, d, "triggers_line", spec["triggers"]),
                      DEPT_EXCLUSIONS_LINE=custom_line(ctx, d, "exclusions_line", [e["item"] for e in spec["exclusions"]]))
        else:
            charter = template("department/own-charter.md")
            agent = None
            dv.update(DEPT_TRIGGERS=bullets(spec["use_when"]), DEPT_EXCLUSIONS=owner_bullets(spec["must_not"]),
                      DEPT_CORE_JOB=d["core_job"], OWN_KIND=spec["kind"], OWN_LOCATION=one_line(spec["location"]))
        charter = render_template(charter, ctx, dv, "departments/%s/charter.md" % d["id"])
        if d["id"] in inputs:
            charter = add_inputs(charter, inputs[d["id"]], d["id"])
        files["departments/%s/charter.md" % d["id"]] = charter
        if agent is not None:
            files[".claude/agents/%s.md" % d["agent"]] = render_template(agent, ctx, dv, ".claude/agents/%s.md" % d["agent"])
        files["departments/%s/README.md" % d["id"]] = render_template(template("department/index.md"), ctx, dv, "departments/%s/README.md" % d["id"])
        if d["has_agent"]:
            files[".claude/agents/%s-reader.md" % d["agent"]] = render_template(template("workers/department-reader.md"), ctx, dv, "department-reader")
            files[".claude/agents/%s-worker.md" % d["agent"]] = render_template(template("workers/department-worker.md"), ctx, dv, "department-worker")
    if ctx["any_agent_tool"]:
        files[HOOK_SCRIPT] = read_text(ROOT / "scripts" / "department-bash-guard.py")
        files[WORKER_HOOK_SCRIPT] = read_text(ROOT / "scripts" / "department-worker-guard.py")
    files[COMPACT_SCRIPT] = read_text(ROOT / "scripts" / "compact-memory.py")  # every org: the hq stays the memory on compaction
    files[STREAM_SCRIPT] = read_text(ROOT / "scripts" / "commit-stream-check.py")  # every org: silent without streams/
    return files


def looks_file(ctx):
    if not ctx["depts"]:
        return {}
    lines = ["schema: looks/1", "departments:"]
    for dept_id, icon, colour in colours(ctx["depts"]):
        lines.append("  %s:" % dept_id)
        if icon:
            lines.append("    icon: %s" % icon)
        lines.append("    colour: %s" % colour)
    return {"company/looks.yaml": "\n".join(lines) + "\n"}


def worker_files(ctx, values):
    return {".claude/agents/reader.md": render_template(template("workers/reader.md"), ctx, values, "workers/reader.md"),
            ".claude/agents/worker.md": render_template(template("workers/worker.md"), ctx, values, "workers/worker.md")}


def policies_files(ctx, values):
    if ctx["level"] != "holding":
        return {}
    return {"README.md": render_template(template("policies-repo/README.md"), ctx, values, "policies-repo/README.md"),
            "policy.yaml": render_template(template("policies-repo/policy.yaml"), ctx, values, "policies-repo/policy.yaml", "hash")}


def org_data(ctx):
    """The org data the permission rules follow, the same values as in the org.yaml just rendered."""
    gates = {tier: list(ctx["gates"][tier]) for tier in sa.GATE_TIERS}
    gates["destructive"] = ctx["answers"].get("destructive", "deny")
    return {"gates": gates, "accounts": {"forbidden_connectors": []}, "repos": [dict(r) for r in ctx["repos"]], "tracker": ctx["tracker"]}


def plugin_key():
    plugin = json.loads(read_text(ROOT / ".claude-plugin" / "plugin.json"))
    market = json.loads(read_text(ROOT / ".claude-plugin" / "marketplace.json"))
    return "%s@%s" % (plugin["name"], market["name"]), plugin["version"]


def hook_command(script, args, fallback):
    path = '"${CLAUDE_PROJECT_DIR}/%s"' % script
    return "python3 %s%s || python %s%s || exit %d" % (path, args, path, args, fallback)


def compact_command(mode):
    return hook_command(COMPACT_SCRIPT, " " + mode, 1)


def stream_command():
    return hook_command(STREAM_SCRIPT, "", 0)


def framework_hooks():
    """(event, matcher, script, command, timeout) of every hook every hq has."""
    compact = [(event, matcher, COMPACT_SCRIPT, compact_command(mode), 10) for event, matcher, mode in COMPACT_HOOKS]
    return compact + [(event, "Bash|PowerShell", STREAM_SCRIPT, stream_command(), 30) for event in STREAM_EVENTS]


def add_hooks(settings):
    """Add the framework hooks: each only if absent, an older command is replaced, every other hook is kept."""
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        hooks = settings["hooks"] = {}
    for event, matcher, script, command, timeout in framework_hooks():
        entries = hooks.get(event)
        if not isinstance(entries, list):
            entries = hooks[event] = []
        name = script.rsplit("/", 1)[-1]
        found = False
        for entry in entries:
            for hook in (entry.get("hooks") or []) if isinstance(entry, dict) else []:
                if isinstance(hook, dict) and name in str(hook.get("command", "")):
                    found = True
                    hook["command"] = command
        if not found:
            entries.append({"matcher": matcher, "hooks": [{"type": "command", "command": command, "timeout": timeout}]})


def settings_file(ctx, existing, key):
    """The merged .claude/settings.json text."""
    settings = json.loads(json.dumps(existing)) if existing else {}
    answers = ctx["answers"]
    if answers["enable_plugin"]:
        plugins = settings.get("enabledPlugins")
        if plugins is None:
            settings["enabledPlugins"] = {key: True}
        elif isinstance(plugins, dict):
            plugins.setdefault(key, True)
    attribution = answers["attribution"]
    if attribution == "none":
        settings["attribution"] = {"commit": "", "pr": ""}
    elif isinstance(attribution, dict):
        settings["attribution"] = {"commit": attribution["commit"], "pr": attribution["pr"]}
    merged = pr.merge(settings, org_data(ctx), pr.load_groups(), pr.load_retired())
    add_hooks(merged)
    return json.dumps(merged, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------------------------------------
# checks on the rendered files (in memory, before anything is written)

def boot_budgets():
    text = read_text(ROOT / "scripts" / "check-boot-set.sh")
    block = re.search(r"BUDGETS='(.*?)'\n# BUDGETS END", text, re.S).group(1)
    budgets = {}
    for line in block.splitlines():
        name, number = line.split()
        budgets[name] = int(number)
    return budgets


def template_blob():
    """All the framework text a file can be rendered from (templates and catalog), for the leftover search."""
    parts = []
    for folder in ("templates", "catalog"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in (".md", ".yaml", ".json", ""):
                parts.append(read_text(path))
    return "\n".join(parts)


def frontmatter(text):
    parts = text.split("---")
    return parts[1] if text.startswith("---") and len(parts) > 2 else None


def self_checks(ctx, files, values, items, settings_text, errors, policy_files):
    """Run the post-generation checks that make sense on the files in memory. Returns the list of checks done."""
    done = []
    texts = dict(files)
    for rel, text in policy_files.items():
        texts["policies-repo/" + rel] = text
    # leftovers
    user_strings = []

    def collect(value):
        if isinstance(value, str):
            user_strings.extend(s.strip() for s in value.splitlines() if len(s.strip()) >= 3)
        elif isinstance(value, dict):
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)
    collect(ctx["answers"])
    framework_text = template_blob()
    for rel, text in texts.items():
        if rel in (HOOK_SCRIPT, WORKER_HOOK_SCRIPT):
            continue
        for number, line in enumerate(text.split("\n"), 1):
            if re.search(r"\{\{|<!-- (IF|END IF)|# (IF|END IF)", line):
                errors.append("%s:%d: a placeholder or conditional marker is left in the file" % (rel, number))
                continue
            for hit in LEFTOVER.finditer(line):
                fragment = line[max(0, hit.start() - 12):hit.end() + 12]
                if fragment in framework_text:
                    continue  # the same words are in a template: standard text, not a leftover
                if any(s in line for s in user_strings):
                    ctx.setdefault("warnings", []).append("%s:%d: excluded from the leftover search, it holds text from the answers" % (rel, number))
                else:
                    errors.append("%s:%d: leftover pattern in the file: %s" % (rel, number, line.strip()[:80]))
                break
    done.append("no placeholder, conditional marker or other leftover in any file")
    # job rules
    for rel in ["CLAUDE.md"] + [r for r in files if r.startswith(".claude/agents/")]:
        text = files.get(rel, "")
        if ctx["purpose"] == "job" and "for example an employer's" in text:
            errors.append("%s: \"for example an employer's\" is left in a job hq" % rel)
        if ctx["purpose"] != "job" and "used for this job" in text:
            errors.append("%s: \"used for this job\" is left in a hq that is not a job hq" % rel)
    done.append("purpose-specific account sentences")
    # org.yaml
    org_text = files["org.yaml"]
    if yaml is not None:
        try:
            org = yaml.safe_load(org_text)
            if not isinstance(org, dict) or org.get("schema") != "org/5":
                errors.append("org.yaml: not a mapping with schema org/5")
            else:
                if [d.get("id") for d in org.get("departments") or []] != [d["id"] for d in ctx["depts"]]:
                    errors.append("org.yaml: the departments do not match the answers")
                if org["org"].get("id") != ctx["org_id"] or org["org"].get("name") != ctx["org_name"]:
                    errors.append("org.yaml: the org id or name does not round-trip (check for characters that need quoting)")
                if (org.get("ceo") or {}).get("display_name") != ctx["ceo"] or (org.get("cos") or {}).get("display_name") != ctx["cos"]:
                    errors.append("org.yaml: a display name does not round-trip")
            done.append("org.yaml parses (PyYAML) and matches the answers")
        except yaml.YAMLError as exc:
            errors.append("org.yaml does not parse: %s" % (str(exc).splitlines()[0] if str(exc) else exc))
    else:
        done.append("org.yaml: YAML parse not run (PyYAML is not installed)")
    # agent files
    agent_files = {r: t for r, t in files.items() if r.startswith(".claude/agents/")}
    expected = {".claude/agents/reader.md", ".claude/agents/worker.md"}
    for d in ctx["depts"]:
        if d["way"] != "own":
            expected.add(".claude/agents/%s.md" % d["agent"])
        if d["has_agent"]:
            expected |= {".claude/agents/%s-reader.md" % d["agent"], ".claude/agents/%s-worker.md" % d["agent"]}
    if set(agent_files) != expected:
        errors.append("agent files do not match the departments: %s" % sorted(set(agent_files) ^ expected))
    models = {}
    for d in ctx["depts"]:
        if d["way"] != "own":
            models[d["agent"]] = d
    for rel, text in sorted(agent_files.items()):
        name = rel[len(".claude/agents/"):-3]
        front = frontmatter(text)
        if front is None:
            errors.append("%s: no frontmatter" % rel)
            continue
        if yaml is not None:
            try:
                data = yaml.safe_load(front)
            except yaml.YAMLError as exc:
                errors.append("%s: the frontmatter does not parse (a `: ` inside an unquoted description?): %s" % (rel, str(exc).splitlines()[0]))
                continue
            if not isinstance(data, dict):
                errors.append("%s: the frontmatter is not a mapping" % rel)
                continue
            tools = str(data.get("tools") or "")
            if data.get("name") != name:
                errors.append("%s: name is %r, expected %r" % (rel, data.get("name"), name))
            if not tools:
                errors.append("%s: no explicit tools list" % rel)
            if "mcp__" in tools:
                errors.append("%s: tools must hold no connector tool" % rel)
            if name.endswith(("reader", "worker")) and ("Skill" in tools or "Agent" in tools):
                errors.append("%s: a reader or worker has neither Skill nor Agent" % rel)
        else:
            desc = re.search(r"^description: (.*)$", front, re.M)
            if not re.search(r"^name: %s$" % re.escape(name), front, re.M) or not re.search(r"^tools: \S", front, re.M):
                errors.append("%s: name or tools line is wrong" % rel)
            if desc and (": " in desc.group(1) or " #" in desc.group(1)):
                errors.append("%s: the description holds `: ` or ` #`, which breaks the YAML" % rel)
        d = models.get(name)
        if d is not None:
            hooks = ["department-%s-guard.py" % guard in front for guard in ("bash", "worker")]
            if hooks != [d["has_agent"]] * 2:
                errors.append("%s: the hooks block must be present exactly for a department with an Agent tool" % rel)
            tools_line = re.search(r"^tools: (.*)$", front, re.M).group(1)
            if d["has_agent"]:
                if "Bash" not in tools_line or "Agent(%s-reader, %s-worker)" % (name, name) not in tools_line or "Edit" in tools_line or "Write" in tools_line:
                    errors.append("%s: a non-advisory department needs Bash and its Agent(...) and neither Edit nor Write" % rel)
            elif d["advisory"] and ("Agent" in tools_line or "Bash" in tools_line):
                errors.append("%s: an advisory department has no Agent and no Bash" % rel)
        for suffix in ("-reader", "-worker"):
            if name.endswith(suffix) and name[:-len(suffix)] in models:
                dept = models[name[:-len(suffix)]]
                if not re.search(r"^model: %s$" % re.escape(dept["worker_model"]), front, re.M):
                    errors.append("%s: model must be the department's worker model %s" % (rel, dept["worker_model"]))
        if name in ("reader", "worker") and not re.search(r"^model: %s$" % ctx["model_workers"], front, re.M):
            errors.append("%s: model must be %s" % (rel, ctx["model_workers"]))
    done.append("agent files: expected set, names, tools, hooks, worker models")
    # settings
    try:
        settings = json.loads(settings_text)
        allow, ask = settings.get("permissions", {}).get("allow", []), settings.get("permissions", {}).get("ask", [])
        if allow.count(pr.SKILL_RULE) != 1:
            errors.append(".claude/settings.json: permissions.allow must hold %s exactly once" % pr.SKILL_RULE)
        if set(allow) & set(ask):
            errors.append(".claude/settings.json: a rule is in both allow and ask")
        for event, matcher, script, command, timeout in framework_hooks():
            name = script.rsplit("/", 1)[-1]
            n = sum(1 for e in settings.get("hooks", {}).get(event, []) for h in e.get("hooks", [])
                    if name in h.get("command", "") and e.get("matcher") == matcher and h.get("command") == command)
            if n != 1:
                errors.append(".claude/settings.json: the %s hook for %s must be present exactly once" % (event, name))
        for script in (COMPACT_SCRIPT, STREAM_SCRIPT):
            if script not in files:
                errors.append("%s is missing" % script)
        done.append(".claude/settings.json parses as JSON; Skill rule once; no rule in allow and ask; both compaction hooks and both stream check hooks once")
    except ValueError as exc:
        errors.append(".claude/settings.json does not parse: %s" % exc)
    # state
    state = files["company/state.md"]
    sections = re.findall(r"^## (.*)$", state, re.M)
    if sections != ["Products and status", "Key numbers", "Risks", "Open decisions", "Waiting on the CEO"]:
        errors.append("company/state.md: the five H2 sections are not exactly as in schemas/state.md")
    for number, line in enumerate(state.split("\n"), 1):
        if len(line) > 300:
            errors.append("company/state.md:%d: %d characters, at most 300" % (number, len(line)))
    pending = state.split("## Waiting on the CEO\n\n", 1)[1].strip().split("\n")
    shape = re.compile(r"^- %s-A\d+ \[(high|normal|low)\] \{(ok|do)\}: \*\*[^*:\n]{1,60}\*\*: .+ \(due \d{4}(-\d{2}(-\d{2})?|-Q[1-4])\) \(since \d{4}-\d{2}-\d{2}\)$" % re.escape(ctx["org_id"]))
    if pending != ["- none"] and not all(shape.match(line) for line in pending):
        errors.append("company/state.md: a pending line is not in the line format of schemas/state.md")
    if len(pending) != max(len(items), 1):
        errors.append("company/state.md: the pending list does not hold one line per item")
    done.append("company/state.md: frontmatter, five sections, pending line format, 300 characters")
    # budgets
    budgets = boot_budgets()
    total = 0
    for name, budget in budgets.items():
        if name == "TOTAL":
            continue
        size = len(files[name].encode("utf-8")) if name in files else 0
        total += size
        if size > budget:
            errors.append("%s: %d bytes, over its budget of %d (schemas/boot-set.md)" % (name, size, budget))
    if total > budgets["TOTAL"]:
        errors.append("the boot set is %d bytes, over its budget of %d" % (total, budgets["TOTAL"]))
    ctx["boot_total"] = total
    ctx["claude_size"] = len(files["CLAUDE.md"].encode("utf-8"))
    if budgets["CLAUDE.md"] != CLAUDE_BUDGET:
        errors.append("scripts/check-boot-set.sh budgets CLAUDE.md at %d, not %d as schemas/boot-set.md says" % (budgets["CLAUDE.md"], CLAUDE_BUDGET))
    done.append("boot set budgets (CLAUDE.md %d bytes of %d; whole set %d of %d)" % (ctx["claude_size"], CLAUDE_BUDGET, total, budgets["TOTAL"]))
    # files that must exist
    for rel in ("company/looks.yaml",) if ctx["depts"] else ():
        if rel not in files:
            errors.append("missing %s" % rel)
    for rel in (".gitignore", ".ignore", "archive/README.md", "streams/README.md", "company/threads/README.md", "company/threads/period-summaries.json"):
        if rel not in files:
            errors.append("missing %s" % rel)
    gitignore = files[".gitignore"]
    for needed in ("accounts.local.yaml", ".claude/settings.local.json"):
        if needed not in gitignore:
            errors.append(".gitignore does not list %s" % needed)
    if ("private/" in gitignore) != (ctx["purpose"] == "personal"):
        errors.append(".gitignore lists private/ exactly for a personal hq")
    if "archive/" not in files[".ignore"] or "archive/" in gitignore:
        errors.append(".ignore must list archive/ and .gitignore must not")
    done.append("gitignore, ignore and the folder indexes")
    return done


# ---------------------------------------------------------------------------------------------
# the whole render

def validate(raw):
    """Run the full checker (express expansion included) and the render rules. Returns (answers, errors, warnings)."""
    checker = sa.Checker(raw, "answers")
    errors = list(checker.run())
    warnings = list(checker.warnings)
    return checker.doc, errors, warnings


def tasks_left(ctx):
    answers = ctx["answers"]
    tasks = ["git: git init --quiet in the hq folder, then ask the CEO before the first commit (never push)"]
    hq = answers["remote"]["hq"]
    if hq not in ("none", "later"):
        tasks.append("git: git remote add origin %s in the hq folder (never push)" % hq)
    if ctx["level"] == "holding":
        tasks.append("git: git init --quiet in the policies repo folder, show git status --short, ask before its first commit; "
                     "if a remote was given, git remote add origin <url> there (never push)")
    tasks.append("plugin: check that the plugin is installed for this folder (pwd -P and claude plugin list --json) and offer to install it")
    tasks.append("services: reading the services the CEO picks is not done by this script (render.services only records their names)")
    if answers.get("existing"):
        tasks.append("existing system: the scan rows (links and copies), the vision lines at the end of company/vision.md, the operating rules at "
                     "the end of CLAUDE.md, accounts.local.yaml and the section \"From your own system\" of decisions/0001-setup.md; then run scripts/check-boot-set.sh")
    if ctx["files_lang"] != "en":
        tasks.append("language: the files language is %s; the templates are English framework text and stay as rendered (do not translate files by hand); the CEO's answers are verbatim and the pending lines use the chat language" % ctx["files_lang"])
    if isinstance(answers.get("policy"), dict):
        tasks.append("policy: if the pinned policy sets language.files, the lines the CEO reads must be in that language, not language.chat")
    return tasks


def render_all(raw, out_dir, policies_out):
    """Build every file in memory. Returns a result dict; raises RenderError for any problem."""
    answers, errors, warnings = validate(raw)
    render = (answers.get("render") if isinstance(answers, dict) else None) or {}
    if errors:
        raise RenderError(errors)
    ctx = build_context(raw, answers, render, errors)
    ctx["warnings"] = warnings
    if not ctx["english"] and "setup_summary" not in render:
        errors.append('render.setup_summary: required when language.chat is not en (one line, at most 80 characters, in the chat language). English default: "%s"' % default_summary(ctx))
    items = build_items(ctx, errors)
    if errors:
        raise RenderError(errors)
    key, version = plugin_key()
    values = org_values(ctx, items, version)
    files = instance_files(ctx, values)
    files["company/state.md"] = seed_state(files["company/state.md"], items, ctx)
    files["decisions/0001-setup.md"] = seed_decision(files["decisions/0001-setup.md"], ctx)
    files.update(department_files(ctx, values))
    files.update(looks_file(ctx))
    files.update(worker_files(ctx, values))
    existing = None
    settings_path = Path(out_dir) / ".claude" / "settings.json"
    if settings_path.is_file():
        try:
            existing = json.loads(read_text(settings_path))
        except ValueError as exc:
            errors.append(".claude/settings.json already exists and does not parse as JSON: %s" % exc)
        else:
            if not isinstance(existing, dict) or not isinstance(existing.get("permissions", {}), dict):
                errors.append(".claude/settings.json already exists and is not a JSON object with a permissions object")
    if errors:
        raise RenderError(errors)
    settings_text = settings_file(ctx, existing, key)
    files[".claude/settings.json"] = settings_text
    policy_files = policies_files(ctx, values)
    checks = self_checks(ctx, files, values, items, settings_text, errors, policy_files)
    if errors:
        raise RenderError(errors)
    return {"ctx": ctx, "files": files, "policy_files": policy_files, "items": items, "settings_existed": existing is not None,
            "checks": checks, "warnings": ctx["warnings"], "express": express_defaults(raw, answers) if ctx["express"] else []}


# ---------------------------------------------------------------------------------------------
# the target folder and the write

ANSWERS_NAME = ".setup-answers.json"  # the file the setup wizard writes into the hq folder


def is_empty_enough(path):
    """Only .git, the wizard's answers file, and .claude holding at most settings.json, may be in a folder that counts as empty."""
    problems = []
    for entry in sorted(path.iterdir()):
        if entry.name == ".git" or (entry.name == ANSWERS_NAME and entry.is_file()):
            continue
        if entry.name == ".claude" and entry.is_dir():
            rest = [e.name for e in entry.iterdir() if e.name != "settings.json"]
            if not rest:
                continue
        problems.append(entry.name)
    return problems


def check_target(out_dir, policies_dir, files, policy_files, allow_nonempty):
    errors = []
    for label, folder in (("hq folder", out_dir), ("policies repo folder", policies_dir)):
        if folder is None:
            continue
        if folder.exists() and not folder.is_dir():
            errors.append("%s %s exists and is not a folder" % (label, folder))
            continue
        if folder.is_dir() and not allow_nonempty:
            found = is_empty_enough(folder)
            if found:
                errors.append("%s %s is not empty (found: %s); use an empty folder, or --allow-nonempty to add files without overwriting any" % (label, folder, ", ".join(found)))
    if not errors and out_dir.is_dir():
        for rel in files:
            if rel == ".claude/settings.json":
                continue
            if (out_dir / rel).exists():
                errors.append("%s already exists in the hq folder: an existing file is never overwritten" % rel)
    if not errors and policies_dir is not None and policies_dir.is_dir():
        for rel in policy_files:
            if (policies_dir / rel).exists():
                errors.append("%s already exists in the policies repo folder: an existing file is never overwritten" % rel)
    return errors


def write_text(path, text):
    """Write one file: UTF-8, LF line ends. Replaced by tests to simulate a failure."""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_all(out_dir, files, policies_dir, policy_files, settings_before):
    """Write every file; on any failure remove what this run created, restore settings.json and re-raise."""
    created_files, created_dirs = [], []
    try:
        for base, tree in ((out_dir, files), (policies_dir, policy_files)):
            if base is None:
                continue
            for rel in sorted(tree):
                path = base / rel
                missing = []
                parent = path.parent
                while not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                for folder in reversed(missing):
                    folder.mkdir()
                    created_dirs.append(folder)
                if rel == ".claude/settings.json" and base is out_dir:
                    if settings_before is None:
                        created_files.append(path)
                else:
                    created_files.append(path)
                write_text(path, tree[rel])
    except BaseException:
        for path in reversed(created_files):
            try:
                path.unlink()
            except OSError:
                pass
        if settings_before is not None:
            try:
                write_text(out_dir / ".claude" / "settings.json", settings_before)
            except OSError:
                pass
        for folder in reversed(created_dirs):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise


# ---------------------------------------------------------------------------------------------
# command line

def report(result, out_dir, policies_dir, checked_only):
    ctx = result["ctx"]
    data = {
        "ok": True,
        "mode": "check (nothing written)" if checked_only else "written",
        "out": str(out_dir),
        "org_id": ctx["org_id"],
        "files": sorted(result["files"]),
        "pending_items": [{"code": i["code"], "urgency": i["urgency"], "kind": i["kind"], "title": i["title"], "line": i["line"]} for i in result["items"]],
        "left_for_the_model": tasks_left(ctx),
        "checks_done": result["checks"],
        "claude_md_bytes": ctx["claude_size"],
        "warnings": list(result["warnings"]),
    }
    if policies_dir is not None:
        data["policies_repo"] = {"path": str(policies_dir), "files": sorted(result["policy_files"])}
    if result["express"]:
        data["express_defaults"] = ["%s: %s" % (p, show(v)) for p, v in result["express"] if p != "mode"]
    return json.dumps(data, indent=2, ensure_ascii=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--answers", required=True, help="the answers file (.json; .yaml or .yml when PyYAML is installed)")
    parser.add_argument("--out", required=True, help="the hq folder to render into")
    parser.add_argument("--policies-out", help="holding only: the folder for the policies repo files (default: policies_repo.path)")
    parser.add_argument("--check", action="store_true", help="validate and render in memory, write nothing")
    parser.add_argument("--allow-nonempty", action="store_true", help="render into a folder that holds other files, never overwriting one")
    args = parser.parse_args(argv)
    try:
        raw = load_answers(args.answers)
        out_dir = Path(args.out).resolve()
        result = render_all(raw, out_dir, None)
        ctx = result["ctx"]
        policies_dir = None
        if ctx["level"] == "holding":
            policies_dir = Path(args.policies_out or ctx["answers"]["policies_repo"]["path"]).resolve()
        problems = check_target(out_dir, policies_dir, result["files"], result["policy_files"], args.allow_nonempty)
        if problems:
            raise RenderError(problems)
        before = None
        settings_path = out_dir / ".claude" / "settings.json"
        if result["settings_existed"]:
            before = read_text(settings_path)
        if not args.check:
            try:
                write_all(out_dir, result["files"], policies_dir, result["policy_files"], before)
            except OSError as exc:
                raise RenderError(["write failed (%s); every file this run created was removed" % exc])
        if not args.check:
            answers_file = Path(args.answers).resolve()
            if answers_file == out_dir / ANSWERS_NAME:  # the wizard's answers file is not part of the hq
                try:
                    answers_file.unlink()
                except OSError:
                    pass
        print(report(result, out_dir, policies_dir, args.check))
        return 0
    except RenderError as exc:
        for line in exc.errors:
            print("error: %s" % line, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
