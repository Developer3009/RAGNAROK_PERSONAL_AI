# Test Phase6 Triggers Module (66)

> 32 nodes · cohesion 0.13

## Key Concepts

- **SessionCheckpoint** (24 connections) — `ragnarok/triggers/checkpoint.py`
- **test_phase_6_triggers()** (20 connections) — `verify_phases.py`
- **.load()** (19 connections) — `ragnarok/triggers/checkpoint.py`
- **.save()** (15 connections) — `ragnarok/triggers/checkpoint.py`
- **TestSessionCheckpoint** (13 connections) — `tests/test_phase6_triggers.py`
- **.exists()** (8 connections) — `ragnarok/triggers/checkpoint.py`
- **.test_checkpoint_persists_across_simulated_restart()** (7 connections) — `tests/test_phase6_triggers.py`
- **.clear()** (6 connections) — `ragnarok/triggers/checkpoint.py`
- **TestCrashRecoveryScenario** (6 connections) — `tests/test_phase6_triggers.py`
- **.test_clear_removes_checkpoint()** (5 connections) — `tests/test_phase6_triggers.py`
- **_sha256()** (4 connections) — `ragnarok/triggers/checkpoint.py`
- **.test_save_and_load_roundtrip()** (4 connections) — `tests/test_phase6_triggers.py`
- **.path()** (3 connections) — `ragnarok/triggers/checkpoint.py`
- **.cp()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_empty_history_is_valid()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_overwrite_saves_new_data()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_save_without_plan_and_metadata()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_tampered_checkpoint_raises()** (3 connections) — `tests/test_phase6_triggers.py`
- **Any** (2 connections)
- **Path** (2 connections)
- **.__init__()** (2 connections) — `ragnarok/triggers/checkpoint.py`
- **.test_exists_false_initially()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_load_returns_none_when_no_checkpoint()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_malformed_json_raises_checkpoint_error()** (2 connections) — `tests/test_phase6_triggers.py`
- **Load and verify the checkpoint. Returns: Parsed checkpoint dict, or None if no…** (1 connections) — `ragnarok/triggers/checkpoint.py`
- *... and 7 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (12 shared connections)
- [Cron Trigger Scheduler](Cron_Trigger_Scheduler.md) (8 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (5 shared connections)
- [Watchdog Module (61)](Watchdog_Module_61.md) (5 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (4 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (3 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (3 shared connections)
- [Scheduled Trigger Timing Rules](Scheduled_Trigger_Timing_Rules.md) (2 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/checkpoint.py`
- `tests/test_phase6_triggers.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 53 (50%)
- INFERRED: 53 (50%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*