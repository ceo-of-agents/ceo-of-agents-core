---
name: streams
description: Track long-running subjects as streams in an hq. Use when an item opens or closes, a decision is recorded, work or a scheduled result arrives, or the CEO asks where they stand on a subject, says it is over, wants it reopened, merged or split, asks to find streams or about an old initiative.
user-invocable: false
allowed-tools: Read Grep Glob Edit Write Bash(git remote) Bash(git remote -v) Bash(git pull) Bash(git pull --ff-only) Bash(git status:*) Bash(git add:*) Bash(git commit:*) Bash(mkdir:*) Bash(ls:*) Bash(wc:*) Bash(date:*)
---

# streams

The CEO sees a stream's title (a noun, 1 to 4 words) and `line`; show `question` only to propose opening, splitting or correcting.

Reply in `language.chat`; files in `language.files`, CEO-facing lines as in `${CLAUDE_PLUGIN_ROOT}/schemas/state.md`. `org.status` `closed` (`org.yaml`): say it is read-only, stop.

Only the CoS runs this. No `streams/`: propose `hq-version`, write nothing. Use titles, not slugs or paths.

`streams.py` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/streams.py"`, full in briefs. On `refused:`, fix the arguments. Shell text in single quotes (`'` as `'\''`), never double.

## Route

Match a fact to one stream or none, only if it helps answer the question (`streams/README.md`: `## Open` question and about, `## Closed` titles). Briefs name it. Read-only content records nothing. Pre-streams initiative: follow `${CLAUDE_PLUGIN_ROOT}/skills/streams/old-initiatives.md`.

**Same end, same stream:** a subject that would end with a stream is it: file there or propose merging.

## Note

In the open worker brief (no new spawn), same commit; no schema.

`streams.py note <slug> --kind K --text T [--ref R] [--date D] (--line "<answer>" | --line-unchanged)`

- Kinds: `decision`, `done`, `delivery`, `result`, `position`, `fact`. `decision` and `fact` need `--ref`.
- Text: one sentence, no codes, no `inbox/` link.
- `--line` if the answer changed. A linked topic's line or marked item that changes the answer is an event.
- `note` never reopens: on a new open item or decision, propose `reopen`; a no is `refuse reopen`.
- Fit check: question and about only.

A new item's since marker gets `stream <slug>` only if the app guard allows, never on a scheduled task's line: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check-streams.py" --app-line "<session line>"`.

## Catch up

Read the page, top 15 events, marked items; answer in 3-6 lines: `line`, last change, what waits on the CEO. Next commit, and after a stale line warning: `line <slug> (--line "<answer>" | --line-unchanged)`.

## Open, close, merge, split

Read `${CLAUDE_PLUGIN_ROOT}/schemas/stream.md` now. Only on the CEO's OK or ask.

- Before proposing or opening: `find --words '<text>'`. Same question or end: reopen or file there; only similar: new one with `similar_to`, name the old.
- Open: at least 5 facts on 2 days answering one question, or the CEO's ask. Never for the upkeep of the org (hq, agents, configuration, tool updates) unless it makes that, nor a whole product, app, repo, department or kind of work. `open --from <json> [--pick 1,3]`
- `close <slug> --text T [--line L]`, `reopen <slug> --text T`, `merge <a> --into <b> --text T`
- Split (`open` with split fields): only when the CEO asks, or a fit check finds 4 or more events that do not help answer. Work and its estimate, or rules and delivery, are one subject; size is no reason.

Writes go in worker briefs; you run only `list`, `find`, `group`, `open --show`, `check-streams.py`. Closing edits no item. One commit per merge or split.

## Proposals

When a group is due (weekly at most) or the CEO asks:

1. `group`: read all, unfiled list too, not memory; note `maybe closed` facts there.
2. One message: open, merge, close (line says done, no open item), split, fix a question or about; over 12 open, one merge or close. Nothing refused without new facts.
3. Brief: `proposed`, and `refuse open|split|merge ...` for each no.

## First streams

With history, when the CEO or a front end asks:

1. `list --estimate`: say the size.
2. One worker: `list`, then `list --part K --found <last answer>` per further part, no other file; save the final JSON outside the hq.
3. `open --from <json> --show`: show 30 first (title, line, question), then "Show {n} more"; if cut, say so, offer a retry.
4. A worker runs `open --from <json> --pick <chosen>`, then adds allowed markers in list order within the `state.md` budget; say how many did not fit.

## Check and commit

Commit front-end writes with your next one; a worker runs `tag --app-line '<session line>'` (or `--terminal`), `index` if needed, and rewrites its close event in the CEO lines' language if needed.

Run `check-streams.py` (path in Note); fix each `problem:`, run what a groups `warning:` names. If it cannot run, commit and say `Streams check skipped: <reason>`.

Commit with notice (`hq-commit`): a line to the CEO, `docs: open stream <slug>`, the session's attribution lines, or the running skill's commit. Then `git push origin HEAD` if a remote exists.

No public repo gets stream names, paths or content.
