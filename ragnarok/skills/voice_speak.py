"""
ragnarok/skills/voice_speak.py
───────────────────────────────
Cross-platform TTS discovery chain (OpenUltron parity, post-pyttsx3 removal):
  1. Kokoro neural TTS (if installed, cached LRU)
  2. Edge Neural TTS (optional, with automatic Devanagari / Hinglish routing)
  3. Piper offline ONNX TTS CLI (when `piper` + `.onnx` model are available)
  4. OS native speech CLI fallback (`spd-say`, `espeak-ng`, `say`, PowerShell SAPI)
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import re
import shutil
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
        "Convert text to speech and play it aloud using local/neural TTS discovery "
        "(Kokoro -> Edge TTS -> Piper -> OS speech fallback)."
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
            "description": "Path to a Piper ONNX voice model file (.onnx), optional.",
        },
    },
    required=["text"],
)

_MAX_TEXT_LEN = 2000
_TTS_LOCK = threading.Lock()

_HINGLISH_WORDS = frozenset(
    "hai hain tha thi nahi nahin kya kyun kyon haan aur toh bhi abhi kuch koi baat kar karo "
    "karna karenge karunga raha rahi rahe gaya gayi bolo batao theek thik accha acha aap tum "
    "mujhe aapka aapki aapko kaise kaisa kab kahan yeh woh mein ka ki ke ko se ne lekin "
    "kyunki bahut zyada thoda thodi chahiye sakta sakte hoga hogi baad pehle aaj kal".split()
)


def is_hindi_or_hinglish(text: str) -> bool:
    """Detect Devanagari script or Hinglish Latin text for proper voice routing."""
    if re.search(r"[\u0900-\u097f]", text or ""):
        return True
    words = re.findall(r"[a-z]+", (text or "").lower())
    hits = sum(w in _HINGLISH_WORDS for w in words)
    return hits >= 2 and hits >= 0.25 * max(1, len(words))


def _speak_piper(text: str, voice_model: str) -> str:
    """Synthesize speech via Piper TTS CLI and play it."""
    import sounddevice as sd
    import soundfile as sf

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

        data, sr = sf.read(tmp_path, dtype="float32")
        sd.play(data, samplerate=sr)
        sd.wait()
        return f"[Spoken via Piper TTS model: {Path(voice_model).name}]"
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def _check_piper_available(voice_model: str) -> bool:
    if not shutil.which("piper"):
        return False
    return bool(voice_model) and Path(voice_model).exists()


def _speak_edge_tts(text: str) -> str | None:
    """Optional Edge Neural TTS fallback (auto-routes Hindi/Hinglish text)."""
    try:
        import edge_tts
        import sounddevice as sd
        import soundfile as sf
    except ImportError:
        return None

    voice = (
        os.environ.get("RAGNAROK_HINDI_VOICE", "hi-IN-SwaraNeural")
        if is_hindi_or_hinglish(text)
        else os.environ.get("RAGNAROK_EDGE_VOICE", "en-US-AriaNeural")
    )

    async def _grab() -> bytes:
        buf = bytearray()
        async for chunk in edge_tts.Communicate(text, voice).stream():
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
        return bytes(buf)

    audio_bytes = asyncio.run(_grab())
    data, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32")
    sd.play(data, samplerate=sr)
    sd.wait()
    return f"[Spoken via Edge TTS: {voice}]"


def _speak_os_cli(text: str) -> str | None:
    """Last-resort offline OS speech CLI (no Python extra required)."""
    if sys.platform == "darwin" and shutil.which("say"):
        subprocess.run(["say", text], timeout=60, check=True)
        return "[Spoken via macOS say]"
    if sys.platform.startswith("linux"):
        for tool in ("spd-say", "espeak-ng", "espeak"):
            exe = shutil.which(tool)
            if exe:
                subprocess.run([exe, text], timeout=60, check=True)
                return f"[Spoken via {tool}]"
    return None


def run(args: dict) -> str:
    text = str(args.get("text", "")).strip()
    if not text:
        return "ERROR: 'text' parameter is required."
    if len(text) > _MAX_TEXT_LEN:
        text = text[:_MAX_TEXT_LEN] + "..."
        logger.warning("voice_speak: text truncated to %d chars", _MAX_TEXT_LEN)

    voice_model = str(args.get("voice_model") or os.environ.get("RAGNAROK_PIPER_MODEL", "")).strip()

    with _TTS_LOCK:
        # 1. Explicit Piper model when available
        if _check_piper_available(voice_model):
            try:
                return _speak_piper(text, voice_model)
            except Exception as exc:
                logger.warning("Piper TTS failed: %s", exc)

        # 2. Kokoro cached neural TTS (via streaming_voice LRU)
        try:
            from ragnarok.skills.streaming_voice import _play_audio_interruptible, _synthesize_kokoro
            wav = _synthesize_kokoro(text)
            if wav:
                stop = threading.Event()
                _play_audio_interruptible(wav, stop)
                return "[Spoken via Kokoro neural TTS]"
        except Exception as exc:
            logger.debug("Kokoro TTS unavailable: %s", exc)

        # 3. Edge Neural TTS (if installed)
        try:
            edge_res = _speak_edge_tts(text)
            if edge_res:
                return edge_res
        except Exception as exc:
            logger.debug("Edge TTS failed: %s", exc)

        # 4. OS native speech CLI fallback
        try:
            cli_res = _speak_os_cli(text)
            if cli_res:
                return cli_res
        except Exception as exc:
            logger.debug("OS TTS fallback failed: %s", exc)

    return (
        "TTS unavailable on server: no local TTS backend found "
        "(browser speechSynthesis handles voice output in the Web UI). "
        "Install kokoro, edge-tts, piper-tts, or espeak-ng for server-side audio."
    )
