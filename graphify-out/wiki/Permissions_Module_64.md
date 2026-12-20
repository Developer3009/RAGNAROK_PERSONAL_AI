# Permissions Module (64)

> 32 nodes · cohesion 0.11

## Key Concepts

- **PermissionManager** (38 connections) — `ragnarok/safety/permissions.py`
- **.check()** (14 connections) — `ragnarok/safety/permissions.py`
- **TestPermissionManager** (8 connections) — `tests/test_phase5_safety.py`
- **.test_reset_clears_policies_and_counts()** (7 connections) — `tests/test_phase5_safety.py`
- **.deny()** (6 connections) — `ragnarok/safety/permissions.py`
- **ToolPolicy** (6 connections) — `ragnarok/safety/permissions.py`
- **.test_explicit_allow_with_max_calls_cap()** (5 connections) — `tests/test_phase5_safety.py`
- **.allow()** (4 connections) — `ragnarok/safety/permissions.py`
- **.record_call()** (4 connections) — `ragnarok/safety/permissions.py`
- **.test_attack_prompt_injection_cannot_elevate_permissions()** (4 connections) — `tests/test_attack_scenarios.py`
- **.test_explicit_deny_overrides_low_risk()** (4 connections) — `tests/test_phase5_safety.py`
- **.reset()** (3 connections) — `ragnarok/safety/permissions.py`
- **.set_role()** (3 connections) — `ragnarok/safety/permissions.py`
- **.summary()** (3 connections) — `ragnarok/safety/permissions.py`
- **Any** (3 connections)
- **.test_blocked_risk_denied()** (3 connections) — `tests/test_phase5_safety.py`
- **.test_high_risk_requires_approval()** (3 connections) — `tests/test_phase5_safety.py`
- **.test_low_risk_auto_approved()** (3 connections) — `tests/test_phase5_safety.py`
- **.permissions()** (2 connections) — `ragnarok/agent/loop.py`
- **.call_count()** (2 connections) — `ragnarok/safety/permissions.py`
- **CheckResult** (2 connections) — `ragnarok/safety/permissions.py`
- **.__init__()** (2 connections) — `ragnarok/safety/permissions.py`
- **Clear all per-session policies and call counts.** (1 connections) — `ragnarok/safety/permissions.py`
- **Determine whether `tool_name` may be executed. Returns: CheckResult with…** (1 connections) — `ragnarok/safety/permissions.py`
- **Increment the call counter for a tool (call after successful execution).** (1 connections) — `ragnarok/safety/permissions.py`
- *... and 7 more nodes in this community*

## Relationships

- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (15 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (3 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (2 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (2 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (1 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/safety/permissions.py`
- `tests/test_attack_scenarios.py`
- `tests/test_phase5_safety.py`

## Audit Trail

- EXTRACTED: 60 (71%)
- INFERRED: 24 (29%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*