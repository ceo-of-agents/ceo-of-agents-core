# Unreleased: the lines the CEO reads speak to the CEO as "you"

The decision cards, the pending lines, the initiative summaries and every other text written for the CEO to read now address the CEO directly, in the second person: "you asked for ...", "your pending list", never "the CEO" in the third person.

The plugin's `schemas/state.md` ("Voice of CEO-facing lines") holds the rule; `schemas/decision-card.md`, `schemas/initiative.md` and the skills point to it. In a language with a formal and an informal "you", the informal one is used, unless the CEO asked for the formal one (for example in the voice file). Other people, departments and the CoS stay in the third person. Records the CEO does not read (decision records, logs, briefs, handoffs) stay in the third person, and a card copied into a decision record is rewritten in the third person.

Why: the reader of these lines is always the CEO, and a card that says "the CEO asked" reads as if it were about someone else.

No schema version changes: `org.yaml`, `company/state.md` and the holding policy file keep their schema versions. The change is backward compatible: a reader accepts either form.

## Edits

How to apply, for the whole note. Do the edits in order and apply them in one commit. In the hq the placeholders are rendered: `<chat language>` below stands for the chat language code (`language.chat` in `org.yaml`). Find each place by its `##` heading, not by line number. Compare the hq's text with the "Old text"; if it matches with only small differences (a word, a name, punctuation), treat it as a match and replace it with the "New text", with the hq's values in place of the placeholders. If the CEO has substantially customized a part, keep the custom text and tell the CEO. If an edit's new text is already present (the hq was partly migrated before, or this is a second run), skip that edit silently. Apply step D after A to C, in the same commit.

### A. In `CLAUDE.md`

A1. In "## Language", the "Exception:" bullet:

Old text:

```
- Exception: the lines the CEO reads (pending list, decision cards, initiative summaries) are in **<chat language>**; with a pinned holding policy they follow its `language.files`, unless it sets `language.ceo_lines: chat` (plugin's `schemas/state.md`, "Language of CEO-facing lines").
```

New text:

```
- Exception: the lines the CEO reads (pending list, decision cards, initiative summaries) are in **<chat language>**; with a pinned holding policy they follow its `language.files`, unless it sets `language.ceo_lines: chat` (plugin's `schemas/state.md`, "Language of CEO-facing lines"). They speak to the CEO as "you", never "the CEO" (same file, "Voice of CEO-facing lines").
```

### B. In `operating-model.md`

B1. In "## The pending list and codes", the sentence about the lines you read:

Old text:

```
The lines you read (pending list, decision cards, initiative summaries) are written in your chat language, everything else in the file language (`schemas/state.md`, "Language of CEO-facing lines" in the plugin).
```

New text:

```
The lines you read (pending list, decision cards, initiative summaries) are written in your chat language, everything else in the file language (`schemas/state.md`, "Language of CEO-facing lines" in the plugin). They also speak to you directly, as "you" (same file, "Voice of CEO-facing lines").
```

### C. In `company/decision-queue.md`

C1. In the card skeleton comment, the first line:

Old text:

```
<!-- Card skeleton (a template, not a card; one card per open decision, own D code, never reused; the title and every text the CEO reads on the card are in the chat language):
```

New text:

```
<!-- Card skeleton (a template, not a card; one card per open decision, own D code, never reused; the title and every text the CEO reads on the card are in the chat language and speak to the CEO as "you"):
```

### D. Rewrite the existing CEO-facing content once, in the second person

Rules for every rewrite: change only the grammatical person. A third-person mention of the CEO ("the CEO asked", "the CEO approves", "the CEO's list") becomes "you" or "your". Use the informal "you" in a language that has one (Italian tu, French tu, German du, Spanish tú), unless the voice file (`ceo.voice` in `org.yaml`) asks for the formal one. Never add, drop or change a fact. Keep unchanged: codes, `[urgency]`, `{kind}`, the `(since YYYY-MM-DD)` marker, `(as of ...)` dates, links, URLs, paths, file names, command text, issue and pull request numbers, headings, field keys and their values, the frontmatter. Do not change `next_action` and `next_decision`. Text that already speaks to the CEO directly stays as it is. Mentions of other people, departments and the CoS stay in the third person. Find each part by its heading, not by line number.

D1. `company/state.md`, "Waiting on the CEO", and the D lines of "Open decisions" if the hq has that section: rewrite the title (only if it names the CEO) and the text of every current line, children included. Every line stays at most 300 characters (budget: the plugin's `schemas/boot-set.md`). If a rewritten line would go over, rewrite it shorter, keeping its code, urgency, kind, `since` date and links, and move the detail you cut to `company/log.md` word for word, as a dated entry (`schemas/log.md`).

D2. `company/decision-queue.md`: for every open card (`status: open`), rewrite the question in the `## <ORG_ID>-D<n>: <question>` heading, Context, Options and Recommendation (and `title` if it names the CEO). Do not touch the field keys or their values, the skeleton comment (step C handles it) or closed cards.

D3. For each open initiative (not done or archived; see the frontmatter of its `status.md`): in `initiatives/<slug>/status.md`, the text under `## Goal`, `## State`, `## Next step` and `## Summary` (and the `# <Title>` line if it names the CEO); the initiative's line in "Products and status" of `company/state.md`; its line in `initiatives/README.md`. Headings, frontmatter and `## Links` stay. Each page stays within its budget (4 KiB, lines at most 300 characters); detail cut to fit goes word for word to `initiatives/<slug>/log.md`.

Closed cards, decision records, logs, briefs and handoffs stay as they are. If a line or a part was edited by the CEO and does not follow its format, or cannot be matched, skip it and report it to the CEO in the summary of the update.

Plain summary for the CEO: From now on the cards and the lines you read speak to you directly, as "you", instead of talking about "the CEO". I changed my instructions and rewrote your open items now, with nothing else changed.

## Check after applying

- `CLAUDE.md` has, in "## Language", the sentence "They speak to the CEO as "you"" at the end of the "Exception:" bullet.
- `operating-model.md` says in "## The pending list and codes" that the lines the CEO reads also speak to the CEO directly.
- The card skeleton comment in `company/decision-queue.md` says the card text speaks to the CEO as "you".
- No line of "Waiting on the CEO" (children included), no D line of "Open decisions" (if present), no open card and no open initiative's Goal, State, Next step or Summary says "the CEO" in the third person any more; the same lines in `company/state.md` and `initiatives/README.md` read the same way.
- Codes, urgency, kind, `since` markers, links and issue and pull request numbers are unchanged, the same codes are present as before, and `next_action` and `next_decision` are unchanged.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is under its budget, every `company/state.md` line is at most 300 characters and no initiative page is over budget; any detail cut is in `company/log.md` or the initiative's `log.md`.
- Nothing but the grammatical person (and shortening to budget) changed in existing content, and anything skipped was reported to the CEO.
