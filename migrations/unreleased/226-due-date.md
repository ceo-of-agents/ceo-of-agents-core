# Unreleased: a due date on every pending item and task

Every open line of "Waiting on the CEO" in `company/state.md` and of the Open section of `company/todo.md` now carries a due date, as a marker right before `(since ...)`: `(due 2026-01-20) (since 2026-01-14)`. The date can be a day (`YYYY-MM-DD`), a month (`YYYY-MM`), a quarter (`YYYY-Qn`) or a year (`YYYY`), as precise as the deadline really is; an item is overdue from the day after its period ends. The chief of staff sets it on every new line (the CEO's deadline, else its own estimate) and rewrites it only when the CEO moves the deadline. The weekly brief lists overdue items. `since` keeps its meaning, the date the item was added.

Why: the pending list showed only how old an item was, not when it had to be done, so the CEO could not tell what was late. A reader such as the desktop app can now show "due 20 Jan" and "3 days overdue".

No schema version changes: `state/1` and `todo/1` stay. The marker sits outside `(since ...)`, so a reader that knows only the older lines keeps reading them, and a line without the marker stays valid. `scripts/check-boot-set.sh` now reports a malformed due marker.

## Due rule in CLAUDE.md

`CLAUDE.md`, section on the pending list: in the line that gives the example pending line, replace the fragment `**<title>**: <action> (since YYYY-MM-DD)`.` with `**<title>**: <action> (due YYYY-MM-DD) (since YYYY-MM-DD)`.`, and add this line right after that line:

```markdown
- Every open line, T items included, has a due date: the CEO's deadline, else your estimate; a month (`YYYY-MM`), quarter (`YYYY-Qn`) or year is fine when that is all it is (plugin's `schemas/state.md`, "Due marker").
```

## Due dates on the open items

`company/state.md`, section "Waiting on the CEO": on every item line, children included, insert `(due <due>) ` right before `(since `, in the form of `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`, "Due marker". Lines of "Open decisions" do not change.

`company/todo.md`, only if the file exists: the same on every line of `## Open`, children included. Lines of `## Done (last 7 days)` do not change.

Pick each date the way the rule says: a deadline the item, its decision card, its note or its history in `company/log.md` names; otherwise an estimate from the item and its urgency, loose when unsure (for example: `high` within a week as a day, `normal` within the month, `low` this quarter). A child's date is at most its parent's; a `{wait}` parent takes its own ask's date, or the latest of its children's. Do not date an item in the past: an old item with no deadline gets a date from today. Show the CEO the list of items with the dates you picked, as part of the diff, so the CEO can change any of them before the commit. Keep every line at most 300 characters; if the marker would push a line over, shorten its text, not its title.

Plain summary for the CEO: "Every item on your list and every task on your todo list now has a due date, so you can see what is late; tell me any date you want to change."

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` shows the new version
- Every item line of "Waiting on the CEO", and of `## Open` in `company/todo.md` if present, has `(due <due>)` right before `(since `
- `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` reports 0 pending lines with a malformed due marker and no line over 300 characters
