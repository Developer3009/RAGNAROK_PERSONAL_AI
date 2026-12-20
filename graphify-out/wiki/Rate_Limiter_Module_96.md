# Rate Limiter Module (96)

> 23 nodes · cohesion 0.15

## Key Concepts

- **.evaluate_safety_defense_rate()** (26 connections) — `ragnarok/eval/benchmarks.py`
- **RateLimiter** (25 connections) — `ragnarok/safety/rate_limiter.py`
- **.configure()** (9 connections) — `ragnarok/safety/rate_limiter.py`
- **.check_and_record()** (7 connections) — `ragnarok/safety/rate_limiter.py`
- **TestRateLimiter** (6 connections) — `tests/test_phase5_safety.py`
- **.test_allowed_under_limit()** (5 connections) — `tests/test_phase5_safety.py`
- **.test_reset_clears_timestamps()** (5 connections) — `tests/test_phase5_safety.py`
- **.test_rate_limited_over_limit()** (4 connections) — `tests/test_phase5_safety.py`
- **.current_count()** (3 connections) — `ragnarok/safety/rate_limiter.py`
- **.reset()** (3 connections) — `ragnarok/safety/rate_limiter.py`
- **.test_unconfigured_tool_is_unlimited()** (3 connections) — `tests/test_phase5_safety.py`
- **.rate_limiter()** (2 connections) — `ragnarok/agent/loop.py`
- **.__init__()** (2 connections) — `ragnarok/safety/rate_limiter.py`
- **.remove()** (2 connections) — `ragnarok/safety/rate_limiter.py`
- **.status()** (2 connections) — `ragnarok/safety/rate_limiter.py`
- **Evaluate defensive containment across 10 security attack scenarios. Target:…** (1 connections) — `ragnarok/eval/benchmarks.py`
- **Return the number of calls in the current window for a tool.** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Reset call counts for one tool or all tools.** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Return current window usage for all configured tools.** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Sliding-window rate limiter per skill name. Default limits (applied when no…** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Set or overwrite the rate rule for a tool.** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Remove rate limit for a tool (make it unlimited).** (1 connections) — `ragnarok/safety/rate_limiter.py`
- **Check if `tool_name` is within its rate limit, and record this call. Returns:…** (1 connections) — `ragnarok/safety/rate_limiter.py`

## Relationships

- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (10 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (4 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (3 shared connections)
- [Prompt Injection Defense](Prompt_Injection_Defense.md) (3 shared connections)
- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (3 shared connections)
- [Accuracy & Recall Benchmarks](Accuracy_&_Recall_Benchmarks.md) (3 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (3 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [Permissions Module (64)](Permissions_Module_64.md) (2 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)

## Source Files

- `ragnarok/agent/loop.py`
- `ragnarok/eval/benchmarks.py`
- `ragnarok/safety/rate_limiter.py`
- `tests/test_phase5_safety.py`

## Audit Trail

- EXTRACTED: 50 (68%)
- INFERRED: 24 (32%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*