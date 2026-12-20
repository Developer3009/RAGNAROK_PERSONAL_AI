# Encrypted Memory & Safety Core

> 135 nodes · cohesion 0.03

## Key Concepts

- **verify_phases.py** (64 connections) — `verify_phases.py`
- **test_phase5_safety.py** (36 connections) — `tests/test_phase5_safety.py`
- **safety/__init__.py** (35 connections) — `ragnarok/safety/__init__.py`
- **test_phase_5_safety()** (31 connections) — `verify_phases.py`
- **test_attack_scenarios.py** (30 connections) — `tests/test_attack_scenarios.py`
- **SecretStore** (29 connections) — `ragnarok/safety/encryption.py`
- **TestPhase5AttackSuite** (24 connections) — `tests/test_attack_scenarios.py`
- **PromptInjectionDefender** (21 connections) — `ragnarok/safety/prompt_injection.py`
- **encrypted_db.py** (19 connections) — `ragnarok/memory/encrypted_db.py`
- **approval.py** (19 connections) — `ragnarok/safety/approval.py`
- **ApprovalManager** (19 connections) — `ragnarok/safety/approval.py`
- **encryption.py** (19 connections) — `ragnarok/safety/encryption.py`
- **ApprovalStatus** (18 connections) — `ragnarok/safety/approval.py`
- **EncryptionError** (18 connections) — `ragnarok/safety/encryption.py`
- **SubprocessSandbox** (17 connections) — `ragnarok/safety/sandbox.py`
- **ApprovalDecision** (16 connections) — `ragnarok/safety/approval.py`
- **backup.py** (16 connections) — `ragnarok/safety/backup.py`
- **prompt_injection.py** (16 connections) — `ragnarok/safety/prompt_injection.py`
- **permissions.py** (15 connections) — `ragnarok/safety/permissions.py`
- **ApprovalRequest** (14 connections) — `ragnarok/safety/approval.py`
- **BackupManager** (13 connections) — `ragnarok/safety/backup.py`
- **.request_approval()** (12 connections) — `ragnarok/safety/approval.py`
- **SecretMasker** (12 connections) — `ragnarok/safety/secret_masker.py`
- **rate_limiter.py** (11 connections) — `ragnarok/safety/rate_limiter.py`
- **.run_command()** (11 connections) — `ragnarok/safety/sandbox.py`
- *... and 110 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (98 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (39 shared connections)
- [Prompt Injection Defense](Prompt_Injection_Defense.md) (17 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (15 shared connections)
- [Permissions Module (64)](Permissions_Module_64.md) (15 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (13 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (10 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (7 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (7 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (6 shared connections)
- [Audit Module (73)](Audit_Module_73.md) (6 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (6 shared connections)

## Source Files

- `ragnarok/memory/encrypted_db.py`
- `ragnarok/memory/recall.py`
- `ragnarok/safety/__init__.py`
- `ragnarok/safety/approval.py`
- `ragnarok/safety/audit.py`
- `ragnarok/safety/backup.py`
- `ragnarok/safety/encryption.py`
- `ragnarok/safety/permissions.py`
- `ragnarok/safety/prompt_injection.py`
- `ragnarok/safety/rate_limiter.py`
- `ragnarok/safety/sandbox.py`
- `ragnarok/safety/secret_masker.py`
- `tests/test_attack_scenarios.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_phase5_safety.py`
- `tests/test_phase7_ui.py`
- `verify_phases.py`

## Audit Trail

- EXTRACTED: 456 (83%)
- INFERRED: 93 (17%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*