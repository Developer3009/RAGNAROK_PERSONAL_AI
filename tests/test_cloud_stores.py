"""Unit tests for optional Neon, Pinecone, and Redis connectors."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from ragnarok.storage import NeonStore, PineconeStore, RedisCache, get_storage_status


def test_storage_status_unconfigured(monkeypatch):
    for k in (
        "DATABASE_URL", "NEON_DATABASE_URL",
        "PINECONE_API_KEY", "PINECONE_INDEX_HOST", "PINECONE_INDEX_NAME",
        "REDIS_URL", "UPSTASH_REDIS_URL",
    ):
        monkeypatch.delenv(k, raising=False)
    st = get_storage_status(verify=False)
    assert st["neon"]["configured"] is False
    assert st["pinecone"]["configured"] is False
    assert st["redis"]["configured"] is True
    assert st["redis"]["mode"] == "local_file"


def test_pinecone_upsert_and_query():
    store = PineconeStore(api_key="pc-test", index_host="my-idx.svc.pinecone.io", namespace="ns1")
    assert store.configured is True
    assert store.index_host == "https://my-idx.svc.pinecone.io"

    upsert_resp = MagicMock()
    upsert_resp.raise_for_status.return_value = None
    upsert_resp.json.return_value = {"upsertedCount": 1}

    query_resp = MagicMock()
    query_resp.raise_for_status.return_value = None
    query_resp.json.return_value = {"matches": [{"id": "m1", "score": 0.99, "metadata": {"text": "hi"}}]}

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.side_effect = [upsert_resp, query_resp]

    with patch("ragnarok.storage.cloud_stores.httpx.Client", return_value=mock_client):
        up = store.upsert([{"id": "m1", "values": [0.1, 0.2], "metadata": {"text": "hi"}}])
        matches = store.query([0.1, 0.2], top_k=3)

    assert up["upsertedCount"] == 1
    assert matches[0]["id"] == "m1"


def test_redis_cache_roundtrip():
    fake_client = MagicMock()
    fake_client.ping.return_value = True
    fake_client.setex.return_value = True
    fake_client.get.return_value = '{"ok": true}'

    cache = RedisCache(redis_url="redis://localhost:6379/0")
    with patch.object(cache, "_client", return_value=fake_client):
        assert cache.ping()["ok"] is True
        assert cache.set("k1", {"ok": True}, ttl_sec=60) is True
        assert cache.get("k1") == {"ok": True}


def test_neon_store_ping_mocked():
    fake_cur = MagicMock()
    fake_cur.fetchone.return_value = ("PostgreSQL 16.4 (Neon)",)
    fake_cur.__enter__.return_value = fake_cur

    fake_conn = MagicMock()
    fake_conn.cursor.return_value = fake_cur
    fake_conn.__enter__.return_value = fake_conn

    store = NeonStore(database_url="postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    with patch.object(store, "_connect", return_value=fake_conn):
        res = store.ping()
    assert res["ok"] is True
    assert "PostgreSQL 16.4" in res["version"]


def test_local_file_redis_persists_across_restart(tmp_path):
    snap = tmp_path / "local_redis.json"
    c1 = RedisCache(redis_url="", local_path=snap)
    assert c1.mode == "local_file"
    assert c1.set("session:abc", {"user": "divyesh"}, ttl_sec=3600) is True
    assert snap.exists()

    # Simulate app restart: brand new instance loads snapshot into memory
    c2 = RedisCache(redis_url="", local_path=snap)
    assert c2.get("session:abc") == {"user": "divyesh"}
    assert c2.ping()["keys"] == 1
    assert c2.delete("session:abc") == 1
    assert c2.get("session:abc") is None
