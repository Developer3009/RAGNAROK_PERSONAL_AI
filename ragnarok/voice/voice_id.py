"""
ragnarok/voice/voice_id.py
──────────────────────────
Local cross-platform speaker verification (Voice ID) for Ragnarok.

Adapted from OpenUltron's voice_id.py:
  - Pure NumPy 80-band Kaldi log-mel filterbanks (no librosa/torchaudio needed).
  - WeSpeaker ResNet34-LM ONNX model run on CPU via onnxruntime (already installed).
  - Pinned SHA-256 verification on download & cached model load.
  - 3-phrase enrollment producing a unit-normalized speaker embedding.
  - 0.8s RMS active-speech duration gate so short confirmations ("yes", "stop")
    aren't falsely rejected — with strict mode available for risky approvals.
  - Fails open if model or voiceprint isn't configured yet.
"""

from __future__ import annotations

import hashlib
import logging
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from ragnarok.config import settings

logger = logging.getLogger(__name__)

DIR = settings.db_dir / "voiceid"
MODEL_PATH = DIR / "voxceleb_resnet34_LM.onnx"
VOICEPRINT_PATH = DIR / "owner.npy"

THRESHOLD = float(os.environ.get("RAGNAROK_VOICE_ID_THRESHOLD", "0.30"))
MIN_SPEECH_SECONDS = 0.8
SAMPLE_RATE = 16_000

ENROLLMENT_LINES = [
    "Ragnarok, what is on my schedule today?",
    "Ragnarok, summarize my latest notes and open the workspace.",
    "Ragnarok, set a reminder for ten minutes and check system status.",
]

MODEL_URL = (
    "https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM"
    "/resolve/main/voxceleb_resnet34_LM.onnx"
)
MODEL_SHA256 = "7bb2f06e9df17cdf1ef14ee8a15ab08ed28e8d0ef5054ee135741560df2ec068"


@lru_cache(maxsize=1)
def _mel_bank() -> np.ndarray:
    """Kaldi 80 triangular mel filters over 256 FFT bins (20 Hz to 8 kHz)."""
    def mel(f):
        return 1127.0 * np.log(1.0 + np.asarray(f) / 700.0)

    edges = np.linspace(mel(20.0), mel(SAMPLE_RATE / 2), 82)
    bins = mel(np.arange(256) * SAMPLE_RATE / 512)
    lo, mid, hi = edges[:-2, None], edges[1:-1, None], edges[2:, None]
    up = (bins - lo) / (mid - lo)
    down = (hi - bins) / (hi - mid)
    return np.maximum(0.0, np.minimum(up, down))


def fbank(audio: np.ndarray) -> np.ndarray:
    """Compute mean-normalized (frames, 80) log-mel filterbank features."""
    x = np.asarray(audio, dtype=np.float64).flatten() * 32768.0
    if len(x) < 400:
        x = np.pad(x, (0, 400 - len(x)))
    n = 1 + (len(x) - 400) // 160
    frames = x[np.arange(400)[None, :] + 160 * np.arange(n)[:, None]].copy()
    frames -= frames.mean(axis=1, keepdims=True)
    frames[:, 1:] -= 0.97 * frames[:, :-1].copy()
    frames[:, 0] *= 0.03
    window = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(400) / 399)) ** 0.85
    power = np.abs(np.fft.rfft(frames * window, 512)) ** 2
    feats = np.log(np.maximum(power[:, :256] @ _mel_bank().T, 1.19e-7))
    return (feats - feats.mean(axis=0)).astype(np.float32)


def ensure_model() -> bool:
    """Verify pinned SHA-256 of cached ONNX model, downloading if missing."""
    import httpx

    try:
        if MODEL_PATH.exists():
            if hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest() == MODEL_SHA256:
                return True
            logger.warning("Voice ID cached model checksum mismatch; re-downloading.")
            MODEL_PATH.unlink(missing_ok=True)

        DIR.mkdir(parents=True, exist_ok=True)
        tmp = MODEL_PATH.with_suffix(".part")
        with httpx.Client(follow_redirects=True, timeout=120.0) as client:
            r = client.get(MODEL_URL)
            r.raise_for_status()
            tmp.write_bytes(r.content)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != MODEL_SHA256:
            tmp.unlink(missing_ok=True)
            logger.warning("Voice ID downloaded model failed SHA-256 check.")
            return False
        tmp.replace(MODEL_PATH)
        return True
    except Exception as exc:
        logger.warning("Voice ID model unavailable: %s", exc)
        return False


@lru_cache(maxsize=1)
def _session():
    import onnxruntime as ort
    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def embed(audio: np.ndarray) -> np.ndarray:
    """Compute unit-normalized 256-dim speaker embedding for 16 kHz float audio."""
    out = _session().run(None, {"feats": fbank(audio)[None]})[0][0]
    norm = float(np.linalg.norm(out)) or 1.0
    return out / norm


def enroll(clips: list[np.ndarray]) -> None:
    """Save averaged owner voiceprint from enrollment clips."""
    if not clips:
        raise ValueError("At least one audio clip is required for enrollment.")
    mean = np.mean([embed(c) for c in clips], axis=0)
    DIR.mkdir(parents=True, exist_ok=True)
    norm = float(np.linalg.norm(mean)) or 1.0
    np.save(VOICEPRINT_PATH, mean / norm)
    _owner.cache_clear()


def forget() -> bool:
    had = VOICEPRINT_PATH.exists()
    VOICEPRINT_PATH.unlink(missing_ok=True)
    _owner.cache_clear()
    return had


@lru_cache(maxsize=1)
def _owner() -> np.ndarray | None:
    if VOICEPRINT_PATH.exists():
        return np.load(VOICEPRINT_PATH)
    return None


def active() -> bool:
    return MODEL_PATH.exists() and _owner() is not None


def speech_seconds(audio: np.ndarray) -> float:
    """Estimate active speech duration using 20 ms RMS frames."""
    arr = np.asarray(audio, dtype=np.float64).flatten()
    frames_n = len(arr) // 320
    if frames_n <= 0:
        return 0.0
    frames = arr[: frames_n * 320].reshape(-1, 320)
    rms = np.sqrt((frames ** 2).mean(axis=1))
    peak = float(rms.max())
    return float((rms > 0.15 * peak).sum() * 0.02) if peak > 0 else 0.0


def score(audio: np.ndarray) -> float | None:
    """Cosine similarity against owner voiceprint (-1..1), or None if unjudgeable."""
    owner_vec = _owner()
    if not MODEL_PATH.exists() or owner_vec is None or speech_seconds(audio) < MIN_SPEECH_SECONDS:
        return None
    return float(embed(audio) @ owner_vec)


def is_owner(audio: np.ndarray, *, strict_for_confirmation: bool = False) -> bool:
    """
    Return True unless Voice ID is active and the speaker does not match the owner.
    Short clips pass during normal chat, but can be rejected when `strict_for_confirmation=True`.
    """
    if not active():
        return True
    try:
        dur = speech_seconds(audio)
        if dur < MIN_SPEECH_SECONDS:
            return not strict_for_confirmation
        s = float(embed(audio) @ _owner())  # type: ignore[operator]
        logger.info("Voice ID similarity=%.2f threshold=%.2f", s, THRESHOLD)
        return s >= THRESHOLD
    except Exception as exc:
        logger.warning("Voice ID check failed (%s); failing open", exc)
        return True


def status() -> dict[str, object]:
    return {
        "model_installed": MODEL_PATH.exists(),
        "enrolled": VOICEPRINT_PATH.exists(),
        "active": active(),
        "threshold": THRESHOLD,
        "enrollment_lines": list(ENROLLMENT_LINES),
    }
