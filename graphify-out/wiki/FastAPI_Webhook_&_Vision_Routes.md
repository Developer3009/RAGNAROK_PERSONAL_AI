# FastAPI Webhook & Vision Routes

> 21 nodes · cohesion 0.10

## Key Concepts

- **post** (26 connections)
- **analyze_screen()** (8 connections) — `ragnarok/ui/app.py`
- **stream_screen_frame()** (6 connections) — `ragnarok/ui/app.py`
- **channels_webhook()** (5 connections) — `ragnarok/ui/app.py`
- **update_settings()** (5 connections) — `ragnarok/ui/app.py`
- **voice_listen_api()** (5 connections) — `ragnarok/ui/app.py`
- **rotate_token()** (4 connections) — `ragnarok/ui/app.py`
- **ScreenAnalyzeRequest** (4 connections) — `ragnarok/ui/app.py`
- **ScreenStreamFrameRequest** (4 connections) — `ragnarok/ui/app.py`
- **run_automation_now()** (3 connections) — `ragnarok/ui/app.py`
- **SettingsUpdateRequest** (3 connections) — `ragnarok/ui/app.py`
- **toggle_automation()** (3 connections) — `ragnarok/ui/app.py`
- **verify_token()** (3 connections) — `ragnarok/ui/app.py`
- **Receive a lightweight video frame from the browser's live screen share stream.** (1 connections) — `ragnarok/ui/app.py`
- **Verifies the token using the rotator (supports grace-period tokens and…** (1 connections) — `ragnarok/ui/app.py`
- **Updates active settings in memory.** (1 connections) — `ragnarok/ui/app.py`
- **Manually rotate the UI authentication token immediately.** (1 connections) — `ragnarok/ui/app.py`
- **Record speech from microphone and transcribe via local Whisper.** (1 connections) — `ragnarok/ui/app.py`
- **Request to inspect or ask questions about the shared laptop screen.** (1 connections) — `ragnarok/ui/app.py`
- **Periodic frame pushed from WebRTC screen share stream to keep the agent updated.** (1 connections) — `ragnarok/ui/app.py`
- **Analyze a shared laptop screen frame or capture the desktop using local vision…** (1 connections) — `ragnarok/ui/app.py`

## Relationships

- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (23 shared connections)
- [App Module (60)](App_Module_60.md) (8 shared connections)
- [App Module (59)](App_Module_59.md) (7 shared connections)
- [Screen Capture & GUI Grounding](Screen_Capture_&_GUI_Grounding.md) (4 shared connections)
- [Agenda CRUD API Routes](Agenda_CRUD_API_Routes.md) (2 shared connections)
- [App Module (194)](App_Module_194.md) (1 shared connections)
- [App Module (195)](App_Module_195.md) (1 shared connections)
- [Offline Voice Speech Recognition](Offline_Voice_Speech_Recognition.md) (1 shared connections)

## Source Files

- `ragnarok/ui/app.py`

## Audit Trail

- EXTRACTED: 67 (100%)
- INFERRED: 0 (0%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*