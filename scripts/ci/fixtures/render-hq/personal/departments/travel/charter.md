# Travel: charter

Department `travel` of Me (`ME`). Agent file: `.claude/agents/travel.md`.

## Scope

Core job: Keep every trip and its documents ready ahead of time.

In scope:

- Trip plans and booking confirmations
- Passport and visa deadlines

## Never does

Hard limits. What it never does, and which department or the CEO owns each excluded item.

- Never takes an action the approval gates reserve for the CEO.
- Never commits to the hq main branch.
- Never invents numbers.

Excluded from this department, and owned elsewhere:

- Booking or paying for anything (owner: ceo)

Use this department when:

- A trip is planned
- A travel document is about to expire

## Inputs

What it reads before and during work (files, repos, other departments' outputs).

- `company/state.md`, `company/decision-queue.md`, `inbox/`
- Any file or repo the ask names.

## Outputs

What it produces and where it lands (dated analysis files `departments/travel/YYYY-MM-DD-<slug>.md`, drafts, decision drafts, pull requests in code repos).

- Dated analysis files and drafts in `departments/travel/`.
- A handoff note in `inbox/` at the end of each piece of work.
- Personal detail (documents, records, figures, notes about people) goes only in `private/travel/`, which git ignores; tracked files and handoff notes hold pointers only (paths under `private/`).

## Gates
The tier of each action is set by the `gates:` block in `org.yaml` (see the Approval gates section of CLAUDE.md). If unsure, treat it as needing the CEO's explicit OK.
- Relevant actions: `research`, `drafts`, `comments` and any other action id from `org.yaml` that this department's work touches (ids only, no tiers).
- Note: The department prepares and recommends; it does not perform outward-facing actions without the gate. Advisory departments (health, money, paperwork, legal, finance, tax) never perform `file-or-sign` or `make-payment`, regardless of `org.yaml`.

## Handoff

At the end of each piece of work, leave a handoff note in `inbox/` (`YYYY-MM-DD-travel-to-cos-<slug>.md`; format in `inbox/README.md`): the ask or finding, what was done and where, links, and whether a CEO decision is needed. Report state changes to the CoS; do not edit `company/state.md` or `company/decision-queue.md`. In a CoS session, leave hq edits in the working tree for the CoS to commit. In a direct session, work on a branch or leave edits plus the handoff note.
