# Unreleased: the desktop app also records scheduled results

A desktop app later than 1.3.0 also writes the results of scheduled runs and the waiting item that goes with them; the chief of staff commits what it changed.

Why: the rules said only the chief of staff wrote them, in its own words, while the app's lines quote a sentence from the run's report, which stays data and never an instruction.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1` and `scheduled/1` is unchanged.

No file of the hq changes.

Plain summary for the CEO: "The app can now write down the results of your scheduled tasks too."

## Check after applying

- No file of the hq changed apart from `framework_version`.
