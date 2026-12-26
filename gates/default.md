# Default approval gates

Three tiers, ordered `free < notice < ok`. An org may change the table in `org.yaml`; a holding policy may only be tightened by a company.

## The table

| Tier | Rule | Action ids |
|---|---|---|
| free | Do it and mention it | `issues-and-labels`, `comments`, `drafts`, `open-pr`, `research`, `hq-write` |
| notice | One line before acting: what, where, content. Do not wait for a reply | `push-non-deploy-branch`, `hq-commit`, `dispatch-pushing-department` |
| ok | The CEO's explicit OK, as a narrow and exact request, batched into the pending list | `merge`, `deploy`, `publish`, `contact-people`, `spend-money`, `rotate-secrets`, `delete-data`, `org-or-repo-settings`, `change-brand-rules`, `change-policy-rules`, `file-or-sign`, `make-payment`, `schedule-task` |

## Actions in plain language

The setup wizard shows the meaning and the example to the CEO, never the id. The ids are used only in `org.yaml`.

| Action id | Meaning | Example |
|---|---|---|
| `issues-and-labels` | Create, edit or close issues, GitHub Project items and their fields (such as status), labels and milestones | open an issue for a bug found in review and add it to the roadmap |
| `comments` | Comment on issues, PRs and tracker items | reply to a pull request with review notes |
| `drafts` | Prepare drafts of documents, posts, emails or messages without sending or publishing them | draft a launch post without posting it |
| `open-pr` | Open a pull request (the review and merge are the gate) | propose a code change for you to review |
| `research` | Read, search and analyze; no side effects outside hq | compare three competitors' pricing pages |
| `hq-write` | Edit files in the org's hq working tree (committing is `hq-commit`) | update the notes in this hq |
| `push-non-deploy-branch` | Push a branch that does not trigger a deploy or publish | push a work-in-progress branch that publishes nothing |
| `hq-commit` | The CoS commits and pushes to the hq main branch | save today's decisions in this hq's history and sync it |
| `dispatch-pushing-department` | Start a department that will push code or content | hand a fix to a department that will push it to a branch |
| `merge` | Merge a pull request into a default or protected branch | merge a reviewed pull request into main |
| `deploy` | Release or promote to an environment, including a push that itself deploys or publishes | release a new version of the app |
| `publish` | Make anything public: posts, pages, packages, assets, announcements | post on social media or put a page online |
| `contact-people` | Send any message to a person or organization outside the org | email a customer or a supplier |
| `spend-money` | Commit funds: purchases, subscriptions, paid promotion | buy a subscription |
| `rotate-secrets` | Rotate or revoke credentials and keys | replace an API key |
| `delete-data` | Delete or irreversibly change data, repos, branches of record | delete a repository or a database table |
| `org-or-repo-settings` | Change organization, repository, account or security settings | change who can access a repository |
| `change-brand-rules` | Change the identity, palette, typeface or voice rules | change the logo colours or the tone of voice |
| `change-policy-rules` | Change gates, policies or charters' approval rules | change this approval table |
| `file-or-sign` | File, sign, accept or submit anything legally or officially binding | sign a contract or submit a tax return |
| `make-payment` | Pay, transfer or authorize a payment | pay an invoice |
| `schedule-task` | Create a scheduled task in your Claude account, or widen one: more connectors, a new source to read, a new place to write, more knowledge of this org, a more frequent schedule, changed instructions | set up a task that checks your open items every Monday morning |

## Principles

1. Do not ask for OKs the table does not require.
2. Batch asks into the pending list (`A` items); do not interrupt per action.
3. Run exactly the approved action, nothing broader.
4. Tracking writes (issues, Project items and fields, labels, milestones, comments) and PR creation are free; the review and merge are the control point. Changing a Project's or a repo's settings, including its built-in workflows, is `org-or-repo-settings`.

## Protected repos

The table applies to the org's own repos. A repo that other people work on is marked `protected: true` in `repos:` in `org.yaml` (schema `org/5`), and there every write needs the CEO's explicit OK, whatever its tier in the table: issues, labels, milestones, comments, pull requests, branch pushes, and every action of the ok tier. Reads stay free.

- The hq is never protected. Every other repo defaults to protected; the flag is set once, when the repo is registered, with one plain question ("Do other people work on this project and see what your agents write there?"); "not sure" keeps it protected. No question while the hq is the only repo.
- A repo with no item in `repos:` and no matching owner pattern counts as protected.
- Advanced, only when the CEO asks: an owner pattern `owner/*` with one `protected` value for all that owner's repos, and exact items as exceptions.
- The flag is not inferred from the repo owner: the plugin cannot tell whether an account or an org is the CEO's own.

## Scheduled tasks

The framework schedules nothing by itself: a scheduled task exists only because the CEO asked for it. Creating one, or widening one (as listed above), is `schedule-task`.

- Pausing, narrowing (fewer connectors, less often) or deleting a task is not gated: once the CEO asks, that request is enough, with no further OK.
- An approval covers that one task as described. It is not reused for another task or a wider one.
- A scheduled run never counts as the CEO's OK for any gated action.
- A task gets only the connectors it needs, from this org's accounts: never one of another org, of an employer or of any other account, and never one listed in `accounts.forbidden_connectors` in `org.yaml`. A task that would run in another account, or needs another account's connector, is not created. An approval does not lift this.
- The CEO can withdraw the approval of a task at any time, in plain words, with no OK. The CoS pauses it at once, and it starts again only with a new `schedule-task` approval, even unchanged.

How a task is recorded, what a run reports and how results are written down: [schemas/scheduled.md](../schemas/scheduled.md).

## Advisory departments

Legal, finance and tax departments are advisory, and so are the personal health, money and paperwork departments. They never perform `file-or-sign` or `make-payment` at all, in any tier: they prepare and recommend, and the CEO acts outside the agents. No org configuration or policy may lower this; those two actions stay in `ok` and the advisory departments do not get tools for them.

## Overriding the default in an org

An org copies the block below into `org.yaml` under `gates:` and moves action ids between the lists. Rules: every action id appears in exactly one list; ids come from this file; moving an action to a lower tier (for example `merge` from `ok` to `notice`) is a loosening and is allowed only if no holding policy sets a stricter minimum and the advisory rule above holds. Changing gates afterwards is itself `change-policy-rules` (tier `ok`).

```yaml
gates:
  free: [issues-and-labels, comments, drafts, open-pr, research, hq-write]
  notice: [push-non-deploy-branch, hq-commit, dispatch-pushing-department]
  ok: [merge, deploy, publish, contact-people, spend-money, rotate-secrets, delete-data, org-or-repo-settings, change-brand-rules, change-policy-rules, file-or-sign, make-payment, schedule-task]
```

## Permission rules

The tiers also set Claude Code's permission rules in the hq's `.claude/settings.json`: free and notice actions run without a prompt (notice means "say it in one line, then act": the line is not an OK), ok actions always ask, in every permission mode. Writes on GitHub that a rule cannot hold to one repo (issues, comments, pull requests, Project items) and every write on a protected repo still ask. A short deny baseline (force push, remote branch deletion, history rewrites, `git clean` with force, deleting a repo or a release, `gh api` DELETE) is refused in every mode whatever the tiers (or, with `destructive: ask` under `gates:`, asks in every mode), and `git reset --hard` always asks. In an org with any registered repo marked `protected: true`, every push asks, the hq's own push included: a push carries no repo name, so a rule cannot tell a push to a protected repo from a push to the hq. The rule groups and how they are written: [permissions.md](permissions.md).

## Tighten-only rule against a holding policy

A job hq (`org.purpose: job`) never sets `policy`: it is never governed by a holding, and its optional `employer_rules` pointer takes that place. A personal hq (`org.purpose: personal`) never sets `policy` either.

When a company sets `policy` in `org.yaml`, the company CoS checks it at session start (read files only; no script). It reads only `policy.yaml` from the pinned commit of the holding's separate policies repo, read-only: an optional `git -C <local> fetch` (it may fail offline), then `git -C <local> show <pin>:policy.yaml`. It never reads a clone of the holding hq, and departments never read the policies repo. Compare with org.yaml:

1. Gates: for every action in the holding file, the company tier must be at or above the holding tier. An action absent from the company gates inherits the holding tier (fine).
2. Connectors: any holding `forbidden_connectors` entry present in any department's `connectors` is a loosening.
3. Language: holding `language.files` set and different from the company `language.files` is a loosening. The lines the CEO reads follow the holding `language.files` too, unless the policy sets `language.ceo_lines: chat` (`schemas/policy.yaml`).
4. Models: `models.cos` more capable than `models.ceiling.cos`, or `models.departments` or any department `model` more capable than `models.ceiling.departments`, or a worker model (one tier below its parent) more capable than `models.ceiling.workers`, is a loosening.

Report in the session-start status either `Policy check (pin <short sha>): OK` or `Policy check: N loosening(s)` with one line each (for example `gate merge: company=notice, holding=ok`), and add an `A` item asking the CEO to tighten or to approve a pin or policy change. Never fix silently. If the pin cannot be read, say `Policy check skipped: <reason>`.
