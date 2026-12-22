"""Permission rules generated from the gates of an org (gates/permissions.md).

The rule groups table in gates/permissions.md is the source: `load_groups` reads it,
`generate` turns an org's gates, repos, tracker and forbidden connectors into the `allow`,
`ask` and `deny` lists, and `merge` writes them into a .claude/settings.json mapping,
keeping every other key and every rule that is not managed by that file. Pure Python
standard library, so scripts/render-hq.py can use it on any computer; the checks of the
rules live in scripts/ci/check_permissions.py.
"""
import copy
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "gates" / "permissions.md"
TIERS = ["free", "notice", "ok"]
SKILL_RULE = "Skill(ceo-of-agents:*)"
HEADER = "| Group | Scope | Actions | When free | Rules |"
RETIRED_HEADING = "## Retired rules"


def load_groups():
    """Every row of every table that has the group header, in file order."""
    groups = []
    lines = DOC.read_text(encoding="utf-8").splitlines()
    for start, header in enumerate(lines):
        if header != HEADER:
            continue
        for line in lines[start + 2:]:
            if not line.startswith("|"):
                break
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            name, scope, actions, when_free, rules = cells
            groups.append({
                "name": name,
                "scope": scope,
                "when_free": when_free,
                "actions": re.findall(r"`([a-z-]+)`", actions),
                "rules": re.findall(r"`([^`]+)`", rules),
            })
    return groups


def load_retired():
    """Rules listed under "Retired rules": bullets that start with a rule."""
    lines = DOC.read_text(encoding="utf-8").splitlines()
    start = lines.index(RETIRED_HEADING)
    retired = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        match = re.match(r"^- `([^`]+)`", line)
        if match:
            retired.append(match.group(1))
    return retired


def tier_of(actions, gates):
    rank = 0
    for action in actions:
        for i, tier in enumerate(TIERS):
            if action in gates.get(tier, []):
                rank = max(rank, i)
    return TIERS[rank]


def general(rule):
    """The rule without its repo or tracker part."""
    rule = rule.replace(" -R <slug> *)", " *)")
    return rule.replace(" <number> --owner <owner> *)", " *)")


def per_repo(rule, slug):
    if slug.endswith("/*"):
        return rule.replace(" -R <slug> *)", f" -R {slug})")
    return rule.replace("<slug>", slug)


def has_protected(org):
    """True when `repos:` has any entry with `protected: true` (exact repo, owner pattern or
    planned). An unregistered repo also counts as protected in the gates, but does not
    trigger this: a rule cannot know about repos the org has not listed."""
    return any(r.get("protected") is True for r in (org.get("repos") or []))


def hq_target(g, org, tier):
    """Where the rules of an hq group go: "allow", "ask" or None (nowhere)."""
    # A push cannot be told apart by repo, so an org with a protected repo is asked on every push.
    if g["name"] == "push-current" and has_protected(org):
        return "ask"
    if g["when_free"] == "allow" and tier in ("free", "notice"):
        return "allow"
    return "ask" if tier == "ok" else None


def group_rules(g, org):
    """(allow, ask, deny) rules of one group for an org: the tier mapping."""
    tier = tier_of(g["actions"], org["gates"])
    mode = g["when_free"]
    repos = [r for r in (org.get("repos") or []) if not r.get("planned")]
    tracker = org.get("tracker")
    if mode == "deny":
        # gates.destructive: ask moves the baseline from deny to ask; absent or deny keeps it in deny
        if destructive(org) == "ask":
            return [], list(g["rules"]), []
        return [], [], list(g["rules"])
    if mode == "guard":
        return [], list(g["rules"]), []
    if mode.startswith("guard if "):
        dep = next(x for x in GROUPS_FOR_DEP if x["name"] == mode[len("guard if "):])
        return [], (list(g["rules"]) if group_rules(dep, org)[0] else []), []
    allowed = mode == "allow" and tier in ("free", "notice")
    allow, ask = [], []
    if g["scope"] == "hq":
        target = hq_target(g, org, tier)
        if target == "allow":
            allow += g["rules"]
        elif target == "ask":
            ask += g["rules"]
    elif g["scope"] == "repo":
        if allowed:
            # an owner pattern is never allowed: only exact slugs
            allow += [per_repo(r, x["slug"]) for x in repos
                      if not x["protected"] and not x["slug"].endswith("/*") for r in g["rules"]]
        elif tier == "ok":
            ask += [general(r) for r in g["rules"]]
        if tier != "ok":
            ask += [per_repo(r, x["slug"]) for x in repos if x["protected"] for r in g["rules"]]
    elif g["scope"] == "tracker":
        if isinstance(tracker, dict) and tracker.get("kind") == "github-project":
            if allowed:
                allow += [r.replace("<number>", str(tracker["number"])).replace("<owner>", tracker["owner"]) for r in g["rules"]]
        if tier == "ok":
            ask += [general(r) for r in g["rules"]]
    return allow, ask, []


GROUPS_FOR_DEP = []


def destructive(org):
    """The org's choice for the destructive baseline: `deny` (default) or `ask`."""
    return (org.get("gates") or {}).get("destructive") or "deny"


def generate(org, groups):
    GROUPS_FOR_DEP[:] = groups
    allow, ask, deny = [SKILL_RULE], [], []
    for g in groups:
        a, k, d = group_rules(g, org)
        allow += a
        ask += k
        deny += d
    deny += list((org.get("accounts") or {}).get("forbidden_connectors") or [])
    return dedupe(allow), dedupe(ask), dedupe(deny)


def dedupe(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


# Retired rules that are removed from `ask` only: in `allow` or `deny` they may
# be the user's own rules, so the merge leaves them and the CEO is warned.
ASK_ONLY_RETIRED = ["Bash(git push *)"]

# A bare tool rule in `deny` is the user's own way to block the tool: the merge never removes it.
KEPT_IN_DENY = ["RemoteTrigger"]


def managed_patterns(groups, retired, key="ask"):
    pats = [re.escape(SKILL_RULE)] + [re.escape(r) for r in retired if key == "ask" or r not in ASK_ONLY_RETIRED]
    for g in groups:
        for rule in g["rules"]:
            if key == "deny" and rule in KEPT_IN_DENY:
                continue
            for form in {rule, general(rule)}:
                p = re.escape(form)
                p = p.replace(re.escape("<slug>") + r"\ \*", r"[A-Za-z0-9-]+/(?:[A-Za-z0-9._-]+\ \*|\*)")
                p = p.replace(re.escape("<number>"), r"\d+").replace(re.escape("<owner>"), r"[A-Za-z0-9-]+")
                pats.append(p)
    return re.compile("^(?:" + "|".join(pats) + ")$")


def merge(settings, org, groups, retired):
    allow, ask, deny = generate(org, groups)
    out = copy.deepcopy(settings)
    perms = out.setdefault("permissions", {})
    for key, new in (("allow", allow), ("ask", ask), ("deny", deny)):
        # a forbidden connector in deny is only ever added, never removed
        managed = managed_patterns(groups, retired, key)
        kept = [r for r in perms.get(key, []) if not managed.match(r) or r in new]
        kept += [r for r in new if r not in kept]
        if kept:
            perms[key] = kept
        else:
            perms.pop(key, None)
    return out
