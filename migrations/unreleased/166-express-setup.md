# Unreleased: express setup with documented defaults

The setup wizard (`init-fleet`) offers a short path: after the language and the requirements list, the CEO chooses "Express" (four questions: language, purpose, name, departments; every other setting takes a documented default, all listed in the summary and changeable before anything is written) or "Full setup (advanced)", which is unchanged. The rule "nothing is preselected" now applies to the full path only. The answers file gains an optional `mode: express`, so a front-end or script can give only those four answers and get the same defaults.

Why: the full wizard asks every question and takes a long first run for a non-technical user.

No schema version changes (`setup-answers/1` stays: the new key `mode` is optional and a file without it behaves as before) and no change to a generated hq: only the setup skill, the answers file schema, its checker and the catalog README changed, which an existing hq does not hold. An express setup records, in its first decision record, which defaults it took.

Plain summary for the CEO: "Nothing changes in your org. Setup now has a short Express path for new orgs."

## Edits

No edit is needed in an existing hq.

## Check after applying

- `framework_version` in `org.yaml` and `company/state.md` matches the new version.
