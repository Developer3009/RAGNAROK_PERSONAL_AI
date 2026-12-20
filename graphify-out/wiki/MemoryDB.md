# MemoryDB

> God node · 59 connections · `ragnarok/memory/db.py`

**Community:** [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md)

## Connections by Relation

### calls
- _make_store() `EXTRACTED`
- test_phase_2_memory_and_skills() `EXTRACTED`
- .measure_recall_latency() `EXTRACTED`
- .evaluate_memory_recall_accuracy() `EXTRACTED`
- .__init__() `EXTRACTED`
- run() `EXTRACTED`
- .test_delete() `EXTRACTED`
- .test_embedding_roundtrip() `EXTRACTED`
- .test_mark_superseded_excluded() `EXTRACTED`
- .test_pinned() `EXTRACTED`
- ._store_alert_in_memory() `EXTRACTED`
- .test_count() `EXTRACTED`
- .test_insert_and_retrieve() `EXTRACTED`
- .__init__() `EXTRACTED`
- ._inject_hint() `EXTRACTED`
- _get_pending_tasks() `EXTRACTED`
- _get_recent_memory_snippets() `EXTRACTED`
- .test_memory_db_fts5_search() `EXTRACTED`

### contains
- db.py `EXTRACTED`

### imports
- verify_phases.py `EXTRACTED`
- test_major_upgrades.py `EXTRACTED`
- benchmarks.py `EXTRACTED`
- test_memory.py `EXTRACTED`
- recall.py `EXTRACTED`
- shadow_worker.py `EXTRACTED`
- encrypted_db.py `EXTRACTED`
- ambient_context.py `EXTRACTED`
- consolidation.py `EXTRACTED`
- remember.py `EXTRACTED`
- memory/__init__.py `EXTRACTED`

### method
- .insert() `EXTRACTED`
- .get_by_id() `EXTRACTED`
- .get_all_active() `EXTRACTED`
- .decode_embedding() `EXTRACTED`
- .close() `EXTRACTED`
- .update_used() `EXTRACTED`
- .mark_superseded() `EXTRACTED`
- .delete() `EXTRACTED`
- .set_pinned() `EXTRACTED`
- .update_memory() `EXTRACTED`
- .get_candidates_for_forgetting() `EXTRACTED`
- .get_episodic_for_consolidation() `EXTRACTED`
- .count() `EXTRACTED`
- .search_text() `EXTRACTED`
- .search_fts_scores() `EXTRACTED`
- .__init__() `EXTRACTED`
- .delete_many() `EXTRACTED`
- .update_importance() `EXTRACTED`
- .__exit__() `EXTRACTED`
- .__enter__() `EXTRACTED`

### rationale_for
- Low-level SQLite interface for memory storage and retrieval. Use MemoryStore… `EXTRACTED`

### uses
- MemoryStore `INFERRED`
- AccuracyBenchmark `INFERRED`
- EncryptedMemoryDB `INFERRED`
- ErrorSentinel `INFERRED`
- AmbientContextDaemon `INFERRED`
- LatencyBenchmark `INFERRED`
- TestMemoryDB `INFERRED`
- TestHybridRAG `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*