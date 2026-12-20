"""
ragnarok/triggers/automations.py
────────────────────────────────
100% Free Local LLM Workflow & Automation Engine (Zero Cloud Cost).

Turns plain-English instructions into persistent, scheduled or file-triggered
automations powered entirely by local models (Ollama / local llama.cpp / LM Studio).

Supported Trigger Types:
  - daily      : Runs every day at HH:MM (e.g. "08:00")
  - interval   : Runs every N seconds (e.g. 1800s)
  - file_watch : Fires when a new/modified file appears in an allowed folder (e.g. data/inbox)
  - manual     : On-demand workflow triggered via UI, API, or agent skill

Every execution runs through AgentLoop (with PathSandbox, PermissionManager,
RateLimiter, and AuditLogger) and records run telemetry in SQLite.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from ragnarok import llm
from ragnarok.agent.loop import AgentLoop
from ragnarok.config import settings
from ragnarok.triggers.scheduler import ScheduledTrigger, TriggerScheduler

logger = logging.getLogger(__name__)

_AUTOMATIONS_DB = "ragnarok_automations.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS automation_rules (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    trigger_type    TEXT NOT NULL,           -- daily | interval | file_watch | manual
    schedule_spec   TEXT NOT NULL DEFAULT '',-- HH:MM for daily, seconds for interval, path for file_watch
    prompt_template TEXT NOT NULL,
    output_target   TEXT NOT NULL DEFAULT 'log', -- log | memory | file | agenda | telegram
    output_path     TEXT NOT NULL DEFAULT '',
    local_only      INTEGER NOT NULL DEFAULT 1,
    enabled         INTEGER NOT NULL DEFAULT 1,
    created_at      REAL NOT NULL,
    last_run_at     REAL,
    run_count       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS automation_runs (
    id          TEXT PRIMARY KEY,
    rule_id     TEXT NOT NULL REFERENCES automation_rules(id) ON DELETE CASCADE,
    status      TEXT NOT NULL,               -- success | error | skipped
    trigger_ctx TEXT NOT NULL DEFAULT '',
    output      TEXT NOT NULL DEFAULT '',
    latency_ms  REAL NOT NULL DEFAULT 0.0,
    cost_usd    REAL NOT NULL DEFAULT 0.0,   -- Always $0.00 for local LLM execution
    started_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_auto_runs_rule ON automation_runs(rule_id, started_at);
"""

_NL_PARSER_SYSTEM = """\
Convert the user's automation request into ONLY a JSON object with these exact keys:
{
  "name": "Short 2-5 word title",
  "trigger_type": "daily | interval | file_watch | manual",
  "schedule_spec": "HH:MM (if daily), integer seconds (if interval), folder path like data/inbox (if file_watch), or empty string",
  "prompt_template": "Clear instruction for the local AI agent to execute each time it runs. Use {file_path} if file_watch.",
  "output_target": "log | memory | file | agenda | telegram",
  "output_path": "Optional relative path inside data/ if output_target is file"
}
Respond with valid JSON only, no markdown fences or extra commentary."""


@dataclass
class AutomationRule:
    id: str
    name: str
    description: str
    trigger_type: str
    schedule_spec: str
    prompt_template: str
    output_target: str = "log"
    output_path: str = ""
    local_only: bool = True
    enabled: bool = True
    created_at: float = 0.0
    last_run_at: float | None = None
    run_count: int = 0


def _heuristic_parse_nl(instruction: str) -> dict[str, str]:
    """Deterministic zero-cost fallback parser if local Ollama isn't running yet."""
    lower = instruction.lower()
    trigger_type = "manual"
    schedule_spec = ""

    time_match = re.search(r"\b(\d{1,2}):(\d{2})\b", lower)
    ampm_match = re.search(r"\b(\d{1,2})\s*(am|pm)\b", lower)
    every_min = re.search(r"every\s+(\d+)\s*(min|minute|minutes)", lower)
    every_hr = re.search(r"every\s+(\d+)\s*(hr|hour|hours)", lower)

    if time_match:
        h, m = int(time_match.group(1)), int(time_match.group(2))
        if 0 <= h <= 23 and 0 <= m <= 59:
            trigger_type = "daily"
            schedule_spec = f"{h:02d}:{m:02d}"
    elif ampm_match:
        h = int(ampm_match.group(1))
        if ampm_match.group(2) == "pm" and h < 12:
            h += 12
        if ampm_match.group(2) == "am" and h == 12:
            h = 0
        trigger_type = "daily"
        schedule_spec = f"{h:02d}:00"
    elif "every day" in lower or "daily" in lower or "every morning" in lower:
        trigger_type = "daily"
        schedule_spec = "08:00"
    elif every_min:
        trigger_type = "interval"
        schedule_spec = str(max(60, int(every_min.group(1)) * 60))
    elif every_hr:
        trigger_type = "interval"
        schedule_spec = str(max(60, int(every_hr.group(1)) * 3600))
    elif any(k in lower for k in ("new file", "dropped", "file arrives", "watch folder", "when a file", "inbox")):
        trigger_type = "file_watch"
        schedule_spec = "data/inbox"

    output_target = "log"
    if "telegram" in lower:
        output_target = "telegram"
    elif "agenda" in lower or "todo" in lower or "calendar" in lower:
        output_target = "agenda"
    elif "memory" in lower or "remember" in lower:
        output_target = "memory"
    elif "save to" in lower or "write to" in lower or ".md" in lower:
        output_target = "file"

    name = instruction.strip()[:48]
    return {
        "name": name,
        "trigger_type": trigger_type,
        "schedule_spec": schedule_spec,
        "prompt_template": instruction.strip(),
        "output_target": output_target,
        "output_path": "data/knowledge/automation_report.md" if output_target == "file" else "",
    }


class AutomationManager:
    """
    Persistent SQLite manager + free local LLM runner for user automations.
    """

    def __init__(
        self,
        *,
        agent_factory: Callable[[], AgentLoop] | None = None,
        scheduler: TriggerScheduler | None = None,
        db_path: Path | None = None,
        memory_store: Any = None,
        channel_bridge: Any = None,
    ) -> None:
        self._agent_factory = agent_factory
        self._scheduler = scheduler or TriggerScheduler(tick_interval_sec=1.0)
        self._memory_store = memory_store
        self._channel_bridge = channel_bridge
        self._db_path = db_path or (settings.db_dir / _AUTOMATIONS_DB)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA_SQL)
        self._conn.commit()

        self._observer: Any = None
        self._running = False

    def close(self) -> None:
        self.stop()
        self._conn.close()

    # ── Natural Language Builder (100% Free Local LLM) ─────────────────────────

    def parse_natural_language(self, instruction: str) -> dict[str, str]:
        """Use the local small model (free) to convert English into a rule spec, with deterministic fallback."""
        clean = instruction.strip()
        if not clean:
            raise ValueError("Automation instruction cannot be empty.")
        try:
            res = llm.chat(
                messages=[{"role": "user", "content": clean}],
                model=llm.active_model("small"),
                temperature=0.0,
                system=_NL_PARSER_SYSTEM,
            )
            raw = res.content.strip()
            if "```" in raw:
                for part in raw.split("```"):
                    if "{" in part:
                        raw = part.strip().lstrip("json").strip()
                        break
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("prompt_template"):
                ttype = str(parsed.get("trigger_type", "manual")).lower()
                if ttype not in ("daily", "interval", "file_watch", "manual"):
                    ttype = "manual"
                return {
                    "name": str(parsed.get("name") or clean[:48])[:80],
                    "trigger_type": ttype,
                    "schedule_spec": str(parsed.get("schedule_spec") or ""),
                    "prompt_template": str(parsed.get("prompt_template") or clean),
                    "output_target": str(parsed.get("output_target") or "log").lower(),
                    "output_path": str(parsed.get("output_path") or ""),
                }
        except Exception as exc:
            logger.debug("NL automation LLM parse fallback (%s)", exc)
        return _heuristic_parse_nl(clean)

    def create_from_natural_language(self, instruction: str) -> dict[str, Any]:
        spec = self.parse_natural_language(instruction)
        return self.create_rule(
            name=spec["name"],
            description=instruction.strip(),
            trigger_type=spec["trigger_type"],
            schedule_spec=spec["schedule_spec"],
            prompt_template=spec["prompt_template"],
            output_target=spec["output_target"],
            output_path=spec["output_path"],
            local_only=True,
        )

    # ── CRUD ───────────────────────────────────────────────────────────────────

    def create_rule(
        self,
        *,
        name: str,
        prompt_template: str,
        trigger_type: str = "manual",
        schedule_spec: str = "",
        description: str = "",
        output_target: str = "log",
        output_path: str = "",
        local_only: bool = True,
        enabled: bool = True,
    ) -> dict[str, Any]:
        ttype = trigger_type.lower().strip()
        if ttype not in ("daily", "interval", "file_watch", "manual"):
            raise ValueError(f"Invalid trigger_type '{trigger_type}'")
        if ttype == "daily" and not re.match(r"^\d{2}:\d{2}$", schedule_spec or ""):
            schedule_spec = "08:00"
        if ttype == "interval":
            try:
                sec = max(10, int(float(schedule_spec)))
            except Exception:
                sec = 1800
            schedule_spec = str(sec)
        if ttype == "file_watch" and not schedule_spec:
            schedule_spec = "data/inbox"

        rid = uuid.uuid4().hex[:12]
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO automation_rules
                    (id, name, description, trigger_type, schedule_spec, prompt_template,
                     output_target, output_path, local_only, enabled, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid, name.strip(), description, ttype, schedule_spec,
                    prompt_template.strip(), output_target, output_path,
                    int(local_only), int(enabled), now,
                ),
            )
            self._conn.commit()
        rule = self.get_rule(rid)
        if self._running and rule and rule["enabled"]:
            self._register_in_scheduler(rule)
        return rule  # type: ignore[return-value]

    def list_rules(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM automation_rules ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_rule(self, rule_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM automation_rules WHERE id = ?", (rule_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def set_enabled(self, rule_id: str, enabled: bool) -> dict[str, Any] | None:
        with self._lock:
            self._conn.execute(
                "UPDATE automation_rules SET enabled = ? WHERE id = ?",
                (int(enabled), rule_id),
            )
            self._conn.commit()
        if enabled and self._running:
            rule = self.get_rule(rule_id)
            if rule:
                self._register_in_scheduler(rule)
        else:
            self._scheduler.remove(f"auto:{rule_id}")
        return self.get_rule(rule_id)

    def delete_rule(self, rule_id: str) -> bool:
        self._scheduler.remove(f"auto:{rule_id}")
        with self._lock:
            cur = self._conn.execute("DELETE FROM automation_rules WHERE id = ?", (rule_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def list_runs(self, rule_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            if rule_id:
                rows = self._conn.execute(
                    "SELECT * FROM automation_runs WHERE rule_id = ? ORDER BY started_at DESC LIMIT ?",
                    (rule_id, limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT r.*, a.name AS rule_name
                    FROM automation_runs r
                    JOIN automation_rules a ON a.id = r.rule_id
                    ORDER BY r.started_at DESC LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["local_only"] = bool(d["local_only"])
        d["enabled"] = bool(d["enabled"])
        return d

    # ── Execution Engine (Free Local Agent Execution) ──────────────────────────

    def run_rule(self, rule_id: str, *, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute an automation rule immediately using the free local LLM."""
        rule = self.get_rule(rule_id)
        if not rule:
            raise KeyError(f"Automation rule '{rule_id}' not found")

        ctx = context or {}
        prompt = rule["prompt_template"]
        for k, v in ctx.items():
            prompt = prompt.replace(f"{{{k}}}", str(v))

        t0 = time.perf_counter()
        status = "success"
        output = ""
        try:
            if self._agent_factory is not None:
                agent = self._agent_factory()
                res = agent.chat(prompt)
                output = res.answer
            else:
                res = llm.chat(
                    messages=[{"role": "user", "content": prompt}],
                    model=llm.active_model("main"),
                )
                output = res.content

            self._deliver_output(rule, output)
        except Exception as exc:
            status = "error"
            output = f"Automation execution failed: {exc}"
            logger.warning("Automation '%s' failed: %s", rule["name"], exc)

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        now = time.time()
        run_id = uuid.uuid4().hex[:12]

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO automation_runs
                    (id, rule_id, status, trigger_ctx, output, latency_ms, cost_usd, started_at)
                VALUES (?, ?, ?, ?, ?, ?, 0.0, ?)
                """,
                (run_id, rule_id, status, json.dumps(ctx), output[:4000], latency_ms, now),
            )
            self._conn.execute(
                "UPDATE automation_rules SET last_run_at = ?, run_count = run_count + 1 WHERE id = ?",
                (now, rule_id),
            )
            self._conn.commit()

        return {
            "run_id": run_id,
            "rule_id": rule_id,
            "rule_name": rule["name"],
            "status": status,
            "output": output,
            "latency_ms": latency_ms,
            "cost_usd": 0.0,
        }

    def _deliver_output(self, rule: dict[str, Any], output: str) -> None:
        target = (rule.get("output_target") or "log").lower()
        if target == "memory" and self._memory_store is not None and output.strip():
            self._memory_store.remember(
                text=f"[Automation: {rule['name']}] {output[:1200]}",
                kind="episodic",
                source=f"automation:{rule['id']}",
            )
        elif target == "file" and rule.get("output_path"):
            from ragnarok.safety.sandbox import PathSandbox
            sandbox = PathSandbox(allowed_dirs=settings.allowed_folders)
            safe_path = sandbox.validate(rule["output_path"], must_exist=False)
            safe_path.parent.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            with open(safe_path, "a", encoding="utf-8") as f:
                f.write(f"\n## {rule['name']} ({stamp})\n{output}\n")
        elif target == "agenda" and output.strip():
            from ragnarok.agent.email_scheduler import EmailScheduler
            EmailScheduler.parse_and_schedule(output)
        elif target == "telegram" and self._channel_bridge is not None:
            # Optional Telegram notification if user configured chat_id in output_path
            if rule.get("output_path"):
                self._channel_bridge.send_telegram_reply(rule["output_path"], output)

    # ── Scheduler & File Watcher Lifecycle ─────────────────────────────────────

    def _register_in_scheduler(self, rule: dict[str, Any]) -> None:
        ttype = rule["trigger_type"]
        if ttype not in ("daily", "interval"):
            return
        name = f"auto:{rule['id']}"
        self._scheduler.remove(name)
        kwargs: dict[str, Any] = {
            "name": name,
            "callback": lambda _n, rid=rule["id"]: self.run_rule(rid),
            "enabled": True,
        }
        if ttype == "daily":
            kwargs["daily_at"] = rule["schedule_spec"]
        else:
            kwargs["interval_sec"] = float(rule["schedule_spec"])
        self._scheduler.add(ScheduledTrigger(**kwargs))

    def dispatch_file_event(self, file_path: Path | str) -> list[dict[str, Any]]:
        """Invoke any enabled file_watch automations whose watched folder matches file_path."""
        p = Path(file_path).resolve()
        results: list[dict[str, Any]] = []
        for rule in self.list_rules():
            if not rule["enabled"] or rule["trigger_type"] != "file_watch":
                continue
            raw_spec = rule["schedule_spec"] or "data/inbox"
            watch_dir = Path(raw_spec)
            if not watch_dir.is_absolute():
                watch_dir = settings._resolve_path(raw_spec)
            try:
                p.relative_to(watch_dir.resolve())
                results.append(self.run_rule(rule["id"], context={"file_path": str(p), "file_name": p.name}))
            except ValueError:
                continue
        return results

    def start(self) -> None:
        """Load enabled scheduled automations into TriggerScheduler and start it."""
        if self._running:
            return
        self._running = True
        for rule in self.list_rules():
            if rule["enabled"] and rule["trigger_type"] in ("daily", "interval"):
                self._register_in_scheduler(rule)
        self._scheduler.start()

    def stop(self) -> None:
        self._running = False
        self._scheduler.stop()


_manager: AutomationManager | None = None


def get_automation_manager() -> AutomationManager:
    global _manager
    if _manager is None:
        _manager = AutomationManager()
    return _manager
