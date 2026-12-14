# Unreleased: chat chapters with thread cards

In an app session the chief of staff now marks where a new topic starts in the chat with a chapter link, and keeps one short thread card per chapter in `company/threads/`. A message that starts with `[ceo-of-agents] Resume chapter:` loads only that card, so the CEO can go back to a topic without the old chat.

Why: a long chat covers many topics, and the old transcript is expensive and slow to re-read. A small card per chapter is the hq's memory of the topic, in the same way the hq is the memory for a continued session.

New schema `thread/1` (`schemas/threads.md`). All other schema versions stay as they are. The cards are opt-in by folder: nothing changes until `company/threads/` exists, and this migration creates it. The desktop app can then offer a one-time, opt-in backfill that writes cards for past chapters. Like every migration, it is applied by the chief of staff after the CEO's OK; there is no new mechanism.

### Edits

1. Create `company/threads/README.md` from `${CLAUDE_PLUGIN_ROOT}/templates/instance/company/threads/README.md`. If the folder or the file already exists, keep it.
2. `CLAUDE.md`, section "How to talk to the CEO": add this bullet right after the bullet that starts "In an app session, never give a terminal-only step" (copy it from `${CLAUDE_PLUGIN_ROOT}/templates/instance/CLAUDE.md`, the bullet that starts "In an app session, when the topic of the chat changes").
3. `CLAUDE.md`, table "Where things are": add the row `| Chat chapters: one card per topic | `company/threads/` (index: `README.md`) |` right after the row that starts "History behind state and initiative pages".
4. `operating-model.md`: add the section "Chat chapters (app sessions)" from `${CLAUDE_PLUGIN_ROOT}/templates/instance/operating-model.md`, copied as it is, right before the section "What lives where". In the "How to start" section, after the sentence that ends "the full status comes at your next normal start.", add: ` A first message that starts with `[ceo-of-agents] Resume chapter:` gets the same quiet start, then the CoS opens that chapter's card (see "Chat chapters (app sessions)").`
5. Cards that already exist in `company/threads/` (for example written by the app's backfill) and are not in `company/threads/README.md`: add one line each, `- [<title>](<slug>.md): <state>`, under a `## <theme>` heading taken from the card's frontmatter (replace `- none` when it is there). Cards with `source: backfill` are drafts: the chief of staff may refine them later. Read the frontmatter only.
6. No other file is changed. Existing `company/state.md`, `org.yaml` and the decision records stay as they are.

From now on, follow `${CLAUDE_PLUGIN_ROOT}/schemas/threads.md`: mark a chapter only when the topic changes (at most 5 new chapters per session), write the card from your own context, and warn the CEO when a card passes 400 words, the index passes 30 open threads, or a session adds more than 5 chapters.

Plain summary for the CEO: "Long chats are split into chapters you can come back to later, and I keep a short note for each one."

## Check after applying

- `company/threads/README.md` exists and has an entry for every card in `company/threads/` (or `- none`).
- `CLAUDE.md` has the chapter bullet and the table row, and stays within its boot-set budget (`sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"`).
- `operating-model.md` has the section "Chat chapters (app sessions)".
