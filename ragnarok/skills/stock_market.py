"""
ragnarok/skills/stock_market.py
───────────────────────────────
Skill: stock_market
Fetches stock market quotes, history, and company overviews using:
  1. Alpha Vantage API (requires ALPHA_VANTAGE_API_KEY in .env)
  2. Yahoo Finance chart API (free, no API key required, used directly or as fallback)

Setup (optional for Alpha Vantage):
  Add your key to `.env` (gitignored):
      ALPHA_VANTAGE_API_KEY=your-key-here
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

_ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"
_YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
_YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0 RagnarokLocalAgent/1.0"}

MANIFEST = SkillManifest(
    name="stock_market",
    description=(
        "Fetch live stock quotes, historical prices, and company overview using "
        "Alpha Vantage (ALPHA_VANTAGE_API_KEY) and Yahoo Finance (no key required, automatic fallback)."
    ),
    risk_level="low",
    required_permissions=[],
    parameters={
        "symbol": {
            "type": "string",
            "description": "Ticker symbol, e.g. 'AAPL', 'NVDA', 'TSLA', 'RELIANCE.NS', 'TCS.NS'.",
        },
        "action": {
            "type": "string",
            "description": "'quote' (default), 'history', or 'overview'.",
            "enum": ["quote", "history", "overview"],
        },
        "provider": {
            "type": "string",
            "description": "'auto' (default: Alpha Vantage if key set, else Yahoo), 'alpha_vantage', or 'yahoo'.",
            "enum": ["auto", "alpha_vantage", "yahoo"],
        },
        "range": {
            "type": "string",
            "description": "History range for Yahoo Finance: '5d', '1mo' (default), '3mo', '6mo', '1y', '5y'.",
            "enum": ["5d", "1mo", "3mo", "6mo", "1y", "5y"],
        },
    },
    required=["symbol"],
)


def _get_av_key() -> str:
    return (
        os.environ.get("ALPHA_VANTAGE_API_KEY")
        or os.environ.get("ALPHAVANTAGE_API_KEY")
        or os.environ.get("RAGNAROK_ALPHA_VANTAGE_API_KEY")
        or ""
    ).strip()


def _normalize_symbol(symbol: str) -> str:
    return (symbol or "").strip().upper().lstrip("$")


def fetch_yahoo_quote(symbol: str, hist_range: str = "5d") -> dict[str, Any]:
    sym = _normalize_symbol(symbol)
    if not sym:
        raise ValueError("Stock symbol is required.")
    interval = "1d" if hist_range in ("5d", "1mo", "3mo", "6mo", "1y", "5y") else "1d"
    url = _YAHOO_CHART_URL.format(symbol=sym)
    with httpx.Client(timeout=15.0, headers=_YAHOO_HEADERS, follow_redirects=True) as client:
        resp = client.get(url, params={"range": hist_range, "interval": interval})
        resp.raise_for_status()
        data = resp.json()

    chart = data.get("chart") or {}
    err = chart.get("error")
    if err:
        raise RuntimeError(f"Yahoo Finance error: {err.get('description') or err}")
    results = chart.get("result") or []
    if not results:
        raise RuntimeError(f"No Yahoo Finance data found for '{sym}'.")

    res = results[0]
    meta = res.get("meta") or {}
    price = meta.get("regularMarketPrice")
    timestamps = res.get("timestamp") or []
    quote_list = (res.get("indicators") or {}).get("quote") or [{}]
    closes = (quote_list[0] or {}).get("close") or []
    valid_closes = [c for c in closes if c is not None]
    prev_close = meta.get("previousClose")
    if prev_close is None and hist_range != "1d" and len(valid_closes) >= 2:
        prev_close = round(float(valid_closes[-2]), 4)
    if prev_close is None:
        prev_close = meta.get("chartPreviousClose")
    change = None
    change_pct = None
    if price is not None and prev_close not in (None, 0):
        change = round(float(price) - float(prev_close), 4)
        change_pct = round((change / float(prev_close)) * 100.0, 2)

    history = []
    for ts, c in zip(timestamps[-10:], closes[-10:]):
        if c is not None:
            history.append({"ts": ts, "close": round(float(c), 4)})

    return {
        "provider": "yahoo_finance",
        "symbol": meta.get("symbol") or sym,
        "currency": meta.get("currency") or "USD",
        "exchange": meta.get("exchangeName") or "",
        "price": price,
        "previous_close": prev_close,
        "change": change,
        "change_pct": change_pct,
        "day_high": meta.get("regularMarketDayHigh"),
        "day_low": meta.get("regularMarketDayLow"),
        "week52_high": meta.get("fiftyTwoWeekHigh"),
        "week52_low": meta.get("fiftyTwoWeekLow"),
        "volume": meta.get("regularMarketVolume"),
        "history": history,
    }


def fetch_alpha_vantage(symbol: str, action: str = "quote") -> dict[str, Any]:
    api_key = _get_av_key()
    if not api_key:
        raise RuntimeError(
            "ALPHA_VANTAGE_API_KEY is not set. Add ALPHA_VANTAGE_API_KEY=your-key to .env."
        )
    sym = _normalize_symbol(symbol)
    if not sym:
        raise ValueError("Stock symbol is required.")

    fn_map = {
        "quote": "GLOBAL_QUOTE",
        "history": "TIME_SERIES_DAILY",
        "overview": "OVERVIEW",
    }
    fn = fn_map.get(action, "GLOBAL_QUOTE")

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(_ALPHA_VANTAGE_URL, params={"function": fn, "symbol": sym, "apikey": api_key})
        resp.raise_for_status()
        data = resp.json()

    if "Note" in data or "Information" in data:
        raise RuntimeError(f"Alpha Vantage rate limit/info: {data.get('Note') or data.get('Information')}")
    if "Error Message" in data:
        raise RuntimeError(f"Alpha Vantage error: {data['Error Message']}")

    if fn == "GLOBAL_QUOTE":
        q = data.get("Global Quote") or {}
        if not q:
            raise RuntimeError(f"No Alpha Vantage quote found for '{sym}'.")
        return {
            "provider": "alpha_vantage",
            "symbol": q.get("01. symbol") or sym,
            "price": q.get("05. price"),
            "previous_close": q.get("08. previous close"),
            "change": q.get("09. change"),
            "change_pct": q.get("10. change percent"),
            "day_high": q.get("03. high"),
            "day_low": q.get("04. low"),
            "volume": q.get("06. volume"),
            "latest_trading_day": q.get("07. latest trading day"),
        }

    if fn == "TIME_SERIES_DAILY":
        series = data.get("Time Series (Daily)") or {}
        if not series:
            raise RuntimeError(f"No Alpha Vantage daily history found for '{sym}'.")
        rows = []
        for date_str in sorted(series.keys(), reverse=True)[:10]:
            d = series[date_str]
            rows.append({"date": date_str, "close": d.get("4. close"), "volume": d.get("5. volume")})
        return {"provider": "alpha_vantage", "symbol": sym, "history": rows}

    # OVERVIEW
    if not data.get("Symbol"):
        raise RuntimeError(f"No Alpha Vantage overview found for '{sym}'.")
    return {
        "provider": "alpha_vantage",
        "symbol": data.get("Symbol") or sym,
        "name": data.get("Name") or "",
        "exchange": data.get("Exchange") or "",
        "sector": data.get("Sector") or "",
        "industry": data.get("Industry") or "",
        "market_cap": data.get("MarketCapitalization") or "",
        "pe_ratio": data.get("PERatio") or "",
        "eps": data.get("EPS") or "",
        "week52_high": data.get("52WeekHigh") or "",
        "week52_low": data.get("52WeekLow") or "",
        "description": (data.get("Description") or "")[:320],
    }


def _format_result(data: dict[str, Any], action: str) -> str:
    prov = data.get("provider", "unknown")
    sym = data.get("symbol", "")
    if action == "overview" and prov == "alpha_vantage":
        lines = [
            f"{data.get('name') or sym} ({sym}) — via Alpha Vantage",
            f"Exchange: {data.get('exchange', '')} | Sector: {data.get('sector', '')} | Industry: {data.get('industry', '')}",
            f"Market Cap: {data.get('market_cap', '')} | P/E: {data.get('pe_ratio', '')} | EPS: {data.get('eps', '')}",
            f"52W Range: {data.get('week52_low', '')} – {data.get('week52_high', '')}",
        ]
        if data.get("description"):
            lines.append(f"Summary: {data['description']}")
        return "\n".join(lines)

    if action == "history":
        rows = data.get("history") or []
        lines = [f"{sym} recent history — via {prov}"]
        if not rows:
            lines.append("No historical points returned.")
        for r in rows:
            if "date" in r:
                lines.append(f"  {r['date']}: close {r.get('close')} (vol {r.get('volume')})")
            else:
                lines.append(f"  t={r.get('ts')}: close {r.get('close')}")
        return "\n".join(lines)

    # Quote
    cur = f" {data['currency']}" if data.get("currency") else ""
    lines = [
        f"{sym} Stock Quote — via {prov}",
        f"Price: {data.get('price')}{cur}",
    ]
    if data.get("change") is not None or data.get("change_pct") is not None:
        pct = data.get("change_pct")
        pct_str = f"{pct}%" if isinstance(pct, (int, float)) else str(pct or "")
        lines.append(f"Change: {data.get('change')} ({pct_str})")
    if data.get("previous_close") is not None:
        lines.append(f"Prev Close: {data.get('previous_close')}")
    if data.get("day_low") is not None or data.get("day_high") is not None:
        lines.append(f"Day Range: {data.get('day_low')} – {data.get('day_high')}")
    if data.get("week52_low") is not None or data.get("week52_high") is not None:
        lines.append(f"52W Range: {data.get('week52_low')} – {data.get('week52_high')}")
    if data.get("volume") is not None:
        lines.append(f"Volume: {data.get('volume')}")
    return "\n".join(lines)


def execute(
    symbol: str,
    action: str = "quote",
    provider: str = "auto",
    hist_range: str = "1mo",
) -> str:
    sym = _normalize_symbol(symbol)
    if not sym:
        return "ERROR: 'symbol' parameter is required (e.g. 'AAPL', 'NVDA', 'RELIANCE.NS')."

    act = (action or "quote").lower().strip()
    prov = (provider or "auto").lower().strip()
    rng = hist_range if hist_range in ("5d", "1mo", "3mo", "6mo", "1y", "5y") else "1mo"

    try:
        if prov == "alpha_vantage":
            return _format_result(fetch_alpha_vantage(sym, act), act)
        if prov == "yahoo":
            return _format_result(fetch_yahoo_quote(sym, rng), act)

        # auto: prefer Alpha Vantage when key is configured, otherwise Yahoo Finance
        if _get_av_key():
            try:
                return _format_result(fetch_alpha_vantage(sym, act), act)
            except Exception as av_exc:
                logger.warning("Alpha Vantage failed for %s (%s); falling back to Yahoo Finance", sym, av_exc)
        if act == "overview":
            return (
                "ERROR: 'overview' requires ALPHA_VANTAGE_API_KEY in .env. "
                "Try action='quote' or 'history' to use Yahoo Finance without a key."
            )
        return _format_result(fetch_yahoo_quote(sym, rng), act)
    except Exception as exc:
        logger.warning("stock_market failed for %s (%s/%s): %s", sym, act, prov, exc)
        return f"ERROR: Failed to fetch stock data for {sym} ({exc})."


def run(args: dict[str, Any]) -> str:
    return execute(
        symbol=str(args.get("symbol", "")),
        action=str(args.get("action", "quote")),
        provider=str(args.get("provider", "auto")),
        hist_range=str(args.get("range", "1mo")),
    )
