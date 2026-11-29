# Unreleased: a shorter instance CLAUDE.md, under the boot budget

The generated `CLAUDE.md` is smaller: sections that are needed only on demand move to `operating-model.md`, to the `product-repos` skill or to a one-line pointer, and no rule is dropped. A fresh render was up to about 27 KiB and is now at most about 22 KiB for every purpose and level, under the 24 KiB (24,576 bytes) boot budget that the session start checks. An existing hq gets the same change by this note, edited by anchors so a small drift in wording does not stop it.

Why: a filled-in `CLAUDE.md` was over the boot budget from the first day, so every new hq started with a size warning, and trimming it by hand broke the migrations, which find places by exact text. Moving text word for word, with a pointer left behind, keeps every rule and brings the file under budget.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`. `operating-model.md` is not a boot file (it is not read at session start), so what moves there costs nothing at every session.

Plain summary for the CEO: "I made my standing instructions file shorter so it no longer takes more than its share of every session. Nothing was dropped: the less-used rules moved to the operating-model file and are read only when they are needed."

## Edits

How to apply, for the whole note. Do the `operating-model.md` edits (steps A) first, then the `CLAUDE.md` edits (steps B), then the department agent files (step C), so a rule is never in neither place. Find each place by its `##` heading, not by line number. For each section, compare the hq's text with the "Old text" given; if it matches with only small differences (a word, a name, punctuation), treat it as a match and replace it with the "New text". If the CEO has substantially customized a section, keep the custom text, do not replace it, and tell the CEO that section stays long. Skip the edits that name a section the hq does not have (for example no departments, no product repos, a holding, a job or personal hq); the condition is given with each edit. All edits go in one commit.

### A. In `operating-model.md` (add first)

Add each text below word for word. Where the anchor heading is missing from the hq's file, add the new section at the end of the file instead. In these texts, "the CoS" is the chief of staff and "the CEO" is the CEO.

A1. Only an hq that has departments. In "## Talking to departments", after the last item of the list (the item that starts "- **C. Direct session.**"), add this paragraph, then the new section "## Spawning limits" below it. In the new section, if the hq's `CLAUDE.md` names the advisory departments in its "Spawning limits" bullet (for example "legal, finance, tax"), use that same list where the text below has `<advisory departments>`.

New text:

```
The routing table in `CLAUDE.md` has the columns Agent, Name, Role, Id and Use for. Agent is the `name` in `.claude/agents/<agent>.md` and `agent` in `org.yaml`: the department's persona in lowercase (for example `mike`), or its id when it has no persona; the CoS routes by it. Name is what the CEO calls the department; Role is its catalog or custom role; Id is the department id, used for its charter folder, decision cards and handoffs.

## Spawning limits

Every non-advisory department may spawn `reader` and `worker`, and has no Edit or Write tool: every file it changes goes through a `worker` it dispatches with an explicit one-tier-down model. Advisory departments (<advisory departments>) have no `Agent` tool at all and write their own files; when one needs bulk reading, the CoS dispatches a `reader` for it and passes the conclusions on. The `Agent(...)` list in an agent file names agents and is enforced only in direct `claude --agent` sessions, so a dispatched department keeps to it on its own.
```

A2. In "## Rhythms (on demand only)", replace the whole first paragraph (the one that starts "No scheduled automation, no hooks:") with this paragraph. If the hq also has a paragraph that starts "The CoS rule for a scheduled task.", delete it: its rule is now in this one.

New text:

```
No scheduled automation, no hooks: the framework runs nothing unless the CEO opens a session. A scheduled task you set up in your Claude app is yours: ask the CoS to change it and it lists the existing tasks and edits that one in place, never a duplicate (a session `/loop` task has no update: it deletes and recreates it). If the session has no scheduling tool, the CoS says so in one sentence and gives you the steps in the app: Code tab, "Scheduled" in the sidebar, open the task, Edit, change the schedule, save.
```

A3. Only a company hq whose `CLAUDE.md` has the section "## Escalation to the holding" (purpose product, startup or company; not a holding, job or personal hq). Before "## How approvals work", add the section:

New text:

```
## Escalation to the holding

When a decision touches money, personal liability or the portfolio, set `escalate: holding` on the card in `company/decision-queue.md` (the `escalate:` line exists only in company hqs) and add ` [escalate: holding]` to its line in "Open decisions" in `state.md`. The holding reads `state.md` read-only and adds its advice on its side. The CEO carries that advice here when answering the card. The decision is recorded here, only here.
```

A4. Before "## Handoffs", add the section:

New text:

````
## Documents

Analyses and notes (for example the dated files in `departments/<id>/`) start with this frontmatter, so anyone can tell whether they are still current:

```yaml
---
status: current          # current | superseded | archived
as_of: YYYY-MM-DD        # the date the content was true
source_commit: <sha>     # only for a document derived from code or data in a repo
superseded_by: <path>    # only when status is superseded
---
```

- **Where they go.** Work that one department finishes in one go goes in `departments/<id>/`. Work that spans several sessions or departments gets an initiative, `initiatives/<slug>/`, which the CoS opens with the `initiatives` skill: a one-page `status.md` (goal, state, next step, links to documents and decision records) that only the CoS edits. A brief that names an initiative means: write your documents in its folder as `YYYY-MM-DD-<dept-id>-<slug>.md` and put `initiative: <slug>` in your handoff.
- **Indexes.** Each folder of documents has a `README.md` with one line per document, newest first: `- [<file>](<file>): <what it answers>`, with ` (superseded)` when it is; an archived document leaves it. Read the index first and open only the documents you need. Whoever adds, supersedes or archives a document updates the index of its folder in the same change. `initiatives/README.md` and each `status.md` are the CoS's.
- When a newer document replaces one, set `status: superseded` and `superseded_by` on the old one, and leave its body as it is.
- An archived document moves to `archive/`, keeping its path (for example `archive/departments/<id>/<file>`), with `status: archived`. Archive only when the CEO asks or agrees; the move is an hq commit. `.ignore` keeps `archive/` out of default searches: search it only when old material is needed, by naming `archive/` as the path.
- Files with a format of their own keep it and get no such frontmatter: decision records, `company/` files, briefs, charters, agent files, `inbox/` notes, indexes, logs and `status.md`.
````

A5. In "## Plugin requirement", at the end of the paragraph that starts "The `ceo-of-agents` plugin must be installed", right after "the CoS invokes them.", add one space and this sentence (skip it if the paragraph already says that the web does not load plugins):

New text:

```
Claude Code on the web does not load plugins: there, the CoS tells the CEO these procedures are unavailable and suggests a local session for work that needs them.
```

A6. Before "## How to start", add the section "## Skills available" and then the section "## Plain words for a non-technical CEO". Leave out the `product-repos` line if the hq's `CLAUDE.md` has no section "## Product repos and roadmap", and the `portfolio-brief` line unless the hq is a holding.

New text:

```
## Skills available

These are the CoS's own procedures. The CoS invokes them when a request calls for one (see "What the CEO says and what you do" in `CLAUDE.md`). They are hidden from the CEO's `/` menu: the CEO never types them and just talks to the CoS in plain language.

- `session-start`: the start-of-session routine.
- `intake`: frame a new idea or request and route it.
- `record-decision`: turn an answered card into a decision record.
- `weekly-brief`: write the dated brief and summarize it.
- `hq-version`: check the hq's framework version against the installed plugin and apply migrations after the CEO's OK.
- `departments`: add, change or remove a department, or grant one a tool or connector, through a decision card.
- `initiatives`: open, update, close and archive an initiative folder.
- `close-org`: close the org (read-only from then on) or reopen it, each through a decision record.
- `draft-as-ceo`: draft text that goes out under the CEO's name, in their voice.
- `product-repos`: register product repos and the roadmap board, handle planned repos and local clone paths, and use `gh`.
- `portfolio-brief`: compose the cross-org brief and pending list.

```

```
## Plain words for a non-technical CEO

With `ceo.profile: non-technical` in `org.yaml`, the CoS and the departments talk about outcomes, not tools, in plain words: a commit is "saved", a push "sent", a pull request "a proposed change", a merge "accepted"; a connector is named by its service ("Google Drive"), never by its MCP server. Do not narrate routine tracking (issues, labels, comments, the roadmap board): it is recorded in hq; if a mention helps, say "noted for the team". Name GitHub only when the CEO must act there or asks, with one plain sentence on what it is (for example "GitHub, the site where the team's code and task list live"). Files keep their usual format and terms. The CEO can change the profile by asking: record it with `record-decision` and edit `ceo.profile`.
```

### B. In `CLAUDE.md` (then replace)

B1. Section "## Session start (always)", the second paragraph (it starts "The framework itself runs nothing on a schedule"). Replace the whole paragraph with:

New text:

```
The framework itself runs nothing on a schedule and adds no hooks: its procedures run when the CEO opens a session. Weekly brief, reviews and batched approvals run on demand only, when the CEO asks. To change a scheduled task the CEO set up in their Claude app, see `operating-model.md`, "Rhythms (on demand only)".
```

Old text (for matching; the paragraph ends with "open the task, Edit, change the schedule, save."):

```
The framework itself runs nothing on a schedule and adds no hooks: its procedures run when the CEO opens a session. A scheduled task the CEO set up in their Claude app is theirs: to change it, list the existing tasks and edit that one in place, never a duplicate (a session `/loop` task has no update: delete and recreate it). With no scheduling tool, say so in one sentence and give the app steps: Code tab, "Scheduled" in the sidebar, open the task, Edit, change the schedule, save.
```

B2. Only an hq that has departments. Section "## Departments", the paragraph that starts "Route by agent name:" and ends with "decision cards and handoffs:". Replace it with:

New text:

```
Route by agent name: the Agent column (`name` in `.claude/agents/<agent>.md`, `agent` in `org.yaml`); what the other columns mean is in `operating-model.md`, "Talking to departments":
```

B3. Only an hq that has departments. Section "## Orchestration", the bullet that starts "- Spawning limits:". Replace the whole bullet (it ends with "so a dispatched department keeps to it on its own.") with:

New text:

```
- Spawning limits (what a department may spawn, advisory departments, the `Agent(...)` list): `operating-model.md`, "Spawning limits".
```

B4. Only an hq that has a section "## Product repos and roadmap". In it: (a) the paragraph that starts "`repos:` in `org.yaml` lists": replace it with the paragraph below; (b) replace the bullet that starts "- **The roadmap stays current.**" with the bullet below; (c) delete the bullet that starts "- **Tracking writes are free**". Keep the bullets "Product repos own their technical facts" and "Public repos stay clean" as they are.

New text for (a):

```
`repos:` in `org.yaml` lists the org's product repos (GitHub slug, role, visibility, and the issues home for cross-cutting issues); `tracker:` names the roadmap, a GitHub Project, or `none`. Local clones are per machine, under `repo_paths` in `accounts.local.yaml`. Everyone reads the registry there: no charter, agent file or note copies the list. While `repos` is `[]` and `tracker` is `none`, this section does not apply. To register a repo or a roadmap, handle a repo that does not exist yet (`planned: true`), ask for a clone path or run `gh` on a repo or the tracker, use the `product-repos` skill: it holds the `gh` conventions and the roadmap rules.
```

New text for (b):

```
- **The roadmap stays current.** Every change checks and updates the tracker and its issues, and tracking writes on a repo that is not protected are free (see Approval gates). The rules are in the `product-repos` skill, "Roadmap rules".
```

The "Roadmap rules" section that holds the old texts of (b) and (c) is in the plugin's `product-repos` skill; the hq needs nothing else.

B5. Section "## Documents". Replace the whole body of the section (everything up to the next "##" heading; it starts "Analyses and notes (for example the dated files in" and holds the `yaml` block and five bullets: "Where they go", "Indexes", the superseded bullet, the archived bullet, and the bullet on files with a format of their own) with:

New text:

```
Analyses and notes start with the lifecycle frontmatter (`status`, `as_of`). The frontmatter block, where documents go, the folder indexes, and the rules for superseding and archiving are in `operating-model.md`, "Documents": read it before you write, supersede or archive a document.
```

B6. Only a company hq that has "## Escalation to the holding". Replace the body of the section (it starts "When a decision touches money, personal liability or the portfolio, set `escalate: holding`") with:

New text:

```
A decision that touches money, personal liability or the portfolio is escalated to the holding: set `escalate: holding` on its card. The full rule: `operating-model.md`, "Escalation to the holding"; the steps: the `intake` skill, step 5.
```

B7. Section "## How to talk to the CEO", the bullet that starts "- Follow `ceo.profile` in `org.yaml`.". Replace the whole bullet with:

New text:

```
- Follow `ceo.profile` in `org.yaml`. With `non-technical`, you and the departments talk about outcomes, not tools, in plain words: a commit is "saved", a push "sent", a pull request "a proposed change", a merge "accepted"; a connector is named by its service, never by its MCP server. Do not narrate routine tracking (issues, labels, comments, the roadmap board): it is recorded in hq; if a mention helps, say "noted for the team". Name GitHub only when the CEO must act there or asks. Examples and how the CEO changes the profile: `operating-model.md`, "Plain words for a non-technical CEO".
```

B8. Section "## Skills available". Replace the whole body of the section (the intro sentence, the list of skills, and the paragraph that starts "The `ceo-of-agents` plugin must be installed for this project") with:

New text:

```
Your own procedures are the plugin's skills, invoked when a request calls for one (see "What the CEO says and what you do"). They are hidden from the CEO's `/` menu: the CEO never types them. The full list and what each does: `operating-model.md`, "Skills available"; the plugin install rule: `operating-model.md`, "Plugin requirement".
```

B9. Section "## Rhythms" (it starts "Weekly brief, reviews and batched approvals run on demand only"). Delete the whole section, its heading included: the sentence moved into the paragraph of B1 and the rest is in `operating-model.md`, "Rhythms (on demand only)". If the hq has no such section, skip it.

B10. Section "## What the CEO says and what you do", the table. Replace the right-hand cell of these four rows (the left cell stays):

- the row that starts "| A new idea or request, not yet framed |": right cell becomes `Use the `intake` skill. |`
- the row that starts "| An answer to a card, "decision", or a confirmed direction |": right cell becomes `Use the `record-decision` skill. |`
- the row that starts "| Work that will span several sessions or departments": right cell becomes `Use the `initiatives` skill. |`
- the row that starts "| "Close the org" / "reopen the org" |": right cell becomes `Use the `close-org` skill. |`

(What each skill does is in its own description and in `operating-model.md`, "Skills available", "Closing the org".)

### C. In each department agent file

Only an hq that has departments. Do this after B. For each department agent file `.claude/agents/<agent>.md` (not `reader` or `worker`, and not a department with `from_catalog: own` in `org.yaml`), add the bullet below to its `## Outputs` section, after the first bullet or paragraph, with `{{DEPT_ID}}` replaced by the department id. Skip a file that already has this rule (it mentions `operating-model.md`, "Documents"). If the section holds a plain paragraph instead of bullets, add the text as a new line after it, without the leading dash.

C1. New text:

```
- Dated results start with the lifecycle frontmatter (`status`, `as_of`; `source_commit` when derived from a repo) and get a line in their folder's `README.md` index, newest first. For an initiative, write them in `initiatives/<slug>/` as `YYYY-MM-DD-{{DEPT_ID}}-<slug>.md` and put `initiative: <slug>` in the handoff. Full rules: `operating-model.md`, "Documents".
```

## Check after applying

- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under 24,576 bytes (`ok`).
- `CLAUDE.md` has no section "## Rhythms" and its sections "Documents", "Escalation to the holding" (company hqs only) and "Skills available" are the short pointer texts above.
- `operating-model.md` has the sections "Documents", "Skills available" and "Plain words for a non-technical CEO", and, when the hq has departments, "Spawning limits"; a company hq has "Escalation to the holding".
- Every moved rule is in its new home: `operating-model.md` contains `source_commit: <sha>`, `.ignore` keeps `archive/` out of default searches, `never a duplicate`, `never by its MCP server`, and (departments) `keeps to it on its own`; a company hq's contains `The decision is recorded here, only here.`
- No `{{...}}` placeholder or `<advisory departments>` was left in either file.
- No `<!-- IF` or `<!-- END IF` marker was left in either file.
- (Departments) every department agent file has the "Dated results start with the lifecycle frontmatter" line in `## Outputs`, with its own department id in place of `{{DEPT_ID}}`.
