# Unreleased: remind to save unsaved records after compaction

After a compaction, the restore hook now also checks the hq with `git status` for uncommitted changes in `company/`, `decisions/`, `initiatives/` and `inbox/`. When there are some, it adds one short line to the restored context that names up to 10 of the files and says that the chief of staff records and commits them before anything else, while a department leaves them for the chief of staff and lists them in its handoff note. It adds nothing when the hq is clean, is not a git repository, git is missing or the check fails or takes more than 5 seconds.

Why: the summary and the re-read of `company/state.md` do not tell whether records were written but not saved before the compaction. Recording otherwise relies only on the same-turn rule.

No schema version changes: `org/5` stays. `org.yaml` and `.claude/settings.json` are not changed. Only the hook script copy in the hq is refreshed.

## Refresh the hook script

Copy `${CLAUDE_PLUGIN_ROOT}/scripts/compact-memory.py` to `.claude/hooks/compact-memory.py` in the hq. Overwrite the existing copy: the plugin owns this file. If the hq has no such file (compaction hooks never installed), skip this step.

Plain summary for the CEO: "After a session is compacted, the team now notices records that were written but not saved yet, and saves them first."

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` shows the new version
- `.claude/hooks/compact-memory.py` is identical to the plugin's `scripts/compact-memory.py`
