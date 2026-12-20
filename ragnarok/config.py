"""
ragnarok/config.py
──────────────────
Loads config.toml from the project root and exposes a typed Settings object.
All model names, paths, and limits are read from there — never hardcoded.
"""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path
from functools import lru_cache
from typing import Any

# Resolve config.toml relative to this file's grandparent (project root)
_PROJECT_ROOT = Path(__file__).parent.parent
_CONFIG_PATH = _PROJECT_ROOT / "config.toml"
_DOTENV_PATH = _PROJECT_ROOT / ".env"


def _load_dotenv() -> None:
    """Load key=value pairs from .env at project root (skipped under pytest unless forced)."""
    if "pytest" in sys.modules or os.environ.get("RAGNAROK_IGNORE_DOTENV") == "1":
        return
    if not _DOTENV_PATH.exists():
        return
    try:
        for raw_line in _DOTENV_PATH.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, val)
    except Exception:
        pass


_load_dotenv()


@lru_cache(maxsize=1)
def _load_raw() -> dict[str, Any]:
    """Read and parse config.toml once, then cache it."""
    with open(_CONFIG_PATH, "rb") as f:
        return tomllib.load(f)


class Settings:
    """Typed access to config.toml sections."""

    def __init__(self) -> None:
        self._raw = _load_raw()

    # ── Ollama ─────────────────────────────────────────────────────────────────
    @property
    def ollama_url(self) -> str:
        return self._raw["ollama"]["base_url"]

    @property
    def ollama_timeout(self) -> float:
        return float(self._raw["ollama"]["timeout_seconds"])

    @property
    def ollama_retries(self) -> int:
        return int(self._raw["ollama"]["retry_attempts"])

    @property
    def ollama_retry_delay(self) -> float:
        return float(self._raw["ollama"]["retry_delay_sec"])

    @property
    def ollama_keep_alive(self) -> int | str:
        """How long Ollama keeps models & KV cache loaded (`-1` = until assistant closes)."""
        raw = os.environ.get("RAGNAROK_OLLAMA_KEEP_ALIVE")
        if raw is not None:
            raw = raw.strip()
            if raw.lstrip("-").isdigit():
                return int(raw)
            return raw
        val = self._raw.get("ollama", {}).get("keep_alive", -1)
        if isinstance(val, (int, float)):
            return int(val)
        s = str(val).strip()
        return int(s) if s.lstrip("-").isdigit() else s

    # ── Models ─────────────────────────────────────────────────────────────────
    @property
    def model_small(self) -> str:
        return os.environ.get("RAGNAROK_MODEL_SMALL", self._raw["models"]["chat_small"])

    @property
    def model_main(self) -> str:
        return os.environ.get("RAGNAROK_MODEL_MAIN", self._raw["models"]["chat_main"])

    @property
    def model_embed(self) -> str:
        return os.environ.get("RAGNAROK_MODEL_EMBED", self._raw["models"]["embed"])

    @property
    def model_code(self) -> str:
        return os.environ.get("RAGNAROK_MODEL_CODE", self._raw.get("models", {}).get("chat_code", self.model_main))

    @property
    def model_vision(self) -> str:
        return os.environ.get(
            "RAGNAROK_MODEL_VISION",
            self._raw.get("models", {}).get("chat_vision", self._raw.get("vision", {}).get("default_vision_model", "llava")),
        )

    # ── Multi-Provider LLM & Routing ───────────────────────────────────────────
    @property
    def llm_provider(self) -> str:
        return os.environ.get("RAGNAROK_LLM_PROVIDER", self._raw.get("llm", {}).get("provider", "ollama"))

    @property
    def openai_base_url(self) -> str:
        return os.environ.get("RAGNAROK_OPENAI_BASE_URL", self._raw.get("llm", {}).get("openai_base_url", "http://localhost:1234/v1"))

    @property
    def openai_api_key(self) -> str:
        env_name = self._raw.get("llm", {}).get("openai_api_key_env", "RAGNAROK_LLM_API_KEY")
        return os.environ.get(env_name, "")

    @property
    def allow_cloud_fallback(self) -> bool:
        return bool(self._raw.get("llm", {}).get("allow_cloud_fallback", False))

    @property
    def mask_pii_for_cloud(self) -> bool:
        return bool(self._raw.get("llm", {}).get("mask_pii_for_cloud", True))

    @property
    def smart_routing(self) -> bool:
        return bool(self._raw.get("llm", {}).get("smart_routing", True))

    # ── Agent ──────────────────────────────────────────────────────────────────
    @property
    def max_steps(self) -> int:
        return int(self._raw["agent"]["max_steps"])

    @property
    def history_turns(self) -> int:
        return int(self._raw["agent"]["history_turns"])

    @property
    def memory_budget_chars(self) -> int:
        return int(self._raw["agent"]["memory_budget_chars"])

    @property
    def log_dir(self) -> Path:
        return _PROJECT_ROOT / self._raw["agent"]["log_dir"]

    @property
    def reasoning_harness(self) -> bool:
        env_val = os.environ.get("RAGNAROK_REASONING_HARNESS")
        if env_val is not None:
            return env_val.strip().lower() in ("1", "true", "yes", "on")
        return bool(self._raw.get("agent", {}).get("reasoning_harness", True))

    # ── Paths ──────────────────────────────────────────────────────────────────
    def _resolve_path(self, raw_value: str) -> Path:
        data_root = os.environ.get("RAGNAROK_DATA_DIR")
        p = Path(raw_value)
        if p.is_absolute():
            return p
        if data_root:
            return Path(data_root) / p
        return _PROJECT_ROOT / p

    @property
    def db_dir(self) -> Path:
        return self._resolve_path(self._raw["paths"]["db_dir"])

    @property
    def data_dir(self) -> Path:
        raw = self._raw["paths"].get("data_dir", self._raw["paths"].get("data_knowledge", "data"))
        return self._resolve_path(raw)

    @property
    def inbox_dir(self) -> Path:
        return self._resolve_path(self._raw["paths"]["data_inbox"])

    @property
    def processed_dir(self) -> Path:
        return self._resolve_path(self._raw["paths"]["data_processed"])

    @property
    def knowledge_dir(self) -> Path:
        return self._resolve_path(self._raw["paths"]["data_knowledge"])

    @property
    def allowed_folders(self) -> list[Path]:
        return [
            self._resolve_path(f)
            for f in self._raw["paths"]["allowed_folders"]
        ]


    # ── Memory ─────────────────────────────────────────────────────────────────
    @property
    def recall_top_k(self) -> int:
        return int(self._raw["memory"]["recall_top_k"])

    @property
    def recency_boost_weight(self) -> float:
        return float(self._raw["memory"]["recency_boost_weight"])

    @property
    def forget_threshold(self) -> float:
        return float(self._raw["memory"]["forget_threshold"])

    @property
    def consolidation_interval_sec(self) -> int:
        return int(self._raw["memory"]["consolidation_interval_sec"])

    @property
    def dedup_threshold(self) -> float:
        return float(self._raw.get("memory", {}).get("dedup_threshold", 0.90))

    # ── Safety & Permissions ───────────────────────────────────────────────────
    @property
    def default_risk_level(self) -> str:
        return self._raw.get("safety", {}).get("default_risk_level", "low")

    @property
    def approval_timeout_sec(self) -> float:
        return float(self._raw.get("safety", {}).get("approval_timeout_sec", 60.0))

    @property
    def mcp_hub_config(self) -> dict[str, Any]:
        return dict(self._raw.get("mcp_hub", {}))

    @property
    def auto_approve(self) -> bool:
        env_val = os.environ.get("RAGNAROK_AUTO_APPROVE")
        if env_val is not None:
            return env_val.strip().lower() in ("1", "true", "yes", "on")
        return bool(self._raw.get("safety", {}).get("auto_approve", False))

    @property
    def active_role(self) -> str:
        return self._raw.get("permissions", {}).get("active_role", "operator")

    @property
    def roles_config(self) -> dict[str, Any]:
        return self._raw.get("permissions", {}).get("roles", {})

    # ── Metrics ────────────────────────────────────────────────────────────────
    @property
    def max_recall_latency_ms(self) -> float:
        return float(self._raw["metrics"]["max_recall_latency_ms"])

    # ── Triggers (Phase 6) ─────────────────────────────────────────────────────
    @property
    def daily_brief_time(self) -> str:
        return self._raw.get("scheduler", {}).get("daily_brief_time", "08:00")

    # ── RAG, Code Interpreter, Channels, Email & Desktop ──────────────────────
    @property
    def rag_config(self) -> dict[str, Any]:
        return self._raw.get("rag", {})

    @property
    def code_interpreter_config(self) -> dict[str, Any]:
        return self._raw.get("code_interpreter", {})

    @property
    def channels_config(self) -> dict[str, Any]:
        return self._raw.get("channels", {})

    @property
    def email_config(self) -> dict[str, Any]:
        return self._raw.get("email", {})

    @property
    def desktop_config(self) -> dict[str, Any]:
        return self._raw.get("desktop", {})



# Convenience singleton
settings = Settings()
