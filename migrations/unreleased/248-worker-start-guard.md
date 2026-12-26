# Unreleased: department worker starts

A department dispatched as a sub-agent now starts its workers in the foreground, through a second hook in its agent file, so it cannot hand back while a worker it started still works. The hook script ships in the plugin and is copied into the hq.

Why: a background worker is not stopped when the department hands back. It keeps writing later and nobody reviews what it wrote. A direct session is unchanged, because it stays open and receives the result.

No schema version changes: `org/5` stays. No other key of `org.yaml` changes. Advisory departments, departments with `from_catalog: own` and the `<agent>-reader` and `<agent>-worker` files are not changed.

## 1. Copy the guard script

Only when at least one department qualifies (section 2): copy `${CLAUDE_PLUGIN_ROOT}/scripts/department-worker-guard.py` to `.claude/hooks/department-worker-guard.py` in the hq. Create the folder if it is missing. Overwrite an existing copy: the plugin owns this file.

## 2. Add the hook to each non-advisory department agent file

For each department in `org.yaml` that is not `from_catalog: own` and whose agent file `.claude/agents/<agent>.md` has `Agent(` in its `tools:` line, edit the frontmatter. If it already has a `department-worker-guard.py` command line, skip the file. Otherwise add this item to the `PreToolUse:` list, right after the item that runs `department-bash-guard.py`:

```
    - matcher: "Agent|Task"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py" || python "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py" || exit 1'
          timeout: 10
```

If the frontmatter has no `hooks:` block, insert this whole block right after the `model:` line, or just before the closing `---` when there is no `model:` line. If it has a `hooks:` block without the Bash guard item, add the item to its `PreToolUse:` list (create that list under `hooks:` if it is missing), keeping every other entry.

```
hooks:
  PreToolUse:
    - matcher: "Agent|Task"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py" || python "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-worker-guard.py" || exit 1'
          timeout: 10
```

Never touch the `<agent>-reader` and `<agent>-worker` files.

## 3. Reword `CLAUDE.md`

Section "Session start": replace the fragment `(its hooks only check a department's own shell commands and keep` with `(its hooks only check a department's own calls and keep`.

## 4. Spawning limits

`operating-model.md`, section "Spawning limits": after the paragraph that starts ``Every non-advisory department agent also carries a `PreToolUse` hook``, add this paragraph. Skip it when the hq has no such section (no departments).

```text
A second hook, `.claude/hooks/department-worker-guard.py`, acts when a department was dispatched as a sub-agent: it turns a background start of a worker into a foreground one, so the department has the result before it hands back. Several workers started in one message still run side by side. It never refuses a start. A direct session is unchanged, because it stays open and receives the result. The cost: the department cannot go on with its own work while a worker runs. A worker that stops making progress is ended by Claude Code (by default after 10 minutes) and the department goes on. If Python is missing, the check fails or a front end moves the worker to the background, the rule below still applies.
```

## 5. Rhythms

`operating-model.md`, section "Rhythms (on demand only)": replace the fragment `the hooks are the guard on a department agent's own shell commands, which runs only while that agent works` with `the hooks are two guards on a department agent's own shell commands and worker starts, which run only while that agent works`.

Project hooks run only after the workspace trust prompt is accepted for the hq folder. Python 3 is needed for the hook to run: without it every start goes through unchanged.

Plain summary for the CEO: "Your departments now wait for their helpers to finish before they report back."

## Check after applying

- Each non-advisory department agent file (not `own`) with `Agent(` in its tools has exactly one `department-worker-guard.py` command line, under `PreToolUse:`, and the frontmatter still parses as YAML.
- `.claude/hooks/department-worker-guard.py` exists when at least one such department exists.
- Advisory, own, reader and worker agent files have no `department-worker-guard.py` line.
- `CLAUDE.md` did not grow.
- Applying these edits a second time changes nothing.
