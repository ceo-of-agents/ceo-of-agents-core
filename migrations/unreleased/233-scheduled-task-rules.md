# Unreleased: rules for scheduled tasks

A scheduled task in your Claude account now has a record in the hq (`company/scheduled/<slug>.md`, `scheduled/1`), fixed instructions and a short report at the end of each run. The chief of staff writes down results in its own words, asks before it collects them, and pauses the recorded tasks when an org is closed.

Why: a task works when nobody is watching, so what it does must be written down, and what it brings back must not turn into rules or approvals.

No schema version changes: `org.yaml` stays `org/5` and `company/state.md` stays `state/1`; `scheduled/1` is new and optional.

No folder is created: `company/scheduled/` appears with the first task. A task you already have in your Claude account is recorded only when you ask.

## The text

`operating-model.md`, section "Rhythms (on demand only)". If the section already mentions `schemas/scheduled.md`, leave it. Otherwise add at the end of its first paragraph:

```
How a task is recorded, what each run reports and how results are collected: `schemas/scheduled.md` in the plugin.
```

Plain summary for the CEO: "Scheduled tasks are now written down in this folder, each run ends with a short report, and I ask before collecting the results. Closing the org pauses them."

## Check after applying

- `operating-model.md` mentions `schemas/scheduled.md` once, in "Rhythms (on demand only)".
- No `company/scheduled/` folder was created and no scheduled task was changed.
