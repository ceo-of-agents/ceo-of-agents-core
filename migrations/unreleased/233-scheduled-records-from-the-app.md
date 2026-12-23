# Unreleased: records of scheduled tasks written by the desktop app

The desktop app can now write the record of a scheduled task (`company/scheduled/<slug>.md`) when you add a task or keep a change there. The chief of staff commits it, and accepts the values the app uses for what it does not know.

Why: the rules named the chief of staff as the only writer and had no value for a task that existed before it was added.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1` and `scheduled/1` only gains allowed values.

No file of the hq changes: records already written stay valid.

Plain summary for the CEO: "Scheduled tasks you add in the desktop app are now saved in this folder's history with my next save."

## Check after applying

- No file in `company/scheduled/` was changed by this step.
