# 0001. Initial setup of Acme Holding

- Date: 2026-01-01
- Summary: Org set up with its first departments
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Acme Holding (`ACMEHQ`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 9 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | company / holding |
| 2 | Org name and id | Acme Holding / ACMEHQ |
| 3 | What the org is about | see `company/vision.md`; stage starting in `company/strategy.md` |
| 4 | Chat language / file language | en / en |
| - | Your profile (technical or not) | non-technical |
| 5 | Departments | legal (opus), tax (opus) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; CEO: deferred (ACMEHQ-A1) |
| 7 | Approval gates | framework table with changes: comments free -> notice |
| 8 | Models (CoS / departments / workers) | opus / opus / one-down (CoS workers: sonnet) |
| 9 | Holding policy (companies) or employer rules (job) | not applicable (holding) |
| 10 | Repositories | hq remote: none; policies repo: /home/me/acme/policies, remote: none; attribution: deferred (ACMEHQ-A2) |

## Consequences

- hq was generated with the structure described in `CLAUDE.md` and `operating-model.md`.
- Changing any of these answers later is a new decision record plus the matching edit in `org.yaml`.
- Every department starts with no connectors. A connector is granted later through a decision card with a one-line reason.
- No connector is forbidden in `org.yaml` at setup. One is added to `accounts.forbidden_connectors` later only through a decision card. Agents never use another account's connectors for this org.
- Gates can only be moved to a stricter tier where a holding policy applies.

## Links

- `org.yaml`
- `company/vision.md`
- `operating-model.md`
