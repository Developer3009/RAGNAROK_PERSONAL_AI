"""Unit tests for ragnarok.skills.tavily_news."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx

from ragnarok.skills import tavily_news


def test_tavily_news_missing_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    monkeypatch.delenv("RAGNAROK_TAVILY_API_KEY", raising=False)
    out = tavily_news.run({"query": "AI news"})
    assert out.startswith("ERROR:")
    assert "TAVILY_API_KEY" in out


def test_tavily_news_success(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test-key")
    fake_resp = MagicMock()
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "answer": "Open-source AI models gained major efficiency boosts today.",
        "results": [
            {
                "title": "New Efficient AI Model Released",
                "url": "https://example.com/ai-news",
                "content": "Researchers released a faster open-weight model.",
                "published_date": "2026-12-20",
                "score": 0.95,
            }
        ],
    }

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = fake_resp

    with patch("ragnarok.skills.tavily_news.httpx.Client", return_value=mock_client):
        out = tavily_news.run({"query": "AI news", "max_results": 3, "time_range": "day"})

    assert "New Efficient AI Model Released" in out
    assert "Open-source AI models gained major efficiency boosts today." in out
    assert "https://example.com/ai-news" in out
    call_json = mock_client.post.call_args.kwargs["json"]
    assert call_json["topic"] == "news"
    assert call_json["time_range"] == "day"
    assert call_json["max_results"] == 3


def test_tavily_news_http_error(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-bad-key")
    req = httpx.Request("POST", "https://api.tavily.com/search")
    resp = httpx.Response(401, request=req, text="Unauthorized")
    err = httpx.HTTPStatusError("401 Unauthorized", request=req, response=resp)

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value.raise_for_status.side_effect = err

    with patch("ragnarok.skills.tavily_news.httpx.Client", return_value=mock_client):
        out = tavily_news.execute("world news")

    assert "HTTP 401" in out
