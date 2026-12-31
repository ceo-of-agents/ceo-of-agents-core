# Schema: chat topics and thread cards (`thread/2`)

A long chat drifts across topics. A topic (a "chapter" in the marker syntax) is a stretch of the chat about one subject. In an app session the chief of staff (CoS) marks where a new topic starts, and keeps one small card per topic in the hq, so a front end can show the chat as a timeline of topics and the CEO can come back to a topic later without the old transcript.

The cards are opt-in by folder: an hq without `company/threads/` behaves as before and no check reports its absence. The migration that introduced the folder creates it. Owner: the CoS. Departments never mark topics and never edit cards or the period summaries file; they report in a handoff. Cards are not in the boot set (`schemas/boot-set.md`): the session start does not read them, so they cost nothing until a topic is resumed.

Schema versions: `thread/1` (a card with a state, a theme and a "Still open" section) is replaced by `thread/2` (a card with a short line saying where the CEO stands, and no state). A reader accepts both; it ignores `state`, `closed`, `pending`, `theme` and the body section "Still open" when it finds them. A writer writes `thread/2`, except under the "App version guard" below, where it keeps writing `thread/1`. The same folder also holds one file, `period-summaries.json` (`periods/1`, see "Period summaries file").

## App version guard

An older desktop app cannot read `thread/2` cards: it reports an unknown schema. So the CoS checks the app version before it writes `thread/2` or applies the migration that converts the cards.

Minimum app version for `thread/2`: `0.1.14`

It is the first app release that reads `thread/2`. It is written only here; every other file refers to this section.

A new app puts its version in the session line, right after the prefix: `[ceo-of-agents] app session (app X.Y.Z): this chat runs inside the CEO of Agents desktop app. ...`. It also sets the environment variables `CEO_OF_AGENTS_APP=1` and `CEO_OF_AGENTS_APP_VERSION` (the same version), for scripts. The session line decides.

Rules, in an app session (the system prompt has a line starting `[ceo-of-agents] app session`):

- The line has no `(app X.Y.Z)`, or its version is lower than the minimum (compare each part as a number: 0.1.9 is lower than 0.1.10, which is lower than 0.2.0): the CoS does not apply the migration that converts `thread/1` cards to `thread/2`, keeps writing `thread/1` cards (see "Legacy cards (`thread/1`)"), and tells the CEO in one plain line to update the app first, with the app's update button (no terminal steps).
- The version is equal to or higher than the minimum: `thread/2` and the migration apply as usual, with the CEO's OK as for every migration.
- Terminal sessions (no app session line) are not affected: `thread/2` and the migration apply as usual.

`scripts/check-threads.py --app-line "<line>"` prints `app guard: ok` or `app guard: update the app first (...)`. It never blocks.

### Legacy cards (`thread/1`)

Written only under the guard above. Same folder and file name as `thread/2`.

- Frontmatter: `schema: thread/1`, `title`, `theme` (a group name), `state` (`open`, `waiting` or `closed`), `opened`, `updated` (dates `YYYY-MM-DD`), `closed` (a date, only when the state is `closed`), optional `pending` (a list of pending codes), `source` (`chat` or `backfill`).
- Body: H1 with the title, then `## Summary`, `## Where it stands`, `## Still open`, optional `## Branches`, and `## Links`.
- Index `company/threads/README.md`: one `## <theme>` heading per theme, and under it one line per card: `- [<title>](<slug>.md): <state>`.

## Chapter marker

In an app session (the system prompt has a line starting `[ceo-of-agents] app session`) the CoS marks a new topic with a Markdown link: `[<title>](coa:chapter/<slug>)`.

| Part | Rule |
|---|---|
| `slug` | 1 to 60 characters, regex `^[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?$`. It is also the card's file name |
| `title` | 1 to 80 characters, no newline, no `[` or `]` |

- A paragraph that is only that link, as the first paragraph of a reply, is a marker: a new topic starts at that reply. At most one marker per reply.
- The same link anywhere else in a text is a reference: the app jumps to the topic or opens the card.
- Mark a topic only when the subject changes (see "Fewer, broader topics"), not on every reply.
- Only the CoS marks topics.
- A marker with an existing slug means that topic continues, for example after a resume. The card is then refreshed in the same turn (see "Line rewrite rule").
- Terminal sessions (no app session line) have no markers. The cards are still kept.

## Fewer, broader topics

- Start a new topic only when the subject changes, not for a sub-question or a follow-up of the same subject.
- Same slug if the topic had messages in the last 14 days. After 14 or more days of silence, a return to the subject opens a new card with `resumed_from: <old slug>`; the old card stays as it is.
- At most 3 new topics per session.
- A slug is never reused for another subject.

## Thread card

One file per topic: `company/threads/<slug>.md`.

```
---
schema: thread/2
title: Price for the beta
line: You are leaning towards a flat price; you still need to pick the amount to test.
line_as_of: 2026-03-04
opened: 2026-03-02
updated: 2026-03-04
source: chat
streams: none
---

# Price for the beta

## Summary
We are choosing how to price the beta: free, flat or per seat.

## Where it stands
A flat price looks simplest. Per seat needs a usage count we do not have yet.

## Branches
- option: free beta for the first month. Outcome: dropped.
- objection: a flat price hides heavy users. Outcome: open.

## Links
- decisions/0007-beta-price.md
```

Frontmatter:

| Field | Type | Rule |
|---|---|---|
| `schema` | string | Exactly `thread/2` |
| `title` | string | The same as the marker, 1 to 80 characters, in the chat language |
| `line` | string | One sentence on a single line, 1 to 160 characters, in the chat language, in the second person: where the CEO stands now on this topic (what was decided, what is next). No codes, no pending counts |
| `line_as_of` | date | `YYYY-MM-DD`: the date of the last message the line covers |
| `opened` | date | `YYYY-MM-DD`: the day the topic started |
| `updated` | date | `YYYY-MM-DD`; updated whenever the card changes; not before `opened` |
| `resumed_from` | string | Optional. The slug of the earlier topic this one picks up (see "Fewer, broader topics"), matching the slug regex |
| `source` | string | `chat` or `backfill` |
| `streams` | list or `none` | The streams the topic touches: `[<slug>, <slug>]`, or `none`. Required when the hq has a `streams/` folder (below) |

Not written any more: `state`, `closed`, `pending`, `theme`. A reader ignores them when present (an old card, or an app that wrote them).

Body, in this order: H1 with the title, then `## Summary` (one to three sentences), `## Where it stands`, `## Branches` (optional; a branch enters only if it got a follow-up; form `- idea|objection|option: <one line>. Outcome: decided|dropped|open.`) and `## Links` (decision records, issues, files). There is no "Still open" section: what waits on the CEO lives only in the pending list. The body is at most 400 words.

`streams` only lets a stream find its topics (`schemas/stream.md`): a topic can name none or several, and cards are never grouped by stream. Write `streams: [<slug>, <slug>]` or `streams: none` (`[]` is read as `none`) on every new or changed `thread/2` card when the hq has a `streams/` folder. An old card without the field stays valid until it is changed. The app's backfill cards are written without it and get it when they are next changed. This needs no schema version change, because a reader treats a missing or unknown value as no stream.

A card is never deleted. A topic has no state: it is not open, waiting or closed; the app shows it by its dates.

### Line rewrite rule

The CoS rewrites `line` and `line_as_of` of a topic whenever that topic got new messages:

- at the latest when the topic changes (the next marker) or the chat ends;
- right away when the CEO's position changed (a decision taken, an item approved or dropped).

When a marker reuses an existing card (a resumed topic, or a card written weeks ago by a backfill), in the same turn the CoS rewrites `line` to where the CEO stands now and sets `line_as_of` and `updated` to today. Otherwise a front end places the topic at the old date and shows an old line. Before the commit, `python3 scripts/check-threads.py --touched` flags a changed card whose `updated` is not today or whose `line_as_of` is older than `updated`. A card whose only change is its `streams` field is not a touched topic: a merge or split of streams retags old cards, and `updated` must not move them in the timeline.

Only touched topics are rewritten. Opening the timeline never triggers a rewrite. A line older than the topic's last message is shown by the app with an "as of" marker, which covers the gap until the next rewrite.

## Index

`company/threads/README.md` has one `## YYYY-MM` heading per calendar month in which topics started (the month of `opened`), newest month first, and under it one line per card, newest first: `- [<title>](<slug>.md): <opened> to <updated>`. No state, no theme. An empty index has the single line `- none`. The CoS keeps it. The app reads the card frontmatter only, never the index.

## When the CoS writes a card

- When it marks a new topic: the card of the topic that just ended gets its line, summary and where it stands (the line rewrite rule above); the new topic gets a card with title, `line`, `line_as_of`, `opened`, `updated` and its summary.
- At the end of a chat, for the topics touched in it.
- Always from its own context. It never re-reads raw transcripts to write a card.
- Writing a card is an hq write: no OK is needed. A worker writes the file from the CoS's text, as for any hq file.

## Resume message

The app sends this as a user message to the CoS when the CEO goes back to a topic:

```
[ceo-of-agents] Resume chapter: <slug>
Read only company/threads/<slug>.md and its theme line, never the old transcript.
--- Quoted message (<author>, <local day>) ---
<quoted text>
--- New message ---
<the CEO's text>
```

The quoted block is optional. It appears when the CEO replies to an old message; its text is cut to 600 characters. The `--- New message ---` line and the CEO's text come last. A `thread/2` card has no theme, so there is no theme line to read: the CoS reads only the card.

Recognise it by the prefix `[ceo-of-agents] Resume chapter:` on the first line of a message, or, in the first message of a continued session, on the first line after `--- New message ---`. That continued session's quiet start then applies, and the rules below follow. The CoS then:

1. Reads only that card (about 2 to 4k tokens).
2. Replies starting with the marker of that slug. If the card's `updated` date is 14 or more days ago, it follows "Fewer, broader topics" instead: the marker is a new slug and a new card with `resumed_from: <old slug>`.
3. Answers first from the card (where it stood), then to the new message.
4. If the card does not exist, says so and continues with the message.

If this is the first message of a new session, the session start runs quietly, as for a continued session (no status recap): see `skills/session-start/SKILL.md`, "Continued session".

## Cost guard

Warn the CEO at once when:

- a card goes over 400 words,
- a session starts more than 3 new topics,
- more than 40 topics were started in one calendar month (cards whose `opened` falls in that month).

`scripts/ci/check_threads.py` keeps these numbers in sync with this section and tests the rules on fixture cards.

## Period summaries file

One file next to the cards: `company/threads/period-summaries.json`. It holds one short sentence per closed calendar period, so a front end can show what happened in a week, month, quarter or year without opening its topics. Only the CoS writes it; a front end only reads it. A front end with no entry for a period composes a sentence from the topic titles itself.

```json
{
  "schema": "periods/1",
  "summaries": {
    "2026-W49": { "text": "You launched the site, interviewed the designers and closed the worst bugs.", "written": "2026-12-08" },
    "2026-11": { "text": "You picked the beta price and redid the start page.", "written": "2026-12-01" }
  }
}
```

Schema `periods/1`:

| Part | Rule |
|---|---|
| `schema` | Exactly `periods/1` |
| `summaries` | An object. Each key is a period key; each value has `text` and `written`. Unknown fields are ignored |
| `text` | A string on a single line, 1 to 200 characters (a reader accepts up to 200). The writing target is at most 100 characters, so it fits a two-line clamp |
| `written` | `YYYY-MM-DD`: the day it was written |

Period keys:

| Period | Key | Example |
|---|---|---|
| ISO week (Monday to Sunday, ISO week-year) | `YYYY-Www` | `2026-W50` |
| Month | `YYYY-MM` | `2026-11` |
| Calendar quarter | `YYYY-Qn` | `2026-Q3` |
| Year | `YYYY` | `2025` |

Key regex: `^\d{4}(-W(0[1-9]|[1-4]\d|5[0-3])|-(0[1-9]|1[0-2])|-Q[1-4])?$`.

A period is closed when its last day is before today. A front end ignores an entry whose period contains today.

### Writing the entries (session start)

The framework runs nothing on a schedule, so the CoS writes the entries in the first session after a period closes (step "Period summaries" of `skills/session-start/SKILL.md`):

- What: one entry for every closed calendar period (ISO week, month, quarter, year) that has at least one topic card whose `opened` date falls in it and has no entry yet. Periods with no cards get no entry. Open periods never get one.
- How: from the `title` and `line` of the cards of that period only (for a month, quarter or year, it may also use the entries of its closed sub-periods). Never re-read transcripts. One sentence in the second person, past tense, in the chat language, about outcomes: at most 100 characters, no codes, no pending counts, no topic titles in quotes.
- Once: an entry is never rewritten automatically, also when topics are added to its period later. It changes only when the CEO asks.
- Cost bound: one short line per closed period that has topics, written once; at most about 70 lines per year of activity (52 weeks, 12 months, 4 quarters, 1 year), none for idle periods.
- Where: in the same commit as the rest of the session-start bookkeeping. If the file does not exist, create it with `"schema": "periods/1"` and an empty `summaries` object (`templates/instance/company/threads/period-summaries.json`).

## Backfill

Existing hqs have chat history without markers. The desktop app offers a one-time, opt-in backfill: it shows a cost estimate first, uses a cheaper model tier, covers the last 30 days by default, can be repeated and resumed, and never rewrites the chat log. It writes a card (`thread/2`, with a `line`) with `source: backfill` for each topic it finds, only into an existing `company/threads/` folder and never over a card with `source: chat`. It never writes the period summaries file.

The plugin migration creates the folder, so the app knows the hq is ready. Afterwards the CoS indexes cards that are not in the index yet (one line each under the month they started), and treats `source: backfill` cards as drafts it may refine. Nothing is patched by hand.
