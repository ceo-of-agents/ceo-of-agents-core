# Unreleased: the items of a stream are grouped in the waiting list

In "Waiting on the CEO", two or more items of the same open stream now sit under one generated parent with the stream's title. A script keeps these groups: every writing command of `streams.py` brings them up to date, streams created later included, and `streams.py index` alone does it too. Items already open are grouped once, by this step.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`, `company/pending-order.md` stays `pending-order/1`.

## Group the items already open

If `streams/README.md` exists, run this from the hq root, in the migration's commit:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/streams.py" index
```

It may change `company/state.md`, `company/pending-order.md` and `streams/README.md`. When it notes that the items of a stream stay loose because `company/state.md` would be over its budget, tell the CEO in one line. With no `streams/`, skip this step.

Plain summary for the CEO: the items of one stream now show together in your pending list, under the stream's name.

## Check after applying

- With `streams/`, `check-streams.py` does not warn that the groups of the waiting list are out of date.
- `check-boot-set.sh` reports no pending line nested wrongly.
- Every item that was open before is still in "Waiting on the CEO", once.
