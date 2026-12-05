# Unreleased: point app users to the connector editor

In an app session, the chief of staff now points to the desktop app's connector editor (Settings > Connectors) instead of terminal commands, and gives no restart instruction because the app restarts the affected chats. Terminal sessions are unchanged. Granting a connector to a department still goes through a decision card.

No schema changes. `org/*`, `state/*` and the other schema versions stay as they are.

## What changes

Only wording in two hq files changes (`operating-model.md` and `CLAUDE.md`); the rendered text is the same in terminal sessions.

## Edits

1. `operating-model.md`, "Running inside the desktop app": replace the table row for `/mcp` with the row `| `/mcp`, `claude mcp add`, `claude mcp remove`, or signing in to a connector from the terminal | Settings > Connectors (see "Connectors in the app" below). |`. Reason: the old row told the user to ask the chief of staff to add a connector, which is not needed for the app editor.
2. `operating-model.md`: add the subsection "### Connectors in the app" before "## What lives where". It lists: add or remove in Settings > Connectors at local scope (this computer only), the Sign in button for OAuth servers, claude.ai connectors managed on claude.ai, no restart instruction, and that the editor does not change department tool lists so a grant still goes through a decision card.
3. `CLAUDE.md`, "How to talk to the CEO": in the line that starts "In an app session, never give a terminal-only step", append "(for a connector: Settings > Connectors, no restart; a grant to a department still goes through a decision card)" after the reference to "Running inside the desktop app".

Plain summary for the CEO: In the app, connectors are added, removed and signed in to from Settings > Connectors, with no restart to do; giving a department a connector still needs your decision.

## Check after applying

- `operating-model.md` has the "Connectors in the app" subsection and the updated `/mcp` row.
- The `CLAUDE.md` line about terminal-only steps mentions Settings > Connectors.
- `company/state.md` is still under its size budget.
