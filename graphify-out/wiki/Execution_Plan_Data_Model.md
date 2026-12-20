# Execution Plan Data Model

> 19 nodes · cohesion 0.16

## Key Concepts

- **Plan** (28 connections) — `ragnarok/agent/planning.py`
- **.evaluate_multi_step_planning()** (11 connections) — `ragnarok/eval/benchmarks.py`
- **.active_step()** (7 connections) — `ragnarok/agent/planning.py`
- **.add_step()** (7 connections) — `ragnarok/agent/planning.py`
- **.advance_step()** (6 connections) — `ragnarok/agent/planning.py`
- **.get_step()** (5 connections) — `ragnarok/agent/planning.py`
- **._decompose_heuristic()** (5 connections) — `ragnarok/agent/planning.py`
- **.current_step()** (3 connections) — `ragnarok/agent/planning.py`
- **.fail_current_step()** (3 connections) — `ragnarok/agent/planning.py`
- **.format_prompt_context()** (3 connections) — `ragnarok/agent/planning.py`
- **.format_progress()** (2 connections) — `ragnarok/agent/planning.py`
- **.is_complete()** (2 connections) — `ragnarok/agent/planning.py`
- **Returns True if the entire plan has finished all steps or status is completed.** (1 connections) — `ragnarok/agent/planning.py`
- **Returns the active or current step id.** (1 connections) — `ragnarok/agent/planning.py`
- **Format a human-readable summary of plan progress.** (1 connections) — `ragnarok/agent/planning.py`
- **Format concise progress context for system prompt injection.** (1 connections) — `ragnarok/agent/planning.py`
- **Rule-based plan decomposition fallback.** (1 connections) — `ragnarok/agent/planning.py`
- **Mark step completed and move to next.** (1 connections) — `ragnarok/agent/planning.py`
- **Evaluate decomposition and tool composition of multi-step goals.** (1 connections) — `ragnarok/eval/benchmarks.py`

## Relationships

- [Plan Replanning & Serialization](Plan_Replanning_&_Serialization.md) (8 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (5 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Multi-Step LLM Planner](Multi-Step_LLM_Planner.md) (4 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (4 shared connections)
- [Test Phase4 Planning Module (167)](Test_Phase4_Planning_Module_167.md) (3 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (1 shared connections)

## Source Files

- `ragnarok/agent/planning.py`
- `ragnarok/eval/benchmarks.py`

## Audit Trail

- EXTRACTED: 48 (79%)
- INFERRED: 13 (21%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*