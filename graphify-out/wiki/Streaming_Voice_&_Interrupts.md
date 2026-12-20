# Streaming Voice & Interrupts

> 42 nodes · cohesion 0.06

## Key Concepts

- **run()** (12 connections) — `ragnarok/skills/streaming_voice.py`
- **SileroVAD** (10 connections) — `ragnarok/skills/streaming_voice.py`
- **speak_streaming()** (8 connections) — `ragnarok/skills/streaming_voice.py`
- **TestStreamingVoice** (8 connections) — `tests/test_innovations.py`
- **listen_with_vad()** (7 connections) — `ragnarok/skills/streaming_voice.py`
- **_clear_interrupt()** (5 connections) — `ragnarok/skills/streaming_voice.py`
- **.has_speech()** (5 connections) — `ragnarok/skills/streaming_voice.py`
- **flush_sentence()** (5 connections) — `ragnarok/skills/streaming_voice.py`
- **interrupt_speech()** (4 connections) — `ragnarok/skills/streaming_voice.py`
- **_play_audio_interruptible()** (4 connections) — `ragnarok/skills/streaming_voice.py`
- **._energy_vad()** (4 connections) — `ragnarok/skills/streaming_voice.py`
- **.test_silero_vad_fallback_energy()** (4 connections) — `tests/test_innovations.py`
- **.test_speak_streaming_with_interrupt()** (4 connections) — `tests/test_innovations.py`
- **_speak_pyttsx3_sync()** (3 connections) — `ragnarok/skills/streaming_voice.py`
- **_stream_llm_tokens()** (3 connections) — `ragnarok/skills/streaming_voice.py`
- **_synthesize_kokoro()** (3 connections) — `ragnarok/skills/streaming_voice.py`
- **_synthesize_piper()** (3 connections) — `ragnarok/skills/streaming_voice.py`
- **transcribe_audio()** (3 connections) — `ragnarok/skills/streaming_voice.py`
- **.test_interrupt_event()** (3 connections) — `tests/test_innovations.py`
- **Event** (2 connections)
- **._load()** (2 connections) — `ragnarok/skills/streaming_voice.py`
- **.test_run_unknown_mode_returns_error()** (2 connections) — `tests/test_innovations.py`
- **.test_speak_missing_text_returns_error()** (2 connections) — `tests/test_innovations.py`
- **callback()** (1 connections) — `ragnarok/skills/streaming_voice.py`
- **Lightweight Silero VAD wrapper for detecting speech boundaries. Downloads the…** (1 connections) — `ragnarok/skills/streaming_voice.py`
- *... and 17 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (19 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (1 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (1 shared connections)

## Source Files

- `ragnarok/skills/streaming_voice.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 70 (96%)
- INFERRED: 3 (4%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*