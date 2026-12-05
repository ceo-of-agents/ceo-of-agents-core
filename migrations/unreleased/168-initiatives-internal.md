# Unreleased: initiatives stay internal to the chief of staff

The chief of staff keeps initiatives (the `initiatives/` folders, the `initiatives` skill and its schema) as its own working memory, and no longer presents them to the CEO as a concept. In status, briefs and chat it talks about the work itself, by plain title and state, never as an "initiative" or by slug.

No schema changes: the initiative folders, `status.md` files and their budgets are unchanged. Only wording in existing hq files changes; nothing in the hq is moved or rewritten beyond it.

## Edits

1. `CLAUDE.md`, "## Language": in the "Exception:" bullet, replace "initiative summaries" with "summaries of ongoing work".
2. `CLAUDE.md`, "## How to talk to the CEO": add this bullet before "Give context when naming a thing": "Initiatives (`initiatives/`) are your own working memory for work that spans sessions. Never present them to the CEO as a concept: no "initiative", slug or folder path in status, briefs or chat, and no "I opened an initiative". Talk about the work itself, by its plain title and where it stands."
3. `operating-model.md`: in "The pending list and codes", replace "initiative summaries" with "summaries of ongoing work". In "Documents", "Where they go", after "gets an initiative, `initiatives/<slug>/`," insert "the CoS's own working memory," and after "which it opens with the `initiatives` skill" insert "and does not present to you as a concept (it talks about the work itself)".
4. `initiatives/README.md` (if present): in the first paragraph, before "The chief of staff opens, updates and closes initiatives;", add the sentence "These folders are the chief of staff's working memory, not something it presents to the CEO."
5. `org.yaml`, if a comment mentions "initiative summaries", it may be reworded to "summaries of ongoing work".

Plain summary for the CEO: From now on I keep track of long-running work in my own notes and talk to you about the work itself, without the word "initiative"; nothing about your files or decisions changes.

## Check after applying

- `CLAUDE.md` no longer contains "initiative summaries" and has the bullet that says initiatives are not presented to the CEO.
- `operating-model.md` no longer contains "initiative summaries".
- The `initiatives/` folders and every `status.md` are untouched.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under its budget.
