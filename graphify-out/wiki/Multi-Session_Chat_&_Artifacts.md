# Multi-Session Chat & Artifacts

> 18 nodes · cohesion 0.21

## Key Concepts

- **SessionManager** (22 connections) — `ragnarok/agent/sessions.py`
- **Any** (8 connections)
- **.test_agent_chat_stream_and_sessions_persistence()** (8 connections) — `tests/test_major_upgrades.py`
- **.get_agent()** (6 connections) — `ragnarok/agent/sessions.py`
- **.create_session()** (5 connections) — `ragnarok/agent/sessions.py`
- **.get_session()** (5 connections) — `ragnarok/agent/sessions.py`
- **TestStreamingAndSessions** (5 connections) — `tests/test_major_upgrades.py`
- **.ensure_default_session()** (4 connections) — `ragnarok/agent/sessions.py`
- **.__init__()** (4 connections) — `ragnarok/agent/sessions.py`
- **.append_message()** (3 connections) — `ragnarok/agent/sessions.py`
- **.get_messages()** (3 connections) — `ragnarok/agent/sessions.py`
- **.update_session()** (3 connections) — `ragnarok/agent/sessions.py`
- **.list_sessions()** (2 connections) — `ragnarok/agent/sessions.py`
- **.test_extract_artifacts_detects_html_and_files()** (2 connections) — `tests/test_major_upgrades.py`
- **Path** (1 connections)
- **Manages multiple persistent chat threads & workspace-scoped AgentLoops.** (1 connections) — `ragnarok/agent/sessions.py`
- **.close()** (1 connections) — `ragnarok/agent/sessions.py`
- **.delete_session()** (1 connections) — `ragnarok/agent/sessions.py`

## Relationships

- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (6 shared connections)
- [App Module (59)](App_Module_59.md) (3 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (3 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (2 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `ragnarok/agent/sessions.py`
- `tests/test_major_upgrades.py`

## Audit Trail

- EXTRACTED: 42 (81%)
- INFERRED: 10 (19%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*