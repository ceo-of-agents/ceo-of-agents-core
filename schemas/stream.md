# Schema: streams (`stream/1`)

A stream is a subject that goes on for weeks and answers one question. It tells the CEO where they stand and groups pending items. The CEO sees its `title` and `line`; `question` is internal: it stays on the page and in the index for routing. A topic (`schemas/threads.md`) is a stretch of the chat; a stream is the subject. An action or a deliverable is a pending item, not a stream.

Load this file to open, close, merge or split, not to note an event.

The chief of staff (CoS) owns streams (`streams` skill) and writes them with `scripts/streams.py`, which refuses anything invalid and never commits. Opening, closing and asking happen in chat; a front end, if it writes at all, writes only as in "What a front end may write". Departments only name a stream in their handoff. Nothing under `streams/` is read at session start. An hq without `streams/` is valid.

```
streams/README.md        the one index
streams/<slug>/stream.md  where the CEO stands (the page)
streams/<slug>/events.md  what happened, one line per event (the diary)
streams/<slug>/state.md   the fuller picture, rebuilt from the diary (optional)
```

`<slug>` matches `^[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?$`, as a topic slug, and is never `none`. Aim for `SLUG_AIM` characters at most. It is never renamed or reused. A document with no department goes in the stream's folder as `YYYY-MM-DD-<slug>.md` (others: `schemas/document.md`).

## Limits

Starting values, all here.

| Name | Value | Limits |
|---|---|---|
| `TITLE_WORDS` | 4 | title words |
| `TITLE_MAX` | 60 | title characters |
| `QUESTION_MAX` | 120 | question characters |
| `LINE_MAX` | 160 | line characters |
| `ABOUT_MAX` | 160 | about characters |
| `DONE_WHEN_MAX` | 160 | done_when characters |
| `KEYWORDS_MAX` | 8 | keywords |
| `KEYWORD_MAX` | 40 | keyword characters |
| `EVENT_TEXT_MAX` | 200 | event text characters |
| `EVENT_LINE_MAX` | 300 | event line characters |
| `SLUG_MAX` | 60 | slug characters |
| `SLUG_AIM` | 30 | slug aim |
| `OPEN_FACTS` | 5 | facts to open |
| `OPEN_DAYS` | 2 | different days they fall on |
| `SOFT_OPEN` | 12 | open streams before one must merge or close |
| `PROPOSAL_DAYS` | 7 | days between proposal groups |
| `SHOWN_FIRST` | 30 | proposals shown first |
| `WORD_MIN` | 4 | letters of a word that is compared |
| `FIND_MAX` | 3 | matches `find` prints |
| `OUT_BASE` | 1000 | answer tokens of the one-off list, fixed part |
| `OUT_PER_FACT` | 40 | answer tokens added per fact |
| `UNFILED_DAYS` | 30 | age of an unfiled fact in a group |
| `UNFILED_MAX` | 60 | unfiled facts in a group |
| `INDEX_MAX` | 4096 | index bytes (warning) |
| `SKILL_MAX` | 5120 | streams skill bytes |
| `LIST_MAX` | 61440 | bytes of `group` and of one part of `list`, without the found list |
| `FIT_EVERY` | 10 | events between fit checks |
| `FIT_LAST` | 10 | events in a fit check |
| `CATCH_UP` | 15 | events read to catch up |
| `FIT_MISFITS` | 4 | misfits in a fit check that call for a split |
| `STATE_FILE_MAX` | 4096 | bytes of a `state.md` |
| `STATE_LINE_MAX` | 300 | characters of one of its lines |
| `STATE_SUMMARY` | 5 | lines of its Summary |
| `STATE_STANDS` | 3 | lines of its Where it stands |
| `STATE_MARKED` | 10 | items under its Marked items |
| `STATE_BEHIND` | 5 | new events after which the check asks for a rebuild |

## `stream.md`

```markdown
---
schema: stream/1
title: Beta launch
status: open
question: Is the beta ready for its first users?
about: "The first public beta: price, store listing and testers; not the paid version."
done_when: The first users are in.
line: Not yet; you chose a flat price and the store listing is next.
line_as_of: 2026-03-04
keywords: [beta, price, store listing]
opened: 2026-02-16
updated: 2026-03-04
---

# Beta launch
```

| Field | Rule |
|---|---|
| `schema` | Exactly `stream/1` |
| `title` | What the CEO sees: a noun, such as `Scheduled tasks`, 1 to `TITLE_WORDS` words, `TITLE_MAX` characters. Not an action, never a question: no ending `?`, `？` or `؟` |
| `status` | `open` or `closed` |
| `question` | Required, `QUESTION_MAX`, internal: the ONE question the stream answers, for routing. One subject, not two joined by "and". The CoS shows it only when it proposes to open, split or correct a stream |
| `about` | Required, `ABOUT_MAX`, chat language: what belongs and, when useful, what does not |
| `done_when` | Optional, `DONE_WHEN_MAX`: what would close it |
| `line` | `LINE_MAX`: today's answer to `question`; a next step only when a fact says it. Second person, no codes, no pending counts. Rewritten, never appended to |
| `line_as_of` | When the line was last checked; never older than the newest event |
| `keywords` | 1 to `KEYWORDS_MAX`, each `KEYWORD_MAX`, no commas |
| `opened`, `updated` | Events may be older than `opened`; `updated` follows every change |
| `closed` | Exactly when `status: closed`; from `opened` to `updated` |
| `merged_into` | Only when closed: the slug it was merged into |
| `split_from` | Optional: the slug it was split from |

Text fields are one line; dates are `YYYY-MM-DD`; limits are maximums. `title`, `question`, `about` and `keywords` never contain `|`. `question` and `about` change only with the CEO's OK. `merged_into` and `split_from` name another existing stream; `merged_into` never loops. Quote a value that contains `: ` or starts with a special character.

The body is the H1 with the title, then an optional `## Links`, then an optional `## Refused`, then an optional `## To tag`. `## Refused` holds:

```
- YYYY-MM-DD merge with <slug>: <words>
- YYYY-MM-DD split: <words>
- YYYY-MM-DD reopen: <words>
```

`## To tag`, when present, is the last section:

```
## To tag

- topic:<card slug>
- item:<code>
```

One id per line, the same ids as `streams.py list`, no duplicates. Blank lines are ignored by readers. An empty section is not valid: remove the heading with its last line. A front end writes it when it creates a stream, listing the topic cards and open items of the proposal (decisions still become events). A reader shows those cards and items as part of the stream until they are tagged. It is not a state of the stream.

`streams.py tag [<slug>] [--app-line "<session line>" | --terminal]` adds the slug to each listed card and the marker to each listed item, then drops the line. It drops, with a message, what can never be tagged: a missing card, an item no longer open, already marked or on a scheduled task's line, a new marker for a closed stream. An item stays listed, and is printed with the reason, when neither option is given, when the app version guard says no, or when the marker does not fit its line or the budget of `company/state.md`.

## `events.md`

```markdown
# Events: Beta launch

Newest first, one line per event.

- 2026-03-04 decision: You chose a flat price for the beta. (see decisions/0007-beta-price.md)
- 2026-03-02 delivery: The store copy is ready to read. (see departments/engineering/2026-03-02-store-copy.md)
- 2026-02-24 fact: The store now reviews new apps in two days. (see https://example.com/review-times)
- 2026-02-20 done: The test accounts are ready.
```

Pattern: `^- (\d{4}-\d{2}-\d{2}) (decision|done|delivery|result|position|fact): (.+?)(?: \(see ([^\s()]+)\))?$`

| Kind | Written when | Reference |
|---|---|---|
| `decision` | a decision was recorded | required: the record |
| `done` | an item of the stream was closed (done or dropped) | when there is one |
| `delivery` | a department or worker delivered | the file, issue or pull request |
| `result` | a scheduled task brought something that matters | when there is one |
| `position` | the CEO set a direction without a formal decision | when there is one |
| `fact` | something happened outside the org | required: the source |

- Newest first, also among the same date. The date is when it happened.
- One plain sentence, `EVENT_TEXT_MAX`, the line `EVENT_LINE_MAX`. No codes. What came out, not what was done.
- One path from the hq root or one URL, spaces and parentheses percent-encoded. It points, never copies, never into `inbox/`.
- Only outcomes that matter, not an opened item, a routine commit or a status question. A closed item of a stream always leaves its outcome; one line can cover several.
- Content the CEO only asks to read never opens a stream or records an event by itself.
- A wrong line is corrected in place; none is removed to tidy up.
- An event goes in the same commit as its cause, with `line` (if the CEO's position changed), `line_as_of` and `updated`.
- When the line of a linked topic, or an item with a marker, changes in a way that changes the answer, that is an event.
- A line checked with nothing to record: `streams.py line <slug> (--line "<answer>" | --line-unchanged)` sets `line_as_of` and `updated`, as after a catch up.
- A stream with no events is not flagged or closed for that.

## `state.md`

Optional: the picture the one `line` has no room for. It is derived from the diary, never a second source of truth: a stream without one is valid, and it can be deleted and rebuilt at any time.

```markdown
---
schema: stream-state/1
as_of: 2026-03-04
events_read: 4
events_id: "160630fa"
---

# State: Beta launch

## Summary

- The beta needs a price, a store listing and testers. (2026-03-02 delivery, 2026-02-20 done)
- The store reviews new apps in two days, so the listing sets the date. (2026-02-24 fact)

## Where it stands

- Not yet; you chose a flat price and the store listing is next.
- The store copy waits for you to read it. (2026-03-02 delivery)

## Open questions

- Who are the first testers? (2026-02-20 done)

## Marked items

- Approve the listing (ACME-A1)
```

| Part | Rule |
|---|---|
| `as_of` | The day it was built |
| `events_read` | How many diary lines it was built from: the oldest ones |
| `events_id` | The first 8 characters of the SHA-1 of those lines, newest first, joined by a line break. A back-dated event or a corrected line changes what was read without changing the count; this shows it |
| Summary | 1 to `STATE_SUMMARY` lines, aim for 3: what the stream is about and how it got here |
| Where it stands | 1 to `STATE_STANDS` lines. The first is `line` of the page, word for word |
| Open questions | What is unknown or undecided, one line each, or `- none` |
| Marked items | The open items that name the stream or are under `## To tag`, `- <title> (<code>)`, the first `STATE_MARKED`, or `- none`. As they were on `as_of`: what waits now is in the pending list |

The four sections, in this order, hold only list lines of at most `STATE_LINE_MAX` characters; the file at most `STATE_FILE_MAX` bytes. Every line of Summary, Where it stands (after the first) and Open questions ends with the events it rests on, `(<date> <kind>)` or `(<date> <kind>, <date> <kind>)`, all of them in the diary; not when the diary is empty. No codes outside Marked items. The text follows the language and voice of CEO-facing lines (`schemas/state.md`).

**Rebuilding.** `streams.py state <slug>` writes nothing. It says how the state stands and prints what a rebuild reads:

- `current`: nothing to do;
- `behind`: the state so far and only the new events. The state is written again whole;
- `the line changed`: the state so far, no event;
- `rebuild it from the whole diary`, or `none yet`: all the events. Never reuse the old text here: a line it read was corrected, back-dated or moved.

It also prints `read: <id>`. `streams.py state <slug> --from <file>` takes `{"read": "<id>", "summary": [...], "stands": [...], "questions": [...]}` and writes the rest itself: the watermark, the first line of Where it stands and the marked items (`stands` holds only the lines after the first). It refuses when the diary changed since that `read`, so no event is ever counted as read when it was not.

When to rebuild: the CEO asks to catch up; before drafting an item for the stream, when it is behind; in the weekly brief, for an open stream whose state is `STATE_BEHIND` or more events behind or no longer built on its diary (the check prints a note). Never by hand: a CEO who disagrees sets a `position` or corrects a diary line, and the next rebuild picks it up. A command that moves events out of a diary removes its `state.md`.

## Filing

A fact, from any source, is filed only if it helps to answer the question of one stream. Being about the same product is not enough. None is normal: there is no general stream. Never one for the upkeep of the org itself (its hq, agents, configuration, tool updates), unless that is what the org makes, nor for a whole product, app, repository, department or kind of work (bugs, releases, design). Compare with `question`, `about` and `keywords` from the index, never `line`; a closed stream by its title. `streams.py find` compares a text with the closed ones too.

## Index: `streams/README.md`

An intro, one line `Last proposals: none` or `Last proposals: YYYY-MM-DD`, then `## Open`, `## Closed` and optionally `## Refused`. An empty Open or Closed is the single line `- none`. An open and a closed line:

`- [<title>](<slug>/stream.md): <question> | <about> | <keyword>, <keyword>`

`- [<title>](<slug>/stream.md)`

Lines equal the pages; routing reads only this file. `## Refused` holds refused new streams: `- YYYY-MM-DD open: <subject words>`. `streams.py index` rebuilds it and keeps the rest.

## Stream marker on an item

An A, D or T item names its stream in its since marker (`schemas/state.md`, `schemas/todo.md`):

`(since 2026-03-02; stream beta-launch)` or `(since 2026-03-02; by engineering; stream beta-launch)`

- At most one per item, in any order with `by <owner>`. Only in "Waiting on the CEO" of `company/state.md` and Open of `company/todo.md`, not in "Open decisions", cards or Done.
- No marker means no stream. A child does not inherit its parent's.
- Never on the line a front end writes for a scheduled task, `..., see company/scheduled/<slug>.md (due ...) (since ...; by cos)` (`schemas/scheduled.md`): the front end knows its own line only by the ending `; by cos)`, and with a stream part it would add a second line. The result is still noted as an event of the stream.
- It counts toward the 300 characters of the line. When it does not fit, shorten the text, or leave the marker out. Never drop the due or since date.
- A new marker names only an open stream. A marker of a closed one is valid.

### App version guard

An app that does not know the marker loses the due date, since date and owner of its line.

Minimum app version for stream markers: `1.6.1`

Only this line holds the version; the check reads it. `unset` would mean nobody writes markers.

- App session (the system prompt has a line starting `[ceo-of-agents] app session`): write markers only when the line has `(app X.Y.Z)` at that version or higher, compared as numbers. Otherwise write none and, once per session and only when one was due, tell the CEO in one plain line to update the app.
- Terminal session: write them, unless the CEO also uses an older app with this hq.

`check-streams.py --app-line "<line>"` prints the answer. When markers are first allowed, add them to the open items of a stream, in the next hq commit, within the budget below.

Before adding markers to several items at once, compare the size of `company/state.md` with its byte budget (`schemas/boot-set.md`). Add those that fit, in list order, and tell the CEO in one line how many were left out. `company/todo.md` has no such budget.

## Opening, and proposals

Open only with the CEO's OK on that stream, when:

1. the name is a subject with one question;
2. at least `OPEN_FACTS` facts on at least `OPEN_DAYS` different days answer that question, or the CEO asks.

**Same end, same stream.** Before opening, and in the weekly group, ask whether the subject would end together with an existing stream. If so it is that stream: file it there, or propose the merge.

**Search before opening.** Before every opening proposal, also when the CEO asks for a new stream, run `streams.py find --words '<text>'`. It uses no model: it compares the words of `WORD_MIN` letters or more (any case, accents ignored) with the title, question, about and keywords of all streams, closed ones included; title and keywords weigh more. It prints at most `FIND_MAX` matches (title, slug, status, question, line, closing date), or `no match`.

- Same question, or it would have ended together with the match: no twin. File it there if open; if closed, propose to reopen it.
- Only similar: propose the new one, name the old one in one line and link it with the proposal field `similar_to: <slug>`, which `open` writes under `## Links`.

Facts filed elsewhere that fit better move to it.

**The one-off calculation** proposes the streams of an existing history:

- `streams.py list --estimate` prints the number of parts and facts and the rough input and output tokens, so an estimate can be shown before the start.
- `streams.py list` prints the instructions, the existing streams, the refused subjects and the facts. A topic card tagged with an existing stream, or listed under its `## To tag`, is no fact, nor is an open item listed there or carrying its marker; those of the `--events <slug>` stream are. A history over `LIST_MAX` is read in parts by period, oldest first: `list` prints part 1 and says `part 1 of N`; `list --part K --found <file>` prints part K with the subjects found so far and their fact ids, and asks for the whole updated list. No fact is left out.
- The answer is JSON, `{"proposals": [...]}`, of at most `OUT_BASE` plus `OUT_PER_FACT` tokens per fact read. There is no fixed number: every subject that passes the opening rule, "Same end, same stream" and the exclusions is proposed, none is added to fill a list, and `[]` is valid.
- `streams.py open --from <file> --show` prints them, numbered by number of facts, and writes nothing. The CoS or a front end shows `SHOWN_FIRST` first, then "Show {n} more".
- `streams.py open --from <file> [--pick 1,3]` creates the ticked ones, any number of them; the numbers are those of the full list. A topic card gives no event: `open` only adds the slug to its `streams` (in a split, in place of the old one), so a new diary may be `- none`. The room rule does not apply to what the CEO ticks in this first choice. Subjects not ticked are not created; the CEO can ask for them in chat later.
- A cut answer: `open` keeps the complete proposals and prints `incomplete: the answer was cut, N complete proposals kept`. A front end then says so and offers to try again. An answer with no complete proposal is refused.

**The weekly group.** Proposals (open, split, merge, close, corrections) come in one message, at most one every `PROPOSAL_DAYS` days unless the CEO asks. The check says when one is due. `streams.py group` prints what it needs: unfiled facts (with `maybe closed: <title> (<slug>)` under one that matches a closed stream, where it is then noted), open streams, room and refusals. The CoS reads that, never its memory, then has a worker run `streams.py proposed`. A refusal is noted with `streams.py refuse` and not proposed again without new facts.

**Room.** `SOFT_OPEN` is soft. Above that many open streams, each group includes one merge or one close; `group` names the closest pair (most shared references, keywords and words of `question` and `about`), skipping refused merges. Never refuse or hide a subject for lack of room.

## Closing and reopening

The CEO can close a stream at any time by saying so. The group proposes to close one whose `line` says the work is done and that has no open item. Closed: `status: closed`; `closed`, `updated`, `line_as_of` that day; one `position` event worded for this subject; `line` kept or rewritten to the outcome; the index line moves. Files are never deleted.

- `streams.py close <slug> --text T [--line L]`: the stream is under `## Closed`.
- A closed stream never reopens by itself. `streams.py note` writes the event and sets `updated` and `line_as_of` (and `line`, if given); it stays closed with its `closed` date, and no twin is opened. `streams.py line` works on it too. A merged slug resolves to its target first.
- When a new open item or a new decision is on its subject, the CoS proposes to reopen it. Only the CEO's OK or direct request does: `streams.py reopen <slug> --text T`, same slug and history, one dated event. Never a merged one.
- A no is noted with `streams.py refuse reopen <slug> --words W` and not repeated without a newer item or decision.

Closing never changes waiting items. Markers and records that name a closed stream are valid. A marker reads as no stream and needs no event when the item closes; the CoS drops it when it next rewrites the line.

## Merging and splitting

Only with the CEO's OK, only by the CoS, one commit each.

- Merge: two streams that would end together.
- Split: only when the CEO asks, or when a fit check (every `FIT_EVERY`th event, over the last `FIT_LAST`) finds `FIT_MISFITS` or more events that do not help to answer the question. Work and its estimate, or rules and their delivery, are one subject. A big stream is not a reason to split.

Commands:

- `streams.py merge <a> --into <b> --text T [--about A] [--question Q]`: A's events, items, topic cards and `## To tag` list move to B, keywords join, A is closed with `merged_into: <b>`. Records keep naming A: every reader resolves it, also in a leftover marker or card.
- `streams.py open` with `split_from`, `split_text` (new diary) and `split_text_from` (old one): a new stream with the moved events. Then confirm both `question` and `about`. `open` prints `still on <old>: ...` for each topic card and open item that still names the old stream: the CoS moves those that belong to the new one, in the same commit. The `## To tag` list stays on the old stream, except a topic the proposal names, which is tagged with the new slug.

A family is the streams connected by `merged_into` or `split_from`. Every event stays in exactly one diary.

Pass text to `streams.py` in single quotes, a `'` inside written `'\''`, never in double quotes: it is a shell command.

## What a front end may write

Chat is the normal way to open, close and ask; a front end need not show streams or write any. One that does writes only on an explicit action of the CEO, which is the OK, and may make exactly two writes:

- **Create.** It may offer proposed streams with title and `line` (and `question`, since this is a proposal), `SHOWN_FIRST` first. For each ticked one only, it writes `stream.md` (`status: open`), `events.md` and its line under `## Open`. The topic cards and open items of the proposal go under `## To tag` in `stream.md`. Only when `streams/README.md` exists, never over an existing folder, following this schema: events only for things that happened, each dated that day, with references that exist; `- none` if none. A topic card gives no event.
- **Close.** Exactly the changes of a close in "Closing and reopening", keeping the `line`.

It writes nothing else: it never writes a `state.md` (it may show one, with its `as_of` date), never reopens, and makes no merge, split, marker, item, card, record or delete. If the index does not follow this format, it leaves it alone. It never commits: the CoS does, after the check. Saving those writes, the CoS has a worker run `streams.py tag --app-line '<session line>'` (or `--terminal`), and rewrite the text of a front end's close event in the language of CEO-facing lines (`schemas/state.md`) when it differs. Unticked proposals leave no trace.

## Other files that name a stream

- Decision record: `- Stream: <slug>` or `- Stream: none` on each new record (`schemas/decision-record.md`); with a slug, a diary has an event pointing to the record.
- Topic card: `streams: [<slug>]` or `streams: none` on each new or changed card (`schemas/threads.md`).
- Handoff: optional `stream: <slug>` (`schemas/handoff.md`), copied from the brief.

## Check

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check-streams.py"` from the hq root, before every hq commit a skill makes. Every writing command of `streams.py` runs it. It compares with the last commit (`--base <ref>`) and prints:

- `problem:` a file or name that breaks this schema; an event in two diaries of a family; a family that lost more event lines than it gained; a stream part on a scheduled task's line; under `## To tag`, a line that is not `- topic:<slug>` or `- item:<code>`, a duplicate, an empty section, one that is not last or appears twice; a `state.md` that breaks its format, says it read more events than the diary holds, or cites an event that is not in it; a marked item closed with no new event line in its family (a moved line is not new);
- `warning:` a new record with no `Stream` line; a new or changed topic card that names no stream (legacy cards, new backfill cards and cards under `## To tag` are exempt); an open stream whose `line_as_of` is older than the `updated` of a topic card linked to it; an index over `INDEX_MAX`;
- `note:` the `state.md` of an open stream is due for a rebuild (`STATE_BEHIND` or more new events, or a diary that changed under it); how many ids are still listed under `## To tag` (run `streams.py tag`); how many new outcomes belong to no stream; a proposal group is due (`Last proposals` is `PROPOSAL_DAYS` old, or `none` with a stream or an unfiled fact).

It never blocks. Fix the problems in the same commit.

`check-streams.py <hq> --commit <base> <tip>` compares two commits instead, never the working tree, and reports only what `<base>..<tip>` changed: changed cards that name no stream, name an unknown one or are newer than the line of their open stream; what the comparison above finds, without its notes; and added decision records whose stream is unknown or has no event pointing to them. The hq hook `.claude/hooks/commit-stream-check.py` (`PostToolUse` and `PostToolUseFailure`) runs it after every hq commit of the CoS and passes the findings on as a warning; fix them in the next commit.

## Privacy

The rules of the hq apply to every line, title and keyword: no secrets, no personal data. Git history keeps corrected lines. A stream is a subject, not a file on a person. In a personal hq it holds structure, decisions and pointers; detail stays in `private/`.
