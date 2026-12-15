# 0001. Initial setup of Me

- Date: 2026-01-01
- Summary: Org configurata con i primi reparti
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Me (`ME`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 9 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | personal / company |
| 2 | Org name and id | Me / ME |
| 3 | What the org is about | see `company/vision.md`; stage setting up in `company/strategy.md` |
| 4 | Chat language / file language | it / en |
| - | Your profile (technical or not) | non-technical |
| 5 | Departments | health (sonnet), money (sonnet, changed), paperwork (sonnet), travel (sonnet) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; CEO: deferred (ME-A1) |
| 7 | Approval gates | framework table |
| 8 | Models (CoS / departments / workers) | opus / sonnet / one-down (CoS workers: haiku) |
| 9 | Holding policy (companies) or employer rules (job) | not applicable (personal) |
| 10 | Repositories | hq remote: none; attribution: none |

## Consequences

- hq was generated with the structure described in `CLAUDE.md` and `operating-model.md`.
- Changing any of these answers later is a new decision record plus the matching edit in `org.yaml`.
- Every department starts with no connectors. A connector is granted later through a decision card with a one-line reason.
- No connector is forbidden in `org.yaml` at setup. One is added to `accounts.forbidden_connectors` later only through a decision card. Agents never use another account's connectors for this org.
- Gates can only be moved to a stricter tier where a holding policy applies.
- Personal data lives only in `private/`, which git ignores; it stays on this computer. Tracked files hold structure, decisions and pointers only.

## Links

- `org.yaml`
- `company/vision.md`
- `operating-model.md`
