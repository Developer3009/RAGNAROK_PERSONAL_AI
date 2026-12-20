# Multi-Step LLM Planner

> 20 nodes · cohesion 0.20

## Key Concepts

- **Planner** (23 connections) — `ragnarok/agent/planning.py`
- **.create_plan()** (13 connections) — `ragnarok/agent/planning.py`
- **TestPlanner** (11 connections) — `tests/test_phase4_planning.py`
- **.should_plan()** (6 connections) — `ragnarok/agent/planning.py`
- **._decompose_with_llm()** (4 connections) — `ragnarok/agent/planning.py`
- **.test_llm_decomposition_valid_json()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_llm_failure_falls_back_to_heuristic()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_replan_on_failure_adds_recovery_step()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_create_plan_heuristic_list_goal()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_create_plan_heuristic_read_write_goal()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_create_plan_heuristic_search_goal()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_should_plan_long_query()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_should_plan_short_simple_query_returns_false()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_should_plan_trigger_keyword_step_by_step()** (3 connections) — `tests/test_phase4_planning.py`
- **.__init__()** (1 connections) — `ragnarok/agent/planning.py`
- **Decomposes user queries into multi-step execution plans and manages replanning.** (1 connections) — `ragnarok/agent/planning.py`
- **Determine whether user request warrants explicit planning.** (1 connections) — `ragnarok/agent/planning.py`
- **Create a multi-step plan for a goal. Attempts LLM-based decomposition using…** (1 connections) — `ragnarok/agent/planning.py`
- **When LLM decomposition raises, heuristic plan is used.** (1 connections) — `tests/test_phase4_planning.py`
- **LLM decompose path: mock llm.chat inside planning module to return 2-step JSON.** (1 connections) — `tests/test_phase4_planning.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Execution Plan Data Model](Execution_Plan_Data_Model.md) (4 shared connections)
- [Plan Replanning & Serialization](Plan_Replanning_&_Serialization.md) (3 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (2 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (1 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)

## Source Files

- `ragnarok/agent/planning.py`
- `tests/test_phase4_planning.py`

## Audit Trail

- EXTRACTED: 40 (73%)
- INFERRED: 15 (27%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*