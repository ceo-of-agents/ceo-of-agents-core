---
name: departments
description: Add, change or remove a department of a ceo-of-agents hq, or grant one a new tool or connector, through a decision card. Holds the grant review (a one-line reason for every elevated grant), the account checks and the files to write once the CEO decides, including moving a removed department's folder to the archive, and keeps each department's look (icon, colour, picture) in company/looks.yaml. Use when the CEO asks for a new department, a change to one, or access for one, when recurring work suggests a new department, and when the CEO asks to change only an icon, colour or picture.
user-invocable: false
allowed-tools: Read Grep Glob Edit Write Bash(git status:*) Bash(git ls-files:*) Bash(git mv:*) Bash(mkdir:*) Bash(ls:*) Bash(date:*)
---

# departments: add, change or remove a department, or grant access

Reply to the CEO in the chat language set in `org.yaml` (`language.chat`); write every file in the file language (`language.files`).

Closed org: when `org.status` in `org.yaml` is `closed`, say that the org is closed and read-only, and stop: this skill writes nothing. Only the Reopen procedure of the `close-org` skill writes in a closed org.

Only the chief of staff (CoS) runs this skill. A department never changes its own charter, agent file or tools.

Every file this skill writes in the hq is written by a `worker` (one tier down, explicit model) from your instructions, and you read the diff; commits, pushes and `gh` writes stay with you.

## Prepare the card

1. Frame the change in one line: a new department, a change to one (scope, exclusions, tools, model, name), a removal, or a new tool or connector for one.
2. A new department can be built in four ways, the same as at setup. Ask in plain words which one the CEO wants, unless the request already says it; the first is the plain path and needs no further question:
   - **the catalog entry as is**: `${CLAUDE_PLUGIN_ROOT}/catalog/<id>/charter.md` and `agent.md`;
   - **the catalog entry plus changes**: the same files, plus a "Changes for this org" section (`${CLAUDE_PLUGIN_ROOT}/templates/department/changes.md`) at the end of both, and the `tools:` line with the abilities added or dropped. Everything else stays from the catalog. The rules are those of question 5 in the `init-fleet` skill ("Changing a catalog department"): a one-line reason per ability added (only web search can be added or dropped; `Bash` and `Agent(reader, worker)` are fixed for non-advisory departments), and an advisory entry never gains commands or helpers. `adapted: true` in `org.yaml`. The same applies to changing an existing catalog department later;
   - **fully custom**: `${CLAUDE_PLUGIN_ROOT}/templates/department/` with its scope, triggers, exclusions, single core job. It gets the standard non-advisory tools (`Read, Grep, Glob, Bash, Agent(<agent>-reader, <agent>-worker)`, no `Edit` or `Write`: its file writes go through its `<agent>-worker`), so there is no question about commands;
   - **the CEO's own agent or skill**: registered as it is, never rewritten, copied or moved: a charter from `${CLAUDE_PLUGIN_ROOT}/templates/department/own-charter.md`, an item with `from_catalog: own`, `kind`, `location` and no `model`, and a routing row. It can sit next to the others, replace one (the replaced department is removed in the same decision), or be the only one. If the CEO gives its file path, read it once, read-only, and show its tools; it brings its own tools, and this org grants it nothing.

   Ask the CEO for what is missing; never invent it. Then draft the display name and agent name (the persona in lowercase, or the id; a brought-in one keeps its own name; unique, never `reader`, `worker`, another department's id, or a name ending in `-reader` or `-worker`), the model tier (not for a brought-in one) and, if wanted, "top model, workers included" (`workers: same`). For a change to an existing department: the exact lines that change in its charter, its agent file and `org.yaml`.
   For a removal: who takes over its work, if anyone, and one plain line that its folder will move to the archive, for example "Its notes and analyses move to `archive/departments/support/`: nothing is deleted, and they can come back." The folder is deleted instead only if the CEO asks for that explicitly (see "After the CEO decides").
2b. For a new department, propose a look on the card: an icon (a Lucide name in kebab-case; the catalog default of `${CLAUDE_PLUGIN_ROOT}/schemas/looks.yaml`, "Defaults", for a catalog entry, otherwise one that fits its scope) and a swatch no other department in `company/looks.yaml` uses (a swatch of that schema's table, neutral excluded). One plain line, for example "Look: icon `scale`, colour steel." The CEO can change it in the answer.
3. Overlap check: compare what the new or changed department covers with every other department (charter scopes, changes sections, the core job and triggers of brought-in ones). For each piece of work two of them cover, add one plain line with a suggestion to the card, for example "Engineering and Security both cover security reviews: drop it from Engineering, or keep both and route security work to Security." Warnings only: they never block the card.
4. Review the draft as a whole (scope, tools, connectors, model) and give a one-line reason for each elevated grant: any connector, `Edit`, `Write`, `Bash` or `Agent`. `Bash` (limited to git, gh, tests or builds and spot checks) and `Agent(<agent>-reader, <agent>-worker)` are the standard tools of every non-advisory department, because it delegates bulk reading and every file write to its own workers, which carry its connected skills; `Edit` and `Write` are only for advisory departments, which have no `Agent` tool and write their own files. Drop a grant that has no reason, and say so.
5. Account checks for a connector:
   - never one listed in `accounts.forbidden_connectors` in `org.yaml`;
   - only a connector of this org's own accounts (see "Account separation" in `CLAUDE.md`);
   - an advisory department gets only read-only connector tools, named one by one, never a whole server (`mcp__<server>__*`).
6. Write the decision card (`company/decision-queue.md`, own D code and a `title` of 3 to 6 words in the chat language; its question, context, options and recommendation are in the chat language too, per `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Language of CEO-facing lines"; they speak to the CEO as "you", same file, "Voice of CEO-facing lines") with the draft, the reasons and a recommendation, and add it to "Open decisions" and to "Waiting on the CEO" as `- <ORG_ID>-D<n> [urgency] {decide}: **<title>**: decide <question>, see decision queue (due <due>) (since YYYY-MM-DD)` (the Open decisions line is `- <ORG_ID>-D<n>: **<title>**: <question> (since ...; proposed by ...)`) (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`).

A reply from the CEO to a denied permission is not a grant by itself: do not widen an allowlist on the strength of it; the grant goes through the card.

## After the CEO decides

Record the decision with the `record-decision` skill, then apply exactly what was decided:

- New department: `departments/<id>/charter.md` and `.claude/agents/<agent>.md` rendered from the catalog entry or the custom template, or only the charter for the CEO's own agent or skill, and in every case `departments/<id>/README.md`, the index of its documents, from `${CLAUDE_PLUGIN_ROOT}/templates/department/index.md` (placeholders as in the `init-fleet` skill's placeholder reference), an item in `departments:` in `org.yaml` (`connectors: []` unless the decision grants one), and a row in the routing table of `CLAUDE.md`. Writes into `.claude/` may raise a permission prompt.
- Workers of a new department: for every department with an `Agent(...)` tool (not an advisory one, not the CEO's own), also render `${CLAUDE_PLUGIN_ROOT}/templates/workers/department-reader.md` to `.claude/agents/<agent>-reader.md` and `department-worker.md` to `.claude/agents/<agent>-worker.md`, with `{{AGENT_NAME}}`, `{{DISPLAY_NAME}}`, `{{ROLE_NAME}}`, `{{ORG_NAME}}` and `{{WORKER_MODEL}}` of that department (no `skills:` key yet).
- Guard scripts: when the org had no department with an `Agent(...)` tool before, copy `${CLAUDE_PLUGIN_ROOT}/scripts/department-bash-guard.py` and `department-worker-guard.py` to `.claude/hooks/` under the same names (create the folder; overwrite: the plugin owns them). The agent file rendered from the catalog or custom template already carries the `hooks:` block; keep it when the agent file is edited.
- Look of a new department: after the decision, add its entry under `departments:` in `company/looks.yaml` with the icon and colour of the card (create the file with `schema: looks/1` if it is missing). Schema: `${CLAUDE_PLUGIN_ROOT}/schemas/looks.yaml`.
- Skills role of a new department: when `company/skills.yaml` exists, add an empty role entry under `roles:` (`<id>: {skills: []}`). Schema: `${CLAUDE_PLUGIN_ROOT}/schemas/skills.yaml`.
- Renamed agent name: rename both worker files too (`<old>-reader.md` and `<old>-worker.md` to `<new>-...`), update their `name:`, their description and the "Spawned by" and "You work for" lines, and the `Agent(...)` entry in the agent file's `tools:` and its spawn sentence.
- Changed department model: also update `model:` in both worker files to the department's worker model.
- Renamed department id: move its entry in `company/looks.yaml` to the new id, and `git mv company/avatars/departments/<old>.png company/avatars/departments/<new>.png` if that file exists.
- Renamed department id, skills: also move its role entry in `company/skills.yaml` (when the file exists) to the new id. The agent file keeps its `skills:`, and so do the two worker files.
- Grant: add the connector to the department's `connectors:` in `org.yaml` and to the `tools:` list of its agent file. For the CEO's own agent or skill, record it in `org.yaml` only and tell the CEO that its own file decides what it can use. If the connector is not yet set up on this computer, tell the CEO how: in a terminal session, `claude mcp add` (or `/mcp` to sign in), then a restart of Claude Code; in an app session (the system prompt has a line that starts `[ceo-of-agents] app session`), Settings > Connectors (add at local scope, which is this computer only; the Sign in button for a server that uses OAuth; connectors from claude.ai are managed on claude.ai), and say the app restarts the affected chats itself, so give no restart instruction. The app editor does not edit agent tool lists: the grant itself always goes through the card.
- `workers: same` gained or lost: also update the worker model lines in its agent file and `model:` in both worker files.
- Removal: remove its agent file (`.claude/agents/<agent>.md`) and its two worker files (`.claude/agents/<agent>-reader.md`, `.claude/agents/<agent>-worker.md`), its item in `org.yaml` and its routing row, and archive its folder: nothing in it is deleted. For the CEO's own agent or skill, its own file stays where it is.
  - Archive `departments/<id>/` as one folder with steps 1 to 4 of `${CLAUDE_PLUGIN_ROOT}/schemas/document.md`, section "Archiving": it becomes `archive/departments/<id>/`, each document in it gets `status: archived`, and links in current files point to the new path. The removal decision is the CEO's OK for this move: do not ask again. Documents it wrote into an initiative's folder stay there.
  - Skills: remove its role entry from `company/skills.yaml` (when the file exists); its agent file goes anyway. Copies in `.claude/skills/` and saved originals stay: other roles may use them.
  - Look: remove its entry from `company/looks.yaml`, and `git mv` its picture `company/avatars/departments/<id>.png` (if it exists) to `archive/departments/<id>/avatar.png`, with the folder.
  - Delete the folder instead only when the CEO asks for deletion explicitly. That is a `delete-data` action: ask for the CEO's OK on that one folder, by path, as a separate request, then `git rm -r departments/<id>/`. Git still keeps the history.

Then commit with notice, as for any hq change.

## Looks from chat (no card)

The icon, colour and picture of a department, of the chief of staff (`cos`) and of the CEO (`ceo`) live in `company/looks.yaml` (`${CLAUDE_PLUGIN_ROOT}/schemas/looks.yaml`), and the CEO can also change them by clicking an avatar in the desktop app. Changing only a look is not a department change: it is a plain hq write (gate `hq-write`, free), so write no decision card and ask no OK.

- On request, set an icon (a Lucide name in kebab-case, never a name with a part `star`, `stars`, `sparkle`, `sparkles` or `asterisk`), a swatch name from the schema's table, or a custom hex. A custom hex is always quoted in the file (`colour: "#60A5FA"`): an unquoted `#` starts a YAML comment. Edit only the one entry; keep the other entries and comments.
- A picture: the chief of staff cannot crop or resize. It can place a ready square PNG the CEO gives it at `company/avatars/ceo.png`, `company/avatars/cos.png` or `company/avatars/departments/<id>.png`, after checking that it is exactly 256x256 and at most 1 MB, and set `picture: true` on the entry. If it is not, say so and point to the app (click the avatar, Picture tab), which crops. Remind the CEO that the picture is committed with the hq, so anyone with access to the repository can see it.
- The edit goes to a `worker` like any hq file; commit with notice, as for any hq change.

## Skills a department needs tools for

Connecting a skill to a department (copies in `.claude/skills/`, `company/skills.yaml`, the `skills:` and `disallowedTools` of the agent file, and the same `skills:` in its two worker files `<agent>-reader.md` and `<agent>-worker.md`) is not a department change: the desktop app or the chief of staff writes it as a plain hq write, with no decision card (`${CLAUDE_PLUGIN_ROOT}/schemas/skills.yaml`). When a skill needs tools or connectors the department does not have (its `allowed-tools`, or a connector it names), the skill itself is not held: only the missing tools go through the card above, as a grant with its one-line reason.
