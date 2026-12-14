# Inbox

Handoffs from departments (or from the CEO's other surfaces) to the chief of staff. One file per handoff. The CoS checks this folder at every session start, processes each note (with the `intake` skill) and deletes it in the same commit. Git history keeps it.

## Filename

`YYYY-MM-DD-<from>-to-<to>-<slug>.md`, for example `2026-01-15-engineering-to-cos-release-checklist.md`.

## Format

```markdown
---
from: <department id>
to: cos
date: YYYY-MM-DD
needs_ceo_decision: yes | no
proposed_card: <one-line question, or none>
title: <short plain title>   # optional
initiative: <slug>   # only when the brief named an initiative
hold: true   # optional, see below
held_since: YYYY-MM-DD   # optional, with hold
---

## Ask or finding
2-5 lines.

## Done
What changed and where (files, branches, links).

## Links
Files, issues, PRs.
```

`hold: true` marks a note that is not ready to process. A department sets it on a note it is still updating and removes it when the note is final. The CoS sets it when it deliberately keeps a note for later and removes it when it processes the note. `held_since` is the day the hold started; when it is missing, `date` serves. The CoS skips held notes, lists them in the status with their title and since when, and flags one held for more than 7 days.

If `needs_ceo_decision` is `yes`, the CoS adds a card to `company/decision-queue.md` with its own `{{ORG_ID}}-D<n>` code.

Departments never edit `company/state.md` or `company/decision-queue.md`; they report through this folder.
