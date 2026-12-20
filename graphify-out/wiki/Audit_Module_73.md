# Audit Module (73)

> 30 nodes · cohesion 0.16

## Key Concepts

- **AuditLogger** (32 connections) — `ragnarok/safety/audit.py`
- **AuditRecord** (19 connections) — `ragnarok/safety/audit.py`
- **._write()** (17 connections) — `ragnarok/safety/audit.py`
- **.log_tool_call()** (6 connections) — `ragnarok/safety/audit.py`
- **.test_logs_events_to_jsonl()** (6 connections) — `tests/test_phase5_safety.py`
- **.count_by_event()** (5 connections) — `ragnarok/safety/audit.py`
- **TestAuditLogger** (5 connections) — `tests/test_phase5_safety.py`
- **.test_count_by_event()** (5 connections) — `tests/test_phase5_safety.py`
- **.log_approval_denied()** (4 connections) — `ragnarok/safety/audit.py`
- **.log_denied()** (4 connections) — `ragnarok/safety/audit.py`
- **.log_tool_success()** (4 connections) — `ragnarok/safety/audit.py`
- **.tail()** (4 connections) — `ragnarok/safety/audit.py`
- **.log_approval_granted()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_approval_requested()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_doom_loop()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_encryption_event()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_permission_denied()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_rate_limited()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_sandbox_violation()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_session_reset()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_session_start()** (3 connections) — `ragnarok/safety/audit.py`
- **.log_tool_error()** (3 connections) — `ragnarok/safety/audit.py`
- **.audit_logger()** (2 connections) — `ragnarok/agent/loop.py`
- **.__init__()** (2 connections) — `ragnarok/safety/audit.py`
- **.to_json()** (2 connections) — `ragnarok/safety/audit.py`
- *... and 5 more nodes in this community*

## Relationships

- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (6 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (5 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (3 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/safety/audit.py`
- `tests/test_phase5_safety.py`

## Audit Trail

- EXTRACTED: 71 (84%)
- INFERRED: 14 (16%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*