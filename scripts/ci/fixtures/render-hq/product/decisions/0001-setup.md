# 0001. Initial setup of Acme

- Date: 2026-01-01
- Summary: Org set up with its first departments
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Acme (`ACME`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 10 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | product / company |
| 2 | Org name and id | Acme / ACME |
| 3 | What the org is about | see `company/vision.md`; stage building in `company/strategy.md` |
| 4 | Chat language / file language | en / en |
| - | Your profile (technical or not) | technical |
| 5 | Departments | engineering (opus, workers on opus), legal (opus, changed), support (sonnet), reviewer (own agent some-plugin:reviewer) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; engineering: Mike (agent mike); support: Sam (agent sam); reviewer: Reviewer (agent some-plugin:reviewer); CEO: deferred (ACME-A2) |
| 7 | Approval gates | framework table |
| 8 | Models (CoS / departments / workers) | opus / opus / one-down (CoS workers: sonnet) |
| 9 | Holding policy (companies) or employer rules (job) | none |
| 10 | Repositories | hq remote: https://github.com/acme/acme-hq.git; product repos: acme/acme-app (code, public, not protected), acme/acme-site (site, private, protected, planned); issues home: acme/acme-app; tracker: acme project 1; attribution: Claude Code default |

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
