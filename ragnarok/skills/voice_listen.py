"""
ragnarok/skills/voice_listen.py
────────────────────────────────
Innovation #3 (Audio In): Transcribe live microphone input using OpenAI Whisper
running entirely locally.  No cloud API calls — all inference happens on device.

Flow:
  1. Record audio for `duration_sec` seconds via sounddevice.
  2. Pass audio buffer to faster-whisper (CTranslate2 backend) for transcription.
  3. Return the transcript string to the agent.

Fallback: if faster-whisper is not installed, attempts standard `whisper` package.

MANIFEST:
  name: voice_listen
  description: Record speech from the microphone and transcribe it to text using local Whisper.
  risk_level: medium  (accesses microphone)
"""

from __future__ import annotations

import io
import logging
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)
_WHISPER_CACHE: dict[str, Any] = {}
_WHISPER_LOCK = threading.Lock()

MANIFEST = SkillManifest(
    name="voice_listen",
    description=(
        "Record speech from the microphone for a specified duration and transcribe it to text "
        "using the local Whisper speech recognition model. Returns the spoken text."
    ),
    risk_level="medium",
    required_permissions=[],
    parameters={
        "duration_sec": {
            "type": "number",
            "description": "How many seconds of audio to record (default: 5, max: 60).",
        },
        "model_size": {
            "type": "string",
            "description": "Whisper model size: 'tiny', 'base', 'small', 'medium', 'large'. Default: 'base'.",
        },
        "language": {
            "type": "string",
            "description": "Expected language code, e.g. 'en', 'hi', 'fr'. Empty = auto-detect.",
        },
    },
    required=[],
)


def _record_audio_cli_fallback(duration_sec: float, sample_rate: int = 16000) -> "np.ndarray":
    """Record microphone audio on Linux using PipeWire (pw-record), Pulse (parecord), or ALSA (arecord)."""
    import numpy as np
    import soundfile as sf

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name

    try:
        secs = max(1, int(round(duration_sec)))
        if shutil.which("pw-record"):
            cmd = ["pw-record", "--rate", str(sample_rate), "--channels", "1", "--format", "s16", wav_path]
            try:
                subprocess.run(cmd, timeout=duration_sec, check=False, capture_output=True)
            except subprocess.TimeoutExpired:
                pass
        elif shutil.which("parecord"):
            cmd = ["parecord", "--rate", str(sample_rate), "--channels", "1", "--file-format=wav", wav_path]
            try:
                subprocess.run(cmd, timeout=duration_sec, check=False, capture_output=True)
            except subprocess.TimeoutExpired:
                pass
        elif shutil.which("arecord"):
            cmd = ["arecord", "-d", str(secs), "-f", "S16_LE", "-r", str(sample_rate), "-c", "1", wav_path]
            subprocess.run(cmd, timeout=duration_sec + 5, check=True, capture_output=True)
        else:
            raise RuntimeError(
                "Microphone input requires PortAudio (sudo apt install libportaudio2) or pw-record/arecord."
            )

        if not os.path.exists(wav_path) or os.path.getsize(wav_path) <= 44:
            raise RuntimeError("No audio captured from system microphone.")
        data, _ = sf.read(wav_path, dtype="float32")
        return np.asarray(data, dtype=np.float32).flatten()
    finally:
        try:
            os.unlink(wav_path)
        except Exception:
            pass


def _record_audio(duration_sec: float, sample_rate: int = 16000) -> "np.ndarray":
    """Record microphone audio for `duration_sec` seconds (sounddevice with PipeWire/ALSA fallback)."""
    try:
        import numpy as np
        import sounddevice as sd

        logger.info("Recording audio via sounddevice for %.1fs at %dHz...", duration_sec, sample_rate)
        audio = sd.rec(
            int(duration_sec * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
        )
        sd.wait()
        return audio.flatten()
    except (ImportError, OSError) as exc:
        logger.warning("sounddevice unavailable (%s); falling back to PipeWire/ALSA capture", exc)
        return _record_audio_cli_fallback(duration_sec, sample_rate=sample_rate)


def decode_audio_bytes(raw_bytes: bytes, sample_rate: int = 16000) -> "np.ndarray":
    """Decode WAV/WebM/OGG/MP3 bytes into mono float32 16kHz PCM using soundfile or PyAV."""
    import numpy as np

    try:
        import soundfile as sf
        data, sr = sf.read(io.BytesIO(raw_bytes), dtype="float32")
        arr = np.asarray(data, dtype=np.float32)
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        if sr == sample_rate:
            return arr.flatten()
    except Exception:
        pass

    import av
    container = av.open(io.BytesIO(raw_bytes))
    resampler = av.AudioResampler(format="flt", layout="mono", rate=sample_rate)
    chunks: list[np.ndarray] = []
    for frame in container.decode(audio=0):
        for resampled in resampler.resample(frame):
            arr = resampled.to_ndarray()
            chunks.append(arr.reshape(-1))
    if not chunks:
        raise ValueError("Decoded audio contains no samples.")
    return np.concatenate(chunks).astype(np.float32)


def transcribe_audio_bytes(
    raw_bytes: bytes,
    model_size: str = "base",
    language: str | None = None,
) -> str:
    """Decode uploaded audio bytes (WebM/WAV/OGG) and transcribe locally via Whisper."""
    audio = decode_audio_bytes(raw_bytes, sample_rate=16000)
    try:
        return _transcribe_faster_whisper(audio, 16000, model_size, language)
    except ImportError:
        return _transcribe_openai_whisper(audio, 16000, model_size, language)


_WHISPER_HALLUCINATIONS = frozenset({
    "thank you.", "thank you", "thanks for watching!", "thanks for watching.",
    "you", "bye.", "subtitles by the amara.org community", ".",
})


def is_virtual_mic(device_name: str) -> bool:
    """Filter out loopback/virtual microphone sinks during auto-selection."""
    low = (device_name or "").lower()
    return any(tok in low for tok in ("monitor of", "virtual", "stereo mix", "cable output", "blackhole"))


def _load_faster_whisper_model(model_size: str):
    """Load faster-whisper negotiating CTranslate2 supported compute types (CUDA -> CPU int8)."""
    from faster_whisper import WhisperModel
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            supported = ctranslate2.get_supported_compute_types("cuda")
            for ctype in ("float16", "int8_float16", "int8"):
                if ctype in supported:
                    try:
                        model = WhisperModel(model_size, device="cuda", compute_type=ctype)
                        logger.info("faster-whisper loaded on CUDA %s (%s)", ctype, model_size)
                        return model
                    except Exception as exc:
                        logger.warning("faster-whisper CUDA %s unavailable (%s)", ctype, exc)
    except Exception:
        pass
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    logger.info("faster-whisper loaded on CPU int8 (%s)", model_size)
    return model


def _transcribe_faster_whisper(
    audio: "np.ndarray",
    sample_rate: int,
    model_size: str,
    language: str | None,
) -> str:
    """Transcribe using faster-whisper (CTranslate2 — CUDA preferred, CPU int8 fallback)."""
    import numpy as np
    arr = audio.astype(np.float32)
    if arr.size == 0 or float(np.sqrt(np.mean(arr * arr))) < 0.0010:
        return ""

    with _WHISPER_LOCK:
        model = _WHISPER_CACHE.get(model_size)
        if model is None:
            model = _load_faster_whisper_model(model_size)
            _WHISPER_CACHE[model_size] = model
        try:
            segments, info = model.transcribe(
                arr,
                language=language or None,
                beam_size=1,
                vad_filter=True,
                vad_parameters={
                    "threshold": 0.25,
                    "min_speech_duration_ms": 120,
                    "min_silence_duration_ms": 400,
                },
            )
        except TypeError:
            try:
                segments, info = model.transcribe(
                    arr,
                    language=language or None,
                    beam_size=1,
                    vad_filter=True,
                )
            except TypeError:
                segments, info = model.transcribe(
                    arr,
                    language=language or None,
                    beam_size=1,
                )
        text = " ".join(seg.text.strip() for seg in segments).strip()
    if text.lower() in _WHISPER_HALLUCINATIONS:
        return ""
    logger.info("faster-whisper transcript: %r (lang=%s)", text[:80], info.language)
    return text


def _transcribe_openai_whisper(
    audio: "np.ndarray",
    sample_rate: int,
    model_size: str,
    language: str | None,
) -> str:
    """Transcribe using openai-whisper (fallback)."""
    import tempfile
    import numpy as np
    import whisper
    import soundfile as sf

    model = whisper.load_model(model_size)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        sf.write(f.name, audio.astype(np.float32), sample_rate)
        tmp_path = f.name

    opts: dict = {}
    if language:
        opts["language"] = language

    result = model.transcribe(tmp_path, **opts)
    import os
    try:
        os.unlink(tmp_path)
    except Exception:
        pass
    return result.get("text", "").strip()


def run(args: dict) -> str:
    """
    Skill entry point.

    Args:
        args: {
          "duration_sec": float (default 5, max 60),
          "model_size": str (default "base"),
          "language": str (default "" = auto)
        }

    Returns:
        Transcript string.
    """
    duration_sec = min(float(args.get("duration_sec", 5)), 60.0)
    model_size = str(args.get("model_size", "base")).strip() or "base"
    language = str(args.get("language", "")).strip() or None
    sample_rate = 16_000

    audio_path = args.get("audio_path")
    if audio_path:
        from pathlib import Path
        p = Path(str(audio_path).strip())
        if not p.exists():
            return f"Error: Audio file not found: {audio_path}"
        try:
            audio = decode_audio_bytes(p.read_bytes(), sample_rate=sample_rate)
        except Exception as exc:
            return f"Error reading audio file: {exc}"
    else:
        try:
            audio = _record_audio(duration_sec, sample_rate)
        except Exception as exc:
            return f"Audio recording failed: {exc}"

    # Try faster-whisper first, fall back to openai-whisper
    try:
        return _transcribe_faster_whisper(audio, sample_rate, model_size, language)
    except ImportError:
        logger.info("faster-whisper not installed, trying openai-whisper")
    except Exception as exc:
        logger.warning("faster-whisper failed: %s — trying openai-whisper", exc)

    try:
        return _transcribe_openai_whisper(audio, sample_rate, model_size, language)
    except ImportError:
        return (
            "Error: No Whisper backend found. Install one of:\n"
            "  pip install faster-whisper\n"
            "  pip install openai-whisper soundfile\n"
            "  pip install sounddevice"
        )
    except Exception as exc:
        return f"Transcription failed: {exc}"
