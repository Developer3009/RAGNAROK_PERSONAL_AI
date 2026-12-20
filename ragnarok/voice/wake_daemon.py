"""
ragnarok/voice/wake_daemon.py
─────────────────────────────
Always-on lightweight background wake-word daemon for "June" (Google-Assistant style).

Design:
  1. Captures 16 kHz mono audio in small chunks with a rolling pre-roll ring buffer
     (so the start of "June, open settings" is never clipped).
  2. Stays near-0% CPU while the room is quiet using a sensitive RMS energy gate
     (default `0.004`).
  3. Only when speech energy occurs (followed by brief pause or max utterance window)
     does it run local STT (`faster-whisper` tiny model, cached) or optional
     `openWakeWord` to check for the wake word `"June"` (and close homophones).
  4. On match (with cooldown guard), invokes `on_wake(trailing_command)` — e.g. pops
     open the floating Assistant Overlay Pill or dispatches the command to `/api/chat`.
"""

from __future__ import annotations

import argparse
import collections
import logging
import queue
import re
import threading
import time
from typing import Any, Callable

import httpx
import numpy as np

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
CHUNK_SAMPLES = 1600  # 100 ms chunks

_WAKE_RE_PREFIX = re.compile(
    r"^(?:(?:hey|ok|okay|hi)\s+)?(?:june|jun|joon|juhn|jewn|joom|jyun|dune)(?:[\s,.:!?]+(.*))?$",
    re.IGNORECASE,
)
_WAKE_RE_ANY = re.compile(
    r"\b(?:june|jun|joon|juhn|jewn|joom|jyun)\b(?:[\s,.:!?]+(.*))?$",
    re.IGNORECASE,
)


def match_wake_phrase(text: str) -> tuple[bool, str]:
    """
    Detect the `"June"` wake word (plus close phonetic variants) and extract any
    trailing command spoken in the same breath.

    Returns:
        (matched, trailing_command)
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return False, ""
    m = _WAKE_RE_PREFIX.match(cleaned) or _WAKE_RE_ANY.search(cleaned)
    if not m:
        return False, ""
    trailing = (m.group(1) or "").strip(" ,.:!?")
    return True, trailing


def compute_rms(samples: np.ndarray) -> float:
    """Compute RMS amplitude of a float32 audio frame."""
    if samples.size == 0:
        return 0.0
    arr = samples.astype(np.float32, copy=False)
    return float(np.sqrt(np.mean(arr * arr)))


def is_openwakeword_available() -> bool:
    """Return True if optional `openwakeword` package is installed."""
    try:
        import openwakeword  # noqa: F401
        return True
    except ImportError:
        return False


def _default_transcribe(audio: np.ndarray, sample_rate: int = SAMPLE_RATE, model_size: str = "tiny") -> str:
    """Transcribe a short utterance locally via cached faster-whisper."""
    from ragnarok.skills import voice_listen
    return voice_listen._transcribe_faster_whisper(audio, sample_rate, model_size, None)


_WAKE_CLIENT: httpx.Client | None = None
_WAKE_CLIENT_LOCK = threading.Lock()
_WAKE_TOKEN_CACHE: dict[str, str] = {}


def _get_wake_client(timeout: float = 60.0) -> httpx.Client:
    global _WAKE_CLIENT
    with _WAKE_CLIENT_LOCK:
        if _WAKE_CLIENT is None or _WAKE_CLIENT.is_closed:
            _WAKE_CLIENT = httpx.Client(
                timeout=timeout,
                limits=httpx.Limits(max_keepalive_connections=4, max_connections=8),
            )
        return _WAKE_CLIENT


def send_command_to_server(text: str, base_url: str = "http://127.0.0.1:8000", timeout: float = 60.0) -> str:
    """Forward a wake-word trailing command to `/api/chat` using a pooled client & cached token."""
    url = base_url.rstrip("/")
    try:
        client = _get_wake_client(timeout=timeout)
        token = _WAKE_TOKEN_CACHE.get(url, "")
        if not token:
            tok_res = client.get(f"{url}/api/security/token")
            tok_res.raise_for_status()
            token = tok_res.json().get("token", "")
            _WAKE_TOKEN_CACHE[url] = token
        chat_res = client.post(
            f"{url}/api/chat",
            headers={"X-Ragnarok-Token": token},
            json={"message": text},
            timeout=timeout,
        )
        if chat_res.status_code == 401:
            tok_res = client.get(f"{url}/api/security/token")
            tok_res.raise_for_status()
            token = tok_res.json().get("token", "")
            _WAKE_TOKEN_CACHE[url] = token
            chat_res = client.post(
                f"{url}/api/chat",
                headers={"X-Ragnarok-Token": token},
                json={"message": text},
                timeout=timeout,
            )
        chat_res.raise_for_status()
        return str(chat_res.json().get("answer", ""))
    except Exception as exc:
        logger.warning("Failed to dispatch wake command to %s: %s", url, exc)
        return ""


class WakeWordDaemon:
    """Low-CPU always-on background wake-word listener for `"June"`."""

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:8000",
        rms_threshold: float = 0.004,
        silence_sec: float = 0.6,
        max_utterance_sec: float = 3.2,
        pre_roll_sec: float = 0.5,
        cooldown_sec: float = 2.0,
        whisper_model: str = "tiny",
        on_wake: Callable[[str], None] | None = None,
        on_transcript: Callable[[str], None] | None = None,
        transcribe_fn: Callable[[np.ndarray], str] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.rms_threshold = float(rms_threshold)
        self.silence_sec = float(silence_sec)
        self.max_utterance_sec = float(max_utterance_sec)
        self.pre_roll_chunks = max(1, int((pre_roll_sec * SAMPLE_RATE) / CHUNK_SAMPLES))
        self.cooldown_sec = float(cooldown_sec)
        self.whisper_model = whisper_model
        self.on_wake = on_wake
        self.on_transcript = on_transcript
        self._transcribe_fn = transcribe_fn or (
            lambda audio: _default_transcribe(audio, SAMPLE_RATE, self.whisper_model)
        )

        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._stt_queue: queue.Queue[np.ndarray | None] = queue.Queue(maxsize=4)
        self._stt_worker: threading.Thread | None = None
        self._pre_roll: collections.deque[np.ndarray] = collections.deque(maxlen=self.pre_roll_chunks)
        self._utterance: list[np.ndarray] = []
        self._in_speech = False
        self._silence_elapsed = 0.0
        self._speech_elapsed = 0.0
        self._last_wake_ts = 0.0
        self.wake_count = 0
        self.utterances_checked = 0
        self.last_transcript = ""
        self.capture_mode = "idle"

    def _handle_utterance(self, combined: np.ndarray, *, now: float | None = None) -> tuple[bool, str]:
        """Run STT and wake-word matching on a complete utterance outside the audio callback."""
        self.utterances_checked += 1
        try:
            text = (self._transcribe_fn(combined) or "").strip()
        except Exception as exc:
            logger.debug("Wake daemon transcription error: %s", exc)
            return False, ""

        self.last_transcript = text
        if text and self.on_transcript:
            try:
                self.on_transcript(text)
            except Exception as exc:
                logger.debug("on_transcript callback failed: %s", exc)

        matched, trailing = match_wake_phrase(text)
        if not matched:
            return False, ""

        ts = time.monotonic() if now is None else now
        if self._last_wake_ts > 0 and (ts - self._last_wake_ts) < self.cooldown_sec:
            return False, ""

        self._last_wake_ts = ts
        self.wake_count += 1
        logger.info("Wake word 'June' detected! trailing=%r", trailing)
        if self.on_wake:
            try:
                self.on_wake(trailing)
            except Exception as exc:
                logger.warning("on_wake callback failed: %s", exc)
        elif trailing:
            threading.Thread(
                target=send_command_to_server,
                args=(trailing, self.base_url),
                daemon=True,
                name="ragnarok-wake-dispatch",
            ).start()
        return True, trailing

    def _enqueue_utterance(self, combined: np.ndarray) -> None:
        """Non-blocking enqueue for the real-time PortAudio callback thread."""
        try:
            self._stt_queue.put_nowait(combined)
        except queue.Full:
            logger.debug("Wake STT queue full; dropping oldest-wait utterance")

    def _stt_worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                item = self._stt_queue.get(timeout=0.3)
            except queue.Empty:
                continue
            if item is None:
                break
            self._handle_utterance(item)

    def process_chunk(self, chunk: np.ndarray, *, now: float | None = None, async_stt: bool = False) -> tuple[bool, str]:
        """
        Feed a single mono float32 audio chunk into the RMS-gated wake detector.

        When `async_stt=True` (used by the real-time PortAudio callback), completed
        utterances are handed off to `_stt_worker_loop` so STT never blocks audio I/O.
        """
        arr = np.asarray(chunk, dtype=np.float32).flatten()
        if arr.size == 0:
            return False, ""
        chunk_sec = arr.size / float(SAMPLE_RATE)
        rms = compute_rms(arr)
        is_voiced = rms >= self.rms_threshold

        if not self._in_speech:
            self._pre_roll.append(arr)
            if not is_voiced:
                return False, ""
            self._in_speech = True
            self._utterance = list(self._pre_roll)
            self._speech_elapsed = chunk_sec
            self._silence_elapsed = 0.0
            return False, ""

        self._utterance.append(arr)
        self._speech_elapsed += chunk_sec
        if is_voiced:
            self._silence_elapsed = 0.0
        else:
            self._silence_elapsed += chunk_sec

        if self._silence_elapsed < self.silence_sec and self._speech_elapsed < self.max_utterance_sec:
            return False, ""

        combined = np.concatenate(self._utterance) if self._utterance else np.array([], dtype=np.float32)
        self._utterance = []
        self._in_speech = False
        self._silence_elapsed = 0.0
        self._speech_elapsed = 0.0
        self._pre_roll.clear()

        if combined.size < int(SAMPLE_RATE * 0.25):
            return False, ""

        if async_stt:
            self._enqueue_utterance(combined)
            return False, ""
        return self._handle_utterance(combined, now=now)

    def _run_sounddevice(self) -> None:
        import sounddevice as sd

        self.capture_mode = "sounddevice"
        logger.info("WakeWordDaemon listening via sounddevice (rms>=%.4f)", self.rms_threshold)

        def _cb(indata, _frames, _time_info, status) -> None:
            if status:
                logger.debug("Wake audio status: %s", status)
            if not self._stop_event.is_set():
                self.process_chunk(indata[:, 0], async_stt=True)

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=CHUNK_SAMPLES,
            callback=_cb,
        ):
            while not self._stop_event.is_set():
                self._stop_event.wait(0.25)

    def _run_cli_fallback(self) -> None:
        from ragnarok.skills import voice_listen

        self.capture_mode = "cli_fallback"
        logger.info("WakeWordDaemon listening via CLI audio fallback")
        while not self._stop_event.is_set():
            try:
                audio = voice_listen._record_audio_cli_fallback(2.5, sample_rate=SAMPLE_RATE)
                if self._stop_event.is_set():
                    break
                if compute_rms(audio) < self.rms_threshold:
                    continue
                self._handle_utterance(audio)
            except Exception as exc:
                logger.debug("WakeWordDaemon CLI fallback loop error: %s", exc)
                self._stop_event.wait(1.0)

    def _loop(self) -> None:
        try:
            self._run_sounddevice()
        except Exception as exc:
            if not self._stop_event.is_set():
                logger.warning("sounddevice wake stream unavailable (%s); switching to CLI fallback", exc)
                self._run_cli_fallback()
        finally:
            self.capture_mode = "stopped"

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._stt_worker = threading.Thread(target=self._stt_worker_loop, daemon=True, name="ragnarok-wake-stt")
        self._stt_worker.start()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="ragnarok-wake-daemon")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        try:
            self._stt_queue.put_nowait(None)
        except queue.Full:
            pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        if self._stt_worker and self._stt_worker.is_alive():
            self._stt_worker.join(timeout=2.0)
        self.capture_mode = "stopped"

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop_event.is_set())

    def status(self) -> dict[str, Any]:
        return {
            "running": self.is_running(),
            "capture_mode": self.capture_mode,
            "rms_threshold": self.rms_threshold,
            "openwakeword_installed": is_openwakeword_available(),
            "whisper_model": self.whisper_model,
            "wake_count": self.wake_count,
            "utterances_checked": self.utterances_checked,
            "last_transcript": self.last_transcript,
        }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ragnarok Always-On 'June' Wake Word Daemon")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--rms-threshold", type=float, default=0.004)
    parser.add_argument("--model", default="tiny")
    parser.add_argument("--check", action="store_true", help="Print wake daemon capabilities and exit")
    args = parser.parse_args()

    daemon = WakeWordDaemon(
        base_url=f"http://127.0.0.1:{args.port}",
        rms_threshold=args.rms_threshold,
        whisper_model=args.model,
    )
    if args.check:
        print(daemon.status())
        return

    daemon.start()
    print(f"Ragnarok Wake Daemon listening for 'June' (rms>={args.rms_threshold}, model={args.model}). Ctrl+C to stop.")
    try:
        while daemon.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        daemon.stop()


if __name__ == "__main__":
    main()
