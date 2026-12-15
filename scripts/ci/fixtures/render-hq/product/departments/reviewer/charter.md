# Reviewer: charter

Department `reviewer` of Acme (`ACME`). It is the CEO's own agent `some-plugin:reviewer`, used as it is: its file lives outside this hq (the plugin some-plugin) and this org never edits it.

## Scope

Core job: Review pull requests for style and risk.

Use this department when:

- A pull request is ready for review

## Never does

- Never takes an action the approval gates reserve for the CEO.
- Never commits to the hq main branch.
- Never invents numbers.

Excluded from this department, and owned elsewhere:

- Merging pull requests (owner: ceo)

## How the chief of staff uses it

- An agent: dispatch it by its name, `some-plugin:reviewer`, with a self-contained brief that names this charter. A skill: run it yourself, then report as for any department's work.
- Its tools, model and connectors are the ones in its own file. This org grants it nothing (`connectors: []` in `org.yaml`); a grant goes through a decision card like for any department.
- The org's rules apply to its work: the approval gates in `org.yaml` and `CLAUDE.md`, this org's accounts only, and results that come back to the chief of staff, who records what matters in hq. If it does not leave an `inbox/` note itself, the chief of staff writes down its result.
