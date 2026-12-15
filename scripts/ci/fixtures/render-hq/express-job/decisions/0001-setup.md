# 0001. Initial setup of Il mio lavoro

- Date: 2026-01-01
- Summary: Org configurata con i primi reparti
- Status: accepted
- Card: none
- Decided by: ceo

## Context

Il mio lavoro (`IML`) was set up with ceo-of-agents 0.0.0-golden. The setup wizard asked 3 question groups; rows marked not applicable were skipped. Services read at setup to pre-fill answers (read-only, only those marked as this org's; nothing granted): none. The answers below are the starting configuration. They live in `org.yaml`, which stays the source of truth for the current values.

The express path was used: four answers were given (language, purpose, name, departments) and every other answer took its documented default (`schemas/setup-answers.yaml`, "Express path"). Defaults taken:

- `about.why`: not decided yet
- `about.stage`: new in the role
- `names.cos`: Chief of staff
- `names.ceo`: later
- `names.departments.operations`: Operations
- `names.departments.engineering`: Engineering
- `gates`: accept
- `models.cos`: opus
- `models.departments`: opus
- `remote.hq`: none
- `remote.hosted_on`: undecided
- `attribution`: default
- `enable_plugin`: true
- `employer_rules`: none
- `repos`: none
- `roadmap`: none

## Options

Each question offered the framework's listed choices or a custom answer. The answers chosen are listed under Decision.

## Decision

| # | Question | Answer |
|---|---|---|
| 1 | Purpose and level | job / company |
| 2 | Org name and id | Il mio lavoro / IML |
| 3 | What the org is about | see `company/vision.md`; stage new in the role in `company/strategy.md` |
| 4 | Chat language / file language | it / en |
| - | Your profile (technical or not) | technical |
| 5 | Departments | operations (opus), engineering (opus) |
| 6 | Names or personas (CoS, departments, CEO) | CoS: Chief of staff; CEO: deferred (IML-A1) |
| 7 | Approval gates | framework table |
| 8 | Models (CoS / departments / workers) | opus / opus / one-down (CoS workers: sonnet) |
| 9 | Holding policy (companies) or employer rules (job) | not applicable (job); employer rules: none |
| 10 | Repositories | hq remote: none, hosted on: not decided; product repos: none; issues home: none; tracker: none; attribution: Claude Code default |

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
