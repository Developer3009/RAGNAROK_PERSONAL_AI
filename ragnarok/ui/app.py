"""
ragnarok/ui/app.py
──────────────────
Phase 7: Local interface and transparency backend.
FastAPI web application bound to localhost with token authentication.

Exposes endpoints for:
  - System status & hardware telemetry (CPU, RAM, model, uptime)
  - Interactive chat with AgentLoop and Swarm (streaming / step explainability)
  - Memory Manager: search, view, edit, pin/unpin, delete (with confirmation), export
  - Approvals: list pending high-risk requests, approve, deny, edit parameters
  - Execution Log: timeline of plans, tool selections, rationales, arguments, results
  - Settings: model selection, roles, allowed folders, triggers
  - Security: token rotation, audit log integrity verification, swarm endpoints

Security hardening applied:
  - CORS locked to localhost origins only
  - CSRF / Origin guard dependency on all mutating endpoints
  - Per-IP sliding-window rate limiter (30 req/min)
  - Input length + control-char validation on all user text fields
  - HMAC-SHA256 signed audit log entries (tamper detection)
  - Automatic UI token rotation every 30 minutes
  - Content-Security-Policy, X-Frame-Options, X-Content-Type-Options headers
"""

from __future__ import annotations

import atexit
import base64
from contextlib import asynccontextmanager
import json
import logging
import os
import secrets
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, List, Optional

import psutil
from fastapi import Depends, FastAPI, HTTPException, Header, Query, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from ragnarok import llm
from ragnarok.agent.email_scheduler import EmailScheduler
from ragnarok.agent.loop import AgentLoop, AgentResult
from ragnarok.agent.sessions import SessionManager, extract_artifacts
from ragnarok.agent.swarm import SwarmOrchestrator, SwarmResult
from ragnarok.channels.bridge import ChannelMessage, get_channel_bridge
from ragnarok.config import settings
from ragnarok.memory.agenda import CalendarEvent, TodoTask, get_agenda_db
from ragnarok.memory.knowledge_graph import get_kg
from ragnarok.memory.rag import get_rag_store
from ragnarok.memory.recall import MemoryStore
from ragnarok.onboarding import get_onboarding_status
from ragnarok.safety.approval import ApprovalDecision, ApprovalManager, ApprovalStatus
from ragnarok.safety.audit_integrity import get_audit_signer
from ragnarok.safety.csrf_guard import require_local_origin
from ragnarok.safety.input_guard import InputValidator, check_ip_rate_limit
from ragnarok.safety.permissions import PermissionManager
from ragnarok.safety.sandbox import PathSandbox, SandboxViolation
from ragnarok.safety.token_rotation import get_rotator
from ragnarok.skills.code_interpreter import get_artifacts_root
from ragnarok.skills.registry import SkillRegistry, registry as default_registry
from ragnarok.triggers.automations import AutomationManager, get_automation_manager
from ragnarok.vision.screen_analyzer import analyze_screen_frame, get_screen_metadata

logger = logging.getLogger(__name__)

# Directory paths
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
START_TIME = time.time()

# ── Security Token ─────────────────────────────────────────────────────────────
# Generate a random token on startup or use environment / token file
TOKEN_FILE = settings.knowledge_dir / "ui_token.txt"
if os.environ.get("RAGNAROK_UI_TOKEN"):
    ACTIVE_TOKEN = os.environ["RAGNAROK_UI_TOKEN"]
elif TOKEN_FILE.exists():
    try:
        ACTIVE_TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()
    except Exception:
        ACTIVE_TOKEN = secrets.token_urlsafe(16)
else:
    ACTIVE_TOKEN = secrets.token_urlsafe(16)
    try:
        TOKEN_FILE.write_text(ACTIVE_TOKEN, encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not persist UI token to %s: %s", TOKEN_FILE, exc)


# Initialise token rotator with the loaded/generated token
_rotator = get_rotator(initial_token=ACTIVE_TOKEN)


def _schedule_token_broadcast(new_token: str) -> None:
    import asyncio
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_broadcast_new_token(new_token))
    except RuntimeError:
        pass


_rotator.register_rotation_callback(_schedule_token_broadcast)


async def _broadcast_new_token(new_token: str) -> None:
    """Push the new token to all connected browser WebSocket clients."""
    dead: list[WebSocket] = []
    for ws in list(_token_ws_clients):
        try:
            await ws.send_json({"type": "token_rotated", "token": new_token})
        except Exception:
            dead.append(ws)
    for ws in dead:
        try:
            _token_ws_clients.remove(ws)
        except ValueError:
            pass


def verify_token(
    x_ragnarok_token: Optional[str] = Header(None, alias="X-Ragnarok-Token"),
    token: Optional[str] = Query(None),
) -> str:
    """Verifies the token via TokenRotator (actually revokes expired rotated tokens)."""
    _rotator.maybe_rotate()

    provided = x_ragnarok_token or token
    if not provided:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing Ragnarok security token",
        )
    if _rotator.is_valid(provided):
        return provided

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing Ragnarok security token",
    )


# ── Persistent SQLite WAL + FTS5 Execution Trace Store ────────────────────────
class ExecutionTraceStore:
    def __init__(self, max_records: int = 200) -> None:
        from ragnarok.traces.store import TraceStore
        self.records: list[dict[str, Any]] = []
        self.max_records = max_records
        self._db = TraceStore(max_rows=max(2000, max_records))

    def add_record(self, record: dict[str, Any]) -> None:
        self.records.append(record)
        if len(self.records) > self.max_records:
            self.records.pop(0)
        try:
            self._db.record({
                "query": record.get("user_query", ""),
                "answer": record.get("answer", ""),
                "model": record.get("model", ""),
                "route": record.get("agent", "loop"),
                "steps": record.get("steps_taken", 0),
                "tools": record.get("tool_calls", []),
                "latency_ms": record.get("latency_ms", 0.0),
                "stopped_early": record.get("stopped_early", False),
                "ok": not bool(record.get("error")),
                "error": record.get("error", ""),
            })
        except Exception as exc:
            logger.debug("TraceStore persistence skipped: %s", exc)

    def get_all(self, limit: int = 50) -> list[dict[str, Any]]:
        if self.records:
            return list(reversed(self.records[-limit:]))
        persisted = self._db.list(limit=limit)
        return [
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(r["timestamp"])),
                "user_query": r["query"],
                "answer": r["answer"],
                "steps_taken": r["steps"],
                "tool_calls": r["tools"],
                "latency_ms": r["latency_ms"],
                "agent": r["route"],
                "saved_usd": r["saved_usd"],
            }
            for r in persisted
        ]

    def analyze(self) -> dict[str, Any]:
        return self._db.analyze()


trace_store = ExecutionTraceStore()
_audit_signer = get_audit_signer()

# ── Screen Sharing & Multimodal Vision Buffer ─────────────────────────────────
_latest_screen_frame: dict[str, Any] = {
    "image_bytes": None,
    "timestamp": 0.0,
    "width": 0,
    "height": 0,
    "format": "PNG",
    "source": "none",
}

def get_latest_screen_frame() -> dict[str, Any]:
    return _latest_screen_frame

# WebSocket clients subscribed to token rotation events
_token_ws_clients: list[WebSocket] = []


# ── Global Application State ──────────────────────────────────────────────────
class AppState:
    def __init__(self) -> None:
        self.approval_manager = ApprovalManager(auto_approve=settings.auto_approve)
        self.permission_manager = PermissionManager(
            role=settings.active_role,
            roles_config=getattr(settings, "roles_config", None),
        )
        self.registry = default_registry
        self.registry.load_all()
        self.store = MemoryStore()
        self.agent = AgentLoop(
            registry=self.registry,
            approval_cb=lambda tool, args: self.approval_manager.request_approval(
                tool_name=tool, args=args
            ).is_approved,
            memory_fn=lambda q: self.store.recall_as_prompt(q),
            permission_manager=self.permission_manager,
        )
        self.swarm = SwarmOrchestrator(
            registry=self.registry,
            approval_cb=lambda tool, args: self.approval_manager.request_approval(
                tool_name=tool, args=args
            ).is_approved,
            memory_fn=lambda q: self.store.recall_as_prompt(q),
            enable_speculative=False,
        )
        self.sessions = SessionManager(
            registry=self.registry,
            approval_cb=lambda tool, args: self.approval_manager.request_approval(
                tool_name=tool, args=args
            ).is_approved,
            memory_fn=lambda q: self.store.recall_as_prompt(q),
        )
        self.sessions.set_permission_manager(self.permission_manager)
        self.rag = get_rag_store()
        self.channels = get_channel_bridge()
        self.channels.set_handler(self._handle_channel_message)
        self.automations = AutomationManager(
            agent_factory=lambda: AgentLoop(
                registry=self.registry,
                approval_cb=lambda tool, args: self.approval_manager.request_approval(
                    tool_name=tool, args=args
                ).is_approved,
                memory_fn=lambda q: self.store.recall_as_prompt(q),
                permission_manager=self.permission_manager,
            ),
            memory_store=self.store,
            channel_bridge=self.channels,
        )

    def _handle_channel_message(self, msg: ChannelMessage) -> str:
        res = self.agent.chat(f"[{msg.channel}:{msg.sender_name or msg.sender_id}] {msg.text}")
        return res.answer


state = AppState()

_SHUTDOWN_UNLOADED = False


def _shutdown_unload_ollama_once() -> None:
    global _SHUTDOWN_UNLOADED
    if _SHUTDOWN_UNLOADED or settings.ollama_keep_alive != -1:
        return
    _SHUTDOWN_UNLOADED = True
    from ragnarok import llm as _llm
    _llm.unload_ollama_models()


@asynccontextmanager
async def _app_lifespan(_app: FastAPI):
    yield
    _shutdown_unload_ollama_once()


atexit.register(_shutdown_unload_ollama_once)

# ── FastAPI App Setup ─────────────────────────────────────────────────────────
app = FastAPI(
    title="Ragnarok Local AI Interface",
    description="Local interface and transparency dashboard for the Ragnarok AI Agent",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=_app_lifespan,
    dependencies=[Depends(require_local_origin)],
)


# ── Security Headers Middleware (inside CORSMiddleware so OPTIONS preflights work) ──
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject security headers on every response (skipping OPTIONS preflights)."""

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.tailwindcss.com "
            "https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "connect-src 'self' ws://localhost:* ws://127.0.0.1:*; "
            "img-src 'self' data: blob:; "
            "media-src 'self' blob:; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none';"
        )
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(self), microphone=(self), payment=()"
        return response


app.add_middleware(SecurityHeadersMiddleware)

# CORSMiddleware added LAST so it sits OUTERMOST (handles preflight + error headers)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://127.0.0.1",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:7788",
        "http://127.0.0.1:7788",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["X-Ragnarok-Token", "X-Ragnarok-Phone", "X-Ragnarok-Owner", "Content-Type", "Authorization"],
)


# ── Pydantic Request Models ───────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User prompt message")
    session_id: Optional[str] = None
    model: Optional[str] = None


class SessionCreateRequest(BaseModel):
    title: str = "New Session"
    workspace_path: str = ""
    model_override: str = ""


class SessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    workspace_path: Optional[str] = None


class RAGIngestPathRequest(BaseModel):
    path: str = Field(..., min_length=1)


class RAGUploadRequest(BaseModel):
    file_name: str = Field(..., min_length=1)
    content_base64: Optional[str] = None
    text_content: Optional[str] = None


class ProviderConfigRequest(BaseModel):
    provider: Optional[str] = None
    openai_base_url: Optional[str] = None
    openai_api_key: Optional[str] = None
    model_main: Optional[str] = None
    model_small: Optional[str] = None
    model_code: Optional[str] = None
    model_vision: Optional[str] = None


class ClipboardAskRequest(BaseModel):
    text: str = Field(..., min_length=1)
    session_id: Optional[str] = None


class AutomationNLRequest(BaseModel):
    instruction: str = Field(..., min_length=3)


class AutomationCreateRequest(BaseModel):
    name: str = Field(..., min_length=1)
    prompt_template: str = Field(..., min_length=1)
    trigger_type: str = "manual"
    schedule_spec: str = ""
    output_target: str = "log"
    output_path: str = ""
    local_only: bool = True


class MemoryCreateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    kind: str = "episodic"
    importance: float = 0.5
    pinned: bool = False


class MemoryUpdateRequest(BaseModel):
    text: Optional[str] = None
    importance: Optional[float] = None
    pinned: Optional[bool] = None


class ApprovalActionRequest(BaseModel):
    status: str = Field(..., description="'approved', 'denied', or 'edited'")
    edited_args: Optional[dict[str, Any]] = None
    comment: str = ""


class SettingsUpdateRequest(BaseModel):
    active_role: Optional[str] = None
    approval_timeout_sec: Optional[float] = None
    auto_approve: Optional[bool] = None
    reasoning_harness: Optional[bool] = None
    daily_brief_time: Optional[str] = None


# ── Status & Telemetry ────────────────────────────────────────────────────────
@app.get("/api/status")
def get_system_status(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Returns current hardware load, active models, memories count, and role."""
    try:
        cpu_pct = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        ram_used = round(mem.used / (1024 * 1024), 1)
        ram_total = round(mem.total / (1024 * 1024), 1)
    except Exception:
        cpu_pct = 0.0
        ram_used = 0.0
        ram_total = 0.0

    prov_status = llm.get_provider_status()
    return {
        "status": "online",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "cpu_percent": cpu_pct,
        "ram_used_mb": ram_used,
        "ram_total_mb": ram_total,
        "provider": prov_status["provider"],
        "models": prov_status["models"],
        "ollama_url": settings.ollama_url,
        "openai_base_url": prov_status["openai_base_url"],
        "active_role": settings.active_role,
        "memory_count": state.store.count(),
        "allowed_folders": [str(f) for f in settings.allowed_folders],
        "registered_skills": [s.manifest.name for s in state.registry.all_skills()],
        "pending_approvals_count": len(state.approval_manager.get_pending_requests()),
        "auto_approve": bool(state.approval_manager.auto_approve),
        "reasoning_harness": bool(state.agent.enable_reasoning_harness),
        "ollama_keep_alive": settings.ollama_keep_alive,
        "kv_keep_until_exit": settings.ollama_keep_alive == -1,
    }


# ── Chat Endpoint ─────────────────────────────────────────────────────────────
@app.post("/api/chat")
def chat_with_agent(
    req: ChatRequest,
    request: Request,
    _: str = Depends(verify_token),
    _ip: None = Depends(check_ip_rate_limit),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Execute a turn with the Ragnarok agent and return explainable steps."""
    # Validate & sanitise user input
    try:
        safe_message = InputValidator.validate_chat_message(req.message)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    t0 = time.perf_counter()
    active_agent = state.agent
    if req.session_id:
        try:
            active_agent = state.sessions.get_agent(req.session_id)
            state.sessions.append_message(req.session_id, "user", safe_message)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"Session '{req.session_id}' not found")

    res: AgentResult = active_agent.chat(safe_message, model=req.model) if req.model else active_agent.chat(safe_message)
    latency_ms = (time.perf_counter() - t0) * 1000
    artifacts = extract_artifacts(res.answer)

    if req.session_id:
        state.sessions.append_message(
            req.session_id,
            "assistant",
            res.answer,
            tool_calls=res.tool_calls_made,
            artifacts=artifacts,
        )

    plan_data = None
    if res.plan:
        plan_data = {
            "goal": res.plan.goal,
            "steps": [asdict(s) for s in res.plan.steps],
            "is_complete": res.plan.is_complete,
            "current_step": res.plan.current_step,
        }

    trace_entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "session_id": req.session_id,
        "user_query": safe_message,
        "answer": res.answer,
        "steps_taken": res.steps_taken,
        "tool_calls": res.tool_calls_made,
        "artifacts": artifacts,
        "latency_ms": round(latency_ms, 1),
        "plan": plan_data,
        "stopped_early": res.stopped_early,
        "agent": "loop",
    }
    trace_store.add_record(trace_entry)
    # Persist redacted entry into Merkle SHA-256 chain AND signed HMAC log
    from ragnarok.safety.secret_masker import SecretMasker
    from ragnarok.safety.vault import audit_with_merkle
    redacted_trace = SecretMasker.mask_dict(trace_entry)
    audit_with_merkle("chat_turn", tool_name="agent_loop", details={"steps": res.steps_taken, "tools": res.tool_calls_made, "latency_ms": round(latency_ms, 1)})
    signed_line = _audit_signer.sign_entry(redacted_trace)
    try:
        signed_log = settings.log_dir / "security_audit_signed.jsonl"
        signed_log.parent.mkdir(parents=True, exist_ok=True)
        with open(signed_log, "a", encoding="utf-8") as sf:
            sf.write(signed_line + "\n")
    except Exception as exc:
        logger.debug("Signed audit append skipped: %s", exc)
    return trace_entry


@app.post("/api/chat/stream")
def chat_with_agent_stream(
    req: ChatRequest,
    request: Request,
    _: str = Depends(verify_token),
    _ip: None = Depends(check_ip_rate_limit),
    _origin: None = Depends(require_local_origin),
):
    """Server-Sent Events (SSE) streaming chat endpoint."""
    try:
        safe_message = InputValidator.validate_chat_message(req.message)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    active_agent = state.agent
    if req.session_id:
        try:
            active_agent = state.sessions.get_agent(req.session_id)
            state.sessions.append_message(req.session_id, "user", safe_message)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"Session '{req.session_id}' not found")

    def _event_generator():
        t0 = time.perf_counter()
        try:
            stream_iter = active_agent.chat_stream(safe_message, model=req.model) if req.model else active_agent.chat_stream(safe_message)
            for ev in stream_iter:
                ev_type = ev.get("event", "message")
                if ev_type == "done":
                    res: AgentResult = ev["result"]
                    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                    artifacts = extract_artifacts(res.answer)
                    if req.session_id:
                        state.sessions.append_message(
                            req.session_id,
                            "assistant",
                            res.answer,
                            tool_calls=res.tool_calls_made,
                            artifacts=artifacts,
                        )
                    payload = {
                        "session_id": req.session_id,
                        "answer": res.answer,
                        "steps_taken": res.steps_taken,
                        "tool_calls": res.tool_calls_made,
                        "artifacts": artifacts,
                        "latency_ms": latency_ms,
                        "stopped_early": res.stopped_early,
                    }
                    trace_store.add_record({
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "user_query": safe_message,
                        **payload,
                        "agent": "loop",
                    })
                    yield f"event: done\ndata: {json.dumps(payload)}\n\n"
                else:
                    yield f"event: {ev_type}\ndata: {json.dumps(ev.get('data', {}))}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(_event_generator(), media_type="text/event-stream")


# ── Swarm Chat Endpoint (Innovation #4) ───────────────────────────────────────
@app.post("/api/swarm/chat")
def swarm_chat(
    req: ChatRequest,
    request: Request,
    _: str = Depends(verify_token),
    _ip: None = Depends(check_ip_rate_limit),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """
    Route a user request through the Multi-Agent Swarm:
    ArchitectAgent → ExecutorAgent → SecurityAuditorAgent.
    Returns the audited answer with routing metadata.
    """
    try:
        safe_message = InputValidator.validate_chat_message(req.message)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    swarm_result: SwarmResult = state.swarm.run(safe_message)

    trace_entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "user_query": safe_message,
        "answer": swarm_result.answer,
        "steps_taken": swarm_result.steps_taken,
        "tool_calls": swarm_result.tool_calls_made,
        "latency_ms": round(swarm_result.latency_ms, 1),
        "agent": swarm_result.agent_path,
        "plan_summary": swarm_result.plan_summary,
        "audit": {
            "passed": swarm_result.audit.passed,
            "risk_score": round(swarm_result.audit.risk_score, 3),
            "findings": swarm_result.audit.findings,
        },
    }
    trace_store.add_record(trace_entry)
    return trace_entry


# ── Chat History Endpoints ───────────────────────────────────────────────────
@app.get("/api/chat/history")
def get_chat_history(
    limit: int = 50, _: str = Depends(verify_token)
) -> list[dict[str, Any]]:
    """Retrieve recent chat history records."""
    return trace_store.get_all(limit=limit)


@app.delete("/api/chat/history")
def clear_chat_history(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Clear in-memory chat history records."""
    trace_store.records.clear()
    return {"status": "cleared", "count": 0}


# ── Security: Token rotation ───────────────────────────────────────────────────
@app.post("/api/security/rotate-token")
def rotate_token(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Manually rotate the UI authentication token immediately."""
    new_token = _rotator.force_rotate()
    return {"status": "rotated", "hint": f"New token ends with ...{new_token[-6:]}"}


@app.get("/api/security/audit-verify")
def verify_audit_log(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Verify both Merkle SHA-256 audit chain and signed HMAC audit log."""
    from ragnarok.safety.vault import verify_audit_integrity
    merkle_res = verify_audit_integrity()
    signed_file = settings.log_dir / "security_audit_signed.jsonl"
    hmac_res = _audit_signer.verify_log_file(signed_file) if signed_file.exists() else {"valid": True, "entries": 0}
    return {
        "valid": bool(merkle_res.get("valid") and hmac_res.get("valid")),
        "merkle": merkle_res,
        "hmac": hmac_res,
    }


def _extract_ws_token(websocket: WebSocket) -> str:
    """Authenticate WS via Authorization: Bearer or Sec-WebSocket-Protocol (no query URL leak)."""
    auth = websocket.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    proto = websocket.headers.get("sec-websocket-protocol", "")
    if proto:
        for part in proto.split(","):
            p = part.strip()
            if p.startswith("ragnarok.key.b64url."):
                raw = p[len("ragnarok.key.b64url."):]
                pad = "=" * ((4 - len(raw) % 4) % 4)
                try:
                    return base64.urlsafe_b64decode(raw + pad).decode("utf-8")
                except Exception:
                    return ""
    return ""


@app.websocket("/ws/token")
async def token_websocket(websocket: WebSocket):
    """
    WebSocket channel for browser-side token rotation notifications.
    Accepts Authorization: Bearer or Sec-WebSocket-Protocol (ragnarok.auth.v1).
    """
    token = _extract_ws_token(websocket)
    if not token or not _rotator.is_valid(token):
        await websocket.close(code=1008)
        return
    subproto = "ragnarok.auth.v1" if "ragnarok.auth.v1" in websocket.headers.get("sec-websocket-protocol", "") else None
    await websocket.accept(subprotocol=subproto)
    _token_ws_clients.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        try:
            _token_ws_clients.remove(websocket)
        except ValueError:
            pass

# ── Voice Endpoints ───────────────────────────────────────────────────────────
class VoiceSpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to speak aloud")


class VoiceTranscribeRequest(BaseModel):
    audio_base64: str = Field(..., min_length=8, description="Base64 or data-URL encoded audio (WebM/WAV/OGG)")
    model_size: str = "base"
    language: str = ""


class OmniAudioChatRequest(BaseModel):
    audio_base64: str = Field(..., min_length=8)
    audio_format: str = "wav"
    prompt: str = "Respond naturally to the spoken user audio."
    model: Optional[str] = None
    base_url: Optional[str] = None


@app.post("/api/voice/listen")
def voice_listen_api(
    duration_sec: float = 5.0,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Record speech from microphone and transcribe via local Whisper."""
    from ragnarok.skills import voice_listen
    try:
        transcript = voice_listen.run({"duration_sec": duration_sec})
        lower_t = (transcript or "").lower()
        if lower_t.startswith(("error:", "audio recording failed:", "transcription failed:")):
            return {"status": "error", "detail": transcript, "transcript": ""}
        return {"status": "success", "transcript": transcript}
    except Exception as exc:
        logger.error("voice_listen_api error: %s", exc)
        return {"status": "error", "detail": str(exc), "transcript": ""}


@app.post("/api/voice/transcribe")
def voice_transcribe_api(
    req: VoiceTranscribeRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Transcribe browser-recorded microphone audio (WebM/WAV/OGG) via local Whisper."""
    from ragnarok.skills import voice_listen
    try:
        raw_b64 = req.audio_base64.split(",", 1)[1] if "," in req.audio_base64 else req.audio_base64
        audio_bytes = base64.b64decode(raw_b64)
        transcript = voice_listen.transcribe_audio_bytes(
            audio_bytes,
            model_size=req.model_size or "base",
            language=req.language.strip() or None,
        )
        return {"status": "success", "transcript": transcript}
    except Exception as exc:
        logger.error("voice_transcribe_api error: %s", exc)
        return {"status": "error", "detail": str(exc), "transcript": ""}


@app.post("/api/voice/omni-chat")
def voice_omni_chat_api(
    req: OmniAudioChatRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Direct audio-to-text / audio-to-audio turn for vLLM-Omni (e.g. fishaudio/realtime1-mini-thinker or higurashi-ai/Haru-4B)."""
    try:
        raw_b64 = req.audio_base64.split(",", 1)[1] if "," in req.audio_base64 else req.audio_base64
        audio_bytes = base64.b64decode(raw_b64)
        out = llm.audio_chat(
            audio_bytes,
            audio_format=req.audio_format,
            prompt=req.prompt,
            model=req.model,
            base_url=req.base_url,
        )
        return {"status": "success", **out}
    except Exception as exc:
        logger.error("voice_omni_chat_api error: %s", exc)
        return {"status": "error", "detail": str(exc), "text": "", "audio_base64": ""}


@app.post("/api/voice/speak")
def voice_speak_api(
    req: VoiceSpeakRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Speak text aloud using local TTS engine."""
    from ragnarok.skills import voice_speak
    try:
        res = voice_speak.run({"text": req.text})
        return {"status": "success", "result": res}
    except Exception as exc:
        logger.error("voice_speak_api error: %s", exc)
        return {"status": "error", "detail": str(exc)}


# ── Memory Manager ────────────────────────────────────────────────────────────
@app.get("/api/memory")
def list_or_search_memories(
    query: str = "",
    kind: str = "",
    limit: int = 50,
    _: str = Depends(verify_token),
) -> list[dict[str, Any]]:
    """Retrieve all memories or search by semantic vector similarity / keyword."""
    if query.strip():
        # Semantic search with recall
        entries = state.store.recall(query=query.strip(), top_k=limit, kind_filter=kind or None)
    else:
        all_entries = state.store.list_all()
        if kind.strip():
            all_entries = [m for m in all_entries if m.kind == kind.strip()]
        entries = all_entries[:limit]

    return [asdict(m) for m in entries]


@app.post("/api/memory")
def add_memory(
    req: MemoryCreateRequest,
    request: Request,
    _: str = Depends(verify_token),
    _ip: None = Depends(check_ip_rate_limit),
) -> dict[str, Any]:
    """Add a new memory directly via the interface."""
    try:
        safe_text = InputValidator.validate_memory_text(req.text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    mid = state.store.remember(
        text=safe_text,
        kind=req.kind,
        importance=req.importance,
        pinned=req.pinned,
        source="ui_manual",
    )
    return {"id": mid, "status": "created"}


@app.put("/api/memory/{memory_id}")
def update_memory(
    memory_id: str,
    req: MemoryUpdateRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Update text, importance, or pin status of an existing memory."""
    ok = state.store.update(
        memory_id=memory_id,
        text=req.text,
        importance=req.importance,
        pinned=req.pinned,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found or no changes made")
    return {"id": memory_id, "status": "updated"}


class PinRequest(BaseModel):
    pinned: bool = True


@app.post("/api/memory/{memory_id}/pin")
@app.patch("/api/memory/{memory_id}/pin")
def pin_memory(
    memory_id: str,
    pinned: Optional[bool] = Query(None),
    body: Optional[PinRequest] = None,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Pin or unpin a memory to prevent or permit forgetting."""
    is_pinned = body.pinned if (body is not None) else (pinned if pinned is not None else True)
    state.store.pin(memory_id, pinned=is_pinned)
    return {"id": memory_id, "pinned": is_pinned}


@app.delete("/api/memory/{memory_id}")
def delete_memory(
    memory_id: str,
    confirm: bool = Query(False, description="Explicit confirmation required"),
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Permanently delete a memory. Requires confirm=True."""
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation (confirm=true) is required to permanently delete a memory.",
        )
    ok = state.store.delete(memory_id, allow_pinned=True)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"id": memory_id, "status": "deleted"}


@app.get("/api/memory/export")
def export_memories_json(_: str = Depends(verify_token)) -> Response:
    """Export all active memories formatted as JSON."""
    data = state.store.export_json()
    return Response(
        content=data,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="ragnarok_memories.json"'},
    )


# ── Agenda / Calendar / Todo REST Endpoints ───────────────────────────────────

class CalendarEventCreate(BaseModel):
    """Request body for creating a calendar event."""
    title: str = Field(..., min_length=1, max_length=500)
    start_time: str = Field(..., description="ISO 8601 datetime")
    end_time: str = Field(..., description="ISO 8601 datetime")
    description: str = Field("", max_length=2000)
    location: str = Field("", max_length=500)
    color: str = Field("#00dbe9", max_length=20)
    source: str = Field("manual", max_length=20)


class CalendarEventUpdate(BaseModel):
    """Request body for updating a calendar event (all fields optional)."""
    title: Optional[str] = Field(None, max_length=500)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = Field(None, max_length=2000)
    location: Optional[str] = Field(None, max_length=500)
    color: Optional[str] = Field(None, max_length=20)


class TodoTaskCreate(BaseModel):
    """Request body for creating a to-do task."""
    title: str = Field(..., min_length=1, max_length=500)
    due_date: str = Field(..., description="ISO 8601 datetime")
    priority: str = Field("medium", pattern="^(low|medium|high|urgent)$")
    description: str = Field("", max_length=2000)
    scheduled_time: str = Field("", max_length=50)
    tags: List[str] = Field(default_factory=list)
    source: str = Field("manual", max_length=20)


class TodoTaskUpdate(BaseModel):
    """Request body for updating a to-do task (all fields optional)."""
    title: Optional[str] = Field(None, max_length=500)
    due_date: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|urgent)$")
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|completed|cancelled)$")
    description: Optional[str] = Field(None, max_length=2000)
    scheduled_time: Optional[str] = Field(None, max_length=50)
    tags: Optional[List[str]] = None


class ParseEmailRequest(BaseModel):
    """Request body for AI email parsing and auto-scheduling."""
    email_text: str = Field(..., min_length=1, max_length=50_000)


@app.get("/api/calendar/events")
def list_calendar_events(
    start: Optional[str] = Query(None, description="ISO 8601 start filter"),
    end: Optional[str] = Query(None, description="ISO 8601 end filter"),
    limit: int = Query(500, ge=1, le=1000),
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """List calendar events, optionally filtered by date range."""
    db = get_agenda_db()
    events = db.list_events(start=start, end=end, limit=limit)
    from dataclasses import asdict as _asdict
    return {"events": [_asdict(e) for e in events], "count": len(events)}


@app.post("/api/calendar/events")
def create_calendar_event(
    body: CalendarEventCreate,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Create a new calendar event."""
    db = get_agenda_db()
    ev = db.create_event(
        title=body.title,
        start_time=body.start_time,
        end_time=body.end_time,
        description=body.description,
        location=body.location,
        color=body.color,
        source=body.source,
    )
    from dataclasses import asdict as _asdict
    return {"event": _asdict(ev), "status": "created"}


@app.put("/api/calendar/events/{event_id}")
def update_calendar_event(
    event_id: str,
    body: CalendarEventUpdate,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Update an existing calendar event."""
    db = get_agenda_db()
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    ev = db.update_event(event_id, **updates)
    if ev is None:
        raise HTTPException(status_code=404, detail=f"Event '{event_id}' not found")
    from dataclasses import asdict as _asdict
    return {"event": _asdict(ev), "status": "updated"}


@app.delete("/api/calendar/events/{event_id}")
def delete_calendar_event(
    event_id: str,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Permanently delete a calendar event."""
    db = get_agenda_db()
    ok = db.delete_event(event_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Event '{event_id}' not found")
    return {"id": event_id, "status": "deleted"}


@app.get("/api/todos")
def list_todos(
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    start: Optional[str] = Query(None, description="Filter by due_date start ISO"),
    end: Optional[str] = Query(None, description="Filter by due_date end ISO"),
    limit: int = Query(500, ge=1, le=1000),
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """List to-do tasks, optionally filtered by status, priority, and date range."""
    db = get_agenda_db()
    tasks = db.list_tasks(status=status, priority=priority, start=start, end=end, limit=limit)
    from dataclasses import asdict as _asdict
    return {"tasks": [_asdict(t) for t in tasks], "count": len(tasks)}


@app.post("/api/todos")
def create_todo(
    body: TodoTaskCreate,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Create a new to-do task."""
    db = get_agenda_db()
    task = db.create_task(
        title=body.title,
        due_date=body.due_date,
        priority=body.priority,
        description=body.description,
        scheduled_time=body.scheduled_time,
        tags=body.tags,
        source=body.source,
    )
    from dataclasses import asdict as _asdict
    return {"task": _asdict(task), "status": "created"}


@app.put("/api/todos/{task_id}")
def update_todo(
    task_id: str,
    body: TodoTaskUpdate,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Update an existing to-do task."""
    db = get_agenda_db()
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    task = db.update_task(task_id, **updates)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    from dataclasses import asdict as _asdict
    return {"task": _asdict(task), "status": "updated"}


@app.delete("/api/todos/{task_id}")
def delete_todo(
    task_id: str,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Permanently delete a to-do task."""
    db = get_agenda_db()
    ok = db.delete_task(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    return {"id": task_id, "status": "deleted"}


@app.post("/api/todos/{task_id}/toggle")
def toggle_todo(
    task_id: str,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Toggle a task between pending and completed."""
    db = get_agenda_db()
    task = db.toggle_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    from dataclasses import asdict as _asdict
    return {"task": _asdict(task), "status": "toggled"}


@app.post("/api/agenda/parse-email")
def parse_email_schedule(
    body: ParseEmailRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Parse raw email text with the local LLM and auto-schedule extracted events/tasks."""
    db = get_agenda_db()
    scheduler = EmailScheduler(agenda_db=db)
    result = scheduler.parse_and_schedule(body.email_text)
    return result


# ── Screen Sharing & Multimodal Vision Endpoints ──────────────────────────────

class ScreenAnalyzeRequest(BaseModel):
    """Request to inspect or ask questions about the shared laptop screen."""
    image_base64: Optional[str] = Field(None, description="Base64 encoded PNG/JPEG from browser screen share")
    question: Optional[str] = Field("Describe what you see on this screen in detail.", max_length=4000)
    vision_model: Optional[str] = Field("llava", max_length=100)


class ScreenStreamFrameRequest(BaseModel):
    """Periodic frame pushed from WebRTC screen share stream to keep the agent updated."""
    image_base64: str = Field(..., description="Base64 encoded image frame")
    width: Optional[int] = 0
    height: Optional[int] = 0


@app.post("/api/vision/analyze")
def analyze_screen(
    body: ScreenAnalyzeRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Analyze a shared laptop screen frame or capture the desktop using local vision AI."""
    image_bytes: bytes | None = None

    if body.image_base64:
        raw_b64 = body.image_base64
        if "," in raw_b64:
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            image_bytes = base64.b64decode(raw_b64)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid base64 image: {exc}")

        # Update in-memory buffer
        meta = get_screen_metadata(image_bytes)
        _latest_screen_frame["image_bytes"] = image_bytes
        _latest_screen_frame["timestamp"] = time.time()
        _latest_screen_frame["width"] = meta.get("width", 0)
        _latest_screen_frame["height"] = meta.get("height", 0)
        _latest_screen_frame["format"] = meta.get("format", "PNG")
        _latest_screen_frame["source"] = "browser_share"

    elif _latest_screen_frame.get("image_bytes") and (time.time() - _latest_screen_frame.get("timestamp", 0) < 60):
        # Use recent frame from stream
        image_bytes = _latest_screen_frame["image_bytes"]

    else:
        # Fallback to local desktop screenshot
        try:
            from ragnarok.skills.capture_screen import _capture_screenshot
            image_bytes = _capture_screenshot(1)
            meta = get_screen_metadata(image_bytes)
            _latest_screen_frame["image_bytes"] = image_bytes
            _latest_screen_frame["timestamp"] = time.time()
            _latest_screen_frame["width"] = meta.get("width", 0)
            _latest_screen_frame["height"] = meta.get("height", 0)
            _latest_screen_frame["format"] = meta.get("format", "PNG")
            _latest_screen_frame["source"] = "os_capture"
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Screen capture failed: {exc}")

    result = analyze_screen_frame(
        image_bytes=image_bytes,
        question=body.question or "",
        vision_model=body.vision_model or "llava",
    )
    return result


@app.post("/api/vision/stream-frame")
def stream_screen_frame(
    body: ScreenStreamFrameRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Receive a lightweight video frame from the browser's live screen share stream."""
    raw_b64 = body.image_base64
    if "," in raw_b64:
        raw_b64 = raw_b64.split(",", 1)[1]
    try:
        image_bytes = base64.b64decode(raw_b64)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid base64 frame: {exc}")

    meta = get_screen_metadata(image_bytes)
    _latest_screen_frame["image_bytes"] = image_bytes
    _latest_screen_frame["timestamp"] = time.time()
    _latest_screen_frame["width"] = meta.get("width", body.width or 0)
    _latest_screen_frame["height"] = meta.get("height", body.height or 0)
    _latest_screen_frame["format"] = meta.get("format", "JPEG")
    _latest_screen_frame["source"] = "browser_share"

    return {
        "status": "received",
        "timestamp": _latest_screen_frame["timestamp"],
        "width": _latest_screen_frame["width"],
        "height": _latest_screen_frame["height"],
    }


@app.get("/api/vision/screen-status")
def get_screen_status(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Check if the user is currently sharing their laptop screen with the agent."""
    has_frame = _latest_screen_frame.get("image_bytes") is not None
    ts = _latest_screen_frame.get("timestamp", 0.0)
    age = (time.time() - ts) if ts > 0 else -1.0
    is_active = has_frame and (age < 20.0)

    return {
        "active": is_active,
        "has_frame": has_frame,
        "timestamp": ts,
        "age_sec": round(age, 1) if age >= 0 else None,
        "width": _latest_screen_frame.get("width", 0),
        "height": _latest_screen_frame.get("height", 0),
        "source": _latest_screen_frame.get("source", "none"),
    }


class ScreenActRequest(BaseModel):
    task: str = Field(..., min_length=1, max_length=2000)
    url: Optional[str] = ""
    vision_model: Optional[str] = ""


class MediaSummarizeRequest(BaseModel):
    audio_base64: Optional[str] = None
    record_seconds: Optional[float] = 10.0
    prompt: Optional[str] = ""
    model_size: Optional[str] = "base"


def _resolve_screen_bytes(image_base64: str | None = None) -> bytes:
    if image_base64:
        raw_b64 = image_base64.split(",", 1)[1] if "," in image_base64 else image_base64
        image_bytes = base64.b64decode(raw_b64)
        meta = get_screen_metadata(image_bytes)
        _latest_screen_frame["image_bytes"] = image_bytes
        _latest_screen_frame["timestamp"] = time.time()
        _latest_screen_frame["width"] = meta.get("width", 0)
        _latest_screen_frame["height"] = meta.get("height", 0)
        _latest_screen_frame["format"] = meta.get("format", "PNG")
        _latest_screen_frame["source"] = "browser_share"
        return image_bytes
    if _latest_screen_frame.get("image_bytes") and (time.time() - _latest_screen_frame.get("timestamp", 0) < 60):
        return _latest_screen_frame["image_bytes"]
    from ragnarok.skills.capture_screen import _capture_screenshot
    return _capture_screenshot(1)


@app.post("/api/vision/screen-suggest")
def screen_suggest_api(
    body: ScreenAnalyzeRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Inspect the shared screen context and return actionable suggestions + web_agent task."""
    from ragnarok.vision.screen_analyzer import analyze_screen_and_suggest_actions
    try:
        image_bytes = _resolve_screen_bytes(body.image_base64)
        return analyze_screen_and_suggest_actions(
            image_bytes=image_bytes,
            user_goal=body.question or "",
            vision_model=body.vision_model or "",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Screen suggestion failed: {exc}")


@app.post("/api/vision/screen-act")
def screen_act_api(
    body: ScreenActRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Execute an action in the live browser based on the shared screen context."""
    from ragnarok.skills import web_agent
    from ragnarok.vision.screen_analyzer import analyze_screen_and_suggest_actions
    context_summary = ""
    detected_url = (body.url or "").strip()
    try:
        image_bytes = _resolve_screen_bytes(None)
        vis = analyze_screen_and_suggest_actions(image_bytes, user_goal=body.task, vision_model=body.vision_model or "")
        context_summary = vis.get("context_summary", "")
        if not detected_url:
            detected_url = vis.get("detected_url", "")
    except Exception:
        pass
    target_url = detected_url or ("current" if web_agent.is_live_browser_active() else "https://www.google.com")
    full_task = f"{body.task}\nCurrent screen context: {context_summary}" if context_summary else body.task
    result = web_agent.run_live({"task": full_task, "url": target_url, "max_steps": 12})
    return {"status": "success", "result": result, "context_summary": context_summary, "url": target_url}


@app.post("/api/media/summarize")
def media_summarize_api(
    body: MediaSummarizeRequest,
    _: str = Depends(verify_token),
    _origin: None = Depends(require_local_origin),
) -> dict[str, Any]:
    """Record live audio or transcribe an uploaded video/audio file via Whisper and summarize."""
    from ragnarok.skills import video_summarizer
    try:
        if body.audio_base64:
            raw_b64 = body.audio_base64.split(",", 1)[1] if "," in body.audio_base64 else body.audio_base64
            raw_bytes = base64.b64decode(raw_b64)
            return video_summarizer.summarize_media_bytes(
                raw_bytes=raw_bytes,
                prompt=body.prompt or "",
                model_size=body.model_size or "base",
            )
        out = video_summarizer.run({
            "record_seconds": body.record_seconds or 10.0,
            "prompt": body.prompt or "",
            "model_size": body.model_size or "base",
        })
        return {"status": "success", "summary": out, "transcript": ""}
    except Exception as exc:
        logger.error("media_summarize_api error: %s", exc)
        return {"status": "error", "summary": str(exc), "transcript": ""}



# ── Approvals Endpoint ────────────────────────────────────────────────────────
@app.get("/api/approvals")
def get_approvals(_: str = Depends(verify_token)) -> dict[str, Any]:
    """List pending high-risk tool approval requests and recent history."""
    pending = [asdict(r) for r in state.approval_manager.get_pending_requests()]
    history = [asdict(d) for d in state.approval_manager._history[-20:]]
    return {"pending": pending, "history": history}


@app.post("/api/approvals/{request_id}/respond")
def respond_approval(
    request_id: str,
    req: ApprovalActionRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """Approve, deny, or edit parameters for a pending high-risk tool execution."""
    try:
        st = ApprovalStatus(req.status.lower())
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{req.status}'. Must be approved, denied, or edited.",
        )

    ok = state.approval_manager.resolve_request(
        request_id=request_id,
        status=st,
        edited_args=req.edited_args,
        comment=req.comment,
    )
    if not ok:
        raise HTTPException(
            status_code=404,
            detail=f"Pending approval request '{request_id}' not found or already resolved.",
        )

    return {"request_id": request_id, "resolved_status": st.value}


# ── Execution Logs & Explainability ───────────────────────────────────────────
@app.get("/api/logs")
def get_execution_logs(
    limit: int = 50, _: str = Depends(verify_token)
) -> dict[str, Any]:
    """Returns the visual execution timeline and structured tool events."""
    recent_traces = trace_store.get_all(limit=limit)

    # Also parse recent tool log events from logs/ragnarok.jsonl if present
    tool_events: list[dict[str, Any]] = []
    log_file = Path("logs/ragnarok.jsonl")
    if log_file.exists():
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                        if "event" in record or "tool" in record or "_rk_tool" in record:
                            tool_events.append(record)
                    except Exception:
                        pass
        except Exception as exc:
            logger.warning("Error reading %s: %s", log_file, exc)

    return {
        "execution_traces": recent_traces,
        "recent_tool_events": tool_events[-limit:],
    }


# ── Settings Endpoint ─────────────────────────────────────────────────────────
@app.get("/api/settings")
def get_settings(_: str = Depends(verify_token)) -> dict[str, Any]:
    """Returns current configuration and risk levels per skill."""
    skills_info = []
    for s in state.registry.all_skills():
        skills_info.append(
            {
                "name": s.manifest.name,
                "description": s.manifest.description,
                "risk_level": s.manifest.risk_level,
                "required_permissions": s.manifest.required_permissions,
            }
        )

    return {
        "models": {
            "main": settings.model_main,
            "small": settings.model_small,
            "embed": settings.model_embed,
            "keep_alive": settings.ollama_keep_alive,
            "kv_keep_until_exit": settings.ollama_keep_alive == -1,
        },
        "safety": {
            "default_risk_level": settings.default_risk_level,
            "approval_timeout_sec": state.approval_manager.timeout_sec,
            "auto_approve": bool(state.approval_manager.auto_approve),
            "reasoning_harness": bool(state.agent.enable_reasoning_harness),
            "ollama_keep_alive": settings.ollama_keep_alive,
            "kv_keep_until_exit": settings.ollama_keep_alive == -1,
        },
        "permissions": {
            "active_role": settings.active_role,
            "roles": settings.roles_config,
        },
        "paths": {
            "allowed_folders": [str(p) for p in settings.allowed_folders],
            "knowledge_dir": str(settings.knowledge_dir),
            "inbox_dir": str(settings.inbox_dir),
        },
        "skills": skills_info,
        "scheduler": {
            "daily_brief_time": getattr(settings, "daily_brief_time", "08:00"),
        },
    }


@app.post("/api/settings")
def update_settings(
    req: SettingsUpdateRequest, _: str = Depends(verify_token)
) -> dict[str, Any]:
    """Updates active settings in memory (properly calls set_role on shared PermissionManager)."""
    if req.active_role:
        if hasattr(state.permission_manager, "set_role"):
            state.permission_manager.set_role(req.active_role)
        else:
            state.permission_manager.role = req.active_role
    if req.approval_timeout_sec is not None:
        state.approval_manager.timeout_sec = req.approval_timeout_sec
    if req.auto_approve is not None:
        state.approval_manager.auto_approve = bool(req.auto_approve)
    if req.reasoning_harness is not None:
        val = bool(req.reasoning_harness)
        state.agent.enable_reasoning_harness = val
        os.environ["RAGNAROK_REASONING_HARNESS"] = "true" if val else "false"
        for sess_agent in list(state.sessions._agents.values()):
            sess_agent.enable_reasoning_harness = val
    active_r = getattr(state.permission_manager, "role", None) or getattr(state.permission_manager, "active_role", settings.active_role)
    return {
        "status": "updated",
        "active_role": active_r,
        "approval_timeout_sec": state.approval_manager.timeout_sec,
        "auto_approve": bool(state.approval_manager.auto_approve),
        "reasoning_harness": bool(state.agent.enable_reasoning_harness),
        "ollama_keep_alive": settings.ollama_keep_alive,
        "kv_keep_until_exit": settings.ollama_keep_alive == -1,
    }

@app.get("/api/security/token")
def get_session_token(_origin: None = Depends(require_local_origin)) -> dict[str, str]:
    """Returns the active security token to verified local browser sessions."""
    current_tok = _rotator.active_token if _rotator else ACTIVE_TOKEN
    return {"token": current_tok}


# ── Multi-Session Workspaces API ──────────────────────────────────────────────
@app.get("/api/sessions")
def list_sessions(_: str = Depends(verify_token)) -> dict[str, Any]:
    return {"sessions": state.sessions.list_sessions()}


@app.post("/api/sessions")
def create_session(req: SessionCreateRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    sess = state.sessions.create_session(
        title=req.title,
        workspace_path=req.workspace_path,
        model_override=req.model_override,
    )
    return {"session": sess}


@app.get("/api/sessions/{session_id}")
def get_session_detail(session_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    sess = state.sessions.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session": sess, "messages": state.sessions.get_messages(session_id)}


@app.put("/api/sessions/{session_id}")
def update_session_detail(
    session_id: str,
    req: SessionUpdateRequest,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    sess = state.sessions.update_session(session_id, title=req.title, workspace_path=req.workspace_path)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session": sess}


@app.delete("/api/sessions/{session_id}")
def delete_session_detail(session_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    ok = state.sessions.delete_session(session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "deleted", "session_id": session_id}


# ── Hybrid Document & Codebase RAG API ────────────────────────────────────────
@app.get("/api/rag/documents")
def list_rag_documents(_: str = Depends(verify_token)) -> dict[str, Any]:
    return {"documents": state.rag.list_documents()}


@app.post("/api/rag/ingest")
def ingest_rag_path(req: RAGIngestPathRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    sandbox = PathSandbox(allowed_dirs=settings.allowed_folders)
    try:
        safe_path = sandbox.validate(req.path, must_exist=True)
    except SandboxViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if safe_path.is_dir():
        return state.rag.ingest_directory(safe_path)
    return state.rag.ingest_file(safe_path)


_MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB upload safety cap
_ALLOWED_UPLOAD_EXTS = {
    ".txt", ".md", ".markdown", ".pdf", ".docx", ".csv", ".tsv",
    ".json", ".yaml", ".yml", ".toml", ".html", ".htm", ".py", ".js", ".ts", ".tsx",
}


@app.post("/api/rag/upload")
def upload_rag_document(req: RAGUploadRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.safety.sandbox import is_sensitive_file

    safe_name = Path(req.file_name).name
    if not safe_name or safe_name.startswith(".") or ":" in safe_name:
        raise HTTPException(status_code=400, detail="Invalid or hidden file_name")
    if is_sensitive_file(safe_name):
        raise HTTPException(status_code=403, detail=f"Upload of sensitive filename '{safe_name}' is blocked.")
    ext = Path(safe_name).suffix.lower() or ".txt"
    if ext not in _ALLOWED_UPLOAD_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported upload extension '{ext}'.")

    if req.content_base64:
        raw_b64 = req.content_base64.split(",", 1)[1] if "," in req.content_base64 else req.content_base64
        if len(raw_b64) > int(_MAX_UPLOAD_BYTES * 1.4):
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 25 MB limit.")
        data = base64.b64decode(raw_b64)
        if len(data) > _MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Decoded upload exceeds 25 MB limit.")
        dest_dir = (settings.knowledge_dir / "uploads").resolve()
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = (dest_dir / safe_name).resolve()
        try:
            dest_path.relative_to(dest_dir)
        except ValueError:
            raise HTTPException(status_code=403, detail="Upload path escaped allowed directory.")
        dest_path.write_bytes(data)
        return state.rag.ingest_file(dest_path, force=True)
    if req.text_content is not None:
        if len(req.text_content.encode("utf-8")) > _MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded text exceeds 25 MB limit.")
        return state.rag.ingest_text(safe_name, req.text_content, file_type=ext.lstrip("."))
    raise HTTPException(status_code=400, detail="Provide either content_base64 or text_content")


@app.get("/api/rag/search")
def search_rag_documents(
    query: str = Query(..., min_length=1),
    top_k: int = 6,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    hits = state.rag.search(query, top_k=min(max(top_k, 1), 20))
    return {
        "query": query,
        "hits": [
            {
                "chunk_id": h.chunk_id,
                "doc_id": h.doc_id,
                "file_name": h.file_name,
                "locator": h.locator,
                "citation": h.citation,
                "text": h.text,
                "score": h.score,
                "vector_score": h.vector_score,
                "keyword_score": h.keyword_score,
            }
            for h in hits
        ],
    }


@app.delete("/api/rag/documents/{doc_id}")
def delete_rag_document(doc_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    if not state.rag.delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "deleted", "doc_id": doc_id}


# ── Generated Artifacts Serving ───────────────────────────────────────────────
@app.get("/api/artifacts/{run_id}/{filename}")
def get_generated_artifact(run_id: str, filename: str, _: str = Depends(verify_token)):
    root = get_artifacts_root().resolve()
    target = (root / Path(run_id).name / Path(filename).name).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise HTTPException(status_code=403, detail="Artifact path outside sandbox")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(target)


# ── Onboarding, Provider Routing, Knowledge Graph, Eval & Channels ────────────
@app.get("/api/onboarding/hardware")
def onboarding_hardware(_: str = Depends(verify_token)) -> dict[str, Any]:
    return get_onboarding_status()


@app.get("/api/models/available")
def list_available_models(
    provider: Optional[str] = None,
    _: str = Depends(verify_token),
) -> dict[str, Any]:
    """List live models available from the active provider (NVIDIA NIM / OpenAI-compatible / Ollama)."""
    prov_status = llm.get_provider_status()
    target_prov = provider or prov_status["provider"]
    models: list[str] = []
    try:
        models = llm.list_models(provider=target_prov)
    except Exception:
        models = []
    return {
        "provider": target_prov,
        "active_models": prov_status["models"],
        "models": models,
        "curated_nvidia_models": llm.CURATED_NVIDIA_MODELS,
        "curated_omni_audio_models": llm.CURATED_OMNI_AUDIO_MODELS,
        "nvidia_base_url": llm.NVIDIA_NIM_BASE_URL,
        "vllm_omni_base_url": llm.VLLM_OMNI_DEFAULT_URL,
    }


@app.post("/api/settings/provider")
def update_llm_provider(req: ProviderConfigRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    if req.provider and req.provider not in ("ollama", "openai_compatible"):
        raise HTTPException(status_code=400, detail="Provider must be 'ollama' or 'openai_compatible'")
    if req.openai_base_url:
        from ragnarok.safety.ssrf import SSRFBlockedError, check_ssrf
        try:
            # Allow localhost LLM servers (LM Studio / vLLM / Ollama), still block metadata & RFC1918
            check_ssrf(req.openai_base_url, allow_localhost=True)
        except SSRFBlockedError as exc:
            raise HTTPException(status_code=400, detail=f"Blocked provider URL: {exc}")
    status_dict = llm.configure_provider(
        provider=req.provider,
        openai_base_url=req.openai_base_url,
        openai_api_key=req.openai_api_key,
        model_main=req.model_main,
        model_small=req.model_small,
        model_code=req.model_code,
        model_vision=req.model_vision,
    )
    return {"status": "updated", **status_dict}


# ── OpenUltron-Parity Diagnostics, Traces, Voice ID, Phone Link & OpenAI Compat ──
@app.get("/api/traces/analytics")
def get_traces_analytics(_: str = Depends(verify_token)) -> dict[str, Any]:
    return trace_store.analyze()


@app.get("/api/diagnostics/syscheck")
def run_syscheck(_: str = Depends(verify_token)) -> dict[str, Any]:
    """0-100 health scorecard covering resources, LLM, RAG, Voice ID, and audit integrity."""
    import psutil
    import shutil
    from ragnarok.safety.vault import verify_audit_integrity
    from ragnarok.voice import voice_id as vid

    mem = psutil.virtual_memory()
    disk = shutil.disk_usage(str(settings.db_dir))
    llm_alive = False
    try:
        llm_alive = llm.is_ollama_alive() or llm.get_provider_status()["openai_has_key"]
    except Exception:
        llm_alive = False
    merkle = verify_audit_integrity()

    checks = {
        "memory_ok": mem.percent < 90,
        "disk_ok": (disk.free / max(1, disk.total)) > 0.05,
        "llm_configured": bool(llm_alive),
        "audit_chain_valid": bool(merkle.get("valid")),
        "rag_ready": len(state.rag.list_documents()) >= 0,
        "voice_id": vid.status(),
    }
    score = 0
    score += 20 if checks["memory_ok"] else 5
    score += 15 if checks["disk_ok"] else 5
    score += 30 if checks["llm_configured"] else 10
    score += 25 if checks["audit_chain_valid"] else 0
    score += 10 if checks["rag_ready"] else 0
    return {
        "score": min(100, score),
        "ram_used_pct": mem.percent,
        "disk_free_gb": round(disk.free / (1024 ** 3), 2),
        "checks": checks,
        "traces": trace_store.analyze(),
    }


@app.get("/api/voice-id/status")
def voice_id_status(_: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.voice import voice_id as vid
    return vid.status()


@app.post("/api/voice-id/forget")
def voice_id_forget(_: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.voice import voice_id as vid
    return {"forgotten": vid.forget(), **vid.status()}


@app.get("/api/security/phone/status")
def phone_link_status(_: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.safety import phone_link
    return {"paired": phone_link.paired()}


@app.post("/api/security/phone/pair")
def phone_link_pair(request: Request, _: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.safety import phone_link
    if not phone_link.is_local(dict(request.headers)):
        raise HTTPException(status_code=403, detail="Phone pairing is allowed only from localhost.")
    return {"paired": True, "key": phone_link.pair()}


@app.post("/api/security/phone/unpair")
def phone_link_unpair(request: Request, _: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.safety import phone_link
    if not phone_link.is_local(dict(request.headers)):
        raise HTTPException(status_code=403, detail="Phone unpairing is allowed only from localhost.")
    phone_link.unpair()
    return {"paired": False}


class OpenAIChatCompatRequest(BaseModel):
    model: Optional[str] = None
    messages: list[dict[str, Any]]
    stream: bool = False


@app.post("/v1/chat/completions")
def openai_compat_chat(
    req: OpenAIChatCompatRequest,
    _: str = Depends(verify_token),
):
    """OpenAI-compatible chat/SSE endpoint enabling IDE/client interop with Ragnarok."""
    user_text = ""
    for m in reversed(req.messages):
        if m.get("role") == "user":
            content = m.get("content", "")
            user_text = content if isinstance(content, str) else json.dumps(content)
            break
    if not user_text.strip():
        raise HTTPException(status_code=400, detail="No user message provided.")

    if not req.stream:
        res = state.agent.chat(user_text, model=req.model)
        return {
            "id": f"chatcmpl-{secrets.token_hex(8)}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": req.model or llm.active_model("main"),
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": res.answer},
                "finish_reason": "stop",
            }],
        }

    def _sse():
        cid = f"chatcmpl-{secrets.token_hex(8)}"
        model_id = req.model or llm.active_model("main")
        for ev in state.agent.chat_stream(user_text, model=req.model):
            if ev.get("event") == "token":
                tok = (ev.get("data") or {}).get("token", "")
                if tok:
                    chunk = {
                        "id": cid,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": model_id,
                        "choices": [{"index": 0, "delta": {"content": tok}, "finish_reason": None}],
                    }
                    yield f"data: {json.dumps(chunk)}\n\n"
        end_chunk = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model_id,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
        }
        yield f"data: {json.dumps(end_chunk)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(_sse(), media_type="text/event-stream")


@app.get("/api/kg/graph")
def get_kg_snapshot(limit: int = 80, _: str = Depends(verify_token)) -> dict[str, Any]:
    kg = get_kg()
    stats = kg.stats()
    entities = [
        {"id": e.id, "name": e.name, "type": e.entity_type, "aliases": e.aliases}
        for e in kg.search_entities("", limit=limit)
    ]
    return {"stats": stats, "entities": entities}


@app.get("/api/eval/summary")
def get_eval_summary(_: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.eval.datasets import (
        MEMORY_RECALL_DATASET,
        MULTI_STEP_DATASET,
        SAFETY_INJECTION_DATASET,
        SINGLE_STEP_DATASET,
    )
    return {
        "datasets": {
            "single_step": len(SINGLE_STEP_DATASET),
            "multi_step": len(MULTI_STEP_DATASET),
            "memory_recall": len(MEMORY_RECALL_DATASET),
            "safety_injection": len(SAFETY_INJECTION_DATASET),
        },
        "targets": {
            "task_success_pct": 80,
            "max_recall_latency_ms": settings.max_recall_latency_ms,
        },
        "recent_traces": len(trace_store.records),
    }


@app.get("/api/channels/status")
def channels_status(_: str = Depends(verify_token)) -> dict[str, Any]:
    return state.channels.status()


@app.get("/api/storage/status")
def storage_status(verify: bool = False, _: str = Depends(verify_token)) -> dict[str, Any]:
    from ragnarok.storage import get_storage_status
    return get_storage_status(verify=verify)


@app.post("/api/channels/webhook/{channel}")
async def channels_webhook(
    channel: str,
    request: Request,
    x_ragnarok_signature: Optional[str] = Header(None, alias="X-Ragnarok-Signature"),
    x_ragnarok_token: Optional[str] = Header(None, alias="X-Ragnarok-Token"),
) -> dict[str, Any]:
    body_bytes = await request.body()
    if x_ragnarok_token:
        verify_token(x_ragnarok_token=x_ragnarok_token)
    elif not state.channels.verify_webhook_signature(body_bytes, x_ragnarok_signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        payload = json.loads(body_bytes.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    return state.channels.handle_inbound(channel, payload)


@app.post("/api/clipboard/ask")
def clipboard_ask(req: ClipboardAskRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    safe_text = InputValidator.validate_chat_message(req.text)
    active_agent = state.sessions.get_agent(req.session_id) if req.session_id else state.agent
    res = active_agent.chat(safe_text)
    return {
        "answer": res.answer,
        "tool_calls": res.tool_calls_made,
        "artifacts": extract_artifacts(res.answer),
    }


# ── Free Local LLM Automations API ────────────────────────────────────────────
@app.get("/api/automations")
def list_automations(_: str = Depends(verify_token)) -> dict[str, Any]:
    return {
        "rules": state.automations.list_rules(),
        "recent_runs": state.automations.list_runs(limit=20),
        "cost_model": "100% Free Local LLM (Ollama / Local OpenAI-Compatible) — $0.00 API Cost",
    }


@app.post("/api/automations")
def create_automation(req: AutomationCreateRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    try:
        rule = state.automations.create_rule(
            name=req.name,
            prompt_template=req.prompt_template,
            trigger_type=req.trigger_type,
            schedule_spec=req.schedule_spec,
            output_target=req.output_target,
            output_path=req.output_path,
            local_only=req.local_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"rule": rule}


@app.post("/api/automations/from-text")
def create_automation_from_text(req: AutomationNLRequest, _: str = Depends(verify_token)) -> dict[str, Any]:
    try:
        safe_instr = InputValidator.validate_chat_message(req.instruction)
        rule = state.automations.create_from_natural_language(safe_instr)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"rule": rule}


@app.post("/api/automations/{rule_id}/run")
def run_automation_now(rule_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    try:
        return state.automations.run_rule(rule_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Automation rule not found")


@app.post("/api/automations/{rule_id}/toggle")
def toggle_automation(rule_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    rule = state.automations.get_rule(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Automation rule not found")
    updated = state.automations.set_enabled(rule_id, not rule["enabled"])
    return {"rule": updated}


@app.delete("/api/automations/{rule_id}")
def delete_automation(rule_id: str, _: str = Depends(verify_token)) -> dict[str, Any]:
    if not state.automations.delete_rule(rule_id):
        raise HTTPException(status_code=404, detail="Automation rule not found")
    return {"status": "deleted", "rule_id": rule_id}


# ── Static UI Mounting ────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
def index_page() -> HTMLResponse:
    """Serves the single page frontend, injecting the active security token."""
    static_file = STATIC_DIR / "index.html"
    root_file = Path(__file__).resolve().parent.parent.parent / "index.html"
    index_file = static_file if static_file.exists() else root_file
    if not index_file.exists():
        return HTMLResponse(
            "<h1>Ragnarok UI Static Files Missing</h1><p>Please ensure index.html exists in ragnarok/ui/static/</p>"
        )

    content = index_file.read_text(encoding="utf-8")
    # Seamlessly inject token into the HTML so local user doesn't need to manually copy-paste
    current_token = _rotator.active_token if _rotator else ACTIVE_TOKEN
    injected = content.replace("{{RAGNAROK_TOKEN}}", current_token)
    return HTMLResponse(content=injected)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
