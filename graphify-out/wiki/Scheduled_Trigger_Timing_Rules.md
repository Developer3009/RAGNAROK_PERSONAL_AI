# Scheduled Trigger Timing Rules

> 16 nodes · cohesion 0.18

## Key Concepts

- **ScheduledTrigger** (36 connections) — `ragnarok/triggers/scheduler.py`
- **TestScheduledTriggerValidation** (9 connections) — `tests/test_phase6_triggers.py`
- **._should_fire_daily()** (3 connections) — `ragnarok/triggers/scheduler.py`
- **._mark_fired()** (2 connections) — `ragnarok/triggers/scheduler.py`
- **._should_fire_interval()** (2 connections) — `ragnarok/triggers/scheduler.py`
- **.test_cannot_specify_both()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_invalid_daily_at_format()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_invalid_daily_at_range()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_invalid_interval_negative()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_requires_daily_at_or_interval()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_valid_daily_at()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_valid_interval()** (2 connections) — `tests/test_phase6_triggers.py`
- **Return True if this interval trigger should fire.** (1 connections) — `ragnarok/triggers/scheduler.py`
- **Describes one scheduled task. Attributes: name: Human-readable identifier (used…** (1 connections) — `ragnarok/triggers/scheduler.py`
- **Return True if this daily trigger should fire right now.** (1 connections) — `ragnarok/triggers/scheduler.py`
- **.__post_init__()** (1 connections) — `ragnarok/triggers/scheduler.py`

## Relationships

- [Cron Trigger Scheduler](Cron_Trigger_Scheduler.md) (12 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (8 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (2 shared connections)
- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (2 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (1 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/scheduler.py`
- `tests/test_phase6_triggers.py`

## Audit Trail

- EXTRACTED: 43 (90%)
- INFERRED: 5 (10%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*