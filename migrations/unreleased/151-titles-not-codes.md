# Unreleased: titles instead of codes in chat, a summary for every decision, and an org id derived from the name

The chief of staff now talks to the CEO in short titles and plain words and never asks for a code. Every pending item and decision card has a title of 3 to 6 words, every decision record has a one-line summary, an approval in free words is matched to one pending item, and the org id is derived from the org name at setup instead of being asked. Codes and record numbers stay unchanged in files, commits, issues and links. The plugin's `schemas/state.md`, `schemas/decision-card.md`, `schemas/decision-record.md`, `schemas/todo.md` and the skills describe the formats.

Why: codes like `ACME-A12` are exact for the chief of staff but overwhelming for the CEO, and setup asked for an id that only prefixes them. A title is what the CEO reads; the code stays the key in the files.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`, `todo/1` and the decision record format stay as they are. The change is backward compatible: the title on a pending line (`**<title>**: ` right after the kind's colon), the `title` field on a decision card, the `Summary` line on a record and the `Summary` column of the index are all optional for a reader, so an hq that is not migrated, and a line written before this change, stay valid. The hq gets its rules, a new index column and a skeleton line by this note, and this note is retroactive: it also adds a title to every current pending line, todo line and open card, and a summary to every existing decision record, in the same commit. New items get a title and new records a summary when they are written.

Plain summary for the CEO: "From now on I name things by short titles instead of codes, and you can approve in your own words. Each decision also gets a one-line summary. I changed my instructions and added one empty column to the decisions index; I also give every item you have waiting, and every past decision, a short title or summary now, so everything uses the new names from the start. The text of your past decisions does not change."

## Edits

How to apply, for the whole note. Do the `operating-model.md` edits (step A) first, then `CLAUDE.md` (step B), then the decisions index and the queue skeleton (steps C and D), then the titles and summaries for the content that exists (steps E and F), so a rule is never in neither place. Before you change anything, show the CEO a short summary of what will change (the plain summary above, plus the number of pending lines, todo lines, open cards and decision records that will get a title or a summary), then apply everything in the one migration commit. In the hq the placeholders are rendered: `<ORG_ID>` below stands for the hq's org id, and `<chat language>` for its chat language code (`language.chat` in `org.yaml`). Find each place by its `##` heading, not by line number. Compare the hq's text with the "Old text"; if it matches with only small differences (a word, a name, punctuation), treat it as a match and replace it with the "New text", with the hq's org id and language in place of the placeholders. If the CEO has substantially customized a part, keep the custom text and tell the CEO. Skip an edit that names a part the hq does not have. All edits go in one commit. Steps E and F are the only places where existing content is touched, and only to add a title or a summary: nothing else in a line, card or record changes.

### A. In `operating-model.md`

A1. In "## Rhythms (on demand only)", the row that starts `| Batched approvals |`:

Old text:

```
| Batched approvals | Several OKs in one pass | Departments prepare, the CoS lists the codes in "Waiting on the CEO", the CEO approves by code. |
```

New text:

```
| Batched approvals | Several OKs in one pass | Departments prepare, the CoS lists the items by title in "Waiting on the CEO", the CEO approves in free words. |
```

A2. In "## How decisions flow", item 1:

Old text:

```
1. A question needing the CEO becomes a **decision card** in `company/decision-queue.md` with its own code `<ORG_ID>-D<n>`: context, options, recommendation, and exactly one of `proposed_by: <dept-id|cos>` or `needs analysis by: <dept-id>`.
```

New text:

```
1. A question needing the CEO becomes a **decision card** in `company/decision-queue.md` with its own code `<ORG_ID>-D<n>` and a short `title`: context, options, recommendation, and exactly one of `proposed_by: <dept-id|cos>` or `needs analysis by: <dept-id>`.
```

A3. In "## How decisions flow", item 3:

Old text:

```
3. The CEO answers (in chat, by code).
```

New text:

```
3. The CEO answers in chat, in free words (the CoS matches them to the card and the option).
```

A4. In "## How approvals work", the paragraph (replace only its last sentence if the rest was edited; the last sentence is `The CEO approves by code, for example <ORG_ID>-A2.`):

Old text:

```
Gates live in `org.yaml` and are summarized in `CLAUDE.md`. Three tiers: free (do it, mention it; with a non-technical CEO, routine tracking goes unmentioned), notice (one line before acting), ok (the CEO's explicit OK). The CoS does not ask for OKs the table does not require, batches asks into the pending list, and runs exactly the approved action. The CEO approves by code, for example `<ORG_ID>-A2`.
```

New text:

```
Gates live in `org.yaml` and are summarized in `CLAUDE.md`. Three tiers: free (do it, mention it; with a non-technical CEO, routine tracking goes unmentioned), notice (one line before acting), ok (the CEO's explicit OK). The CoS does not ask for OKs the table does not require, batches asks into the pending list, and runs exactly the approved action. The CEO approves in free words; the CoS matches them to one item, names it by title ("Approving: Merge the login fix") and then acts. An explicit code also works.
```

A5. In "## The pending list and codes", the first paragraph:

Old text:

```
"Waiting on the CEO" in `company/state.md` is the one list. Actions are `<ORG_ID>-A<n>`, decisions are `<ORG_ID>-D<n>`. Numbers grow monotonically and are never reused. Each line also says what it needs from the CEO: `{ok}` (approve, then the CoS does it), `{do}` (the CEO does it) or `{decide}` (a decision card).
```

New text:

```
"Waiting on the CEO" in `company/state.md` is the one list. Actions are `<ORG_ID>-A<n>`, decisions are `<ORG_ID>-D<n>`. Numbers grow monotonically and are never reused. Codes are internal keys; you talk to the CoS by title. Every item has a title of 3 to 6 words in your chat language, in bold after the kind (`**Merge the login fix**: ...`). Each line also says what it needs from the CEO: `{ok}` (approve, then the CoS does it), `{do}` (the CEO does it) or `{decide}` (a decision card).
```

A6. In "## The pending list and codes", the paragraph that starts `An item can have child items`:

Old text:

```
An item can have child items, indented under it one level deep: the asks it is made of, or the follow-ups a decision opens. Each child keeps its own code and you answer it by that code; approving a parent never approves its children. A parent stays until its children are done; when its own part is answered first, it shows `{wait}`. Your todo list can nest tasks the same way.
```

New text:

```
An item can have child items, indented under it one level deep: the asks it is made of, or the follow-ups a decision opens. Each child keeps its own code and title and you answer it on its own; approving a parent never approves its children. A parent stays until its children are done; when its own part is answered first, it shows `{wait}`. Your todo list can nest tasks the same way.
```

A7. In "## The pending list and codes", the paragraph that starts `Tasks you own yourself`:

Old text:

```
Tasks you own yourself (reply to someone, follow up on a review) can go on an optional todo list, `company/todo.md`, as `<ORG_ID>-T<n>` items. Ask the CoS to track one and it creates the file; say "`<ORG_ID>-T3` done" when you finish. They stay out of the pending list, so `company/state.md` holds only what the org needs from you.
```

New text:

```
Tasks you own yourself (reply to someone, follow up on a review) can go on an optional todo list, `company/todo.md`, as `<ORG_ID>-T<n>` items. Ask the CoS to track one and it creates the file; say that it is done when you finish. They stay out of the pending list, so `company/state.md` holds only what the org needs from you.
```

A8. In "## How to start", the first paragraph:

Old text:

```
Open a Claude Code session in the hq folder and say what you need in plain language. The CoS opens with a short status and the pending list. If technical words get in the way, ask the CoS for plain words: it records your profile in `ceo.profile` in `org.yaml`. For example: describe an idea, say "decide X", "brief" or "approve <ORG_ID>-A1".
```

New text:

```
Open a Claude Code session in the hq folder and say what you need in plain language. The CoS opens with a short status and the pending list. If technical words get in the way, ask the CoS for plain words: it records your profile in `ceo.profile` in `org.yaml`. For example: describe an idea, say "decide X", "brief" or "approve the login fix".
```

A9. Before "## What lives where", add this section word for word:

```
## Titles and links in chat

The CoS names every pending item, decision card and decision record by a short title, never by its code or record number alone, and never asks you to type a code. Codes and record numbers stay unchanged in files, commits, issues and links.

- **Titles.** An item's title is 3 to 6 words in your chat language, plain words, at most 60 characters (`schemas/state.md`, "Titles" in the plugin). A decision card has the same title in its `title` field. A decision record has a one-line `Summary` (at most 80 characters) that says what was decided, next to its number; the index `decisions/README.md` has a Summary column. A summary is written when the record is created; the migration to this version added one to every older record, and an older record that still lacks one gets it before it is cited. Adding a missing Summary is the one change allowed to a record, besides its status line.
- **App session.** The desktop app starts a session with a line in the system prompt that starts `[ceo-of-agents] app session`, and sets `CEO_OF_AGENTS_APP=1` for scripts and hooks. When that line is present, the CoS and the departments write an item as a link with the custom scheme, `[Merge the login fix](coa:item/<ORG_ID>-A2)`, and a decision as `[Flat price for the beta](coa:decision/0002)` (the record number, four digits as in the file name). The code or number is never visible text.
- **Terminal session.** Without that line, the title is followed by the code: `Merge the login fix (<ORG_ID>-A2)`; a decision is `flat price for the beta (decision 0002)`.
- **Free-words approvals.** The CoS matches your words to one pending item by title, content or code. It asks only when two or more items match, and names the candidates by title. Before acting it says "Approving: <title>" in one line. An explicit code still works. A reply "yes" to a list is not an approval of every item: the CoS confirms which ones it understood.
```

### B. In `CLAUDE.md`

B1. In "## Session start (always)", the paragraph that starts `At the start of every session` (change only the words `the codes of the pending list` to `the titles of the pending list`):

Old text:

```
At the start of every session, use the `session-start` skill: it syncs the hq, reads the boot files, checks the plugin version and the size of the boot files, runs the checks that apply to this org, processes the inbox and gives the status. If the skill is not available, the plugin is not loaded: do a short version instead: `git pull` when `git remote` is not empty, read `org.yaml`, `company/state.md` and the list of `inbox/`, reply in <chat language> with a 3-5 line status and the codes of the pending list, and say that the full routine was skipped because the plugin is not installed for this folder. Give the fix in the status: run `claude plugin install ceo-of-agents@ceo-of-agents --scope project` in this folder, then restart Claude Code (on the web, plugins do not load: suggest a local session).
```

New text:

```
At the start of every session, use the `session-start` skill: it syncs the hq, reads the boot files, checks the plugin version and the size of the boot files, runs the checks that apply to this org, processes the inbox and gives the status. If the skill is not available, the plugin is not loaded: do a short version instead: `git pull` when `git remote` is not empty, read `org.yaml`, `company/state.md` and the list of `inbox/`, reply in <chat language> with a 3-5 line status and the titles of the pending list, and say that the full routine was skipped because the plugin is not installed for this folder. Give the fix in the status: run `claude plugin install ceo-of-agents@ceo-of-agents --scope project` in this folder, then restart Claude Code (on the web, plugins do not load: suggest a local session).
```

B2. In "## What the CEO says and what you do", the table row that starts `| "Approve`:

Old text:

```
| "Approve `<ORG_ID>-A1, <ORG_ID>-D2`" (codes) | Run exactly the approved actions and nothing broader. Remove the items from the pending list. Report what was done. |
```

New text:

```
| An approval in free words ("yes, merge it"), or an explicit code | Match the words to one pending item (by title, content or code); ask only when two or more match, naming them by title. Say "Approving: <title>" in one line, then run exactly that and nothing broader. Remove the item from the pending list. Report what was done. |
```

B3. In "## The CEO pending list", the first bullet (it starts `- Codes are namespaced`):

Old text:

```
- Codes are namespaced and never reused: `<ORG_ID>-A<n>` for an action the CEO must take (exact where, what, link) and `<ORG_ID>-D<n>` for a decision. Numbers only grow. The next numbers are `next_action` and `next_decision` in the `state.md` frontmatter; increment them every time you issue a code.
```

New text:

```
- Codes are internal keys, namespaced and never reused: `<ORG_ID>-A<n>` for an action the CEO must take (exact where, what, link) and `<ORG_ID>-D<n>` for a decision. Numbers only grow. The next numbers are `next_action` and `next_decision` in the `state.md` frontmatter; increment them every time you issue a code.
```

B4. In "## The CEO pending list", the bullet that starts `- Every decision card`:

Old text:

```
- Every decision card in `company/decision-queue.md` has its own D code, and the pending list points to it.
```

New text:

```
- Every decision card in `company/decision-queue.md` has its own D code and a `title`, and the pending list points to it.
```

B5. In "## The CEO pending list", the bullet that starts `- Every new ask goes on the list first.`:

Old text:

```
- Every new ask goes on the list first. In chat, cite only the codes. Remove items as soon as they are done.
```

New text:

```
- Every new ask goes on the list first. In chat, name items by title (see "How to talk to the CEO"). Remove items as soon as they are done.
```

B6. In "## The CEO pending list", the bullet that starts `- Every line carries its kind`:

Old text:

```
- Every line carries its kind after the urgency: `{ok}` when the CEO approves and you then carry it out, `{do}` when only the CEO can do it, `{decide}` for a D item. Example: `- <ORG_ID>-A2 [normal] {ok}: <action> (since YYYY-MM-DD)`.
```

New text:

```
- Every line carries its kind after the urgency: `{ok}` when the CEO approves and you then carry it out, `{do}` when only the CEO can do it, `{decide}` for a D item. Example: `- <ORG_ID>-A2 [normal] {ok}: **<title>**: <action> (since YYYY-MM-DD)`.
```

B7. In "## The CEO pending list", the bullet that starts `- The CEO approves by code`:

Old text:

```
- The CEO approves by code ("approve `<ORG_ID>-A2`", "`<ORG_ID>-D3`: option b"). You then execute exactly that, record decisions with `record-decision`, and clear the items.
```

New text:

```
- The CEO approves in free words; an explicit code also works, but never ask the CEO to type one. You then execute exactly that (routing table), record decisions with `record-decision`, and clear the items.
```

B8. In "## The CEO pending list", the bullet that starts `- Tasks the CEO owns personally`:

Old text:

```
- Tasks the CEO owns personally (reply to someone, chase an answer) are not on this list: they are `<ORG_ID>-T<n>` items in the optional `company/todo.md` (format in the plugin's `schemas/todo.md`). Create it the first time the CEO asks you to track one; on "`<ORG_ID>-T3` done", move the line to Done.
```

New text:

```
- Tasks the CEO owns personally (reply to someone, chase an answer) are not on this list: they are `<ORG_ID>-T<n>` items in the optional `company/todo.md` (format in the plugin's `schemas/todo.md`). Create it the first time the CEO asks you to track one; when the CEO says it is done, move the line to Done.
```

B9. In "## How to talk to the CEO", the bullet that starts `- Cite codes`:

Old text:

```
- Cite codes (`<ORG_ID>-D3`), not long descriptions, for items already on the pending list.
```

New text:

```
- Name items by title, never by code or record number alone, and never ask the CEO to type a code. App session (the system prompt has a line starting `[ceo-of-agents] app session`): a link `[Merge the login fix](coa:item/<ORG_ID>-A2)`, a decision `[Flat price for the beta](coa:decision/0002)`; the code or number is not visible text. Terminal session (no such line): `Merge the login fix (<ORG_ID>-A2)`, `flat price for the beta (decision 0002)`. Codes stay unchanged in files, commits, issues and links. Details: `operating-model.md`, "Titles and links in chat".
```

B10. In "## hq ownership", the bullet that starts `- Decision records are immutable`:

Old text:

```
- Decision records are immutable: to change a decision, write a new record and update only the status line of the old one.
```

New text:

```
- Decision records are immutable: to change a decision, write a new record and update only the status line of the old one. The one other allowed change is adding a missing `Summary` line to a record that has none; the decision text itself never changes.
```

### C. In `decisions/README.md`

C1. In the index table, replace the header and separator lines `| # | Decision | Date | Status |` and `|---|---|---|---|` with `| # | Decision | Date | Status | Summary |` and `|---|---|---|---|---|`, and add an empty last cell to every row (`| [0001](0001-setup.md) | Initial setup of Acme | 2026-01-15 | accepted |` becomes `| [0001](0001-setup.md) | Initial setup of Acme | 2026-01-15 | accepted | |`). Leave the cells empty for now: step F fills them.

C2. In the line above the table, after the words "(`superseded by NNNN` or `amended by NNNN`)." add: "The one other allowed change is adding a missing `Summary` line (and its cell here) to a record that has none." If that line was edited, add the sentence at its end.

### D. In `company/decision-queue.md`

D1. In the card skeleton comment, add the line `- title: <3 to 6 words, plain, in the chat language>` right after the `## <ORG_ID>-D<n>: <question>` line. Step E gives the open cards that exist their `title`.

### E. Titles for the items that exist

For each file, find the part by its heading, not by line number. Titles follow the rules in the plugin's `schemas/state.md`, "Titles": 3 to 6 words in `<chat language>`, plain words, at most 60 characters, no code, no record number, no `*`, no `:`. Write each from the item's own text, never invent facts. Two items may share words.

E1. `company/state.md`, section "Waiting on the CEO": add a title to every current line, children included. It goes right after the kind's colon, in bold, followed by a colon and a space: `- <ORG_ID>-A2 [high] {ok}: merge the login fix (since 2026-01-14)` becomes `- <ORG_ID>-A2 [high] {ok}: **Merge the login fix**: merge the login fix (since 2026-01-14)`. A line that already has `**<title>**: ` there keeps it. An item on a decision's "Open decisions" line (if the hq has that section) gets the same title as its card, right after `<ORG_ID>-D<n>: `. Every line stays at most 300 characters after the title is added (budget: the plugin's `schemas/boot-set.md`). If the title would push a line over, rewrite the line shorter, keeping its code, urgency, kind, `since` date and links, and move the detail that you cut to a linked note or to `company/log.md` word for word. Do not change the `next_action` and `next_decision` counters.

E2. `company/todo.md`, only if the file exists: add a title in the same form right after the code and urgency of every open line (not the ones under Done), children included. The category tag and `Status:` stay where they are.

E3. `company/decision-queue.md`: add `- title: <title>` as the first field line, right under the `## <ORG_ID>-D<n>: <question>` heading, of every open card (`status: open`). The title equals the one you put on the card's D line in `company/state.md` (E1); if that line has none because the card is not listed there, write a new one. Do not touch the skeleton comment (step D) or cards that already have a `title`.

If a heading or a line was edited by the CEO, look for its nearest equivalent (the section that plays the same role, the line with the same code). If there is none, or the line does not follow the pending-line format, skip it and report it to the CEO in the summary of the update.

### F. Summaries for the decision records that exist

F1. For every record `decisions/NNNN-<slug>.md` (including `0001`), add a line `- Summary: <text>` right after its `- Date:` line. The text is one plain line in `<chat language>`, at most 80 characters, saying what was decided, written from the record's own Decision section and title (not copied from a code). A record that already has a `Summary` line keeps it. Do not change anything else in the record: this is the allowed exception to the immutability of records, and the decision text, the `Status` line and the links stay as they are.

F2. `decisions/README.md`: put the same text in the Summary cell of every row (step C added the empty cells). A row whose record has no file stays empty and is reported.

If a record's header was edited and has no `- Date:` line, put the `Summary` line right under the `# NNNN. <Title>` heading. If a record cannot be read or matched, skip it and report it to the CEO.

## Check after applying

- `CLAUDE.md` no longer contains `cite only the codes`, `Cite codes`, `The CEO approves by code` or the routing row `"Approve` with `(codes)`; it contains `Name items by title` and `Approving: <title>`, and the "Decision records are immutable" bullet names the missing `Summary` line as the one other allowed change.
- `operating-model.md` has the section "Titles and links in chat" and no longer says "the CEO approves by code" or "(in chat, by code)".
- `decisions/README.md` has the header `| # | Decision | Date | Status | Summary |`, and every row has five cells.
- Every line of "Waiting on the CEO" in `company/state.md`, children included, has a `**<title>**: ` right after its kind's colon, and every open line of `company/todo.md` (if the file exists) has one after its code and urgency.
- Every open card in `company/decision-queue.md` has a `- title:` field, equal to the title on its line in `company/state.md`.
- Every record in `decisions/` has a `- Summary:` line of at most 80 characters, and every row of `decisions/README.md` has the same text in its Summary cell.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under its budget and every line of `company/state.md` is at most 300 characters after the titles.
- Nothing but the titles, the `title` fields, the `Summary` lines and cells, and the lines shortened to fit the budget (with the cut detail kept in a note or `company/log.md`) was changed in existing content.
- Anything skipped because it could not be matched was reported to the CEO.
