# Schema: finished results

An agent marks a finished result file in its answer. The CEO then sees what is ready and where it is, and a front end can offer to open it. The mark is plain text in the answer. No file of the hq changes. This schema is read on demand and is not in the boot set.

## What is a result

A result is work that ends in a file the CEO asked for and will look at: a document, a picture, a page.

Not a result: working files, code changes, logs, hq records (cards, decisions, state, thread cards, scheduled records) and notes between agents (handoffs). Items and decisions keep their own links.

Any finished file may be marked. The first front end version previews Markdown documents, pictures and local web pages. Others, for example a PDF, are marked the same way.

## The form

| Session | Form |
|---|---|
| The app session line (it starts `[ceo-of-agents] app session`) names `coa:result` | `[Launch plan](coa:result/departments/business/2026-03-02-launch-plan.md)` |
| Any other session | `Launch plan (departments/business/2026-03-02-launch-plan.md)` |

The second form exists because an older app shows only the title of a link it does not know, so the path would be lost. A terminal renders nothing.

| Part | Rule |
|---|---|
| `title` | 1 to 80 characters, no newline, no `[` or `]`. Plain words in the chat language, never the file name alone |
| `path` | In a link, the text after `coa:result/`. Relative to the hq root, with `/`. It names a file, with no `..` and no address with a scheme such as `https:` |
| `path` in a product repo | For a file in a registered product repo: the absolute path of the file in its local clone. The link then has two slashes (`coa:result//Users/sam/code/shop/docs/plan.md`). On Windows: `coa:result/C:/code/shop/docs/plan.md`. A network path (`//server/...`) is not allowed |
| Encoding | In the link, percent-encode spaces, parentheses, `%`, `#` and `?`. Never in the plain form. A reader decodes once, then applies the path rules |

## Placement

- Mark each file once per answer, in a sentence or alone on a line. Several results are several marks.
- Name the deliverable, not its parts.
- A picture that the answer shows with the Markdown image form, `![what it shows](path "short name")`, is already marked. Do not add a `coa:result` link for the same file. A picture that is not shown is marked like any other file. A front end treats both as results of that answer, and the same file named both ways counts once.
- A path under `initiatives/` may appear in a mark. The rule against presenting an initiative as a concept is about the wording, not about where a file is.

## Results made by a department

The department reports the title and the path in its own answer. The CoS marks the result again when it reports the work, after it checks that the file is still at that path. A result left in a temporary folder or a worktree is first saved in the hq or in the registered clone.

## What a front end does

- It treats the mark as a claim. It checks that the file exists and is inside the hq or a registered repo (links resolved first). It never opens a file that fails these checks.
- When the file was written does not matter. A result from an earlier turn is valid too: a department often finishes in one turn and the CoS reports it in a later one.
- Whether it opens a result by itself is its own choice. The mark never asks for that.
- A missing or wrong mark breaks nothing: the answer still reads as text.
- A front end that supports the link form says so by naming `coa:result` in its session line.

## Examples

`scripts/ci/check_results.py` reads this table.

| Text | Valid | Why |
|---|---|---|
| `[Launch plan](coa:result/departments/business/2026-03-02-launch-plan.md)` | yes | relative path to a document |
| `[Home page mockup](coa:result/departments/design/home.png)` | yes | picture |
| `[Signup page](coa:result/departments/design/signup/index.html)` | yes | local web page |
| `[Shop plan](coa:result//Users/sam/code/shop/docs/plan.md)` | yes | absolute path in a local clone |
| `[Shop plan](coa:result/C:/code/shop/docs/plan.md)` | yes | Windows drive |
| `[Launch plan](coa:result/departments/business/Launch%20plan%20%28v2%29.md)` | yes | encoded space and parentheses |
| `[Launch plan](coa:result/)` | no | empty path |
| `[Launch plan](coa:result/departments/../secrets.md)` | no | `..` |
| `[Launch plan](coa:result/departments/%2E%2E/secrets.md)` | no | encoded `..` |
| `[Launch plan](coa:result/departments/launch plan.md)` | no | raw space |
| `[Launch plan](coa:result/https://example.com/plan.md)` | no | address with a scheme |
| `[Launch plan](coa:result///server/plan.md)` | no | network path |
| `[Launch plan](coa:result/departments/business/)` | no | a folder, not a file |
| `[](coa:result/departments/business/plan.md)` | no | empty title |
| `[Launch plan for the ACME beta with every step, owner, date and risk written down in full](coa:result/plan.md)` | no | title over 80 characters |
| `[Launch plan [draft]](coa:result/plan.md)` | no | bracket in the title |
| `[plan.md](coa:result/departments/business/plan.md)` | no | the title is the file name alone |
