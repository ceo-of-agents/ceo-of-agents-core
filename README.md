# [ceo-of-agents](https://github.com/ceo-of-agents)

<p align="center">
  <img src="assets/banner.png" width="100%" alt="ceo-of-agents. You're the CEO. Your agents are the company. A chief of staff and your departments, in one git repo you own. On the right, an org chart drawn in points of light: you at the top in violet, the chief of staff below in teal, then four departments whose work lands as commits on one teal git line.">
</p>

<p align="center">
  <strong>A Claude Code plugin: a chief of staff and departments that work from one git repo and ask your OK before anything important.</strong>
</p>

<p align="center">
  <a href="#3-install"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-2DD4BF?style=flat-square&labelColor=0F172A"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-94A3B8?style=flat-square&labelColor=0F172A"></a>
  <a href="https://github.com/ceo-of-agents/ceo-of-agents-core/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/ceo-of-agents/ceo-of-agents-core?label=release&style=flat-square&labelColor=0F172A&color=A78BFA"></a>
  <a href="https://github.com/ceo-of-agents/ceo-of-agents-core/actions/workflows/ci.yml?query=branch%3Amain"><img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/ceo-of-agents/ceo-of-agents-core/ci.yml?branch=main&label=CI&style=flat-square&labelColor=0F172A&color=2DD4BF"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-94A3B8?style=flat-square&labelColor=0F172A">
</p>

https://github.com/user-attachments/assets/4908a78b-c24e-4bcd-ab51-a64db12b38a9

## What it is

It is more than a tool: it is a shift in how you work. You become the CEO of a micro-company that works toward your goal.

You get a fast setup: a chief of staff (CoS) you talk to, departments it routes work to, and a git repo you own (the hq) where every decision is written down. You work in a more organized way, with less context switching.

The freedom stays with you. You set the rules, you decide how your agents improve, and you decide what to call them. A suggestion: give each one a name, so you stay intentional about your work.

If you build a product on GitHub, your fleet can also follow its repos and roadmap, and keep the issues up to date as it works.

Nothing important happens without your OK. More in the [design notes](docs/design.md).

<p align="center">
  <img src="assets/setup.gif" width="100%" alt="Animation: you run /ceo-of-agents:init-fleet and pick what the fleet is for; then your org takes shape: you, the CEO; your chief of staff; departments branching out one by one; and every state update, decision and brief landing as a commit in your hq repo.">
</p>

## Get started in 30 seconds

**1. Install.** Check [what you need](#2-what-you-need), create an empty hq folder inside a parent folder, as shown in [Folders](#folders), and open Claude Code there. Run these two commands one at a time:

1. Add the marketplace:

   ```
   /plugin marketplace add ceo-of-agents/ceo-of-agents-core
   ```

2. Install the plugin. When asked where to install, pick project scope:

   ```
   /plugin install ceo-of-agents@ceo-of-agents
   ```

Using the `/plugin` menu instead? In the "Add Marketplace" field, type only `ceo-of-agents/ceo-of-agents-core`.

**2. Start** (same folder) and say what the fleet is for:

```
/ceo-of-agents:init-fleet
```

**3. Talk.** No more commands: talk to your chief of staff in plain language. It shows what waits on you, and you approve in your own words, for example "Yes, merge the login fix."

Full steps: [Install](#3-install) · [First run](#4-first-run) · [Daily use](#5-daily-use)

## 1. The five purposes

| Purpose | What changes |
|---|---|
| **job** | Your work at an employer. The employer's accounts count as this org's; personal accounts stay out. Optional link to the employer's rules on data and AI. Never joins a holding. |
| **product** | One product. Suggested departments: engineering, design and brand, growth and social, business. Employer accounts stay out. Can join a holding. |
| **startup** | A venture. Suggests legal and finance too. Same rules as product. |
| **company** | A company, or a **holding**: it follows its companies without changing them, gives you one pending list across them, and sets shared rules (approvals, model limits) they follow. |
| **personal** | Your own life: health, money, paperwork. Personal data stays on your computer, out of git. Suggested departments (health, money, paperwork) only prepare and remember: your doctor, accountant or lawyer decides, and they never file, sign or pay. Never joins a holding. |

You pick each department, or none. Take the suggested ones as they are, change what one covers, write your own from scratch, or bring agents and skills you already have; setup warns you when two departments cover the same work. At the first session your chief of staff offers to draw your org chart from the setup, no extra department needed.

## 2. What you need

- **Claude Code** on your own machine, signed in: the terminal, the desktop app, or an IDE extension such as VS Code or JetBrains.
- **git** and an **empty folder** for the hq, inside a parent folder ([Folders](#folders)).
- **A GitHub account** to host the hq as a private repo (you can add the remote later).
- **`gh` (GitHub CLI)**, optional: only if your agents work on GitHub, for example to open pull requests or keep your roadmap up to date.

Not needed: coding skills, servers, extra API keys or scheduled jobs. The plugin runs nothing unless you open a session; a scheduled task in your Claude account is set up only if you ask for one.

## 3. Install

### Folders

Set up your folders once, before you install:

1. Create a parent folder for your GitHub account or organization, and name it after it (for example `my-org`). If you already keep that account's repos in one folder, use that one.
2. Inside it, create an empty folder for the hq (for example `my-org-hq`). This is the folder you open in Claude Code, every time.
3. Product repos (your code), if you have any, go next to the hq, inside the same parent folder. Never put them inside the hq folder: a repo inside another repo mixes your records with code and confuses git.

```
my-org/            <- one folder per GitHub account or organization
  my-org-hq/       <- the hq: run Claude Code here
  product-a/       <- a product repo, next to the hq
  product-b/
```

If the hq is the only thing you keep on GitHub, you have nothing more to do: the parent folder and the hq folder are all you need.

### Already have a second brain?

**You've basically built your org already, you just didn't know it.** You keep everything: your notes, your CLAUDE.md files and your own agents stay where they are, nothing is moved or copied, and the hq lives in its own folder next to them. With the plugin in Claude Code, bring your own agents or skills in at setup, by name or path, and they work as they are; point your chief of staff to a note whenever you need it.

### Coming from your own system

If you already keep notes (a "second brain"), a CLAUDE.md, skills, agents, plugins or MCP servers, start setup with **"I already have a system"** instead of "Start fresh". Setup then looks at what you have and asks you what to do with each item. It never changes your files and copies nothing unless you say so.

- **What it reads.** Names, folder structure and counts only: the skills and agents in `~/.claude` and in the project folders you name, the installed plugins, the names of your MCP servers, your CLAUDE.md files (headings and length) and a notes folder you pick. It never opens a note and never reads the settings of an MCP server, which may hold keys.
- **Before each part, it tells you.** In plain words: what will be read, why, that your computer is about to ask for permission (Claude Code asks before reading outside the hq folder; on a Mac the system may ask whether the app can reach Documents, Desktop or iCloud Drive), what to answer, and what happens if you decline: that part is skipped and setup goes on. Nothing is read without your yes. If a read fails, it says what could not be read and asks whether to skip it or try again.
- **Your notes folder.** In the desktop app you pick it with the system folder picker. In the terminal you type its path.
- **You confirm a table, row by row.** For each skill or agent: an own department (used as it is, never rewritten) or a tool your chief of staff uses; for the notes folder: a link kept on this computer only (in `accounts.local.yaml`, which git ignores); for a CLAUDE.md: a few proposed vision or operating lines you can edit or drop. Each row ends in **link** (point to it where it is), **copy** (only skills, agents and CLAUDE.md lines; never notes) or **leave**. Nothing is copied by default, and no MCP server is granted to anyone.
- **Scripts and front-ends.** An [answers file](schemas/setup-answers.yaml) can say `existing: true`, or `existing: {notes_path: /absolute/path}`; it never starts the scan by itself. See [examples/setup-answers/express-existing.yaml](examples/setup-answers/express-existing.yaml).

### Install the plugin

Install the plugin in your hq folder, not for your whole computer. Open the empty hq folder in Claude Code (terminal: `cd` into it and run `claude`; desktop app: open it in the Code tab), then run the two commands in [Get started](#get-started-in-30-seconds), step 1, one at a time.

Or from your shell, inside that folder:

```
claude plugin marketplace add ceo-of-agents/ceo-of-agents-core
claude plugin install ceo-of-agents@ceo-of-agents --scope project
```

The plugin is then turned on in the folder's `.claude/settings.json`, so it loads only in your hq. Install it once, at project scope only: a second copy at another scope can stay on an older version and be the one that loads. On another computer, or after moving the folder, run the same commands inside your hq's clone: being turned on in `.claude/settings.json` is not enough, the plugin must be installed for that folder.

To check for an install at another scope, run `claude plugin list` (or `/plugin`, Installed tab) and read the Scope line of `ceo-of-agents@ceo-of-agents`. The list also shows project installs of your other folders, so a second entry is a problem only when it is at user scope or for this same folder. To remove a user-scope copy, first install at project scope in each of your hqs (a user-scope install may be what your other hqs use), then run:

```
claude plugin uninstall ceo-of-agents@ceo-of-agents --scope user
```

## 4. First run

In your hq folder, run the setup command from [Get started](#get-started-in-30-seconds), step 2. Then:

1. Choose **Express** (four questions: language, purpose, name, departments; sensible defaults for everything else, all listed in the summary so you can change any of them) or **Full setup** (every setting is asked). A front-end or script can do the same with an answers file that says `mode: express` ([format](schemas/setup-answers.yaml)). The full list of questions:
   - the language to chat in (asked first, unless you already wrote something)
   - purpose (for a company: company or holding)
   - org name (the short id used inside the files is derived from it; you can change it)
   - what the org does and why
   - the language of the files
   - departments (from the catalog, your own, or none), and names for your CoS and departments
   - approval rules and which Claude models to use
   - a holding's shared rules, if any
   - an optional GitHub repo, and your product's repos and roadmap board if you have them
   - how commits and pull requests are signed

   Optional answers can be "later": your chief of staff puts them on your list to answer later.

   Setup can also look at the services you already connected in Claude Code (chat, docs, code) to suggest names, channels and repos. It asks once; say no and nothing changes. Say yes and you pick which services are this org's: only those are read, read-only, and you confirm every suggestion before it is written. Reading them gives no agent access to them.
2. Confirm the summary, and your hq is ready: your chief of staff and departments are set up in a git repo you own.
3. Approve the permission prompt that appears, then the first save (commit). The setup never pushes: you choose when.

## 5. Daily use

### Open a session

Open Claude Code in the hq folder. The CoS gets the latest hq, reads what departments left for it and gives you a short status with the codes of what waits on you.

Your hq grows every day, but each session reads only a small set of files at the start. If those files grow past their size budget, the CoS says so and offers to move the detail into linked notes. Work that spans several sessions or departments gets its own folder with a one-page status, and every folder of documents has a one-line index, so your agents open only what they need. Old documents can be archived: they move to `archive/`, stay in git, and stop showing up in everyday searches. The weekly brief checks for clutter and proposes what to archive; nothing moves without your OK.

### Talk in plain language

| You say | What happens |
|---|---|
| "I have an idea: a referral program for early users." | The CoS frames it, checks for duplicates, picks the route (a decision card, a department task or a note) and runs it. |
| "Decide whether we keep the free tier." | A decision card with a short title, options and a recommendation, added to your pending list. |
| "Yes, merge the login fix." or "Option b for the beta price." | The CoS runs exactly that, or records your decision, then clears the item and updates the state. |
| "Brief." | A dated brief, saved in the hq: changes, sourced numbers, risks, pending items, and a cleanup check that proposes what to archive. |
| "Pass to engineering: why did the last release fail?" | The CoS forwards your text, returns the answer verbatim and adds its comment. |
| "Resume." | The CoS picks up from the state, the latest brief and the inbox, and proposes a next step. |

### What needs your OK

Your agents do safe things on their own (drafts, research), tell you before saving changes, and ask for your OK before anything that goes outside or can't be undone: merging, publishing, spending money, contacting people. What waits for you gets a short title, so you can approve several at once in your own words (for example "approve the login fix and the store copy"). The chief of staff names each item before acting.

On a repo that other people work on, your agents ask you before they write anything there, even an issue or a comment. Setup asks about each repo you register, except the hq, which is yours.

### Direct session with one department

For long work in one department, open it directly from the hq folder:

```
claude --agent mike
```

Use the name you gave the department, in lowercase (for example `mike`), or its role (for example `engineering`) if you kept the role name. It leaves a note for the CoS; its decisions count only once the CoS records them.

## 6. Update

Update from `/plugin` (Installed tab, **Update now**) or from your shell, inside your hq folder:

```
claude plugin update ceo-of-agents@ceo-of-agents --scope project
```

Auto-update is off by default for third-party marketplaces; turn it on in `/plugin`, Marketplaces tab.

### If an update fails

Try these in order:

1. Refresh the marketplace: `claude plugin marketplace update ceo-of-agents`.
2. Update the install for the right scope: `claude plugin update ceo-of-agents@ceo-of-agents --scope <user|project>`. Use `project` if you followed the install steps, and run it inside your hq folder.
3. Restart Claude Code: the new version loads only in a new session.

If it still fails, run `claude plugin list` and look for a second install at another scope: see [Install the plugin](#install-the-plugin) for how to read the list and remove an extra copy.

If your git config rewrites GitHub HTTPS URLs to SSH (`url.git@github.com:.insteadOf https://github.com/`), the marketplace fetch goes over SSH and needs a working SSH agent with your key loaded. If the fetch fails, load the key (for example `ssh-add`) or remove the rule, then retry.

Old versions stay in the plugin cache (`~/.claude/plugins/cache/`) after an update. They are harmless: only the installed version loads.

An update never changes your hq by itself: at the start of a session your chief of staff notices the new version and offers to bring your hq up to date, and nothing in your hq changes until you say OK. Each update is described in [`migrations/`](migrations/README.md); your CoS shows a short summary of what changed and saves it as one commit per update.

## 7. Built with ceo-of-agents

### <img src="assets/partitelle-app-icon.svg" width="56" height="56" align="absmiddle" alt="partitelle logo">&nbsp; [partitelle](https://github.com/partitelle)

Organize your weekly game without the group-chat chaos: sign-ups, teams and reminders, all handled for you.

Run by a CEO, a chief of staff and five departments: engineering and product, design and brand, business, growth and social, and legal (advisory).

<img src="assets/partitelle-org-chart.png" width="100%" alt="partitelle org chart: the CEO, then Giulia the chief of staff, then five departments: Mike (engineering and product), Alpha (design and brand), Kyle (business), Fanny (growth and social) and Lara (legal, advisory)">

### <img src="assets/logo-square.svg" width="56" height="56" align="absmiddle" alt="ceo-of-agents logo">&nbsp; [ceo-of-agents](https://github.com/ceo-of-agents)

Run by a CEO, a chief of staff and four departments: engineering, design and brand, legal (advisory) and context engineering, which finds and cuts token use. They build both this plugin and the [desktop app](https://github.com/ceo-of-agents/ceo-of-agents-desktop).

<img src="assets/coa-org-chart.png" width="100%" alt="ceo-of-agents org chart: the CEO, who decides and approves, then Giulia the chief of staff, then four departments: Mike (engineering), Alpha (design and brand), Jane (legal, advice only) and Andrej (context engineering, cuts token use). The CEO can also talk to any department directly. All work lands as commits in one git repo">

## License

MIT. See [LICENSE](LICENSE).
