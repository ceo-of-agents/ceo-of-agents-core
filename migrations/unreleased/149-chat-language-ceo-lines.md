# Unreleased: the lines the CEO reads are written in the chat language

The lines that the desktop app shows straight to the CEO are now written in the chat language (`language.chat` in `org.yaml`): the pending list (title and text of each line), the decision cards, and the title, goal, state, next step and summary of each initiative, with the initiative's lines in `company/state.md` and `initiatives/README.md`. Every other file stays in the file language (`language.files`). Codes, urgency, kind, the `(since ...)` marker, field keys, section headings, paths and links stay as they are. The plugin's `schemas/state.md` ("Language of CEO-facing lines") holds the rule; `schemas/decision-card.md`, `schemas/initiative.md` and the skills point to it.

Why: the app shows these lines as they are, so a CEO whose chat language differs from the file language read them in the wrong language. A holding policy can still fix the language: with `language.files` pinned, these lines follow it too, unless the policy sets the new optional key `language.ceo_lines: chat`.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1` and the holding policy file stays `policy/1`. The change is backward compatible: `language.ceo_lines` is optional (absent means `files`), and a reader accepts a line in either language.

This note changes the rule texts (A to D) and, when the effective language of the CEO-facing lines differs from `language.files`, rewrites the existing CEO-facing content in that language in the same commit (step E), so everything the CEO reads uses the new language from the update on. When `language.chat` equals `language.files`, nothing in the content changes.

Plain summary for the CEO: "From now on the lines you read, your pending list, the decision cards and the initiative summaries, are written in your language, even when the files are in another one. I changed my instructions and I translated your existing items now, faithfully, with nothing added."

## Edits

How to apply, for the whole note. Do the edits in order and apply them in one commit. In the hq the placeholders are rendered: `<ORG_ID>` below stands for the hq's org id, `<chat language>` for its chat language code (`language.chat` in `org.yaml`) and `<file language>` for its file language code (`language.files`). Find each place by its `##` heading, not by line number. Compare the hq's text with the "Old text"; if it matches with only small differences (a word, a name, punctuation), treat it as a match and replace it with the "New text", with the hq's values in place of the placeholders. If the CEO has substantially customized a part, keep the custom text and tell the CEO. Skip an edit that names a part the hq does not have. Apply step E after A to D, in the same commit.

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

### E. Rewrite the existing CEO-facing lines

Effective language: `language.chat`, except when `org.yaml` pins a holding policy (`policy:`) whose `language.files` is set and whose `language.ceo_lines` is absent or `files`: then it is the policy's `language.files`. If the effective language equals `language.files` of `org.yaml`, skip step E entirely.

Rules for every rewrite: translate faithfully into the effective language, never add, drop or change facts. Keep literal: codes, `[urgency]`, `{kind}`, the `(since YYYY-MM-DD)` marker, `(as of ...)` dates, links, URLs, paths, file names, command text, issue and pull request numbers, field keys and their machine values, section headings and frontmatter. Text already in the effective language stays as it is (for example the titles added by 0.28.0). Find each part by its heading, not by line number. Do not change `next_action` and `next_decision`.

E1. `company/state.md`, "Waiting on the CEO", and the D lines of "Open decisions" if the hq has that section: for every current line, children included, rewrite the text after the bold `**<title>**: ` (and the title itself only if it is not already in the effective language). Every line stays at most 300 characters (budget: the plugin's `schemas/boot-set.md`). If a translated line would go over, rewrite it shorter, keeping its code, urgency, kind, `since` date and links, and move the detail you cut to `company/log.md` word for word, as a dated entry (`schemas/log.md`).

E2. `company/decision-queue.md`: for every open card (`status: open`), rewrite the question in the `## <ORG_ID>-D<n>: <question>` heading and the text of Context, Options and Recommendation (and `title` if it is not already in the effective language). Do not touch the field keys or their values, the skeleton comment (step C handles it) or closed cards.

E3. For each open initiative (not done or archived; see the frontmatter of its `status.md`): in `initiatives/<slug>/status.md`, the `# <Title>` line and the text under `## Goal`, `## State`, `## Next step` and `## Summary`; the initiative's line in "Products and status" of `company/state.md`; its line in `initiatives/README.md`. Headings, frontmatter and `## Links` stay. Each page stays within its budget (4 KiB, lines at most 300 characters); detail cut to fit goes word for word to `initiatives/<slug>/log.md`.

If a line or a part was edited by the CEO and does not follow its format, or cannot be matched, skip it and report it to the CEO in the summary of the update.

## Check after applying

- `CLAUDE.md` has the "Exception:" bullet in "## Language" and, in "## The CEO pending list", the sentence "The whole line after the code, urgency and kind is in <chat language>".
- `operating-model.md` says in "## The pending list and codes" that the lines the CEO reads are in the chat language.
- The card skeleton comment in `company/decision-queue.md` says the title and the card text are in the chat language, and `initiatives/README.md` (if present) says each line is in the chat language.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under its budget.
- When the effective language differs from `language.files`: every line of "Waiting on the CEO" (children included) and of "Open decisions" (if present), the CEO-readable text of every open card, and the title, Goal, State, Next step and Summary of each open initiative, with its lines in `company/state.md` and `initiatives/README.md`, read in the effective language.
- Codes, urgency, kind, `since` markers, links and issue and pull request numbers are unchanged, the same codes are present as before, and `next_action` and `next_decision` are unchanged.
- The check-boot-set run shows every `company/state.md` line at most 300 characters and no initiative page over budget; any detail cut is in `company/log.md` or the initiative's `log.md`.
- When the effective language equals `language.files` (equal languages, or a pinned policy without `ceo_lines: chat`), no content changed, only the rule texts.
- Nothing but translation (and shortening to budget) changed in existing content, and anything skipped was reported to the CEO.
