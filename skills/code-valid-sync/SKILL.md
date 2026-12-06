---
name: code-valid-sync
description: The default way to bring CodeValid up to date with this coding session. Uploads the conversation since the last sync (chat text only, secrets removed); CodeValid works out the decisions, who made each one, and updates or creates every feature they touch. Use when the user types /code-valid-sync, asks to update, record, save or sync CodeValid with what was decided, or when you would record features in CodeValid after finishing work. Use update-feature only when the user explicitly asks to create a feature or says exactly what one feature should say.
argument-hint: "[optional: what to focus on]"
---

# /code-valid-sync

The user wants CodeValid's features brought up to date with this session. Focus, if given: $ARGUMENTS

This is the default for every CodeValid update from a session: when the user asks to "update CodeValid", "record
the features", "save this to CodeValid", or when your plan says you will record features after the work, sync.
Do not call `create_feature` or `update_feature` for that; CodeValid creates the features it needs. Write a feature
directly (update-feature skill) only when the user explicitly asks to create a feature or dictates the exact change.

You do not write a sync document. CodeValid reads the conversation, lists the specification decisions (what
the product must do and how it is built), notes who made each one (the user, or you as their agent), matches
them to features or creates features, writes them in, and stores the conversation on the workspace's Documents
page. Every change is logged under the user or under their agent ("Claude Code · for <name>").

## 1. Run it in the background

**In Claude Code**, start a background fork (the `Agent` tool with `subagent_type: "fork"` and
`run_in_background: true`) with only this instruction: "Do steps 2-4 of the code-valid-sync skill and report
the result in two lines." Tell the user in one line that the sync is running, and carry on. Pass the fork's two
lines on when it reports back.

**In a client without background subagents**, do steps 2-4 yourself now.

## 2. Upload the conversation

Pick the workspace with the select-workspace skill (`list_workspaces`) unless one is already chosen.

Call `start_session_upload` with the workspace id, `client: "claude-code"` and the current git branch. Then run
the plugin's export script with the returned `upload_url` (the plugin's root directory is `${CLAUDE_PLUGIN_ROOT}`):

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_export.py" --upload-url "<upload_url>" --cwd "$PWD"
```

The script keeps only the typed messages and your replies (no tool calls, tool output or files), removes
secrets, sends only what is new since the last sync, and prints one JSON line with the `sync_id`. Never paste
the conversation into a tool call yourself.

- `"status": "nothing_new"`: nothing to sync; say so and stop.
- An error, or a client that cannot run the script: go to step 3.

## 3. Without the script: send a summary

Call `sync_session` with the workspace id, the branch, `client`, and a `summary` in plain words: per feature,
what was decided (with its values), who decided it (the user or you) and why. Add `user_messages`: the user's own
messages that state or accept a decision, copied word for word.

## 4. Report

Call `get_sync` with the `sync_id` and `wait_minutes: 5`. End with two lines, the first starting with
`CodeValid sync <sync_id>`:

- `CodeValid sync 12: updated Refund before pickup, created Partial refunds (7 decisions, 5 yours).`
- Then, if any: failed features with their error, or "still processing; check the Documents page".
