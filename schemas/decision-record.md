# Schema: decision record (`decisions/NNNN-<slug>.md`)

A decision record captures one answered decision. Records are immutable once written.

## Filename and numbering

`decisions/NNNN-<kebab-slug>.md`, where NNNN is four digits. Next number = highest existing + 1. The record number (NNNN) is separate from the card code (`ACME-D3`); the card is referenced in the `Card` line.

## Format (exact)

```
# NNNN. <Title>
- Date: YYYY-MM-DD
- Summary: <one plain line in language.chat: what was decided, at most 80 characters>
- Status: accepted            # accepted | superseded by NNNN | amended by NNNN
- Card: ACME-D3               # or: none
- Decided by: <ceo role id>
## Context
## Options
## Decision
## Consequences
## Links
```

## Field rules

- `Summary`: one plain line in `language.chat` of org.yaml saying what was decided, at most 80 characters. The CoS uses it with the CEO instead of the record number (it never says "decision 0061" alone). It is written when the record is created and equals the Summary cell in the index.
- `Status` values: `accepted`, `superseded by NNNN`, `amended by NNNN`.
- `Card`: the D code of the card this record answers, or `none` (for example the setup record 0001).
- `Decided by`: the CEO role id from org.yaml (`ceo.role_id`).
- Options: lettered `(a)`, `(b)`, ... or bullets. Decision starts by naming the chosen option, then bullets. Keep each section short.

## Immutability

Never rewrite history. To change a decision, write a new record and update ONLY the `Status` line of the old record to `superseded by NNNN` or `amended by NNNN`. Nothing else in an old record may change, with one exception: the `Summary` line may be added to a record that has none (a record written before summaries existed), together with its cell in the index. The migration that introduced summaries added one to every existing record, and a new record always has one; a record found without one is given it before it is cited. `decisions/README.md` is the index.

## Index: decisions/README.md

A table with exactly these columns:

```
| # | Decision | Date | Status | Summary |
|---|---|---|---|---|
| [0001](0001-setup.md) | Setup | 2026-01-15 | accepted | Org set up with two departments |
```

The index Status mirrors the record's Status line, and Summary mirrors its Summary line (an empty cell only for a record from an hq not yet migrated).

## Minimal valid example

```markdown
# 0002. Flat monthly price for the beta
- Date: 2026-01-16
- Summary: Flat monthly price for the beta, reviewed after 3 months
- Status: accepted
- Card: ACME-D3
- Decided by: ceo

## Context
The beta has no pricing; usage-based pricing was proposed by business.

## Options
- (a) Usage-based pricing from launch
- (b) Flat monthly price, revisit after 3 months

## Decision
(b). Flat monthly price; review after 3 months of data.

## Consequences
- Finance models revenue as testers x flat price.
- State.md Key numbers gets a pricing line once set.

## Links
- company/decision-queue.md (card removed in the same commit)
```

## Validation checklist

- Filename is four digits plus kebab slug; the number is unique and equals the number in the title.
- Header bullets present in order: Date, Summary, Status, Card, Decided by (a record from an hq not yet migrated may lack Summary; readers accept it).
- The five H2 headings exist, in order.
- `Status` is one of the three allowed forms; a `superseded by` or `amended by` target record exists.
- `Card` code, when not `none`, no longer appears in decision-queue.md or state.md.
- A row exists in decisions/README.md with the same number, date, status and summary.
- `Summary` is one line, at most 80 characters.
- If the record is older than the current commit, only its Status line (and, once, an added Summary line) differs from its first committed version.
