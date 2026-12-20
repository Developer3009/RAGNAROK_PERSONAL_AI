# Onboarding Module (56)

> 36 nodes · cohesion 0.07

## Key Concepts

- **onboarding.py** (16 connections) — `ragnarok/onboarding.py`
- **get_onboarding_status()** (16 connections) — `ragnarok/onboarding.py`
- **execute_code()** (16 connections) — `ragnarok/skills/code_interpreter.py`
- **run()** (8 connections) — `ragnarok/skills/voice_speak.py`
- **subprocess** (8 connections)
- **detect_gpu_info()** (6 connections) — `ragnarok/onboarding.py`
- **recommend_models()** (5 connections) — `ragnarok/onboarding.py`
- **run()** (5 connections) — `ragnarok/skills/code_interpreter.py`
- **_speak_piper()** (5 connections) — `ragnarok/skills/voice_speak.py`
- **shutil** (5 connections)
- **platform** (4 connections)
- **psutil** (4 connections)
- **_validate_python_ast()** (4 connections) — `ragnarok/skills/code_interpreter.py`
- **TestCodeInterpreter** (4 connections) — `tests/test_major_upgrades.py`
- **ast** (3 connections)
- **ensure_directories()** (3 connections) — `ragnarok/onboarding.py`
- **_check_piper_available()** (3 connections) — `ragnarok/skills/voice_speak.py`
- **_speak_pyttsx3()** (3 connections) — `ragnarok/skills/voice_speak.py`
- **test_flow7_multimodal_run2_voice_speak()** (3 connections) — `tests/test_e2e_user_flows_3x.py`
- **Any** (2 connections)
- **Any** (2 connections)
- **.test_blocks_unsafe_import()** (2 connections) — `tests/test_major_upgrades.py`
- **.test_runs_python_and_captures_artifact()** (2 connections) — `tests/test_major_upgrades.py`
- **.test_skill_manifest_run()** (2 connections) — `tests/test_major_upgrades.py`
- **ragnarok/onboarding.py ────────────────────── First-Run Hardware Probe &…** (1 connections) — `ragnarok/onboarding.py`
- *... and 11 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (32 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (5 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (3 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (3 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (2 shared connections)
- [Portable Config & Onboarding](Portable_Config_&_Onboarding.md) (2 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (1 shared connections)
- [App Module (60)](App_Module_60.md) (1 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (1 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (1 shared connections)

## Source Files

- `ragnarok/onboarding.py`
- `ragnarok/skills/code_interpreter.py`
- `ragnarok/skills/voice_speak.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_major_upgrades.py`

## Audit Trail

- EXTRACTED: 95 (98%)
- INFERRED: 2 (2%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*