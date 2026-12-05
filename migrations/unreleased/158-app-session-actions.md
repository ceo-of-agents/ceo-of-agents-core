# Unreleased: map terminal-only steps to app actions in app sessions

In an app session, the chief of staff and the departments now give the app action instead of a terminal-only step: no restart of Claude Code, no slash command, no `claude --agent`. `operating-model.md` gets a short table, "Running inside the desktop app", and `CLAUDE.md` one bullet that points to it. Terminal sessions are unchanged.

Why: in the desktop app the user cannot type slash commands and the app restarts chats itself, so a terminal instruction ("restart Claude Code", "/plugin, Update now", "claude --agent <agent>") leaves the user stuck. The `hq-version` and `init-fleet` skills carry the same variants inline; those two edits and the matching line in `docs/design.md` are plugin-only and need no change in the hq.

No schema version changes: `org.yaml` stays `org/5`, `company/state.md` stays `state/1`; only the wording of two instruction files changes.

Plain summary for the CEO: "When you use the desktop app, I now point you to the app's own buttons (Update, Settings, New Session, Open chat) instead of terminal steps like restarting or typing slash commands. In the terminal nothing changes. I added one short table to my operating notes and one line to my instructions."

## Edits

Find each place by its `##` heading. Do step A first, then step B.

### A. In `operating-model.md`

A1. Add a new section right before "## What lives where" (right after "## Titles and links in chat").

Old text:

```
## What lives where
```

New text:

```
## Running inside the desktop app

An app session is one whose system prompt has a line starting `[ceo-of-agents] app session`; terminal sessions are unchanged. Where that line lists the app's own actions, it wins over this table.

| Terminal instruction | In an app session |
|---|---|
| Restart Claude Code | Nothing to do: the app restarts chats (after a plugin update, Settings > Apply now). Chat > New Session starts a fresh one. |
| `/plugin` update (Installed tab, Update now) or `claude plugin update` | The Update button in the app's top bar. |
| `claude plugin install ... --scope project`, then restart | The app's setup screen installs the plugin for the org. |
| `claude plugin uninstall` of an extra copy | Give the command with the `!` prefix; the app runs it after the CEO confirms. |
| `/mcp` | Settings > Connectors. To add one, the CEO asks the CoS, who prepares the card. |
| `claude --agent <agent>` | Open the department's chat from the org chart (Open chat). |
| A `!` command | The same: the app asks the CEO to confirm. |
| Other slash commands | Not available: the CoS does the step or says what to do in the app. |

## What lives where
```

### B. In `CLAUDE.md`

B1. In "## How to talk to the CEO", add one bullet right after the bullet that starts `- Name items by title` and before the bullet that starts `- Give context when naming a thing`.

Old text:

```
- Give context when naming a thing: say what it is and where it is, with a link, never just "the PR".
```

New text:

```
- In an app session, never give a terminal-only step (restart Claude Code, slash commands, `claude --agent`): use the app action in `operating-model.md`, "Running inside the desktop app".
- Give context when naming a thing: say what it is and where it is, with a link, never just "the PR".
```

## Check after applying

- `operating-model.md` has the section "Running inside the desktop app", between "Titles and links in chat" and "What lives where".
- `CLAUDE.md`, in "How to talk to the CEO", has the bullet that starts `In an app session, never give a terminal-only step`.
- Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-boot-set.sh"` from the hq root: `CLAUDE.md` is still within its budget; if it is over, shorten per the report and keep the new bullet.
- Nothing else in the two files changed.
