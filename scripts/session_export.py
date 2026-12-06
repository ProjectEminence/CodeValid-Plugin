#!/usr/bin/env python3
"""Upload this Claude Code session's conversation to CodeValid for /code-valid-sync. Standard library only.

    session_export.py --upload-url URL [--session ID] [--cwd DIR] [--branch B] [--dry-run]

Reads the session transcript (the JSONL Claude Code keeps under ~/.claude/projects), keeps only the conversation
text (the person's typed messages and the agent's replies; never tool calls, tool output, thinking or files),
removes secrets, and posts it to the single-use upload URL from the MCP tool start_session_upload. Only turns
after the last sync of this session are sent, with the ten before them as context; the last sent turn is kept
in ~/.codevalid/sync-cursor.json, written only after the upload succeeds.

Which transcript: --session, else the one the plugin's UserPromptSubmit hook recorded for this directory, else
the newest transcript of this directory.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

FORMAT = "codevalid-transcript v1"
CONTEXT_TURNS = 10
MAX_TURN_CHARS = 20_000
MAX_TOTAL_CHARS = 380_000
CURSOR_FILE = Path.home() / ".codevalid" / "sync-cursor.json"

_TAGS = re.compile(
    r"<(system-reminder|command-name|command-message|command-args|local-command-stdout|local-command-stderr|"
    r"task-notification|user-prompt-submit-hook)[^>]*>.*?</\1>",
    re.S,
)
_PASTED = re.compile(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", re.S)
_SECRETS = [
    (re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[secret]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[secret]"),
    (re.compile(r"\b(sk|rk|pk)-(live|test|proj|ant)?-?[A-Za-z0-9_\-]{16,}\b"), "[secret]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[secret]"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), "[secret]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "[secret]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[secret]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-]{16,}"), r"\1 [secret]"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|token)\b(\s*[:=]\s*)(\"[^\"]+\"|'[^']+'|\S+)"),
     r"\1\2[secret]"),
    (re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^\s:/@]+:[^\s@/]+@"), r"\1[secret]@"),
]


def scrub(text: str) -> str:
    for pattern, repl in _SECRETS:
        text = pattern.sub(repl, text)
    return text


def _text_blocks(content) -> list[str]:
    if isinstance(content, str):
        return [content]
    out = []
    for block in content or []:
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
            out.append(block["text"])
    return out


def _has_tool_result(content) -> bool:
    return isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)


def read_turns(path: Path) -> list[dict]:
    """The conversation as turns ``{uuid, role, text, pasted?}``: typed messages and replies only."""
    turns: list[dict] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = row.get("type")
            msg = row.get("message") if isinstance(row.get("message"), dict) else {}
            if kind not in ("user", "assistant") or row.get("isSidechain"):
                continue
            content = msg.get("content")
            if kind == "user":
                if row.get("isMeta") or _has_tool_result(content):
                    continue
                origin = (row.get("origin") or {}).get("kind")
                if origin and origin != "human" and not row.get("isCompactSummary"):
                    continue
                role = "summary" if row.get("isCompactSummary") else "user"
            else:
                role = "assistant"
            raw = "\n".join(_text_blocks(content))
            raw = _TAGS.sub("", raw)
            pasted = bool(_PASTED.search(raw))
            typed = _PASTED.sub("", raw).strip()
            text = scrub(raw if not typed else typed).strip()
            if pasted and typed and role == "user":
                # The person's own words and what they pasted are separate turns: a paste is never their decision.
                turns.append({"uuid": row.get("uuid") or "", "role": role, "text": typed[:MAX_TURN_CHARS]})
                body = scrub("\n".join(m.strip() for m in _PASTED.findall(raw)))
                turns.append({"uuid": (row.get("uuid") or "") + ":pasted", "role": role, "text": body[:MAX_TURN_CHARS], "pasted": True})
                continue
            if not text:
                continue
            turn = {"uuid": row.get("uuid") or "", "role": role, "text": text[:MAX_TURN_CHARS]}
            if pasted:
                turn["pasted"] = True
            turns.append(turn)
    return turns


def _project_dir(cwd: str) -> Path:
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(cwd))


def find_transcript(session: str | None, cwd: str) -> tuple[Path, str]:
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    recorded = {}
    if data:
        try:
            recorded = json.loads((Path(data) / "sessions.json").read_text())
        except (OSError, json.JSONDecodeError):
            recorded = {}
    if session:
        hit = (recorded.get("sessions") or {}).get(session)
        if hit and Path(hit).is_file():
            return Path(hit), session
        p = _project_dir(cwd) / f"{session}.jsonl"
        if p.is_file():
            return p, session
        raise SystemExit(f"No transcript found for session {session}")
    by_cwd = (recorded.get("by_cwd") or {}).get(os.path.realpath(cwd))
    if by_cwd and Path(by_cwd.get("transcript_path") or "").is_file():
        return Path(by_cwd["transcript_path"]), by_cwd.get("session_id") or Path(by_cwd["transcript_path"]).stem
    files = sorted(_project_dir(cwd).glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        raise SystemExit(f"No Claude Code transcript found for {cwd}")
    return files[0], files[0].stem


def load_cursor() -> dict:
    try:
        return json.loads(CURSOR_FILE.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def save_cursor(session: str, uuid: str) -> None:
    data = load_cursor()
    data[session] = uuid
    CURSOR_FILE.parent.mkdir(parents=True, exist_ok=True)
    CURSOR_FILE.write_text(json.dumps(data, indent=1))


def split_at_cursor(turns: list[dict], last: str | None) -> tuple[list[dict], list[dict]]:
    if last:
        idx = next((i for i, t in enumerate(turns) if t["uuid"] == last), None)
        if idx is not None:
            return turns[max(0, idx + 1 - CONTEXT_TURNS): idx + 1], turns[idx + 1:]
    return [], turns


def _fit(turns: list[dict]) -> list[dict]:
    """The newest turns that fit the size limit."""
    out, size = [], 0
    for t in reversed(turns):
        size += len(t["text"])
        if size > MAX_TOTAL_CHARS:
            break
        out.append(t)
    return list(reversed(out))


def git_branch(cwd: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--upload-url", help="From the MCP tool start_session_upload")
    ap.add_argument("--session")
    ap.add_argument("--cwd", default=os.getcwd())
    ap.add_argument("--branch")
    ap.add_argument("--dry-run", action="store_true", help="Print what would be sent; send nothing")
    args = ap.parse_args(argv)

    path, session = find_transcript(args.session, args.cwd)
    turns = read_turns(path)
    context, fresh = split_at_cursor(turns, load_cursor().get(session))
    # The /code-valid-sync request itself (and anything after it) is not part of what is synced.
    while fresh and fresh[-1]["role"] == "user" and "code-valid-sync" in fresh[-1]["text"]:
        fresh.pop()
    fresh = _fit(fresh)
    if not any(t["role"] == "user" and not t.get("pasted") for t in fresh):
        print(json.dumps({"status": "nothing_new", "message": "No new conversation since the last sync"}))
        return 0
    payload = {
        "format": FORMAT,
        "client": "claude-code",
        "session_id": session,
        "branch": args.branch or git_branch(args.cwd),
        "cursor": {"from": fresh[0]["uuid"], "to": fresh[-1]["uuid"]},
        "context_turns": context,
        "turns": fresh,
    }
    if args.dry_run or not args.upload_url:
        print(json.dumps(payload, indent=1))
        return 0
    req = urllib.request.Request(args.upload_url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            out = json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        print(json.dumps({"status": "error", "http_status": exc.code, "detail": detail}))
        return 1
    except (urllib.error.URLError, OSError) as exc:
        print(json.dumps({"status": "error", "detail": str(exc)}))
        return 1
    save_cursor(session, fresh[-1]["uuid"].split(":pasted")[0])
    print(json.dumps({"status": out.get("status"), "sync_id": out.get("sync_id"), "workspace_id": out.get("workspace_id"),
                      "turns_sent": len(fresh), "document": out.get("document")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
