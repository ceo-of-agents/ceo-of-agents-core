# Unreleased: department shell guard

Non-advisory departments now carry a hook that checks their own shell commands. It lets git, gh, tests, builds and single spot checks through, and blocks file writes and bulk reading, telling the department to hand that work to its `<agent>-worker` or `<agent>-reader`. The hook script ships in the plugin and is copied into the hq.

Why: a department runs on the top model and should orchestrate. The rule in its agent file was followed only on its own, so file writes and `cat` or `find` sweeps still ran on the most expensive model.

No schema version changes: `org/5` stays. `org.yaml` is not changed. Advisory departments, departments with `from_catalog: own` and the `<agent>-reader` and `<agent>-worker` files are not changed.

Plain summary for the CEO: "Your departments now hand file changes and bulk reading to their helpers instead of doing them on the most expensive model."

## 1. Copy the guard script

Copy `${CLAUDE_PLUGIN_ROOT}/scripts/department-bash-guard.py` to `.claude/hooks/department-bash-guard.py` in the hq. Create the folder if it is missing. Overwrite an existing copy: the plugin owns this file.

## 2. Add the hook to each non-advisory department agent file

For each department in `org.yaml` that is not `from_catalog: own` and whose agent file `.claude/agents/<agent>.md` has `Agent(` in its `tools:` line (a catalog department, a custom one or an adapted one; advisory departments have none), edit the frontmatter. If the frontmatter already contains the exact block, skip it silently. If it contains a `department-bash-guard.py` command line without `|| exit 1`, replace that one line with the new one. Otherwise insert this block right after the `model:` line, keeping every other key (`skills:`, `disallowedTools` and so on) as it is. If there is no `model:` line, insert the block just before the closing `---`.

```
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-bash-guard.py" || python "${CLAUDE_PROJECT_DIR}/.claude/hooks/department-bash-guard.py" || exit 1'
          timeout: 10
```

Never touch the `<agent>-reader` and `<agent>-worker` files. Keep the block when the agent file is edited later.

## 3. Reword the "no hooks" statements

`CLAUDE.md`, section "Session start": replace the fragment `runs nothing on a schedule and adds no hooks:` with `runs nothing on a schedule or in the background (its one hook only checks a department's own shell commands):`.

`operating-model.md`, section "Rhythms (on demand only)": replace the fragment `No scheduled automation, no hooks: the framework runs nothing unless` with `No scheduled automation and no background process; the only hook is the guard on a department agent's own shell commands, which runs only while that agent works. The framework runs nothing unless`.

## 4. Spawning limits

`operating-model.md`, section "Spawning limits": after the paragraph that ends `so a dispatched department keeps to it on its own.`, add this paragraph:

```text
Every non-advisory department agent also carries a `PreToolUse` hook that runs `.claude/hooks/department-bash-guard.py` on its own Bash or PowerShell calls. It allows git, gh, tests, builds and single spot checks, and blocks file writes (`sed -i`, heredocs, redirects to files, `rm`, `mv`, `cp`) and sweeps (`find`, recursive `grep`, `cat` of several files), telling the department to hand the work to its `<agent>-worker` or `<agent>-reader`. If Python is missing or the check fails, the command runs. Broad `Read` use is not limited by a hook: a hook sees one call at a time and keeps no count across calls, a counter would need a state file per session and agent, which is fragile, and single reads are needed to verify a worker's diff; the Bash guard already closes the `cat` and `find` bypass. The rule in the agent file still applies.
```

Apply the sections above in order, all in one commit. In the hq the template placeholders are already rendered, so each edit names a fragment without placeholders. Where a fragment is not found exactly (the CEO edited that part), do not guess: show the CEO the current text and the intended result, and ask. If an edit's new text is already present (the hq was partly migrated before, or this is a second run), skip that edit silently, without asking: ask only when neither the old nor the new text is found.

Project hooks run only after the workspace trust prompt is accepted for the hq folder. Python 3 is needed for the check to run: without it every command is allowed.

## Check after applying

- Each non-advisory department agent file (not `own`) has exactly one `department-bash-guard.py` hooks block in its frontmatter, and the frontmatter still parses as YAML.
- `.claude/hooks/department-bash-guard.py` exists.
- Advisory, own, reader and worker agent files have no `hooks:`.
- Running this migration a second time changes nothing.
