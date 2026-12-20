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
from typing import Any

import httpx

logger = logging.getLogger(__name__)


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
        """Create starter tables for Ragnarok cloud persistence if they do not exist."""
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
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(ddl)
            conn.commit()
        return True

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
    ) -> None:
        self.api_key = (api_key or _env("PINECONE_API_KEY")).strip()
        raw_host = (index_host or _env("PINECONE_INDEX_HOST")).strip().rstrip("/")
        if raw_host and not raw_host.startswith("http"):
            raw_host = f"https://{raw_host}"
        self.index_host = raw_host
        self.index_name = _env("PINECONE_INDEX_NAME")
        self.namespace = (namespace if namespace is not None else _env("PINECONE_NAMESPACE")) or ""

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.index_host)

    def _headers(self) -> dict[str, str]:
        return {
            "Api-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _require_ready(self) -> None:
        if not self.configured:
            raise RuntimeError(
                "Pinecone is not configured. Set PINECONE_API_KEY and PINECONE_INDEX_HOST in .env."
            )

    def stats(self) -> dict[str, Any]:
        self._require_ready()
        with httpx.Client(timeout=10.0) as client:
            r = client.post(f"{self.index_host}/describe_index_stats", headers=self._headers(), json={})
            r.raise_for_status()
            return r.json()

    def ping(self) -> dict[str, Any]:
        if not self.configured:
            return {
                "configured": False,
                "ok": False,
                "error": "PINECONE_API_KEY and/or PINECONE_INDEX_HOST not set",
            }
        try:
            st = self.stats()
            return {
                "configured": True,
                "ok": True,
                "dimension": st.get("dimension"),
                "total_vector_count": st.get("totalVectorCount", 0),
                "index_name": self.index_name or None,
            }
        except Exception as exc:
            logger.warning("Pinecone ping failed: %s", exc)
            return {"configured": True, "ok": False, "error": str(exc)[:200]}

    def upsert(self, vectors: list[dict[str, Any]], namespace: str | None = None) -> dict[str, Any]:
        self._require_ready()
        ns = self.namespace if namespace is None else namespace
        payload: dict[str, Any] = {"vectors": vectors}
        if ns:
            payload["namespace"] = ns
        with httpx.Client(timeout=15.0) as client:
            r = client.post(f"{self.index_host}/vectors/upsert", headers=self._headers(), json=payload)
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
        self._require_ready()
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
        with httpx.Client(timeout=15.0) as client:
            r = client.post(f"{self.index_host}/query", headers=self._headers(), json=payload)
            r.raise_for_status()
            data = r.json()
        return list(data.get("matches") or [])

    def delete(self, ids: list[str], namespace: str | None = None) -> dict[str, Any]:
        self._require_ready()
        ns = self.namespace if namespace is None else namespace
        payload: dict[str, Any] = {"ids": ids}
        if ns:
            payload["namespace"] = ns
        with httpx.Client(timeout=10.0) as client:
            r = client.post(f"{self.index_host}/vectors/delete", headers=self._headers(), json=payload)
            r.raise_for_status()
            return r.json()


class RedisCache:
    """Redis cache connector (works with local Redis, Redis Cloud, or Upstash rediss://)."""

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = (redis_url or _env("REDIS_URL", "UPSTASH_REDIS_URL")).strip()

    @property
    def configured(self) -> bool:
        return bool(self.redis_url)

    def _client(self):
        if not self.configured:
            raise RuntimeError("Redis is not configured. Set REDIS_URL in .env.")
        import redis  # local import so optional dep never breaks offline mode
        return redis.from_url(self.redis_url, decode_responses=True, socket_connect_timeout=5, socket_timeout=5)

    def ping(self) -> dict[str, Any]:
        if not self.configured:
            return {"configured": False, "ok": False, "error": "REDIS_URL not set"}
        try:
            client = self._client()
            pong = bool(client.ping())
            return {"configured": True, "ok": pong}
        except Exception as exc:
            logger.warning("Redis ping failed: %s", exc)
            return {"configured": True, "ok": False, "error": str(exc)[:200]}

    def get(self, key: str) -> Any:
        raw = self._client().get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return raw

    def set(self, key: str, value: Any, ttl_sec: int | None = 3600) -> bool:
        payload = value if isinstance(value, str) else json.dumps(value)
        client = self._client()
        if ttl_sec:
            return bool(client.setex(key, int(ttl_sec), payload))
        return bool(client.set(key, payload))

    def delete(self, key: str) -> int:
        return int(self._client().delete(key))


def get_neon_store() -> NeonStore:
    return NeonStore()


def get_pinecone_store() -> PineconeStore:
    return PineconeStore()


def get_redis_cache() -> RedisCache:
    return RedisCache()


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
        "redis": {"configured": redis_cache.configured, "ok": None},
    }
