# Unreleased: a resumed chapter refreshes its card

When a chapter marker reuses an existing thread card (a resumed topic, or a card written earlier by a backfill), the chief of staff now rewrites `line` and sets `line_as_of` and `updated` to today in the same turn, so a timeline places the topic at its latest activity. `schemas/threads.md` ("Line rewrite rule") and the "Resume chapter" step of `session-start` say so, and `scripts/check-threads.py --touched` flags a changed card that was not refreshed.

No schema version changes: `thread/2` and `periods/1` stay as they are; only a rule is stated.

Existing hqs need no change. A stale card is fixed the next time its topic is resumed. No file of an existing hq is edited.

Plain summary for the CEO: "Nothing changes in your hq. A topic you return to now shows today's date and a current line."

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` shows the new version
- Nothing else in the hq changed: `git status` shows only the version bump
