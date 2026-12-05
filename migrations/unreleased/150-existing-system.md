# Unreleased: setup path for people who already have their own system

The setup wizard (`init-fleet`) now starts with a choice, "Start fresh" or "I already have a system". The second runs a read-only scan of the user's skills, agents, plugins, MCP server names, CLAUDE.md files and a notes folder (names, structure and counts only), tells the user before every step that may trigger a permission request, and ends in a mapping table the user confirms row by row: link, copy or leave, with nothing copied by default. The answers file gains an optional `existing` key (`true`, or `{notes_path: <absolute path>}`), so a front-end can pass the notes folder it picked with the system folder picker. A notes folder or CLAUDE.md the user links is kept in the git-ignored `accounts.local.yaml`, under `linked_paths`.

Why: users with a second brain had no guided way to bring it in; setup expected an empty folder.

No schema version changes (`setup-answers/1` stays: `existing` is optional) and no change to a generated hq: only the setup skill, the answers file schema, its checker, the README and the boot-set description of `accounts.local.yaml` changed. `.gitignore` already lists `accounts.local.yaml`, so no template changed.

Plain summary for the CEO: "Nothing changes in your org. Setup now has a path for people who already have their own notes, rules and tools."

## Edits

No edit is needed in an existing hq. If you later link your notes folder, add it to `accounts.local.yaml` (this computer only) as a `linked_paths` entry: `{kind: notes, label: <short name>, path: <absolute path>}`; never write the path in a tracked file.

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` matches the new version.
- `git status --short` does not list `accounts.local.yaml`.
