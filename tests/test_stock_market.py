"""Unit tests for ragnarok.skills.stock_market (Alpha Vantage + Yahoo Finance)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from ragnarok.skills import stock_market


def test_yahoo_quote_auto_fallback_without_av_key(monkeypatch):
    monkeypatch.delenv("ALPHA_VANTAGE_API_KEY", raising=False)
    monkeypatch.delenv("ALPHAVANTAGE_API_KEY", raising=False)
    monkeypatch.delenv("RAGNAROK_ALPHA_VANTAGE_API_KEY", raising=False)

    fake_resp = MagicMock()
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "chart": {
            "error": None,
            "result": [
                {
                    "meta": {
                        "symbol": "AAPL",
                        "currency": "USD",
                        "exchangeName": "NMS",
                        "regularMarketPrice": 210.5,
                        "chartPreviousClose": 205.0,
                        "regularMarketDayHigh": 211.0,
                        "regularMarketDayLow": 206.5,
                        "regularMarketVolume": 1234567,
                    },
                    "timestamp": [1, 2],
                    "indicators": {"quote": [{"close": [205.0, 210.5]}]},
                }
            ],
        }
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = fake_resp

    with patch("ragnarok.skills.stock_market.httpx.Client", return_value=mock_client):
        out = stock_market.run({"symbol": "aapl"})

    assert "AAPL Stock Quote — via yahoo_finance" in out
    assert "210.5 USD" in out
    assert "5.5" in out


def test_alpha_vantage_quote_when_key_set(monkeypatch):
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", "demo-key")

    fake_resp = MagicMock()
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "Global Quote": {
            "01. symbol": "NVDA",
            "03. high": "140.00",
            "04. low": "135.00",
            "05. price": "138.50",
            "06. volume": "5000000",
            "07. latest trading day": "2026-12-19",
            "08. previous close": "136.00",
            "09. change": "2.50",
            "10. change percent": "1.84%",
        }
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = fake_resp

    with patch("ragnarok.skills.stock_market.httpx.Client", return_value=mock_client):
        out = stock_market.run({"symbol": "NVDA", "provider": "auto"})

    assert "NVDA Stock Quote — via alpha_vantage" in out
    assert "138.50" in out
    assert "1.84%" in out


def test_alpha_vantage_falls_back_to_yahoo_on_rate_limit(monkeypatch):
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", "demo-key")

    def _side_effect(url, params=None):
        resp = MagicMock()
        resp.raise_for_status.return_value = None
        if "alphavantage" in url:
            resp.json.return_value = {"Note": "Rate limit reached"}
        else:
            resp.json.return_value = {
                "chart": {
                    "error": None,
                    "result": [{"meta": {"symbol": "TSLA", "currency": "USD", "regularMarketPrice": 300.0, "chartPreviousClose": 295.0}}],
                }
            }
        return resp

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.side_effect = _side_effect

    with patch("ragnarok.skills.stock_market.httpx.Client", return_value=mock_client):
        out = stock_market.run({"symbol": "TSLA", "provider": "auto"})

    assert "TSLA Stock Quote — via yahoo_finance" in out
    assert "300.0 USD" in out
