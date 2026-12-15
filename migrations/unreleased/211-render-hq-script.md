# Unreleased: hq renderer script and a shorter CLAUDE.md template

The plugin now ships `scripts/render-hq.py`, a stdlib-only script that renders a whole hq from one answers file (setup-answers/1 plus an optional `render` block) in one call, and `scripts/setup_answers.py` and `scripts/permission_rules.py`, the validation and permission-rule code the setup checks and the renderer share. The instance `CLAUDE.md` template was shortened by about 1.8 KB so every sample renders under its 24576-byte boot budget; every rule and every section other files link to is kept, only the wording is tighter. A small sentence was added to the "Skills available" section of the `operating-model.md` template on how to turn a skill off for the org.

No schema version changes: `org.yaml`, `state/1`, `looks/1`, `thread/2` and the answers file schema stay as they are; `render` is a new optional key of the answers file.

The setup wizard (`init-fleet`) now asks the questions, writes one answers file and runs this script instead of writing the files itself; this changes no hq.

Existing hqs need no change. Their `CLAUDE.md` and `operating-model.md` stay as they are; taking the shorter `CLAUDE.md` wording is optional and only worthwhile when the boot files get close to their budget.

Plain summary for the CEO: "Nothing changes in your hq. The plugin can now set up a new org faster and in one step; your existing files stay as they are."

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` shows the new version
- `sh scripts/check-boot-set.sh` (or the session-start boot check) reports `verdict: ok`
- Nothing else in the hq changed: `git status` shows only the version bump
