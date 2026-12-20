"""
tests/test_automations.py
─────────────────────────
Tests for the 100% Free Local LLM Workflow & Automation Engine:
  - Deterministic & LLM-assisted natural language parsing
  - SQLite CRUD, local_only ($0.00 cost) enforcement, run telemetry
  - TriggerScheduler integration & file_watch dispatch
  - automation_manager skill
  - FastAPI /api/automations* endpoints + UI sync
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from ragnarok import llm
from ragnarok.skills.automation_manager import run as run_auto_skill
from ragnarok.triggers.automations import AutomationManager
from ragnarok.ui.app import ACTIVE_TOKEN, app


class TestAutomationEngine:
    def test_nl_heuristic_fallback_when_ollama_offline(self, tmp_path):
        mgr = AutomationManager(db_path=tmp_path / "auto.db")
        with patch("ragnarok.llm.chat", side_effect=RuntimeError("Ollama offline")):
            rule_daily = mgr.create_from_natural_language("Every day at 09:30 summarize my inbox")
            rule_watch = mgr.create_from_natural_language("When a new file arrives in data/inbox summarize it")

        assert rule_daily["trigger_type"] == "daily"
        assert rule_daily["schedule_spec"] == "09:30"
        assert rule_daily["local_only"] is True
        assert rule_watch["trigger_type"] == "file_watch"
        assert rule_watch["schedule_spec"] == "data/inbox"
        mgr.close()

    def test_nl_llm_parser_and_free_execution(self, tmp_path):
        fake_nl = llm.ChatResult(
            content=json.dumps({
                "name": "Daily Inbox Digest",
                "trigger_type": "daily",
                "schedule_spec": "08:00",
                "prompt_template": "Summarize inbox notes concisely.",
                "output_target": "log",
                "output_path": "",
            }),
            model="gemma3:4b",
            latency_ms=10.0,
            token_count=20,
        )
        fake_exec = llm.ChatResult(
            content="Digest complete: 2 items reviewed.",
            model="gemma3:4b",
            latency_ms=15.0,
            token_count=12,
        )
        mgr = AutomationManager(db_path=tmp_path / "auto2.db")
        with patch("ragnarok.llm.chat", return_value=fake_nl):
            rule = mgr.create_from_natural_language("Summarize my notes every morning at 8am")

        with patch("ragnarok.llm.chat", return_value=fake_exec):
            run_res = mgr.run_rule(rule["id"])

        assert run_res["status"] == "success"
        assert run_res["cost_usd"] == 0.0
        assert "Digest complete" in run_res["output"]
        runs = mgr.list_runs(rule["id"])
        assert len(runs) == 1
        assert runs[0]["cost_usd"] == 0.0
        mgr.close()

    def test_file_watch_dispatch_matches_allowed_inbox(self, tmp_path):
        mgr = AutomationManager(db_path=tmp_path / "auto3.db")
        rule = mgr.create_rule(
            name="Inbox Watcher",
            trigger_type="file_watch",
            schedule_spec="data/inbox",
            prompt_template="Summarize {file_name}",
            local_only=True,
        )
        fake_exec = llm.ChatResult(content="Summarized note.txt", model="gemma3:4b", latency_ms=5.0, token_count=5)
        with patch("ragnarok.llm.chat", return_value=fake_exec):
            results = mgr.dispatch_file_event(Path("data/inbox/note.txt"))
        assert len(results) == 1
        assert results[0]["rule_id"] == rule["id"]
        assert "Summarized note.txt" in results[0]["output"]
        mgr.close()

    def test_scheduler_interval_fires_free_automation(self, tmp_path):
        from ragnarok.triggers.scheduler import TriggerScheduler
        mgr = AutomationManager(
            db_path=tmp_path / "auto4.db",
            scheduler=TriggerScheduler(tick_interval_sec=0.02),
        )
        # Override interval directly for fast test
        rule = mgr.create_rule(
            name="Fast Check",
            trigger_type="interval",
            schedule_spec="10",
            prompt_template="Check status",
        )
        mgr._conn.execute("UPDATE automation_rules SET schedule_spec = '0.05' WHERE id = ?", (rule["id"],))
        mgr._conn.commit()

        fake_exec = llm.ChatResult(content="All clear", model="gemma3:4b", latency_ms=2.0, token_count=2)
        with patch("ragnarok.llm.chat", return_value=fake_exec):
            mgr.start()
            time.sleep(0.25)
            mgr.stop()

        runs = mgr.list_runs(rule["id"])
        assert len(runs) >= 1
        mgr.close()


class TestAutomationSkillAndAPI:
    def test_automation_skill_create_list_delete(self, tmp_path, monkeypatch):
        import ragnarok.triggers.automations as amod
        mgr = AutomationManager(db_path=tmp_path / "skill_auto.db")
        monkeypatch.setattr(amod, "_manager", mgr)

        with patch("ragnarok.llm.chat", side_effect=RuntimeError("offline")):
            created = run_auto_skill({"action": "create_from_text", "instruction": "Every 30 minutes check logs"})
        assert "cost=$0.00" in created
        listed = run_auto_skill({"action": "list"})
        assert "Every 30 minutes" in listed
        rid = mgr.list_rules()[0]["id"]
        deleted = run_auto_skill({"action": "delete", "rule_id": rid})
        assert "deleted" in deleted
        mgr.close()

    def test_automations_rest_api_crud_and_run(self):
        client = TestClient(app, base_url="http://127.0.0.1:8000")
        headers = {"X-Ragnarok-Token": ACTIVE_TOKEN}

        with patch("ragnarok.llm.chat", side_effect=RuntimeError("offline")):
            cr = client.post(
                "/api/automations/from-text",
                headers=headers,
                json={"instruction": "Every day at 07:30 review my tasks"},
            )
        assert cr.status_code == 200
        rid = cr.json()["rule"]["id"]
        assert cr.json()["rule"]["local_only"] is True

        lst = client.get("/api/automations", headers=headers)
        assert lst.status_code == 200
        assert "$0.00" in lst.json()["cost_model"]
        assert any(r["id"] == rid for r in lst.json()["rules"])

        tog = client.post(f"/api/automations/{rid}/toggle", headers=headers)
        assert tog.status_code == 200
        assert tog.json()["rule"]["enabled"] is False

        with patch("ragnarok.agent.loop.AgentLoop.chat") as mock_chat:
            mock_chat.return_value = MagicMock(answer="Reviewed 3 tasks.")
            run_r = client.post(f"/api/automations/{rid}/run", headers=headers)
        assert run_r.status_code == 200
        assert run_r.json()["cost_usd"] == 0.0
        assert "Reviewed 3 tasks." in run_r.json()["output"]

        dl = client.delete(f"/api/automations/{rid}", headers=headers)
        assert dl.status_code == 200
