# Cron Trigger Scheduler

> 42 nodes · cohesion 0.10

## Key Concepts

- **TriggerScheduler** (42 connections) — `ragnarok/triggers/scheduler.py`
- **.add()** (14 connections) — `ragnarok/triggers/scheduler.py`
- **.start()** (11 connections) — `ragnarok/triggers/scheduler.py`
- **.stop()** (11 connections) — `ragnarok/triggers/scheduler.py`
- **.test_scheduler_fires_trigger_and_checkpoint_updates()** (10 connections) — `tests/test_phase6_triggers.py`
- **TestTriggerSchedulerManagement** (10 connections) — `tests/test_phase6_triggers.py`
- **TestTriggerSchedulerFiring** (9 connections) — `tests/test_phase6_triggers.py`
- **.test_callback_exception_does_not_stop_scheduler()** (9 connections) — `tests/test_phase6_triggers.py`
- **.test_disabled_trigger_does_not_fire()** (7 connections) — `tests/test_phase6_triggers.py`
- **.test_interval_trigger_fires()** (7 connections) — `tests/test_phase6_triggers.py`
- **.test_trigger_fires_exactly_once_per_interval()** (7 connections) — `tests/test_phase6_triggers.py`
- **.test_enable_disable()** (7 connections) — `tests/test_phase6_triggers.py`
- **.list_triggers()** (6 connections) — `ragnarok/triggers/scheduler.py`
- **.test_remove_existing()** (6 connections) — `tests/test_phase6_triggers.py`
- **.test_start_stop_lifecycle()** (5 connections) — `tests/test_phase6_triggers.py`
- **.test_add_and_list()** (5 connections) — `tests/test_phase6_triggers.py`
- **.disable()** (4 connections) — `ragnarok/triggers/scheduler.py`
- **.enable()** (4 connections) — `ragnarok/triggers/scheduler.py`
- **.remove()** (4 connections) — `ragnarok/triggers/scheduler.py`
- **.test_double_start_is_safe()** (4 connections) — `tests/test_phase6_triggers.py`
- **.test_add_duplicate_raises()** (4 connections) — `tests/test_phase6_triggers.py`
- **.is_running()** (3 connections) — `ragnarok/triggers/scheduler.py`
- **.test_disable_unknown_raises()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_enable_unknown_raises()** (3 connections) — `tests/test_phase6_triggers.py`
- **.test_remove_nonexistent_returns_false()** (3 connections) — `tests/test_phase6_triggers.py`
- *... and 17 more nodes in this community*

## Relationships

- [Scheduled Trigger Timing Rules](Scheduled_Trigger_Timing_Rules.md) (12 shared connections)
- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (8 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (8 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (5 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (4 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (1 shared connections)
- [Watchdog Module (61)](Watchdog_Module_61.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/scheduler.py`
- `tests/test_phase6_triggers.py`

## Audit Trail

- EXTRACTED: 77 (60%)
- INFERRED: 51 (40%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*