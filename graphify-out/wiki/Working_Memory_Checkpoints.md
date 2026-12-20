# Working Memory Checkpoints

> 14 nodes · cohesion 0.29

## Key Concepts

- **WorkingMemoryManager** (15 connections) — `ragnarok/memory/working.py`
- **test_phase_2_memory_and_skills()** (14 connections) — `verify_phases.py`
- **.load_checkpoint()** (6 connections) — `ragnarok/memory/working.py`
- **.checkpoint()** (5 connections) — `ragnarok/memory/working.py`
- **.memory()** (5 connections) — `ragnarok/memory/working.py`
- **TestWorkingMemory** (5 connections) — `tests/test_memory.py`
- **.test_checkpoint_and_load()** (5 connections) — `tests/test_memory.py`
- **.test_clear_removes_checkpoint()** (5 connections) — `tests/test_memory.py`
- **.clear()** (3 connections) — `ragnarok/memory/working.py`
- **.test_no_checkpoint_returns_false()** (3 connections) — `tests/test_memory.py`
- **Write current working memory to disk atomically.** (1 connections) — `ragnarok/memory/working.py`
- **Load the last checkpoint from disk. Returns True if a checkpoint was found and…** (1 connections) — `ragnarok/memory/working.py`
- **Clear working memory and remove checkpoint.** (1 connections) — `ragnarok/memory/working.py`
- **Manages a single WorkingMemory instance with automatic disk checkpointing.** (1 connections) — `ragnarok/memory/working.py`

## Relationships

- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (3 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (3 shared connections)
- [Working Module (157)](Working_Module_157.md) (3 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (2 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)
- [Recall Module (193)](Recall_Module_193.md) (1 shared connections)
- [Skill Registry Validation Tests](Skill_Registry_Validation_Tests.md) (1 shared connections)

## Source Files

- `ragnarok/memory/working.py`
- `tests/test_memory.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 27 (61%)
- INFERRED: 17 (39%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*