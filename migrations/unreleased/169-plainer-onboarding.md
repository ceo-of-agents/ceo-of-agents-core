# Unreleased: plainer setup for first-time users

The setup wizard (`init-fleet`) is easier to follow for a first-time, non-technical user: it lists what is needed (Claude Code, Git, and an optional GitHub account) before the first question, asks for languages by name instead of a code, says that GitHub, remote and repo questions are optional, explains wrong answers with a suggested fix (a valid id derived from the typed one), words the first save in plain words, and says when a check cannot run on the computer.

Why: a first run by a user with no GitHub account and no git experience stalled on wording and requirements, not on the setup itself.

No schema version changes, and no change to a generated hq: only the setup skill changed, which an existing hq does not hold. The answers file format is unchanged: `language.chat` and `language.files` stay ISO codes.

Plain summary for the CEO: "Nothing changes in your org. The setup wizard is now clearer for people who run it for the first time."

## Edits

No edit is needed in an existing hq.

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` matches the new version.
