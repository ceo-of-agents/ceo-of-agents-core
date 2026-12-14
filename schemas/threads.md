# Schema: chat chapters and thread cards (`thread/1`)

A long chat drifts across topics. A chapter is a stretch of the chat about one topic. In an app session the chief of staff (CoS) marks where a new chapter starts, and keeps one small card per chapter in the hq, so a front end can show the chapters and the CEO can come back to a topic later without the old transcript.

The cards are opt-in by folder: an hq without `company/threads/` behaves as before and no check reports its absence. The migration that introduced this schema creates the folder. Owner: the CoS. Departments never mark chapters and never edit cards; they report in a handoff. Cards are not in the boot set (`schemas/boot-set.md`): the session start does not read them, so they cost nothing until a chapter is resumed.

## Chapter marker

In an app session (the system prompt has a line starting `[ceo-of-agents] app session`) the CoS marks a new chapter with a Markdown link: `[<title>](coa:chapter/<slug>)`.

| Part | Rule |
|---|---|
| `slug` | 1 to 60 characters, regex `^[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?$`. It is also the card's file name, and is never reused for another topic |
| `title` | 1 to 80 characters, no newline, no `[` or `]` |

- A paragraph that is only that link, as the first paragraph of a reply, is a marker: a new chapter starts at that reply. At most one marker per reply.
- The same link anywhere else in a text is a reference: the app opens the card.
- Mark a chapter only when the topic of the chat changes, not on every reply. At most 5 new chapters per session.
- Only the CoS marks chapters.
- A marker with an existing slug means that chapter continues, for example after a resume.
- Terminal sessions (no app session line) have no markers. The cards are still kept.

## Thread card

One file per chapter: `company/threads/<slug>.md`.

```
---
schema: thread/1
title: Price for the beta
theme: Beta launch
state: open
opened: 2026-03-02
updated: 2026-03-04
pending: [ACME-A12, ACME-D3]
source: chat
---

# Price for the beta

## Summary
We are choosing how to price the beta: free, flat or per seat.

## Where it stands
A flat price looks simplest. Per seat needs a usage count we do not have yet.

## Still open
- Which flat amount to test
- Store copy for the beta (ACME-A12)

## Branches
- option: free beta for the first month. Outcome: dropped.
- objection: a flat price hides heavy users. Outcome: open.

## Links
- decisions/0007-beta-price.md
```

Frontmatter:

| Field | Type | Rule |
|---|---|---|
| `schema` | string | Exactly `thread/1` |
| `title` | string | The same as the marker, 1 to 80 characters |
| `theme` | string | 1 to 60 characters. The front end groups cards by theme |
| `state` | string | `open`, `waiting` or `closed` |
| `opened` | date | `YYYY-MM-DD` |
| `updated` | date | `YYYY-MM-DD`; updated whenever the card changes |
| `closed` | date | Only when `state` is `closed` |
| `pending` | list of codes | Optional. Codes of pending items the thread waits on |
| `source` | string | `chat` or `backfill` |

Body, in this order: H1 with the title, then `## Summary` (one to three sentences), `## Where it stands`, `## Still open` (one line per open point; a pending item as its code or link), `## Branches` (optional; a branch enters only if it got a follow-up; form `- idea|objection|option: <one line>. Outcome: decided|dropped|open.`) and `## Links` (decision records, issues, files). The body is at most 400 words.

State the app shows: `closed` stays closed. Otherwise the card is `waiting` (on the CEO) if any `pending` code is still on the live pending list, or if `state` is `waiting` and there is no `pending` key; otherwise `open`.

Closing: a thread closes when the CEO says so, or when its outcome is decided or dropped. Set `state: closed` and `closed:`. A card is never deleted, and it can be reopened.

## Index

`company/threads/README.md` has one line per card, grouped under `## <theme>` headings: `- [<title>](<slug>.md): <state>`. The CoS keeps it. The app reads the card frontmatter only, never the index.

## When the CoS writes a card

- When it marks a new chapter: the card of the chapter that just ended gets its summary, where it stands and its open points; the new chapter gets a card with title, theme and `state: open`.
- At the end of a chat.
- Always from its own context. It never re-reads raw transcripts to write a card.
- Writing a card is an hq write: no OK is needed. A worker writes the file from the CoS's text, as for any hq file.

## Resume message

The app sends this as a user message to the CoS when the CEO goes back to a chapter:

```
[ceo-of-agents] Resume chapter: <slug>
<one line: read only company/threads/<slug>.md and its theme line, never the old transcript>
--- Quoted message (<author>, <YYYY-MM-DD>) ---
<quoted text>
--- New message ---
<the CEO's text>
```

The quoted block is optional. It appears when the CEO replies to an old message; its text is capped at 600 characters.

Recognise it by the prefix `[ceo-of-agents] Resume chapter:` on the first line of a message, or, in the first message of a continued session, on the first line after `--- New message ---`. That continued session's quiet start then applies, and the rules below follow. The CoS then:

1. Reads only that card and its theme line in the index (about 2 to 4k tokens).
2. Replies starting with the marker of that slug.
3. Answers first from the card (where it stood, what is still open), then to the new message.
4. If the card was closed, sets `state: open` and updates `updated`.
5. If the card does not exist, says so and continues with the message.

If this is the first message of a new session, the session start runs quietly, as for a continued session (no status recap): see `skills/session-start/SKILL.md`, "Continued session".

## Cost guard

Warn the CEO at once when:

- a card goes over 400 words,
- the index passes 30 open (not closed) threads,
- a session adds more than 5 chapters.

## Backfill

Existing hqs have chat history without markers. The desktop app offers a one-time, opt-in backfill: it shows a cost estimate first, uses a cheaper model tier, covers the last 30 days by default, can be repeated and resumed, and never rewrites the chat log. It writes a card with `source: backfill` for each chapter it finds, only into an existing `company/threads/` folder and never over an existing card.

The plugin migration creates the folder, so the app knows the hq is ready. Afterwards the CoS indexes cards that are not in the index yet (one line each under their theme), and treats `source: backfill` cards as drafts it may refine. Nothing is patched by hand.
