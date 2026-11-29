# Unreleased: optional org icon file in the hq layout

The hq layout now lists an optional `company/icon.png`: a square PNG that the desktop app can set as the org's icon, or that the CEO can add by hand. When it is missing, the app shows the org's initials. It is a normal hq file, committed like any other change, binary, never read at session start and not part of the boot set.

Why: so the plugin's docs describe every file the desktop app can write into an hq, and skills never treat the icon as an unknown file.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`. This is a plugin-only change (`docs/design.md` and `schemas/boot-set.md`); no file rendered into an hq changes.

Plain summary for the CEO: "The hq can now hold an optional square icon image for the organization; nothing changes if you do not add one."

## Edits

None. An hq already in the previous version needs no edit.

## Check after applying

- `company/icon.png`, if present, is a square PNG and is not counted in the boot set.
