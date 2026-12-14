# Unreleased: departments wait for their workers

Departments now run their workers in the foreground and never end a run while a worker they started is still running. If a department must stop early, it says what is done, names every worker still running and where it writes, and says how to resume. Before re-dispatching unfinished work, the chief of staff checks for running workers and uncommitted changes first.

No schema change. `org/5` and the other schema versions stay as they are, and `org.yaml` is not changed.

Plain summary for the CEO: "Departments now wait for the helpers they start, and say clearly what is still running when they stop early."

## Department agent files

Why: a department that started workers in the background could end its run and lose track of them. The workers kept writing later, nobody reviewed their output, and a re-dispatch started a second writer on the same worktree.

1. Catalog departments: in each `.claude/agents/<agent>.md` of a non-advisory department whose Orchestration section is a bullet list, insert this bullet right after the bullet that starts `- Verify every result`: `` - Run a worker in the foreground (`run_in_background: false`) whenever you need its result to finish or verify the task, and wait for it; send independent workers together in one message. Never end your run while a worker you started is still running: it keeps writing after you hand back, and nobody reviews its output. Split a task too large for one run into steps, each with its own definition of done. If you must stop unfinished, say what is done, name every worker still running and the worktree or files it writes, and say how to resume; never report only "started". ``
2. Custom departments (Orchestration as one paragraph): in each `.claude/agents/<agent>.md` that has an `Agent` tool, replace the fragment `Run independent readers and workers in parallel.` with `` Run a reader or worker in the foreground (`run_in_background: false`) whenever you need its result to finish or verify the task, and send independent ones together in one message. Never end your run while one you started is still running: it keeps writing after you hand back, and nobody reviews its output. Split a task too large for one run into steps, each with its own definition of done. If you must stop unfinished, say what is done, name every reader or worker still running and the worktree or files it writes, and say how to resume; never report only "started". ``
3. Advisory departments (no `Agent` tool): nothing.

## CLAUDE.md

Only if the hq has departments. In section "Orchestration", in the bullet that starts `- Spawning limits`, replace the fragment `` the `Agent(...)` list): `operating-model.md`, "Spawning limits". `` with `` the `Agent(...)` list, background workers, re-dispatching unfinished work): `operating-model.md`, "Spawning limits". ``

## operating-model.md

Only if the section "Spawning limits" exists. Add this paragraph at the end of that section, after its last paragraph and before the next heading, separated by blank lines: `` A department dispatched as a sub-agent runs its workers in the foreground (`run_in_background: false`) whenever it needs their result to finish or verify the task, and never ends its run while a worker it started is still running. A background worker is not stopped when the department hands back: it keeps writing to its worktree later, and nobody reviews what it wrote. Large tasks are split into steps that each fit one run, each with its own definition of done; the CoS's brief for a long task says so. A department that must stop unfinished says what is done, names every worker still running and the worktree or files it writes, and says how to resume. Before re-dispatching unfinished work, the CoS checks that no worker from the earlier run is still running and looks for uncommitted changes in the target worktree (`git status`): it reviews those changes first and never starts a second writer on a worktree another worker may still be writing. ``

Apply the edits in one commit. Where a fragment is not found exactly (the CEO edited that part), do not guess: show the CEO the current text and the intended result, and ask. If an edit's new text is already present, skip that edit silently, without asking.

## Check after applying

- Each non-advisory department agent file in `.claude/agents/` contains `run_in_background: false`.
- The "Spawning limits" bullet in `CLAUDE.md` mentions background workers and re-dispatching unfinished work.
- `operating-model.md`, section "Spawning limits", has the paragraph about running workers in the foreground and the re-dispatch rule.
