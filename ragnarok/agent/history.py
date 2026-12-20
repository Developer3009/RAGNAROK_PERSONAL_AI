"""
ragnarok/agent/history.py
─────────────────────────
Message history manager for the agent loop.

Upgraded with OpenUltron parity:
  - Preserves assistant `tool_calls` and `tool_call_id` for native multi-step
    OpenAI-compatible & Ollama tool calling.
  - Atomic turn-group trimming (never orphans tool_call / tool result pairs).
  - 4-stage progressive context compression (`compress_context`).
  - `from_snapshot()` enforces trimming on restore.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from ragnarok.config import settings

Role = Literal["system", "user", "assistant", "tool"]

_CHARS_PER_TOKEN: int = 4
_REPLY_HEADROOM_TOKENS: int = 512


@dataclass
class Message:
    role: Role
    content: str
    tool_name: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.role == "tool":
            if self.tool_name:
                d["tool_name"] = self.tool_name
                d["name"] = self.tool_name
            if self.tool_call_id:
                d["tool_call_id"] = self.tool_call_id
        elif self.role == "assistant" and self.tool_calls:
            d["tool_calls"] = self.tool_calls
        return d


class MessageHistory:
    """
    Maintains an ordered list of messages and compresses/trims cleanly to fit context.
    """

    def __init__(
        self,
        max_turns: int | None = None,
        max_context_chars: int = 24_000,
    ) -> None:
        self._max_turns = max_turns or settings.history_turns
        self._max_context_chars = max_context_chars
        self._messages: list[Message] = []

    # ── Mutation ───────────────────────────────────────────────────────────────

    def add(self, role: Role, content: str, **kwargs: Any) -> None:
        self._messages.append(Message(role=role, content=content, **kwargs))
        self._trim()

    def add_user(self, text: str) -> None:
        self.add("user", text)

    def add_assistant(self, text: str, tool_calls: list[dict[str, Any]] | None = None) -> None:
        self.add("assistant", text, tool_calls=tool_calls)

    def add_assistant_tool_calls(self, tool_calls: list[dict[str, Any]], content: str = "") -> None:
        """Record an assistant turn emitting structured tool calls (preserving multi-step APIs)."""
        self.add("assistant", content, tool_calls=tool_calls)

    def add_tool_result(
        self,
        tool_name: str,
        result: str,
        tool_call_id: str | None = None,
    ) -> None:
        self._messages.append(
            Message(
                role="tool",
                content=result,
                tool_name=tool_name,
                tool_call_id=tool_call_id,
            )
        )
        self._trim()

    def clear(self) -> None:
        self._messages.clear()

    # ── Query ──────────────────────────────────────────────────────────────────

    def as_dicts(self) -> list[dict[str, Any]]:
        return [m.to_dict() for m in self._messages]

    def total_chars(self) -> int:
        return sum(len(m.content or "") for m in self._messages)

    def __len__(self) -> int:
        return len(self._messages)

    def __repr__(self) -> str:
        return f"MessageHistory(messages={len(self._messages)}, chars={self.total_chars()})"

    # ── 4-Stage Progressive Context Compression & Atomic Trimming ──────────────

    def compress_context(self, max_chars: int | None = None) -> None:
        """
        Progressive recovery adapted from OpenUltron's LoopGuard.compress_context():
          1. Truncate old role=tool bodies (>600 chars) excluding the last 2 messages.
          2. Drop oldest atomic non-system turn groups (user -> assistant/tool...).
          3. Drop middle turn groups keeping system + head + tail.
          4. Emergency floor: keep system messages + last 4 messages.
        """
        budget = max_chars if max_chars is not None else self._max_context_chars
        if self.total_chars() <= budget:
            return

        # Stage 1: Truncate older tool payloads; if still over budget, trim any single oversized tool payload
        cutoff = max(0, len(self._messages) - 2)
        for i in range(cutoff):
            msg = self._messages[i]
            if msg.role == "tool" and len(msg.content) > 600:
                msg.content = msg.content[:400] + "\n[...compressed tool output...]\n" + msg.content[-120:]
        if self.total_chars() > budget:
            per_tool_cap = max(300, budget // 2)
            for msg in self._messages:
                if msg.role == "tool" and len(msg.content) > per_tool_cap:
                    msg.content = (
                        msg.content[: per_tool_cap - 140]
                        + "\n[...compressed tool output...]\n"
                        + msg.content[-100:]
                    )
        if self.total_chars() <= budget:
            return

        # Stage 2: Drop oldest atomic turn groups
        self._drop_oldest_turn_group_until(budget)
        if self.total_chars() <= budget:
            return

        # Stage 3: Drop middle messages while preserving system + last 4
        system_msgs = [m for m in self._messages if m.role == "system"]
        non_sys = [m for m in self._messages if m.role != "system"]
        if len(non_sys) > 4:
            self._messages = system_msgs + non_sys[-4:]
            if self.total_chars() <= budget:
                return

        # Stage 4: Hard floor — trim content of oldest remaining non-system message
        for m in self._messages:
            if m.role != "system" and len(m.content) > 500:
                m.content = m.content[:450] + "...[truncated]"
                if self.total_chars() <= budget:
                    break

    def _drop_oldest_turn_group_until(self, budget_chars: int) -> None:
        while True:
            user_msgs = [m for m in self._messages if m.role == "user"]
            over_turns = len(user_msgs) > self._max_turns
            over_chars = self.total_chars() > budget_chars
            if not (over_turns or over_chars):
                break

            # Find first non-system message index
            first_idx = next((i for i, m in enumerate(self._messages) if m.role != "system"), None)
            if first_idx is None:
                break

            # Never remove the only remaining message if it's the latest user turn
            non_sys_count = sum(1 for m in self._messages if m.role != "system")
            if non_sys_count <= 1:
                break

            # Group an assistant tool_calls message with its contiguous following tool messages
            end_idx = first_idx + 1
            msg = self._messages[first_idx]
            if msg.role == "assistant" and msg.tool_calls:
                while end_idx < len(self._messages) and self._messages[end_idx].role == "tool":
                    end_idx += 1
            elif msg.role == "user":
                # If over_turns, drop the whole user turn until the next user message
                if over_turns:
                    while end_idx < len(self._messages) and self._messages[end_idx].role != "user":
                        end_idx += 1
                else:
                    # Only over_chars: drop this user msg + attached orphan tool outputs
                    while end_idx < len(self._messages) and self._messages[end_idx].role == "tool":
                        end_idx += 1

            # Avoid clearing the entire non-system list in one swing
            if end_idx - first_idx >= non_sys_count:
                self._messages.pop(first_idx)
            else:
                del self._messages[first_idx:end_idx]

    def _trim(self) -> None:
        # Stage 1: Compress oversized tool outputs before dropping whole turn groups
        if self.total_chars() > self._max_context_chars:
            cutoff = max(0, len(self._messages) - 2)
            for i in range(cutoff):
                msg = self._messages[i]
                if msg.role == "tool" and len(msg.content) > 600:
                    msg.content = msg.content[:400] + "\n[...compressed...]\n" + msg.content[-120:]
        if self.total_chars() > self._max_context_chars:
            per_tool_cap = max(300, self._max_context_chars // 2)
            for msg in self._messages:
                if msg.role == "tool" and len(msg.content) > per_tool_cap:
                    msg.content = (
                        msg.content[: per_tool_cap - 140]
                        + "\n[...compressed...]\n"
                        + msg.content[-100:]
                    )
        self._drop_oldest_turn_group_until(self._max_context_chars)

    # ── Snapshot / restore ────────────────────────────────────────────────────

    def snapshot(self) -> list[dict[str, Any]]:
        return [
            {
                "role": m.role,
                "content": m.content,
                "tool_name": m.tool_name,
                "tool_call_id": m.tool_call_id,
                "tool_calls": m.tool_calls,
            }
            for m in self._messages
        ]

    @classmethod
    def from_snapshot(cls, data: list[dict[str, Any]], **kwargs: Any) -> "MessageHistory":
        h = cls(**kwargs)
        for d in data:
            h._messages.append(
                Message(
                    role=d["role"],
                    content=d["content"],
                    tool_name=d.get("tool_name"),
                    tool_call_id=d.get("tool_call_id"),
                    tool_calls=d.get("tool_calls"),
                )
            )
        h._trim()
        return h
