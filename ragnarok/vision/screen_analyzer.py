"""
ragnarok/vision/screen_analyzer.py
───────────────────────────────────
Multimodal vision processing for laptop screen sharing and desktop inspection.

Provides:
  - analyze_screen_frame(image_bytes, question, vision_model) -> dict[str, Any]
  - get_screen_metadata(image_bytes) -> dict[str, Any]
  - Fallback diagnostic when a local vision model is not yet pulled into Ollama.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import re
import time
from typing import Any

import httpx

from ragnarok.config import settings

logger = logging.getLogger(__name__)

# Preferred vision models in priority order
RECOMMENDED_VISION_MODELS = ["llava", "llama3.2-vision", "minicpm-v", "llava-phi3", "moondream"]

# 120s circuit breaker for failing cloud vision models (OpenUltron vision_mode.py parity)
_VISION_DOWN_UNTIL: dict[str, float] = {}
_VISION_COOLDOWN_SEC = 120.0


def _is_valid_image_bytes(data: bytes) -> bool:
    """Verify PNG/JPEG/WEBP magic bytes before shipping frames to any vision endpoint."""
    if not data or len(data) < 12:
        return False
    return (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    )


def _ollama_moondream_call(image_bytes: bytes, prompt: str, model: str = "moondream", timeout: float = 45.0) -> str:
    b64_img = base64.b64encode(image_bytes).decode("ascii")
    with httpx.Client(timeout=timeout) as client:
        r = client.post(
            f"{settings.ollama_url.rstrip('/')}/api/generate",
            json={"model": model, "prompt": prompt, "images": [b64_img], "stream": False},
        )
        r.raise_for_status()
        ans = (r.json().get("response") or "").strip()
        if not ans:
            r2 = client.post(
                f"{settings.ollama_url.rstrip('/')}/api/generate",
                json={"model": model, "prompt": "Describe this image in detail.", "images": [b64_img], "stream": False},
            )
            r2.raise_for_status()
            ans = (r2.json().get("response") or "").strip()
    return ans


def get_screen_metadata(image_bytes: bytes) -> dict[str, Any]:
    """Extract lightweight image metrics (dimensions, format, size) using PIL."""
    try:
        from PIL import Image
        with Image.open(io.BytesIO(image_bytes)) as img:
            return {
                "width": img.width,
                "height": img.height,
                "format": img.format or "PNG",
                "mode": img.mode,
                "size_bytes": len(image_bytes),
            }
    except Exception as exc:
        logger.debug("PIL inspection error: %s", exc)
        return {
            "width": 0,
            "height": 0,
            "format": "UNKNOWN",
            "mode": "RGB",
            "size_bytes": len(image_bytes),
        }


def analyze_screen_frame(
    image_bytes: bytes,
    question: str = "",
    vision_model: str = "llava",
    local_only: bool = False,
) -> dict[str, Any]:
    """
    Analyze a screen frame (PNG/JPEG/WEBP bytes).
    Uses cloud vision (with 120s per-model circuit breaker) when `openai_compatible`
    is active and `local_only=False`; falls back cleanly to local Ollama vision.
    """
    t0 = time.perf_counter()
    prompt = question.strip() or "Describe what you see on this shared laptop screen in detail. If there is code, text, or errors, summarize them clearly."
    model = vision_model.strip() or "llava"
    meta = get_screen_metadata(image_bytes)

    if not _is_valid_image_bytes(image_bytes):
        return {
            "answer": "Invalid or empty image frame (expected PNG/JPEG/WEBP).",
            "model": model,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "metadata": meta,
            "status": "error",
        }

    from ragnarok import llm  # late import

    # Explicit local moondream request (or local_only privacy mode)
    if local_only and model.lower().startswith("moondream"):
        try:
            ans = _ollama_moondream_call(image_bytes, prompt, model=model, timeout=60.0)
            return {
                "answer": ans or "No response from moondream.",
                "model": f"{model} (local Ollama)",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "metadata": meta,
                "status": "success",
            }
        except Exception as exc:
            return {
                "answer": f"Local moondream error: {exc}",
                "model": model,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "metadata": meta,
                "status": "error",
            }

    if not local_only and llm._active_provider() == "openai_compatible":
        chosen_model = (
            model
            if model not in ("llava", "minicpm-v", "llama3.2-vision", "moondream", "")
            else llm.select_model_for_task(prompt, task_type="vision")
        )
        fallback_vlm = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
        candidates = [chosen_model] + ([fallback_vlm] if chosen_model != fallback_vlm else [])
        now = time.time()
        last_exc: Exception | None = None

        for cand in candidates:
            if _VISION_DOWN_UNTIL.get(cand, 0.0) > now:
                continue
            try:
                answer, used_model = llm.vision_chat(image_bytes, prompt, model=cand)
                return {
                    "answer": answer,
                    "model": used_model,
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    "metadata": meta,
                    "status": "success",
                }
            except Exception as exc:
                last_exc = exc
                _VISION_DOWN_UNTIL[cand] = time.time() + _VISION_COOLDOWN_SEC
                logger.warning("Cloud vision '%s' failed (%s); circuit open %ds", cand, exc, int(_VISION_COOLDOWN_SEC))

        # Final automatic fallback: local Ollama moondream
        try:
            ans = _ollama_moondream_call(image_bytes, prompt, model="moondream", timeout=45.0)
            if ans:
                return {
                    "answer": ans,
                    "model": "moondream (local Ollama fallback)",
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    "metadata": meta,
                    "status": "success",
                }
        except Exception as local_exc:
            logger.debug("Local Ollama moondream fallback unavailable: %s", local_exc)

        return {
            "answer": f"Vision analysis error: {last_exc or 'All vision backends unavailable.'}",
            "model": chosen_model,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "metadata": meta,
            "status": "error",
        }

    # Explicit moondream call when on Ollama provider
    if model.lower().startswith("moondream"):
        try:
            ans = _ollama_moondream_call(image_bytes, prompt, model=model, timeout=60.0)
            return {
                "answer": ans or "No response from moondream.",
                "model": f"{model} (local Ollama)",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "metadata": meta,
                "status": "success",
            }
        except Exception as exc:
            return {
                "answer": f"Local moondream error: {exc}",
                "model": model,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "metadata": meta,
                "status": "error",
            }

    b64_image = base64.b64encode(image_bytes).decode("ascii")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
                "images": [b64_image],
            }
        ],
        "stream": False,
        "options": {"temperature": 0.2},
    }

    try:
        with httpx.Client(base_url=settings.ollama_url, timeout=90.0) as client:
            r = client.post("/api/chat", json=payload)
            r.raise_for_status()
            data = r.json()
            answer = data.get("message", {}).get("content", "").strip()
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "answer": answer,
                "model": data.get("model", model),
                "latency_ms": round(latency_ms, 1),
                "metadata": meta,
                "status": "success",
            }
    except httpx.HTTPStatusError as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        err_text = exc.response.text.lower()
        if exc.response.status_code == 400 and ("not found" in err_text or "does not exist" in err_text or "try pulling" in err_text):
            # Model not pulled in Ollama
            missing_msg = (
                f"Vision model '{model}' is not currently pulled in local Ollama.\n\n"
                f"To enable full AI screen vision, open your terminal and run:\n"
                f"  ollama pull {model}\n\n"
                f"Screen Frame Captured: {meta.get('width')}x{meta.get('height')} px ({meta.get('size_bytes', 0):,} bytes)."
            )
            return {
                "answer": missing_msg,
                "model": model,
                "latency_ms": round(latency_ms, 1),
                "metadata": meta,
                "status": "model_missing",
            }
        logger.error("Ollama vision call failed with HTTP %d: %s", exc.response.status_code, exc.response.text)
        return {
            "answer": f"Vision analysis failed (HTTP {exc.response.status_code}): {exc.response.text}",
            "model": model,
            "latency_ms": round(latency_ms, 1),
            "metadata": meta,
            "status": "error",
        }
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        logger.error("Vision call exception: %s", exc)
        return {
            "answer": f"Unable to reach local Ollama vision endpoint: {exc}",
            "model": model,
            "latency_ms": round(latency_ms, 1),
            "metadata": meta,
            "status": "error",
        }


def analyze_screen_and_suggest_actions(
    image_bytes: bytes,
    user_goal: str = "",
    vision_model: str = "",
) -> dict[str, Any]:
    """
    Inspect the shared screen to extract live context (app, URL, content) and
    propose concrete actionable suggestions that can be executed via web_agent.
    """
    goal_line = f"User goal: {user_goal.strip()}\n" if user_goal.strip() else ""
    prompt = (
        f"{goal_line}"
        "Analyze this shared screen image and respond ONLY with valid JSON:\n"
        "{\n"
        '  "context_summary": "<2-3 sentences describing what app/site/video/code is open and happening>",\n'
        '  "detected_url": "<URL if visible on screen, or empty string>",\n'
        '  "suggestions": [\n'
        '    "<short actionable next step 1 (e.g. Play the first video / Like & Subscribe / Fix error)>",\n'
        '    "<short actionable next step 2>",\n'
        '    "<short actionable next step 3>"\n'
        "  ],\n"
        '  "recommended_web_task": "<single executable browser instruction if user wants action, or empty string>"\n'
        "}"
    )
    res = analyze_screen_frame(image_bytes, question=prompt, vision_model=vision_model or "llava")
    raw = str(res.get("answer", "")).strip()

    parsed: dict[str, Any] = {}
    if raw:
        candidate = raw
        if "```" in raw:
            for part in raw.split("```"):
                if "{" in part:
                    candidate = part.strip().lstrip("json").strip()
                    break
        try:
            parsed = json.loads(candidate)
        except Exception:
            m = re.search(r"\{.*\}", raw, re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                except Exception:
                    parsed = {}

    return {
        "status": res.get("status", "error"),
        "model": res.get("model", ""),
        "latency_ms": res.get("latency_ms", 0.0),
        "context_summary": str(parsed.get("context_summary") or raw),
        "detected_url": str(parsed.get("detected_url") or ""),
        "suggestions": list(parsed.get("suggestions") or []),
        "recommended_web_task": str(parsed.get("recommended_web_task") or ""),
        "metadata": res.get("metadata", {}),
    }
