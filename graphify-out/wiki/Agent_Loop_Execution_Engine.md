# Agent Loop Execution Engine

> 45 nodes · cohesion 0.09

## Key Concepts

- **AgentLoop** (72 connections) — `ragnarok/agent/loop.py`
- **.chat()** (30 connections) — `ragnarok/agent/loop.py`
- **test_skill_open_browser.py** (24 connections) — `tests/test_skill_open_browser.py`
- **TestAgentLoopPhase4Integration** (13 connections) — `tests/test_phase4_planning.py`
- **parametrize** (10 connections)
- **._make_registry()** (8 connections) — `tests/test_phase4_planning.py`
- **.execute()** (7 connections) — `ragnarok/agent/swarm.py`
- **.test_doom_loop_blocks_repeated_failures()** (7 connections) — `tests/test_phase4_planning.py`
- **.test_reset_clears_plan()** (7 connections) — `tests/test_phase4_planning.py`
- **.test_complex_query_creates_plan()** (6 connections) — `tests/test_phase4_planning.py`
- **.test_simple_query_no_plan_created()** (6 connections) — `tests/test_phase4_planning.py`
- **._make_chat_result()** (5 connections) — `tests/test_phase4_planning.py`
- **.test_planning_disabled_no_plan()** (5 connections) — `tests/test_phase4_planning.py`
- **test_agent_voice_command_execution_end_to_end_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_desktop_applications_launch_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_extended_apps_flow_end_to_end_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_gmail_and_gamil_flow_end_to_end_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_google_search_flow_end_to_end_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_maps_flow_end_to_end_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **test_yt_aliases_and_url_fallback_opens_browser_3x()** (5 connections) — `tests/test_skill_open_browser.py`
- **.active_plan()** (4 connections) — `ragnarok/agent/loop.py`
- **test_agent_auto_opens_browser_when_llm_gives_url()** (4 connections) — `tests/test_skill_open_browser.py`
- **test_open_browser_execution_3x_runs()** (4 connections) — `tests/test_skill_open_browser.py`
- **test_voice_command_parsing()** (4 connections) — `tests/test_skill_open_browser.py`
- **test_ui_api_chat_voice_command_end_to_end_3x()** (3 connections) — `tests/test_skill_open_browser.py`
- *... and 20 more nodes in this community*

## Relationships

- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (37 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (15 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (7 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (6 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (5 shared connections)
- [Execution Plan Data Model](Execution_Plan_Data_Model.md) (5 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (4 shared connections)
- [Multi-Session Chat & Artifacts](Multi-Session_Chat_&_Artifacts.md) (2 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (2 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (2 shared connections)
- [Permissions Module (64)](Permissions_Module_64.md) (2 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/agent/swarm.py`
- `tests/test_phase4_planning.py`
- `tests/test_skill_open_browser.py`

## Audit Trail

- EXTRACTED: 135 (72%)
- INFERRED: 52 (28%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*