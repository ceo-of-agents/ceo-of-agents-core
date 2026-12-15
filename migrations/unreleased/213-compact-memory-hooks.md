# Unreleased: the hq stays the memory across compaction

Two hooks keep the hq as the memory when Claude Code compacts a session, automatically or with `/compact`. Before compaction, a `PreCompact` hook tells the summary to keep only the current ask, what is done and the next step, and to cite hq file paths for decisions, state and the pending list instead of paraphrasing them. After compaction, a `SessionStart` hook with the `compact` matcher adds the whole `company/state.md`, read from disk, as context. The hook script ships in the plugin and is copied into the hq.

Why: after a compaction the boot files read at session start survive only as a summary, which can drift from what the files say. The files on disk are the source of truth, so the summary should point to them and the state is read again from disk.

No schema version changes: `org/5` stays. `org.yaml` is not changed.

Plain summary for the CEO: "When a long session is compacted, the summary now points to your hq files and the current state is read again from disk, so nothing depends on the summary's memory."

## 1. Copy the script

Copy `${CLAUDE_PLUGIN_ROOT}/scripts/compact-memory.py` to `.claude/hooks/compact-memory.py` in the hq. Create the folder if it is missing. Overwrite an existing copy: the plugin owns this file.

## 2. Add the two hooks to `.claude/settings.json`

Merge, never replace. Read `.claude/settings.json` (create it as `{}` if it is missing) and keep every existing key (`permissions`, `attribution`, `enabledPlugins`, hooks of other events and other hooks of these events). Under the `hooks` key (create it if absent), for each of the two events below:

- If the event already has an entry whose command contains `compact-memory.py`, and that command is exactly the one below, change nothing. If the command differs (an older version), replace that one command line with the one below. Never add a second entry.
- Otherwise append the entry to the event's list, after any entries it already has.

```json
{
  "hooks": {
    "PreCompact": [
      {
        "matcher": "auto|manual",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py\" precompact || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py\" precompact || exit 1",
            "timeout": 10
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py\" restore || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/compact-memory.py\" restore || exit 1",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

The `|| exit 1` makes a missing script or missing Python a non-blocking error instead of exit code 2, so compaction and the session start are never blocked. Write the file back with the same indentation it had, and check that it still parses as JSON.

## 3. Reword the "no hooks" statements

`CLAUDE.md`, section "Session start": replace the fragment `(its one hook only checks a department's own shell commands)` with `(its hooks only check a department's own shell commands and keep the hq as memory when a session is compacted)`.

`operating-model.md`, section "Rhythms (on demand only)": replace the fragment `the only hook is the guard on a department agent's own shell commands, which runs only while that agent works.` with `the hooks are the guard on a department agent's own shell commands, which runs only while that agent works, and two that keep the hq as memory when Claude Code compacts a session (see "Compaction").`

If an hq has no department, its `CLAUDE.md` may still carry the older sentence `runs nothing on a schedule and adds no hooks:`: replace that fragment with `runs nothing on a schedule or in the background (its hooks only check a department's own shell commands and keep the hq as memory when a session is compacted):`.

## 4. Add the "Compaction" section

`operating-model.md`: if there is no `## Compaction` heading, add this section right before `## How decisions flow`:

```text
## Compaction

When Claude Code compacts a session, the history becomes a model-written summary. Two hooks in `.claude/settings.json` keep the hq as the memory: before compaction, `.claude/hooks/compact-memory.py precompact` tells the summary to keep only the current ask, what is done and the next step, and to cite hq file paths (`company/state.md`, `company/decision-queue.md`, `decisions/`, `inbox/`, `initiatives/`) instead of paraphrasing them; after it, `compact-memory.py restore` adds the whole `company/state.md` from disk as context (capped at 32 KiB). `CLAUDE.md` is reloaded by Claude Code itself. If Python is missing or a file is unreadable, nothing is added and compaction goes on.
```

Apply the sections above in order, all in one commit. In the hq the template placeholders are already rendered, so each edit names a fragment without placeholders. Where a fragment is not found exactly (the CEO edited that part), do not guess: show the CEO the current text and the intended result, and ask. If an edit's new text is already present (the hq was partly migrated before, or this is a second run), skip that edit silently, without asking: ask only when neither the old nor the new text is found.

Project hooks run only after the workspace trust prompt is accepted for the hq folder. Python 3 is needed: without it the hooks add nothing and compaction works as before.

## Check after applying

- `.claude/hooks/compact-memory.py` exists.
- `.claude/settings.json` parses as JSON, has the `PreCompact` and the `SessionStart` (matcher `compact`) entry with `compact-memory.py` exactly once each, and still has every key it had before.
- `CLAUDE.md` and `operating-model.md` no longer say that the framework adds no hooks or has only one hook, and `operating-model.md` has one `## Compaction` heading.
- Running this migration a second time changes nothing.
