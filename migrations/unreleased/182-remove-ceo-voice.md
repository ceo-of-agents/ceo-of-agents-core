# Unreleased: remove the CEO voice file and the draft-as-ceo skill

The CEO voice file, the `ceo.voice` setting, the `draft-as-ceo` procedure and every rule that pointed to the voice file are removed. Text written under the user's name follows no special file any more. A user who wants their style followed can add an ordinary skill of their own.

No schema version changes: `org.yaml` stays `org/5` and `company/state.md` stays `state/1`. `ceo.voice` was optional and is simply dropped, and `voice/1` is retired. Nothing is deleted: an existing voice file moves to the archive.

Apply the edits below in the order given. Where a fragment is not found exactly, show the CEO the current text and the intended result, and ask. If an edit's new text is already present, skip that edit silently.

## Archive the voice file (only if it exists)

Why: the file is no longer read by anything, but it is the CEO's own text, so it is kept, not deleted.

The voice file is the file named by `ceo.voice` in `org.yaml`; when that key is absent or null, it is `company/ceo-voice.md`. If no such file exists, skip this edit.

1. Create the parent folder under `archive/` and move the file with `git mv <path> archive/<path>` (normally `company/ceo-voice.md` becomes `archive/company/ceo-voice.md`). Follow the archiving rules of `schemas/document.md`, "Archiving".
2. In the moved file, set `status: archived` in the frontmatter and add `as_of: <date>` (the value of `last_updated`, or else the date of the last commit that touched the file, `git log -1 --format=%cs -- <old path>`). Keep the other frontmatter lines (`schema`, `last_updated`) and the body as they are. `archive/` has no index, so no index line is needed.
3. Point any link in a current file (`company/state.md`, an index, a charter) to the new path, or remove the link (see the edit for other pointers below).

## `org.yaml`

Why: the setting is gone.

a. Under `ceo:`, remove the `voice:` line and the comment on it, for example this line (the comment may differ):

```
  voice: company/ceo-voice.md
```

b. If `tips.dismissed` lists `draft-in-your-voice`, remove that id from the list. If the list becomes empty, write `dismissed: []`.

## `CLAUDE.md`

Why: the CoS no longer has a drafting procedure and departments no longer read a voice file.

a. Section "What the CEO says and what you do". Remove the whole table row that starts `| The CEO asks to draft or reply to something under their name |`. Current wording:

```
| The CEO asks to draft or reply to something under their name | Use the `draft-as-ceo` skill. |
```

Older wording (hqs migrated at 0.21.0 and not touched since):

```
| The CEO asks to draft or reply to something under their name | Use the `draft-as-ceo` skill: the voice is in `company/ceo-voice.md` (`ceo.voice`). |
```

b. Section "For department agents" (only when the hq has departments). Remove this sentence, with the space before it. Current wording:

```
 When you write text that goes out under the CEO's name (pull requests, issues, comments, posts, messages), read the voice file (`ceo.voice` in `org.yaml`, default `company/ceo-voice.md`), if it exists, and follow it.
```

Older wording (0.21.0):

```
 When you write text that goes out under the CEO's name (pull requests, issues, comments, posts, messages), read the file named by `ceo.voice` in `org.yaml`, if set, and follow it.
```

If the paragraph ends differently, anchor on the sentence that starts `When you write text that goes out under the CEO's name` and ends `and follow it.` and remove just that sentence.

## `operating-model.md`

Why: the skill no longer exists.

a. Section "Skills available". Remove the bullet that starts ``- `draft-as-ceo`:``. Current wording:

```
- `draft-as-ceo`: draft text that goes out under the CEO's name, in their voice.
```

b. Search the file for `ceo-voice`, `ceo.voice`, `draft-as-ceo` and `voice file`. If any other sentence mentions the voice file, remove that sentence; if it names the skill in a list, remove the item from the list.

## Department agent files

Why: the voice sentence points to a file that no longer exists.

For each department in `org.yaml` `departments:` whose `from_catalog` is not `own`, edit `.claude/agents/<agent>.md` (the `agent` value names the file). Never edit a `from_catalog: own` department (its file lives outside the hq), nor `reader.md` or `worker.md`. Remove this sentence, with the space before it (wherever it is found, in a "Before working:" paragraph or at the end of the catalog opening line). Current wording:

```
 When you write text that goes out under the CEO's name (pull requests, issues, comments, posts, messages), read the voice file (`ceo.voice` in `org.yaml`, default `company/ceo-voice.md`), if it exists, and follow it.
```

Older wording (0.21.0):

```
 When you write text that goes out under the CEO's name (pull requests, issues, comments, posts, messages), read the file named by `ceo.voice` in `org.yaml`, if set, and follow it.
```

If the wording differs, anchor on the sentence that starts `When you write text that goes out under the CEO's name` and ends `and follow it.` and remove just that sentence. Leave the rest of the paragraph as it is.

## Other pointers to the voice file

Why: nothing may point to a file that no longer exists.

Search the hq for `ceo-voice` and `draft-as-ceo`, outside `archive/`, `decisions/` and `company/log.md` (decision records are immutable and the log is history: leave them). For each hit, remove the pointer or rewrite the sentence so it reads naturally without it, for example in a department charter. An open item in "Waiting on the CEO" in `company/state.md` that is only about setting up the voice is removed, with its decision card in `company/decision-queue.md` if it has one. Do not change the `next_action` or `next_decision` counters.

## Holding policy

Why: only if a holding policy carried a voice setting.

`schemas/policy.yaml` has no voice setting, so nothing to do for a holding's policy files.

Plain summary for the CEO: "The voice file and the drafting procedure are gone. Your old voice text is kept in the archive (`archive/company/ceo-voice.md`), and you can turn it into a skill of your own later if you want."

## Check after applying

- `git grep -n -e "ceo-voice" -e "ceo.voice" -e "draft-as-ceo"` in the hq, outside `archive/`, `decisions/` and `company/log.md`, returns nothing.
- `org.yaml` still parses and has no `voice` key under `ceo`.
- If a voice file existed, it is now under `archive/` with `status: archived`, and `company/ceo-voice.md` no longer exists.
- The boot-set check still passes (`bash scripts/check-boot-set.sh` from the plugin, or the size check of `session-start`).
