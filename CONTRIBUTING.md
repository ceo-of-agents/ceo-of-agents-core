# Contributing to ceo-of-agents

Thanks for helping. This plugin is mostly Markdown: skills in `skills/`, templates in `templates/`, department entries in `catalog/`, schemas in `schemas/` and upgrade notes in `migrations/`. The design spec is [docs/design.md](docs/design.md).

By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md). To report a security problem, do not open an issue: see [SECURITY.md](SECURITY.md).

## Issues

Use the issue forms: bug report or feature request. For a bug, say which plugin version you run (`/plugin`, Installed tab) and what you expected. Keep examples generic: placeholder names such as `ACME` or `BOLT`, never real companies, people, accounts or private data.

## Pull requests

- One topic per pull request, from a branch. Link the issue it closes (`Closes #12`).
- Pull requests are squash merged, so the pull request title becomes the commit on `main`. The title must follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/); a CI check fails otherwise.
- Do not bump versions or edit `CHANGELOG.md` by hand: releases do that (see below).
- If your change alters files that an existing hq holds (anything rendered from `templates/` or `catalog/`, or a schema), say so in the pull request. The release that ships it needs a migration (see below).

### Title format

```
<type>(<optional scope>)<optional !>: <summary>
```

| Type | Use for | In a release |
|---|---|---|
| `feat` | A new capability for users of the plugin | Minor bump, listed under Features |
| `fix` | A bug fix | Patch bump, listed under Bug fixes |
| `perf` | Faster or leaner behaviour | Patch bump, listed |
| `revert` | Reverting an earlier change | Patch bump, listed |
| `docs` | README, design spec, docs only | No release |
| `chore`, `refactor`, `test`, `build`, `ci`, `style` | Maintenance | No release |

- A breaking change adds `!` before the colon (`feat!: rename the setup command`). Before 1.0.0, a breaking change bumps the minor version.
- The summary is lowercase after the colon, in the imperative, with no full stop at the end: `fix(init-fleet): accept the settings file that install writes`.
- Scope is optional, lowercase, for example a skill name.

### Checks

CI runs on every pull request and on `main`:

| Check | Script |
|---|---|
| Pull request title is a Conventional Commit | `.github/workflows/pr-title.yml` |
| Every JSON and YAML file, and every Markdown frontmatter, parses | `scripts/ci/check_syntax.py` |
| Plugin manifest and marketplace file are valid and agree; every skill has a name and description; every marked version line matches `plugin.json` | `scripts/ci/check_manifest.py` |
| Every version has its migration file and its entry in `migrations/README.md` | `scripts/ci/check_migrations.py` |
| The boot-set check script keeps its budgets in sync with `schemas/boot-set.md` and passes its behaviour tests | `scripts/ci/check_boot_set.py` |
| The department looks check script (`scripts/check-looks.py`) flags each problem listed in `schemas/looks.yaml` on fixture hqs and never blocks | `scripts/ci/check_looks.py` |
| The connected skills check script (`scripts/check-skills.py`) flags each problem listed in `schemas/skills.yaml` on fixture hqs, matches the documented fingerprint layout and never blocks, and `draft-skill` moves a draft when it adds it | `scripts/ci/check_skills.py` |
| The permission rule groups in `gates/permissions.md` use known action ids and rule forms, never allow an ok-tier group, never allow a rule whose wildcard can carry a shell, an interpreter, a file write, a risky git option or a GitHub write (also checked in the skills' `allowed-tools`), and give the documented lists for the example orgs | `scripts/ci/check_permissions.py` |
| Relative links and anchors in Markdown resolve (external links are not checked, to keep CI stable) | `scripts/ci/check_links.py` |
| The setup answers format (`schemas/setup-answers.yaml`) and every sample in `examples/setup-answers/` follow the documented rules, and there is a sample for each purpose and for a holding | `scripts/ci/check_setup_answers.py` |
| The tips file (`tips/tips.yaml`) follows `schemas/tips.md`: ids, versions, conditions, placeholders and translations | `scripts/ci/check_tips.py` |
| The topic card check script (`scripts/check-threads.py`) matches `schemas/threads.md` (thread/2 cards and their `streams` field, the index, the period summaries file `periods/1`, the cost-guard limits, the app version guard), the shipped templates follow it, and the before and after fixture hqs of the migration validate | `scripts/ci/check_threads.py` |
| The stream scripts match `schemas/stream.md`: `scripts/check-streams.py` (page, diary, index, the Limits table, the marker on an item, the app version guard, the stale line warning, the warning for a changed topic card that names no stream, `--commit`, the note that a proposal group is due) flags each problem, with no false positive, on temporary hqs in git repositories; `scripts/streams.py` (the writer) gives results that pass it and changes nothing when it refuses, `find`, `group` and `state` print what they need without writing, a state is refused when the diary changed since it was read, and `list` reads a long history in parts; the shipped index template is valid and the streams skill is under its size cap | `scripts/ci/check_streams.py` |
| The scheduled report parser (`scripts/scheduled_report.py`) accepts and rejects the documented examples, the instructions template holds the exact report block of `schemas/scheduled.md`, and the record example and a record as the desktop app writes it are valid | `scripts/ci/check_scheduled.py` |
| The finished result mark: every example in `schemas/results.md` has the validity it states, and the template `CLAUDE.md` and `operating-model.md` state both forms and the condition on `coa:result` | `scripts/ci/check_results.py` |
| The compaction hooks script (`scripts/compact-memory.py`) prints the summary instructions, re-injects `company/state.md` capped and fail safe, never exits 2 through its hook commands, and the settings block appears once | `scripts/ci/check_compact_memory.py` |
| The stream check after a commit (`scripts/commit-stream-check.py`) warns only for what commits made in that hq changed, stays silent for departments and on every failure, and its migration note matches what the renderer writes | `scripts/ci/check_commit_hook.py` |
| The hq renderer (`scripts/render-hq.py`) renders every sample of `examples/setup-answers/` to the fixtures in `scripts/ci/fixtures/render-hq/` byte for byte (version and date pinned), the trees pass the dry-run, boot-set and leftover checks, and invalid answers, a non-empty target, missing strings for a non-English chat, a write failure and an existing settings file behave as documented (`--update` rewrites the fixtures) | `scripts/ci/check_render_hq.py` |
| The department Bash guard hook script (`scripts/department-bash-guard.py`) allows git, gh, tests, builds and single spot checks, blocks writes and sweeps with a message naming the worker, and fails open on bad input | `scripts/ci/check_bash_guard.py` |
| The department worker guard hook script (`scripts/department-worker-guard.py`) turns a background start by a dispatched department into a foreground one, leaves every other call unchanged, fails open, and is wired in the non-advisory agent files only | `scripts/ci/check_worker_guard.py` |

Run them locally before pushing (Python 3.9 or later and PyYAML):

```sh
python3 -m pip install pyyaml
python3 scripts/ci/check_syntax.py
python3 scripts/ci/check_manifest.py
python3 scripts/ci/check_migrations.py
python3 scripts/ci/check_boot_set.py
python3 scripts/ci/check_looks.py
python3 scripts/ci/check_skills.py
python3 scripts/ci/check_permissions.py
python3 scripts/ci/check_links.py
python3 scripts/ci/check_setup_answers.py
python3 scripts/ci/check_tips.py
python3 scripts/ci/check_threads.py
python3 scripts/ci/check_streams.py
python3 scripts/ci/check_scheduled.py
python3 scripts/ci/check_results.py
python3 scripts/ci/check_render_hq.py
python3 scripts/ci/check_bash_guard.py
python3 scripts/ci/check_worker_guard.py
python3 scripts/ci/check_compact_memory.py
python3 scripts/ci/check_commit_hook.py
```

If you have Claude Code, `claude plugin validate .` is a useful extra check of the plugin layout.

## Every version ships a migration

An hq generated by the plugin records the framework version it was made with. Updating the plugin never changes an hq: the hq's chief of staff applies `migrations/<from>-to-<to>.md`, one step at a time, after the user's OK. So every version, even one that changes nothing in an hq, ships:

1. `migrations/<previous>-to-<version>.md`, with the exact edits, the reason for each and the checks to run afterwards. A version with no hq changes still gets a short file that only bumps `framework_version`; see `migrations/0.8.0-to-0.8.1.md`.
2. A paragraph in `migrations/README.md`, "Current status", that starts with ``Version `X.Y.Z` `` and names the migration file.

`scripts/ci/check_migrations.py` fails if a listed version has no migration file, if a file skips a version, or if the version in `.claude-plugin/plugin.json` has no entry.

A feature or fix pull request does not know its version yet, and several may ship in one release. So it adds a note to `migrations/unreleased/` (`<issue>-<slug>.md`) instead of the versioned file; the release folds the notes into `migrations/<previous>-to-<version>.md`. Format and steps: [migrations/README.md, "Unreleased changes"](migrations/README.md#unreleased-changes).

## How releases happen

Releases are fully automatic, built on [release-please](https://github.com/googleapis/release-please). Configuration: `release-please-config.json` and `.release-please-manifest.json`.

1. Every merge to `main` updates one open release pull request, titled `chore: release X.Y.Z`. It computes the next version from the Conventional Commit titles merged since the last release, bumps the version in every file that carries it, and adds the entry to `CHANGELOG.md`. A `docs`, `chore` or `ci` merge alone opens no release.
2. The release workflow then folds the notes in `migrations/unreleased/` into `migrations/<previous>-to-X.Y.Z.md`, adds the version's paragraph to `migrations/README.md`, deletes the notes and pushes that commit to the release branch (`scripts/fold_migrations.py`). It runs again every time release-please updates its pull request, because release-please rewrites its branch. So to change the generated migration, edit the notes on `main`; an edit on the release branch is lost at the next update. To preview the result, run `python3 scripts/fold_migrations.py --dry-run`. A maintainer may still add a sentence for the version to the status paragraph at the top of `docs/design.md`.
3. The workflow uses a maintainer token, the repository secret `RELEASE_PLEASE_TOKEN`: a fine-grained personal access token limited to this repository, with Contents, Pull requests and Issues read and write. It is needed because GitHub holds workflow runs on pull requests made by the Actions bot until a maintainer approves them, and `main` requires "Repository checks" to pass before a merge. With the token, the pull request and the fold commit are made by a maintainer, so the release pull request's CI runs normally.
4. As its last step the workflow enables auto-merge (squash) on the release pull request. GitHub merges it when "Repository checks" passes. The merge push starts the workflow again, which creates the tag `vX.Y.Z` and the GitHub Release with the changelog entry as notes. Users get the new version with `/plugin`, Installed tab, Update now.

So a release is fully automatic, from a merged `feat` or `fix` pull request to the published GitHub Release. It needs two things:

- The secret `RELEASE_PLEASE_TOKEN`, as described in step 3.
- The repository setting "Allow auto-merge" (Settings, General).

After the GitHub Release exists, a last job of the same workflow calls a reusable workflow of the docs site repository, which opens a pull request adding one "What's new" line written from the release notes. Nothing merges it automatically, because merging publishes the site. The job uses the secret `SITE_PR_TOKEN`: a fine-grained personal access token limited to `ceo-of-agents/ceo-of-agents.github.io` with Contents and Pull requests read and write. The job runs after the release, so if it fails the release is unaffected; fix the token or the site workflow and re-run the job.

To release a specific version (for example `1.0.0`), add the footer `Release-As: 1.0.0` to the body of a squash commit on `main`.

The files that carry the version are listed under `extra-files` in `release-please-config.json`: `.claude-plugin/plugin.json` and the lines marked `x-release-please-version` in `skills/init-fleet/SKILL.md`, `schemas/org.yaml` and `docs/design.md`. If you add a place that states the current plugin version, mark the line the same way and list the file there; `scripts/ci/check_manifest.py` checks that every marked line matches `plugin.json`.

Tags and releases for 0.1.1 to 0.11.0, which shipped before this flow, are created by `scripts/backfill-releases.sh` (a dry run unless called with `--apply`).

### If the token expires or is revoked

The workflow fails at its first step with a clear error, and no release pull request is created or updated until the token works again. Create a new token with the same scopes, update the secret `RELEASE_PLEASE_TOKEN`, then re-run the failed Release workflow run (or merge the next change). If a release pull request is already open, a maintainer can instead approve its held workflow runs and merge it by hand.

## Licence

By contributing you agree that your contribution is licensed under the [MIT licence](LICENSE) of this repository.
