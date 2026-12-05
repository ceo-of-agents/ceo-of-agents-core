# Unreleased: department looks (icon, colour, picture)

The icon, colour and optional picture of each department, of the chief of staff and of the CEO now live in one optional file, `company/looks.yaml` (`looks/1`, `schemas/looks.yaml`), with pictures under `company/avatars/` (`ceo.png`, `cos.png`, `departments/<id>.png`). The desktop app and the chief of staff set them; a new hq gets resolved defaults for every department at setup. The `departments` skill proposes a look for a new department, moves it when an id is renamed and archives it with a removed department; changing only a look is a plain hq write, with no decision card. The weekly brief runs `scripts/check-looks.py`, which flags problems and never blocks. The old per-department file `departments/<id>/app-look.yaml` is replaced by the new file.

Why: a look stored inside one department folder could not cover the chief of staff or the CEO, survive a rename, or hold a picture, and it was invisible to the plugin.

No schema version changes: `org/5` stays (org.yaml has no look key) and `looks/1` is a new optional file that nothing reads at session start.

Plain summary for the CEO: "Department icons, colours and pictures now have one home, and you can change them by clicking an avatar in the app."

## Edits

1. If any `departments/<id>/app-look.yaml` exists (the legacy file: one file covers several departments, in the form `version: 1` then `departments:` mapping each department id to `{icon, colour}`, for example `engineering: {icon: code, colour: blue}`), use only the first one in `org.yaml` `departments` order (the same rule the app uses); the others are ignored. Create `company/looks.yaml` from it: write `schema: looks/1`, then copy its whole `departments:` map, entry by entry, keeping each `icon` and `colour` value as it is (the names `neutral`, `blue` and `pink` stay valid; a hex value is written quoted, `"#RRGGBB"`). Drop entries whose id is not in `org.yaml`. Do not carry `version`. Departments the map does not list take their defaults.
2. Delete every legacy `departments/<id>/app-look.yaml` (`git rm`), and drop its line from that folder's `departments/<id>/README.md` index if it is listed.
3. If no legacy file exists, nothing moves. Tell the CEO the feature exists and offer to write the defaults: one entry per department, from the catalog table in `schemas/looks.yaml`, with the duplicate-colour rule. Write them only if the CEO says yes.
4. `org.yaml` is not changed.

## Check after applying

- `company/looks.yaml` has `schema: looks/1`, or does not exist when there was no legacy file and the CEO declined the defaults.
- No `departments/*/app-look.yaml` is left, and no department README lists one.
- `org.yaml` is unchanged except the version bump.
- `framework_version` in `org.yaml` and `company/state.md` matches the new version.
