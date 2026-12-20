# Memory Consolidation & SQLite DB

> 99 nodes · cohesion 0.04

## Key Concepts

- **MemoryDB** (59 connections) — `ragnarok/memory/db.py`
- **test_memory.py** (31 connections) — `tests/test_memory.py`
- **EncryptedMemoryDB** (25 connections) — `ragnarok/memory/encrypted_db.py`
- **_fake_embed()** (19 connections) — `tests/test_memory.py`
- **_make_store()** (17 connections) — `tests/test_memory.py`
- **.insert()** (11 connections) — `ragnarok/memory/db.py`
- **.save_encrypted()** (10 connections) — `ragnarok/memory/encrypted_db.py`
- **TestMemoryStore** (9 connections) — `tests/test_memory.py`
- **forget()** (8 connections) — `ragnarok/memory/consolidation.py`
- **TestMemoryDB** (8 connections) — `tests/test_memory.py`
- **_decode_embedding()** (7 connections) — `ragnarok/memory/db.py`
- **.get_by_id()** (7 connections) — `ragnarok/memory/db.py`
- **_encode_embedding()** (6 connections) — `ragnarok/memory/db.py`
- **Row** (6 connections)
- **run()** (6 connections) — `ragnarok/skills/remember.py`
- **test_live_recall_latency()** (6 connections) — `tests/test_memory.py`
- **.test_delete()** (6 connections) — `tests/test_memory.py`
- **.test_embedding_roundtrip()** (6 connections) — `tests/test_memory.py`
- **.test_mark_superseded_excluded()** (6 connections) — `tests/test_memory.py`
- **.test_pinned()** (6 connections) — `tests/test_memory.py`
- **.decode_embedding()** (5 connections) — `ragnarok/memory/db.py`
- **.get_all_active()** (5 connections) — `ragnarok/memory/db.py`
- **.insert()** (5 connections) — `ragnarok/memory/encrypted_db.py`
- **.test_attack_database_unreadable_without_key()** (5 connections) — `tests/test_attack_scenarios.py`
- **TestHybridRAG** (5 connections) — `tests/test_major_upgrades.py`
- *... and 74 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (37 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (13 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (5 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (5 shared connections)
- [Working Memory Checkpoints](Working_Memory_Checkpoints.md) (3 shared connections)
- [Ambient Desktop Context Stream](Ambient_Desktop_Context_Stream.md) (2 shared connections)
- [Shadow Worker Module (80)](Shadow_Worker_Module_80.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (2 shared connections)
- [Shadow Worker Briefings](Shadow_Worker_Briefings.md) (2 shared connections)
- [Rag Module (65)](Rag_Module_65.md) (2 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (1 shared connections)
- [Built-in Agent Skills Suite](Built-in_Agent_Skills_Suite.md) (1 shared connections)

## Source Files

- `ragnarok/memory/consolidation.py`
- `ragnarok/memory/db.py`
- `ragnarok/memory/encrypted_db.py`
- `ragnarok/skills/remember.py`
- `ragnarok/triggers/shadow_worker.py`
- `tests/test_attack_scenarios.py`
- `tests/test_major_upgrades.py`
- `tests/test_memory.py`

## Audit Trail

- EXTRACTED: 218 (81%)
- INFERRED: 51 (19%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*