# Unreleased: complete rules for scheduled tasks

A scheduled task never uses connectors of another account, a new source to read counts as widening it, and you can withdraw your OK at any time. A task's record can say why the task exists, and the rules now describe tasks that the desktop app lets open the org's files.

No schema version changes: `scheduled/1` only gains an optional field (`why`) and allowed values (`knows: org`, `approval: created in the app` or `withdrawn YYYY-MM-DD`). Records already written stay as they are, the app's included.

## The new rules in `operating-model.md`

In `operating-model.md`, section "Rhythms (on demand only)", add this paragraph after the paragraph that starts "No scheduled automation of its own", with one blank line before and after it. Skip it if it is already there.

```
A new source to read also counts as widening a task. A task never uses connectors of another account, only those of this org's accounts. You can withdraw your OK for a task at any time, in plain words: the CoS pauses the task at once and it starts again only with a new OK.
```

Plain summary for the CEO: "Your scheduled tasks only use your own accounts, and you can take back your OK whenever you like: the task is paused right away."

## Check after applying

- The new paragraph appears once in `operating-model.md`, in "Rhythms (on demand only)".
- No record in `company/scheduled/` was changed.
- Applying these steps a second time changes nothing.
