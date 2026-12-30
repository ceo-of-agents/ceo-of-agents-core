---
name: record-decision
description: Record a decision the CEO took, either by answering a decision card in free words or by code, or by deciding in chat. Creates the immutable decision record, updates the index, the queue and the pending list, handles supersession, creates or updates issues and tracker fields in registered product repos, dispatches follow-ups, and commits with notice. Use when the CEO answers a card, says "decision", or confirms a direction.
user-invocable: false
argument-hint: "[card code or title, optional]"
allowed-tools: Read Grep Glob Edit Write Bash(git remote) Bash(git remote -v) Bash(git pull) Bash(git pull --ff-only) Bash(git status:*) Bash(git add:*) Bash(git commit:*) Bash(ls:*) Bash(wc:*) Bash(date:*) Bash(gh issue list:*) Bash(gh project view:*) Bash(gh project field-list:*) Bash(gh project item-list:*)
---

# record-decision

Reply to the CEO in the chat language set in `org.yaml` (`language.chat`); write every file in the file language (`language.files`).

Closed org: when `org.status` in `org.yaml` is `closed`, say that the org is closed and read-only, and stop: this skill writes nothing. Only the Reopen procedure of the `close-org` skill writes in a closed org.

Only the chief of staff (CoS) runs this skill. Record format: `${CLAUDE_PLUGIN_ROOT}/schemas/decision-record.md`; card format: `${CLAUDE_PLUGIN_ROOT}/schemas/decision-card.md`; state format: `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`.

Every file this skill writes in the hq is written by a `worker` (one tier down, explicit model) from your instructions, and you read the diff; commits, pushes and `gh` writes stay with you.

## Hard rule

Never record a decision the CEO did not take. An answer must come from the CEO in this conversation. A recommendation, a draft, or silence is not a decision. If the CEO's words are ambiguous or only partly answer the card, ask one clarifying question before writing anything. If the CEO only says "ok" to a long list, confirm which items (by title) and options you understood.

## Steps

1. Sync. Run `git remote`. If it prints nothing, skip pull and push and say once: "No remote: pull and push skipped". Otherwise run `git pull`; if it fails, say so in one line and continue with the local copy. Skip this step if the session already synced hq.

2. Identify the decision. Read `org.yaml`, `company/state.md`, `company/decision-queue.md` and `decisions/README.md`. Match the CEO's answer to a card by its words (title, question or content) or by code (`<ORG_ID>-D<n>`), and to an option; ask only when two or more cards match, naming them by title. Name the card by its title in one line before you write ("Recording: <title>"), or, for a chat decision with no card, state it in one line and confirm it. Answers to several cards in one message become one record per card.

3. Check for existing and conflicting records: Grep `decisions/` for the topic. If the new decision replaces or changes an earlier one, plan the supersession (step 7). If a card is only partly answered, keep it in the queue with the answered part noted and record only what was decided.

4. Next number: highest `NNNN` in `decisions/` plus 1, four digits, never reused. Filename `decisions/NNNN-<kebab-slug>.md`. Create it:
   ```
   # NNNN. <Title>
   - Date: YYYY-MM-DD
   - Summary: <one plain line in the chat language: what was decided, at most 80 characters>
   - Status: accepted
   - Card: <ORG_ID>-D<n>          (or: none)
   - Decided by: <ceo role id from org.yaml>
   - Stream: <slug>                (or: none)
   ## Context
   ## Options
   ## Decision
   ## Consequences
   ## Links
   ```
   The record itself is in the file language, even when the card was in the chat language: translate Context and Options when you copy them, and rewrite them in the third person ("you asked" becomes "the CEO asked"; `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Voice of CEO-facing lines"). The pending lines and cards you write in later steps, and the Summary, are in the chat language and speak to the CEO as "you" (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Language of CEO-facing lines" and "Voice of CEO-facing lines").
   Context and Options come from the card (the card's `proposed_by: <dept-id|cos>` or `needs analysis by: <dept-id>` line is not copied; name the proposer in Context if relevant; keep them short; quote the CEO only where it captures intent). Decision names the chosen option first, then the specifics. Consequences list what changes and any accepted risk. Links point to the card code, related records, issues or files. Date is today (`date +%F`). The Summary is written now, with the record; it is how you name the decision to the CEO from now on (never by its number alone).

5. Update `decisions/README.md`: add a row `| [NNNN](NNNN-<slug>.md) | <Title> | YYYY-MM-DD | accepted | <Summary> |` to the `| # | Decision | Date | Status | Summary |` index. If the index has only four columns, add the `Summary` header and an empty cell to every row first (the migration does this; do it here if it is not done yet).

6. Update the queue and the lists:
   - Remove the answered card from `company/decision-queue.md`. If the queue becomes empty, write `_No open decisions._`.
   - Remove the `<ORG_ID>-D<n>` item from "Waiting on the CEO" in `company/state.md`, and its line from "Open decisions". If the D item has open children, keep its line as their parent instead: set its kind to `{wait}` and rewrite its text to `**<title>**: decided (decision NNNN); follow-ups below`; it goes with its last child. If the D item is itself a child and was the last child of a `{wait}` parent, remove that parent too, after carrying out an action the CEO approved on it (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Parent and child items").
   - If the decision changes facts (products, numbers with source and date, risks), update those sections. A consciously accepted risk goes in Risks with a link to the record.
   - Route the decision (`streams` skill): with a stream, the same worker brief adds its `decision` event with `streams.py note`.
   - If the decision sets or changes what the org focuses on now, update "Current focus" in `company/strategy.md` (if present) and cite the record (`see decision NNNN`). A change to `company/vision.md` needs a decision that says so explicitly.
   - If the decision changes `gates:` or `accounts.forbidden_connectors` in `org.yaml`, write the permission rules in `.claude/settings.json` again (`${CLAUDE_PLUGIN_ROOT}/gates/permissions.md`, section "Write the rules") in the same commit (when the decision changes the tier of `push-non-deploy-branch`, also the clone-push rules in `.claude/settings.local.json`, same section); a connector removed from the forbidden list also loses its rule in `permissions.deny`.
   - Set `last_updated` to today. Do not change `next_action` or `next_decision`; codes are never reused.

7. Supersession and amendment: records are immutable. Never edit the body of an old record (the one exception: add a missing `Summary` line, with its index cell, to an old record you need to cite and that has none). If the new record supersedes or amends an earlier one, change only the old record's status line to `Status: superseded by NNNN` or `Status: amended by NNNN`, and update that row's Status in the index. Mention the old record in the new record's Links.

8. Follow-ups (they take the decision's stream): for each consequence that needs work, either
   - add an A item to "Waiting on the CEO" when it needs the CEO (`- <ORG_ID>-A<n> [urgency] {kind}: **<title>**: <exact action> (due <due>) (since YYYY-MM-DD)`, increment `next_action`; when the owner is known (the department you route it to, or `cos`), end the line with `(due <due>) (since YYYY-MM-DD; by <owner>)`; omit it when unknown (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Owner marker"); kind `{do}` when only the CEO can do it, `{ok}` for an OK after which you or a department carry it out; see `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`; the due date is the one the decision sets, else your estimate, (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Due marker")). When the decision opens two or more follow-up items, put them under the D line as children and keep the D line as their `{wait}` parent; a single follow-up stays a top-level line. A D line inside a stream's group goes back to top level first; run the command a groups `warning:` names.
   - or dispatch a department, by its agent name (`agent` in `org.yaml`, or its id when `agent` is missing), with a self-contained brief (goal, files, constraints, definition of done, what to return; end it with: "If you spawn sub-agents, do not set a more capable model than your own"), or leave a note for it. Respect the gate table: a dispatch to a department that will push is "notice" (one line before); anything at the "ok" tier needs the CEO's explicit OK and goes in the pending list first.
   - Held work: a follow-up or an issue of step 9 that you do not route in this turn (cost, priority, capacity) gets `- <ORG_ID>-A<n> [urgency] {ok}: **<title>**: start <issue or task>, <who would do it> (due <due>) (since YYYY-MM-DD)` in "Waiting on the CEO", in the same turn; increment `next_action`. When the owner is known (the department you route it to, or `cos`), end the line with `(due <due>) (since YYYY-MM-DD; by <owner>)`; omit it when unknown (`${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Owner marker"). The CEO's OK starts it.
   - If the decision touches a rule that needs a later check (gates, brand, policy), say which item will carry it.

9. Issues and tracker. Skip this step entirely when `repos` in `org.yaml` is `[]` or absent (an `org/2` file); skip only the Project part when `tracker` is `none` or absent. These writes are free: do them, then report them. Write every GitHub write with one `-R <slug>` right after the subcommand and its text inline in single quotes (a `'` inside is written `'\''`), never with `--body-file` or `-F`: Claude Code asks before each GitHub write, and its prompt then shows the repo and the whole text. That prompt is not a gate's OK and needs no A item. Exception: on a repo with `protected: true` in `repos:` (or matched by a protected owner pattern `owner/*`, or not registered at all) every write needs the CEO's explicit OK first: ask one narrow question naming the repo and the writes, or add one A item of kind `{ok}` for them, and list the intended changes in the record's Links and in the report. The hq is never protected.
   - For each consequence that is work in a registered repo, find its issue (`gh issue list -R <slug> --search "<words>"`) or create one (`gh issue create -R <slug> --title '<title>' --body '<body>'`) in that repo, or in the issues home (`issues_home: true`) when the work spans repos. The body holds acceptance criteria. Link the decision: in a private repo (or an issues home that is the hq) write `<ORG_ID>-D<n>` and record `NNNN`; in a repo with `visibility: public` write no internal names, codes or hq content.
   - Update issues the decision changes (`gh issue edit -R <slug> <number> ...`, `gh issue comment -R <slug> <number> --body '<text>'`) and close the ones it makes obsolete, with a one-line comment saying why (`gh issue close -R <slug> <number> --comment '<why>'`).
   - Add each new issue to the tracker and set `tracker.status_field` to match the decision (`gh project item-list` to find an existing item; `gh project item-add`, `gh project view`, `gh project field-list` and `gh project item-edit` to add and set, as in the `intake` skill's issue route).
   - Put every issue URL in the new record's Links before the commit (the record is immutable once committed).
   - If `gh` fails (not installed, not signed in, no `project` scope), say so, add an A item of kind `{do}` with the exact command for the CEO (for example `gh auth refresh -s project`) unless one is already open, list the intended issue changes in the report, and commit the rest.

10. Check, then commit. The lines this run changed in `company/state.md` are rewritten to the current fact, never appended to, with the history that matters in the log; measure them with the check at write time (`${CLAUDE_PLUGIN_ROOT}/schemas/boot-set.md`, "Check at write time"; Grep and `wc -c`, not the script) before the commit, and run the stream check if it touched one. Commit in the same turn as the CEO's answer and the issue writes of step 9, before you reply: never wait for the end of the session or for the CEO's next answers. The gate for `hq-commit` is "notice": write one line to the CEO (what, where; for example "Committing to hq main: a new decision record, queue and state updated."), then commit with a message like `docs: record decision NNNN <slug>` and the attribution lines required by the session. Do not wait for an OK. The commit and the push are one `hq-commit` covered by that line: then push with `git push origin HEAD`, and skip the push when `git remote` is empty.

11. Report in chat language, briefly: record created (named by its Summary, as the chat rules say), what moved in the queue and pending list, issues created, updated or closed and the status set (with links), follow-ups by title, and anything superseded.

## Notes

- Same turn: a decision taken in chat is recorded and committed in the turn the CEO takes it, together with its issue writes. Several answers in one message may share one commit; answers given in different turns get one commit each. Batching stays allowed for routing follow-ups, never for recording.
- Company with an `[escalate: holding]` card: the answer is recorded here only. Never write to the holding repo.
- If the CEO asks to undo an earlier decision, that is a new decision: record it as a new record that supersedes the old one.
