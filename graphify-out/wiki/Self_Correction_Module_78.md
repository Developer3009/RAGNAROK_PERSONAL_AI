# Self Correction Module (78)

> 27 nodes · cohesion 0.15

## Key Concepts

- **DoomLoopDetector** (20 connections) — `ragnarok/agent/self_correction.py`
- **.check_loop()** (11 connections) — `ragnarok/agent/self_correction.py`
- **._execute_single_tool()** (10 connections) — `ragnarok/agent/loop.py`
- **.record_call()** (10 connections) — `ragnarok/agent/self_correction.py`
- **TestDoomLoopDetector** (9 connections) — `tests/test_phase4_planning.py`
- **.__init__()** (8 connections) — `ragnarok/agent/loop.py`
- **log_tool_event()** (7 connections) — `ragnarok/logging_setup.py`
- **.test_reset_clears_history()** (5 connections) — `tests/test_phase4_planning.py`
- **._hash_args()** (4 connections) — `ragnarok/agent/self_correction.py`
- **.reset()** (4 connections) — `ragnarok/agent/self_correction.py`
- **Any** (4 connections)
- **.test_detects_loop_after_consecutive_failures()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_loop_not_triggered_different_args()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_loop_not_triggered_different_tool()** (4 connections) — `tests/test_phase4_planning.py`
- **.test_no_loop_on_success()** (4 connections) — `tests/test_phase4_planning.py`
- **._is_error()** (3 connections) — `ragnarok/agent/self_correction.py`
- **.test_no_loop_on_first_call()** (3 connections) — `tests/test_phase4_planning.py`
- **._request_approval()** (2 connections) — `ragnarok/agent/loop.py`
- **Any** (2 connections)
- **.test_is_error_detection()** (2 connections) — `tests/test_phase4_planning.py`
- **Logger** (1 connections)
- **Validate, authorize, and run one tool call.** (1 connections) — `ragnarok/agent/loop.py`
- **.__init__()** (1 connections) — `ragnarok/agent/self_correction.py`
- **Detects when an agent repeatedly executes the exact same failing or ineffective…** (1 connections) — `ragnarok/agent/self_correction.py`
- **Check if the proposed tool call repeats a recent consecutive failure. Returns…** (1 connections) — `ragnarok/agent/self_correction.py`
- *... and 2 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (7 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (5 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (4 shared connections)
- [Test Phase4 Planning Module (165)](Test_Phase4_Planning_Module_165.md) (2 shared connections)
- [Plan Replanning & Serialization](Plan_Replanning_&_Serialization.md) (1 shared connections)
- [Multi-Step LLM Planner](Multi-Step_LLM_Planner.md) (1 shared connections)
- [Permissions Module (64)](Permissions_Module_64.md) (1 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (1 shared connections)
- [Audit Module (73)](Audit_Module_73.md) (1 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (1 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (1 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/agent/self_correction.py`
- `ragnarok/logging_setup.py`
- `tests/test_phase4_planning.py`

## Audit Trail

- EXTRACTED: 57 (75%)
- INFERRED: 19 (25%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*