# Unreleased: a finished result from an earlier turn is valid

A marked result is now valid whenever the file was written, also in an earlier turn: a front end checks that the file exists and is inside the hq or a registered repo. Whether it opens a result by itself is its own choice.

No schema version changes, and no file of an existing hq changes.

Plain summary for the CEO: "A finished file stays a valid result when it is reported to you later than it was written."

## Check after applying

- No file in the hq changed apart from the version.
