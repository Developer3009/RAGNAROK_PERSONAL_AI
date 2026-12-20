"""
tests/test_major_upgrades.py
────────────────────────────
Comprehensive test suite for Ragnarok's major competitor-parity upgrades:
  1. Portable config & hardware onboarding
  2. Multi-provider LLM (Ollama + OpenAI-compatible) & smart model routing + PII masking
  3. SQLite FTS5 + Hybrid Document/Codebase RAG (TXT, CSV, PY, DOCX)
  4. Sandboxed Code Interpreter & Artifact discovery
  5. Streaming AgentLoop & Multi-Session SQLite manager
  6. Browser Set-of-Mark + GUI Grid Grounding
  7. Channel Bridges (Telegram/Discord/Slack/Webhook), IMAP Email Client, Desktop Tray
  8. FastAPI SSE, Sessions, RAG, Provider, KG, Eval & Artifacts endpoints
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from ragnarok import llm
from ragnarok.agent.loop import AgentLoop
from ragnarok.agent.sessions import SessionManager, extract_artifacts
from ragnarok.channels.bridge import ChannelBridge
from ragnarok.config import Settings
from ragnarok.desktop.tray import DesktopCompanion
from ragnarok.memory.db import MemoryDB
from ragnarok.memory.rag import DocumentRAGStore
from ragnarok.onboarding import get_onboarding_status, recommend_models
from ragnarok.skills.code_interpreter import execute_code, run as run_code_interpreter
from ragnarok.skills.gui_action import ScreenCoord, _annotate_grid_overlay
from ragnarok.skills.rag_search import run as run_rag_search
from ragnarok.skills.registry import SkillRegistry
from ragnarok.skills.web_agent import _detect_human_gate
from ragnarok.ui.app import ACTIVE_TOKEN, app


# ── 1. Config & Onboarding ────────────────────────────────────────────────────

class TestConfigAndOnboarding:
    def test_portable_paths_no_hardcoded_windows_user(self):
        s = Settings()
        assert "C:\\Users\\divye" not in str(s.db_dir)
        assert "C:/Users/divye" not in str(s.db_dir)

    def test_env_data_dir_override(self, monkeypatch, tmp_path):
        monkeypatch.setenv("RAGNAROK_DATA_DIR", str(tmp_path))
        s = Settings()
        assert str(tmp_path) in str(s.db_dir)

    def test_model_recommendations_by_ram(self):
        assert recommend_models(32.0, 16000)["tier"] == "high"
        assert recommend_models(16.0, 0)["tier"] == "balanced"
        assert recommend_models(4.0, 0)["tier"] == "compact"

    def test_onboarding_status_runs(self):
        with patch("ragnarok.llm.is_ollama_alive", return_value=False):
            status = get_onboarding_status()
        assert "ram_total_gb" in status
        assert "recommended_models" in status
        assert status["ollama_alive"] is False


# ── 2. Multi-Provider LLM & Routing ───────────────────────────────────────────

class TestMultiProviderLLM:
    def test_model_router_selects_code_and_vision(self):
        code_m = llm.ModelRouter.select_model("Write a python function to parse json")
        vision_m = llm.ModelRouter.select_model("Describe this screenshot image")
        assert code_m == Settings().model_code
        assert vision_m == Settings().model_vision

    def test_openai_compatible_chat_and_pii_masking(self):
        captured = {}

        def fake_post(url, json=None, **kw):
            captured.update(json or {})
            r = MagicMock()
            r.status_code = 200
            r.raise_for_status = MagicMock()
            r.json.return_value = {
                "model": "gpt-4o-mini",
                "choices": [{"message": {"content": "Masked ok"}}],
                "usage": {"completion_tokens": 5},
            }
            return r

        with patch("ragnarok.llm._make_openai_client") as mock_ctx:
            c = MagicMock()
            c.__enter__ = MagicMock(return_value=c)
            c.__exit__ = MagicMock(return_value=False)
            c.post.side_effect = fake_post
            mock_ctx.return_value = c

            llm.configure_provider(
                provider="openai_compatible",
                openai_base_url="https://api.example.com/v1",
                openai_api_key="test-key",
            )
            try:
                res = llm.chat([{"role": "user", "content": "My api_key=sk_supersecret123456"}])
            finally:
                llm.configure_provider(provider="ollama", openai_base_url="http://localhost:1234/v1", openai_api_key="")

        assert res.content == "Masked ok"
        sent_text = captured["messages"][0]["content"]
        assert "sk_supersecret123456" not in sent_text
        assert "***REDACTED***" in sent_text


# ── 3. FTS5 & Hybrid Document/Codebase RAG ────────────────────────────────────

class TestHybridRAG:
    def test_memory_db_fts5_search(self, tmp_path):
        db = MemoryDB(db_path=tmp_path / "mem.db")
        db.insert(
            memory_id="m1",
            kind="semantic",
            text="Ragnarok uses SQLite FTS5 hybrid retrieval for fast memory recall",
            embedding=[0.1, 0.2, 0.3],
            created_at=100.0,
            last_used_at=100.0,
        )
        scores = db.search_fts_scores("SQLite hybrid recall")
        assert "m1" in scores
        assert scores["m1"] > 0

    def test_rag_ingest_code_csv_docx_and_search(self, tmp_path):
        rag = DocumentRAGStore(db_path=tmp_path / "rag.db")

        # 1. Python file
        py_file = tmp_path / "sample.py"
        py_file.write_text("def compute_hash(val: str) -> str:\n    return 'sha256-' + val\n", encoding="utf-8")

        # 2. CSV file
        csv_file = tmp_path / "metrics.csv"
        csv_file.write_text("model,latency_ms\ngemma3:4b,140\n", encoding="utf-8")

        # 3. Minimal DOCX archive
        docx_file = tmp_path / "spec.docx"
        with zipfile.ZipFile(docx_file, "w") as zf:
            zf.writestr(
                "word/document.xml",
                '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Quantum encryption protocol spec</w:t></w:r></w:p></w:body></w:document>',
            )

        with patch("ragnarok.memory.rag._try_embed", return_value=None):
            res_dir = rag.ingest_directory(tmp_path)
            assert res_dir["indexed"] == 3
            hits_code = rag.search("compute_hash")
            hits_docx = rag.search("Quantum encryption")
            hits_csv = rag.search("gemma3")

        assert hits_code and hits_code[0].file_name == "sample.py"
        assert "L1-" in hits_code[0].locator
        assert hits_docx and hits_docx[0].file_name == "spec.docx"
        assert hits_csv and hits_csv[0].file_name == "metrics.csv"


# ── 4. Sandboxed Code Interpreter ─────────────────────────────────────────────

class TestCodeInterpreter:
    def test_blocks_unsafe_import(self):
        res = execute_code("import ctypes\nprint(1)")
        assert res["ok"] is False
        assert "Blocked import" in res["error"]

    def test_runs_python_and_captures_artifact(self):
        code = (
            "import json\n"
            "print('hello sandbox')\n"
            "with open('out.json', 'w') as f:\n"
            "    json.dump({'ok': True}, f)\n"
        )
        res = execute_code(code, language="python", timeout_sec=10)
        assert res["ok"] is True
        assert "hello sandbox" in res["stdout"]
        assert any(a["name"] == "out.json" for a in res["artifacts"])

    def test_skill_manifest_run(self):
        out = run_code_interpreter({"code": "print(2 + 40)"})
        assert "42" in out


# ── 5. Streaming Agent & Multi-Session Manager ────────────────────────────────

class TestStreamingAndSessions:
    def test_extract_artifacts_detects_html_and_files(self):
        txt = "Here is a chart:\n```html\n<div><h1>Hello Ragnarok Chart</h1></div>\n```\nFile: /api/artifacts/abc123/plot.png"
        arts = extract_artifacts(txt)
        kinds = {a["kind"] for a in arts}
        assert "html" in kinds
        assert "image" in kinds

    def test_agent_chat_stream_and_sessions_persistence(self, tmp_path):
        reg = SkillRegistry()
        reg.load_all()
        sm = SessionManager(registry=reg, db_path=tmp_path / "sess.db")
        sess = sm.create_session(title="Project Alpha")
        agent = sm.get_agent(sess["id"])

        fake_reply = llm.ChatToolResult(tool_calls=[], final_content="Streaming hello world!")
        with patch("ragnarok.llm.chat_with_tools", return_value=fake_reply):
            events = list(agent.chat_stream("Say hello"))

        ev_types = [e["event"] for e in events]
        assert "status" in ev_types
        assert "token" in ev_types
        assert ev_types[-1] == "done"
        assert events[-1]["result"].answer == "Streaming hello world!"


# ── 6. Set-of-Mark Web Agent & GUI Grid Grounding ─────────────────────────────

class TestSoMAndGUIGrounding:
    def test_detect_human_gate(self):
        assert _detect_human_gate("Please complete Cloudflare Turnstile", "https://example.com") is not None
        assert _detect_human_gate("Welcome to docs", "https://docs.python.org") is None

    def test_gui_screen_coord_preserves_float_and_grid_overlay(self):
        coord = ScreenCoord(x=0.5, y=0.25, confidence=0.95)
        assert int(coord.x * 1920) == 960
        assert int(coord.y * 1080) == 270

        from PIL import Image
        img = Image.new("RGB", (200, 100), (20, 20, 20))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        annotated = _annotate_grid_overlay(buf.getvalue())
        assert len(annotated) > 0


# ── 7. Channel Bridges, Email & Desktop Companion ─────────────────────────────

class TestChannelsEmailAndDesktop:
    def test_channel_bridge_telegram_and_hmac(self, monkeypatch):
        bridge = ChannelBridge(handler_fn=lambda msg: f"Echo: {msg.text}")
        res = bridge.handle_inbound(
            "telegram",
            {"message": {"from": {"id": 42, "username": "alice"}, "chat": {"id": 99}, "text": "status"}},
        )
        assert res["status"] == "ok"
        assert res["reply"] == "Echo: status"

        monkeypatch.setenv("RAGNAROK_WEBHOOK_SECRET", "top-secret")
        body = b'{"text":"ping"}'
        sig = hmac.new(b"top-secret", body, hashlib.sha256).hexdigest()
        assert bridge.verify_webhook_signature(body, f"sha256={sig}") is True
        assert bridge.verify_webhook_signature(body, "sha256=bad") is False

    def test_desktop_companion_capabilities(self):
        comp = DesktopCompanion()
        caps = comp.capabilities()
        assert "pystray" in caps and "pynput" in caps


# ── 8. FastAPI Endpoints Integration ──────────────────────────────────────────

class TestNewAPIEndpoints:
    @pytest.fixture
    def client(self):
        return TestClient(app, base_url="http://127.0.0.1:8000")

    @pytest.fixture
    def headers(self):
        return {"X-Ragnarok-Token": ACTIVE_TOKEN}

    def test_sessions_crud_and_sse_stream(self, client, headers):
        create_res = client.post("/api/sessions", headers=headers, json={"title": "Test Thread"})
        assert create_res.status_code == 200
        sid = create_res.json()["session"]["id"]

        fake_reply = llm.ChatToolResult(tool_calls=[], final_content="SSE stream works!")
        with patch("ragnarok.llm.chat_with_tools", return_value=fake_reply):
            stream_res = client.post(
                "/api/chat/stream",
                headers=headers,
                json={"message": "Hello stream", "session_id": sid},
            )
        assert stream_res.status_code == 200
        assert "event: token" in stream_res.text
        assert "SSE stream works!" in stream_res.text

        hist_res = client.get(f"/api/sessions/{sid}", headers=headers)
        assert hist_res.status_code == 200
        assert len(hist_res.json()["messages"]) == 2

        del_res = client.delete(f"/api/sessions/{sid}", headers=headers)
        assert del_res.status_code == 200

    def test_rag_upload_search_and_delete(self, client, headers):
        with patch("ragnarok.memory.rag._try_embed", return_value=None):
            up = client.post(
                "/api/rag/upload",
                headers=headers,
                json={"file_name": "architecture_notes.md", "text_content": "Ragnarok uses Merkle audit logs and hybrid RAG."},
            )
            assert up.status_code == 200
            doc_id = up.json()["doc_id"]

            srch = client.get("/api/rag/search?query=Merkle%20audit", headers=headers)
            assert srch.status_code == 200
            assert len(srch.json()["hits"]) >= 1

            rm = client.delete(f"/api/rag/documents/{doc_id}", headers=headers)
            assert rm.status_code == 200

    def test_onboarding_kg_eval_channels_and_provider_endpoints(self, client, headers):
        with patch("ragnarok.llm.is_ollama_alive", return_value=False):
            hw = client.get("/api/onboarding/hardware", headers=headers)
        assert hw.status_code == 200
        assert "recommended_models" in hw.json()

        kg = client.get("/api/kg/graph", headers=headers)
        assert kg.status_code == 200
        assert "stats" in kg.json()

        ev = client.get("/api/eval/summary", headers=headers)
        assert ev.status_code == 200
        assert "datasets" in ev.json()

        ch = client.get("/api/channels/status", headers=headers)
        assert ch.status_code == 200

        prov = client.post("/api/settings/provider", headers=headers, json={"provider": "ollama"})
        assert prov.status_code == 200
        assert prov.json()["provider"] == "ollama"

    def test_live_model_chooser_and_nvidia_preset(self, client, headers):
        with patch("ragnarok.llm.list_models", return_value=["meta/llama-3.1-8b-instruct", "qwen/qwen2.5-coder-32b-instruct"]):
            avail = client.get("/api/models/available?provider=openai_compatible", headers=headers)
        assert avail.status_code == 200
        data = avail.json()
        assert "meta/llama-3.1-8b-instruct" in data["models"]
        assert "https://integrate.api.nvidia.com/v1" == data["nvidia_base_url"]

        upd = client.post(
            "/api/settings/provider",
            headers=headers,
            json={
                "provider": "openai_compatible",
                "openai_base_url": "https://integrate.api.nvidia.com/v1",
                "model_main": "meta/llama-3.3-70b-instruct",
            },
        )
        assert upd.status_code == 200
        assert upd.json()["models"]["main"] == "meta/llama-3.3-70b-instruct"

        # Reset back to ollama default after test
        client.post("/api/settings/provider", headers=headers, json={"provider": "ollama", "model_main": ""})

    def test_voice_transcribe_and_listen_error_status(self, client, headers):
        import io as _io
        import wave
        from ragnarok.skills import voice_listen

        # Build a tiny valid 0.1s 16kHz mono WAV
        buf = _io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"\x00\x00" * 1600)
        b64_wav = "data:audio/wav;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        with patch("ragnarok.skills.voice_listen._transcribe_faster_whisper", return_value="hello ragnarok"):
            tr = client.post("/api/voice/transcribe", headers=headers, json={"audio_base64": b64_wav})
        assert tr.status_code == 200
        assert tr.json()["status"] == "success"
        assert tr.json()["transcript"] == "hello ragnarok"

        with patch("ragnarok.skills.voice_listen.run", return_value="Audio recording failed: no mic"):
            lr = client.post("/api/voice/listen?duration_sec=1.0", headers=headers)
        assert lr.status_code == 200
        assert lr.json()["status"] == "error"
        assert lr.json()["transcript"] == ""

    def test_omni_audio_models_and_audio_chat(self, client, headers):
        with patch("ragnarok.llm.list_models", return_value=["nvidia/nemotron-3.5-lightning-30b-a3b"]):
            avail = client.get("/api/models/available", headers=headers)
        assert avail.status_code == 200
        omni = avail.json()["curated_omni_audio_models"]
        assert "fishaudio/realtime1-mini-thinker" in omni
        assert "higurashi-ai/Haru-4B" in omni

        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.raise_for_status = MagicMock()
        fake_resp.json.return_value = {
            "model": "higurashi-ai/Haru-4B",
            "choices": [{"message": {"content": "Haru audio reply", "audio": {"data": "AAAA"}}}],
        }
        with patch("ragnarok.llm._make_openai_client") as mock_ctx:
            c = MagicMock()
            c.__enter__ = MagicMock(return_value=c)
            c.__exit__ = MagicMock(return_value=False)
            c.post.return_value = fake_resp
            mock_ctx.return_value = c

            r = client.post(
                "/api/voice/omni-chat",
                headers=headers,
                json={
                    "audio_base64": base64.b64encode(b"RIFFtest").decode("ascii"),
                    "audio_format": "wav",
                    "model": "higurashi-ai/Haru-4B",
                },
            )
        assert r.status_code == 200
        assert r.json()["status"] == "success"
        assert r.json()["text"] == "Haru audio reply"
        assert r.json()["audio_base64"] == "AAAA"
