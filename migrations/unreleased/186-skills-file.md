# Unreleased: connected skills in company/skills.yaml

The skills connected to the chief of staff and to each department, their mode, where each org copy came from and the skills turned off for the org now have one optional home: `company/skills.yaml` (`skills/1`, `schemas/skills.yaml`), with the org's copies in `.claude/skills/<name>/`, the saved originals in `company/skill-origins/<name>/` and drafts in `company/skill-drafts/<name>/`. The desktop app and the chief of staff write them; the chief of staff commits them with the next hq commit, with one plain line such as "Skills connected: brand-review to Design" and no decision card. A new `draft-skill` procedure drafts a skill from a piece of work into `company/skill-drafts/<name>/SKILL.md`. The `departments` skill adds an empty role entry for a new department when the file exists, moves it on rename and removes it on removal. The weekly brief runs `scripts/check-skills.py` when the file exists; it flags problems and never blocks.

Why: connected skills had no written record in the hq, so the plugin could not commit them consistently, check them or keep them in step with the agent files.

No schema version changes: `org/5` stays and `skills/1` is a new optional file that nothing reads at session start. Nothing is added to the hq on upgrade: the file and the folders are created on first use. No existing hq file changes except the wording of `CLAUDE.md` and `operating-model.md` below.

Plain summary for the CEO: "Skills you connect in the app are now recorded in the org folder and sent with your next changes, and I can draft a skill from work we did together."

## Edits

1. `CLAUDE.md`, section "hq ownership": add this bullet before the bullet that starts "Keep `company/state.md` current":
   `- Skills (the desktop app writes them in the working tree): commit its changes with your next hq commit (copies in .claude/skills/, saved originals in company/skill-origins/, company/skills.yaml, the skills and disallowedTools of agent files), with one plain line such as "Skills connected: brand-review to Design" and no decision card. Adapting a copy from chat edits only .claude/skills/<name>/, never company/skill-origins/. Turning a skill off for the org is a plain hq write: skillOverrides (org skills) or a Skill(<plugin>:<name>) deny rule (plugin skills) in .claude/settings.json, plus off: in company/skills.yaml.`
2. `CLAUDE.md`, table "What the CEO says and what you do": add the row `| "Make a skill from this" | Use the draft-skill skill. |` after the `close-org` row.
3. `operating-model.md`, section "Skills available": add the line `- draft-skill: draft a skill from a piece of work into company/skill-drafts/<name>/; it loads nowhere until added.` after the `close-org` line.
4. No file is created, moved or deleted. `org.yaml` is not changed.

## Check after applying

- `CLAUDE.md` has the Skills bullet in "hq ownership" and the `draft-skill` row, and stays within its boot-set budget (`sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"`).
- `operating-model.md` lists `draft-skill`.
- `company/skills.yaml` does not exist unless the desktop app or the chief of staff created it; if it does, `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check-skills.py"` ends with `verdict: ok` or its problems are listed for the CEO.
- `org.yaml` is unchanged except the version bump.
- `framework_version` in `org.yaml` and `company/state.md` matches the new version.
