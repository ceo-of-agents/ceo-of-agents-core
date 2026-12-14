# Unreleased: inbox notes can be put on hold

A handoff note can now carry `hold: true` (and optionally `held_since`) in its frontmatter. A held note is not processed: the chief of staff skips it, lists it in the status with its title and since when, and flags it after 7 days. Departments set it on a note they are still updating; the chief of staff sets it on a note it keeps for later.

No schema change. `org/5` and the other schema versions stay as they are, and `org.yaml` is not changed.

Plain summary for the CEO: "Notes that are not ready can now be put on hold: they are not processed, but they are listed in the status so they are not forgotten."

## inbox/README.md

Why: the note format in the hq's `inbox/README.md` is the one departments read, so it must describe the hold flag.

1. In the format example, right after the line that starts `initiative: <slug>`, add these two lines: `` hold: true   # optional, see below `` and `` held_since: YYYY-MM-DD   # optional, with hold ``.
2. Right before the paragraph that starts `If `needs_ceo_decision` is `yes`, the CoS adds`, insert this paragraph, followed by a blank line: `` `hold: true` marks a note that is not ready to process. A department sets it on a note it is still updating and removes it when the note is final. The CoS sets it when it deliberately keeps a note for later and removes it when it processes the note. `held_since` is the day the hold started; when it is missing, `date` serves. The CoS skips held notes, lists them in the status with their title and since when, and flags one held for more than 7 days. ``

Apply the edits in one commit. Where a fragment is not found exactly (the CEO edited that part), do not guess: show the CEO the current text and the intended result, and ask. If an edit's new text is already present, skip that edit silently, without asking.

## Check after applying

- `inbox/README.md` shows `hold: true` in the format example and has the paragraph that explains it.
