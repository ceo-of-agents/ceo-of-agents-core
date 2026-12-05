# Unreleased: the lines the CEO reads are written in the chat language

The lines that the desktop app shows straight to the CEO are now written in the chat language (`language.chat` in `org.yaml`): the pending list (title and text of each line), the decision cards, and the title, goal, state, next step and summary of each initiative, with the initiative's lines in `company/state.md` and `initiatives/README.md`. Every other file stays in the file language (`language.files`). Codes, urgency, kind, the `(since ...)` marker, field keys, section headings, paths and links stay as they are. The plugin's `schemas/state.md` ("Language of CEO-facing lines") holds the rule; `schemas/decision-card.md`, `schemas/initiative.md` and the skills point to it.

Why: the app shows these lines as they are, so a CEO whose chat language differs from the file language read them in the wrong language. A holding policy can still fix the language: with `language.files` pinned, these lines follow it too, unless the policy sets the new optional key `language.ceo_lines: chat`.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1` and the holding policy file stays `policy/1`. The change is backward compatible: `language.ceo_lines` is optional (absent means `files`), and a reader accepts a line in either language.

This note is not retroactive for content. It changes only the rule text in `CLAUDE.md`, `operating-model.md`, the card skeleton in `company/decision-queue.md` and the intro of `initiatives/README.md`. Existing pending lines, decision cards and initiative pages are not touched in the migration commit: each one is rewritten in the chat language the next time it is written or edited for any reason, so a list with lines in both languages is expected and valid. When `language.chat` equals `language.files`, the content rule has no effect.

Plain summary for the CEO: "From now on the lines you read, your pending list, the decision cards and the initiative summaries, are written in your language, even when the files are in another one. I only changed my instructions now. Your existing items are rewritten the next time I touch them."

## Edits

How to apply, for the whole note. Do the edits in order and apply them in one commit. In the hq the placeholders are rendered: `<ORG_ID>` below stands for the hq's org id, `<chat language>` for its chat language code (`language.chat` in `org.yaml`) and `<file language>` for its file language code (`language.files`). Find each place by its `##` heading, not by line number. Compare the hq's text with the "Old text"; if it matches with only small differences (a word, a name, punctuation), treat it as a match and replace it with the "New text", with the hq's values in place of the placeholders. If the CEO has substantially customized a part, keep the custom text and tell the CEO. Skip an edit that names a part the hq does not have. Do not touch the content of any pending line, decision card or initiative page: they change at their next write, not now.

### A. In `CLAUDE.md`

A1. In "## Language", after the second bullet:

Old text:

```
- Every file, record, brief and handoff in hq is in **<file language>**.
```

New text:

```
- Every file, record, brief and handoff in hq is in **<file language>**.
- Exception: the lines the CEO reads (pending list, decision cards, initiative summaries) are in **<chat language>**; with a pinned holding policy they follow its `language.files`, unless it sets `language.ceo_lines: chat` (plugin's `schemas/state.md`, "Language of CEO-facing lines").
```

A2. In "## The CEO pending list", the bullet about titles:

Old text:

```
- Every item has a title (3 to 6 words in <chat language>, plain words) in bold after the kind: `**<title>**: ` (plugin's `schemas/state.md`, "Titles").
```

New text:

```
- Every item has a title (3 to 6 words in <chat language>, plain words) in bold after the kind: `**<title>**: ` (plugin's `schemas/state.md`, "Titles"). The whole line after the code, urgency and kind is in <chat language>, not only the title ("Language of CEO-facing lines", same file).
```

### B. In `operating-model.md`

B1. In "## The pending list and codes", the first paragraph:

Old text:

```
Each line also says what it needs from the CEO: `{ok}` (approve, then the CoS does it), `{do}` (the CEO does it) or `{decide}` (a decision card).
```

New text:

```
Each line also says what it needs from the CEO: `{ok}` (approve, then the CoS does it), `{do}` (the CEO does it) or `{decide}` (a decision card). The lines you read (pending list, decision cards, initiative summaries) are written in your chat language, everything else in the file language (`schemas/state.md`, "Language of CEO-facing lines" in the plugin).
```

### C. In `company/decision-queue.md`

C1. In the card skeleton comment, the first line:

Old text:

```
<!-- Card skeleton (a template, not a card; one card per open decision, own D code, never reused):
```

New text:

```
<!-- Card skeleton (a template, not a card; one card per open decision, own D code, never reused; the title and every text the CEO reads on the card are in the chat language):
```

### D. In `initiatives/README.md`

D1. In the intro, the sentence about the line format (skip this edit if the hq has no `initiatives/README.md`):

Old text:

```
One line per initiative: `- [<slug>](<slug>/status.md): <goal in a few words>; <state>, updated YYYY-MM-DD`.
```

New text:

```
One line per initiative, in the chat language: `- [<slug>](<slug>/status.md): <goal in a few words>; <state>, updated YYYY-MM-DD`.
```

## Check after applying

- `CLAUDE.md` has the "Exception:" bullet in "## Language" and, in "## The CEO pending list", the sentence "The whole line after the code, urgency and kind is in <chat language>".
- `operating-model.md` says in "## The pending list and codes" that the lines the CEO reads are in the chat language.
- The card skeleton comment in `company/decision-queue.md` says the title and the card text are in the chat language, and `initiatives/README.md` (if present) says each line is in the chat language.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under its budget.
- No pending line, decision card, initiative page or other content was changed by this migration; only the rule texts above.
