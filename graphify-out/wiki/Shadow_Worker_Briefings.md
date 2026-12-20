# Shadow Worker Briefings

> 23 nodes · cohesion 0.12

## Key Concepts

- **ShadowWorker** (12 connections) — `ragnarok/triggers/shadow_worker.py`
- **BriefingReport** (10 connections) — `ragnarok/triggers/shadow_worker.py`
- **.generate()** (9 connections) — `ragnarok/triggers/shadow_worker.py`
- **MorningBriefingEngine** (7 connections) — `ragnarok/triggers/shadow_worker.py`
- **get_shadow_worker()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.__init__()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.maybe_fire()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **._synthesize_with_llm()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.force_briefing()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **._run_loop()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.test_shadow_worker_start_stop()** (4 connections) — `tests/test_innovations.py`
- **.start()** (3 connections) — `ragnarok/triggers/shadow_worker.py`
- **.test_briefing_report_render()** (3 connections) — `tests/test_innovations.py`
- **.render()** (2 connections) — `ragnarok/triggers/shadow_worker.py`
- **.stop()** (2 connections) — `ragnarok/triggers/shadow_worker.py`
- **Generates daily morning briefings by combining: - Git status intelligence -…** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Generate a complete morning briefing report.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Ask the LLM to write a concise morning briefing narrative.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Fire the briefing if the current time matches target_time (HH:MM).** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Background worker that runs MorningBriefingEngine and ErrorSentinel in a daemon…** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Start the shadow worker background thread.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Main background loop.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Manually trigger a briefing regardless of time.** (1 connections) — `ragnarok/triggers/shadow_worker.py`

## Relationships

- [Shadow Worker Module (80)](Shadow_Worker_Module_80.md) (11 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (2 shared connections)
- [Shadow Worker Git Intelligence](Shadow_Worker_Git_Intelligence.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/shadow_worker.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 44 (83%)
- INFERRED: 9 (17%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*