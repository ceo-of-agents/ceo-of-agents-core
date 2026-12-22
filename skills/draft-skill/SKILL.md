---
name: draft-skill
description: Draft a reusable skill from a piece of work in a ceo-of-agents hq (a task done well, a checklist, a repeated procedure) into company/skill-drafts/<name>/SKILL.md, with valid frontmatter, no secrets or personal data, and the org-specific lines noted at the end for the user. A draft loads nowhere until it is added. Use when the CEO says to make a skill from this, or when a piece of work has clearly become a repeatable procedure and the CEO agrees.
user-invocable: false
allowed-tools: Read Grep Glob Edit Write Bash(git status:*) Bash(git add:*) Bash(git commit:*) Bash(mkdir:*) Bash(ls:*) Bash(date:*)
---

# draft-skill: turn a piece of work into a skill draft

Reply to the CEO in the chat language set in `org.yaml` (`language.chat`); write every file in the file language (`language.files`).

Closed org: when `org.status` in `org.yaml` is `closed`, say that the org is closed and read-only, and stop: this skill writes nothing.

Only the chief of staff (CoS) runs this skill. A draft is a proposal: it is written into `company/skill-drafts/<name>/` and loads nowhere (not as a project skill, not for any department) until it is added to the org's skills, from the desktop app or by the CEO asking the CoS. Layout and rules: `${CLAUDE_PLUGIN_ROOT}/schemas/skills.yaml`.

## Steps

1. Pick the work. Take the piece of work the CEO names (a task, a thread, a decision, a document). If it is unclear which part should become the skill, ask one narrow question. Read only what the skill needs.
2. Choose the name: kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`), at most 64 characters, describing the procedure (for example `release-checklist`). If `company/skill-drafts/<name>/` or `.claude/skills/<name>/` already exists, take another name; never overwrite one.
3. Write `company/skill-drafts/<name>/SKILL.md` through a `worker`, with this frontmatter and nothing else in it:

   ```
   ---
   name: <name>
   description: <what it does and when to use it, in one or two sentences, at most 1024 characters>
   ---
   ```

   `name` equals the folder name. The description says what the skill does and when it applies, in the third person, with the words someone would use to ask for it. Then the body: a short title, the steps as a numbered list, what to return, and what never to do. Write it so someone with no access to this org could follow it.
4. Keep the draft clean. No secrets (keys, tokens, passwords, connection strings) and no personal data (names of people, emails, phone numbers, account ids, home folder paths) anywhere in it. Replace each with a placeholder such as `<project name>` or `ACME`.
5. Note the org-specific lines at the end of `SKILL.md`, under the heading `## Org-specific lines (remove before sharing)`: one bullet per line or term that only makes sense in this org (an internal name, a folder, a tool, a policy), saying what to replace it with for use elsewhere. If there is none, write "None."
6. Check before saving: the frontmatter parses, `name` equals the folder, the description is present and within the limit, and a search of the file for `@`, `/Users/`, `/home/`, `token`, `secret`, `password` finds nothing that is real.
7. Commit with notice, one plain line (for example `docs: draft skill <name>`). Nothing else is committed with it. No decision card and no OK are needed: a draft changes nothing the org uses.
8. Tell the CEO in one or two plain sentences: the draft is saved and loads nowhere yet, the lines to review (the org-specific bullets), and that it can be added to the chief of staff or a department from the Skills area of the app, or by asking you.

## Adding a draft from chat

A separate step, only when the CEO asks: a plain hq write, through a `worker`.

1. If `.claude/skills/<name>/` already exists, change neither folder: tell the CEO what differs between the two and ask.
2. Move, never copy, the whole `company/skill-drafts/<name>/` folder, supporting files included, to `.claude/skills/<name>/`. Verify that the draft folder is gone. Keep any `copies.<name>` entry and `company/skill-origins/<name>/` as they are.
3. If the CEO names who gets it, add `org/<name>` to that role in `company/skills.yaml` and, for a department, `<name>` to `skills:` in its agent, reader and worker files.

Say "Skills connected: <name> to <department>" (with no role: that it is added to the org). If the skill needs tools or connectors the department lacks, that part goes through a decision card for the tools only (see the `departments` skill).
