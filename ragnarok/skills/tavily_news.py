"""
ragnarok/skills/tavily_news.py
──────────────────────────────
Skill: tavily_news
Fetches live news headlines and summaries using the Tavily Search API.

Setup:
  Add your key to `.env` (gitignored):
      TAVILY_API_KEY=tvly-...
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

_TAVILY_SEARCH_URL = "https://api.tavily.com/search"
_DEFAULT_MAX_RESULTS = 6
_MAX_RESULTS_CAP = 10

MANIFEST = SkillManifest(
    name="tavily_news",
    description=(
        "Fetch latest live news headlines, summaries, and links using the Tavily Search API. "
        "Requires TAVILY_API_KEY in .env."
    ),
    risk_level="low",
    required_permissions=[],
    parameters={
        "query": {
            "type": "string",
            "description": "News topic or search query (e.g. 'latest AI news', 'top world news today').",
        },
        "max_results": {
            "type": "integer",
            "description": "Number of news articles to return (default: 6, max: 10).",
        },
        "time_range": {
            "type": "string",
            "description": "Time filter for news: 'day', 'week', 'month', or 'year' (default: 'day').",
            "enum": ["day", "week", "month", "year"],
        },
        "topic": {
            "type": "string",
            "description": "Tavily topic mode: 'news' (default) or 'general'.",
            "enum": ["news", "general"],
        },
    },
    required=["query"],
)


def _get_api_key() -> str:
    return (
        os.environ.get("TAVILY_API_KEY")
        or os.environ.get("RAGNAROK_TAVILY_API_KEY")
        or ""
    ).strip()


def fetch_news(
    query: str,
    max_results: int = _DEFAULT_MAX_RESULTS,
    time_range: str = "day",
    topic: str = "news",
) -> dict[str, Any]:
    """Call Tavily Search API and return structured news results."""
    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError(
            "TAVILY_API_KEY is not set. Add TAVILY_API_KEY=tvly-... to your .env file and restart Ragnarok."
        )

    clean_query = (query or "").strip() or "top news headlines today"
    limit = max(1, min(int(max_results or _DEFAULT_MAX_RESULTS), _MAX_RESULTS_CAP))
    valid_range = time_range if time_range in ("day", "week", "month", "year") else "day"
    valid_topic = topic if topic in ("news", "general") else "news"

    payload: dict[str, Any] = {
        "api_key": api_key,
        "query": clean_query,
        "topic": valid_topic,
        "search_depth": "basic",
        "include_answer": True,
        "max_results": limit,
        "time_range": valid_range,
    }

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(_TAVILY_SEARCH_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()

    return {
        "query": clean_query,
        "topic": valid_topic,
        "time_range": valid_range,
        "answer": (data.get("answer") or "").strip(),
        "results": [
            {
                "title": (item.get("title") or "").strip(),
                "url": (item.get("url") or "").strip(),
                "content": (item.get("content") or "").strip(),
                "published_date": (item.get("published_date") or "").strip(),
                "score": item.get("score"),
            }
            for item in (data.get("results") or [])[:limit]
        ],
    }


def _format_news(data: dict[str, Any]) -> str:
    lines: list[str] = [f"Latest {data['topic']} for: {data['query']} (past {data['time_range']})"]
    if data.get("answer"):
        lines.append("")
        lines.append(f"Summary: {data['answer']}")

    results = data.get("results") or []
    if not results:
        lines.append("")
        lines.append("No matching news articles found.")
        return "\n".join(lines)

    lines.append("")
    for idx, item in enumerate(results, start=1):
        title = item["title"] or "Untitled"
        pub = f" ({item['published_date']})" if item.get("published_date") else ""
        lines.append(f"{idx}. {title}{pub}")
        if item.get("content"):
            snippet = item["content"].replace("\n", " ").strip()
            if len(snippet) > 260:
                snippet = snippet[:257].rstrip() + "..."
            lines.append(f"   {snippet}")
        if item.get("url"):
            lines.append(f"   Source: {item['url']}")
    return "\n".join(lines)


def execute(
    query: str,
    max_results: int = _DEFAULT_MAX_RESULTS,
    time_range: str = "day",
    topic: str = "news",
) -> str:
    try:
        data = fetch_news(
            query=query,
            max_results=max_results,
            time_range=time_range,
            topic=topic,
        )
        return _format_news(data)
    except RuntimeError as exc:
        return f"ERROR: {exc}"
    except httpx.HTTPStatusError as exc:
        logger.warning("Tavily API HTTP error %s: %s", exc.response.status_code, exc.response.text[:200])
        return f"ERROR: Tavily API returned HTTP {exc.response.status_code}."
    except Exception as exc:
        logger.warning("Tavily news fetch failed: %s", exc)
        return f"ERROR: Failed to fetch news via Tavily ({exc})."


def run(args: dict[str, Any]) -> str:
    return execute(
        query=str(args.get("query", "")),
        max_results=int(args.get("max_results", _DEFAULT_MAX_RESULTS)),
        time_range=str(args.get("time_range", "day")),
        topic=str(args.get("topic", "news")),
    )
