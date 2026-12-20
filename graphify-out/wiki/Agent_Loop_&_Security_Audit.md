# Agent Loop & Security Audit

> 58 nodes · cohesion 0.05

## Key Concepts

- **MemoryStore** (33 connections) — `ragnarok/memory/recall.py`
- **AgentResult** (26 connections) — `ragnarok/agent/loop.py`
- **test_phase7_ui.py** (21 connections) — `tests/test_phase7_ui.py`
- **SwarmOrchestrator** (12 connections) — `ragnarok/agent/swarm.py`
- **.__init__()** (12 connections) — `ragnarok/ui/app.py`
- **.recall()** (11 connections) — `ragnarok/memory/recall.py`
- **AppState** (11 connections) — `ragnarok/ui/app.py`
- **.run()** (10 connections) — `ragnarok/agent/swarm.py`
- **SecurityAuditorAgent** (8 connections) — `ragnarok/agent/swarm.py`
- **.audit()** (7 connections) — `ragnarok/agent/swarm.py`
- **SwarmResult** (7 connections) — `ragnarok/agent/swarm.py`
- **MemoryEntry** (7 connections) — `ragnarok/memory/recall.py`
- **fastapi_testclient** (6 connections)
- **_print_status()** (6 connections) — `ragnarok/cli.py`
- **test_flow6_swarm_run2_orchestrator_execution()** (6 connections) — `tests/test_e2e_user_flows_3x.py`
- **._speculative_execute()** (5 connections) — `ragnarok/agent/swarm.py`
- **list_models()** (5 connections) — `ragnarok/llm.py`
- **test_flow6_swarm_run3_auditor_blocks_injection()** (5 connections) — `tests/test_e2e_user_flows_3x.py`
- **.__init__()** (4 connections) — `ragnarok/memory/recall.py`
- **.recall_as_prompt()** (4 connections) — `ragnarok/memory/recall.py`
- **AuditResult** (3 connections) — `ragnarok/agent/swarm.py`
- **.search_text()** (3 connections) — `ragnarok/memory/recall.py`
- **test_flow3_chat_run1_simple_query()** (3 connections) — `tests/test_e2e_user_flows_3x.py`
- **test_flow3_chat_run2_tool_invoking_query()** (3 connections) — `tests/test_e2e_user_flows_3x.py`
- **TestChatEndpoint** (3 connections) — `tests/test_phase7_ui.py`
- *... and 33 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (26 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (15 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (10 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (6 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (6 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (5 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (5 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (5 shared connections)
- [Swarm Architect Routing](Swarm_Architect_Routing.md) (4 shared connections)
- [App Module (59)](App_Module_59.md) (3 shared connections)
- [Recall Module (193)](Recall_Module_193.md) (3 shared connections)
- [Channel Bridges & Desktop Tray](Channel_Bridges_&_Desktop_Tray.md) (3 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/agent/swarm.py`
- `ragnarok/cli.py`
- `ragnarok/llm.py`
- `ragnarok/memory/recall.py`
- `ragnarok/ui/app.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_phase7_ui.py`

## Audit Trail

- EXTRACTED: 150 (80%)
- INFERRED: 38 (20%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*