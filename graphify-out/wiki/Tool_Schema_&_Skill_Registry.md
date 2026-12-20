# Tool Schema & Skill Registry

> 46 nodes · cohesion 0.08

## Key Concepts

- **SkillRegistry** (51 connections) — `ragnarok/skills/registry.py`
- **ChatToolResult** (18 connections) — `ragnarok/llm.py`
- **test_agent_loop.py** (16 connections) — `tests/test_agent_loop.py`
- **ToolCall** (13 connections) — `ragnarok/llm.py`
- **TestAgentLoopSafetyIntegration** (12 connections) — `tests/test_phase5_safety.py`
- **.load_all()** (11 connections) — `ragnarok/skills/registry.py`
- **_make_registry()** (11 connections) — `tests/test_agent_loop.py`
- **TestAgentLoop** (11 connections) — `tests/test_agent_loop.py`
- **.test_permission_denied_tool_blocked_in_loop()** (10 connections) — `tests/test_phase5_safety.py`
- **.test_rate_limited_tool_call_blocked_in_loop()** (10 connections) — `tests/test_phase5_safety.py`
- **_final_result()** (9 connections) — `tests/test_agent_loop.py`
- **.test_high_risk_approved_runs()** (8 connections) — `tests/test_agent_loop.py`
- **_tool_result()** (8 connections) — `tests/test_agent_loop.py`
- **.test_high_risk_blocked_without_callback()** (7 connections) — `tests/test_agent_loop.py`
- **.test_max_steps_enforced()** (7 connections) — `tests/test_agent_loop.py`
- **.test_memory_fn_injected()** (7 connections) — `tests/test_agent_loop.py`
- **.test_reset_clears_history()** (7 connections) — `tests/test_agent_loop.py`
- **.test_schema_validation_failure_sent_back()** (7 connections) — `tests/test_agent_loop.py`
- **test_phase_1_agent_loop()** (7 connections) — `verify_phases.py`
- **.test_uses_get_time_tool()** (6 connections) — `tests/test_agent_loop.py`
- **loaded_registry()** (5 connections) — `tests/conftest.py`
- **.test_direct_answer_no_tools()** (5 connections) — `tests/test_agent_loop.py`
- **._make_registry()** (5 connections) — `tests/test_phase5_safety.py`
- **test_open_browser_manifest()** (5 connections) — `tests/test_skill_open_browser.py`
- **.as_ollama_tools()** (4 connections) — `ragnarok/skills/registry.py`
- *... and 21 more nodes in this community*

## Relationships

- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (37 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (19 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (7 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (6 shared connections)
- [Multi-Session Chat & Artifacts](Multi-Session_Chat_&_Artifacts.md) (6 shared connections)
- [Swarm Architect Routing](Swarm_Architect_Routing.md) (5 shared connections)
- [Audit Module (73)](Audit_Module_73.md) (5 shared connections)
- [Mcp Hub Module (89)](Mcp_Hub_Module_89.md) (3 shared connections)
- [Skill Registry Validation Tests](Skill_Registry_Validation_Tests.md) (3 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (3 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (3 shared connections)
- [Permissions Module (64)](Permissions_Module_64.md) (3 shared connections)

## Source Files

- `ragnarok/llm.py`
- `ragnarok/skills/registry.py`
- `tests/conftest.py`
- `tests/test_agent_loop.py`
- `tests/test_phase5_safety.py`
- `tests/test_skill_open_browser.py`
- `tests/test_skills.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 146 (73%)
- INFERRED: 55 (27%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*