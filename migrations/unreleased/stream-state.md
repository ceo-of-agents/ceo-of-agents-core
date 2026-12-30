# Unreleased: a fuller picture of a stream when you catch up

A stream can have a `state.md`: a summary, where it stands, the open questions and the marked items, rebuilt from its diary when the CEO asks to catch up, before an item is drafted or in the weekly brief. It is optional and can be deleted at any time.

No schema version changes: `stream/1` gains one optional file with its own format, `stream-state/1`, and no existing file changes. A front end that does not know the file ignores it.

## What changes

Nothing to apply: do not write any `state.md` now. The first catch up on a stream, or the first item drafted for it, writes its state.

Plain summary for the CEO: "When you ask where you stand on a subject, I now keep a short summary with its open questions, so later answers are quicker and more complete."

## Check after applying

- No file in the hq changed apart from the version.
