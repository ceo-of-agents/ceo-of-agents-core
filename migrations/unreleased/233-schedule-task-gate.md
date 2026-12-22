# Unreleased: an approval gate for scheduled tasks

A new approval gate action, `schedule-task` (tier `ok`): the chief of staff needs your explicit OK to create a scheduled task in your Claude account or to widen one (more connectors, a new place to write, more knowledge of the org, a more frequent schedule, changed instructions). Pausing, narrowing or deleting a task needs only your request. An approval covers that one task as described, and a scheduled run never counts as your OK. The framework still schedules nothing by itself.

Why: a scheduled task keeps working when nobody is watching, so starting one, or giving it more, is a decision for you.

No schema version changes: `org.yaml` stays `org/5` and `policy/1` stays (the new action id is additive). Tier `ok` is the strictest, so adding it loosens nothing. A closed org is not migrated (`hq-version` stops there); it gets these edits if it is reopened and updated.

## The gate

In `org.yaml`, `gates:`: if `schedule-task` is already in `free`, `notice` or `ok`, leave the lists as they are. Otherwise append `schedule-task` at the end of the `ok` list. Change no other action, also when the org moved some from the default table.

`CLAUDE.md`, section "Approval gates", the table: if `schedule-task` is already in a row, leave the table. Otherwise add `` `schedule-task` `` at the end of the "Action ids" cell of the `ok` row (if the cell says `none`, replace it).

A holding's `policy.yaml` needs no change: an action it does not list adds no restriction, and each company's own tier applies. Leave the policies repo as it is.

## The permission rule

Run "Write the rules" (`gates/permissions.md`). With `schedule-task` in `ok`, `permissions.ask` of `.claude/settings.json` gets `RemoteTrigger`, once; with `free` or `notice` it gets no rule. A `RemoteTrigger` already in `permissions.deny` stays.

## The texts

`CLAUDE.md`, section "Session start (always)". Replace `To change a scheduled task the CEO set up in their Claude app, see` with `To create or change a scheduled task for the CEO, see`.

`operating-model.md`, section "Rhythms (on demand only)". Replace `No scheduled automation and no background process;` with `No scheduled automation of its own and no background process;`. Then replace `A scheduled task you set up in your Claude app is yours: ask the CoS to change it and` with:

```
A scheduled task in your Claude account exists only because you asked for it. Creating one, or widening one (more connectors, a new place to write, more knowledge of this org, more often, changed instructions), is `schedule-task` in the approval gates: by default the CoS needs your OK, for that one task as described. Pausing, narrowing or deleting one needs only your request. A scheduled run never counts as your OK. Ask the CoS to change a task and
```

If `schedule-task` is in `free` or `notice` in this org, write `your gates set whether the CoS needs your OK` in place of `by default the CoS needs your OK, for that one task as described`.

Plain summary for the CEO: "Before I set up a scheduled task, or give one more reach, I now ask for your OK. Pausing, reducing or deleting one I do as soon as you ask."

## Check after applying

- `schedule-task` is in exactly one list under `gates:` in `org.yaml`, and once in the gates table of `CLAUDE.md`.
- With `schedule-task` in `ok`, `permissions.ask` in `.claude/settings.json` holds `RemoteTrigger` once; otherwise no `ask` rule for it.
- `operating-model.md` mentions `schedule-task` in "Rhythms (on demand only)".
