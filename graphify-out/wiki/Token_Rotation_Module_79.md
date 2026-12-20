# Token Rotation Module (79)

> 27 nodes · cohesion 0.14

## Key Concepts

- **TokenRotator** (20 connections) — `ragnarok/safety/token_rotation.py`
- **TestTokenRotator** (8 connections) — `tests/test_security_hardening.py`
- **.force_rotate()** (7 connections) — `ragnarok/safety/token_rotation.py`
- **.is_valid()** (7 connections) — `ragnarok/safety/token_rotation.py`
- **._do_rotate()** (5 connections) — `ragnarok/safety/token_rotation.py`
- **.maybe_rotate()** (5 connections) — `ragnarok/safety/token_rotation.py`
- **TokenSlot** (5 connections) — `ragnarok/safety/token_rotation.py`
- **test_flow1_auth_run3_grace_period_rotation()** (5 connections) — `tests/test_e2e_user_flows_3x.py`
- **.test_force_rotate_changes_token()** (4 connections) — `tests/test_security_hardening.py`
- **.test_maybe_rotate_does_not_rotate_early()** (4 connections) — `tests/test_security_hardening.py`
- **.test_old_token_valid_during_grace()** (4 connections) — `tests/test_security_hardening.py`
- **.test_rotation_callback_called()** (4 connections) — `tests/test_security_hardening.py`
- **get_rotator()** (3 connections) — `ragnarok/safety/token_rotation.py`
- **.register_rotation_callback()** (3 connections) — `ragnarok/safety/token_rotation.py`
- **.test_initial_token_valid()** (3 connections) — `tests/test_security_hardening.py`
- **.test_wrong_token_invalid()** (3 connections) — `tests/test_security_hardening.py`
- **.active_token()** (2 connections) — `ragnarok/safety/token_rotation.py`
- **.__init__()** (2 connections) — `ragnarok/safety/token_rotation.py`
- **.age_sec()** (2 connections) — `ragnarok/safety/token_rotation.py`
- **Register a callable(new_token: str) invoked after every rotation.** (1 connections) — `ragnarok/safety/token_rotation.py`
- **Must be called with self._lock held.** (1 connections) — `ragnarok/safety/token_rotation.py`
- **A single token with its creation timestamp.** (1 connections) — `ragnarok/safety/token_rotation.py`
- **Manages the active UI token with automatic rotation support. The rotator keeps…** (1 connections) — `ragnarok/safety/token_rotation.py`
- **Return True if the token matches the active OR still-valid previous token.** (1 connections) — `ragnarok/safety/token_rotation.py`
- **Rotate the token if the rotation interval has elapsed. Returns: True if…** (1 connections) — `ragnarok/safety/token_rotation.py`
- *... and 2 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `ragnarok/safety/token_rotation.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_security_hardening.py`

## Audit Trail

- EXTRACTED: 42 (75%)
- INFERRED: 14 (25%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*