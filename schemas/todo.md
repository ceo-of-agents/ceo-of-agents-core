# Schema: company/todo.md (`todo/1`)

An optional list of the work the CEO owns personally: reply to someone, follow up on a review, chase an answer. It is not the pending list. "Waiting on the CEO" in `company/state.md` holds what the org needs from the CEO (A and D items); this file holds what the CEO has to do on their own account (T items). A reader, such as a front-end, may show both side by side.

The file is opt-in. An hq without `company/todo.md` behaves as before: nothing reads it, nothing creates it, and no check reports its absence. The chief of staff (CoS) creates it from `templates/instance/company/todo.md` the first time the CEO asks to track a task. Owner: the CoS. Departments never edit it; they report in a handoff.

It is not in the boot set (`schemas/boot-set.md`): the session start does not read it, so it costs nothing until it is needed.

## Frontmatter (three fields required, one optional)

| Field | Type | Rule |
|---|---|---|
| `schema` | string | Exactly `todo/1` |
| `last_updated` | date | `YYYY-MM-DD`; updated whenever a line is added, changed or moved |
| `next_todo` | integer | Next unused `T` number (starts at 1) |
| `categories` | list of strings | Optional. The CEO's category names, without `#`, in the order the grouped view shows them. Added the first time the CEO uses a category |

## Body

Optional H1 title line `# CEO todo list` directly after the frontmatter. Then exactly these H2 headings, in this order, none missing, none added:

1. `## Open`
2. `## Done (last 7 days)`

An empty section body is the single line `- none`.

## Line formats

Open:
`- ACME-T3 [high]: **<title>**: <task> (due <due>) (since YYYY-MM-DD)`
`- ACME-T3 [high]: **<title>**: <task>. Status: <where it stands> (due <due>) (since YYYY-MM-DD)`

Open child (under a parent task):
`  - ACME-T6 [normal]: **<title>**: <task> (due <due>) (since YYYY-MM-DD)`

Done:
`- ACME-T2 [normal]: **<title>**: <task> (done YYYY-MM-DD)`

- **Title (optional).** Same form and rules as in `schemas/state.md`, "Titles": `**<title>**: ` right after the code and urgency, 3 to 6 words in `language.chat`, at most 60 characters, no `*` or `:`. A line without a title stays valid for a reader (an hq not yet migrated); the migration that introduced titles added one to every open line, and a new line always has one. The category tag and `Status:` follow the task text as before.
- A child line is indented by exactly two spaces under its parent or a sibling, one level only: a child has no children. Children exist only in Open; Done is flat.

- **Category (optional).** A category is one `#tag` at the end of the task text, before `. Status:` if present, otherwise before the dates: `- ACME-T3 [high]: Review the vendor contract #admin. Status: waiting on Legal (due 2026-01-20) (since 2026-01-10)`. At most one tag per line; lowercase letters, digits and hyphens only. An untagged line is valid. A child without a tag belongs to its parent's category. Done lines keep their tag.
- The task is one plain sentence: what the CEO does, with the person, place or link it needs.
- `Status:` is optional. It says where the task stands in a few words (for example `waiting on Legal`, `draft sent`), and is rewritten, not appended to, when it changes.
- `due` is the date by which the CEO wants the task done; `since` is the date the item was added; `done` is the date the CEO finished it.
- **Due date.** Every Open line carries `(due <due>)` right before `(since ...)`, separated by one space. Its four forms (day `YYYY-MM-DD`, month `YYYY-MM`, quarter `YYYY-Qn`, year `YYYY`), when an item is overdue, and how the CoS sets and moves it are those of the due marker in `schemas/state.md` ("Due marker"). A task the CEO adds with a deadline ("by Friday", "before the board in March") takes it; otherwise the CoS infers one, loosely when unsure. A child's due date is at most its parent's. Done lines drop it.
- Every line stays at most 300 characters. A task that needs more keeps one line and links a note.
- T lines carry no kind in braces: a T item is always the CEO's own work.

## Categories

Categories let the CEO read the list as a board grouped by type (for example `admin`, `people`, `follow-up`). They are opt-in: a file without `categories` and without tags stays valid and needs no migration.

- The CEO defines the set. The first time the CEO asks for categories, the CoS suggests a short default set (`admin`, `people`, `follow-up`), the CEO edits it, and the CoS writes it to `categories`. A new tag the CEO uses is added to `categories`.
- When adding a task to a file that has `categories`, the CoS infers the tag from the task, and asks one short question only if it is unclear. Without `categories`, it adds no tag.
- **Grouped view.** On request ("show my todo by category"), the CoS shows the Open items grouped under each category in the order of `categories`, children with their parent, untagged items last under "Other". The file itself stays a flat list: no extra headings in it.

## Codes

- `<ORG_ID>-T<n>`: a task the CEO owns. Numbers are monotonic per org and never reused, even after an item is removed, like A and D codes (`schemas/state.md`). The next number lives in `next_todo`; increment it when a code is issued.
- Urgency is `high`, `normal` or `low`.
- T codes never go in `company/state.md`, and A or D codes never go in this file.

## Lifecycle

- **Add.** When the CEO names a task they will do themselves, add an Open line with the next code, its `due` and today's `since`, increment `next_todo`, set `last_updated`. A task that is part of an open task goes under it as a child.
- **Update.** When the CEO reports progress, rewrite its `Status:`. When the CEO moves the deadline, rewrite its `due`.
- **Done.** When the CEO says the task is done ("the vendor contract is reviewed", or its code), move its line to `## Done (last 7 days)`, drop the `Status:` and the `(due ...)` marker, and replace `(since ...)` with `(done YYYY-MM-DD)`. A done child moves there as a top-level line. A parent moves to Done only when it has no open children; if the CEO says a parent is done while children are open, ask once whether those are done too or dropped.
- **Prune.** Whenever the file is edited, delete Done lines whose `done` date is more than 7 days before today. Git history keeps them.
- **Drop.** A task the CEO no longer wants is deleted from Open without moving to Done. Dropping a parent while children are open follows the same rule as Done: ask once whether the children are done too or dropped.
- **Promote.** A task that turns out to need the org (an approval, a decision) becomes an A or D item in `company/state.md` with its own new code, and its T line is deleted.
- **Order.** The CoS shows T items next to the pending list and orders them together, by the default order of `schemas/pending-order.md` or by the order the CEO set in `company/pending-order.md`. T codes may appear in that file; when a T item leaves Open (done, dropped, promoted), delete its line there in the same commit.

## Minimal valid example

```markdown
---
schema: todo/1
last_updated: 2026-01-15
next_todo: 5
categories: [admin, people]
---

# CEO todo list

## Open
- ACME-T3 [high]: **Review the vendor contract**: Review the vendor contract #admin. Status: waiting on Legal (due 2026-01-20) (since 2026-01-10)
- ACME-T4 [normal]: **Reply to the beta tester**: Reply to the beta tester about the export bug #people (due 2026-01) (since 2026-01-14)

## Done (last 7 days)
- ACME-T2 [low]: **Renew the domain**: Renew the domain (done 2026-01-12)
```

## Validation checklist

- Frontmatter has the three required fields; `schema` is `todo/1`. `categories`, when present, is a list of names without `#`.
- The two H2 headings exist, spelled exactly, in the stated order, with no extra H2.
- No section is empty: use `- none`.
- Every Open line follows `- <ORG_ID>-T<n> [high|normal|low]: [**<title>**: ]<task> (due <due>) (since YYYY-MM-DD)`, with an optional one `#tag` at the end of the task and an optional `. Status: <status>` before the dates; a line without the due marker is still accepted, a malformed one is not; every Done line ends with `(done YYYY-MM-DD)`. `scripts/check-boot-set.sh` in the plugin reports the lines that do not, when the file exists.
- A child line (two spaces, `- `, the same format with `since`) sits only in Open, right under a top-level Open item; an orphan child, any other indentation and any indented line in Done are reported by the script. T items have no kinds, so there is no `wait` here.
- Every `#tag` is lowercase letters, digits and hyphens, at most one per line, and listed in `categories`.
- Every T number is less than `next_todo`, and no code appears twice in the file.

The script checks only the item lines of the two sections (code, urgency, text, the `since` or `done` date, the form of a `due` marker when present, and the two-space indent of a child under a top-level Open item). It does not check the tags (a tag is part of the task text). It does not check the frontmatter, `categories`, the headings and their order, `- none` in an empty section, the 300-character line limit, the numbers against `next_todo`, or duplicate codes: the CoS keeps those by the rules above.
