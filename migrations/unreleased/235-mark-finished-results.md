# Unreleased: mark finished results in the answer

An agent now marks a finished result file in its answer: a link in an app that names `coa:result`, and the title followed by the path in every other session.

Why: the CEO then sees what is ready and where it is, and a front end can offer to open it. The format is in the plugin's `schemas/results.md`. It is new and optional, so there is nothing to convert.

No schema version changes: `org.yaml` stays `org/5` and `company/state.md` stays `state/1`.

Plain summary for the CEO: "When a file you asked for is ready, I now name it and say where it is."

## Edits

These edits replace whole bullets, not fragments. An hq may hold older wording, so find each bullet by its section heading and by how it starts, and take the new one from the plugin's template with the hq's org id in place of `{{ORG_ID}}`. Keep a bullet that carries the CEO's own words as it is, and tell the CEO in one line which one was kept and what it lacks. Older template wording is not the CEO's own words. A bullet that is already the new one is skipped.

1. `operating-model.md`, "## Titles and links in chat": add the bullet that starts `- **Finished results.**` from `${CLAUDE_PLUGIN_ROOT}/templates/instance/operating-model.md`, right after the bullet that starts `- **Terminal session.**`. Check that this section says that codes and record numbers stay unchanged in files, commits, issues and links. If it does not, add that sentence at the end of its first paragraph: "Codes and record numbers stay unchanged in files, commits, issues and links."
2. `CLAUDE.md`, "## How to talk to the CEO": replace the bullet that starts `- Name items by title` with the one that starts the same way in `${CLAUDE_PLUGIN_ROOT}/templates/instance/CLAUDE.md`. The old bullet may hold wording such as "(no such line)".
3. Same section: replace the bullet that starts `- Give context when naming a thing` with the template bullet that starts `- Say what a thing is and where`.
4. Same section: replace the bullet that starts "- Follow `ceo.profile`" with the one that starts the same way in the template.

## Check after applying

- `operating-model.md`, "Titles and links in chat", has the "Finished results" bullet and says that codes and record numbers stay unchanged.
- The "Name items by title" bullet of `CLAUDE.md` names `coa:result`, unless the CEO's own bullet was kept.
- `CLAUDE.md` did not grow: compare `wc -c CLAUDE.md` before and after the edits, unless a bullet of the CEO's own was kept.
