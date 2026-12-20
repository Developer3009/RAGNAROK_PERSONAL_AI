# Plan Replanning & Serialization

> 19 nodes · cohesion 0.20

## Key Concepts

- **PlanStep** (22 connections) — `ragnarok/agent/planning.py`
- **.replan_on_failure()** (8 connections) — `ragnarok/agent/planning.py`
- **TestPlanStep** (8 connections) — `tests/test_phase4_planning.py`
- **Any** (5 connections)
- **.test_roundtrip_to_from_dict()** (5 connections) — `tests/test_phase4_planning.py`
- **.from_dict()** (4 connections) — `ragnarok/agent/planning.py`
- **.from_dict()** (4 connections) — `ragnarok/agent/planning.py`
- **.mark_completed()** (3 connections) — `ragnarok/agent/planning.py`
- **.mark_failed()** (3 connections) — `ragnarok/agent/planning.py`
- **.to_dict()** (3 connections) — `ragnarok/agent/planning.py`
- **.test_mark_completed_with_result()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_mark_failed_with_error()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_mark_in_progress()** (3 connections) — `tests/test_phase4_planning.py`
- **.test_mark_skipped_sets_notes()** (3 connections) — `tests/test_phase4_planning.py`
- **.to_dict()** (2 connections) — `ragnarok/agent/planning.py`
- **.mark_in_progress()** (2 connections) — `ragnarok/agent/planning.py`
- **.mark_skipped()** (2 connections) — `ragnarok/agent/planning.py`
- **.test_initial_status_is_pending()** (2 connections) — `tests/test_phase4_planning.py`
- **Dynamically adjust plan after a step failure: Inserts diagnostic or recovery…** (1 connections) — `ragnarok/agent/planning.py`

## Relationships

- [Execution Plan Data Model](Execution_Plan_Data_Model.md) (8 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Multi-Step LLM Planner](Multi-Step_LLM_Planner.md) (3 shared connections)
- [Test Phase4 Planning Module (167)](Test_Phase4_Planning_Module_167.md) (1 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)

## Source Files

- `ragnarok/agent/planning.py`
- `tests/test_phase4_planning.py`

## Audit Trail

- EXTRACTED: 41 (79%)
- INFERRED: 11 (21%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*