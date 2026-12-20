"""
ragnarok/onboarding.py
──────────────────────
First-Run Hardware Probe & Onboarding Readiness Checker.

Inspects local RAM, CPU cores, GPU presence, Ollama connectivity, pulled
models, and ensures portable data directories exist.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from typing import Any

import psutil

from ragnarok import llm
from ragnarok.config import settings


def detect_gpu_info() -> dict[str, Any]:
    """Detect NVIDIA GPU via nvidia-smi if present (zero hard dependencies)."""
    if not shutil.which("nvidia-smi"):
        return {"has_nvidia_gpu": False, "gpu_name": None, "vram_mb": 0}
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=3,
        ).strip()
        if out:
            line = out.splitlines()[0]
            parts = [p.strip() for p in line.split(",")]
            return {
                "has_nvidia_gpu": True,
                "gpu_name": parts[0],
                "vram_mb": int(float(parts[1])) if len(parts) > 1 else 0,
            }
    except Exception:
        pass
    return {"has_nvidia_gpu": False, "gpu_name": None, "vram_mb": 0}


def recommend_models(ram_gb: float, vram_mb: int) -> dict[str, str]:
    """Recommend appropriate local Ollama models for the host's memory budget."""
    budget_gb = max(ram_gb * 0.5, vram_mb / 1024.0)
    if budget_gb >= 12.0:
        return {
            "tier": "high",
            "chat_main": "qwen2.5:14b",
            "chat_small": "gemma3:4b",
            "chat_code": "qwen2.5-coder:7b",
            "chat_vision": "llama3.2-vision",
            "embed": "nomic-embed-text",
        }
    if budget_gb >= 6.0:
        return {
            "tier": "balanced",
            "chat_main": "gemma3:4b",
            "chat_small": "llama3.2:3b",
            "chat_code": "qwen2.5-coder:3b",
            "chat_vision": "llava",
            "embed": "nomic-embed-text",
        }
    return {
        "tier": "compact",
        "chat_main": "llama3.2:1b",
        "chat_small": "llama3.2:1b",
        "chat_code": "qwen2.5-coder:1.5b",
        "chat_vision": "moondream",
        "embed": "nomic-embed-text",
    }


def ensure_directories() -> list[str]:
    """Create all configured local storage directories if missing."""
    created: list[str] = []
    for d in (
        settings.db_dir,
        settings.inbox_dir,
        settings.processed_dir,
        settings.knowledge_dir,
        settings.log_dir,
    ):
        if not d.exists():
            d.mkdir(parents=True, exist_ok=True)
            created.append(str(d))
    return created


def get_onboarding_status() -> dict[str, Any]:
    """Return full system readiness report for the UI First-Run Wizard."""
    ensure_directories()
    mem = psutil.virtual_memory()
    ram_total_gb = round(mem.total / (1024 ** 3), 2)
    gpu = detect_gpu_info()

    ollama_alive = False
    pulled_models: list[str] = []
    try:
        ollama_alive = llm.is_ollama_alive()
        if ollama_alive:
            pulled_models = llm.list_models()
    except Exception:
        ollama_alive = False

    rec = recommend_models(ram_total_gb, gpu["vram_mb"])
    return {
        "platform": platform.system(),
        "python_version": platform.python_version(),
        "cpu_cores": os.cpu_count() or 1,
        "ram_total_gb": ram_total_gb,
        "gpu": gpu,
        "ollama_alive": ollama_alive,
        "ollama_url": settings.ollama_url,
        "pulled_models": pulled_models,
        "recommended_models": rec,
        "active_provider": llm.get_provider_status(),
        "paths": {
            "db_dir": str(settings.db_dir),
            "knowledge_dir": str(settings.knowledge_dir),
            "inbox_dir": str(settings.inbox_dir),
        },
    }
