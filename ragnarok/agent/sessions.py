"""
ragnarok/agent/sessions.py
──────────────────────────
Multi-session conversation & project workspace manager for Ragnarok.

Features:
  - Persistent SQLite-backed chat threads and project workspaces
  - Per-session AgentLoop hydration across restarts
  - Automatic Artifact extraction (HTML, SVG, Mermaid, Code, Generated Files)
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from ragnarok.agent.history import MessageHistory
from ragnarok.agent.loop import AgentLoop
from ragnarok.config import settings
from ragnarok.skills.registry import SkillRegistry

_SESSIONS_DB_NAME = "ragnarok_sessions.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sessions (
    id             TEXT PRIMARY KEY,
    title          TEXT NOT NULL DEFAULT 'New Session',
    workspace_path TEXT NOT NULL DEFAULT '',
    model_override TEXT NOT NULL DEFAULT '',
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS session_messages (
    id             TEXT PRIMARY KEY,
    session_id     TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role           TEXT NOT NULL,
    content        TEXT NOT NULL,
    tool_calls     TEXT NOT NULL DEFAULT '[]',
    artifacts      TEXT NOT NULL DEFAULT '[]',
    created_at     REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sm_session ON session_messages(session_id, created_at);
"""

_FENCED_BLOCK_RE = re.compile(r"```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```", re.MULTILINE)
_ARTIFACT_URL_RE = re.compile(r"(/api/artifacts/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)")


def extract_artifacts(text: str) -> list[dict[str, Any]]:
    """Extract renderable code/HTML/SVG/file artifacts from an assistant response."""
    artifacts: list[dict[str, Any]] = []
    if not text:
        return artifacts

    for idx, match in enumerate(_FENCED_BLOCK_RE.finditer(text), start=1):
        lang = (match.group(1) or "text").lower().strip()
        body = match.group(2).strip()
        if len(body) < 20:
            continue
        kind = "html" if lang in ("html", "svg") else ("mermaid" if lang == "mermaid" else "code")
        artifacts.append({
            "id": f"block-{idx}",
            "title": f"{lang.upper()} Artifact #{idx}",
            "kind": kind,
            "language": lang,
            "content": body,
        })

    for idx, url in enumerate(_ARTIFACT_URL_RE.findall(text), start=1):
        ext = Path(url).suffix.lower().lstrip(".")
        kind = "image" if ext in ("png", "jpg", "jpeg", "svg") else "file"
        artifacts.append({
            "id": f"file-{idx}",
            "title": Path(url).name,
            "kind": kind,
            "language": ext,
            "url": url,
        })
    return artifacts


class SessionManager:
    """Manages multiple persistent chat threads & workspace-scoped AgentLoops."""

    def __init__(
        self,
        *,
        registry: SkillRegistry,
        approval_cb: Callable[[str, dict], bool] | None = None,
        memory_fn: Callable[[str], str] | None = None,
        db_path: Path | None = None,
    ) -> None:
        self._registry = registry
        self._approval_cb = approval_cb
        self._memory_fn = memory_fn
        self._permission_manager = None
        self._db_path = db_path or (settings.db_dir / _SESSIONS_DB_NAME)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.executescript(_SCHEMA_SQL)
            self._conn.commit()

        self._agents: dict[str, AgentLoop] = {}
        self.ensure_default_session()

    def set_permission_manager(self, pm: Any) -> None:
        self._permission_manager = pm
        with self._lock:
            for ag in self._agents.values():
                ag._permissions = pm

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def ensure_default_session(self) -> dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM sessions ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
            if row:
                return dict(row)
        return self.create_session(title="Default Session")

    def create_session(
        self,
        title: str = "New Session",
        workspace_path: str = "",
        model_override: str = "",
    ) -> dict[str, Any]:
        sid = str(uuid.uuid4())
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sessions (id, title, workspace_path, model_override, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (sid, title.strip() or "New Session", workspace_path, model_override, now, now),
            )
            self._conn.commit()
        return self.get_session(sid)  # type: ignore[return-value]

    def list_sessions(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT s.*, (SELECT COUNT(*) FROM session_messages m WHERE m.session_id = s.id) AS message_count
                FROM sessions s
                ORDER BY s.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(row) if row else None

    def update_session(self, session_id: str, *, title: str | None = None, workspace_path: str | None = None) -> dict[str, Any] | None:
        updates: list[str] = []
        params: list[Any] = []
        if title is not None:
            updates.append("title = ?")
            params.append(title.strip() or "Untitled")
        if workspace_path is not None:
            updates.append("workspace_path = ?")
            params.append(workspace_path)
        if not updates:
            return self.get_session(session_id)
        updates.append("updated_at = ?")
        params.append(time.time())
        params.append(session_id)
        with self._lock:
            self._conn.execute(f"UPDATE sessions SET {', '.join(updates)} WHERE id = ?", params)
            self._conn.commit()
        return self.get_session(session_id)

    def delete_session(self, session_id: str) -> bool:
        with self._lock:
            self._agents.pop(session_id, None)
            cur = self._conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def get_messages(self, session_id: str, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM session_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["tool_calls"] = json.loads(d.pop("tool_calls", "[]"))
            d["artifacts"] = json.loads(d.pop("artifacts", "[]"))
            out.append(d)
        return out

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list[str] | None = None,
        artifacts: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        mid = str(uuid.uuid4())
        now = time.time()
        tc_list = tool_calls or []
        art_list = artifacts if artifacts is not None else (extract_artifacts(content) if role == "assistant" else [])
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO session_messages (id, session_id, role, content, tool_calls, artifacts, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mid, session_id, role, content, json.dumps(tc_list), json.dumps(art_list), now),
            )
            self._conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
            self._conn.commit()
        return {
            "id": mid,
            "session_id": session_id,
            "role": role,
            "content": content,
            "tool_calls": tc_list,
            "artifacts": art_list,
            "created_at": now,
        }

    def get_agent(self, session_id: str) -> AgentLoop:
        with self._lock:
            if session_id in self._agents:
                return self._agents[session_id]

            sess = self.get_session(session_id)
            if not sess:
                raise KeyError(f"Session '{session_id}' not found")

            agent = AgentLoop(
                registry=self._registry,
                approval_cb=self._approval_cb,
                memory_fn=self._memory_fn,
                permission_manager=self._permission_manager,
            )
            agent.model_override = sess.get("model_override") or None
            agent.workspace_path = sess.get("workspace_path") or None
            prior = self.get_messages(session_id, limit=settings.history_turns * 2)
            if prior:
                snapshot = [{"role": m["role"], "content": m["content"]} for m in prior if m["role"] in ("user", "assistant")]
                agent._history = MessageHistory.from_snapshot(snapshot)
            self._agents[session_id] = agent
            return agent
