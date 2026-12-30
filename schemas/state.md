# Schema: company/state.md (`state/1`)

The living snapshot of one org. It is the standard interface a holding reads (read-only) to compose the CEO pending list. Owner: the chief of staff (CoS). Departments never edit it; they report changes in a handoff. The desktop app also writes a waiting item for a scheduled run, titled with the task name, its lead in the app's language (`schemas/scheduled.md`, "What the app records").

## Frontmatter (all fields required)

| Field | Type | Rule |
|---|---|---|
| `schema` | string | Exactly `state/1` |
| `org_id` | string | Same as `org.id` in org.yaml |
| `level` | string | `company` or `holding` |
| `last_updated` | date | `YYYY-MM-DD`; updated at the end of every meaningful session |
| `framework_version` | string | Framework version the file was generated from, e.g. `0.9.0` |
| `next_action` | integer | Next unused `A` number (starts at 1) |
| `next_decision` | integer | Next unused `D` number (starts at 1) |

## Body

Optional H1 title line `# State of the company` (or the org name) directly after the frontmatter. Then exactly these H2 headings, in this order, none missing, none added:

1. `## Products and status`
2. `## Key numbers`
3. `## Risks`
4. `## Open decisions`
5. `## Waiting on the CEO`

An empty section body is the single line `- none`.

## Line formats

Every line stays at most 300 characters, frontmatter included (budget: `schemas/boot-set.md`). An item that needs more keeps one line and links a note for the detail.

Rewrite, do not append: when a fact changes, the line is rewritten to the current fact. The history goes to `company/log.md` (`schemas/log.md`), and the line may end with `; history in company/log.md`. The skills check each line they touch before their commit (`schemas/boot-set.md`, "Check at write time").

Products and status:
`- <product>: <status in one line> (as of YYYY-MM-DD)`

Key numbers (never invent; unknown is allowed):
`- <metric>: <value> (source: <source>, as of YYYY-MM-DD)`
`- <metric>: unknown (no source yet)`

Risks:
`- <risk>: <impact>; owner: <cos|dept-id>`

Open decisions (one line per open card in decision-queue.md):
`- ACME-D3: **<title>**: <question> (since YYYY-MM-DD; proposed by <dept-id|cos>)`
`- ACME-D3: **<title>**: <question> (since YYYY-MM-DD; needs analysis by <dept-id>)`
The card in decision-queue.md carries the same fact as `- proposed_by: <dept-id|cos>` or `- needs analysis by: <dept-id>` (exactly one). Append ` [escalate: holding]` when the card has `escalate: holding` (company level only).

Waiting on the CEO (THE pending list: every open A item and every open D item):
`- ACME-A2 [high] {ok}: **<title>**: <what the CoS will do once you approve> (due <due>) (since YYYY-MM-DD)`
`- ACME-A3 [normal] {ok}: **<title>**: start <issue or task>, <who would do it> (due <due>) (since YYYY-MM-DD)` (open work the CoS holds: not started, not routed; the OK starts it; work already running is not listed)
`- ACME-A4 [normal] {do}: **<title>**: <exact action you perform: where, what, link> (due <due>) (since YYYY-MM-DD)`
`- ACME-D3 [normal] {decide}: **<title>**: decide <question>, see decision queue (due <due>) (since YYYY-MM-DD)`

For example: `- ACME-A2 [high] {ok}: **Merge the login fix**: merge the login fix pull request once you approve (due 2026-01-16) (since 2026-01-14)`.

Due marker: every open line of "Waiting on the CEO" carries `(due <due>)` right before its `(since ...)` marker, separated by one space: the date by which the CEO should have answered or done it. `since` stays the date the item was added.
- `<due>` has one of four forms, as precise as the deadline really is: a day `YYYY-MM-DD` (`2026-01-16`), a month `YYYY-MM` (`2026-02`), a quarter `YYYY-Qn` with n from 1 to 4 (`2026-Q2`), or a year `YYYY` (`2026`). Never invent precision: "this quarter" is a quarter, not its last day.
- An item is due up to the last day of its period (`2026-02` until 28 February, `2026-Q2` until 30 June) and overdue from the next day.
- The CoS sets it on every new line. When the CEO named a deadline, use it. Otherwise infer one from the item and its urgency, loosely when unsure (for example: `high` this week as a day, `normal` this month, `low` this quarter); an item that waits on an outside date takes that date. Never ask the CEO only to fill it.
- When the CEO moves a deadline ("the contract can wait until March"), rewrite the marker. Do not move it on your own because the date passed: an overdue item stays overdue until it is done, dropped or the CEO moves it.
- A child has its own due date, at most its parent's. A `{wait}` parent carries the due date of its own ask, or the latest of its children when it only groups them.
- "Open decisions" lines do not carry it: the D line of "Waiting on the CEO" does.

Owner marker (optional, A lines only): an A line may end with `(since YYYY-MM-DD; by <owner>)`, as in `- ACME-A5 [normal] {ok}: **Fix the login bug**: approve the fix, then engineering prepares the pull request (due 2026-01-20) (since 2026-01-14; by engineering)`.
- `<owner>` is who carries the item out or prepares it: exactly a department id from `departments[].id` in `org.yaml`, or `cos` for the chief of staff. Lowercase, no spaces.
- Write it only when the owner is known from structured facts (the routing, the department that raised the item). Never guess it from free text; when unknown, omit it.
- D lines never carry it (their owner is on the card: `proposed_by` or `needs analysis by`). A `{wait}` parent line may carry it like any A line.
- When an item is re-routed, update the marker or drop it.
- Readers (tools, apps) treat a missing marker, or a value that is neither `cos` nor a known department id, as "no owner". Older lines without the marker stay valid; no migration is needed.
- The marker counts toward the 300-character line limit.

Stream marker (optional, A and D lines): an item may name its stream inside the since marker, `(since 2026-01-14; stream beta-launch)`, in any order with `by <owner>`. "Open decisions" lines do not carry it. Rules and the app version guard: `schemas/stream.md`, "Stream marker on an item".

The title and the text after it are in the chat language (see "Language of CEO-facing lines"); the code, `[urgency]`, `{kind}`, the `(due ...)` marker and the `(since ...)` marker (and its `; by <owner>` and `; stream <slug>` parts) stay literal.

### Titles

Every item has a title: a short name the CoS uses with the CEO instead of the code (the chat rules are in the hq's `CLAUDE.md` and `operating-model.md`).

- It goes right after the kind's colon (after `CODE: ` on an "Open decisions" line), in bold, followed by a colon: `**<title>**: `. A reader finds it with the pattern `^\*\*([^*:\n]{1,60})\*\*: ` on the text after `{kind}: ` (or after `CODE: `).
- 3 to 6 words, in `language.chat` of org.yaml (the rest of the line follows the same rule: "Language of CEO-facing lines"), plain words: no code, no record number, no `*`, no `:`. At most 60 characters.
- A decision card carries the same title in its `title` field (`schemas/decision-card.md`), and the card's D line in both sections repeats it exactly. Child items have titles too, in the same format.
- A title is optional for a reader: a line without one stays valid (a line written before titles existed). The migration that introduced titles added one to every existing line, so a line without one should not exist; if you find one, add its title. A skill that writes a new line always adds one.
- A title is not an identifier: two items may share words. The code stays the exact key in the files.

The kind, in braces right after the urgency, tells a reader (or a script, or a front-end) what the item needs from the CEO:

| Kind | Code | Meaning | The CEO says |
|---|---|---|---|
| `ok` | A | An approval: the CoS (or a department) carries out the action once the CEO says yes | "yes, merge it" (free words; the CoS matches them to one item) |
| `do` | A | A task only the CEO can perform (a click in a console, a signature, a command on their computer, an answer only they have) | "the listing is approved" or "done" (free words) |
| `decide` | D | A decision card in `company/decision-queue.md` | "option b for the beta price" (free words) |
| `wait` | A or D | A parent whose own ask is answered, or that only groups its children: nothing on this line needs the CEO | nothing; the line goes with its last child |

An explicit code ("approve ACME-A2") always works, but the CoS never asks the CEO to type one. Every line has exactly one kind. An A item is `ok` or `do`; a D item is `decide`; `wait` is only for a parent line, A or D, with at least one child (see "Parent and child items").

### Language of CEO-facing lines

The desktop app shows some hq lines straight to the CEO. These CEO-facing lines are written in `language.chat` of org.yaml. Every other file in the hq stays in `language.files`. When the two are the same, nothing changes. The CEO-facing lines are exactly these:

1. Pending lines: every line of "Waiting on the CEO", and every D line of "Open decisions" if the hq has that section, children included. The title and the description after it are in the chat language.
2. Decision cards in `company/decision-queue.md`: the `title` field and every text the CEO reads on the card, that is the question in the `## <CODE>: <question>` heading, Context, Options and Recommendation (`schemas/decision-card.md`).
3. Streams: in `streams/<slug>/stream.md` the `title`, `question`, `about`, `done_when` and `line` fields and the H1; the text of each event in `events.md`; the title, question, about and keywords in `streams/README.md` (`schemas/stream.md`). The CEO sees a stream's `title` and `line`; its `question` is internal and shown only in a proposal to open, split or correct it.
4. Topic cards in `company/threads/`: the `title` and the `line` field of each card (`schemas/threads.md`); the `line` is in the second person. The sentences of `company/threads/period-summaries.json` are chat language too and follow the same voice rule.

What stays literal and untranslated, in those lines too: codes (`ACME-A2`), `[urgency]`, `{kind}`, the `(due ...)` and `(since YYYY-MM-DD)` markers, paths, URLs, file names and command text; the field keys of a card (`title:`, `status:`, `proposed_by:`, ...) and their machine values; in a stream, the frontmatter keys and machine values, the section headings and the date and kind of each event.

Everything else (decision records, logs, briefs, notes, handoffs, `CLAUDE.md`, the todo file, documents) stays in `language.files`.

Policy exception: a company hq can pin a holding policy (`policy:` in org.yaml) whose `language.files` fixes the file language. Then the CEO-facing lines are written in the policy's `language.files` too, not in the chat language, unless the policy sets `language.ceo_lines: chat` (`schemas/policy.yaml`). The effective language comes from the policy when one is pinned, from `language.chat` otherwise.

Transition: new and edited lines are written in the effective language. The existing lines were rewritten once, by the update that introduced this rule (see its migration note), so a list is in one language. A reader still accepts a line in either language (for example in an hq not yet updated).

### Voice of CEO-facing lines

The CEO-facing lines (the same list as in "Language of CEO-facing lines") and every other text the CoS writes for the CEO to read (the weekly brief, the plain summary of an update) speak to the CEO directly, in the second person: "you asked for ...", "you decide ...", "your pending list", never "the CEO" in the third person. The `line` of a topic card (group 4) and each period summary follow it too: "You are leaning towards a flat price", "You launched the site". The reader is always the CEO. In a language with a formal and an informal "you" (Italian tu/Lei, French tu/vous, German du/Sie, Spanish tú/usted, ...), use the informal one, unless the CEO asked for the formal one. Other people stay in the third person, and so do departments and the CoS ("the CoS proposes" or "I propose" are both fine). Records not read by the CEO stay in the third person: decision records, logs, briefs and handoffs. When a card's text goes into a decision record (`record-decision`), it is rewritten in the third person ("the CEO asked") as well as translated into the file language. Transition: new and edited lines follow this rule; the update that introduced it rewrote the open cards and pending lines once (see its migration note). A reader accepts either form.

## Order of the list

The line order of "Waiting on the CEO" carries no meaning: write a new line where it is convenient. The CoS shows the items in the default order of `schemas/pending-order.md` (overdue first, then urgent, then the closest due date, then the oldest), or in the order the CEO set, kept in the optional `company/pending-order.md` (same schema). The CoS changes that order when the CEO asks, and shows the list in it.

## Parent and child items

One piece of work often breaks down into several asks, and one decision can open follow-ups. A top-level item can have child items, one level deep, so the list shows what belongs together and what blocks what.

```markdown
- ACME-A7 [high] {ok}: **Launch the beta**: launch the beta once the items below are done (due 2026-02) (since 2026-01-12)
  - ACME-A8 [normal] {ok}: **Store copy for the beta**: approve the store copy in docs/beta-copy.md (due 2026-01-20) (since 2026-01-12)
  - ACME-D5 [normal] {decide}: **Price for the beta**: decide the beta price, see decision queue (due 2026-01-31) (since 2026-01-13)
- ACME-D3 [normal] {wait}: **Pricing model**: decided (decision 0012); follow-ups below (due 2026-Q1) (since 2026-01-10)
  - ACME-A9 [low] {do}: **Update the store price**: update the price in the store console, Pricing > Edit (due 2026-Q1) (since 2026-01-15)
```

- A child line is indented by exactly two spaces and sits right under its parent or a sibling. It has the full line format (own code, urgency, kind, due and since dates). No grandchildren: a child is never a parent.
- Any top-level A or D item can be a parent; children can be A or D items. A D parent is the usual way to group the follow-ups a decision opens.
- Every item is answered on its own (by its title, its content or its code). Approving a parent never approves its children, and approving a child never approves its parent: gates stay per action.
- Children block their parent: the CoS carries out a parent's approved action only once all its children are done or dropped.
- Clearing a child removes only its line. When a parent's own ask is answered while children are still open, the parent line stays as the group's head: its kind becomes `{wait}` and its text says what was answered and when (for example `launch the beta: approved 2026-01-14, runs when the items below are done`). A decided D parent keeps its line the same way, with the decision record number, while it has open children; its card has left the decision queue and "Open decisions".
- A parent goes when its own ask is answered and its last child is gone: the CoS then carries out an approved parent action (citing the OK) and removes the line. A parent whose own ask is still open stays as an ordinary item once its children are gone.
- A new ask that belongs to an open item goes under it as a child. An existing item can move under a parent: it keeps its code and since date (and its due date, unless it is later than the parent's).
- Counting: a summary counts every line that asks something (kind `ok`, `do` or `decide`), children included; a `{wait}` line is a group, not an ask (for example "6 items, 2 groups"). When listing items, each child comes after its parent: `Launch the beta (Store copy for the beta, Price for the beta)`.
- `wait` is valid for an A or a D code, only on a top-level line that has at least one child.
- A stream's group: `scripts/streams.py` puts two or more items of one open stream under a generated `{wait}` parent whose text is empty, the one exception to the line format above: `- ACME-A9 [normal] {wait}: **Beta launch**: (due 2026-03) (since 2026-03-10)` (`schemas/stream.md`, "Groups in the waiting list"). The CoS never writes or edits one, nor adds a child under it by hand: write the item at top level, the script moves it. A grouped item that gets follow-ups of its own goes back to top level, with its children under it: no grandchildren.
- "Open decisions" stays flat (never indented).

## Codes

- `<ORG_ID>-A<n>` is an action for the CEO; `<ORG_ID>-D<n>` is a decision. Every decision card has its own D code.
- `<ORG_ID>-T<n>` is a task the CEO owns personally (reply to someone, chase an answer). T items live only in the optional `company/todo.md` (`schemas/todo.md`), with their own counter `next_todo` there; they never go in state.md, so "Waiting on the CEO" keeps only A and D items. A reader may show open T items next to them.
- Numbers are monotonic per org and never reused, even after an item is removed. The next numbers live in `next_action` and `next_decision`; increment them when a code is issued.
- Codes are internal keys: they stay unchanged in files, commits, issues and links, and are never shown as the only name of an item in chat (see "Titles").
- Urgency is `high`, `normal` or `low`.
- Remove an item as soon as it is done; do not keep a "done" log (history lives in git and decision records).

## Privacy

Sensitive detail (tax, personal legal, personal finance) stays out of state.md. Refer to it by pointer only.

## Minimal valid example

```markdown
---
schema: state/1
org_id: ACME
level: company
last_updated: 2026-01-15
framework_version: 0.9.0
next_action: 5
next_decision: 4
---

# State of the company

## Products and status
- Acme app: private beta, 40 testers (as of 2026-01-14)

## Key numbers
- Weekly active testers: 31 (source: analytics dashboard, as of 2026-01-14)
- Monthly burn: unknown (no source yet)

## Risks
- Single maintainer for the release process: a release stalls if unavailable; owner: cos

## Open decisions
- ACME-D3: **Price for the beta**: Adopt usage-based pricing for the beta? (since 2026-01-10; needs analysis by business) [escalate: holding]

## Waiting on the CEO
- ACME-A2 [high] {do}: **Approve the store listing**: Approve the store listing in the developer console, Listings > Draft > Approve (due 2026-01-16) (since 2026-01-13)
- ACME-A4 [normal] {ok}: **Merge the release**: approve merging the release pull request https://github.com/acme/app/pull/12 (due 2026-01) (since 2026-01-14)
- ACME-D3 [normal] {decide}: **Price for the beta**: decide pricing model for the beta, see decision queue (due 2026-Q1) (since 2026-01-10)
```

## Validation checklist

- Frontmatter has all seven fields; `schema` is `state/1`; `org_id` and `level` match org.yaml.
- `last_updated` is a valid date and not in the future.
- The five H2 headings exist, spelled exactly, in the stated order, with no extra H2.
- No section is empty: use `- none`.
- Every code starts with `<org_id>-A` or `<org_id>-D` followed by an integer; no code is below the `next_*` counters' history (all issued numbers are less than `next_action` / `next_decision`).
- A title, where present, follows the pattern of "Titles" (`**<title>**: ` right after the kind's colon; 3 to 6 words; at most 60 characters; no `*` or `:`); a D line repeats its card's title. A line without a title is valid.
- Every line in Waiting on the CEO has a kind: `{ok}` or `{do}` for an A code, `{decide}` for a D code, `{wait}` for a parent of either code (`scripts/check-boot-set.sh` in the plugin reports the lines that do not).
- Child lines are indented by exactly two spaces, follow a top-level item, never carry `{wait}` and have no children of their own; every `{wait}` line has at least one child (`scripts/check-boot-set.sh` in the plugin reports the lines that do not).
- A due marker, where present, is `(due <due>)` in one of the four forms of "Due marker", one space before `(since ...)` (`scripts/check-boot-set.sh` in the plugin reports a malformed one). A line without one is valid.
- No code appears twice within a section; no code is ever reused for a different item.
- Every open card in decision-queue.md has one line in Open decisions and one D line in Waiting on the CEO; every D line points to a card, except a `{wait}` D line, which names its decision record instead.
- "Open decisions" lines are never indented.
- Every Key numbers line has a source and date, or says `unknown (no source yet)`.
- Every dated item uses `YYYY-MM-DD`.
- The text of a pending line may be in `language.chat` or in `language.files`; a reader accepts both ("Language of CEO-facing lines").
- A stream marker, where present, follows `schemas/stream.md`, "Stream marker on an item".
- No sensitive tax, personal legal or personal finance detail appears.
