# Unreleased: remove skill drafts left behind after adding them

A skill draft added from chat could stay in `company/skill-drafts/<name>/` next to its added copy in `.claude/skills/<name>/`. The `draft-skill` skill now moves the draft, and this migration removes the leftovers in which nothing would be lost.

No schema version changes: `skills/1` stays.

## Leftover drafts

For each folder `company/skill-drafts/<name>/` for which `.claude/skills/<name>/` also exists, compare the two:

`git -c core.autocrlf=false diff --no-index --no-renames --name-status company/skill-drafts/<name> .claude/skills/<name>`

The command exits with 1 when the folders differ; that is not a failure. `A` is a file only the added skill has, `D` a file only the draft has, `M` a file that differs.

- Remove the whole draft folder only when the output has no line, or only `A` lines. `.DS_Store` and `Thumbs.db` lines do not count.
- With any other line, or when either folder is or holds a symbolic link, delete and overwrite nothing: name the skill and the files, and ask which to keep (the added skill, the draft, or both).

A draft with no folder of the same name in `.claude/skills/` is a real draft: leave it. Leave `company/skills.yaml` and `company/skill-origins/` as they are. In the diff you show, list the draft folders to be removed.

Plain summary for the CEO: "Skills you added could also stay listed as drafts. I remove those duplicates when nothing would be lost, and ask you about the others."

## Check after applying

- No draft is left that only repeats an added skill; drafts that differ are gone only if the CEO chose so.
- Drafts with no added skill of the same name are unchanged, and so are `.claude/skills/` (unless the CEO chose the draft), `company/skills.yaml` and `company/skill-origins/`.
