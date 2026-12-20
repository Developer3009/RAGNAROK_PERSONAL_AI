"""
ragnarok/traces/store.py
────────────────────────
Persistent thread-safe SQLite WAL + FTS5 execution trace store with analytics
and KV-cache-aware cloud cost-equivalent savings estimation (OpenUltron parity).
"""

from __future__ import annotations

import json
import sqlite3
import statistics
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from ragnarok.config import settings
from ragnarok.safety.secret_masker import SecretMasker

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS traces (
    id                      TEXT PRIMARY KEY,
    timestamp               REAL NOT NULL,
    query                   TEXT NOT NULL,
    answer                  TEXT NOT NULL DEFAULT '',
    model                   TEXT NOT NULL DEFAULT '',
    route                   TEXT NOT NULL DEFAULT 'agent',
    steps                   INTEGER NOT NULL DEFAULT 0,
    tools_json              TEXT NOT NULL DEFAULT '[]',
    latency_ms              REAL NOT NULL DEFAULT 0.0,
    ttft_ms                 REAL NOT NULL DEFAULT 0.0,
    prompt_tokens           INTEGER NOT NULL DEFAULT 0,
    prompt_tokens_evaluated INTEGER NOT NULL DEFAULT 0,
    completion_tokens       INTEGER NOT NULL DEFAULT 0,
    stopped_early           INTEGER NOT NULL DEFAULT 0,
    ok                      INTEGER NOT NULL DEFAULT 1,
    error                   TEXT NOT NULL DEFAULT '',
    saved_usd               REAL NOT NULL DEFAULT 0.0
);

CREATE INDEX IF NOT EXISTS idx_traces_ts ON traces(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_traces_model ON traces(model);

CREATE VIRTUAL TABLE IF NOT EXISTS traces_fts USING fts5(
    id UNINDEXED, query, answer, tools_json, content='traces', content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS traces_ai AFTER INSERT ON traces BEGIN
    INSERT INTO traces_fts(rowid, id, query, answer, tools_json)
    VALUES (new.rowid, new.id, new.query, new.answer, new.tools_json);
END;

CREATE TRIGGER IF NOT EXISTS traces_ad AFTER DELETE ON traces BEGIN
    INSERT INTO traces_fts(traces_fts, rowid, id, query, answer, tools_json)
    VALUES('delete', old.rowid, old.id, old.query, old.answer, old.tools_json);
END;

CREATE TRIGGER IF NOT EXISTS traces_au AFTER UPDATE ON traces BEGIN
    INSERT INTO traces_fts(traces_fts, rowid, id, query, answer, tools_json)
    VALUES('delete', old.rowid, old.id, old.query, old.answer, old.tools_json);
    INSERT INTO traces_fts(rowid, id, query, answer, tools_json)
    VALUES (new.rowid, new.id, new.query, new.answer, new.tools_json);
END;
"""


def estimate_cloud_cost_usd(
    prompt_tokens: int,
    completion_tokens: int,
    *,
    prompt_tokens_evaluated: int | None = None,
    input_per_1m: float = 2.50,
    output_per_1m: float = 10.00,
    cached_input_per_1m: float = 1.25,
) -> float:
    """KV-cache-aware reference cloud API cost equivalent for local runs."""
    eval_tok = prompt_tokens if prompt_tokens_evaluated is None else min(prompt_tokens, max(0, prompt_tokens_evaluated))
    cached_tok = max(0, prompt_tokens - eval_tok)
    cost = (
        (eval_tok / 1_000_000.0) * input_per_1m
        + (cached_tok / 1_000_000.0) * cached_input_per_1m
        + (max(0, completion_tokens) / 1_000_000.0) * output_per_1m
    )
    return round(cost, 6)


class TraceStore:
    """Thread-safe persistent execution trace store with FTS5 search & stats."""

    def __init__(self, db_path: Path | None = None, max_rows: int = 2000) -> None:
        self._db_path = db_path or (settings.db_dir / "ragnarok_traces.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._max_rows = max_rows
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.executescript(_SCHEMA_SQL)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def record(self, entry: dict[str, Any]) -> dict[str, Any]:
        tid = str(entry.get("id") or uuid.uuid4().hex[:12])
        ts = float(entry.get("timestamp") or time.time())
        query = SecretMasker.mask_text(str(entry.get("query") or ""))[:1000]
        answer = SecretMasker.mask_text(str(entry.get("answer") or ""))[:4000]
        tools = list(entry.get("tools") or [])
        prompt_tok = int(entry.get("prompt_tokens") or max(1, len(query) // 4))
        eval_tok = int(entry.get("prompt_tokens_evaluated") or prompt_tok)
        comp_tok = int(entry.get("completion_tokens") or max(0, len(answer) // 4))
        saved_usd = float(
            entry.get("saved_usd")
            if entry.get("saved_usd") is not None
            else estimate_cloud_cost_usd(prompt_tok, comp_tok, prompt_tokens_evaluated=eval_tok)
        )
        row = {
            "id": tid,
            "timestamp": ts,
            "query": query,
            "answer": answer,
            "model": str(entry.get("model") or ""),
            "route": str(entry.get("route") or "agent"),
            "steps": int(entry.get("steps") or 0),
            "tools": tools,
            "latency_ms": round(float(entry.get("latency_ms") or 0.0), 1),
            "ttft_ms": round(float(entry.get("ttft_ms") or 0.0), 1),
            "prompt_tokens": prompt_tok,
            "prompt_tokens_evaluated": eval_tok,
            "completion_tokens": comp_tok,
            "stopped_early": bool(entry.get("stopped_early", False)),
            "ok": bool(entry.get("ok", True)),
            "error": SecretMasker.mask_text(str(entry.get("error") or ""))[:500],
            "saved_usd": saved_usd,
        }
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO traces (
                    id, timestamp, query, answer, model, route, steps, tools_json,
                    latency_ms, ttft_ms, prompt_tokens, prompt_tokens_evaluated,
                    completion_tokens, stopped_early, ok, error, saved_usd
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    row["id"], row["timestamp"], row["query"], row["answer"],
                    row["model"], row["route"], row["steps"], json.dumps(tools),
                    row["latency_ms"], row["ttft_ms"], row["prompt_tokens"],
                    row["prompt_tokens_evaluated"], row["completion_tokens"],
                    int(row["stopped_early"]), int(row["ok"]), row["error"], row["saved_usd"],
                ),
            )
            # Bound table size
            self._conn.execute(
                "DELETE FROM traces WHERE rowid <= (SELECT COALESCE(MAX(rowid), 0) - ? FROM traces)",
                (self._max_rows,),
            )
            self._conn.commit()
        return row

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        lim = max(1, min(limit, 500))
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM traces ORDER BY timestamp DESC LIMIT ?", (lim,)
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def search(self, query: str, limit: int = 25) -> list[dict[str, Any]]:
        q = (query or "").strip()
        if not q:
            return self.list(limit=limit)
        safe = " OR ".join(f'"{tok}"' for tok in q.replace('"', "").split() if tok)
        if not safe:
            return self.list(limit=limit)
        with self._lock:
            try:
                rows = self._conn.execute(
                    """
                    SELECT t.* FROM traces_fts f
                    JOIN traces t ON t.id = f.id
                    WHERE traces_fts MATCH ?
                    ORDER BY t.timestamp DESC LIMIT ?
                    """,
                    (safe, max(1, min(limit, 200))),
                ).fetchall()
            except sqlite3.OperationalError:
                like = f"%{q}%"
                rows = self._conn.execute(
                    "SELECT * FROM traces WHERE query LIKE ? OR answer LIKE ? ORDER BY timestamp DESC LIMIT ?",
                    (like, like, max(1, min(limit, 200))),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def analyze(self) -> dict[str, Any]:
        """Compute summary latency, route, tool frequency, and savings analytics."""
        rows = self.list(limit=500)
        if not rows:
            return {
                "total_traces": 0,
                "success_rate": 1.0,
                "latency_ms": {"median": 0.0, "min": 0.0, "max": 0.0, "stdev": 0.0},
                "routes": {},
                "tools": {},
                "total_saved_usd": 0.0,
                "total_prompt_tokens": 0,
                "total_completion_tokens": 0,
            }

        lats = [float(r["latency_ms"]) for r in rows]
        routes: dict[str, int] = {}
        tools: dict[str, int] = {}
        ok_count = 0
        saved = 0.0
        p_tok = 0
        c_tok = 0
        for r in rows:
            routes[r["route"]] = routes.get(r["route"], 0) + 1
            for t in r["tools"]:
                tools[t] = tools.get(t, 0) + 1
            if r["ok"]:
                ok_count += 1
            saved += float(r["saved_usd"])
            p_tok += int(r["prompt_tokens"])
            c_tok += int(r["completion_tokens"])

        return {
            "total_traces": len(rows),
            "success_rate": round(ok_count / len(rows), 4),
            "latency_ms": {
                "median": round(statistics.median(lats), 1),
                "min": round(min(lats), 1),
                "max": round(max(lats), 1),
                "stdev": round(statistics.stdev(lats), 1) if len(lats) > 1 else 0.0,
            },
            "routes": dict(sorted(routes.items(), key=lambda kv: -kv[1])),
            "tools": dict(sorted(tools.items(), key=lambda kv: -kv[1])),
            "total_saved_usd": round(saved, 4),
            "total_prompt_tokens": p_tok,
            "total_completion_tokens": c_tok,
        }

    @staticmethod
    def _row_to_dict(r: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": r["id"],
            "timestamp": r["timestamp"],
            "query": r["query"],
            "answer": r["answer"],
            "model": r["model"],
            "route": r["route"],
            "steps": r["steps"],
            "tools": json.loads(r["tools_json"] or "[]"),
            "latency_ms": r["latency_ms"],
            "ttft_ms": r["ttft_ms"],
            "prompt_tokens": r["prompt_tokens"],
            "prompt_tokens_evaluated": r["prompt_tokens_evaluated"],
            "completion_tokens": r["completion_tokens"],
            "stopped_early": bool(r["stopped_early"]),
            "ok": bool(r["ok"]),
            "error": r["error"],
            "saved_usd": r["saved_usd"],
        }
