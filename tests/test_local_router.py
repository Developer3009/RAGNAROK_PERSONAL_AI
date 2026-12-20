"""Unit tests for the optional local Ollama intent router in ragnarok.llm."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from ragnarok import llm


def test_local_router_returns_none_when_ollama_down():
    llm._LOCAL_ROUTER_CACHE["checked_at"] = 0.0
    llm._LOCAL_ROUTER_CACHE["available"] = False
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.side_effect = OSError("connection refused")

    with patch("ragnarok.llm.httpx.Client", return_value=mock_client):
        assert llm.is_local_router_available(force_check=True) is False
        assert llm.route_intent_local("what is the weather") is None


def test_local_router_classifies_when_ollama_ready(monkeypatch):
    monkeypatch.setenv("RAGNAROK_LOCAL_ROUTER_MODEL", "qwen2.5:1.5b")
    llm._LOCAL_ROUTER_CACHE["checked_at"] = 0.0
    llm._LOCAL_ROUTER_CACHE["available"] = False

    tags_resp = MagicMock(status_code=200)
    tags_resp.json.return_value = {"models": [{"name": "qwen2.5:1.5b"}]}

    gen_resp = MagicMock(status_code=200)
    gen_resp.raise_for_status.return_value = None
    gen_resp.json.return_value = {"response": "stocks\n"}

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = tags_resp
    mock_client.post.return_value = gen_resp

    with patch("ragnarok.llm.httpx.Client", return_value=mock_client):
        assert llm.is_local_router_available(force_check=True) is True
        assert llm.route_intent_local("check AAPL stock price") == "stocks"


def test_local_router_rejects_unknown_label():
    llm._LOCAL_ROUTER_CACHE["checked_at"] = 0.0
    llm._LOCAL_ROUTER_CACHE["available"] = True
    gen_resp = MagicMock(status_code=200)
    gen_resp.raise_for_status.return_value = None
    gen_resp.json.return_value = {"response": "banana"}

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = gen_resp

    with patch("ragnarok.llm.is_local_router_available", return_value=True), \
         patch("ragnarok.llm.httpx.Client", return_value=mock_client):
        assert llm.route_intent_local("do something") is None
