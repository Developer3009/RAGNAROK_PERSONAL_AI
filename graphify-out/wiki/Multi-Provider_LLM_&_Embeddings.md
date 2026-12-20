# Multi-Provider LLM & Embeddings

> 62 nodes · cohesion 0.05

## Key Concepts

- **chat()** (28 connections) — `ragnarok/llm.py`
- **embed()** (19 connections) — `ragnarok/llm.py`
- **chat_with_tools()** (16 connections) — `ragnarok/llm.py`
- **test_llm.py** (15 connections) — `tests/test_llm.py`
- **httpx** (11 connections)
- **_openai_chat_with_tools()** (11 connections) — `ragnarok/llm.py`
- **.remember()** (11 connections) — `ragnarok/memory/recall.py`
- **_openai_chat()** (9 connections) — `ragnarok/llm.py`
- **_sanitize_messages_for_remote()** (9 connections) — `ragnarok/llm.py`
- **is_ollama_alive()** (8 connections) — `ragnarok/llm.py`
- **_make_client()** (8 connections) — `ragnarok/llm.py`
- **_retry()** (8 connections) — `ragnarok/llm.py`
- **_make_openai_client()** (7 connections) — `ragnarok/llm.py`
- **stream_chat()** (7 connections) — `ragnarok/llm.py`
- **_call()** (6 connections) — `ragnarok/llm.py`
- **configure_provider()** (6 connections) — `ragnarok/llm.py`
- **Any** (6 connections)
- **_mock_response()** (6 connections) — `tests/test_llm.py`
- **_active_provider()** (5 connections) — `ragnarok/llm.py`
- **_cosine_similarity()** (5 connections) — `ragnarok/memory/recall.py`
- **get_provider_status()** (4 connections) — `ragnarok/llm.py`
- **consolidate()** (4 connections) — `ragnarok/memory/consolidation.py`
- **test_live_chat()** (4 connections) — `tests/test_llm.py`
- **test_live_embed()** (4 connections) — `tests/test_llm.py`
- **TestChat** (4 connections) — `tests/test_llm.py`
- *... and 37 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (36 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (6 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (6 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (6 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (6 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (4 shared connections)
- [Built-in Agent Skills Suite](Built-in_Agent_Skills_Suite.md) (2 shared connections)
- [Screen Capture & GUI Grounding](Screen_Capture_&_GUI_Grounding.md) (2 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (2 shared connections)
- [Playbook Experience Replay](Playbook_Experience_Replay.md) (2 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (2 shared connections)
- [Onboarding Module (56)](Onboarding_Module_56.md) (2 shared connections)

## Source Files

- `ragnarok/llm.py`
- `ragnarok/memory/consolidation.py`
- `ragnarok/memory/recall.py`
- `tests/test_llm.py`
- `tests/test_major_upgrades.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 172 (91%)
- INFERRED: 18 (9%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*