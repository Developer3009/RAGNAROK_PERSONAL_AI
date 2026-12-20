# Hybrid RAG & Path Sandbox

> 88 nodes · cohesion 0.04

## Key Concepts

- **test_e2e_user_flows_3x.py** (61 connections) — `tests/test_e2e_user_flows_3x.py`
- **PathSandbox** (50 connections) — `ragnarok/safety/sandbox.py`
- **SandboxViolation** (33 connections) — `ragnarok/safety/sandbox.py`
- **.validate()** (27 connections) — `ragnarok/safety/sandbox.py`
- **ResourceGuard** (25 connections) — `ragnarok/safety/sandbox.py`
- **sandbox.py** (22 connections) — `ragnarok/safety/sandbox.py`
- **.is_allowed()** (12 connections) — `ragnarok/safety/sandbox.py`
- **add_note.py** (12 connections) — `ragnarok/skills/add_note.py`
- **read_file.py** (11 connections) — `ragnarok/skills/read_file.py`
- **write_file.py** (11 connections) — `ragnarok/skills/write_file.py`
- **TestPathSandbox** (11 connections) — `tests/test_phase5_safety.py`
- **list_dir.py** (10 connections) — `ragnarok/skills/list_dir.py`
- **.check_write()** (7 connections) — `ragnarok/safety/sandbox.py`
- **run()** (7 connections) — `ragnarok/skills/rag_search.py`
- **run()** (7 connections) — `ragnarok/skills/read_file.py`
- **run()** (7 connections) — `ragnarok/skills/write_file.py`
- **TestResourceGuard** (7 connections) — `tests/test_phase5_safety.py`
- **get_rag_store()** (6 connections) — `ragnarok/memory/rag.py`
- **Path** (6 connections)
- **test_flow5_sandbox_run2_disallowed_system_dir()** (6 connections) — `tests/test_e2e_user_flows_3x.py`
- **test_flow5_sandbox_run3_path_traversal_attack()** (6 connections) — `tests/test_e2e_user_flows_3x.py`
- **run()** (5 connections) — `ragnarok/skills/add_note.py`
- **run()** (5 connections) — `ragnarok/skills/list_dir.py`
- **.test_attack_path_traversal_blocked()** (5 connections) — `tests/test_attack_scenarios.py`
- **._in_allowlist()** (4 connections) — `ragnarok/safety/sandbox.py`
- *... and 63 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (46 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (39 shared connections)
- [Built-in Agent Skills Suite](Built-in_Agent_Skills_Suite.md) (13 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (10 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (8 shared connections)
- [IP Rate Limiting & Input Guard](IP_Rate_Limiting_&_Input_Guard.md) (4 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (3 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (3 shared connections)
- [Onboarding Module (56)](Onboarding_Module_56.md) (3 shared connections)
- [Swarm Architect Routing](Swarm_Architect_Routing.md) (3 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (2 shared connections)
- [Token Rotation Module (79)](Token_Rotation_Module_79.md) (2 shared connections)

## Source Files

- `ragnarok/memory/rag.py`
- `ragnarok/safety/sandbox.py`
- `ragnarok/skills/add_note.py`
- `ragnarok/skills/list_dir.py`
- `ragnarok/skills/rag_search.py`
- `ragnarok/skills/read_file.py`
- `ragnarok/skills/write_file.py`
- `tests/test_attack_scenarios.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_phase5_safety.py`

## Audit Trail

- EXTRACTED: 256 (82%)
- INFERRED: 56 (18%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*