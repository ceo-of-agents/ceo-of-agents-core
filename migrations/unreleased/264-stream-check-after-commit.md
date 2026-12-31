# Unreleased: a warning after an hq commit when a stream outcome was not recorded

The chief of staff now gets a short warning after a commit in the hq that leaves a stream behind. A new hook (`PostToolUse` and `PostToolUseFailure` in `.claude/settings.json`, script `.claude/hooks/commit-stream-check.py`) compares what the commit changed with the streams: a topic card that names no stream or is newer than the line of its stream, a marked item closed with no event, a new decision record its stream does not point to. It never blocks or undoes a commit, and it does not report old files the commit did not touch. Every new or changed topic card now names its streams or `none`.

No schema version changes: `thread/2` and `stream/1` stay.

## Edits

### 1. Copy the hook script

Copy `${CLAUDE_PLUGIN_ROOT}/scripts/commit-stream-check.py` to `.claude/hooks/commit-stream-check.py` in the hq. Create the folder if it is missing. Overwrite an existing copy: the plugin owns this file. An hq without `streams/` gets it too: the hook stays silent there until the folder exists.

### 2. Add the two hooks to `.claude/settings.json`

Merge these two entries into the `hooks` key. Merge, never replace: keep every key and every hook the CEO already has, other hooks of `PostToolUse` and `PostToolUseFailure` included. If an entry is already there with exactly this command, change nothing. If a `commit-stream-check.py` entry is there with an older command, replace that command only. Never add a second entry.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py\" || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py\" || exit 0",
            "timeout": 30
          }
        ]
      }
    ],
    "PostToolUseFailure": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py\" || python \"${CLAUDE_PROJECT_DIR}/.claude/hooks/commit-stream-check.py\" || exit 0",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

Claude Code reads hooks when a session starts: if it does not reload them, the check works from the next session.

### 3. `CLAUDE.md`

The two edits together do not make `CLAUDE.md` longer, so an hq close to its size budget does not get worse.

In "## Session start (always)", replace

Old:

```text
(its hooks only check a department's own calls and keep the hq as memory when a session is compacted)
```

New:

```text
(its hooks only check calls and commits and keep the hq as memory on compaction)
```

In the bullet that starts "Streams (`streams/`)", replace

Old:

```text
a decision is recorded or work arrives, name the stream it helps answer, or none, from `streams/README.md` only; note the outcome in its `events.md` in the same commit.
```

New:

```text
a decision is recorded, a topic card changes or work arrives, name its stream, or none, from `streams/README.md`; note the outcome in its `events.md` in the same commit (a hook checks).
```

### 4. `operating-model.md`

In "## Rhythms (on demand only)", replace

Old:

```text
which run only while that agent works, and two that keep the hq as memory when Claude Code compacts a session (see "Compaction").
```

New:

```text
which run only while that agent works, two that keep the hq as memory when Claude Code compacts a session (see "Compaction"), and one that checks the streams after a commit in the hq (see "Streams").
```

In "## Streams", add this paragraph after the first one (the one that ends "They live in `streams/` (`streams` skill)."), with an empty line before it. If the paragraph is already there, change nothing.

New:

```text
Every new or changed topic card names its streams, or `none`. After each commit in the hq, a hook (`.claude/hooks/commit-stream-check.py`, on `PostToolUse` and `PostToolUseFailure`) compares what the commit changed with the streams and gives the CoS a short warning when an outcome looks unrecorded. It never blocks or undoes a commit. It says nothing to departments, nor about old files the commit did not touch, pulled work or other repos. It needs Python and the installed plugin; without them it stays silent. Two limits: dates are compared by day, so a second outcome on the same day can be missed, and work written only in `company/log.md` is not seen.
```

### 5. Old topic cards

Do not edit them. A card without a `streams` field stays valid until it is changed for another reason; it gets the field then.

Plain summary for the CEO: When a change is saved in your org and the outcome of one of your long-running subjects was not noted, your chief of staff now gets a reminder and fixes it with the next save; nothing is blocked and nothing old is touched.

## Check after applying

- `.claude/hooks/commit-stream-check.py` is identical to the plugin's `scripts/commit-stream-check.py`.
- `.claude/settings.json` parses as JSON and holds exactly one `commit-stream-check.py` hook under `PostToolUse` and one under `PostToolUseFailure`, each with the command and timeout above; every earlier key and hook is still there.
- `CLAUDE.md` says "a hook checks" in the streams bullet and is not longer than before; `operating-model.md` names the hook under "## Streams" once.
- No file in `company/threads/` changed.
- Applying this migration a second time changes no byte.
