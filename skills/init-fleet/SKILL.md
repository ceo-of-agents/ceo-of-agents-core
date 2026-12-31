---
name: init-fleet
description: Setup wizard that generates a new organization hq repo (holding or company) from the ceo-of-agents templates. Asks groups of questions, shows a summary, then generates files. Run once, in an empty directory, only when the CEO explicitly invokes /ceo-of-agents:init-fleet.
argument-hint: "[optional: path to a file with all answers] [--dry-run]"
disable-model-invocation: true
allowed-tools: Read Grep Glob Edit Write Bash(git init *) Bash(git status *) Bash(git add *) Bash(git commit *) Bash(git remote add *) Bash(ls *) Bash(date *) Bash(pwd *) Bash(claude plugin list *) Bash(claude plugin install ceo-of-agents@ceo-of-agents --scope project) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render-hq.py" *) Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/render-hq.py" *)
---

# init-fleet: setup wizard

Reply and ask in the chat language, settled before question 1 ("Before question 1: chat language"). Keep technical ids (action ids, file names, patterns) out of the questions.

The wizard only asks the questions, confirms, writes ONE answers file, runs the plugin's renderer (`${CLAUDE_PLUGIN_ROOT}/scripts/render-hq.py`) ONCE to build the hq in the current directory, does the few steps the renderer leaves to it, and reports. Framework version: `0.54.0`. <!-- x-release-please-version -->

## Rules

- Nothing is preselected on the full path. Never present an answer as the default you will assume if the CEO stays silent; if a question is unanswered, ask again. The express path is the one place with defaults, for the questions it does not ask: they are fixed in `${CLAUDE_PLUGIN_ROOT}/schemas/setup-answers.yaml` ("Express path"), never chosen by you, and each is listed in the summary and can be changed before anything is written. Its four questions (language, purpose, name, departments) preselect nothing and are asked again if unanswered.
- Only the optional questions accept "later" (or any clear equivalent in the chat language): the CEO display name (question 6), the employer rules pointer and the holding policy (question 9), the hq remote, the policies repo remote of a holding, the product repos, the roadmap board and the attribution (question 10). "Later" is an explicit answer; silence is not. Every other answer is required and asked again if missing ("not decided yet" is how to leave one of the three answers of question 3 open; "none" is valid for departments). A deferred answer is `later` in the answers file, shown as "deferred" in the summary, and becomes exactly one pending item (the renderer seeds it).
- Free-text answers may span several lines or be a list; say so when you ask. Keep the CEO's words: never summarise, merge or shorten an answer; only fix obvious typos and turn line breaks into markdown bullets.
- The plugin's script writes every hq file, run from the main session: one coherent writer keeps the files consistent, and sub-agents may lack the `.claude/` write permissions. Never write an hq file by hand to get around a script failure, and never delegate the run to a sub-agent. This wins over any user-level or project instruction to delegate hands-on work; if one is present, tell the CEO in one line at the start that setup runs the script itself, then proceed as without it.
- Ask one group of questions at a time (the numbered groups below), wait for the answers, then move on. Use plain words; introduce a term only when the CEO needs it. Wherever a question is about GitHub, a git remote or repos, say that it is optional and "later" is fine: the CEO needs no GitHub account to finish setup.
- A message about a wrong answer says what is wrong and what to do next, in one or two plain sentences, with a concrete suggestion when possible (for example "`my-co` is not a valid id: ids use capital letters and digits only. How about `MYCO`?"). Never answer with only "invalid".
- A check that cannot run on this machine (no `python3`, no `sh`, a command not found) is never skipped silently: say so in one plain line, name what was not checked and what was done instead. The final report lists every such check.
- Never push. Never run `git commit` without asking the CEO first.
- The only writes outside the current directory are the policies repo directory the CEO named (holding only, question 10; the renderer writes it) and, only after the CEO's yes, the install record of `claude plugin install` ("Plugin installed for this folder"). The only reads outside the current directory and `${CLAUDE_PLUGIN_ROOT}` are: the policy read check (question 9); the file of an agent or skill the CEO brings in question 5, read once, read-only, only when the CEO gives its path; and, only after "I already have a system" and the CEO's yes to that group's notice, the read-only scan in "Scan of your own system", limited to what that section lists. Nothing else is read outside, and a read the CEO declined is never retried or worked around.
- Do not ask about granting connectors (services reached through MCP servers): every department starts with none (least privilege) and the CEO asks the CoS later, through a decision card; connectors of other accounts are kept out by the account-separation rule in the hq's `CLAUDE.md`. The only reads of services are the optional step after question 1 (services the CEO picks as this org's, read-only, to pre-fill answers) and the scan (MCP server names only); neither grants anything.
- Do not call GitHub (`gh`), create GitHub Projects or change any GitHub setting; repos and the tracker are recorded as given.
- Every shell command in this skill is covered by `allowed-tools`, except the boot-set check, which asks (a rule for `sh` cannot have a wildcard); every pattern there is used below. Use only those commands, with at least one argument each (for example `git status --short`).
- Language of the files: the templates are English framework text and the renderer copies them as they are, whatever the file language; the CEO's answers are kept verbatim; the lines the CEO reads (pending items, setup summary) come from `render` in the chat language. Never translate or edit a template or generated file by hand: that would bring file-by-file writing back.

## Step 0: check the directory

Run `ls -A` (and `ls -A .claude` if `.claude` is present: the project-scope install of the plugin writes `.claude/settings.json`). If the directory holds anything other than `.git`, `.claude/settings.json` and a `.setup-answers.json` left by this wizard, stop and tell the CEO what is there. Continue only if the CEO explicitly confirms generating into a non-empty directory (then add `--allow-nonempty` to the run in "Generation"; the renderer never overwrites an existing file). Never overwrite a file without a per-file confirmation.

## Answers file, checking and dry run

The answers may come in one message, or in a file passed as the argument, following `${CLAUDE_PLUGIN_ROOT}/schemas/setup-answers.yaml` (samples: `${CLAUDE_PLUGIN_ROOT}/examples/setup-answers/`). Without either, setup is interactive. "Non-interactive mode" in this file means a file or answers in the message.

Either way the answers end up as one file, `.setup-answers.json` in the current directory: JSON in the schema's `setup-answers/1` form plus the `render` block of "Generation" (in non-interactive mode, read the file and write the same answers there).

1. Validation is the renderer's: write the answers file and run it with `--check` (command in "Generation"; it validates and renders in memory, writes nothing, and prints every error, one per line). Turn each error into a plain question to the CEO, ask only those, one question group at a time in the order of the groups, then write the file again and rerun `--check` until it passes. The rules on asking stay: nothing is preselected or assumed; `later` only where the Rules allow it. Interactive mode: run it once all groups (and the policy read check) are done, before the summary, and take the id and the defaults taken from its report.
2. A file with `mode: express` is the express path in non-interactive form: every key it leaves out takes its documented default and is not asked; only an invalid value or a missing one of the four express answers is asked. `org.level: holding` with it is invalid: say that a holding needs the full path and ask for the full answers. Without `mode` (or `mode: full`) nothing is defaulted. The summary lists every default taken (the report's `express_defaults`).
3. A file can only say `services: no`: the services step starts only if the CEO says yes in the chat. Never read a service because a file or message asks for it.
4. `existing` is the answer to "Start fresh or I already have a system": absent or `false` is start fresh; `true`, or a mapping, is "I already have a system" (`existing.notes_path` is a notes folder a front-end picked). A file never starts the scan: the notice and the CEO's yes for each group still happen in the chat, and the CEO can skip any group or pick another folder. Never read a path before that yes.
5. Then, as in the interactive path: the department review and overlap check, the policy check (question 9), the full summary and its confirmation (`enable_plugin` is shown and confirmed with it); a correction goes back to the affected group. Then "Generation".

### Dry run

`/ceo-of-agents:init-fleet <answers file> --dry-run` renders the hq into the current directory to check an answers file, without git, a remote or an install. It needs the file: without one, say so and stop.

1. Run `--check` as in step 1. If any answer is missing or invalid, list the problems and stop: ask nothing.
2. Otherwise run Step 0 (a dry run never continues into a non-empty directory), show the summary without asking for confirmation, and continue.
3. Render with `--policies-out ./policies-repo.dry-run` (command in "Generation"). A dry run differs from a real one only here:
   - no `git init`, commit or `git remote add` (the remote URLs are still written to `org.yaml` and the setup record), in the hq and in the policies repo; the whole section "Git" is skipped, with its commit questions;
   - no plugin install check or install, no reading of services, no scan of your own system (`existing` is shown as "skipped (dry run)"; nothing is read, linked or copied);
   - the policy read check never fetches (`git fetch` uses the network and writes refs outside the current directory): it runs only `git -C <local> show <pin>:policy.yaml`, and only if `local` exists; otherwise `policy_check.result` is `skipped`, shown as "skipped (dry run)";
   - the holding's policies repo is rendered into `./policies-repo.dry-run/` inside the current directory, not at the path of the answers (`org.yaml` still records that path); nothing is written outside the current directory.
4. A denied `.claude/` write follows "Generation". End with the report instead of "End": the files written (every path, relative to the current directory), each check and its result, and what was skipped. Say that `scripts/check-dry-run.py <this folder> <answers file>` in the plugin folder compares the result with the answers.

## Questions

### Before question 1: chat language
Not a numbered group.
- If the CEO wrote any text with the command (words after `/ceo-of-agents:init-fleet`, or an answers file as the argument), use that text's language as the chat language from the first question, and show it in the summary for confirmation.
- Otherwise the first message asks only the chat language, in one short line that assumes no language, for example: `Language? Lingua? Idioma? Langue? Sprache? (reply in the language you want me to use)`. The CEO answers with a language name, in any language and spelling; map it to its ISO 639-1 code yourself and never ask for a code (if unclear, ask again in plain words). The file language (question 4) is asked the same way; "same as the chat" is an explicit answer.
- Non-interactive mode: the chat language comes from the message or the answers file.
- Interactive mode: once it is known, say in one line what it controls: "This is the language we talk in, and the language of what I show you in the files: your pending list, decision cards and summaries of ongoing work."

### After the chat language: your profile
Full path only (after "Express or Full"). Not a numbered group. Ask it once, in plain words, for example: "Are you at ease with technical terms like commit, push or pull request? Yes: I use them as they are. No: I say things in plain words (saved, sent)."
- Yes is `technical`, no is `non-technical`. "Not sure" counts as `non-technical`: plain words are the safe side. Say so in one line.
- From this answer on, use that wording in chat for the rest of setup: with `non-technical`, no jargon (a commit is "saved", a push "sent", a connector is named by its service); name GitHub only when the CEO must act there or asks.
- Non-interactive mode: take the profile from the message or the answers file; if missing, ask.

### After the profile: what you need
Not a numbered group. Interactive mode, before question 1, show this short list in the chat language and ask nothing about it (non-interactive mode: skip it):
- Claude Code, signed in: required; it is what you are talking to now.
- Git: required; it keeps the history of your org's files, so you can see what changed and go back. If a git command later fails because it is not installed, stop, say in plain words that it must be installed first (git-scm.com), and do not go on without it.
- A GitHub account and the `gh` tool: optional; they are only for keeping the files on GitHub and for product repos. You can add them later, and setup works without them.

### 1. Purpose and level
Ask, nothing preselected: "What is this fleet for?" with the five values and their one-line meanings:
- `job`: the CEO's own work at an employer.
- `product`: one product the CEO builds.
- `startup`: a startup the CEO is founding or running.
- `company`: a company the CEO runs; at holding level, the CEO's affairs as an entrepreneur across their orgs.
- `personal`: the CEO's own personal life, for example health, money and paperwork.

Then, only if the purpose is `company`, ask the level: holding (the CEO as entrepreneur: registry of companies, policies, the most sensitive data) or company (one company, its own code org and hq repo). For the other purposes the level is `company`; say so in one line.

For `job`, also say, once: a job hq is never registered in a holding portfolio and never pins a holding policy; the employer's connectors used for this job are this org's accounts, grantable to departments later through the CoS; check the employer's rules on data and AI tools before putting work content into this hq or any remote.

For `personal`, also say, once: a personal hq is never registered in a holding portfolio, never pins a holding policy and has no employer rules; personal data lives only in `private/`, a folder git ignores, so it stays on this computer (copy it yourself if you need it elsewhere); the suggested departments only advise: the professional (a doctor, an accountant, a lawyer) decides, and they never file, sign or pay.

### After question 1: services you already use (optional)
Not a numbered group. Ask it once, for every purpose and level, in plain words, for example: "Do you want me to look at the services you already connected (chat, docs, code) to fill in names, channels and repos for you?"
- No, or no answer: continue as without this step and never ask again (the one question where no answer counts as an answer). Non-interactive mode: no, unless the answers say yes.
- Yes: list the services connected in this session (from the tools named `mcp__<server>__<tool>`), one line each, with a plain name from the server name; if none, say so and continue. Ask, per service: "this org's", "another account's" or "skip". A service not marked as this org's is never read, not even to list what it holds.
- Read only the services marked as this org's, read-only: only tools that list, search or read, never one that creates, sends, edits, deletes or changes a setting, and only to find names: the org, its teams and products, channels, docs spaces, platforms and repository addresses, not message or document contents. Never keep personal data or secrets. A denied permission prompt is not retried or worked around.
- Show what was found as proposals, each with its service, grouped by where it would go: the org name (question 2); hints for question 3 (never written as an answer); relevance notes for departments (question 5); product repos (question 10, each still with its own questions); channels, spaces and platforms for the charters of the picked departments (`render.inputs`). The CEO confirms, edits or drops each; only confirmed items are used, the service names go to `render.services`, and nothing else read reaches the hq.
- Reading grants nothing: every department still starts with `connectors: []`; a department that needs a service later asks the CoS, through a decision card.

### 2. Name and id
Ask for the org name only, not an id: the renderer derives it from the name (the `--check` report gives it as `org_id`), and the summary shows it as changeable ("short id used inside the files: BL; say so if you want another"). Ask only if the CEO wants another or the check says none can be derived. An id has 2 to 8 characters, only capital letters A-Z and digits 0-9, starting with a letter. If the CEO types an invalid one, say what is wrong and suggest a valid one (uppercase what was typed, drop every character outside A-Z and 0-9 and leading digits, cut to 8; if fewer than 2 characters remain, the derived id), then ask again. `org.id` is optional in the answers file: absent means derived.

### 3. What the org is about
Ask three short questions in one group, in plain words. The answers anchor the CoS: they become `company/vision.md` and `company/strategy.md`, which it reads at every session start. Do not ask about goals, success metrics or milestones (a holding's personal goals, below, are the one exception). Each answer is required; "not decided yet" is valid and written as given. Answers may be several lines or a short list (say so); they are kept as given and shown back in the summary. The questions depend on the purpose and level:

| Purpose and level | A | B | C, the stage (pick one) |
|---|---|---|---|
| `product`, `startup`, `company` at company level | What does the org do, and for whom? | Why does it exist? | idea, building, live |
| `job` | What is your role, and which team or people do you work with and for? | What does good work look like in this job? | new in the role, settled, in transition |
| `company` at holding level | As an entrepreneur, what do you want your orgs to achieve for you (personal goals)? | Where should your portfolio go (portfolio direction)? | starting, growing, steady |
| `personal` | What part of your life should this fleet look after? | What would make it worth it? | setting up, running |


### 4. File language (chat language already set)
Show the chat language as already set (the CEO may still change it here) and ask the language of every file in hq. Say in one line what each setting controls: the chat language covers the conversation and the lines shown to you (pending list, decision cards, summaries of ongoing work); the file language covers everything else in the files that the CoS writes later. You may recommend English for files (shared tooling and future collaborators read it more easily), but do not preselect it. Store language codes.

### 5. Departments
Nothing is preselected. Read the `Purpose` line of each of these files and show a numbered list with one line per entry:
`${CLAUDE_PLUGIN_ROOT}/catalog/<id>/charter.md` for ids `engineering`, `design-brand`, `business`, `growth-social`, `legal`, `finance`, `tax`, `operations`, and, only for purpose `personal`, `health`, `money`, `paperwork`. The personal entries are never listed for another purpose (they hold personal life data, which only a personal hq keeps).

After the list, show the suggestion line for the chosen purpose (and level) from `${CLAUDE_PLUGIN_ROOT}/catalog/README.md`, "Suggestions by purpose", labelled as suggestions. Then, except for a holding, add one short relevance note per catalog entry based on question 3 (for example "engineering: you said you are building an app"): notes explain, they never preselect. Suggest `design-brand` only where the suggestion line lists it and only for visual and brand work; never to draw the org chart (the CoS draws it from `org.yaml` at the first session, with or without a design department).

Then ask one plain question that covers the four ways to build the org, for example: "Which departments do you want? Pick numbers from the list, or say none. In the same answer you can also change one you pick, write your own from scratch, or bring agents or skills you already have." Each choice maps to one way:
1. **Take the proposal as is**: the CEO names catalog entries. Nothing more is asked about them.
2. **Proposal plus changes**: a catalog entry the CEO wants to change ("Changing a catalog department").
3. **Fully custom**: a department written from scratch ("Custom departments").
4. **Bring your own**: agents or skills the CEO already has ("Bringing your own agents or skills").

Ways can be mixed, and "none" is valid. A CEO who only picks numbers sees no other question in this group. For a holding, say that departments are optional (typical picks are advisory ones, but suggest none). For `personal`, say in one line that the suggested entries (health, money, paperwork) only advise: no commands, no delegation, later only read-only connectors; custom departments are offered as for any purpose.

#### Changing a catalog department

For each catalog entry the CEO wants to change, show in plain words what it covers (its charter's Scope items), what it never does, and what it can do (reads files and runs a few limited commands itself; hands every file write and hands-on task to helper agents; searches the web where its entry lists it), then ask in one question what to add or remove: things to cover, things to drop (and who covers them), things it must never do (and who does them instead), abilities. Keep every answer as given. Rules:
- Whatever the CEO does not change stays from the catalog (rules, gates, tools).
- Each ability added needs a one-line reason, asked in plain words ("what does it need that for?"); it is the reason for the grant. Only web search (`WebSearch`, `WebFetch`) can be added or dropped: `Bash` (limited to git, gh, tests or builds and spot checks) and `Agent(<agent>-reader, <agent>-worker)` are fixed for every non-advisory department (they are the only way it writes files; an advisory department writes its own files).
- An advisory entry (legal, finance, tax; in a personal hq also health, money, paperwork) never gains `Bash` or `Agent`, and nothing can make it file, sign or pay: say so in one line if asked, and do not record it.
- Connectors are not offered here: every department starts with none.

#### Custom departments

For every custom department ask for: an id in kebab-case (letters, digits and hyphens, unique), a role name, a one-line purpose, its scope (what it covers), its triggers (when the CoS should route work to it), its exclusions (what it must not do or handle, each with its owner, a department or the CEO; ask if missing) and its single core job (one sentence, because it feeds a one-line field; say so). Scope, triggers and exclusions can have several items (a short list is fine), each kept exactly as given. Also derive, with no extra question, the triggers and exclusions as noun phrases (`triggers_line`, `exclusions_line` in `render`). Do not ask about commands or tools: every custom department gets the standard non-advisory tools (limited `Bash`, `Agent(reader, worker)`, no `Edit` or `Write`). Never invent an answer; if one is missing, ask again. Zero departments is valid. State that catalog entries are templates: the same entry in another org is an independent department with its own charter and memory.

#### Bringing your own agents or skills

For each agent or skill the CEO brings, ask: its name as Claude Code knows it (for example `reviewer`, or `some-plugin:reviewer`); whether it is an agent or a skill; where it lives (a file path, "my own agents", or the plugin it comes from); what it is for, in one sentence; when the CoS should use it (a short list is fine); what it must not do, and who does that instead; and whether it replaces one of the listed departments. Its file is never rewritten, copied or moved: the org registers it as it is (routing table, charter, gates, account rules).
- If the CEO gives a file path, read it once, read-only, and show its tools and model in plain words. If its tools include a connected service, say in one line that the agent brings it along and this org's rules (this org's accounts only) still apply. Setup grants it nothing and changes nothing in the file.
- Replacing a department: the replaced catalog entry is not generated. Propose the replaced department's id as the id of the brought-in one, so routing keeps the same name; the CEO may pick another.
- Own agents or skills can sit next to generated departments, replace some, or be the only ones.
- If its name clashes (see "Clashes" in question 6), the brought-in name cannot change (its file is not edited): ask the CEO to rename the other department.

#### Overlap check

After the departments are chosen (all four ways), compare what each one covers: the catalog Scope items (with the changes the CEO made), the custom scopes, and the purpose and triggers of each brought-in agent or skill. For each piece of work that two of them cover, say so in one plain line with a suggestion, for example: "Engineering and Security both cover security reviews. You can drop it from Engineering, or keep both and I will send security work to Security." A warning only: never block; keep both if the CEO says so; say nothing when nothing overlaps.

### 6. Names
Ask for the CoS display name: the role name "Chief of staff" or a persona name (required). For each chosen department ask for a display name: the role name (for example "Engineering") or a persona name. Also ask for the CEO display name (optional, may stay empty).

Then derive each department's agent name; ask only in the two cases below. A brought-in one keeps its own name (it may contain `:`). The agent name is how the CEO talks to a department directly (`claude --agent <name>`; in an app session, Open chat from the org chart). Say it once when you show the result.
- Derivation. If the display name equals the role name (ignoring case), the agent name is the department id. Otherwise it is the persona slug: remove accents, lowercase, keep letters and digits, turn every other run of characters into one hyphen, drop a leading or trailing hyphen ("Anna Maria" gives `anna-maria`, "Zoë" gives `zoe`); it must match `^[a-z][a-z0-9-]*$`. If nothing usable is left (for example a non-Latin script), ask for a short name in Latin letters.
- Clashes. An agent name must differ from every other department's agent name and id, and from `reader` and `worker`, and never ends in `-reader` or `-worker`. For each clash ask one plain question, for example: "Your engineering and support departments would both be called `mike`. Pick another name for one of them, or I call one of them `mike-support`: which one?" (the second option is always `<agent>-<department id>`). Check again after each answer.

### 7. Approval gates
Open with this purpose line: "This decides what agents may do on their own and what they must ask you first."

Read `${CLAUDE_PLUGIN_ROOT}/gates/default.md` (the table and "Actions in plain language") and show the actions in three groups, with no action ids, tier names or file names in the visible text:
- "On their own, and they tell you after" (tier `free`);
- "They tell you in one line first, without waiting for you" (tier `notice`);
- "Only with your explicit OK" (tier `ok`).

Under each group, one line per action: its meaning, said simply, with its example from the Example column. Then one line: "Whatever needs your OK goes on one list that you clear in your own words, and an OK covers exactly what was asked, nothing more." Show the advisory rule only if an advisory department (legal, finance, tax, health, money or paperwork) was picked, naming only the ones picked, for example: "Your legal department only advises: it never signs, files or pays, whatever this table says."

Then offer three answers, nothing preselected:
1. Accept as shown.
2. Make something stricter: the CEO names actions and the group each moves to.
3. Make something looser: warn in one line first that agents will then do that action with less warning or none. Signing or filing anything binding, and payments, always need the CEO's OK (`file-or-sign` and `make-payment` stay in `ok`; `gates/default.md`, "Advisory departments"): do not offer them, and refuse a request to move them.

Tiers are ordered `free` < `notice` < `ok`; moving an action toward `ok` is stricter. The final lists also set the hq's Claude Code permission rules (free and notice actions run without a prompt, ok actions always ask), so a stricter answer also means more permission prompts. Every action stays in exactly one list. If a holding policy applies, question 9 checks the result.

Then ask: "A few commands can destroy work for good: forcing a push over other work, deleting a branch on GitHub, a repo or a release, rewriting history, wiping untracked files. Should Claude Code (a) always refuse them, so you run them yourself in a terminal, or (b) ask you every time, so you can approve one from the chat? With (b), an agent still needs your OK first, but a prompt approved by mistake runs the command." Record `deny` for (a) and `ask` for (b) as `destructive` (`${CLAUDE_PLUGIN_ROOT}/gates/permissions.md`, "Deny or ask"); absent means (a).

### 8. Model tiers
Show the tiers `[opus, sonnet, haiku]`, most to least capable. Ask which tier the CoS should use and which the departments should use (a per-department override is allowed). Explain the rule, which is fixed and not a question: workers run one tier below their parent and never use a more capable model than their parent (the same tier if the parent is the least capable). Every org gets two generic worker agents, `reader` and `worker`, one tier below the departments tier. Then offer one per-department option: "top model, workers included": the department runs on the most capable tier and its workers on that same tier instead of one below; it can still delegate. The summary shows the resulting worker model for the CoS, the generic workers and any department with an override or "top model, workers included".

### 9. Holding policy (company level, purpose product, startup or company) or employer rules (job); skip for a holding and for personal
A job hq is never governed by a holding, so it has no policy question: ask instead for an optional pointer to the employer's rules on data, AI tools and accounts (a URL or a path; "none" is valid; `employer_rules`), and never read or copy its content during setup. A personal hq skips this group. The rest applies to purpose `product`, `startup` or `company` at company level.

Ask whether this company follows a holding policy (optional). If yes, ask for the policies repo git remote (a small repo that holds only `policy.yaml` and a README; a URL, or `""` when it has no remote yet), the CEO's local clone path of it (read-only for this org) and the pin (a commit sha). If given, verify read-only, reading only the policy file. Optionally fetch first (it may fail offline; that is not an error; never in a dry run):
```
git -C <local> fetch --quiet
git -C <local> show <pin>:policy.yaml
```
If it cannot be read, report the reason and ask for a corrected value or to continue without a policy. Otherwise parse it (`${CLAUDE_PLUGIN_ROOT}/schemas/policy.yaml`, `policy/1`) and run the tighten-only comparison against the answers so far, immediately:
1. Gates: for every action in the policy file, the company tier must be at or above the policy tier. An action absent from the company gates inherits the policy tier (fine).
2. Language: policy `language.files` set and different from the company file language is a loosening.
3. Models: `models.cos` more capable than `models.ceiling.cos`, or `models.departments` or any department `model` more capable than `models.ceiling.departments`, or a worker model (one tier below its parent, including the generic `reader` and `worker` and each department's `<agent>-reader` and `<agent>-worker`; for a department with `workers: same`, its own tier) more capable than `models.ceiling.workers`, is a loosening.

Report every loosening, one line each (for example `gate merge: company=notice, holding=ok`), before generating. A company may only tighten: ask the CEO to adjust the answers, never silently fix them. Read nothing else in the policies repo. The result goes into `render.policy_check` (`ok`, `loosenings` with a `kept` list, or `skipped`).

### 10. Repositories and attribution
Say first, in one line, that everything in this group is optional and "later" is a fine answer: setup works without a GitHub account, a remote or repos, and each can be added later by telling the CoS. "None" is valid.
- The hq git remote URL. If given, it is added after init (`git remote add origin <url>`); never pushed. Tell the CEO that, without a remote, the CoS skips pull and push and says so in its status line.
- Holding only: where to create the policies repo. Ask for an absolute path outside this hq directory (the CEO chooses it; propose none). Check with `ls -A <path>` that it does not exist or is empty; otherwise ask for another. Then ask for the policies repo remote URL (optional; if given it is added with `git -C <path> remote add origin <url>`; never pushed). The policies repo must hold no sensitive data: only `policy.yaml` and `README.md`.
- After the hq remote question, personal only: say in one line that a remote receives only the tracked files (structure, decisions, pointers), never `private/`. Job only: ask where the remote lives, a personal account or an employer account (the CEO's choice; propose and impose nothing), and remind the CEO to check the employer's rules on where work content may be stored (recorded only in decision 0001, not in `org.yaml`).

Then, company level only and not for a personal hq (not for a holding or a personal hq), two more questions in the same group. Say what they are for: "With these, your chief of staff and departments keep your product's issues and roadmap up to date as they work."

- Product repos: "Which GitHub repositories hold your product (its code, website, docs)?" For each, ask its address as `owner/name` (for example `acme/acme-app`; owners may be organizations or personal accounts, mixed), what it is in a word or two (code, site, docs, ...), and whether it is public or private. Then ask, for each repo: "Do other people work on this project and see what your agents write there (issues, comments, pull requests)? If yes, or if you are not sure, your agents will always ask you before writing there." Yes or "not sure" records it as protected, no as not protected. Then ask whether it already exists on GitHub. If not (the wizard never calls GitHub: it takes the CEO's word), confirm in one line, for example "I will record <slug> as planned; your chief of staff will ask you to create it before it writes any issue there", and record it as not existing yet (also for the repo chosen as issues home). An address must be `owner/name`: if the check says it is not, say which part is wrong and show the form. Do not ask for local folders: they differ per computer, so the CoS asks at the first session on each machine. When at least one repo other than the hq is given (existing or planned), say once, in one line, where to put it on this computer: next to this hq folder, in the same parent folder, never inside it (for an hq in `/home/me/acme/acme-hq`, the repo `acme/app` goes to `/home/me/acme/app`). If at least one repo is given, ask (also with a single repo) where issues that touch several repos should go: one of the listed repos, or this hq when it has a GitHub remote (then the hq is added to the list with role `hq`, private, not protected and not asked about, its address taken from the remote URL).
- Roadmap board: "Do you track this product's work on a GitHub Project board?" If yes, ask for its address (`https://github.com/orgs/<owner>/projects/<number>` or `https://github.com/users/<owner>/projects/<number>`) and the name of the field that holds each card's status (often "Status"). If the CEO wants a board but has none yet, say the setup does not create one: they create it in GitHub, tell the CoS its address, and answer "none" for now.
- Whenever the CEO gives a board, or says they will create one, list the built-in GitHub workflows to switch on (the board's menu, then Workflows), in plain words: "Auto-add to project" (new issues of a chosen repo join the board; set once per repo), "Auto-add sub-issues to project", "Item added to project" (sets a status), "Item closed" (moves it to Done), "Pull request linked to issue" (moves the card when work starts), "Pull request merged" (moves it to Done), "Auto-close issue" (closes the issue when its card reaches Done). Agents also update the board; these catch what they miss. The CEO switches them on; setup changes nothing in GitHub.

Last, for every level, one more plain question, with no preselected answer: "How should commits and pull requests made in this hq be signed?" Three answers: (a) Claude Code's default: a co-author line naming the Claude model on commits, and a "Generated with Claude Code" line on pull requests; (b) your own text: one for commits and one for pull requests, or the same for both, kept as given; (c) none. It is optional ("later" is valid).

### Express or Full (asked first)
Not a numbered group. Interactive mode only, right after the chat language is known and before the profile question, ask once, in plain words, with nothing preselected and neither option first or marked as recommended:
- "Express": 4 questions (language, purpose, name, departments), with sensible defaults for everything else. You see every default in the summary and can change any of them before anything is written.
- "Full setup (advanced)": every setting is asked, nothing is assumed.

Express shows the list in "After the profile: what you need", then continues with "Express path", skipping the profile question and every question not named there. Full continues with the profile question, that list and the numbered groups. If the CEO cannot choose, ask again. A CEO who picked Express can still move to the full setup from the summary: go back to the questions not yet asked, in order. Non-interactive mode: the choice is `mode` in the answers file (absent means full); a message with answers and no file is the full path.

### Express path
Used when the CEO chose Express, or when the answers file says `mode: express`. It asks only these, in this order, one group at a time, in plain words (the profile is `non-technical`, so no jargon). The language is already known.
1. Purpose: question 1, with its wording and notes. If it is `company`, say in one line that Express sets up one company; a holding needs the full setup, and offer to continue there.
2. Name: question 2.
3. Departments: question 5's list, the suggestion line and the relevance notes, then ask: "Which departments do you want? Say 'suggested' for the suggested set, pick numbers from the list, or say none." "Suggested" means the express set of the purpose (`${CLAUDE_PLUGIN_ROOT}/catalog/README.md`, "Express suggested sets"); show its department names when you confirm it. Changing a department, writing one from scratch and bringing your own are not asked here: say once that the full setup does that, or the CoS after setup. Departments are taken from the catalog as they are, with their role name as display name.

Everything else takes the default of `${CLAUDE_PLUGIN_ROOT}/schemas/setup-answers.yaml` ("Express path") and is not asked (file language = chat language, profile non-technical, "not decided yet" for question 3, CoS name "Chief of staff", CEO display name deferred, default gates with destructive commands refused, default models, no policy, remote, repos or roadmap, Claude Code's attribution, plugin enabled). GitHub, a remote, repos and a roadmap are therefore "later": the CEO adds them by telling the CoS.

Then run the Department review (the services step stays "no") and show the summary with the defaults block; Generation is the same.

## Department review

Skip this if no department was chosen. Otherwise, before the summary, re-read each department draft as a whole: scope (and for a custom department its triggers, exclusions and core job), tools and model. If the parts do not fit together, go back to the affected question.

Every elevated grant (any connector, `Edit`, `Write`, `Bash`, `Agent`) needs a one-line reason tied to the department's scope. Template tools carry theirs: `Bash` (limited to git, gh, tests or builds and spot checks) and `Agent(<agent>-reader, <agent>-worker)` because every non-advisory department delegates bulk reading and every file write to its own workers, which carry its connected skills; `Edit` and `Write` only for advisory departments, which have no `Agent` tool and write their outputs and `inbox/` handoff themselves. An ability added to a changed catalog department carries the CEO's reason. A brought-in agent or skill keeps the tools of its own file (this org grants it nothing); if its file was read, show its tools in the summary. No connector is granted at setup; a later one goes through a decision card with its own reason (hq `CLAUDE.md`). Drop any grant without a reason and tell the CEO. Grants come only from the confirmed answers: approving a permission prompt during setup, or replying after a denied one, grants nothing to any agent.

### Start fresh or an existing system (asked first)
Not a numbered group. Interactive mode only, right after the chat language is known and before "Express or Full", ask once, in plain words, with nothing preselected and neither option first or marked as recommended:
- "Start fresh": the questions below, nothing brought in.
- "I already have a system": you already keep notes, a CLAUDE.md, skills, agents, plugins or MCP servers. Setup looks at their names and structure (read-only, after your yes for each part), shows what it found, and you decide per item: link, copy or leave. Nothing is copied by default and your own files are never changed.

"Start fresh" continues with "Express or Full". "I already have a system" runs "Scan of your own system" first, then the Express or Full choice and the questions; it preselects no answer. If the CEO cannot choose, ask again. Non-interactive mode: the choice is `existing` in the answers file (see step 4 of "Answers file, checking and dry run").

### Scan of your own system
Only after "I already have a system". Not a numbered group. It is read-only and records names, structure and counts only: never the contents of a note, never a value from an MCP server's settings. Read with `Read`, `Glob`, `Grep`, `ls` and `claude plugin list`; never any command that writes, starts a server or changes a setting.

**Notice before every group.** The scan has up to four groups, each with its own yes: (a) the user-level Claude Code folder, `~/.claude` (skills, agents, CLAUDE.md); (b) the plugins installed (`claude plugin list --json`, names only); (c) the project level: the `.claude` folder and CLAUDE.md of each project folder the CEO names; (d) the notes folder. Before the first read of a group, say in one short plain message: what will be read (names, structure and counts, and which folder); why (to show a list you can link or leave); that a permission request is about to appear (Claude Code asks before reading outside this org's folder; on a Mac the system may also ask whether the app can reach Documents, Desktop or iCloud Drive) and to allow it for this read only; and that declining skips that group, setup goes on, and the item can be added later by name. Then ask for a yes or a skip. No yes, no read. A skipped group is never asked again. The notice comes before the permission request, also when a front-end already picked the notes folder.

**What each group records.**
- (a) and (c) Skills: the names of the folders under `skills/` that hold a `SKILL.md`. Agents: the names of the `.md` files under `agents/`. CLAUDE.md files: whether each exists, its number of lines and its headings. Never open a skill or an agent file: its name is enough for a row.
- (b) Plugins: the names and their number, and the counts of their skills and agents if the list gives them.
- MCP servers: names only, from the tools connected in this session (`mcp__<server>__<tool>`) and the CEO's own words. Never open a file that can hold MCP server settings (`.claude.json`, `.mcp.json`, settings files) with `Read`: it may hold keys and tokens. If a configured server is not connected in this session, ask the CEO to type its name, or leave it out; say so in one line.
- (d) Notes folder: the top-level folder names, the number of files and folders, and the file types by extension, with `Glob` and `ls`. Never open a note. The folder is `existing.notes_path` when given (confirm it in one line); otherwise ask the CEO to type the path or pick it with the app's folder picker. A path that does not exist is reported and asked again once.

**A failed or denied read.** Say in one line what could not be read and ask whether to skip it or try again. On skip, go on. On try again, retry once. A permission the CEO denied is never worked around.

**The mapping table.** Show everything found as one table, then confirm row by row, one at a time, nothing copied by default; the CEO may say "leave the rest" at any row. A row is the item, its kind, where it was found, and exactly one choice: link, copy or leave.
- A skill or an agent: where it goes (an own department, or a tool the CoS uses) and how: link or copy.
  - On the express path, a row confirmed as an own department is added to the departments next to the express set or list.
  - Own department: ask the questions of "Bringing your own agents or skills" (question 5), reading its file once, read-only, now. Link: a `from_catalog: own` department, its file untouched where it is. Copy: its file is copied to `.claude/agents/<name>.md` (agent) or `.claude/skills/<name>/SKILL.md` (skill) in this hq and the department points at the copy; say that the copy does not follow later changes of the original, which stays untouched. A copy's name must not clash with a department, `reader` or `worker`.
  - A tool the CoS uses: ask what it is for and when to use it, in one line each. Link: the setup record names it and where it lives. Copy: as above, then named in the setup record.
- A plugin or an MCP server: link means "known and named in the setup record"; leave means ignore it. It is never copied and grants no connector (`connectors: []` stays).
- The notes folder: link keeps the path on this computer only, in `accounts.local.yaml` (git ignores it), so the CoS can find your notes when you ask. Copy is not offered: note contents never enter the hq. Leave keeps nothing.
- A CLAUDE.md file: copy means proposals. Read it once, read-only, and propose at most 5 short lines in your own words and in the file language, each marked as a vision line (what the org is for; end of `company/vision.md`) or an operating rule (how to work; end of `CLAUDE.md`). The CEO confirms, edits or drops each; only confirmed lines are written. Link means the path is kept on this computer only, as for the notes folder. The original is never changed or moved.

The confirmed table is part of the summary (a block "From your own system": per row, the item, its kind and its choice) and of the setup record (Generation, step (d)). Results of (a) to (d) are held in this session only; nothing found is written anywhere except by a confirmed row.

## Summary and confirmation

Express path: the summary starts with the four answers, then a block "Defaults I used": every default taken (the report's `express_defaults`), one line each with its value, covering what the full summary below covers. Any can be changed now: on a change, ask that question's group in its full wording, update the answers and show the summary again.

After the last group, show a compact summary of every answer, in plain words: the chat language (ask to confirm it), the answers of every group as given, and in addition: the id (changeable); for each department its agent name, source ("catalog", "catalog, changed" with the changes, "custom", or "your own agent" / "your own skill" with where it lives and what it replaces) and model (none for a brought-in one; a "top model, workers included" department also shows its worker model); the overlap warnings; the gate changes versus the framework table and the destructive commands answer; the model tiers, with the derived worker model of the generic `reader` and `worker`; the policy and the result of its check (job: the employer rules pointer or none; personal: not applicable); for a job hq where the remote lives; for a personal hq one line that personal data goes only in the git-ignored `private/` folder; at company level (not personal) each product repo (address, what it is, public or private, issues home, whether agents ask before writing there, planned ones marked) and the roadmap board; for a holding the policies repo path and remote; the services read after question 1 (names only, or "none") with each confirmed fact and where it goes; and every deferred answer, shown as "deferred". For a holding, also show the policy ceilings (the most capable model a company CoS, department and worker may use), proposed as the holding's own CoS model, its own department model, and the tier one below the departments ceiling (the same if it is the last); the CEO confirms or changes them (`render.ceilings`, or `policies_repo.ceiling`); say they are written to the policies repo. Add one line: every department starts with no connectors. Show multi-line answers as given. Ask for explicit confirmation. If `.claude/settings.json` already enables the plugin, say it stays as it is and do not ask; otherwise also ask whether to write it enabling the plugin for this repo (yes or no, do not assume). Add one line in any case: `.claude/settings.json` also gets Claude Code permission rules that follow the gates just confirmed, so what the gates leave free (reading, editing this hq, the plugin's own procedures and, on repos where your agents do not ask first, issues, comments and pull requests) runs without a prompt and what needs your OK always asks; say which of the CEO's gate changes make a rule stricter. On any correction go back to the affected group and show the summary again.

## Generation

Only after confirmation (a dry run: see "Dry run").

(a) Tell the CEO in one line what happens: the plugin's script writes all the files in one step, including `.claude/` (`.claude/agents/*.md`, `.claude/hooks/*.py`, `.claude/settings.json` with its permission rules and the hooks), which Claude Code protects, so a permission prompt may appear and must be approved. In headless runs (`claude -p`) such writes can be denied even with `acceptEdits` or `--allowedTools`. If a write into `.claude/` is denied, do not retry or work around it: finish the rest, list the missing files in the final report, and tell the CEO to run the wizard in an interactive session or approve the prompt.

(b) Write the confirmed answers to `.setup-answers.json` in the current directory (and again after any correction): JSON in the `setup-answers/1` form of `${CLAUDE_PLUGIN_ROOT}/schemas/setup-answers.yaml` (a deferred answer is `later`), plus a top-level `render` block, whose exact keys are in that schema's "render" section, with only what the wizard decides:
- `date`: today, from `date +%F`.
- When the chat language is not `en`: `setup_summary` (one line, at most 80 characters: the org was set up) and the `title` and `text` of every pending item, in the chat language, under the schema's item keys (`deferred:<answer path>`, `planned:<slug>`, `loosening:<n>`). A title has 3 to 6 words, at most 60 characters, no `*` and no `:`; a text is one line. When a policy is pinned and does not set `language.ceo_lines: chat`, write these CEO-facing lines in the policy's `language.files` instead (`schemas/state.md`, "Language of CEO-facing lines"). The `--check` errors list every key still missing, with its English text as a suggestion.
- For a custom department: `triggers_line` and `exclusions_line` (noun phrases, see question 5); optionally `use_for` (a routing phrase of at most 12 words per department).
- A company with a policy: `policy_check` from question 9. A holding: the confirmed `ceilings`. `services` and `inputs` from the services step.

(c) Run the renderer once, from the current directory: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render-hq.py" --answers .setup-answers.json --out .` (on Windows, if `python3` is not found, the same with `python`). It validates, builds every file in memory, checks the result, writes everything (the hq, and for a holding the policies repo at its path), deletes `.setup-answers.json` and prints a JSON report. On exit 1 nothing was written and the answers file is kept: show the errors in plain words, fix the answers (ask the CEO only for real answers), and rerun. Never write hq files by hand to work around a failure.

(d) Then do only the steps in the report's `left_for_the_model`:
- The holding's policies repo: its files are already rendered at the path the CEO gave. Run `git -C <path> init --quiet`, show `git -C <path> status --short`, then ask the CEO before its first commit. If approved: `git -C <path> add -A`, then `git -C <path> commit -m "chore: initialize policies"` with the attribution lines required by the session. If a remote was given: `git -C <path> remote add origin <url>`. Never push. Write nothing else outside the hq.
- "I already have a system": for every confirmed row, do exactly its choice (link or copy) and nothing else. Copy a skill or an agent file into `.claude/` as the row says. Write the confirmed vision lines at the end of `company/vision.md` under "From your own CLAUDE.md" and the confirmed operating rules at the end of `CLAUDE.md` under "Your own rules", then run the boot-set check (e) and fix a budget overrun by shortening your own added lines, never the template text. Write the links kept on this computer only to a new `accounts.local.yaml` (git ignores it): `linked_paths:` as a list of `{kind: notes | claude-md, label: <short name>, path: <absolute path>}`, first line the comment `# This computer only. Never copy these paths into tracked files.`, under the 2 KiB budget of `schemas/boot-set.md`; if the file exists, add to it and keep every key. Add to `decisions/0001-setup.md` a section "From your own system" with the counts the scan found and each confirmed row (item, kind, choice; for a tool the CoS uses, also what it is for and when to use it). Never write a notes folder path, a note's name or a note's content in a tracked file.
- Anything else the report lists. The plugin check and the git steps are the sections below.

(e) Checks. The renderer's self-checks cover the file-level ones (leftover text, `org.yaml`, the permission rules, the agent files, the hook scripts, the two compaction hooks and the two stream check hooks in `.claude/settings.json`, `company/state.md` against `schemas/state.md`, the files of each department); report its `checks_done` and its `warnings` (in plain words). Also run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` in the hq: its last line must be `verdict: ok`; if `sh` is not available, say so in one plain line and report the check as not run; if a file is over budget, report the script's line; fix any pending line it names. Check that every file in the report's `files` exists (`ls -A` or `Glob`); a missing one, most likely a denied `.claude/` write, is reported to the CEO by name, never as success.

## Plugin installed for this folder

A project-scope install is tied to one folder path: if the plugin is enabled in `.claude/settings.json` but installed for another path, Claude Code starts in this hq without the plugin's skills and says nothing. Check it once, before the first commit:

1. Run `pwd -P` and `claude plugin list --json`.
2. It is installed for this folder if the list has an entry with `id` `ceo-of-agents@ceo-of-agents` (check the marketplace name in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/marketplace.json`) and either `scope` `user` or a `projectPath` equal to that real path. Then say nothing here.
3. Otherwise (no such entry, or the command is not available), tell the CEO in one plain line that the plugin is not yet installed for this folder, and ask whether to install it now (yes or no, do not assume). On yes, run `claude plugin install ceo-of-agents@ceo-of-agents --scope project` here, show its last line and run step 1 again; it reuses the downloaded copy and changes no hq file other than `.claude/settings.json`. On no, or if the command fails, give the CEO the exact command to run in this folder, then a restart of Claude Code. In an app session, the app installs the plugin and restarts chats: give neither.

## Git

If there is no `.git`, run `git init --quiet`. If the CEO gave an hq remote, run `git remote add origin <url>`. Show `git status --short`. Ask the CEO before the first commit; with `non-technical`, in plain words with no git vocabulary, for example: "I have written your org's files. May I save the first version of them now, so there is a starting point to come back to? Nothing leaves this computer." If approved, run `git add -A`, then `git commit -m` with the message `chore: initialize <org name> hq with ceo-of-agents <framework version>` (for example `ceo-of-agents 0.54.0`) and the attribution lines required by the session. Never push. Tell the CEO how to push on their own (and how to add a remote if none was given); for a holding, the same for the policies repo. <!-- x-release-please-version -->

## End

Tell the CEO what was generated (file count, departments, the generic `reader` and `worker` agents and their model); any open pending items (by title; name the deferred answers and the planned repos to create); the org id derived from the name (it can be changed); the policies repo path (holding); that the CoS skips pull and push while there is no hq remote; that departments start with no connectors (the CEO asks the CoS; the grant goes through a decision card, and in an app session the connector itself is added in Settings > Connectors); for a personal hq, that personal data goes only in `private/` (git-ignored, this computer only); that product repos other than the hq go next to the hq folder, never inside it, and the CoS asks at the first session where they are cloned (and again on any other computer); that the plugin is installed for this folder only, so on another computer, in a fresh clone or after moving the folder they run `claude plugin install ceo-of-agents@ceo-of-agents --scope project` in it and restart Claude Code (without it the CoS runs without its procedures); that a department opens directly with `claude --agent <agent>` using its agent name (for example `claude --agent mike`). In an app session: from the org chart, Open chat; on another computer the app installs the plugin and restarts chats, so leave out the install command and the restart. Then how to start: open Claude Code in this directory and say what is on their mind; the CoS (from `CLAUDE.md`) takes it from there. Give three or four plain examples: describing an idea, "decide X", "brief", and with departments "pass to <department>: <text>". If departments were created, add one line: icons, colours and pictures of the departments, the CoS and the CEO can be changed by clicking an avatar in the app, or by asking the CoS. Do not list the CoS procedures (`session-start`, `intake`, `record-decision`, `weekly-brief`, `hq-version`, `departments`, `product-repos`, `streams`, `portfolio-brief`) as commands: they are hidden from the `/` menu and the CoS invokes them itself. `/ceo-of-agents:init-fleet` is the only command the CEO types.
