"""
ragnarok/skills/voice_speak.py
───────────────────────────────
Innovation #3 (Audio Out): Convert text to speech using Piper TTS — a
fast, offline, neural text-to-speech system that runs entirely on CPU.

Piper is developed by Rhasspy and produces high-quality, natural-sounding
voices from ONNX models. No internet connection required.

Flow:
  1. Call `piper` CLI subprocess (must be installed and on PATH).
  2. Pass text via stdin, receive WAV audio via stdout.
  3. Play the WAV through the default audio output device using sounddevice.

Alternatively, if `piper` CLI is not available, returns a clear setup message
(the web UI speaks via browser `window.speechSynthesis` female voice).

MANIFEST:
  name: voice_speak
  description: Speak text aloud using Piper TTS (offline neural TTS).
  risk_level: low
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

MANIFEST = SkillManifest(
    name="voice_speak",
    description=(
        "Convert text to speech and play it aloud using Piper TTS "
        "(offline neural ONNX TTS). No internet connection is required."
    ),
    risk_level="low",
    required_permissions=[],
    parameters={
        "text": {
            "type": "string",
            "description": "The text to speak aloud.",
        },
        "voice_model": {
            "type": "string",
            "description": "Path to a Piper ONNX voice model file (.onnx).",
        },
    },
    required=["text"],
)

# Max characters to prevent runaway TTS
_MAX_TEXT_LEN = 2000
# Serialize TTS playback across worker threads
_TTS_LOCK = threading.Lock()


def _speak_piper(text: str, voice_model: str) -> str:
    """Synthesize speech via Piper TTS CLI and play it."""
    try:
        import sounddevice as sd
        import soundfile as sf
    except ImportError:
        raise RuntimeError("sounddevice and soundfile required: pip install sounddevice soundfile")

    # Write to a temp WAV file
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        cmd = ["piper", "--model", voice_model, "--output_file", tmp_path]
        result = subprocess.run(
            cmd,
            input=text.encode("utf-8"),
            capture_output=True,
            timeout=60,
        )
        if result.returncode != 0:
            err = result.stderr.decode("utf-8", errors="replace")
            raise RuntimeError(f"Piper exited {result.returncode}: {err}")

        # Play audio
        data, sr = sf.read(tmp_path, dtype="float32")
        sd.play(data, samplerate=sr)
        sd.wait()
        return f"[Spoken via Piper TTS model: {Path(voice_model).name}]"
    finally:
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except Exception:
            pass


def _check_piper_available(voice_model: str) -> bool:
    """Return True if `piper` is on PATH and the model file exists."""
    import shutil
    if not shutil.which("piper"):
        return False
    return bool(voice_model) and Path(voice_model).exists()


def run(args: dict) -> str:
    """
    Skill entry point.

    Args:
        args: {
          "text": str (required),
          "voice_model": str (path to .onnx, optional)
        }

    Returns:
        Status string confirming speech was played.
    """
    text = str(args.get("text", "")).strip()
    if not text:
        return "ERROR: 'text' parameter is required."
    if len(text) > _MAX_TEXT_LEN:
        text = text[:_MAX_TEXT_LEN] + "..."
        logger.warning("voice_speak: text truncated to %d chars", _MAX_TEXT_LEN)

    voice_model = str(args.get("voice_model", "")).strip()

    # Use Piper TTS if CLI + ONNX model are available
    if _check_piper_available(voice_model):
        try:
            with _TTS_LOCK:
                return _speak_piper(text, voice_model)
        except Exception as exc:
            return f"TTS unavailable: Piper TTS failed ({exc})."

    return (
        "TTS unavailable on server: Piper TTS is not configured "
        "(browser speechSynthesis handles voice output in the Web UI). "
        "To enable server-side offline TTS, install Piper TTS: https://github.com/rhasspy/piper"
    )
