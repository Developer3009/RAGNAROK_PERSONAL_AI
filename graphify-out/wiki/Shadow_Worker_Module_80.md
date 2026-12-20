# Shadow Worker Module (80)

> 27 nodes · cohesion 0.13

## Key Concepts

- **ErrorSentinel** (18 connections) — `ragnarok/triggers/shadow_worker.py`
- **TestShadowWorker** (13 connections) — `tests/test_innovations.py`
- **.scan_once()** (10 connections) — `ragnarok/triggers/shadow_worker.py`
- **ErrorAlert** (9 connections) — `ragnarok/triggers/shadow_worker.py`
- **._scan_file()** (8 connections) — `ragnarok/triggers/shadow_worker.py`
- **Path** (6 connections)
- **.__init__()** (6 connections) — `ragnarok/triggers/shadow_worker.py`
- **._store_alert_in_memory()** (5 connections) — `ragnarok/triggers/shadow_worker.py`
- **._classify_error()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **._default_watch_paths()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **._diagnose_with_llm()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.__init__()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.force_scan()** (4 connections) — `ragnarok/triggers/shadow_worker.py`
- **.test_error_sentinel_cooldown()** (4 connections) — `tests/test_innovations.py`
- **.test_error_sentinel_no_alert_on_clean_log()** (3 connections) — `tests/test_innovations.py`
- **.test_error_sentinel_traceback_pattern_detection()** (3 connections) — `tests/test_innovations.py`
- **.test_error_classify()** (2 connections) — `tests/test_innovations.py`
- **.render()** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Monitors log files and terminal output for Python errors/test failures. On…** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Determine default paths to watch for errors.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Scan watched paths for new errors. Returns list of new alerts.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Scan a single file for new error content since last check.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Classify the error type from the traceback.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Ask the LLM to diagnose and propose a fix for the error.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- **Store the error alert as a pinned memory entry.** (1 connections) — `ragnarok/triggers/shadow_worker.py`
- *... and 2 more nodes in this community*

## Relationships

- [Shadow Worker Briefings](Shadow_Worker_Briefings.md) (11 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Shadow Worker Git Intelligence](Shadow_Worker_Git_Intelligence.md) (4 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (2 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/shadow_worker.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 60 (85%)
- INFERRED: 11 (15%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*