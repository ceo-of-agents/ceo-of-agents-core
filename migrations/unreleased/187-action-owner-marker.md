# Unreleased: optional owner marker on action lines

The pending list gains an optional owner marker on action (A) lines: `(since YYYY-MM-DD; by <owner>)`, where `<owner>` is a department id or `cos`. The schema `schemas/state.md` documents it and the skills that write A lines add it when the owner is known. No hq edits are required: existing lines without the marker stay valid.

Schema: `state/1` stays unchanged (the marker is optional and older lines remain valid).

## Edits

None for the hq. The plugin changes `schemas/state.md` and the `intake`, `record-decision` and `hq-version` skills; the CoS reads them from the plugin, so nothing in the instance needs to change. No template changed.

## Summary for the CEO

Plain summary for the CEO: "Action items on your list can now name who carries them out, for example the engineering department; existing items stay as they are."

## Check after applying

- Lines in "Waiting on the CEO" with or without `; by <owner>` are both accepted.
