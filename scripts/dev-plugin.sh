#!/usr/bin/env bash
# Make a copy of this plugin that points at another CodeValid MCP server (a local or staging one),
# for testing before a release. The copy is named "codevalid-dev" so it never clashes with an
# installed "codevalid".
#
#   scripts/dev-plugin.sh http://localhost:8080/mcp [out-dir]
#   claude --plugin-dir <out-dir>
set -euo pipefail

url="${1:?usage: dev-plugin.sh <mcp-url> [out-dir]}"
out="${2:-${TMPDIR:-/tmp}/codevalid-dev-plugin}"
root="$(cd "$(dirname "$0")/.." && pwd)"

rm -rf "$out"
mkdir -p "$out/.claude-plugin"
cp -R "$root/skills" "$out/skills"
cp -R "$root/hooks" "$out/hooks"
mkdir -p "$out/scripts" && cp "$root/scripts/codevalid_hook.py" "$out/scripts/"
# the copy's skills are namespaced codevalid-dev:, so point the cross-references at them
grep -rl "codevalid:spec-driven-development" "$out/skills" "$out/scripts" | while read -r f; do
  sed -i.bak 's/codevalid:spec-driven-development/codevalid-dev:spec-driven-development/g' "$f" && rm -f "$f.bak"
done
python3 - "$root" "$out" "$url" <<'PY'
import json, sys
root, out, url = sys.argv[1:4]
manifest = json.load(open(f"{root}/.claude-plugin/plugin.json"))
manifest["name"] = "codevalid-dev"
manifest["description"] = f"CodeValid plugin pointed at {url} (testing only)"
json.dump(manifest, open(f"{out}/.claude-plugin/plugin.json", "w"), indent=2)
json.dump({"mcpServers": {"codevalid": {"type": "http", "url": url}}}, open(f"{out}/.mcp.json", "w"), indent=2)
agent = json.load(open(f"{root}/plugin.json"))
agent["name"] = "codevalid-dev"
json.dump(agent, open(f"{out}/plugin.json", "w"), indent=2)
schema = json.load(open(f"{root}/mcp.json"))["$schema"]
json.dump({"$schema": schema, "mcpServers": {"codevalid": {"type": "streamable-http", "url": url}}},
          open(f"{out}/mcp.json", "w"), indent=2)
PY
echo "$out"
