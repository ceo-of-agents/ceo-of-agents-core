# Schema: company/pending-order.md (`pending-order/1`)

An optional, hand-set order for the CEO's pending list: the open items of "Waiting on the CEO" in `company/state.md` (A and D items) and, when the CoS shows them next to those, the open items of `company/todo.md` (T items). Without this file the CoS shows the list in the default order below. With it, the CoS shows the items it names first, in its order, and every other item follows in the default order.

The file is opt-in. An hq without `company/pending-order.md` behaves as before: nothing creates it until the CEO, through the chief of staff (CoS), asks to move an item. It is not in the boot set (`schemas/boot-set.md`): the session start does not read it. Owner: the CoS. Departments never edit it.

## Default order

The CoS shows the top-level items in this order, each rule breaking the ties of the one before:

1. Overdue items first (`schemas/state.md`, "Due marker"), the most overdue (the earliest end of its due period) at the top, whatever their urgency.
2. Then the urgent items: `high` before `normal`, `low` and no urgency.
3. Then the closest due date first, compared by the last day of the due period (`2026-02` counts as 28 February). An item without a valid due marker comes after the dated ones.
4. Then the oldest `since` first; an item without one comes last.
5. Then the order of the files: `state.md` before `todo.md`, each in line order.

Children never take part: each child stays right under its parent, in the order of the file (`schemas/state.md`, "Parent and child items"). So a group sits where its parent is.

## Frontmatter (both fields required)

| Field | Type | Rule |
|---|---|---|
| `schema` | string | Exactly `pending-order/1` |
| `last_updated` | date | `YYYY-MM-DD`; updated whenever a line is added, moved or removed |

## Body

Optional H1 title line `# Order of the pending list` directly after the frontmatter. Then one line per ranked item, the first line at the top of the list:

`- <CODE>`
`- <CODE> (by <who>)`

- `<CODE>` is the code of an open top-level item: `<ORG_ID>-A<n>` or `<ORG_ID>-D<n>` from "Waiting on the CEO", or `<ORG_ID>-T<n>` from the Open section of `company/todo.md`. Never a child's code. Each code at most once.
- `(by <who>)` is optional. It says who chose this place: `ceo` or `cos` (the CoS's own choice). Absent means `cos`.
- No other text: no titles, no comments. The file holds codes only, so it never needs translating and stays small.

For example:

```markdown
---
schema: pending-order/1
last_updated: 2026-01-15
---

# Order of the pending list

- ACME-T3 (by ceo)
- ACME-A7 (by cos)
- ACME-D5
```

## How the CoS uses it

- Take the codes in file order. Skip a code that is not an open top-level item (done, dropped, a child, a typo) and a repeated code: they are not errors.
- The items found come first, in the file's order. Every other item follows in the default order.
- If the CoS cannot read the file (missing, unreadable frontmatter, wrong `schema`), it uses the default order for every item.

## How the CoS changes it

The CoS writes the file in a normal hq commit, never in the same turn as an unrelated change it has not told the CEO about.

- **The CEO moves an item** ("put the vendor contract first", "the beta launch can go to the bottom", "move the price decision above the store copy"): take the list as it is shown now, move the item, and write the shown order, from the top down to the lowest place that changed, into the file. Mark each item the CEO moved `(by ceo)`; keep the `by` of the other lines. The CoS never moves an item marked `(by ceo)` for its own reasons. Items below the lowest changed place stay out of the file and keep the default order. Confirm in one line with titles, never codes.
- **Back to the default order** ("sort it the usual way again", "reset the order"): delete the file. To release one item, delete its line.
- **An item leaves the list** (done, dropped, promoted to the other file as a new code, moved under a parent): delete its line in the same commit. Delete the file when its last line goes.
- **A new item** is not added to the file: it shows after the ranked items, in the default order. When that puts an urgent item (`high`, or overdue) below the ranked ones, say so in one line in the status and offer to move it up.

When `scripts/streams.py` groups a stream's items (`schemas/stream.md`, "Groups in the waiting list"), it also updates this file: the head takes the place of its first ranked child, and the children of a dissolved head take its place.

## Holdings

The portfolio brief of a holding keeps its own order across orgs; it does not read this file.

## Validation checklist

- Frontmatter has both fields; `schema` is `pending-order/1`; `last_updated` is a valid date and not in the future.
- Every body line after the optional H1 matches `^- [A-Z][A-Z0-9]{1,7}-[ADT][0-9]+( \(by (ceo|cos)\))?$`.
- No code appears twice. Every code is an open top-level item of `company/state.md` "Waiting on the CEO" or of `company/todo.md` Open (a stale code is tolerated, but the CoS removes it at the next write).
- Every `by` value is `ceo` or `cos`.
