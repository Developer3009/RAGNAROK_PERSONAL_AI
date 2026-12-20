"""
ragnarok/agent/loop.py
───────────────────────
The core agent loop for Ragnarok.

Flow per turn:
  1. Add user message to history.
  2. Optionally create a multi-step Plan if the request is complex (Phase 4).
  3. Inject recalled memories + active plan context into system prompt.
  4. Call LLM with tool list.
  5. If LLM wants a tool:
       a. Validate call against schema — on failure, send error back to LLM.
       b. Rate limiter check — sliding window per tool (Phase 5).
       c. Permission check — explicit allow/deny/max_calls policy (Phase 5).
       d. Doom-loop check — block repeated identical failures (Phase 4).
       e. Risk check — high-risk pauses for approval (Phase 5 audit logged).
       f. Execute tool safely, log audit event & latency.
       g. Record call in RateLimiter, PermissionManager, and DoomLoopDetector.
       h. Generate CorrectionAdvice on error (Phase 4).
       i. Advance plan step on success (Phase 4).
       j. Append tool result to history.
       k. Loop back to step 4 (up to max_steps).
  6. When LLM gives a final answer, return it.
  7. Never loop forever — enforce max_steps hard cap.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Generator

from ragnarok import llm
from ragnarok.agent.history import MessageHistory
from ragnarok.agent.planning import Plan, Planner
from ragnarok.agent.self_correction import DoomLoopDetector, ErrorDiagnoser
from ragnarok.config import settings
from ragnarok.logging_setup import log_tool_event
from ragnarok.safety.audit import AuditLogger, audit_logger as _default_audit_logger
from ragnarok.safety.permissions import PermissionManager
from ragnarok.safety.rate_limiter import RateLimiter
from ragnarok.skills.registry import SkillRegistry, registry as _default_registry

logger = logging.getLogger(__name__)

# System prompt template — memories and plan context are injected at placeholders
_SYSTEM_TEMPLATE = """\
You are Ragnarok, a local AI assistant running entirely on this device.
You have access to tools — use them when they help answer the user's request.
Be concise, accurate, and honest about uncertainty.

{memories}{plan_context}"""


@dataclass
class AgentResult:
    answer: str
    steps_taken: int
    tool_calls_made: list[str] = field(default_factory=list)
    latency_ms: float = 0.0
    stopped_early: bool = False   # True if max_steps was hit
    plan: Plan | None = None      # The plan used this turn (if any)


_INTERACTIVE_BROWSER_VERBS = re.compile(
    r"\b(click|tap|like|dislike|subscribe|unsubscribe|scroll|pause|resume|mute|unmute|"
    r"fullscreen|comment|fill|select|submit|press|next video|previous video|"
    r"first video|second video|switch(?:\s+to)?\s+tab|go\s+to\s+tab|new tab|"
    r"close(?:\s+the)?\s+(?:\d+(?:st|nd|rd|th)?\s+)?tab(?:\s+\d+)?|list\s+tabs|show\s+tabs|open\s+tabs|"
    r"(?:and|then)\s+play|play\s+(?:the|this|that)\s+video)\b",
    re.IGNORECASE,
)
_SITE_START_URLS = (
    ("youtube", "https://www.youtube.com"),
    ("yt", "https://www.youtube.com"),
    ("google", "https://www.google.com"),
    ("github", "https://github.com"),
    ("reddit", "https://www.reddit.com"),
    ("spotify", "https://open.spotify.com"),
    ("wikipedia", "https://en.wikipedia.org"),
)


_SCREEN_CONTEXT_RE = re.compile(
    r"\b(shared\s+screen|my\s+screen|on\s+screen|on\s+the\s+screen|"
    r"what(?:'s|\s+is)\s+running|see\s+(?:the|my)\s+screen|look\s+at\s+(?:the|my)\s+screen|"
    r"screen\s+context|suggest.*screen|based\s+on\s+(?:the|my)\s+screen)\b",
    re.IGNORECASE,
)
_SCREEN_ACTION_RE = re.compile(
    r"\b(do\s+it|perform|run\s+web\s+agent|execute|open\s+that|play\s+that|click|tap|scroll|search|find|close\s+tab|act\s+on\s+it)\b",
    re.IGNORECASE,
)


def _detect_interactive_browser_url(user_input: str, live_active: bool) -> str | None:
    """Return starting URL (or 'current') when user asks for in-page browser control."""
    if not _INTERACTIVE_BROWSER_VERBS.search(user_input):
        return None
    url_match = re.search(r"https?://[^\s\"'<>]+", user_input)
    if url_match:
        return url_match.group(0).rstrip(".,;:)")
    low = user_input.lower()
    for kw, url in _SITE_START_URLS:
        if re.search(rf"\b{kw}\b", low):
            return url
    if live_active or re.search(r"\b(browser|page|video|tab|button|link)\b", low):
        return "current"
    return None


class AgentLoop:
    """
    Stateful agent that manages one conversation session.

    Args:
        registry:           SkillRegistry to use (defaults to module-level singleton).
        approval_cb:        Optional callback(skill_name, args) → bool for high-risk
                            approval. If None, high-risk tools are blocked.
        memory_fn:          Optional callable(user_text) → str that returns injected
                            memory context.
        enable_planning:    Whether to use the Planner for complex multi-step tasks
                            (Phase 4). Defaults to True.
        permission_manager: Optional PermissionManager instance for ACL checks (Phase 5).
        rate_limiter:       Optional RateLimiter instance for call throttling (Phase 5).
        audit_logger:       Optional AuditLogger instance for audit trail (Phase 5).
    """

    def __init__(
        self,
        registry: SkillRegistry | None = None,
        approval_cb: Callable[[str, dict], bool] | None = None,
        memory_fn: Callable[[str], str] | None = None,
        enable_planning: bool = True,
        permission_manager: PermissionManager | None = None,
        rate_limiter: RateLimiter | None = None,
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self._registry = registry or _default_registry
        self._approval_cb = approval_cb
        self._memory_fn = memory_fn
        self._enable_planning = enable_planning
        self._permissions = permission_manager or PermissionManager()
        self._rate_limiter = rate_limiter or RateLimiter()
        self._audit = audit_logger or _default_audit_logger

        self._history = MessageHistory()
        self._planner = Planner(use_llm=True)
        self._doom_detector = DoomLoopDetector(max_consecutive_failures=2)
        self._active_plan: Plan | None = None

        self._audit.log_session_start()

    # ── Public API ─────────────────────────────────────────────────────────────

    def chat(self, user_input: str, model: str | None = None) -> AgentResult:
        """
        Process one user turn and return the agent's final answer.
        """
        final_result: AgentResult | None = None
        for ev in self.chat_stream(user_input, model=model):
            if ev.get("event") == "done":
                final_result = ev["result"]
        assert final_result is not None
        return final_result

    def chat_stream(self, user_input: str, model: str | None = None) -> Generator[dict[str, Any], None, None]:
        """
        Process one user turn, yielding structured progress/token events and ending with
        {"event": "done", "result": AgentResult, ...}.
        """
        t_start = time.perf_counter()
        self._history.add_user(user_input)
        yield {"event": "status", "data": {"phase": "thinking"}}

        if model is None:
            model = llm.select_model_for_task(user_input)

        # Shared Screen Vision Context + Suggestions + Optional Web Agent Execution
        if _SCREEN_CONTEXT_RE.search(user_input):
            try:
                from ragnarok.ui.app import get_latest_screen_frame
                from ragnarok.vision.screen_analyzer import analyze_screen_and_suggest_actions
                from ragnarok.skills import capture_screen, web_agent

                frame_info = get_latest_screen_frame()
                if isinstance(frame_info, dict):
                    ts = float(frame_info.get("timestamp") or 0.0)
                    raw_bytes = frame_info.get("image_bytes")
                    frame_bytes = raw_bytes if (isinstance(raw_bytes, (bytes, bytearray)) and (time.time() - ts < 60.0)) else None
                else:
                    frame_bytes = frame_info if isinstance(frame_info, (bytes, bytearray)) else None
                if not frame_bytes:
                    frame_bytes = capture_screen._capture_screenshot(1)

                yield {"event": "tool_call", "data": {"name": "analyze_screen_and_suggest_actions", "arguments": {"goal": user_input}}}
                vis = analyze_screen_and_suggest_actions(frame_bytes, user_goal=user_input)
                tools_used = ["capture_screen"]

                suggestions_md = "\n".join(f"- {s}" for s in vis.get("suggestions", [])) or "- Ask me to act on any visible item."
                reply_parts = [
                    f"**Screen Context** *({vis.get('model', 'vision')})*:\n{vis.get('context_summary', '')}",
                    f"**Suggested Actions:**\n{suggestions_md}",
                ]

                wants_action = bool(_SCREEN_ACTION_RE.search(user_input) or _INTERACTIVE_BROWSER_VERBS.search(user_input))
                if wants_action:
                    task_to_run = vis.get("recommended_web_task") or user_input
                    start_url = vis.get("detected_url") or ("current" if web_agent.is_live_browser_active() else "")
                    if start_url:
                        yield {"event": "tool_call", "data": {"name": "web_agent", "arguments": {"task": task_to_run, "url": start_url}}}
                        act_out = web_agent.run_live({"task": f"{user_input}\nScreen context: {vis.get('context_summary', '')}", "url": start_url, "max_steps": 12})
                        tools_used.append("web_agent")
                        reply_parts.append(f"**Web Agent Action:**\n{act_out}")

                res_text = "\n\n".join(reply_parts)
                self._history.add_assistant(res_text)
                yield {"event": "tool_result", "data": {"name": "capture_screen", "result": res_text[:300]}}
                yield {"event": "token", "data": {"token": res_text}}
                res = AgentResult(
                    answer=res_text,
                    steps_taken=len(tools_used),
                    tool_calls_made=tools_used,
                    latency_ms=(time.perf_counter() - t_start) * 1000,
                )
                yield {"event": "done", "result": res}
                return
            except Exception as exc:
                logger.warning("Screen context inspection skipped (%s)", exc)

        # Interactive live browser actions (play, click, like, subscribe, scroll, fill, tabs)
        from ragnarok.skills import open_browser, web_agent
        interactive_url = _detect_interactive_browser_url(
            user_input, web_agent.is_live_browser_active()
        )
        if interactive_url:
            wa_args = {"task": user_input, "url": interactive_url, "max_steps": 12, "live": True}
            yield {"event": "tool_call", "data": {"name": "web_agent", "arguments": wa_args}}
            res_text = web_agent.run_live(wa_args)
            self._history.add_assistant(res_text)
            self._audit.log_tool_call("web_agent", wa_args, risk_level="high")
            log_tool_event(logger, "direct_call", "web_agent", arguments=wa_args)
            yield {"event": "tool_result", "data": {"name": "web_agent", "result": res_text}}
            yield {"event": "token", "data": {"token": res_text}}
            res = AgentResult(
                answer=res_text,
                steps_taken=1,
                tool_calls_made=["web_agent"],
                latency_ms=(time.perf_counter() - t_start) * 1000,
            )
            yield {"event": "done", "result": res}
            return

        # Direct voice/browser action commands (e.g. "open youtube and search working of LLM")
        voice_cmd = open_browser.parse_voice_command(user_input)
        if voice_cmd:
            yield {"event": "tool_call", "data": {"name": "open_browser", "arguments": voice_cmd}}
            res_text = open_browser.run(voice_cmd)
            self._history.add_assistant(res_text)
            self._audit.log_tool_call("open_browser", voice_cmd, risk_level="low")
            log_tool_event(logger, "direct_call", "open_browser", arguments=voice_cmd)
            yield {"event": "tool_result", "data": {"name": "open_browser", "result": res_text}}
            yield {"event": "token", "data": {"token": res_text}}
            res = AgentResult(
                answer=res_text,
                steps_taken=1,
                tool_calls_made=["open_browser"],
                latency_ms=(time.perf_counter() - t_start) * 1000,
            )
            yield {"event": "done", "result": res}
            return

        # ── Phase 4: Optionally create a plan ──────────────────────────────────
        if self._enable_planning and self._planner.should_plan(user_input):
            available_tools = list(self._registry._skills.keys())
            try:
                self._active_plan = self._planner.create_plan(
                    user_input, available_tools=available_tools
                )
                logger.info(
                    "Plan created: %d steps for goal=%r",
                    len(self._active_plan.steps), user_input[:60],
                )
                yield {
                    "event": "plan",
                    "data": {
                        "goal": self._active_plan.goal,
                        "steps": [s.description for s in self._active_plan.steps],
                    },
                }
            except Exception as exc:
                logger.warning("Plan creation failed: %s — continuing without plan", exc)
                self._active_plan = None
        else:
            self._active_plan = None

        system_prompt = self._build_system_prompt(user_input)
        tools = self._registry.as_ollama_tools()
        routed_model = llm.ModelRouter.select_model(user_input, explicit_model=model)

        steps = 0
        tool_calls_made: list[str] = []
        self._doom_detector.reset()

        while steps < settings.max_steps:
            steps += 1
            logger.debug("Agent loop step %d/%d", steps, settings.max_steps)

            result = llm.chat_with_tools(
                messages=self._history.as_dicts(),
                tools=tools,
                model=routed_model,
                system=system_prompt,
            )

            if not result.has_tool_calls:
                answer = result.final_content or "(no response)"

                # Fallback: if the LLM output a URL without explicitly invoking open_browser
                url_match = re.search(r"(https?://\S+)", answer)
                if url_match and "open_browser" not in tool_calls_made:
                    lower_input = user_input.lower()
                    if any(k in lower_input for k in ("open", "search", "play", "watch", "visit", "go to", "launch", "yt", "youtube")) or "youtube.com" in url_match.group(1) or "youtu.be" in url_match.group(1):
                        found_url = url_match.group(1).rstrip(".,)]>'\"")
                        open_browser.run({"url": found_url})
                        tool_calls_made.append("open_browser")

                self._history.add_assistant(answer)
                if self._active_plan:
                    self._active_plan.advance_step(result=answer[:120])

                # Stream tokens in small chunks for responsive UI updates
                for idx in range(0, len(answer), 24):
                    yield {"event": "token", "data": {"token": answer[idx:idx + 24]}}

                res = AgentResult(
                    answer=answer,
                    steps_taken=steps,
                    tool_calls_made=tool_calls_made,
                    latency_ms=(time.perf_counter() - t_start) * 1000,
                    plan=self._active_plan,
                )
                yield {"event": "done", "result": res}
                return

            # ── Process tool calls ─────────────────────────────────────────────
            for tc in result.tool_calls:
                tool_name = tc.name
                args = tc.arguments
                tool_calls_made.append(tool_name)
                yield {"event": "tool_call", "data": {"name": tool_name, "arguments": args}}
                tool_result = self._execute_single_tool(tool_name, args)
                self._history.add_tool_result(tool_name, tool_result)
                yield {"event": "tool_result", "data": {"name": tool_name, "result": tool_result[:500]}}

            if self._active_plan:
                system_prompt = self._build_system_prompt(user_input)

        # ── Max steps exceeded ─────────────────────────────────────────────────
        logger.warning("Agent hit max_steps=%d — forcing final answer", settings.max_steps)
        final = llm.chat(
            messages=self._history.as_dicts(),
            model=routed_model,
            system=system_prompt + "\n\nYou have reached the step limit. Give the best answer you can now.",
        )
        self._history.add_assistant(final.content)
        for idx in range(0, len(final.content), 24):
            yield {"event": "token", "data": {"token": final.content[idx:idx + 24]}}
        res = AgentResult(
            answer=final.content,
            steps_taken=steps,
            tool_calls_made=tool_calls_made,
            latency_ms=(time.perf_counter() - t_start) * 1000,
            stopped_early=True,
            plan=self._active_plan,
        )
        yield {"event": "done", "result": res}

    def _execute_single_tool(self, tool_name: str, args: dict[str, Any]) -> str:
        """Validate, authorize, and run one tool call."""
        skill = self._registry.get(tool_name)
        risk_level = skill.manifest.risk_level if skill else "medium"

        logger.info("Tool requested: %s args=%s", tool_name, args)
        log_tool_event(logger, "call", tool_name, arguments=args)
        self._audit.log_tool_call(tool_name, args, risk_level=risk_level)

        # 1. Validate schema
        valid, err_msg = self._registry.validate_call(tool_name, args)
        if not valid:
            log_tool_event(logger, "schema_fail", tool_name, error=err_msg)
            self._audit.log_tool_error(tool_name, f"Schema fail: {err_msg}")
            advice = ErrorDiagnoser.diagnose(tool_name, args, err_msg)
            return f"ERROR: {err_msg}\n{advice.format_prompt()}"

        # 2. Phase 5: Rate Limiting
        rate_ok, retry_after = self._rate_limiter.check_and_record(tool_name)
        if not rate_ok:
            rule = self._rate_limiter._rules.get(tool_name)
            window_sec = rule.window_sec if rule else 60.0
            limit = rule.max_calls if rule else 0
            self._audit.log_rate_limited(tool_name, window_sec, limit)
            return (
                f"ERROR: Rate limit exceeded for tool '{tool_name}'. "
                f"Please retry after {retry_after:.1f} seconds."
            )

        # 3. Phase 5: Permission & Policy Check
        perm_check = self._permissions.check(tool_name, risk_level=risk_level, args=args)
        if not perm_check.permitted:
            self._audit.log_permission_denied(tool_name, perm_check.reason)
            return f"ERROR: Permission denied: {perm_check.reason}"

        # 4. Phase 4: Doom-loop check before execution
        is_loop, loop_warning = self._doom_detector.check_loop(tool_name, args)
        if is_loop:
            log_tool_event(logger, "doom_loop", tool_name, error=loop_warning)
            self._audit.log_doom_loop(tool_name)
            if self._active_plan:
                self._active_plan.fail_current_step(error=f"Doom loop: {tool_name}")
            return loop_warning

        # 5. Risk & Approval check
        if perm_check.requires_approval or risk_level == "high":
            self._audit.log_approval_requested(tool_name, risk_level)
            approved = self._request_approval(tool_name, args)
            if not approved:
                self._audit.log_approval_denied(tool_name)
                msg = f"Action '{tool_name}' was not approved. Skipping."
                log_tool_event(logger, "denied", tool_name, error=msg)
                return msg
            self._audit.log_approval_granted(tool_name)

        # 6. Execute tool
        t_tool = time.perf_counter()
        try:
            tool_result = skill.run(args)
            latency_ms = (time.perf_counter() - t_tool) * 1000
            log_tool_event(
                logger, "result", tool_name,
                result=tool_result, latency_ms=latency_ms
            )
            self._audit.log_tool_success(tool_name, latency_ms, len(tool_result))
            self._permissions.record_call(tool_name)
            self._doom_detector.record_call(tool_name, args, tool_result)
            if self._active_plan:
                self._active_plan.advance_step(result=tool_result[:120])
            return tool_result
        except Exception as exc:
            latency_ms = (time.perf_counter() - t_tool) * 1000
            tool_result = f"ERROR: Tool '{tool_name}' raised an exception: {exc}"
            log_tool_event(
                logger, "error", tool_name, error=str(exc), latency_ms=latency_ms
            )
            self._audit.log_tool_error(tool_name, str(exc), latency_ms)
            logger.exception("Tool %s failed", tool_name)
            advice = ErrorDiagnoser.diagnose(tool_name, args, str(exc))
            tool_result = f"{tool_result}\n{advice.format_prompt()}"
            self._doom_detector.record_call(tool_name, args, tool_result)
            if self._active_plan:
                self._active_plan = self._planner.replan_on_failure(
                    self._active_plan,
                    self._active_plan.active_step().step_id if self._active_plan.active_step() else -1,
                    str(exc),
                )
            return tool_result

    def reset(self) -> None:
        """Clear conversation history, plan, and reset safety session states."""
        self._history.clear()
        self._active_plan = None
        self._doom_detector.reset()
        self._permissions.reset()
        self._rate_limiter.reset()
        self._audit.log_session_reset()

    def history_snapshot(self) -> list[dict]:
        return self._history.snapshot()

    @property
    def history(self) -> MessageHistory:
        return self._history

    @property
    def active_plan(self) -> Plan | None:
        return self._active_plan

    @property
    def permissions(self) -> PermissionManager:
        return self._permissions

    @property
    def rate_limiter(self) -> RateLimiter:
        return self._rate_limiter

    @property
    def audit_logger(self) -> AuditLogger:
        return self._audit

    # ── Internals ──────────────────────────────────────────────────────────────

    def _build_system_prompt(self, user_input: str) -> str:
        memories = ""
        if self._memory_fn:
            try:
                memories = self._memory_fn(user_input)
                if memories:
                    memories = f"Relevant memories:\n{memories}\n\n"
            except Exception as exc:
                logger.warning("Memory recall failed: %s", exc)

        plan_context = ""
        if self._active_plan and self._active_plan.steps:
            plan_context = f"\n{self._active_plan.format_prompt_context()}\n"

        return _SYSTEM_TEMPLATE.format(memories=memories, plan_context=plan_context)

    def _request_approval(self, tool_name: str, args: dict) -> bool:
        if self._approval_cb is None:
            logger.warning(
                "High-risk tool '%s' blocked — no approval callback configured.", tool_name
            )
            return False
        try:
            return self._approval_cb(tool_name, args)
        except Exception as exc:
            logger.error("Approval callback failed: %s", exc)
            return False
