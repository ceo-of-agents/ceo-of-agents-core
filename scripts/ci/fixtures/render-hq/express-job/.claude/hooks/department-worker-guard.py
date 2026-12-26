#!/usr/bin/env python3
"""PreToolUse hook on Agent: a department dispatched as a sub-agent starts its
workers in the foreground, so it cannot hand back before they end.

A background worker is not stopped when the department ends its run: it keeps
writing and nobody reviews it. The end of the run is not the place to check:
the background tasks a stop hook sees are those of the whole session, with no
owner. So the start is rewritten instead: `updatedInput` holds the whole tool
input plus `run_in_background: false`, with no permission decision, so the
permission rules still apply.

Limits: a direct session (no `agent_id`) is left alone, because it stays open
and receives the result. It never denies and keeps no state, so it cannot loop.
It fails open: on any error the start goes through unchanged, with a system
message. It does not cover a front end that moves a running worker to the
background.

Python 3.9+, standard library only.
"""
import json
import sys


def run():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    if data.get("tool_name") not in ("Agent", "Task"):
        return None
    agent_id = data.get("agent_id")
    tool_input = data.get("tool_input")
    if not isinstance(agent_id, str) or not agent_id or not isinstance(tool_input, dict):
        return None
    if tool_input.get("run_in_background") is False:
        return None
    updated = dict(tool_input, run_in_background=False)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": updated}}


def main():
    try:
        out = run()
    except Exception as e:  # fail open on anything unexpected
        msg = ("%s: %s" % (type(e).__name__, e)).replace("\n", " ")[:120]
        out = {
            "systemMessage": "Department worker guard could not check this start, which went through unchanged: " + msg
        }
    if out is not None:
        sys.stdout.write(json.dumps(out, ensure_ascii=True))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
