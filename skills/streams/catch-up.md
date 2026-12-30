# Catch up on a stream

Part of the `streams` skill. Format and rules: `${CLAUDE_PLUGIN_ROOT}/schemas/stream.md`, "`state.md`".

Run `streams.py state <slug>`. It prints how the state stands, the line, the last event, what waits on the CEO, the state so far when it still holds, and the events to read. Read nothing else. If it is refused, read the page and the top 15 events instead, and fix the diary in the next commit.

## The CEO asks where they stand

Answer in 3 to 6 lines from that output: the line, the last change, the open questions, what waits on the CEO. New events win over the state so far. Titles only: no citations, slugs or paths.

Then, unless it says `current`, rebuild the state in the next commit, with `line <slug> (--line "<answer>" | --line-unchanged)` first. A closed stream is rebuilt only when the CEO asks about it.

## Before an item

Before drafting an item or a decision card for a stream, rebuild the state if it is behind, in the same commit. Then use what the stream adds: who raised it before, what was tried or decided, which open question it answers. A decision card cites the events in its Context.

## Rebuild

A worker does it, after every other write to that stream:

1. `streams.py state <slug>`. Stop at `current`.
2. Write JSON to a file outside the hq, from that output only: `{"read": "<the id after read:>", "summary": [...], "stands": [...], "questions": [...]}`.
   - `summary`: at most 5 lines, aim for 3, what the stream is about and how it got here.
   - `stands`: at most 2 lines that add to the line, or `[]`. The script puts the line first.
   - `questions`: what is unknown or undecided, or `[]`. Drop one that an event answered.
   - Each line ends with its events, `(2026-03-04 decision)` or `(2026-03-04 decision, 2026-02-20 done)`. No codes. Nothing the events do not say. The language and voice of CEO-facing lines.
3. `streams.py state <slug> --from <file>`. On `refused:`, fix the line it names; if the diary changed, start again.
