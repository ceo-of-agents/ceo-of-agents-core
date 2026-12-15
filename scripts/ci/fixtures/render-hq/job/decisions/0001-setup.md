# 0001. Initial setup of Acme job

- Date: 2026-01-01
- Summary: Org set up with its first departments
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Acme job (`ACMEJOB`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 10 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | job / company |
| 2 | Org name and id | Acme job / ACMEJOB |
| 3 | What the org is about | see `company/vision.md`; stage settled in `company/strategy.md` |
| 4 | Chat language / file language | en / en |
| - | Your profile (technical or not) | technical |
| 5 | Departments | operations (sonnet), meeting-notes (sonnet) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; CEO: deferred (ACMEJOB-A1) |
| 7 | Approval gates | framework table |
| 8 | Models (CoS / departments / workers) | opus / sonnet / one-down (CoS workers: haiku) |
| 9 | Holding policy (companies) or employer rules (job) | not applicable (job); employer rules: https://intranet.example.com/rules-on-data-and-ai |
| 10 | Repositories | hq remote: deferred (ACMEJOB-A2), hosted on: not decided; product repos: none; issues home: none; tracker: none; attribution: none |

## Consequences

- hq was generated with the structure described in `CLAUDE.md` and `operating-model.md`.
- Changing any of these answers later is a new decision record plus the matching edit in `org.yaml`.
- Every department starts with no connectors. A connector is granted later through a decision card with a one-line reason.
- No connector is forbidden in `org.yaml` at setup. One is added to `accounts.forbidden_connectors` later only through a decision card. Agents never use another account's connectors for this org.
- Gates can only be moved to a stricter tier where a holding policy applies.
- Product repos and the roadmap tracker live in `repos:` and `tracker:` in `org.yaml`. They are facts, not decisions: the CoS keeps them current with a one-line confirmation and no new record, and asks for the local clone paths on each machine (`accounts.local.yaml`).

## Links

- `org.yaml`
- `company/vision.md`
- `operating-model.md`
