"""
ragnarok/storage/cloud_stores.py
────────────────────────────────
Optional external storage connectors (all gracefully disabled when unset):
  - Neon (serverless Postgres):   DATABASE_URL or NEON_DATABASE_URL
  - Pinecone (vector database):   PINECONE_API_KEY + PINECONE_INDEX_HOST (optional PINECONE_NAMESPACE)
  - Redis (cache / state store):  REDIS_URL or UPSTASH_REDIS_URL
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_LOCAL_REDIS_PATH = Path("db") / "local_redis.json"


def _env(*names: str) -> str:
    for name in names:
        val = (os.environ.get(name) or "").strip()
        if val:
            return val
    return ""


class NeonStore:
    """Neon serverless PostgreSQL connector powered by psycopg v3."""

    def __init__(self, database_url: str | None = None) -> None:
        self.database_url = (database_url or _env("NEON_DATABASE_URL", "DATABASE_URL")).strip()

    @property
    def configured(self) -> bool:
        return bool(self.database_url)

    def _connect(self):
        if not self.configured:
            raise RuntimeError("Neon is not configured. Set NEON_DATABASE_URL or DATABASE_URL in .env.")
        import psycopg  # local import so optional dep never breaks offline mode
        return psycopg.connect(self.database_url, connect_timeout=10)

    def ping(self) -> dict[str, Any]:
        if not self.configured:
            return {"configured": False, "ok": False, "error": "NEON_DATABASE_URL / DATABASE_URL not set"}
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version()")
                    row = cur.fetchone()
            return {"configured": True, "ok": True, "version": str(row[0])[:80] if row else ""}
        except Exception as exc:
            logger.warning("Neon ping failed: %s", exc)
            return {"configured": True, "ok": False, "error": str(exc)[:200]}

    def init_schema(self) -> bool:
        """Create Ragnarok cloud persistence tables if they do not exist."""
        ddl = """
        CREATE TABLE IF NOT EXISTS ragnarok_kv (
            key TEXT PRIMARY KEY,
            value JSONB NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS ragnarok_memories (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL DEFAULT 'semantic',
            text TEXT NOT NULL,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS calendar_events (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            location TEXT NOT NULL DEFAULT '',
            color TEXT NOT NULL DEFAULT '#00dbe9',
            source TEXT NOT NULL DEFAULT 'manual',
            created_at DOUBLE PRECISION NOT NULL,
            updated_at DOUBLE PRECISION NOT NULL
        );
        CREATE TABLE IF NOT EXISTS todo_tasks (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'pending',
            scheduled_time TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            completed_at DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            tags JSONB NOT NULL DEFAULT '[]'::jsonb,
            source TEXT NOT NULL DEFAULT 'manual',
            created_at DOUBLE PRECISION NOT NULL,
            updated_at DOUBLE PRECISION NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            remind_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            notes TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'agent',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS timers (
            id TEXT PRIMARY KEY,
            label TEXT NOT NULL DEFAULT '',
            duration_seconds INTEGER NOT NULL,
            ends_at TIMESTAMPTZ,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS command_history (
            id TEXT PRIMARY KEY,
            command_text TEXT NOT NULL,
            intent TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'agent',
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(ddl)
            conn.commit()
        return True

    def upsert_calendar_event(self, ev: dict[str, Any]) -> None:
        self.execute(
            """
            INSERT INTO calendar_events
                (id, title, description, start_time, end_time, location, color, source, created_at, updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                start_time = EXCLUDED.start_time,
                end_time = EXCLUDED.end_time,
                location = EXCLUDED.location,
                color = EXCLUDED.color,
                source = EXCLUDED.source,
                updated_at = EXCLUDED.updated_at
            """,
            (
                ev["id"], ev["title"], ev.get("description", ""),
                ev["start_time"], ev["end_time"], ev.get("location", ""),
                ev.get("color", "#00dbe9"), ev.get("source", "manual"),
                float(ev.get("created_at", time.time())),
                float(ev.get("updated_at", time.time())),
            ),
        )

    def delete_calendar_event(self, event_id: str) -> None:
        self.execute("DELETE FROM calendar_events WHERE id = %s", (event_id,))

    def upsert_todo_task(self, task: dict[str, Any]) -> None:
        tags = task.get("tags") or []
        if isinstance(tags, str):
            try:
                tags = json.loads(tags)
            except Exception:
                tags = [tags]
        self.execute(
            """
            INSERT INTO todo_tasks
                (id, title, due_date, priority, status, scheduled_time, description,
                 completed_at, tags, source, created_at, updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                due_date = EXCLUDED.due_date,
                priority = EXCLUDED.priority,
                status = EXCLUDED.status,
                scheduled_time = EXCLUDED.scheduled_time,
                description = EXCLUDED.description,
                completed_at = EXCLUDED.completed_at,
                tags = EXCLUDED.tags,
                source = EXCLUDED.source,
                updated_at = EXCLUDED.updated_at
            """,
            (
                task["id"], task["title"], task["due_date"],
                task.get("priority", "medium"), task.get("status", "pending"),
                task.get("scheduled_time", ""), task.get("description", ""),
                float(task.get("completed_at", 0.0)),
                json.dumps(tags), task.get("source", "manual"),
                float(task.get("created_at", time.time())),
                float(task.get("updated_at", time.time())),
            ),
        )

    def delete_todo_task(self, task_id: str) -> None:
        self.execute("DELETE FROM todo_tasks WHERE id = %s", (task_id,))

    def upsert_reminder(
        self,
        reminder_id: str,
        title: str,
        remind_at: str,
        status: str = "pending",
        notes: str = "",
        source: str = "agent",
    ) -> None:
        self.execute(
            """
            INSERT INTO reminders (id, title, remind_at, status, notes, source)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                remind_at = EXCLUDED.remind_at,
                status = EXCLUDED.status,
                notes = EXCLUDED.notes,
                source = EXCLUDED.source,
                updated_at = NOW()
            """,
            (reminder_id, title, remind_at, status, notes, source),
        )

    def upsert_timer(
        self,
        timer_id: str,
        duration_seconds: int,
        label: str = "",
        ends_at: str | None = None,
        status: str = "active",
    ) -> None:
        self.execute(
            """
            INSERT INTO timers (id, label, duration_seconds, ends_at, status)
            VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO UPDATE SET
                label = EXCLUDED.label,
                duration_seconds = EXCLUDED.duration_seconds,
                ends_at = EXCLUDED.ends_at,
                status = EXCLUDED.status,
                updated_at = NOW()
            """,
            (timer_id, label, int(duration_seconds), ends_at, status),
        )

    def log_command(
        self,
        command_id: str,
        command_text: str,
        intent: str = "",
        source: str = "agent",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.execute(
            """
            INSERT INTO command_history (id, command_text, intent, source, metadata)
            VALUES (%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT (id) DO NOTHING
            """,
            (command_id, command_text, intent, source, json.dumps(metadata or {})),
        )

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()

    def query(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                cols = [d.name for d in cur.description] if cur.description else []
                return [dict(zip(cols, row)) for row in cur.fetchall()]


class PineconeStore:
    """Pinecone serverless vector DB client over REST (via httpx)."""

    def __init__(
        self,
        api_key: str | None = None,
        index_host: str | None = None,
        namespace: str | None = None,
        index_name: str | None = None,
    ) -> None:
        self.api_key = (api_key or _env("PINECONE_API_KEY")).strip()
        raw_host = (index_host or _env("PINECONE_INDEX_HOST")).strip().rstrip("/")
        if raw_host and not raw_host.startswith("http"):
            raw_host = f"https://{raw_host}"
        self.index_host = raw_host
        self.index_name = (index_name if index_name is not None else _env("PINECONE_INDEX_NAME")).strip()
        self.namespace = (namespace if namespace is not None else _env("PINECONE_NAMESPACE")) or ""
        self._http_lock = threading.Lock()
        self._http_client: httpx.Client | None = None

    def _get_http(self) -> httpx.Client:
        with self._http_lock:
            if self._http_client is None or self._http_client.is_closed:
                self._http_client = httpx.Client(
                    timeout=15.0,
                    limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
                )
            return self._http_client

    @property
    def configured(self) -> bool:
        return bool(self.api_key and (self.index_host or self.index_name))

    def _resolve_host(self) -> str:
        if self.index_host:
            return self.index_host
        if not self.api_key or not self.index_name:
            return ""
        url = f"https://api.pinecone.io/indexes/{self.index_name}"
        with httpx.Client(timeout=10.0) as client:
            r = client.get(url, headers={"Api-Key": self.api_key, "Accept": "application/json"})
            r.raise_for_status()
            data = r.json()
        host = (data.get("host") or "").strip().rstrip("/")
        if host:
            if not host.startswith("http"):
                host = f"https://{host}"
            self.index_host = host
        return self.index_host

    def _headers(self) -> dict[str, str]:
        return {
            "Api-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _require_ready(self) -> str:
        if not self.configured:
            raise RuntimeError(
                "Pinecone is not configured. Set PINECONE_API_KEY and PINECONE_INDEX_HOST (or PINECONE_INDEX_NAME) in .env."
            )
        host = self._resolve_host()
        if not host:
            raise RuntimeError(f"Could not resolve Pinecone host for index '{self.index_name}'.")
        return host

    def stats(self) -> dict[str, Any]:
        host = self._require_ready()
        r = self._get_http().post(f"{host}/describe_index_stats", headers=self._headers(), json={}, timeout=10.0)
        r.raise_for_status()
        return r.json()

    def ping(self) -> dict[str, Any]:
        if not self.configured:
            return {
                "configured": False,
                "ok": False,
                "error": "PINECONE_API_KEY and PINECONE_INDEX_HOST/PINECONE_INDEX_NAME not set",
            }
        try:
            st = self.stats()
            return {
                "configured": True,
                "ok": True,
                "dimension": st.get("dimension"),
                "total_vector_count": st.get("totalVectorCount", 0),
                "index_name": self.index_name or None,
                "host": self.index_host or None,
            }
        except Exception as exc:
            logger.warning("Pinecone ping failed: %s", exc)
            return {"configured": True, "ok": False, "error": str(exc)[:200]}

    def upsert(self, vectors: list[dict[str, Any]], namespace: str | None = None) -> dict[str, Any]:
        host = self._require_ready()
        ns = self.namespace if namespace is None else namespace
        payload: dict[str, Any] = {"vectors": vectors}
        if ns:
            payload["namespace"] = ns
        r = self._get_http().post(f"{host}/vectors/upsert", headers=self._headers(), json=payload, timeout=15.0)
        r.raise_for_status()
        return r.json()

    def query(
        self,
        vector: list[float],
        top_k: int = 5,
        namespace: str | None = None,
        filter_meta: dict[str, Any] | None = None,
        include_metadata: bool = True,
    ) -> list[dict[str, Any]]:
        host = self._require_ready()
        ns = self.namespace if namespace is None else namespace
        payload: dict[str, Any] = {
            "vector": vector,
            "topK": max(1, min(int(top_k), 100)),
            "includeMetadata": include_metadata,
        }
        if ns:
            payload["namespace"] = ns
        if filter_meta:
            payload["filter"] = filter_meta
        r = self._get_http().post(f"{host}/query", headers=self._headers(), json=payload, timeout=15.0)
        r.raise_for_status()
        data = r.json()
        return list(data.get("matches") or [])

    def delete(self, ids: list[str], namespace: str | None = None) -> dict[str, Any]:
        host = self._require_ready()
        ns = self.namespace if namespace is None else namespace
        payload: dict[str, Any] = {"ids": ids}
        if ns:
            payload["namespace"] = ns
        r = self._get_http().post(f"{host}/vectors/delete", headers=self._headers(), json=payload, timeout=10.0)
        r.raise_for_status()
        return r.json()


class RedisCache:
    """
    Redis cache connector with automatic zero-cost local file persistence.
      - If REDIS_URL / UPSTASH_REDIS_URL is set -> uses remote/local Redis server.
      - Otherwise -> keeps entries in memory and atomically persists to `db/local_redis.json`
        (loaded automatically into memory on startup).
    """

    def __init__(self, redis_url: str | None = None, local_path: str | Path | None = None) -> None:
        self.redis_url = (redis_url if redis_url is not None else _env("REDIS_URL", "UPSTASH_REDIS_URL")).strip()
        raw_path = local_path or _env("RAGNAROK_LOCAL_REDIS_PATH") or _DEFAULT_LOCAL_REDIS_PATH
        self.local_path = Path(raw_path)
        self._lock = threading.RLock()
        self._store: dict[str, dict[str, Any]] = {}
        if not self.redis_url:
            self.load()

    @property
    def mode(self) -> str:
        return "remote" if self.redis_url else "local_file"

    @property
    def configured(self) -> bool:
        return True

    def _client(self):
        if not self.redis_url:
            raise RuntimeError("No REDIS_URL set; using local_file cache.")
        import redis  # local import so optional dep never breaks offline mode
        return redis.from_url(self.redis_url, decode_responses=True, socket_connect_timeout=5, socket_timeout=5)

    def _prune_expired_locked(self) -> bool:
        now = time.time()
        expired = [k for k, entry in self._store.items() if entry.get("exp") is not None and entry["exp"] <= now]
        for k in expired:
            self._store.pop(k, None)
        return bool(expired)

    def load(self) -> int:
        """Load persisted cache snapshot from disk into memory."""
        with self._lock:
            self._store = {}
            if not self.local_path.exists():
                return 0
            try:
                raw = json.loads(self.local_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._store = {str(k): v for k, v in raw.items() if isinstance(v, dict)}
                if self._prune_expired_locked():
                    self.save()
                return len(self._store)
            except Exception as exc:
                logger.warning("Local Redis snapshot load failed (%s); starting empty", exc)
                self._store = {}
                return 0

    def save(self) -> None:
        """Atomically persist the in-memory cache snapshot to disk."""
        with self._lock:
            self._prune_expired_locked()
            self.local_path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=".redis_", suffix=".tmp", dir=str(self.local_path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(self._store, fh, ensure_ascii=False)
                os.replace(tmp_name, self.local_path)
            except Exception:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise

    def ping(self) -> dict[str, Any]:
        if self.redis_url:
            try:
                client = self._client()
                pong = bool(client.ping())
                return {"configured": True, "ok": pong, "mode": "remote"}
            except Exception as exc:
                logger.warning("Redis ping failed: %s", exc)
                return {"configured": True, "ok": False, "mode": "remote", "error": str(exc)[:200]}
        with self._lock:
            self._prune_expired_locked()
            return {
                "configured": True,
                "ok": True,
                "mode": "local_file",
                "path": str(self.local_path),
                "keys": len(self._store),
            }

    def get(self, key: str) -> Any:
        if self.redis_url:
            raw = self._client().get(key)
            if raw is None:
                return None
            try:
                return json.loads(raw)
            except Exception:
                return raw
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if entry.get("exp") is not None and entry["exp"] <= time.time():
                self._store.pop(key, None)
                self.save()
                return None
            return entry.get("val")

    def set(self, key: str, value: Any, ttl_sec: int | None = 3600) -> bool:
        if self.redis_url:
            payload = value if isinstance(value, str) else json.dumps(value)
            client = self._client()
            if ttl_sec:
                return bool(client.setex(key, int(ttl_sec), payload))
            return bool(client.set(key, payload))
        with self._lock:
            exp = (time.time() + int(ttl_sec)) if ttl_sec else None
            self._store[key] = {"val": value, "exp": exp}
            self.save()
            return True

    def delete(self, key: str) -> int:
        if self.redis_url:
            return int(self._client().delete(key))
        with self._lock:
            existed = 1 if self._store.pop(key, None) is not None else 0
            if existed:
                self.save()
            return existed


_local_redis_singleton: RedisCache | None = None


def get_neon_store() -> NeonStore:
    return NeonStore()


def get_pinecone_store() -> PineconeStore:
    return PineconeStore()


def get_redis_cache() -> RedisCache:
    global _local_redis_singleton
    if _env("REDIS_URL", "UPSTASH_REDIS_URL"):
        return RedisCache()
    if _local_redis_singleton is None or _local_redis_singleton.mode != "local_file":
        _local_redis_singleton = RedisCache(redis_url="")
    return _local_redis_singleton


def get_storage_status(verify: bool = False) -> dict[str, Any]:
    neon = get_neon_store()
    pinecone = get_pinecone_store()
    redis_cache = get_redis_cache()

    if verify:
        return {
            "neon": neon.ping(),
            "pinecone": pinecone.ping(),
            "redis": redis_cache.ping(),
        }

    return {
        "neon": {"configured": neon.configured, "ok": None},
        "pinecone": {
            "configured": pinecone.configured,
            "index_name": pinecone.index_name or None,
            "namespace": pinecone.namespace or None,
            "ok": None,
        },
        "redis": {
            "configured": redis_cache.configured,
            "mode": redis_cache.mode,
            "path": str(redis_cache.local_path) if redis_cache.mode == "local_file" else None,
            "ok": None,
        },
    }
