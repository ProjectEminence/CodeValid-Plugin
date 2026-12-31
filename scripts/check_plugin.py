"""Check the plugin before a release. Exits non-zero with one line per problem.

- every manifest and MCP file is valid JSON with the fields each client needs;
- all MCP entries point at the server named in tools.json;
- every skill has `name` and `description` frontmatter;
- skills name only tools listed in tools.json, and every tool is used by a skill.

tools.json is the published tool contract: the CodeValid MCP server's tests check it against the tools
the server registers.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_CANDIDATE = re.compile(r"`([a-z]+(?:_[a-z]+)+)`")
_TOOL_VERBS = ("list_", "search_", "get_", "update_", "create_", "run_", "sync_", "start_", "assign_")
# Result fields and arguments the skills mention in backticks that look like tool names.
_FIELDS = {"run_id", "sync_id", "update_criteria"}  # update_criteria: an update_feature argument


def _json(path: Path, out: list[str]):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        out.append(f"{path.relative_to(ROOT)}: missing")
    except json.JSONDecodeError as exc:
        out.append(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
    return None


def problems() -> list[str]:
    out: list[str] = []
    contract = _json(ROOT / "tools.json", out) or {}
    tools = set((contract.get("tools") or {}).keys())
    server = contract.get("server")
    if not tools or not server:
        out.append("tools.json: needs `server` and `tools`")

    claude = _json(ROOT / ".claude-plugin" / "plugin.json", out) or {}
    agent = _json(ROOT / "plugin.json", out) or {}
    market = _json(ROOT / ".claude-plugin" / "marketplace.json", out) or {}
    codex_market = _json(ROOT / ".agents" / "plugins" / "marketplace.json", out) or {}
    names = {claude.get("name"), agent.get("name")}
    if names != {"codevalid"}:
        out.append(f"plugin names differ or are not 'codevalid': {sorted(map(str, names))}")
    versions = {claude.get("version"), agent.get("version"), contract.get("version")}
    if len(versions) != 1:
        out.append(f"versions differ across .claude-plugin/plugin.json, plugin.json and tools.json: {sorted(map(str, versions))}")
    if not agent.get("$schema"):
        out.append("plugin.json: Agent Plugins manifests need $schema")
    if not any(p.get("name") == "codevalid" and p.get("source") == "./" for p in market.get("plugins") or []):
        out.append(".claude-plugin/marketplace.json: needs the codevalid entry with source './'")
    if not any(p.get("name") == "codevalid" for p in codex_market.get("plugins") or []):
        out.append(".agents/plugins/marketplace.json: needs the codevalid entry")

    # Claude Code's .mcp.json may let CODEVALID_MCP_URL override the server for local testing; the default
    # must still be the published server. Codex and Cursor read mcp.json, which names the server outright.
    for rel, kind, url in ((".mcp.json", "http", f"${{CODEVALID_MCP_URL:-{server}}}"), ("mcp.json", "streamable-http", server)):
        entry = ((_json(ROOT / rel, out) or {}).get("mcpServers") or {}).get("codevalid") or {}
        if entry.get("type") != kind or entry.get("url") != url:
            out.append(f"{rel}: codevalid must be type {kind!r} at {url}")

    hooks_rel = claude.get("hooks")
    if hooks_rel:
        hooks = _json(ROOT / hooks_rel, out) or {}
        events = hooks.get("hooks") or {}
        if not events:
            out.append(f"{hooks_rel}: needs a top-level 'hooks' object")
        for event, groups in events.items():
            for group in groups:
                for hook in group.get("hooks") or []:
                    for script in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", hook.get("command", "")):
                        if not (ROOT / script).is_file():
                            out.append(f"{hooks_rel}: {event} runs {script}, which does not exist")
                        elif script.endswith(".py"):
                            try:
                                compile((ROOT / script).read_text(encoding="utf-8"), script, "exec")
                            except SyntaxError as exc:
                                out.append(f"{script}: {exc}")
        if (ROOT / "hooks" / "hooks.json").exists():
            out.append("hooks/hooks.json: Cursor reads this name in its own format; keep Claude Code hooks in claude-hooks.json")

    used: set[str] = set()
    # Skills parked in disabled/ are not loaded by any agent, but still count as users of the tools they name.
    skills = sorted((ROOT / "skills").glob("*/SKILL.md")) + sorted((ROOT / "disabled" / "skills").glob("*/SKILL.md"))
    if not skills:
        out.append("skills/: no skills found")
    for path in skills:
        text = path.read_text(encoding="utf-8")
        head = text.split("\n---", 1)[0]
        if not text.startswith("---\n") or "\nname:" not in head or "\ndescription:" not in head:
            out.append(f"{path.relative_to(ROOT)}: frontmatter needs name and description")
        for name in _CANDIDATE.findall(text):
            if not name.startswith(_TOOL_VERBS) or name in _FIELDS:
                continue
            if name in tools:
                used.add(name)
            else:
                out.append(f"{path.relative_to(ROOT)}: names unknown tool `{name}`")
    for name in sorted(tools - used):
        out.append(f"tool `{name}` is not used by any skill")
    return out


if __name__ == "__main__":
    found = problems()
    for line in found:
        print(line)
    print("ok" if not found else f"{len(found)} problem(s)")
    sys.exit(1 if found else 0)
