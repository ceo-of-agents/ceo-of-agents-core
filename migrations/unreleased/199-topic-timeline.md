# Unreleased: chat topics without states, with a line and period summaries

Chat topic cards in `company/threads/` no longer have a state (open, waiting, closed) or a theme. Each card now has a short `line`, one sentence in the second person that says where the CEO stands on the topic, so a front end can show the chat as a timeline of topics. The chief of staff starts fewer, broader topics, and writes one short sentence about every closed week, month, quarter and year that has topics, in a new file, `company/threads/period-summaries.json`.

Why: the states needed upkeep and said little (a topic is rarely "closed"), pending items already live in the pending list, and a long chat reads better as a few broad topics placed in time, each with one line about where you stand, than as many small chapters in groups.

Schema changes: the topic card goes from `thread/1` to `thread/2` (`schemas/threads.md`), and a new file schema `periods/1` holds the period summaries. All other schema versions stay as they are. A card reader accepts both card versions and ignores `state`, `closed`, `pending`, `theme` and "Still open"; but the desktop app must be updated first, because an older app reports `thread/2` cards as an unknown schema.

### Edits

1. `CLAUDE.md`, section "How to talk to the CEO": replace the bullet that starts "In an app session, when the topic of the chat changes" with the bullet that starts "In an app session, when the subject of the chat changes" from `${CLAUDE_PLUGIN_ROOT}/templates/instance/CLAUDE.md` (copy it as it is). The old text is: "when the topic of the chat changes, open your reply with a chapter link `[Price for the beta](coa:chapter/price-for-the-beta)` and keep a thread card per chapter in `company/threads/`; a first line `[ceo-of-agents] Resume chapter:` loads only that card (plugin's `schemas/threads.md`)."
2. `operating-model.md`: replace the whole section "Chat chapters (app sessions)", from its heading up to the next `## ` heading, with the same section from `${CLAUDE_PLUGIN_ROOT}/templates/instance/operating-model.md`, copied as it is. Leave the sentence about `[ceo-of-agents] Resume chapter:` in "How to start" as it is.
3. Create `company/threads/period-summaries.json` from `${CLAUDE_PLUGIN_ROOT}/templates/instance/company/threads/period-summaries.json`, if it is missing (if the folder is missing, create it first). If the file exists, keep it. Step 6 fills it.
4. For every card `company/threads/<slug>.md` except `README.md`, one by one, from the card's own text only (never read an old chat or a transcript):
   - `schema: thread/1` becomes `schema: thread/2`. A card that is already `thread/2` is left alone.
   - Add `line`: one sentence on a single line, 1 to 160 characters, in the second person and in the chat language (`language.chat` in `org.yaml`), written from the card's section "Where it stands" (from "Summary" if that section is empty): where the CEO stands now on the topic, what was decided and what is next. No codes, no pending counts, no quotes around titles. Quote the value in YAML if it contains a colon followed by a space.
   - Add `line_as_of`: the card's `updated` date.
   - Keep `title`, `opened`, `updated` and `source` as they are.
   - Remove `state`, `closed`, `pending` and `theme` from the frontmatter, and remove the section "Still open" with its lines. Leave the other sections as they are.
   - Do not add `resumed_from` (a migration cannot know it).
5. Rebuild `company/threads/README.md`: replace its text with the text of `${CLAUDE_PLUGIN_ROOT}/templates/instance/company/threads/README.md` above the final `- none`, then list every card, grouped under one `## YYYY-MM` heading per month of its `opened` date (newest month first, newest `opened` first inside a month), as `- [<title>](<slug>.md): <opened> to <updated>`. Without cards keep the final `- none`. The old theme headings and states disappear. Each card is listed once.
6. Fill `company/threads/period-summaries.json` (set `"schema": "periods/1"` if it is missing). Today's date decides which periods are closed: a period is closed when its last day is before today. For every closed ISO week (`YYYY-Www`), month (`YYYY-MM`), calendar quarter (`YYYY-Qn`) and year (`YYYY`) that has at least one card whose `opened` date falls in it, add one entry `"<key>": { "text": "<sentence>", "written": "<today>" }` that is not there yet. No entry for open periods (the current week, month, quarter and year), none for periods with no cards. Each sentence is written from the `title` and `line` of the cards of that period only (for a month, quarter or year it may also use the sentences of its closed sub-periods): one sentence on a single line, second person, past tense, in the chat language, about what happened, at most 100 characters, no codes, no pending counts, no topic titles in quotes. Keys are in chronological order. This is the same step the session start repeats later for periods that close after today; it never rewrites an existing entry.
7. No other file is changed. `company/state.md`, `org.yaml` (apart from `framework_version`) and the decision records stay as they are.

From now on, follow `${CLAUDE_PLUGIN_ROOT}/schemas/threads.md`: start a new topic only when the subject changes (the same slug if it had messages in the last 14 days, a new card with `resumed_from` after 14 or more days), at most 3 new topics per session; rewrite a topic's `line` and `line_as_of` when the topic changes, the chat ends, or the CEO's position changes; and warn the CEO when a card passes 400 words, a session starts more than 3 new topics, or more than 40 topics were started in one month. The `session-start` skill now writes the period summaries at the start of a session.

Plain summary for the CEO: "Chat topics no longer have states; each one now has a short line saying where you stand."

## Check after applying

- Every card in `company/threads/` is `schema: thread/2` with `line`, `line_as_of`, `opened`, `updated` and `source`, has no `state`, `closed`, `pending` or `theme`, and has no "Still open" section: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check-threads.py" --complete` from the hq root prints `verdict: ok` (it also checks the index and the period summaries file below). In the app, the topics show with no problems.
- `company/threads/README.md` lists every card once, under `## YYYY-MM` headings, with no state and no theme.
- `company/threads/period-summaries.json` parses as `periods/1`, has one entry for every closed period that has cards, and no entry for an open period or a period with no cards.
- `CLAUDE.md` has the new chapter bullet and stays within its boot-set budget (`sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"`).
- `operating-model.md` has the section "Chat chapters (app sessions)" with the 14 day rule and no mention of open threads.
