# Unreleased: setup wizard runs the hq renderer

The setup wizard (`init-fleet`) now asks the questions, confirms, writes one answers file and runs `scripts/render-hq.py` once to build the hq, instead of writing every file itself. This changes no existing hq.

No schema version changes: `org.yaml`, `state/1`, `looks/1`, `thread/2` and the answers file schema stay as they are.

Existing hqs need no change. The wizard only runs when a new org is set up, so no file of an existing hq is edited.

Plain summary for the CEO: "Nothing changes in your hq. New orgs are set up in one step."

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` shows the new version
- Nothing else in the hq changed: `git status` shows only the version bump
