"""
ragnarok/mcp/server.py
──────────────────────
Exposes Ragnarok's skills as a standard Model Context Protocol (MCP 2025-11-25)
server over JSON-RPC 2.0 (stdio or HTTP dispatch), complete with
`readOnlyHint` / `destructiveHint` tool annotations and fail-closed RBAC,
RateLimiter, owner_lock, and SecretMasker audit logging (OpenUltron parity).
"""

from __future__ import annotations

import json
import sys
from typing import Any

from ragnarok.safety import owner_lock
from ragnarok.safety.audit import AuditLogger, audit_logger as _default_audit
from ragnarok.safety.permissions import PermissionManager
from ragnarok.safety.rate_limiter import RateLimiter
from ragnarok.safety.secret_masker import SecretMasker
from ragnarok.skills.registry import SkillRegistry

_PROTOCOL_VERSION = "2025-11-25"
_DEFAULT_EXPOSED = frozenset({
    "get_time", "rag_search", "read_file", "list_dir", "search_files",
    "agenda_manager", "stock_market", "tavily_news", "remember",
})


class RagnarokMCPServer:
    """JSON-RPC 2.0 MCP server wrapping a Ragnarok SkillRegistry."""

    def __init__(
        self,
        registry: SkillRegistry,
        *,
        allowed_tools: set[str] | frozenset[str] | None = None,
        permissions: PermissionManager | None = None,
        rate_limiter: RateLimiter | None = None,
        audit: AuditLogger | None = None,
    ) -> None:
        self._registry = registry
        self._allowed = frozenset(allowed_tools) if allowed_tools is not None else _DEFAULT_EXPOSED
        self._permissions = permissions or PermissionManager()
        self._rate_limiter = rate_limiter or RateLimiter()
        self._audit = audit or _default_audit

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        """Process one JSON-RPC 2.0 message and return a response dict (or None for notifications)."""
        req_id = req.get("id")
        method = str(req.get("method") or "")
        params = req.get("params") or {}

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": _PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "ragnarok-mcp", "version": "2.0"},
                },
            }

        if method == "tools/list":
            tools = []
            for sk in self._registry.all_skills():
                if sk.manifest.name not in self._allowed:
                    continue
                risk = sk.manifest.risk_level
                tools.append({
                    "name": sk.manifest.name,
                    "description": sk.manifest.description,
                    "inputSchema": {
                        "type": "object",
                        "properties": sk.manifest.parameters,
                        "required": sk.manifest.required,
                    },
                    "annotations": {
                        "readOnlyHint": risk == "low",
                        "destructiveHint": risk == "high",
                    },
                })
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

        if method == "tools/call":
            t_name = str(params.get("name") or "")
            t_args = params.get("arguments") or {}
            if t_name not in self._allowed:
                return self._error(req_id, -32601, f"Tool '{t_name}' is not exposed via MCP.")
            if not owner_lock.allowed(t_name):
                return self._error(req_id, -32001, f"Tool '{t_name}' is owner-locked.")

            sk = self._registry.get(t_name)
            if sk is None:
                return self._error(req_id, -32601, f"Tool '{t_name}' not found.")

            ok, retry_after = self._rate_limiter.check_and_record(t_name)
            if not ok:
                return self._error(req_id, -32029, f"Rate limit exceeded; retry in {retry_after:.1f}s.")

            perm = self._permissions.check(t_name, risk_level=sk.manifest.risk_level, args=t_args)
            if not perm.permitted or sk.manifest.risk_level == "high":
                return self._error(req_id, -32003, f"MCP refused tool '{t_name}': {perm.reason or 'high-risk blocked'}")

            valid, err = self._registry.validate_call(t_name, t_args)
            if not valid:
                return self._error(req_id, -32602, err)

            self._audit.log_tool_call(t_name, SecretMasker.mask_dict(t_args), risk_level=sk.manifest.risk_level)
            try:
                out = sk.run(t_args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": SecretMasker.mask_text(str(out))}],
                        "isError": False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Error: {exc}"}],
                        "isError": True,
                    },
                }

        return self._error(req_id, -32601, f"Method '{method}' not found.")

    @staticmethod
    def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def serve_stdio(self) -> None:
        """Run blocking JSON-RPC stdio server loop."""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError:
                continue
            resp = self.handle_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
