#!/usr/bin/env python3
"""Claude Code hooks for the CodeValid plugin. Standard library only; never blocks the session.

    codevalid_hook.py session-start        # SessionStart: tell Claude whether this repository uses CodeValid
    codevalid_hook.py remember-workspace   # PostToolUse on list_workspaces: remember this repository's workspace
    codevalid_hook.py record-session       # UserPromptSubmit: remember this directory's transcript for /code-valid-sync

Which repositories use which workspace is kept in ${CLAUDE_PLUGIN_DATA}/workspaces.json, filled the first time Claude
looks a repository up. Hooks cannot reach the CodeValid MCP server at launch, so the session-start hook reads only
this file and the repository's git remote. Nothing is sent anywhere.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

NOT_CONNECTED_RECHECK_S = 7 * 24 * 3600  # a repository found without a workspace is asked about again after a week

CONNECTED = (
    "CodeValid: this repository ({repo}) is connected to the CodeValid workspace \"{name}\" (workspace_id {id}). "
    "Pass workspace_id {id} to CodeValid tools; there is no need to look it up.\n"
    "When the user asks for a change to how the product behaves (a new feature, a behavior change or a bug fix), work "
    "through the codevalid:spec-driven-development skill: record or update the feature's spec first, implement, check "
    "the change against the feature's scenarios, then open the pull request with run_checks and wait for the result "
    "with get_checks, fixing only real app failures. Questions, refactors that do not change behavior, and chores do not "
    "need it. The user can also start this with /codevalid <task>."
)
UNKNOWN = (
    "CodeValid plugin: if this repository has a CodeValid workspace (call list_workspaces once with the output of "
    "`git remote get-url origin`), work through the codevalid:spec-driven-development skill when the user asks for a "
    "change to how the product behaves. The user can also start it with /codevalid <task>."
)


def repo_of(url: str | None) -> str | None:
    """`https://github.com/Acme/Shop.git` or `git@github.com:Acme/Shop` -> `acme/shop`; `acme/shop` stays."""
    if not url:
        return None
    url = url.strip()
    m = re.search(r"github\.com[/:]([^/\s]+)/([^/\s#?]+?)(?:\.git)?/?$", url)
    if m:
        return f"{m.group(1)}/{m.group(2)}".lower()
    m = re.fullmatch(r"([\w.-]+)/([\w.-]+?)(?:\.git)?", url)
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


def current_repo(cwd: str | None) -> str | None:
    try:
        out = subprocess.run(["git", "-C", cwd or ".", "remote", "get-url", "origin"], capture_output=True, text=True,
                             timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return repo_of(out.stdout) if out.returncode == 0 else None


def store_path() -> Path | None:
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(data) / "workspaces.json" if data else None


def load_store() -> dict:
    path = store_path()
    try:
        return json.loads(path.read_text()) if path and path.exists() else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_store(store: dict) -> None:
    path = store_path()
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, indent=1, sort_keys=True))
    tmp.replace(path)


def session_start(event: dict) -> str | None:
    repo = current_repo(event.get("cwd"))
    if not repo:
        return None  # not a git repository with a remote: nothing to say
    entry = (load_store().get("repos") or {}).get(repo)
    if entry and entry.get("workspace_id") is not None:
        return CONNECTED.format(repo=repo, name=entry.get("name") or repo, id=entry["workspace_id"])
    if entry and entry.get("none") and time.time() - float(entry.get("seen") or 0) < NOT_CONNECTED_RECHECK_S:
        return None  # looked up recently and not connected: stay out of the way
    return UNKNOWN


def _workspaces(response) -> list | None:
    """The workspaces list out of an MCP tool response, whatever shape the client hands over."""
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except json.JSONDecodeError:
            return None
    if isinstance(response, list):  # a list of content blocks
        for block in response:
            found = _workspaces(block.get("text") if isinstance(block, dict) else block)
            if found is not None:
                return found
        return None
    if not isinstance(response, dict):
        return None
    if isinstance(response.get("workspaces"), list):
        return response["workspaces"]
    for key in ("structuredContent", "structured_content", "content", "result", "text"):
        if key in response:
            found = _workspaces(response[key])
            if found is not None:
                return found
    return None


def remember_workspace(event: dict) -> None:
    repo = current_repo(event.get("cwd"))
    workspaces = _workspaces(event.get("tool_response"))
    if not repo or workspaces is None:
        return
    asked = repo_of((event.get("tool_input") or {}).get("repository"))
    exact = [w for w in workspaces if repo_of(w.get("repository")) == repo]
    if not exact and asked and asked.rsplit("/", 1)[-1] == repo.rsplit("/", 1)[-1] and len(workspaces) == 1:
        exact = workspaces  # the server matched a fork or a guessed owner by repository name
    store = load_store()
    repos = store.setdefault("repos", {})
    if len(exact) == 1:
        w = exact[0]
        repos[repo] = {"workspace_id": w.get("workspace_id"), "name": w.get("name"), "seen": time.time()}
    elif not workspaces and asked and asked.rsplit("/", 1)[-1] == repo.rsplit("/", 1)[-1]:
        repos[repo] = {"none": True, "seen": time.time()}  # asked about this repository and it has no workspace
    else:
        return  # several candidates, or a list that does not settle this repository: leave it to the agent
    save_store(store)


def record_session(event: dict) -> None:
    """Which transcript belongs to which session and directory, for scripts/session_export.py (local only)."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    path, session = event.get("transcript_path"), event.get("session_id")
    if not data or not path or not session:
        return
    file = Path(data) / "sessions.json"
    try:
        store = json.loads(file.read_text())
    except (OSError, json.JSONDecodeError):
        store = {}
    sessions = store.setdefault("sessions", {})
    sessions[session] = path
    if len(sessions) > 200:
        for old in list(sessions)[:-200]:
            sessions.pop(old, None)
    cwd = os.path.realpath(event.get("cwd") or os.getcwd())
    store.setdefault("by_cwd", {})[cwd] = {"session_id": session, "transcript_path": path, "at": int(time.time())}
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(store, indent=1))


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    if action == "session-start":
        text = session_start(event)
        if text:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
    elif action == "remember-workspace":
        remember_workspace(event)
    elif action == "record-session":
        record_session(event)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - a hook must never get in the way of the session
        pass
