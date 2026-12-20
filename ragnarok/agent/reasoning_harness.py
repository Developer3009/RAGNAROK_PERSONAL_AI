"""
ragnarok/agent/reasoning_harness.py
───────────────────────────────────
Pre-call Thinking & Reasoning Harness for local models (Ollama / OpenAI-compat).

Before Ragnarok calls a local model or executes a tool, this harness runs a fast
structured deliberation pass:
  1. Classifies intent, complexity/effort (`easy` | `normal` | `hard`), risk tier,
     and likely tools (using heuristics immediately, with optional local-router
     refinement when Ollama is reachable).
  2. Builds a compact `PreCallThought` (goal, strategy, tool rationale, safety
     check, verification criterion) surfaced via SSE `thinking` events.
  3. Injects a concise reasoning checklist into the dynamic prompt suffix so
     smaller local models think step-by-step before acting or answering.
  4. Extracts and strips `<think>...</think>` blocks emitted by reasoning models
     (Qwen3, DeepSeek-R1, Nemotron, etc.) so thoughts are shown in a dedicated UI
     reasoning card while the final answer and TTS stay clean.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Sequence

logger = logging.getLogger(__name__)

_THINK_BLOCK_RE = re.compile(r"<think>([\s\S]*?)</think>", re.IGNORECASE)

_INTENT_RULES: list[tuple[str, re.Pattern[str], list[str]]] = [
    ("browser_control", re.compile(r"\b(click|tap|scroll|pause|resume|mute|unmute|fullscreen|tab|fill|submit|like|subscribe)\b", re.I), ["web_agent"]),
    ("app_launch", re.compile(r"\b(open|launch|start)\s+(youtube|gmail|google|github|maps|spotify|calculator|calc|notepad|vs\s*code|vscode|terminal|files|explorer|firefox|chrome|vlc|discord|slack|telegram|settings|system\s+monitor)\b", re.I), ["open_browser"]),
    ("screen_vision", re.compile(r"\b(screen|screenshot|see|look\s+at|on\s+my\s+screen|shared\s+screen|gui)\b", re.I), ["capture_screen", "gui_action"]),
    ("memory", re.compile(r"\b(remember|save\s+this|forget|note\s+down|my\s+preference)\b", re.I), ["remember", "add_note"]),
    ("files_rag", re.compile(r"\b(read\s+file|write\s+file|search\s+files|list\s+dir|folder|document|pdf|rag|codebase)\b", re.I), ["rag_search", "search_files", "read_file", "list_dir"]),
    ("code", re.compile(r"\b(python|javascript|typescript|sql|bash|code|debug|traceback|bug|refactor|script|function|class|regex)\b", re.I), ["code_interpreter", "read_file"]),
    ("web_fetch", re.compile(r"\b(fetch|https?://|news|latest|headline|stock|price|ticker)\b", re.I), ["fetch_web", "tavily_news", "stock_market"]),
    ("schedule", re.compile(r"\b(remind|schedule|calendar|agenda|meeting|todo|task|automation)\b", re.I), ["agenda_manager", "automation_manager"]),
    ("time", re.compile(r"\b(what\s+time|current\s+time|date\s+today|day\s+is\s+it)\b", re.I), ["get_time"]),
]

_HIGH_RISK_WORDS = re.compile(r"\b(delete|remove|overwrite|write\s+file|execute|run\s+code|click|type|submit|send\s+email)\b", re.I)


def extract_think_blocks(text: str) -> tuple[str, list[str]]:
    """
    Split `<think>...</think>` blocks out of a model response.

    Returns:
        (clean_answer, list_of_thought_strings)
    """
    if not text or "<think>" not in text.lower():
        return text, []
    thoughts = [m.group(1).strip() for m in _THINK_BLOCK_RE.finditer(text) if m.group(1).strip()]
    cleaned = _THINK_BLOCK_RE.sub("", text).strip()
    return cleaned, thoughts


@dataclass
class PreCallThought:
    """Structured reasoning snapshot emitted before calling a local model or tool."""

    phase: str                  # "pre_llm" | "pre_tool" | "model_think"
    goal: str
    intent: str
    effort: str                 # "easy" | "normal" | "hard"
    risk_tier: str              # "low" | "medium" | "high"
    needs_tools: bool
    suggested_tools: list[str] = field(default_factory=list)
    strategy: str = ""
    safety_check: str = ""
    verify_criterion: str = ""
    raw_thought: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "goal": self.goal,
            "intent": self.intent,
            "effort": self.effort,
            "risk_tier": self.risk_tier,
            "needs_tools": self.needs_tools,
            "suggested_tools": self.suggested_tools,
            "strategy": self.strategy,
            "safety_check": self.safety_check,
            "verify_criterion": self.verify_criterion,
            "summary": self.summary(),
            "raw_thought": self.raw_thought[:1200] if self.raw_thought else "",
        }

    def summary(self) -> str:
        if self.raw_thought and not self.strategy:
            return self.raw_thought[:240]
        tools = ", ".join(self.suggested_tools) if self.suggested_tools else "direct reasoning"
        return (
            f"Intent: {self.intent} | Effort: {self.effort} | Risk: {self.risk_tier} | "
            f"Plan: {self.strategy} ({tools}). Verify: {self.verify_criterion}"
        )


class ReasoningHarness:
    """Lightweight pre-call thinking & reasoning harness for local models."""

    def __init__(self, *, use_local_router: bool = False) -> None:
        self.use_local_router = use_local_router

    def deliberate(
        self,
        user_input: str,
        *,
        available_tools: Sequence[str] | None = None,
        has_plan: bool = False,
    ) -> PreCallThought:
        """Analyze the user request before invoking the local LLM."""
        text = (user_input or "").strip()
        avail = set(available_tools or ())

        intent = "chat"
        suggested: list[str] = []
        for label, pat, tools in _INTENT_RULES:
            if pat.search(text):
                intent = label
                suggested = [t for t in tools if (not avail or t in avail)]
                break

        # Optional refinement from local tiny router when available & heuristic is generic
        if intent == "chat" and self.use_local_router:
            try:
                from ragnarok import llm
                if llm.is_local_router_available():
                    routed = llm.route_intent_local(text)
                    if routed:
                        intent = routed
            except Exception:
                pass

        words = len(text.split())
        if has_plan or words > 22 or intent in ("code", "screen_vision", "browser_control"):
            effort = "hard"
        elif words <= 6 and intent in ("chat", "time", "app_launch"):
            effort = "easy"
        else:
            effort = "normal"

        risk_tier = "high" if _HIGH_RISK_WORDS.search(text) or intent in ("browser_control", "screen_vision") else (
            "medium" if suggested and intent in ("files_rag", "web_fetch", "code") else "low"
        )
        needs_tools = bool(suggested)

        if needs_tools:
            strategy = f"Gather/act using {', '.join(suggested[:3])} first, then synthesize a concise answer"
            verify = "Confirm tool output succeeded without errors before responding"
        else:
            strategy = "Answer directly with grounded reasoning and clear structure"
            verify = "Check answer is accurate, concise, and does not fabricate tool results"

        safety = (
            "Confirm SSRF/PathSandbox/credential rails; do not touch password/PIN/OTP fields."
            if risk_tier in ("medium", "high")
            else "Standard low-risk read/chat turn; keep output concise."
        )

        return PreCallThought(
            phase="pre_llm",
            goal=text[:180],
            intent=intent,
            effort=effort,
            risk_tier=risk_tier,
            needs_tools=needs_tools,
            suggested_tools=suggested,
            strategy=strategy,
            safety_check=safety,
            verify_criterion=verify,
        )

    def deliberate_tool(
        self,
        tool_name: str,
        args: dict[str, Any],
        *,
        risk_level: str = "low",
    ) -> PreCallThought:
        """Produce a concise pre-tool reasoning & safety check before executing a tool."""
        arg_keys = ", ".join(sorted(str(k) for k in (args or {}).keys())) or "none"
        return PreCallThought(
            phase="pre_tool",
            goal=f"Invoke tool '{tool_name}'",
            intent="tool_execution",
            effort="normal" if risk_level != "high" else "hard",
            risk_tier=risk_level,
            needs_tools=True,
            suggested_tools=[tool_name],
            strategy=f"Validate args ({arg_keys}), run '{tool_name}', inspect result for errors",
            safety_check=f"RBAC + rate limit + taint sink + sandbox checks for risk='{risk_level}'",
            verify_criterion="Ensure output is non-empty, safe, and directly answers the current step",
        )

    @staticmethod
    def format_prompt_guidance(thought: PreCallThought) -> str:
        """
        Compact prompt-suffix block guiding smaller local models to think & reason
        before calling tools or answering.
        """
        tools_line = ", ".join(thought.suggested_tools) if thought.suggested_tools else "none required unless needed"
        return (
            "PRE-CALL REASONING HARNESS (think before acting):\n"
            f"- Detected intent: {thought.intent} | Effort: {thought.effort} | Risk: {thought.risk_tier}\n"
            f"- Candidate tools: {tools_line}\n"
            f"- Strategy: {thought.strategy}\n"
            f"- Safety check: {thought.safety_check}\n"
            "- Before outputting your answer or tool call, briefly reason through the goal, "
            "verify required arguments match the tool schema, and check the tool result before finalizing. "
            "You may place private step-by-step reasoning inside <think>...</think> tags."
        )
