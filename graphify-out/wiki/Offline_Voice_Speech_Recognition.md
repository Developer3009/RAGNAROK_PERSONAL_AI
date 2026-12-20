# Offline Voice Speech Recognition

> 12 nodes · cohesion 0.21

## Key Concepts

- **voice_listen.py** (11 connections) — `ragnarok/skills/voice_listen.py`
- **run()** (8 connections) — `ragnarok/skills/voice_listen.py`
- **_record_audio()** (3 connections) — `ragnarok/skills/voice_listen.py`
- **_transcribe_faster_whisper()** (3 connections) — `ragnarok/skills/voice_listen.py`
- **_transcribe_openai_whisper()** (3 connections) — `ragnarok/skills/voice_listen.py`
- **test_flow7_multimodal_run3_voice_listen_nonexistent_audio()** (3 connections) — `tests/test_e2e_user_flows_3x.py`
- **ragnarok/skills/voice_listen.py ──────────────────────────────── Innovation #3…** (1 connections) — `ragnarok/skills/voice_listen.py`
- **Transcribe using openai-whisper (fallback).** (1 connections) — `ragnarok/skills/voice_listen.py`
- **Skill entry point. Args: args: { "duration_sec": float (default 5, max 60),…** (1 connections) — `ragnarok/skills/voice_listen.py`
- **Record microphone audio for `duration_sec` seconds.** (1 connections) — `ragnarok/skills/voice_listen.py`
- **Transcribe using faster-whisper (preferred — CTranslate2, CPU-friendly).** (1 connections) — `ragnarok/skills/voice_listen.py`
- **Run 3: Voice listen handles missing audio input cleanly.** (1 connections) — `tests/test_e2e_user_flows_3x.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (4 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (1 shared connections)
- [FastAPI Webhook & Vision Routes](FastAPI_Webhook_&_Vision_Routes.md) (1 shared connections)

## Source Files

- `ragnarok/skills/voice_listen.py`
- `tests/test_e2e_user_flows_3x.py`

## Audit Trail

- EXTRACTED: 23 (100%)
- INFERRED: 0 (0%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*