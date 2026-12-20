# Watchdog Module (61)

> 34 nodes · cohesion 0.12

## Key Concepts

- **Watchdog** (27 connections) — `ragnarok/triggers/watchdog.py`
- **.arm()** (13 connections) — `ragnarok/triggers/watchdog.py`
- **TestWatchdog** (12 connections) — `tests/test_phase6_triggers.py`
- **.disarm()** (9 connections) — `ragnarok/triggers/watchdog.py`
- **.tripped()** (9 connections) — `ragnarok/triggers/watchdog.py`
- **.test_crashing_callback_does_not_propagate()** (7 connections) — `tests/test_phase6_triggers.py`
- **.test_rearm_cancels_previous_timer()** (6 connections) — `tests/test_phase6_triggers.py`
- **._cancel_timer()** (5 connections) — `ragnarok/triggers/watchdog.py`
- **.reset()** (5 connections) — `ragnarok/triggers/watchdog.py`
- **.test_arm_makes_it_armed()** (5 connections) — `tests/test_phase6_triggers.py`
- **.test_disarm_prevents_trip()** (5 connections) — `tests/test_phase6_triggers.py`
- **.test_reset_clears_tripped_flag()** (5 connections) — `tests/test_phase6_triggers.py`
- **.test_stale_fire_ignored_after_rearm()** (5 connections) — `tests/test_phase6_triggers.py`
- **.is_armed()** (4 connections) — `ragnarok/triggers/watchdog.py`
- **.test_not_tripped_initially()** (4 connections) — `tests/test_phase6_triggers.py`
- **.test_trips_after_timeout()** (4 connections) — `tests/test_phase6_triggers.py`
- **.test_on_timeout_callback_called()** (3 connections) — `tests/test_phase6_triggers.py`
- **._on_deadline()** (2 connections) — `ragnarok/triggers/watchdog.py`
- **bad_callback()** (2 connections) — `tests/test_phase6_triggers.py`
- **.test_invalid_timeout_raises()** (2 connections) — `tests/test_phase6_triggers.py`
- **True if the watchdog timer is currently running.** (1 connections) — `ragnarok/triggers/watchdog.py`
- **Cancel the running timer if any. Must be called under self._lock.** (1 connections) — `ragnarok/triggers/watchdog.py`
- **Invoked by the Timer thread when timeout expires.** (1 connections) — `ragnarok/triggers/watchdog.py`
- **Single-turn hang detector using a daemon timer thread. Args: timeout_sec:…** (1 connections) — `ragnarok/triggers/watchdog.py`
- **Start the countdown. Cancels any in-progress timer first.** (1 connections) — `ragnarok/triggers/watchdog.py`
- *... and 9 more nodes in this community*

## Relationships

- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (5 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (4 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (1 shared connections)
- [Cron Trigger Scheduler](Cron_Trigger_Scheduler.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/watchdog.py`
- `tests/test_phase6_triggers.py`

## Audit Trail

- EXTRACTED: 51 (62%)
- INFERRED: 31 (38%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*