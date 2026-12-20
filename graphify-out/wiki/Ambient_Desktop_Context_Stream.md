# Ambient Desktop Context Stream

> 59 nodes · cohesion 0.06

## Key Concepts

- **TestAmbientContext** (17 connections) — `tests/test_super_agent.py`
- **AmbientContextDaemon** (16 connections) — `ragnarok/triggers/ambient_context.py`
- **EpisodicRingBuffer** (14 connections) — `ragnarok/triggers/ambient_context.py`
- **._tick()** (11 connections) — `ragnarok/triggers/ambient_context.py`
- **AmbientEpisode** (10 connections) — `ragnarok/triggers/ambient_context.py`
- **ContextStreamAnalyzer** (10 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_ring_buffer_insert_and_recall()** (9 connections) — `tests/test_super_agent.py`
- **.recent()** (8 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_ring_buffer_prunes_old_entries()** (8 connections) — `tests/test_super_agent.py`
- **._conn()** (7 connections) — `ragnarok/triggers/ambient_context.py`
- **.insert()** (7 connections) — `ragnarok/triggers/ambient_context.py`
- **WindowObserver** (7 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_daemon_start_stop()** (6 connections) — `tests/test_super_agent.py`
- **.test_detect_stuck_pattern()** (6 connections) — `tests/test_super_agent.py`
- **.get_context_summary()** (5 connections) — `ragnarok/triggers/ambient_context.py`
- **.__init__()** (5 connections) — `ragnarok/triggers/ambient_context.py`
- **.detect_stuck_pattern()** (5 connections) — `ragnarok/triggers/ambient_context.py`
- **.count()** (5 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_analyzer_summarize_no_screenshot()** (5 connections) — `tests/test_super_agent.py`
- **._inject_hint()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.stop()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.summarize()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.close()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.get_active_window()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_daemon_context_summary_empty()** (4 connections) — `tests/test_super_agent.py`
- *... and 34 more nodes in this community*

## Relationships

- [Autonomous Playwright Web Agent](Autonomous_Playwright_Web_Agent.md) (6 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [Ambient Context Module (175)](Ambient_Context_Module_175.md) (4 shared connections)
- [Test Super Agent Module (135)](Test_Super_Agent_Module_135.md) (3 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (2 shared connections)
- [Test Super Agent Module (188)](Test_Super_Agent_Module_188.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/ambient_context.py`
- `tests/test_super_agent.py`

## Audit Trail

- EXTRACTED: 96 (76%)
- INFERRED: 31 (24%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*