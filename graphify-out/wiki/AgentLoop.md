# AgentLoop

> God node · 72 connections · `ragnarok/agent/loop.py`

**Community:** [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md)

## Connections by Relation

### calls
- main() `EXTRACTED`
- .__init__() `EXTRACTED`
- .test_permission_denied_tool_blocked_in_loop() `EXTRACTED`
- .test_rate_limited_tool_call_blocked_in_loop() `EXTRACTED`
- .test_high_risk_approved_runs() `EXTRACTED`
- .execute() `EXTRACTED`
- .test_high_risk_blocked_without_callback() `EXTRACTED`
- .test_max_steps_enforced() `EXTRACTED`
- .test_memory_fn_injected() `EXTRACTED`
- .test_reset_clears_history() `EXTRACTED`
- .test_schema_validation_failure_sent_back() `EXTRACTED`
- .test_doom_loop_blocks_repeated_failures() `EXTRACTED`
- .test_reset_clears_plan() `EXTRACTED`
- test_phase_1_agent_loop() `EXTRACTED`
- .get_agent() `EXTRACTED`
- .test_uses_get_time_tool() `EXTRACTED`
- .test_complex_query_creates_plan() `EXTRACTED`
- .test_simple_query_no_plan_created() `EXTRACTED`
- .test_direct_answer_no_tools() `EXTRACTED`
- .test_planning_disabled_no_plan() `EXTRACTED`
- *…and 8 more `calls` connection(s) not listed (lowest-degree first to go)*

### contains
- loop.py `EXTRACTED`

### imports
- app.py `EXTRACTED`
- verify_phases.py `EXTRACTED`
- test_major_upgrades.py `EXTRACTED`
- test_phase5_safety.py `EXTRACTED`
- cli.py `EXTRACTED`
- automations.py `EXTRACTED`
- test_phase4_planning.py `EXTRACTED`
- swarm.py `EXTRACTED`
- test_skill_open_browser.py `EXTRACTED`
- sessions.py `EXTRACTED`
- test_agent_loop.py `EXTRACTED`
- agent/__init__.py `EXTRACTED`

### method
- .chat() `EXTRACTED`
- .chat_stream() `EXTRACTED`
- ._execute_single_tool() `EXTRACTED`
- .__init__() `EXTRACTED`
- .reset() `EXTRACTED`
- .history_snapshot() `EXTRACTED`
- .active_plan() `EXTRACTED`
- .history() `EXTRACTED`
- .permissions() `EXTRACTED`
- .rate_limiter() `EXTRACTED`
- .audit_logger() `EXTRACTED`
- ._build_system_prompt() `EXTRACTED`
- ._request_approval() `EXTRACTED`

### rationale_for
- Stateful agent that manages one conversation session. Args: registry:… `EXTRACTED`

### references
- .__init__() `EXTRACTED`

### uses
- SkillRegistry `INFERRED`
- PermissionManager `INFERRED`
- AutomationManager `INFERRED`
- AuditLogger `INFERRED`
- MessageHistory `INFERRED`
- Plan `INFERRED`
- RateLimiter `INFERRED`
- Planner `INFERRED`
- SessionManager `INFERRED`
- DoomLoopDetector `INFERRED`
- TestAgentLoopPhase4Integration `INFERRED`
- TestAgentLoopSafetyIntegration `INFERRED`
- AppState `INFERRED`
- TestAgentLoop `INFERRED`
- ExecutorAgent `INFERRED`
- ErrorDiagnoser `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*