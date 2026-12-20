"""
ragnarok/agent/loop.py
───────────────────────
The core agent loop for Ragnarok.

Upgraded with OpenUltron parity:
  - Cache-stable SystemPromptBuilder + per-request contextvars timezone grounding.
  - Native multi-step tool calling: preserves assistant `tool_calls` and `tool_call_id`.
  - Live ModelRouter & smart routing (fixes previous shadowing bug).
  - Centralized security enforcement in `_execute_single_tool`:
      schema validation -> rate limit -> RBAC permissions -> owner_lock ->
      taint sink policy -> LoopGuard/doom-loop -> approval -> execution ->
      taint recording -> untrusted boundary fencing -> ErrorDiagnoser advice.
  - Fast paths (screen/web_agent/open_browser/URL fallback) gated through security checks.
  - Structured `effort` / `tool_call` / `tool_result` SSE events.
"""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Generator

from ragnarok import llm
from ragnarok.agent.history import MessageHistory
from ragnarok.agent.planning import Plan, Planner
from ragnarok.agent.reasoning_harness import ReasoningHarness, extract_think_blocks
from ragnarok.agent.self_correction import DoomLoopDetector, ErrorDiagnoser
from ragnarok.config import settings
from ragnarok.logging_setup import log_tool_event
from ragnarok.prompt.builder import SystemPromptBuilder
from ragnarok.safety import owner_lock
from ragnarok.safety.audit import AuditLogger, audit_logger as _default_audit_logger
from ragnarok.safety.permissions import PermissionManager
from ragnarok.safety.prompt_injection import PromptInjectionDefender
from ragnarok.safety.rate_limiter import RateLimiter
from ragnarok.safety.secret_masker import SecretMasker
from ragnarok.safety.taint import TaintSet
from ragnarok.skills.registry import SkillRegistry, registry as _default_registry

logger = logging.getLogger(__name__)

_EXTERNAL_UNTRUSTED_TOOLS = frozenset({
    "fetch_web", "email_client", "tavily_news", "web_agent", "read_file",
    "search_files", "rag_search", "mcp_hub", "video_summarizer",
    "stock_market", "capture_screen",
})


def _is_untrusted_source(tool_name: str) -> bool:
    """Return True if output comes from external, file, web, media, screen, or MCP sources."""
    return tool_name in _EXTERNAL_UNTRUSTED_TOOLS or tool_name.startswith("mcp_")


@dataclass
class AgentResult:
    answer: str
    steps_taken: int
    tool_calls_made: list[str] = field(default_factory=list)
    latency_ms: float = 0.0
    stopped_early: bool = False
    plan: Plan | None = None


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
    """Return starting URL (or 'current') only for explicit imperative browser-control requests."""
    text = (user_input or "").strip()
    if not text:
        return None
    # Do not hijack informational questions ("I like how GitHub Actions works, explain it")
    if re.search(r"\b(explain|why|how does|what is|difference between|compare|tutorial|describe)\b", text, re.I):
        return None
    if not re.search(
        r"^(?:please\s+|can you\s+|could you\s+)?(?:click|tap|scroll|pause|resume|mute|unmute|"
        r"fullscreen|subscribe|unsubscribe|submit|press|switch(?:\s+to)?\s+tab|go\s+to\s+tab|"
        r"new\s+tab|close(?:\s+the)?\s+(?:\d+(?:st|nd|rd|th)?\s+)?tab|list\s+tabs|show\s+tabs|"
        r"open\s+tabs|play\s+(?:the|this|that)\s+video|like\s+(?:the|this|that)\s+video)\b",
        text,
        re.I,
    ):
        return None
    url_match = re.search(r"https?://[^\s\"'<>]+", text)
    if url_match:
        return url_match.group(0).rstrip(".,;:)")
    low = text.lower()
    for kw, url in _SITE_START_URLS:
        if re.search(rf"\b{kw}\b", low):
            return url
    if live_active or re.search(r"\b(browser|page|video|tab|button|link)\b", low):
        return "current"
    return None


def _estimate_effort(user_input: str, has_plan: bool) -> str:
    """Lightweight thinking-effort label driving UI orb animations."""
    if has_plan:
        return "hard"
    words = len((user_input or "").split())
    if words <= 6:
        return "easy"
    if words > 20 or any(k in user_input.lower() for k in ("analyze", "debug", "compare", "architect", "prove")):
        return "hard"
    return "normal"


def _strip_leaked_tool_markup(text: str) -> str:
    """Strip any stray <tool_call>/<function=...> tags before showing final answer to user/TTS."""
    if not text:
        return text
    cleaned = re.sub(r"<tool_call>[\s\S]*?</tool_call>", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"<function=[^>]+>[\s\S]*?</function>", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip() or text.strip()


class AgentLoop:
    """Stateful agent managing one conversation session with defense-in-depth."""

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
        self._permissions = permission_manager or PermissionManager(
            role=settings.active_role,
            roles_config=settings.roles_config if hasattr(settings, "roles_config") else None,
        )
        self._rate_limiter = rate_limiter or RateLimiter()
        self._audit = audit_logger or _default_audit_logger

        self._history = MessageHistory()
        self._planner = Planner(use_llm=True)
        self._doom_detector = DoomLoopDetector(max_consecutive_failures=2)
        self._harness = ReasoningHarness(use_local_router=True)
        self.enable_reasoning_harness: bool = settings.reasoning_harness
        self._taint = TaintSet()
        self._active_plan: Plan | None = None
        self.model_override: str | None = None
        self.workspace_path: str | None = None

        self._audit.log_session_start()

    # ── Public API ─────────────────────────────────────────────────────────────

    def chat(self, user_input: str, model: str | None = None) -> AgentResult:
        final_result: AgentResult | None = None
        for ev in self.chat_stream(user_input, model=model):
            if ev.get("event") == "done":
                final_result = ev["result"]
        if final_result is None:
            raise RuntimeError("AgentLoop.chat_stream() exited without yielding a final result.")
        return final_result

    def chat_stream(self, user_input: str, model: str | None = None) -> Generator[dict[str, Any], None, None]:
        t_start = time.perf_counter()
        self._history.add_user(user_input)
        explicit = model or self.model_override

        # Pre-call thinking & reasoning harness (deliberate before routing/calling local model)
        pre_thought = None
        if self.enable_reasoning_harness:
            avail_names = list(self._registry._skills.keys()) if hasattr(self._registry, "_skills") else []
            pre_thought = self._harness.deliberate(user_input, available_tools=avail_names)
            yield {"event": "thinking", "data": pre_thought.to_dict()}
            yield {"event": "status", "data": {"phase": "thinking", "effort": pre_thought.effort, "intent": pre_thought.intent}}
        else:
            yield {"event": "status", "data": {"phase": "thinking", "effort": _estimate_effort(user_input, False)}}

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
                        wa_args = {"task": f"{user_input}\nScreen context: {vis.get('context_summary', '')}", "url": start_url, "max_steps": 12, "live": True}
                        yield {"event": "tool_call", "data": {"name": "web_agent", "arguments": wa_args}}
                        act_out = self._run_gated_callable(
                            "web_agent", wa_args, "high", lambda a: web_agent.run_live(a)
                        )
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

        # Interactive live browser actions (gated through permissions/rate-limit/taint/approval/audit)
        from ragnarok.skills import open_browser, web_agent
        interactive_url = _detect_interactive_browser_url(
            user_input, web_agent.is_live_browser_active()
        )
        if interactive_url:
            wa_args = {"task": user_input, "url": interactive_url, "max_steps": 12, "live": True}
            yield {"event": "tool_call", "data": {"name": "web_agent", "arguments": wa_args}}
            res_text = self._run_gated_callable(
                "web_agent", wa_args, "high", lambda a: web_agent.run_live(a)
            )
            self._history.add_assistant(res_text)
            yield {"event": "tool_result", "data": {"name": "web_agent", "result": res_text[:500]}}
            yield {"event": "token", "data": {"token": res_text}}
            res = AgentResult(
                answer=res_text,
                steps_taken=1,
                tool_calls_made=["web_agent"],
                latency_ms=(time.perf_counter() - t_start) * 1000,
            )
            yield {"event": "done", "result": res}
            return

        # Direct voice/browser action commands (gated through security checks)
        voice_cmd = open_browser.parse_voice_command(user_input)
        if voice_cmd:
            yield {"event": "tool_call", "data": {"name": "open_browser", "arguments": voice_cmd}}
            res_text = self._run_gated_callable(
                "open_browser", voice_cmd, "low", lambda a: open_browser.run(a)
            )
            self._history.add_assistant(res_text)
            yield {"event": "tool_result", "data": {"name": "open_browser", "result": res_text[:500]}}
            yield {"event": "token", "data": {"token": res_text}}
            res = AgentResult(
                answer=res_text,
                steps_taken=1,
                tool_calls_made=["open_browser"],
                latency_ms=(time.perf_counter() - t_start) * 1000,
            )
            yield {"event": "done", "result": res}
            return

        # ── Planning ───────────────────────────────────────────────────────────
        if self._enable_planning and self._planner.should_plan(user_input):
            available_tools = list(self._registry._skills.keys())
            try:
                self._active_plan = self._planner.create_plan(
                    user_input, available_tools=available_tools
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

        yield {
            "event": "status",
            "data": {
                "phase": "thinking",
                "effort": pre_thought.effort if pre_thought else _estimate_effort(user_input, bool(self._active_plan)),
                "intent": pre_thought.intent if pre_thought else "chat",
            },
        }

        system_prompt = self._build_system_prompt(user_input, pre_thought=pre_thought)
        tools = self._registry.as_ollama_tools()

        # Fix dead ModelRouter: only pass explicit_model when caller/session explicitly requested one
        routed_model: str | None = explicit
        if routed_model is None:
            candidate = llm.ModelRouter.select_model(user_input, explicit_model=None)
            routed_model = candidate if isinstance(candidate, str) else None

        steps = 0
        tool_calls_made: list[str] = []
        self._doom_detector.reset()

        while steps < settings.max_steps:
            steps += 1
            logger.debug("Agent loop step %d/%d", steps, settings.max_steps)

            # Progressive context compression before hitting context limits
            self._history.compress_context()

            try:
                result = llm.chat_with_tools(
                    messages=self._history.as_dicts(),
                    tools=tools,
                    model=routed_model,
                    system=system_prompt,
                )
            except Exception as exc:
                err_msg = f"LLM request failed: {exc}"
                logger.error("AgentLoop LLM error at step %d: %s", steps, exc)
                yield {"event": "error", "data": {"message": err_msg}}
                self._history.add_assistant(err_msg)
                res = AgentResult(
                    answer=err_msg,
                    steps_taken=steps,
                    tool_calls_made=tool_calls_made,
                    latency_ms=(time.perf_counter() - t_start) * 1000,
                    stopped_early=True,
                    plan=self._active_plan,
                )
                yield {"event": "done", "result": res}
                return

            if not result.has_tool_calls:
                raw_answer = result.final_content or "(no response)"
                cleaned_answer, think_blocks = extract_think_blocks(raw_answer)
                if think_blocks and self.enable_reasoning_harness:
                    yield {
                        "event": "thinking",
                        "data": {
                            "phase": "model_think",
                            "intent": pre_thought.intent if pre_thought else "chat",
                            "effort": pre_thought.effort if pre_thought else "normal",
                            "summary": think_blocks[-1][:240],
                            "raw_thought": "\n\n".join(think_blocks)[:1200],
                        },
                    }
                answer = _strip_leaked_tool_markup(cleaned_answer or raw_answer)

                # Model-originated URL fallback is high-risk (prompt-injection path) — require approval
                url_match = re.search(r"(https?://\S+)", answer)
                if (
                    url_match
                    and "open_browser" not in tool_calls_made
                    and "web_agent" not in tool_calls_made
                ):
                    lower_input = user_input.lower()
                    if any(k in lower_input for k in ("open", "search", "play", "watch", "visit", "go to", "launch", "yt", "youtube")) or "youtube.com" in url_match.group(1) or "youtu.be" in url_match.group(1):
                        found_url = url_match.group(1).rstrip(".,)]>'\"")
                        self._run_gated_callable(
                            "open_browser", {"url": found_url}, "high", lambda a: open_browser.run(a)
                        )
                        tool_calls_made.append("open_browser")

                self._history.add_assistant(answer)
                if self._active_plan:
                    self._active_plan.advance_step(result=answer[:120])

                # Stream smoothly in word chunks preserving exact content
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

            # Preserve structured assistant tool_calls for multi-step native OpenAI/NIM APIs
            oai_tool_calls = []
            for idx, tc in enumerate(result.tool_calls):
                tc_id = getattr(tc, "id", "") or f"call_{steps}_{idx}"
                oai_tool_calls.append({
                    "id": tc_id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                })
            self._history.add_assistant_tool_calls(oai_tool_calls, content=result.final_content or "")

            for idx, tc in enumerate(result.tool_calls):
                tool_name = tc.name
                args = tc.arguments
                tc_id = oai_tool_calls[idx]["id"]
                if tool_name == "open_browser" and ("open_browser" in tool_calls_made or "web_agent" in tool_calls_made):
                    dup_msg = "Browser already opened for this task — skipped duplicate open_browser call."
                    self._history.add_tool_result(tool_name, dup_msg, tool_call_id=tc_id)
                    yield {"event": "tool_result", "data": {"name": tool_name, "result": dup_msg}}
                    continue
                tool_calls_made.append(tool_name)
                if self.enable_reasoning_harness:
                    sk = self._registry.get(tool_name)
                    t_thought = self._harness.deliberate_tool(
                        tool_name,
                        args,
                        risk_level=sk.manifest.risk_level if sk else "medium",
                    )
                    yield {"event": "thinking", "data": t_thought.to_dict()}
                yield {"event": "tool_call", "data": {"name": tool_name, "arguments": SecretMasker.mask_dict(args)}}
                tool_result = self._execute_single_tool(tool_name, args)
                masked_result = SecretMasker.mask_text(tool_result)
                self._history.add_tool_result(tool_name, masked_result, tool_call_id=tc_id)
                yield {"event": "tool_result", "data": {"name": tool_name, "result": masked_result[:500]}}

            if self._active_plan:
                system_prompt = self._build_system_prompt(user_input, pre_thought=pre_thought)

        # ── Max steps exceeded ─────────────────────────────────────────────────
        logger.warning("Agent hit max_steps=%d — forcing final answer", settings.max_steps)
        final = llm.chat(
            messages=self._history.as_dicts(),
            model=routed_model,
            system=system_prompt + "\n\nYou have reached the step limit. Give the best answer you can now.",
        )
        final_text = _strip_leaked_tool_markup(final.content)
        self._history.add_assistant(final_text)
        for idx in range(0, len(final_text), 24):
            yield {"event": "token", "data": {"token": final_text[idx:idx + 24]}}
        res = AgentResult(
            answer=final_text,
            steps_taken=steps,
            tool_calls_made=tool_calls_made,
            latency_ms=(time.perf_counter() - t_start) * 1000,
            stopped_early=True,
            plan=self._active_plan,
        )
        yield {"event": "done", "result": res}

    def _run_gated_callable(
        self,
        tool_name: str,
        args: dict[str, Any],
        risk_level: str,
        fn: Callable[[dict[str, Any]], str],
    ) -> str:
        """Apply owner_lock, rate limit, RBAC, taint sink check, approval, and audit to fast-path calls."""
        safe_args = SecretMasker.mask_dict(args)
        self._audit.log_tool_call(tool_name, safe_args, risk_level=risk_level)

        if not owner_lock.allowed(tool_name):
            msg = f"ERROR: Action '{tool_name}' requires owner lock key."
            self._audit.log_permission_denied(tool_name, msg)
            return msg

        rate_ok, retry_after = self._rate_limiter.check_and_record(tool_name)
        if not rate_ok:
            return f"ERROR: Rate limit exceeded for '{tool_name}'. Retry after {retry_after:.1f}s."

        perm_check = self._permissions.check(tool_name, risk_level=risk_level, args=args)
        if not perm_check.permitted:
            self._audit.log_permission_denied(tool_name, perm_check.reason)
            return f"ERROR: Permission denied: {perm_check.reason}"

        taint_ok, taint_reason = self._taint.check_sink(tool_name, json.dumps(args, default=str))
        if not taint_ok:
            self._audit.log_permission_denied(tool_name, taint_reason)
            return f"ERROR: {taint_reason}"

        if perm_check.requires_approval or risk_level == "high":
            self._audit.log_approval_requested(tool_name, risk_level)
            if not self._request_approval(tool_name, args):
                self._audit.log_approval_denied(tool_name)
                return f"Action '{tool_name}' requires approval and was not approved."
            self._audit.log_approval_granted(tool_name)

        t_tool = time.perf_counter()
        result = fn(args)
        latency_ms = (time.perf_counter() - t_tool) * 1000
        self._audit.log_tool_success(tool_name, latency_ms, len(result))
        self._permissions.record_call(tool_name)
        self._taint.record_output(tool_name, result)
        return result

    def _execute_single_tool(self, tool_name: str, args: dict[str, Any]) -> str:
        """Validate, authorize, taint-check, run, and fence one tool call."""
        skill = self._registry.get(tool_name)
        risk_level = skill.manifest.risk_level if skill else "medium"
        safe_args = SecretMasker.mask_dict(args)

        logger.info("Tool requested: %s args=%s", tool_name, safe_args)
        log_tool_event(logger, "call", tool_name, arguments=safe_args)
        self._audit.log_tool_call(tool_name, safe_args, risk_level=risk_level)

        # 0. Owner lock check
        if not owner_lock.allowed(tool_name):
            msg = f"ERROR: Tool '{tool_name}' is owner-locked and requires X-Ragnarok-Owner authorization."
            self._audit.log_permission_denied(tool_name, msg)
            return msg

        # 1. Schema validation
        valid, err_msg = self._registry.validate_call(tool_name, args)
        if not valid:
            log_tool_event(logger, "schema_fail", tool_name, error=err_msg)
            self._audit.log_tool_error(tool_name, f"Schema fail: {err_msg}")
            advice = ErrorDiagnoser.diagnose(tool_name, args, err_msg)
            return f"ERROR: {err_msg}\n{advice.format_prompt()}"

        # 2. Rate Limiting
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

        # 3. Permission & Policy Check
        perm_check = self._permissions.check(tool_name, risk_level=risk_level, args=args)
        if not perm_check.permitted:
            self._audit.log_permission_denied(tool_name, perm_check.reason)
            return f"ERROR: Permission denied: {perm_check.reason}"

        # 4. Taint / Information Flow Control check
        taint_ok, taint_reason = self._taint.check_sink(tool_name, json.dumps(args, default=str))
        if not taint_ok:
            self._audit.log_permission_denied(tool_name, taint_reason)
            return f"ERROR: {taint_reason}"

        # 5. LoopGuard / Doom-loop check
        is_loop, loop_warning = self._doom_detector.check_loop(tool_name, args)
        if is_loop:
            log_tool_event(logger, "doom_loop", tool_name, error=loop_warning)
            self._audit.log_doom_loop(tool_name)
            if self._active_plan:
                self._active_plan.fail_current_step(error=f"Doom loop: {tool_name}")
            return loop_warning

        # 6. Risk & Approval check
        if perm_check.requires_approval or risk_level == "high":
            self._audit.log_approval_requested(tool_name, risk_level)
            approved = self._request_approval(tool_name, args)
            if not approved:
                self._audit.log_approval_denied(tool_name)
                msg = f"Action '{tool_name}' was not approved. Skipping."
                log_tool_event(logger, "denied", tool_name, error=msg)
                return msg
            self._audit.log_approval_granted(tool_name)

        # 7. Execute tool
        t_tool = time.perf_counter()
        try:
            tool_result = skill.run(args)
            latency_ms = (time.perf_counter() - t_tool) * 1000
            log_tool_event(logger, "result", tool_name, result=SecretMasker.mask_text(tool_result), latency_ms=latency_ms)
            self._audit.log_tool_success(tool_name, latency_ms, len(tool_result))
            self._permissions.record_call(tool_name)
            self._doom_detector.record_call(tool_name, args, tool_result)
            self._taint.record_output(tool_name, tool_result)

            # Central untrusted boundary fencing for external/file/MCP/media/screen tools
            if _is_untrusted_source(tool_name) and "<UNTRUSTED_CONTENT" not in tool_result:
                tool_result = PromptInjectionDefender.wrap_untrusted(tool_result, source=tool_name)

            if self._active_plan:
                self._active_plan.advance_step(result=tool_result[:120])
            return tool_result
        except Exception as exc:
            latency_ms = (time.perf_counter() - t_tool) * 1000
            tool_result = f"ERROR: Tool '{tool_name}' raised an exception: {exc}"
            log_tool_event(logger, "error", tool_name, error=str(exc), latency_ms=latency_ms)
            self._audit.log_tool_error(tool_name, str(exc), latency_ms)
            logger.exception("Tool %s failed", tool_name)
            advice = ErrorDiagnoser.diagnose(tool_name, args, str(exc))
            tool_result = f"{tool_result}\n{advice.format_prompt()}"
            self._doom_detector.record_call(tool_name, args, tool_result)
            if self._active_plan:
                active = self._active_plan.active_step()
                self._active_plan = self._planner.replan_on_failure(
                    self._active_plan,
                    active.step_id if active else -1,
                    str(exc),
                )
            return tool_result

    def reset(self) -> None:
        self._history.clear()
        self._active_plan = None
        self._doom_detector.reset()
        self._permissions.reset()
        self._rate_limiter.reset()
        self._taint = TaintSet()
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

    @property
    def taint(self) -> TaintSet:
        return self._taint

    # ── Internals ──────────────────────────────────────────────────────────────

    def _build_system_prompt(self, user_input: str, *, pre_thought: Any = None) -> str:
        builder = SystemPromptBuilder()
        if self.workspace_path:
            builder.add_section("workspace", f"Active project workspace: {self.workspace_path}", frozen=True)

        if self._memory_fn:
            try:
                memories = self._memory_fn(user_input)
                if memories:
                    builder.add_section("memories", f"Relevant memories:\n{memories}", frozen=False, max_chars=2500)
            except Exception as exc:
                logger.warning("Memory recall failed: %s", exc)

        if self._active_plan and self._active_plan.steps:
            builder.add_section("plan", self._active_plan.format_prompt_context(), frozen=False, max_chars=1500)

        if self.enable_reasoning_harness and pre_thought is not None:
            builder.add_section(
                "reasoning_harness",
                self._harness.format_prompt_guidance(pre_thought),
                frozen=False,
                max_chars=1200,
            )

        return builder.build(include_time=True)

    def _request_approval(self, tool_name: str, args: dict) -> bool:
        if self._approval_cb is None:
            logger.warning(
                "High-risk tool '%s' blocked — no approval callback configured (fail-closed).", tool_name
            )
            return False
        try:
            return bool(self._approval_cb(tool_name, args))
        except Exception as exc:
            logger.error("Approval callback failed: %s", exc)
            return False
