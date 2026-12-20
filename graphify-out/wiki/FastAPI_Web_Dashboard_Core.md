# FastAPI Web Dashboard Core

> 44 nodes · cohesion 0.07

## Key Concepts

- **app.py** (175 connections) — `ragnarok/ui/app.py`
- **BaseModel** (22 connections)
- **ingest_rag_path()** (7 connections) — `ragnarok/ui/app.py`
- **pin_memory()** (6 connections) — `ragnarok/ui/app.py`
- **respond_approval()** (6 connections) — `ragnarok/ui/app.py`
- **voice_speak_api()** (6 connections) — `ragnarok/ui/app.py`
- **get_kg()** (5 connections) — `ragnarok/memory/knowledge_graph.py`
- **get_artifacts_root()** (5 connections) — `ragnarok/skills/code_interpreter.py`
- **update_llm_provider()** (5 connections) — `ragnarok/ui/app.py`
- **create_automation()** (4 connections) — `ragnarok/ui/app.py`
- **create_session()** (4 connections) — `ragnarok/ui/app.py`
- **get_kg_snapshot()** (4 connections) — `ragnarok/ui/app.py`
- **upload_rag_document()** (4 connections) — `ragnarok/ui/app.py`
- **ApprovalActionRequest** (3 connections) — `ragnarok/ui/app.py`
- **AutomationCreateRequest** (3 connections) — `ragnarok/ui/app.py`
- **AutomationNLRequest** (3 connections) — `ragnarok/ui/app.py`
- **ClipboardAskRequest** (3 connections) — `ragnarok/ui/app.py`
- **get_generated_artifact()** (3 connections) — `ragnarok/ui/app.py`
- **get_session_token()** (3 connections) — `ragnarok/ui/app.py`
- **PinRequest** (3 connections) — `ragnarok/ui/app.py`
- **ProviderConfigRequest** (3 connections) — `ragnarok/ui/app.py`
- **RAGIngestPathRequest** (3 connections) — `ragnarok/ui/app.py`
- **RAGUploadRequest** (3 connections) — `ragnarok/ui/app.py`
- **SessionCreateRequest** (3 connections) — `ragnarok/ui/app.py`
- **token_websocket()** (3 connections) — `ragnarok/ui/app.py`
- *... and 19 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (33 shared connections)
- [App Module (60)](App_Module_60.md) (32 shared connections)
- [FastAPI Webhook & Vision Routes](FastAPI_Webhook_&_Vision_Routes.md) (23 shared connections)
- [App Module (59)](App_Module_59.md) (15 shared connections)
- [Agenda CRUD API Routes](Agenda_CRUD_API_Routes.md) (12 shared connections)
- [App Module (143)](App_Module_143.md) (12 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (8 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (7 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (6 shared connections)
- [Onboarding Module (56)](Onboarding_Module_56.md) (5 shared connections)
- [Screen Capture & GUI Grounding](Screen_Capture_&_GUI_Grounding.md) (5 shared connections)
- [Channel Bridges & Desktop Tray](Channel_Bridges_&_Desktop_Tray.md) (3 shared connections)

## Source Files

- `ragnarok/memory/knowledge_graph.py`
- `ragnarok/skills/code_interpreter.py`
- `ragnarok/ui/app.py`

## Audit Trail

- EXTRACTED: 250 (99%)
- INFERRED: 2 (1%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*