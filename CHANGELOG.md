# Changelog

## Unreleased

- Release tags: `list_tags`, `create_tag`, `update_tag` and `assign_to_tag`, and the `release-tags` skill. Ask your agent to create
  a release (or a sprint) with a due date, move that date later, and put features, single acceptance criteria or single scenarios in it; it
  shows on CodeValid's Tags page.
- `create_feature` and `update_feature` take explicit parts, so nothing is parsed from free text: `title`,
  `description`, `add_criteria`, `update_criteria` (`{id, text}`), `remove_criteria` (ids),
  `set_technical_sections` / `technical_sections` (`{heading, content}`), `remove_technical_sections` (headings).
- Sync is the default for updating CodeValid from a session: `/code-valid-sync` can now be used by the agent when
  you ask it to update CodeValid (or it planned to record features), and `update-feature` (`create_feature`,
  `update_feature`) is used only when you explicitly ask to create a feature or dictate an exact change.
- `/code-valid-sync`: the agent summarizes the session since the last sync into a sync document (per feature: the
  user's decisions with their words, the agent's decisions with their reason and `(assumed)` when unconfirmed, the
  acceptance criteria tagged with the decisions they come from, technical `##` sections) and sends it with the new
  `sync_session` tool; in Claude Code a background fork does it. `get_sync` reports the outcome. CodeValid shows
  the document on the Documents page and logs each change as the user's or as "<user>'s agent".
- Disabled for now: the `spec-driven-development` skill, `/codevalid` and the session-start hook (parked in
  `disabled/`, not loaded). The hook that remembers a repository's workspace stays.
- Removed the code tools `search_code`, `get_code` and `get_similar_code`, and the `search-code` skill: the agent
  finds code with its own tools.
- `/codevalid <task>`: a skill you invoke to run a task through the spec-driven loop.
- Claude Code hooks (`hooks/claude-hooks.json`, `scripts/codevalid_hook.py`): at session start, a repository connected
  to CodeValid gets its workspace id and the instruction to use the spec-driven loop for behavior changes; after the
  first `list_workspaces`, the plugin remembers the repository's workspace on this machine. Kept out of
  `hooks/hooks.json` because Cursor reads that name in its own format.
- `scripts/check_plugin.py` checks the hooks file and the scripts it runs; `scripts/dev-plugin.sh` copies them.

## 1.0.0 - 2026-11-20

First release.

- Twelve tools: `list_workspaces`, `search_code`, `search_features`, `get_code`, `get_similar_code`,
  `get_feature`, `get_test_result`, `list_test_results`, `update_feature`, `create_feature`, `run_checks`,
  `get_checks`.
- Five skills: `select-workspace`, `search-code`, `read-feature`, `update-feature`,
  `spec-driven-development`.
- Manifests for Claude Code (`.claude-plugin/`), and for Cursor and Codex (Agent Plugins `plugin.json` and
  `mcp.json`).
