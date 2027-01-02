# CodeValid plugin

Spec-driven development with [CodeValid](https://codevalid.io), inside Claude Code, Cursor and Codex.

With the plugin installed, your coding agent can:

- **read your features**: what the product must do (acceptance criteria and technical details), the scenarios
  that check each feature, and their latest and past results;
- **keep features current** as it builds: update a feature's name, description, acceptance criteria and
  technical details, or create a feature. Every change shows in the feature's history as made by your agent
  on your behalf;
- **plan a release**: create a tag with a due date, assign the features it should ship, and ask how it is going;
- **check the change**: open the pull request so CodeValid runs the feature's scenarios against it, and get
  the results back.

You need a CodeValid account with at least one workspace connected to your GitHub repository.

## Install

### Claude Code

```
/plugin install codevalid --marketplace ProjectEminence/CodeValid-Plugin
```

Or in two steps: `/plugin marketplace add ProjectEminence/CodeValid-Plugin`, then `/plugin install codevalid@codevalid`.
Then run `/mcp`, choose `plugin:codevalid:codevalid` and sign in to CodeValid in the browser.

### Codex (CLI and ChatGPT desktop app)

```
codex plugin marketplace add ProjectEminence/CodeValid-Plugin
```

Open `/plugins` in the Codex CLI (or the Plugins Directory in the desktop app), install CodeValid, and start a new
session. Codex asks you to sign in to CodeValid the first time a tool is used.

### Cursor

Install CodeValid from the Cursor Marketplace. To install from this repository instead, copy it to
`~/.cursor/plugins/local/codevalid` and reload the window.

### Any other MCP client

Add the server `https://app.codevalid.io/mcp` and sign in when your client asks:

| Client | Command or setting |
| --- | --- |
| Claude Code | `claude mcp add --transport http codevalid https://app.codevalid.io/mcp` |
| Codex IDE extension | `codex mcp add codevalid --url https://app.codevalid.io/mcp`, then `codex mcp login codevalid` |
| Cursor | `.cursor/mcp.json`: `{"mcpServers": {"codevalid": {"url": "https://app.codevalid.io/mcp"}}}` |
| Claude apps | Settings → Connectors → Add custom connector → `https://app.codevalid.io/mcp` |

Without the plugin you get the tools and a short version of the skills. For the full guidance, copy
[`skills/`](skills) into your agent's skills folder (`.claude/skills`, `.agents/skills` or `.cursor/skills`).

## Try it

Open your repository in the agent and ask, for example:

- "Which CodeValid features cover checkout, and are they passing?"
- "Why is the 'add to cart beyond stock' check failing? Give me the result I can paste into the ticket."
- "Add an endpoint to remove an item from the cart, and update the CodeValid feature."
- "Create a release 1.2 in CodeValid, due January 20, with checkout and refunds in it."
- "Let's design product reviews together, then build it spec-first and get the CodeValid checks green."

The agent picks the CodeValid workspace from your repository's GitHub remote and asks only when more than one
workspace fits.

## What is inside

| Tool | What it does |
| --- | --- |
| `list_workspaces` | Your workspaces with their GitHub repository and default branch |
| `search_features` | Find features by meaning |
| `get_feature` | A feature's description, criteria, technical details and scenarios with latest results |
| `get_test_result` | One result in full, plus a version ready to paste |
| `list_test_results` | A scenario's result history |
| `update_feature` | Change a feature's name, description, acceptance criteria or technical details |
| `create_feature` | Create a feature; CodeValid places it in the closest group |
| `run_checks` | Open (or reuse) your branch's pull request so CodeValid checks it |
| `get_checks` | Wait for CodeValid's checks on the pull request; each result says whether to fix the code |
| `sync_session` | Send the session's decisions, feature by feature (used by `/code-valid-sync`) |
| `get_sync` | A sync's outcome: features updated or created, changes held for your review |
| `list_tags` | Your releases and sprints: dates, what each holds and its progress |
| `create_tag` | Create a release or sprint and assign to it in one call (only when you ask) |
| `update_tag` | Set or change a release's dates |
| `assign_to_tag` | Add features, criteria, scenarios or other tags to an existing one |

| Skill | What it teaches the agent |
| --- | --- |
| [`select-workspace`](skills/select-workspace/SKILL.md) | Match your repository to a CodeValid workspace |
| [`read-feature`](skills/read-feature/SKILL.md) | Read a feature, its scenarios and results, and report them as recorded |
| [`update-feature`](skills/update-feature/SKILL.md) | Only when you ask for it: create a feature, or make an exact change to one, directly |
| [`release-tags`](skills/release-tags/SKILL.md) | Create a release or sprint, put features in it, and say how it is going |

| Command | What it does |
| --- | --- |
| [`/code-valid-sync`](skills/code-valid-sync/SKILL.md) | The default way to update CodeValid from a session, and what the agent uses when you ask it to "update CodeValid". Uploads the conversation since the last sync (chat text only, secrets removed); CodeValid lists the decisions, who made each one (you, or your agent: decided or assumed), updates or creates every feature they touch, and logs each change under you or under "Claude Code · for you". In Claude Code it runs in the background. |

| Hook (Claude Code) | What it does |
| --- | --- |
| After `list_workspaces` | Remembers which workspace this repository belongs to, so later sessions skip the lookup |

## Your data and permissions

- You sign in with your CodeValid account. The agent can reach only the workspaces you can reach in the app,
  with the same role.
- Code results are file and line references; your agent reads the code from your own checkout.
- Changes made through the agent are recorded in each feature's history and are refused while someone is
  editing that feature in CodeValid.
- This repository holds no code that runs on your machine and no secrets: only the server address and the
  skills.
- [Privacy policy](https://docs.codevalid.io/privacy-policy) · [Terms of service](https://docs.codevalid.io/terms-of-service)

## Contributing

`python3 scripts/check_plugin.py` checks the manifests, the server address and the skills against
[`tools.json`](tools.json), the list of tools the CodeValid server provides. CI runs it on every pull request.

To try a change against a non-production server in Claude Code, point the plugin at it with
`CODEVALID_MCP_URL` (unset, it uses `https://app.codevalid.io/mcp`):

```
CODEVALID_MCP_URL=http://localhost:8080/mcp claude --plugin-dir .
```

For Codex or Cursor, which read `mcp.json`, make a copy pointed at the server instead:

```
scripts/dev-plugin.sh http://localhost:8080/mcp /tmp/codevalid-dev
claude --plugin-dir /tmp/codevalid-dev
```

## Versions

See [CHANGELOG.md](CHANGELOG.md). A removed or renamed tool is a new major version.
