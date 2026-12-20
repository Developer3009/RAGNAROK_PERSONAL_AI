# IP Rate Limiting & Input Guard

> 22 nodes · cohesion 0.15

## Key Concepts

- **IPRateLimiter** (15 connections) — `ragnarok/safety/input_guard.py`
- **.is_allowed()** (10 connections) — `ragnarok/safety/input_guard.py`
- **check_ip_rate_limit()** (6 connections) — `ragnarok/safety/input_guard.py`
- **TestIPRateLimiter** (6 connections) — `tests/test_security_hardening.py`
- **get_client_ip()** (4 connections) — `ragnarok/safety/input_guard.py`
- **test_flow9_ratelimit_run1_within_limit()** (4 connections) — `tests/test_e2e_user_flows_3x.py`
- **test_flow9_ratelimit_run2_burst_throttled()** (4 connections) — `tests/test_e2e_user_flows_3x.py`
- **test_flow9_ratelimit_run3_independent_client_ips()** (4 connections) — `tests/test_e2e_user_flows_3x.py`
- **.test_reset_clears_ip()** (4 connections) — `tests/test_security_hardening.py`
- **.test_allows_within_limit()** (3 connections) — `tests/test_security_hardening.py`
- **.test_blocks_after_limit()** (3 connections) — `tests/test_security_hardening.py`
- **.test_different_ips_independent()** (3 connections) — `tests/test_security_hardening.py`
- **.reset()** (2 connections) — `ragnarok/safety/input_guard.py`
- **Request** (2 connections)
- **.__init__()** (1 connections) — `ragnarok/safety/input_guard.py`
- **Extract the real client IP, honouring X-Forwarded-For (reverse proxy).** (1 connections) — `ragnarok/safety/input_guard.py`
- **FastAPI dependency — raises HTTP 429 if the IP has exceeded the rate limit.** (1 connections) — `ragnarok/safety/input_guard.py`
- **Sliding-window rate limiter keyed by client IP address. Thread-safe for multi-…** (1 connections) — `ragnarok/safety/input_guard.py`
- **Check whether `ip` is within the rate limit. Returns: (True, 0.0) if allowed.…** (1 connections) — `ragnarok/safety/input_guard.py`
- **Run 1: Normal request rate is permitted.** (1 connections) — `tests/test_e2e_user_flows_3x.py`
- **Run 2: Rapid burst exceeding limit is throttled.** (1 connections) — `tests/test_e2e_user_flows_3x.py`
- **Run 3: Limits are partitioned per-IP, one abusive IP doesn't block another.** (1 connections) — `tests/test_e2e_user_flows_3x.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (4 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `ragnarok/safety/input_guard.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_security_hardening.py`

## Audit Trail

- EXTRACTED: 34 (77%)
- INFERRED: 10 (23%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*