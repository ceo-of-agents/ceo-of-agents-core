# 0001. Initial setup of Acme Corp

- Date: 2026-01-01
- Summary: Org set up with its first departments
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Acme Corp (`ACMECO`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 10 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | company / company |
| 2 | Org name and id | Acme Corp / ACMECO |
| 3 | What the org is about | see `company/vision.md`; stage live in `company/strategy.md` |
| 4 | Chat language / file language | en / en |
| - | Your profile (technical or not) | non-technical |
| 5 | Departments | engineering (opus), finance (opus), operations (sonnet), legal (opus), design-brand (own agent brand-designer, replaces design-brand) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; finance: Alex (agent alex); operations: Alex (agent alex-operations); design-brand: Brand designer (agent brand-designer); CEO: Sam |
| 7 | Approval gates | framework table |
| 8 | Models (CoS / departments / workers) | opus / opus / one-down (CoS workers: sonnet) |
| 9 | Holding policy (companies) or employer rules (job) | https://git.example.com/acme/policies.git @ 3f2a9c1 (check: skipped) |
| 10 | Repositories | hq remote: https://github.com/acme/acme-corp-hq.git; product repos: acme/lights-firmware (code, private, protected), acme/lights-docs (docs, public, not protected); issues home: acme/lights-firmware; tracker: acme project 3; attribution: Claude Code default |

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
