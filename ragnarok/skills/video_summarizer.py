"""
ragnarok/skills/video_summarizer.py
───────────────────────────────────
Record audio/video or ingest a local video/audio file, transcribe it using
local OpenAI Whisper (faster-whisper + PyAV), and summarize it using the best
configured LLM (NVIDIA NIM task-routed model or local Ollama).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

MANIFEST = SkillManifest(
    name="video_summarizer",
    description=(
        "Record audio/video or transcribe a video/audio file using local Whisper "
        "and generate a structured summary with key takeaways and action items."
    ),
    risk_level="low",
    required_permissions=["audio", "filesystem"],
    parameters={
        "file_path": {
            "type": "string",
            "description": "Path to a local video or audio file (.mp4, .mkv, .webm, .wav, .mp3, .m4a). Leave empty to record live.",
        },
        "record_seconds": {
            "type": "number",
            "description": "Seconds to record live audio if file_path is not provided (default: 10.0, max: 120.0).",
        },
        "prompt": {
            "type": "string",
            "description": "Optional focus instruction for the summary (e.g. 'Extract action items').",
        },
        "model_size": {
            "type": "string",
            "description": "Whisper model size: tiny | base | small (default: base).",
        },
    },
    required=[],
)


def summarize_media_bytes(
    raw_bytes: bytes,
    prompt: str = "",
    model_size: str = "base",
) -> dict[str, Any]:
    """Decode video/audio bytes, transcribe with Whisper, and summarize via LLM."""
    from ragnarok import llm
    from ragnarok.skills import voice_listen

    transcript = voice_listen.transcribe_audio_bytes(raw_bytes, model_size=model_size).strip()
    if not transcript:
        return {
            "status": "empty",
            "transcript": "",
            "summary": "No speech detected in the recording or media file.",
            "model": "",
        }

    focus = prompt.strip() or "Provide a concise summary, bulleted key takeaways, and any action items."
    model_id = llm.select_model_for_task(f"summarize {focus}", task_type="summarize")
    res = llm.chat(
        messages=[
            {
                "role": "system",
                "content": "You summarize transcribed video and audio recordings clearly and accurately.",
            },
            {
                "role": "user",
                "content": f"Instruction: {focus}\n\nTranscript:\n{transcript[:12000]}",
            },
        ],
        model=model_id,
        temperature=0.3,
    )
    summary = res.content.strip() if hasattr(res, "content") else str(res)
    return {
        "status": "success",
        "transcript": transcript,
        "summary": summary,
        "model": getattr(res, "model", model_id),
    }


def run(args: dict[str, Any]) -> str:
    """Skill entry-point for recording or summarizing video/audio with Whisper."""
    file_path = str(args.get("file_path", "")).strip()
    prompt = str(args.get("prompt", "")).strip()
    model_size = str(args.get("model_size", "base")).strip() or "base"
    record_seconds = max(2.0, min(float(args.get("record_seconds", 10.0)), 120.0))

    if file_path:
        p = Path(file_path).expanduser()
        if not p.exists() or not p.is_file():
            return f"ERROR: Media file not found: {file_path}"
        if p.stat().st_size > 250 * 1024 * 1024:
            return f"ERROR: Media file exceeds 250 MB safety cap: {file_path}"
        out = summarize_media_bytes(p.read_bytes(), prompt=prompt, model_size=model_size)
        if out["status"] != "success":
            return out["summary"]
        return (
            f"### Whisper Summary ({out['model']})\n\n"
            f"{out['summary']}\n\n"
            f"---\n**Transcript:**\n{out['transcript']}"
        )

    # Live recording via voice_listen (supports sounddevice + pw-record/arecord)
    from ragnarok import llm
    from ragnarok.skills import voice_listen

    transcript = voice_listen.run({"duration_sec": record_seconds, "model_size": model_size}).strip()
    if not transcript or transcript.startswith((
        "ERROR:", "Error:", "Audio recording failed:", "Transcription failed:",
        "[No speech", "Speech-to-text unavailable",
    )):
        return transcript or "[No speech detected during recording]"

    focus = prompt or "Summarize the spoken recording with key points and action items."
    model_id = llm.select_model_for_task(f"summarize {focus}", task_type="summarize")
    res = llm.chat(
        messages=[
            {"role": "system", "content": "You summarize voice/video transcripts clearly."},
            {"role": "user", "content": f"Instruction: {focus}\n\nTranscript:\n{transcript}"},
        ],
        model=model_id,
        temperature=0.3,
    )
    summary = res.content.strip() if hasattr(res, "content") else str(res)
    return f"### Recording Summary ({getattr(res, 'model', model_id)})\n\n{summary}\n\n---\n**Transcript:**\n{transcript}"
