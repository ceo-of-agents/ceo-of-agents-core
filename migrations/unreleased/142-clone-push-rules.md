# Unreleased: allow pushes from product repo clones

A department that works in a product repo's clone from the hq session pushes with `git -C <path> push -u origin HEAD`, because its working folder resets to the hq between commands. Until now no permission rule covered that form, so the push always prompted or was denied. The permission rules now allow it for each registered clone of a repo that is not protected, ask for a protected or unregistered one, and refuse force, delete and default-branch pushes in the `git -C` form.

Why: clone paths are per computer (`repo_paths` in `accounts.local.yaml`, not tracked), so the per-clone rules go into `.claude/settings.local.json` (not tracked), the one rule file the chief of staff writes there. The refusals use wildcard paths, which is safe in `deny`, and go into the tracked `.claude/settings.json`. A push from a worktree outside `repo_paths` is not covered and asks.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`.

Plain summary for the CEO: "From now on the team can send its work branch from a project's folder on this computer without asking you each time, unless that project is marked as protected; sending the main branch or overwriting history from there is refused."

## Edits

### Permission rules in `.claude/settings.json`

Write the rules again as `${CLAUDE_PLUGIN_ROOT}/gates/permissions.md` says, section "Write the rules": merged, never replaced. `permissions.deny` gains these 20 rules of the baseline (in `permissions.ask` instead, when `gates.destructive` is `ask`), after the baseline rules it already holds; keep each once:

- `Bash(git -C * push *--force*)`
- `Bash(git -C * push -f*)`
- `Bash(git -C * push * -f*)`
- `Bash(git -C * push * +*)`
- `Bash(git -C * push *--delete*)`
- `Bash(git -C * push -d*)`
- `Bash(git -C * push * -d*)`
- `Bash(git -C * push * :**)`
- `Bash(git -C * push * ':**)`
- `Bash(git -C * push * ":**)`
- `Bash(git -C * push *--mirror*)`
- `Bash(git -C * push *--prune*)`
- `Bash(git -C * push origin main)`
- `Bash(git -C * push origin master)`
- `Bash(git -C * push origin HEAD:main)`
- `Bash(git -C * push origin HEAD:master)`
- `Bash(git -C * push -u origin main)`
- `Bash(git -C * push -u origin master)`
- `Bash(git -C * push -u origin HEAD:main)`
- `Bash(git -C * push -u origin HEAD:master)`

### Permission rules in `.claude/settings.local.json`

Only when `accounts.local.yaml` exists with `repo_paths` (otherwise skip this section). Write the clone-push rules as `gates/permissions.md` says, section "Clone pushes": for each `repo_paths` entry whose value is an absolute path without whitespace, `*`, `(` or `)`, the pair `Bash(git -C <path> push origin HEAD)` and `Bash(git -C <path> push -u origin HEAD)`, with `<path>` exactly as written there minus a trailing slash. A pair goes to `permissions.allow` when `push-non-deploy-branch` is `free` or `notice` in `gates:` and the repo is not protected (an item of `repos:` without `protected: true`); otherwise to `permissions.ask` (a protected repo, an owner pattern that is protected, a repo that is not registered, or `push-non-deploy-branch` in the ok tier). Create the file if it is missing, with only `permissions`. Keep every other entry and key of the file as it is, and every rule of that form for a path that is not in `repo_paths`. Check that `.gitignore` lists `.claude/settings.local.json`; if it does not, tell the CEO in one line and do not write the file. Do not commit this file.

Tell the CEO in one plain line that a push from a worktree outside the clone paths still asks, and that adding an exact rule for one worktree to `.claude/settings.local.json` is up to the CEO.

### `operating-model.md`

Section "Permission rules". Replace the sentence that starts "Rules of your own for this computer go in `.claude/settings.local.json`" (it ends "an ask rule from the gates still wins over them.") with:

```
Pushes from a product repo's clone have their own rules, one pair per clone path in `accounts.local.yaml`, which the CoS keeps in `.claude/settings.local.json` (a push from a protected or unregistered clone asks; a push from a worktree outside those paths asks too, and you can add an exact rule of your own for it there). Rules of your own for this computer go in `.claude/settings.local.json`, which is not tracked; an ask rule from the gates still wins over them.
```

Skip this edit if the hq's `operating-model.md` does not have that sentence.

### Department agent files

For each department agent file the hq holds (`.claude/agents/<agent>.md`, except `reader.md` and `worker.md`) whose "Commands" paragraph ends with `Never commit to or push the hq main branch.`: append to that paragraph, after a space:

```
When you push a branch from a product repo's clone (its path is under `repo_paths` in `accounts.local.yaml`), run one bare command: `git -C <absolute clone path> push -u origin HEAD`, with the path written exactly as in `repo_paths`, while the branch is checked out in that clone. No `cd`, no pipe, no `&&`, no explicit branch name, no other option: any other shape is not covered by the permission rules and asks.
```

### The engineering department

Only when `org.yaml` lists a department with `from_catalog: engineering` (skip this section without asking otherwise). In `.claude/agents/<agent>.md` replace:

```
Push the branch with `git push -u origin HEAD`: the permission rules allow that form without a prompt unless a repo is registered as protected, and every other push form asks (force and delete forms are refused).
```

with:

```
Push the branch from the repo's clone with one bare command, `git -C <absolute clone path> push -u origin HEAD` (the path exactly as in `repo_paths`, the branch checked out in that clone, no `cd`, no pipe, no `&&`, no explicit branch name): the permission rules allow that form without a prompt for a clone of a repo that is not protected, it asks for a protected one, and every other push form asks (force, delete and default-branch pushes from a clone are refused). A push of the hq itself is `git push origin HEAD`.
```

In `departments/<id>/charter.md` replace:

```
Push a work branch with `git push -u origin HEAD`: the permission rules allow that form without a prompt unless a repo is registered as protected (a rule cannot see the repo, so the gate holds where a push deploys); other push forms ask, and force and delete forms are refused in every mode.
```

with:

```
Push a work branch from the repo's clone with `git -C <absolute clone path> push -u origin HEAD`: the permission rules allow that form without a prompt for a clone of a repo that is not protected, and ask for a protected one (a rule cannot see the branch, so the gate holds where a push deploys); other push forms ask, and force, delete and default-branch pushes from a clone are refused in every mode.
```

## Check after applying

- `.claude/settings.json` parses as JSON and `permissions.deny` (or `permissions.ask` with `gates.destructive: ask`) holds the 20 `git -C` rules above once each, and still holds the older baseline rules.
- `.claude/settings.local.json`, when `repo_paths` has an absolute path, holds the two `git -C <path> push` rules for it in `permissions.allow` (repo not protected, gate free or notice) or in `permissions.ask` (otherwise), and no wildcard path in `allow`.
- `.claude/settings.local.json` is listed in `.gitignore` and is not in the commit.
- Each department agent file (not `reader.md`, `worker.md`) that had the "Commands" paragraph contains the `git -C <absolute clone path> push -u origin HEAD` sentence once.
