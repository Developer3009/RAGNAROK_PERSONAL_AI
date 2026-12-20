"""
ragnarok/llm.py
───────────────
Central LLM interface for Ragnarok.  All Ollama calls go through here.

Public API:
    chat(messages, model, temperature) → str
    embed(text, model) → list[float]
    chat_with_tools(messages, tools, model) → ChatToolResult
    stream_chat(messages, model) → Generator[str, None, None]

Features:
    - Retry with exponential back-off on transient errors
    - Timeout enforcement (from config.toml)
    - Per-call structured logging (latency, model, token count)
    - Tool-call JSON validation before returning
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Generator
from urllib.parse import urlparse

import httpx

from ragnarok.config import settings
from ragnarok.safety.secret_masker import SecretMasker

logger = logging.getLogger(__name__)


# ── Response types ────────────────────────────────────────────────────────────

@dataclass
class ChatResult:
    content: str
    model: str
    latency_ms: float
    token_count: int


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]
    id: str = ""


@dataclass
class ChatToolResult:
    tool_calls: list[ToolCall] = field(default_factory=list)
    final_content: str | None = None
    model: str = ""
    latency_ms: float = 0.0
    token_count: int = 0

    @property
    def has_tool_calls(self) -> bool:
        return len(self.tool_calls) > 0


# ── Internal helpers ──────────────────────────────────────────────────────────

_LOADED_OLLAMA_MODELS: set[str] = set()
_LOADED_MODELS_LOCK = threading.Lock()


def ollama_keep_alive_value() -> int | str:
    """Return configured Ollama keep_alive (`-1` keeps model & KV cache pinned while open)."""
    return settings.ollama_keep_alive


def _track_ollama_model(model: str) -> None:
    if model:
        with _LOADED_MODELS_LOCK:
            _LOADED_OLLAMA_MODELS.add(model)


def unload_ollama_models(models: list[str] | None = None) -> list[str]:
    """
    Ask Ollama to release pinned models/KV cache (`keep_alive=0`) when Ragnarok closes.
    Best-effort with a short timeout so shutdown is never blocked.
    """
    if models is None:
        with _LOADED_MODELS_LOCK:
            targets = sorted(_LOADED_OLLAMA_MODELS)
        if not targets and settings.model_main:
            targets = [settings.model_main]
    else:
        targets = [m for m in models if m]

    unloaded: list[str] = []
    if not targets:
        return unloaded
    try:
        with httpx.Client(base_url=settings.ollama_url, timeout=3.0) as client:
            for model in targets:
                try:
                    resp = client.post(
                        "/api/generate",
                        json={"model": model, "prompt": "", "keep_alive": 0, "stream": False},
                    )
                    if resp.status_code == 200:
                        unloaded.append(model)
                except Exception as exc:
                    logger.debug("KV unload skipped for '%s': %s", model, exc)
    except Exception as exc:
        logger.debug("Ollama unreachable during KV unload: %s", exc)
    if unloaded:
        with _LOADED_MODELS_LOCK:
            for m in unloaded:
                _LOADED_OLLAMA_MODELS.discard(m)
        logger.info("Unloaded Ollama KV cache on shutdown: %s", ", ".join(unloaded))
    return unloaded


def get_ollama_kv_status() -> dict[str, Any]:
    """Report keep_alive policy and currently loaded Ollama models (via /api/ps)."""
    keep_alive = ollama_keep_alive_value()
    with _LOADED_MODELS_LOCK:
        tracked = sorted(_LOADED_OLLAMA_MODELS)
    loaded: list[str] = []
    try:
        with httpx.Client(base_url=settings.ollama_url, timeout=1.5) as client:
            r = client.get("/api/ps")
            if r.status_code == 200:
                loaded = [m.get("name", "") for m in r.json().get("models", []) if m.get("name")]
    except Exception:
        pass
    return {
        "keep_alive": keep_alive,
        "keep_until_exit": keep_alive == -1,
        "tracked_models": tracked,
        "loaded_models": loaded or tracked,
    }


def _make_client() -> httpx.Client:
    return httpx.Client(
        base_url=settings.ollama_url,
        timeout=settings.ollama_timeout,
    )


def _make_openai_client(base_url: str | None = None, api_key: str | None = None) -> httpx.Client:
    url = (base_url or settings.openai_base_url).rstrip("/")
    key = api_key if api_key is not None else settings.openai_api_key
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return httpx.Client(
        base_url=url,
        headers=headers,
        timeout=settings.ollama_timeout,
        limits=httpx.Limits(max_keepalive_connections=12, max_connections=24),
    )


def _is_local_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1", "0.0.0.0", "ollama"}


def _sanitize_messages_for_remote(messages: list[dict[str, Any]], target_url: str) -> list[dict[str, Any]]:
    """Mask secrets & PII in content, multipart lists, and tool_call arguments before remote egress."""
    if not settings.mask_pii_for_cloud or _is_local_url(target_url):
        return messages
    sanitized: list[dict[str, Any]] = []
    for msg in messages:
        copy = dict(msg)
        content = copy.get("content")
        if isinstance(content, str):
            copy["content"] = SecretMasker.mask_text(content, mask_pii=True)
        elif isinstance(content, list):
            new_parts = []
            for part in content:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    p_copy = dict(part)
                    p_copy["text"] = SecretMasker.mask_text(part["text"], mask_pii=True)
                    new_parts.append(p_copy)
                else:
                    new_parts.append(part)
            copy["content"] = new_parts
        if isinstance(copy.get("tool_calls"), list):
            new_tcs = []
            for tc in copy["tool_calls"]:
                if isinstance(tc, dict):
                    tc_copy = dict(tc)
                    fn = tc_copy.get("function")
                    if isinstance(fn, dict):
                        fn_copy = dict(fn)
                        if isinstance(fn_copy.get("arguments"), str):
                            fn_copy["arguments"] = SecretMasker.mask_text(fn_copy["arguments"], mask_pii=True)
                        elif isinstance(fn_copy.get("arguments"), dict):
                            fn_copy["arguments"] = SecretMasker.mask_dict(fn_copy["arguments"], mask_pii=True)
                        tc_copy["function"] = fn_copy
                    new_tcs.append(tc_copy)
                else:
                    new_tcs.append(tc)
            copy["tool_calls"] = new_tcs
        sanitized.append(copy)
    return sanitized


class ModelRouter:
    """
    Task-aware local/hybrid model router.
    Picks the best model tier (small, code, vision, main) based on prompt intent.
    """

    _CODE_KEYWORDS = (
        "python", "javascript", "typescript", "sql", "bash", "debug", "traceback",
        "stack trace", "refactor", "function", "class ", "unit test", "regex", "code",
    )
    _VISION_KEYWORDS = ("screenshot", "screen", "image", "diagram", "chart", "ui element")

    @classmethod
    def select_model(
        cls,
        prompt: str,
        task_hint: str | None = None,
        explicit_model: str | None = None,
    ) -> str:
        if explicit_model:
            return explicit_model
        if not settings.smart_routing:
            return active_model("main")
        hint = (task_hint or "").lower()
        if hint == "code":
            return active_model("code")
        if hint == "vision":
            return active_model("vision")
        if hint == "fast":
            return active_model("small")
        lower = (prompt or "").lower()
        if any(kw in lower for kw in cls._VISION_KEYWORDS):
            return active_model("vision")
        if any(kw in lower for kw in cls._CODE_KEYWORDS):
            return active_model("code")
        if len(lower) < 80 and "?" not in lower:
            return active_model("small")
        return active_model("main")


# Active runtime provider overrides (configurable via settings API without restarting)
_RUNTIME_LLM_CONFIG: dict[str, Any] = {
    "provider": None,
    "openai_base_url": None,
    "openai_api_key": None,
    "model_main": None,
    "model_small": None,
    "model_code": None,
    "model_vision": None,
}

NVIDIA_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
VLLM_OMNI_DEFAULT_URL = "http://localhost:8080/v1"
CURATED_OMNI_AUDIO_MODELS = [
    "fishaudio/realtime1-mini-thinker",
    "higurashi-ai/Haru-4B",
]
CURATED_NVIDIA_MODELS = [
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3.5-bolt-e4b",
    "qwen/qwen4-35b-a3b",
    "minimaxai/minimax-m3.1-flash",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "moonshotai/kimi-k3.1-pro",
    "z-ai/glm-5.3-flash",
    "google/gemma-3-12b-it",
    "google/gemma-3-4b-it",
    "nvidia/cosmos-reason2-8b",
    "nvidia/riva-translate-4b-instruct-v2",
    "bigcode/starcoder2-15b",
]

NVIDIA_TASK_MODELS: dict[str, str] = {
    "vision": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "vision_fast": "google/gemma-3-12b-it",
    "reasoning": "nvidia/nemotron-3-ultra-550b-a55b",
    "code": "qwen/qwen4-35b-a3b",
    "summarize": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "translate": "nvidia/riva-translate-4b-instruct-v2",
    "fast": "nvidia/nemotron-3.5-bolt-e4b",
    "embed": "nvidia/nemotron-3.5-embed-1b",
}


_LOCAL_ROUTER_CACHE: dict[str, Any] = {"checked_at": 0.0, "available": False, "model": ""}
_LOCAL_ROUTER_TTL_SEC = 30.0
_VALID_ROUTER_LABELS = frozenset({
    "chat", "vision", "code", "reasoning", "summarize", "translate",
    "fast", "news", "stocks", "agenda", "browser", "rag", "memory", "system",
})


def _local_router_model() -> str:
    return (os.environ.get("RAGNAROK_LOCAL_ROUTER_MODEL") or "qwen2.5:1.5b").strip()


def _local_router_enabled() -> bool:
    return (os.environ.get("RAGNAROK_LOCAL_ROUTER_ENABLED") or "true").strip().lower() not in ("0", "false", "no", "off")


def is_local_router_available(force_check: bool = False) -> bool:
    """Return True if a local Ollama server is reachable (cached for 30s)."""
    if not _local_router_enabled():
        return False
    now = time.time()
    if not force_check and (now - _LOCAL_ROUTER_CACHE["checked_at"]) < _LOCAL_ROUTER_TTL_SEC:
        return bool(_LOCAL_ROUTER_CACHE["available"])
    model = _local_router_model()
    available = False
    try:
        with httpx.Client(timeout=0.5) as client:
            r = client.get(f"{settings.ollama_url.rstrip('/')}/api/tags")
            if r.status_code == 200:
                names = [str(m.get("name", "")) for m in (r.json().get("models") or [])]
                base = model.split(":")[0]
                available = any(n == model or n.startswith(base + ":") or n == base for n in names)
    except Exception:
        available = False
    _LOCAL_ROUTER_CACHE["checked_at"] = now
    _LOCAL_ROUTER_CACHE["available"] = available
    _LOCAL_ROUTER_CACHE["model"] = model
    return available


def route_intent_local(query: str) -> str | None:
    """
    Classify user intent using a tiny local Ollama model (e.g. qwen2.5:1.5b on RTX 3050).
    Returns one of _VALID_ROUTER_LABELS, or None if Ollama is unavailable/uncertain.
    """
    text = (query or "").strip()
    if not text or not is_local_router_available():
        return None
    prompt = (
        "Classify the user request into EXACTLY ONE word from: "
        "chat, vision, code, reasoning, summarize, translate, fast, "
        "news, stocks, agenda, browser, rag, memory, system.\n"
        f"Request: {text[:300]}\nLabel:"
    )
    try:
        with httpx.Client(timeout=1.5) as client:
            r = client.post(
                f"{settings.ollama_url.rstrip('/')}/api/generate",
                json={
                    "model": _local_router_model(),
                    "prompt": prompt,
                    "stream": False,
                    "keep_alive": ollama_keep_alive_value(),
                    "options": {"temperature": 0.0, "num_predict": 8},
                },
            )
            r.raise_for_status()
            raw = (r.json().get("response") or "").strip().lower()
        label = "".join(ch for ch in raw.split()[0] if ch.isalpha()) if raw else ""
        if label in _VALID_ROUTER_LABELS:
            return label
    except Exception as exc:
        logger.debug("Local router call failed: %s", exc)
    return None


def local_router_status() -> dict[str, Any]:
    return {
        "enabled": _local_router_enabled(),
        "model": _local_router_model(),
        "ollama_url": settings.ollama_url,
        "available": is_local_router_available(),
    }


def select_model_for_task(task: str = "", task_type: str | None = None) -> str:
    """Select the best available model for the task (multi-model NVIDIA NIM routing when active)."""
    prov = _active_provider()
    base_url = (_RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url or "").lower()
    if prov != "openai_compatible" or "nvidia" not in base_url:
        return active_model("vision" if task_type == "vision" else "main")

    kind = (task_type or "").strip().lower()
    if not kind:
        low = (task or "").lower()
        if any(k in low for k in ("screen", "screenshot", "image", "vision", "what do you see", "look at")):
            kind = "vision"
        elif any(k in low for k in ("translate", "translation", "spanish", "french", "hindi", "german", "japanese")):
            kind = "translate"
        elif any(k in low for k in ("code", "python", "javascript", "bug", "debug", "refactor", "function", "sql", "regex")):
            kind = "code"
        elif any(k in low for k in ("summarize", "summary", "transcript", "key points", "takeaways")):
            kind = "summarize"
        elif any(k in low for k in ("analyze deeply", "architecture", "reason", "proof", "strategy", "complex", "plan")):
            kind = "reasoning"
        elif len(low.split()) <= 6:
            kind = "fast"
        else:
            kind = "summarize"
    return NVIDIA_TASK_MODELS.get(kind, active_model("main"))


def active_model(tier: str = "main") -> str:
    """Return the active model for a tier ('main'|'small'|'code'|'vision') honoring per-tier overrides."""
    override = _RUNTIME_LLM_CONFIG.get(f"model_{tier}")
    if override:
        return override
    if tier == "small":
        return settings.model_small
    if tier == "code":
        return settings.model_code
    if tier == "vision":
        return settings.model_vision
    return _RUNTIME_LLM_CONFIG.get("model_main") or settings.model_main


def configure_provider(
    provider: str | None = None,
    openai_base_url: str | None = None,
    openai_api_key: str | None = None,
    model_main: str | None = None,
    model_small: str | None = None,
    model_code: str | None = None,
    model_vision: str | None = None,
) -> dict[str, Any]:
    """Update runtime LLM provider and model settings."""
    if provider is not None:
        _RUNTIME_LLM_CONFIG["provider"] = provider
    if openai_base_url is not None:
        _RUNTIME_LLM_CONFIG["openai_base_url"] = openai_base_url
    if openai_api_key is not None:
        _RUNTIME_LLM_CONFIG["openai_api_key"] = openai_api_key
    if model_main is not None:
        _RUNTIME_LLM_CONFIG["model_main"] = model_main.strip() or None
    if model_small is not None:
        _RUNTIME_LLM_CONFIG["model_small"] = model_small.strip() or None
    if model_code is not None:
        _RUNTIME_LLM_CONFIG["model_code"] = model_code.strip() or None
    if model_vision is not None:
        _RUNTIME_LLM_CONFIG["model_vision"] = model_vision.strip() or None
    return get_provider_status()


def get_provider_status() -> dict[str, Any]:
    provider = _RUNTIME_LLM_CONFIG["provider"] or settings.llm_provider
    base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
    _embed = settings.model_embed
    if provider.lower() == "openai_compatible" and "nvidia" in (base_url or "").lower() and _embed in ("nomic-embed-text", ""):
        _embed = NVIDIA_TASK_MODELS["embed"]
    return {
        "provider": provider,
        "ollama_url": settings.ollama_url,
        "openai_base_url": base_url,
        "openai_has_key": bool(_RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key),
        "allow_cloud_fallback": settings.allow_cloud_fallback,
        "smart_routing": settings.smart_routing,
        "local_router": local_router_status(),
        "models": {
            "main": active_model("main"),
            "small": active_model("small"),
            "code": active_model("code"),
            "vision": active_model("vision"),
            "embed": _embed,
        },
    }


def _active_provider(override: str | None = None) -> str:
    return (override or _RUNTIME_LLM_CONFIG["provider"] or settings.llm_provider or "ollama").lower()


def _retry(fn, *, attempts: int, delay: float):
    """Call fn(), retrying up to `attempts` times on httpx errors."""
    last_err: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except (httpx.HTTPError, httpx.ConnectError) as exc:
            last_err = exc
            # Do not retry on non-recoverable 4xx client errors (except 429)
            if isinstance(exc, httpx.HTTPStatusError) and 400 <= exc.response.status_code < 500 and exc.response.status_code != 429:
                logger.error("Ollama client error %d: %s", exc.response.status_code, exc.response.text)
                raise
            if i < attempts - 1:
                wait = delay * (2 ** i)
                logger.warning("LLM call failed (%s); retry %d in %.1fs", exc, i + 1, wait)
                time.sleep(wait)
    raise RuntimeError(f"LLM provider unavailable after {attempts} attempts ({last_err})") from last_err


# ── Public API ────────────────────────────────────────────────────────────────

def chat(
    messages: list[dict[str, str]],
    model: str | None = None,
    temperature: float = 0.7,
    system: str | None = None,
    provider: str | None = None,
) -> ChatResult:
    """
    Send a multi-turn conversation to the active LLM backend (Ollama or OpenAI-compatible)
    and return the assistant reply.

    Args:
        messages:    List of {"role": "user"|"assistant"|"system", "content": "..."}
        model:       Override model from config (defaults to chat_main).
        temperature: Sampling temperature.
        system:      Optional system prompt prepended to messages.
        provider:    Optional backend override ('ollama' | 'openai_compatible').

    Returns:
        ChatResult with content, model, latency_ms, token_count.
    """
    _model = model or active_model("main")
    full_messages: list[dict] = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    active_prov = _active_provider(provider)
    if active_prov == "openai_compatible":
        return _openai_chat(full_messages, model=_model, temperature=temperature)

    _track_ollama_model(_model)
    payload = {
        "model": _model,
        "messages": full_messages,
        "stream": False,
        "keep_alive": ollama_keep_alive_value(),
        "options": {"temperature": temperature},
    }

    t0 = time.perf_counter()

    def _call():
        with _make_client() as client:
            r = client.post("/api/chat", json=payload)
            r.raise_for_status()
            return r.json()

    try:
        data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    except RuntimeError:
        if settings.allow_cloud_fallback:
            # Never send a local Ollama tag (e.g. 'gemma3:4b') to an OpenAI-compatible cloud endpoint
            fb_model = _RUNTIME_LLM_CONFIG.get("model_main") or os.environ.get("RAGNAROK_FALLBACK_CLOUD_MODEL") or (
                NVIDIA_TASK_MODELS["summarize"]
                if "nvidia" in ((_RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url or "").lower())
                else "gpt-4o-mini"
            )
            logger.warning("Ollama unreachable; falling back to cloud model '%s'", fb_model)
            return _openai_chat(full_messages, model=fb_model, temperature=temperature)
        raise

    latency_ms = (time.perf_counter() - t0) * 1000

    result = ChatResult(
        content=data["message"]["content"],
        model=data.get("model", _model),
        latency_ms=latency_ms,
        token_count=data.get("eval_count", 0),
    )
    logger.info(
        "chat model=%s tokens=%d latency_ms=%.1f",
        result.model, result.token_count, result.latency_ms,
    )
    return result


def _openai_chat(
    full_messages: list[dict[str, Any]],
    model: str,
    temperature: float = 0.7,
) -> ChatResult:
    base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
    api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
    safe_messages = _sanitize_messages_for_remote(full_messages, base_url)
    payload = {
        "model": model,
        "messages": safe_messages,
        "temperature": temperature,
        "stream": False,
    }
    t0 = time.perf_counter()

    def _call():
        with _make_openai_client(base_url, api_key) as client:
            r = client.post("/chat/completions", json=payload)
            r.raise_for_status()
            return r.json()

    data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    latency_ms = (time.perf_counter() - t0) * 1000
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message", {})
    usage = data.get("usage", {})
    return ChatResult(
        content=msg.get("content") or "",
        model=data.get("model", model),
        latency_ms=latency_ms,
        token_count=int(usage.get("completion_tokens", 0)),
    )


def audio_chat(
    audio_bytes: bytes,
    *,
    audio_format: str = "wav",
    prompt: str = "Respond naturally to the spoken user audio.",
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """
    Send raw audio directly to an audio-text-to-text / audio-to-audio OpenAI-compatible
    server (such as vLLM-Omni serving fishaudio/realtime1-mini-thinker or higurashi-ai/Haru-4B).
    """
    import base64

    target_model = model or active_model("main")
    target_url = base_url or _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
    target_key = api_key if api_key is not None else (_RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key)
    b64_audio = base64.b64encode(audio_bytes).decode("ascii")

    content_parts: list[dict[str, Any]] = [
        {"type": "input_audio", "input_audio": {"data": b64_audio, "format": audio_format}},
    ]
    if prompt:
        content_parts.insert(0, {"type": "text", "text": prompt})

    payload = {
        "model": target_model,
        "messages": [{"role": "user", "content": content_parts}],
        "stream": False,
    }

    t0 = time.perf_counter()
    with _make_openai_client(target_url, target_key) as client:
        r = client.post("/chat/completions", json=payload)
        r.raise_for_status()
        data = r.json()

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message", {})
    audio_out = msg.get("audio") or {}
    return {
        "text": msg.get("content") or audio_out.get("transcript") or "",
        "audio_base64": audio_out.get("data") or "",
        "model": data.get("model", target_model),
        "latency_ms": latency_ms,
    }


_EMBED_CACHE: OrderedDict[tuple[str, str], list[float]] = OrderedDict()
_EMBED_CACHE_MAX = 1024
_EMBED_LOCK = threading.Lock()
_EMBED_CIRCUIT_UNTIL: float = 0.0
_EMBED_CIRCUIT_COOLDOWN_SEC: float = 120.0


def _embed_cache_get(key: tuple[str, str]) -> list[float] | None:
    with _EMBED_LOCK:
        val = _EMBED_CACHE.get(key)
        if val is not None:
            _EMBED_CACHE.move_to_end(key)
        return val


def _embed_cache_put(key: tuple[str, str], vec: list[float]) -> None:
    with _EMBED_LOCK:
        _EMBED_CACHE[key] = vec
        _EMBED_CACHE.move_to_end(key)
        while len(_EMBED_CACHE) > _EMBED_CACHE_MAX:
            _EMBED_CACHE.popitem(last=False)


def embed(text: str, model: str | None = None, provider: str | None = None) -> list[float]:
    """Return an embedding vector for `text` with LRU cache and circuit breaker."""
    global _EMBED_CIRCUIT_UNTIL
    _model = model or settings.model_embed
    active_prov = _active_provider(provider)
    cache_key = (f"{active_prov}:{_model}", text)
    cached = _embed_cache_get(cache_key)
    if cached is not None:
        return cached
    if time.time() < _EMBED_CIRCUIT_UNTIL:
        raise RuntimeError("Embedding endpoint temporarily degraded; skipping to fast FTS5 fallback")

    t0 = time.perf_counter()

    if active_prov == "openai_compatible":
        base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
        api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
        if "nvidia" in (base_url or "").lower() and _model in ("nomic-embed-text", ""):
            _model = NVIDIA_TASK_MODELS["embed"]
        oa_payload: dict[str, Any] = {"model": _model, "input": text}
        if "nvidia" in (base_url or "").lower():
            oa_payload["input_type"] = "query"

        def _oa_call():
            with _make_openai_client(base_url, api_key) as client:
                r = client.post("/embeddings", json=oa_payload, timeout=8.0)
                r.raise_for_status()
                return r.json()

        try:
            data = _retry(_oa_call, attempts=2, delay=0.5)
        except Exception:
            _EMBED_CIRCUIT_UNTIL = time.time() + _EMBED_CIRCUIT_COOLDOWN_SEC
            raise
        vector = data["data"][0]["embedding"]
        _embed_cache_put(cache_key, vector)
        return vector

    def _call():
        with _make_client() as client:
            r = client.post("/api/embed", json={"model": _model, "input": text})
            r.raise_for_status()
            return r.json()

    try:
        data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    except Exception:
        _EMBED_CIRCUIT_UNTIL = time.time() + _EMBED_CIRCUIT_COOLDOWN_SEC
        raise
    latency_ms = (time.perf_counter() - t0) * 1000

    vector: list[float] = data["embeddings"][0]
    _embed_cache_put(cache_key, vector)
    logger.info(
        "embed model=%s dims=%d latency_ms=%.1f",
        _model, len(vector), latency_ms,
    )
    return vector



def chat_with_tools(
    messages: list[dict[str, str]],
    tools: list[dict[str, Any]],
    model: str | None = None,
    temperature: float = 0.0,
    system: str | None = None,
    provider: str | None = None,
) -> ChatToolResult:
    """
    Chat with tool definitions.  Parses the model's tool_call response.

    Args:
        messages:    Conversation history.
        tools:       List of tool schema dicts (OpenAI function-call format).
        model:       Model override.
        temperature: Lower = more deterministic tool selection.
        system:      Optional system prompt.
        provider:    Optional backend override ('ollama' | 'openai_compatible').

    Returns:
        ChatToolResult — check .has_tool_calls to decide next step.
    """
    _model = model or active_model("main")
    full_messages: list[dict] = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    active_prov = _active_provider(provider)
    if active_prov == "openai_compatible":
        return _openai_chat_with_tools(full_messages, tools=tools, model=_model, temperature=temperature)

    _track_ollama_model(_model)
    payload = {
        "model": _model,
        "messages": full_messages,
        "tools": tools,
        "stream": False,
        "keep_alive": ollama_keep_alive_value(),
        "options": {"temperature": temperature},
    }

    t0 = time.perf_counter()

    def _call():
        with _make_client() as client:
            r = client.post("/api/chat", json=payload)
            if r.status_code == 400 and "does not support tools" in r.text:
                logger.info(
                    "Model '%s' does not support native tools in Ollama; falling back to prompt-guided execution",
                    _model,
                )
                payload_fallback = dict(payload)
                payload_fallback.pop("tools", None)
                if tools:
                    tool_descs = []
                    for t in tools:
                        fn = t.get("function", {})
                        tool_descs.append(f"- {fn.get('name')}: {fn.get('description', '')}")
                    tool_guide = (
                        "\n\nAvailable tools:\n"
                        + "\n".join(tool_descs)
                        + '\n\nIf you need to call a tool, reply ONLY with JSON: {"name": "<tool_name>", "arguments": {<args>}}'
                        + '\nIMPORTANT: If you have already received the tool result, or have enough information, do NOT call any more tools — give your final direct response to the user in plain text.'
                    )
                    raw_msgs = payload_fallback.get("messages", [])
                    cleaned_msgs = []
                    for m in raw_msgs:
                        if m.get("role") == "tool":
                            t_name = m.get("tool_name", "tool")
                            cleaned_msgs.append({
                                "role": "user",
                                "content": f"[Tool Result for '{t_name}']:\n{m.get('content', '')}\n\nBased on this tool result, please answer the user request now in plain text.",
                            })
                        else:
                            cleaned_msgs.append(dict(m))

                    if cleaned_msgs and cleaned_msgs[0].get("role") == "system":
                        cleaned_msgs[0] = {
                            "role": "system",
                            "content": cleaned_msgs[0].get("content", "") + tool_guide,
                        }
                    else:
                        cleaned_msgs.insert(0, {"role": "system", "content": tool_guide.strip()})
                    payload_fallback["messages"] = cleaned_msgs

                r_fallback = client.post("/api/chat", json=payload_fallback)
                r_fallback.raise_for_status()
                return r_fallback.json()

            r.raise_for_status()
            return r.json()

    data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    latency_ms = (time.perf_counter() - t0) * 1000

    msg = data.get("message", {})
    tool_calls_raw = msg.get("tool_calls", [])
    final_content = msg.get("content") or None

    parsed_calls: list[ToolCall] = []
    for idx, tc in enumerate(tool_calls_raw):
        fn = tc.get("function", {})
        name = str(fn.get("name", "")).strip()
        args_raw = fn.get("arguments", {})
        # Drop degenerate Qwen3 /think or /no_think-only string payloads
        if isinstance(args_raw, str):
            stripped_args = args_raw.strip()
            if stripped_args in ("/think", "/no_think"):
                args_raw = {}
            else:
                try:
                    args_raw = json.loads(stripped_args)
                except json.JSONDecodeError:
                    args_raw = {}
        if name:
            parsed_calls.append(
                ToolCall(
                    name=name,
                    arguments=args_raw if isinstance(args_raw, dict) else {},
                    id=str(tc.get("id") or f"call_{idx}"),
                )
            )

    # If native tool_calls is empty, use strict balanced JSON / XML envelope parser
    if not parsed_calls and final_content:
        parsed_calls, final_content = _parse_text_tool_calls(final_content, allowed_names={
            (t.get("function") or {}).get("name", "") for t in (tools or [])
        } or None)

    result = ChatToolResult(
        tool_calls=parsed_calls,
        final_content=final_content,
        model=data.get("model", _model),
        latency_ms=latency_ms,
        token_count=data.get("eval_count", 0),
    )
    logger.info(
        "chat_with_tools model=%s tool_calls=%d latency_ms=%.1f",
        result.model, len(result.tool_calls), result.latency_ms,
    )
    return result


def _inject_prompt_guided_tools(full_messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert tool schemas + role='tool' history into clean prompt-guided messages for models without native tool APIs."""
    tool_guide = ""
    if tools:
        tool_descs = []
        for t in tools:
            fn = t.get("function", {})
            tool_descs.append(f"- {fn.get('name')}: {fn.get('description', '')}")
        tool_guide = (
            "\n\nAvailable tools:\n"
            + "\n".join(tool_descs)
            + '\n\nIf you need to call a tool, reply ONLY with JSON: {"name": "<tool_name>", "arguments": {<args>}}'
            + '\nIMPORTANT: If you have already received the tool result, or have enough information, do NOT call any more tools — give your final direct response to the user in plain text.'
        )

    cleaned_msgs: list[dict[str, Any]] = []
    for m in full_messages:
        if m.get("role") == "tool":
            t_name = m.get("tool_name") or m.get("name") or "tool"
            cleaned_msgs.append({
                "role": "user",
                "content": f"[Tool Result for '{t_name}']:\n{m.get('content', '')}\n\nBased on this tool result, please answer the user request now in plain text.",
            })
        else:
            copy = dict(m)
            copy.pop("name", None)
            cleaned_msgs.append(copy)

    if tool_guide:
        if cleaned_msgs and cleaned_msgs[0].get("role") == "system":
            cleaned_msgs[0] = {
                "role": "system",
                "content": cleaned_msgs[0].get("content", "") + tool_guide,
            }
        else:
            cleaned_msgs.insert(0, {"role": "system", "content": tool_guide.strip()})
    return cleaned_msgs


def _extract_balanced_json_objects(text: str) -> list[str]:
    """Extract top-level balanced JSON `{...}` slices handling arbitrary nesting & strings."""
    objs: list[str] = []
    depth = 0
    start = -1
    in_str = False
    esc = False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
            if depth == 0 and start != -1:
                objs.append(text[start : i + 1])
                start = -1
    return objs


_XML_FUNC_RE = re.compile(
    r"<function=([A-Za-z0-9_.-]+)>([\s\S]*?)</function>", re.IGNORECASE
)
_XML_PARAM_RE = re.compile(
    r"<parameter=([A-Za-z0-9_.-]+)>([\s\S]*?)</parameter>", re.IGNORECASE
)


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Disallowed JSON constant: {token}")


def _parse_text_tool_calls(
    final_content: str | None,
    allowed_names: set[str] | None = None,
) -> tuple[list[ToolCall], str | None]:
    """
    Strict envelope parser for text-formatted tool calls (OpenUltron parity):
      1. XML <function=name><parameter=k>v</parameter></function>
      2. Fenced ```json {...} ``` or balanced top-level JSON objects with
         strict {"name": ..., "arguments": {...}} envelope (rejects plain JSON prose).
    """
    if not final_content:
        return [], final_content

    # 1. XML tool-call syntax emitted by some open-weights models
    xml_matches = list(_XML_FUNC_RE.finditer(final_content))
    if xml_matches:
        calls: list[ToolCall] = []
        for idx, m in enumerate(xml_matches):
            t_name = m.group(1).strip()
            if allowed_names and t_name not in allowed_names:
                continue
            params: dict[str, Any] = {}
            for pm in _XML_PARAM_RE.finditer(m.group(2)):
                k = pm.group(1).strip()
                raw_v = pm.group(2).strip()
                try:
                    params[k] = json.loads(raw_v, parse_constant=_reject_json_constant)
                except Exception:
                    params[k] = raw_v
            calls.append(ToolCall(name=t_name, arguments=params, id=f"xml_{idx}"))
        if calls:
            return calls, None

    # 2. Strict JSON envelopes (code blocks first, then balanced braces)
    candidates: list[str] = []
    candidates.extend(re.findall(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", final_content, re.DOTALL))
    # Mask non-json prose fences before raw balanced scan
    masked = re.sub(r"```(?!json\b)[a-zA-Z0-9_+-]*\n[\s\S]*?```", "", final_content)
    candidates.extend(_extract_balanced_json_objects(masked))

    for cand in candidates:
        try:
            obj = json.loads(cand, parse_constant=_reject_json_constant)
        except Exception:
            continue
        if not isinstance(obj, dict) or "name" not in obj or "arguments" not in obj:
            continue
        if not set(obj.keys()).issubset({"name", "arguments", "id", "type"}):
            continue
        t_name = str(obj["name"]).strip()
        if not t_name or (allowed_names and t_name not in allowed_names):
            continue
        t_args = obj.get("arguments", {})
        if isinstance(t_args, str):
            try:
                t_args = json.loads(t_args, parse_constant=_reject_json_constant)
            except Exception:
                continue
        if not isinstance(t_args, dict):
            continue
        return [ToolCall(name=t_name, arguments=t_args, id=str(obj.get("id") or "txt_0"))], None

    return [], final_content


def _openai_chat_with_tools(
    full_messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    model: str,
    temperature: float = 0.0,
) -> ChatToolResult:
    base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
    api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
    safe_messages = _sanitize_messages_for_remote(full_messages, base_url)
    has_raw_tool = any(m.get("role") == "tool" and not m.get("tool_call_id") for m in safe_messages)
    normalized_msgs = _inject_prompt_guided_tools(safe_messages, tools if has_raw_tool else []) if has_raw_tool else safe_messages
    payload: dict[str, Any] = {
        "model": model,
        "messages": normalized_msgs,
        "temperature": temperature,
        "stream": False,
    }
    if tools and not has_raw_tool:
        payload["tools"] = tools

    t0 = time.perf_counter()

    def _call():
        with _make_openai_client(base_url, api_key) as client:
            r = client.post("/chat/completions", json=payload)
            if r.status_code in (400, 422) and "tools" in payload:
                logger.info("Model '%s' rejected native tools (%d); falling back to prompt-guided tool calls", model, r.status_code)
                fallback_payload = {
                    "model": model,
                    "messages": _inject_prompt_guided_tools(safe_messages, tools),
                    "temperature": temperature,
                    "stream": False,
                }
                r_fb = client.post("/chat/completions", json=fallback_payload)
                r_fb.raise_for_status()
                return r_fb.json()
            r.raise_for_status()
            return r.json()

    data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    latency_ms = (time.perf_counter() - t0) * 1000
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message", {})
    parsed_calls: list[ToolCall] = []
    for idx, tc in enumerate(msg.get("tool_calls") or []):
        fn = tc.get("function", {})
        args_raw = fn.get("arguments", {})
        if isinstance(args_raw, str):
            if args_raw.strip() in ("/think", "/no_think"):
                args_raw = {}
            else:
                try:
                    args_raw = json.loads(args_raw)
                except json.JSONDecodeError:
                    args_raw = {}
        name = str(fn.get("name", "")).strip()
        if name:
            parsed_calls.append(
                ToolCall(
                    name=name,
                    arguments=args_raw if isinstance(args_raw, dict) else {},
                    id=str(tc.get("id") or f"call_{idx}"),
                )
            )

    final_content = msg.get("content") or None
    if not parsed_calls and final_content:
        parsed_calls, final_content = _parse_text_tool_calls(final_content, allowed_names={
            (t.get("function") or {}).get("name", "") for t in (tools or [])
        } or None)

    usage = data.get("usage", {})
    return ChatToolResult(
        tool_calls=parsed_calls,
        final_content=final_content,
        model=data.get("model", model),
        latency_ms=latency_ms,
        token_count=int(usage.get("completion_tokens", 0)),
    )


def stream_chat(
    messages: list[dict[str, str]],
    model: str | None = None,
    temperature: float = 0.7,
    system: str | None = None,
    provider: str | None = None,
) -> Generator[str, None, None]:
    """
    Yield response tokens as they arrive with JSONDecodeError resilience and
    non-splicing cloud fallback (never switches models mid-stream once tokens were emitted).
    """
    _model = model or active_model("main")
    full_messages: list[dict] = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    sent_any = False
    if _active_provider(provider) == "openai_compatible":
        base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
        api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
        safe_messages = _sanitize_messages_for_remote(full_messages, base_url)
        payload: dict[str, Any] = {
            "model": _model,
            "messages": safe_messages,
            "temperature": temperature,
            "stream": True,
        }
        try:
            with _make_openai_client(base_url, api_key) as client:
                with client.stream(
                    "POST", "/chat/completions", json=payload,
                    timeout=httpx.Timeout(60.0, read=20.0),
                ) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        data_str = line[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue
                        delta = ((chunk.get("choices") or [{}])[0]).get("delta", {})
                        token = delta.get("content", "")
                        if token:
                            sent_any = True
                            yield token
            return
        except Exception as exc:
            if sent_any:
                raise
            logger.warning("OpenAI-compatible stream failed before output (%s); falling back to Ollama", exc)

    _stream_model = _model if _active_provider(provider) != "openai_compatible" else settings.model_main
    _track_ollama_model(_stream_model)
    payload = {
        "model": _stream_model,
        "messages": full_messages,
        "stream": True,
        "keep_alive": ollama_keep_alive_value(),
        "options": {"temperature": temperature},
    }

    with httpx.Client(
        base_url=settings.ollama_url,
        timeout=httpx.Timeout(settings.ollama_timeout, read=30.0),
    ) as client:
        with client.stream("POST", "/api/chat", json=payload) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not chunk.get("done"):
                    token = chunk.get("message", {}).get("content", "")
                    if token:
                        sent_any = True
                        yield token


def is_ollama_alive() -> bool:
    """Quick health-check for Ollama server."""
    try:
        with _make_client() as client:
            r = client.get("/")
            return r.status_code == 200
    except httpx.ConnectError:
        return False


def vision_chat(
    image_bytes: bytes | dict[str, Any],
    prompt: str,
    model: str | None = None,
    temperature: float = 0.2,
) -> tuple[str, str]:
    """Send an image + prompt to the active OpenAI-compatible vision model (e.g. NVIDIA NIM)."""
    import base64
    if isinstance(image_bytes, dict):
        image_bytes = image_bytes.get("image_bytes") or b""
    if not isinstance(image_bytes, (bytes, bytearray)) or not image_bytes:
        raise ValueError("No valid screen image bytes available for vision analysis.")
    base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
    api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
    chosen = model or select_model_for_task(prompt, task_type="vision")
    b64_img = base64.b64encode(bytes(image_bytes)).decode("ascii")
    payload = {
        "model": chosen,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_img}"}},
                ],
            }
        ],
        "temperature": temperature,
        "max_tokens": 1024,
    }
    def _call():
        with _make_openai_client(base_url, api_key) as client:
            r = client.post("/chat/completions", json=payload)
            r.raise_for_status()
            return r.json()
    data = _retry(_call, attempts=settings.ollama_retries, delay=settings.ollama_retry_delay)
    content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
    return content.strip(), data.get("model", chosen)


def list_models(provider: str | None = None) -> list[str]:
    """Return available model names for the active (or specified) backend."""
    active_prov = _active_provider(provider)
    if active_prov == "openai_compatible":
        base_url = _RUNTIME_LLM_CONFIG["openai_base_url"] or settings.openai_base_url
        api_key = _RUNTIME_LLM_CONFIG["openai_api_key"] or settings.openai_api_key
        try:
            with _make_openai_client(base_url, api_key) as client:
                r = client.get("/models")
                r.raise_for_status()
                ids = [m["id"] for m in r.json().get("data", []) if m.get("id")]
                if ids:
                    return sorted(ids)
        except Exception as exc:
            logger.debug("OpenAI-compatible /models lookup failed (%s); returning curated defaults", exc)
        if "nvidia.com" in base_url:
            return list(CURATED_NVIDIA_MODELS)
        return [active_model("main")]

    with _make_client() as client:
        r = client.get("/api/tags")
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]
