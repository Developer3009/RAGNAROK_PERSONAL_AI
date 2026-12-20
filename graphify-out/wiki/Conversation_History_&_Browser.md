# Conversation History & Browser

> 38 nodes · cohesion 0.08

## Key Concepts

- **MessageHistory** (28 connections) — `ragnarok/agent/history.py`
- **.chat_stream()** (20 connections) — `ragnarok/agent/loop.py`
- **TestMessageHistory** (9 connections) — `tests/test_history.py`
- **.add()** (7 connections) — `ragnarok/agent/history.py`
- **parse_voice_command()** (7 connections) — `ragnarok/skills/open_browser.py`
- **run()** (7 connections) — `ragnarok/skills/open_browser.py`
- **Message** (5 connections) — `ragnarok/agent/history.py`
- **.add_tool_result()** (5 connections) — `ragnarok/agent/history.py`
- **.add_user()** (5 connections) — `ragnarok/agent/history.py`
- **._trim()** (5 connections) — `ragnarok/agent/history.py`
- **.test_trim_by_turns()** (5 connections) — `tests/test_history.py`
- **.add_assistant()** (4 connections) — `ragnarok/agent/history.py`
- **.as_dicts()** (4 connections) — `ragnarok/agent/history.py`
- **.from_snapshot()** (4 connections) — `ragnarok/agent/history.py`
- **.total_chars()** (4 connections) — `ragnarok/agent/history.py`
- **fresh_history()** (4 connections) — `tests/conftest.py`
- **.test_trim_by_chars()** (4 connections) — `tests/test_history.py`
- **.__repr__()** (2 connections) — `ragnarok/agent/history.py`
- **._build_system_prompt()** (2 connections) — `ragnarok/agent/loop.py`
- **Any** (2 connections)
- **fixture** (2 connections)
- **.test_snapshot_restore()** (2 connections) — `tests/test_history.py`
- **.to_dict()** (1 connections) — `ragnarok/agent/history.py`
- **.__init__()** (1 connections) — `ragnarok/agent/history.py`
- **.__len__()** (1 connections) — `ragnarok/agent/history.py`
- *... and 13 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (12 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (6 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (5 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (3 shared connections)
- [Multi-Session Chat & Artifacts](Multi-Session_Chat_&_Artifacts.md) (3 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (2 shared connections)
- [Multi-Step LLM Planner](Multi-Step_LLM_Planner.md) (2 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (1 shared connections)
- [Onboarding Module (56)](Onboarding_Module_56.md) (1 shared connections)
- [Channel Bridges & Desktop Tray](Channel_Bridges_&_Desktop_Tray.md) (1 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (1 shared connections)

## Source Files

- `ragnarok/agent/history.py`
- `ragnarok/agent/loop.py`
- `ragnarok/skills/open_browser.py`
- `tests/conftest.py`
- `tests/test_history.py`

## Audit Trail

- EXTRACTED: 78 (82%)
- INFERRED: 17 (18%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*