# Unreleased: the report of a scheduled run comes first

A scheduled run now writes its short report at the start of its final message, and any longer report below it, so the report can still be read from the run's log.

Why: the log puts a message on one line and cuts its end, so a report at the end was not readable there.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1` and `scheduled/1` is unchanged.

No file of the hq changes: tasks already created keep their instructions, and a report at the end stays valid.

Plain summary for the CEO: "New scheduled tasks put their short report first, so I can read it more reliably."

## Check after applying

- No file in `company/scheduled/` was changed by this step.
