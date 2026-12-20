# Accuracy & Recall Benchmarks

> 22 nodes · cohesion 0.15

## Key Concepts

- **LatencyBenchmark** (13 connections) — `ragnarok/eval/benchmarks.py`
- **test_phase_8_evaluation()** (13 connections) — `verify_phases.py`
- **.run_all()** (12 connections) — `ragnarok/eval/benchmarks.py`
- **.measure_recall_latency()** (11 connections) — `ragnarok/eval/benchmarks.py`
- **.evaluate_memory_recall_accuracy()** (10 connections) — `ragnarok/eval/benchmarks.py`
- **.measure_crash_recovery_latency()** (9 connections) — `ragnarok/eval/benchmarks.py`
- **.evaluate_single_step_selection()** (7 connections) — `ragnarok/eval/benchmarks.py`
- **.measure_embedding_latency()** (6 connections) — `ragnarok/eval/benchmarks.py`
- **MetricSummary** (6 connections) — `ragnarok/eval/benchmarks.py`
- **.measure_system_resources()** (6 connections) — `ragnarok/eval/benchmarks.py`
- **Any** (4 connections)
- **.close()** (4 connections) — `ragnarok/memory/db.py`
- **test_crash_recovery_latency_sla()** (4 connections) — `tests/test_phase8_evaluation.py`
- **.__exit__()** (2 connections) — `ragnarok/memory/db.py`
- **Measure vector memory recall latency. Target: < 800ms.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Measure crash recovery checkpoint save & verify load latency. Target: < 5.0s.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Measure CPU and RAM utilization. Target: Idle CPU < 30%.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Evaluate accuracy of single-step tool selection against the 30 prompt dataset.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Evaluate precision of semantic memory recall across stored user facts.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Measures latency of core local AI operations against target SLAs.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Measure embedding computation latency. Target: < 200ms.** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Crash recovery time must be strictly under 5.0 seconds (SLA target).** (1 connections) — `tests/test_phase8_evaluation.py`

## Relationships

- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (16 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (5 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (5 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (4 shared connections)
- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (4 shared connections)
- [Execution Plan Data Model](Execution_Plan_Data_Model.md) (3 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (3 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (3 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)

## Source Files

- `ragnarok/eval/benchmarks.py`
- `ragnarok/memory/db.py`
- `tests/test_phase8_evaluation.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 63 (79%)
- INFERRED: 17 (21%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*