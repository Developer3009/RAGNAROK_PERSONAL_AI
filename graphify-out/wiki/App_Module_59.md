# App Module (59)

> 34 nodes · cohesion 0.10

## Key Concepts

- **InputValidator** (15 connections) — `ragnarok/safety/input_guard.py`
- **.validate_chat_message()** (13 connections) — `ragnarok/safety/input_guard.py`
- **extract_artifacts()** (11 connections) — `ragnarok/agent/sessions.py`
- **chat_with_agent()** (10 connections) — `ragnarok/ui/app.py`
- **chat_with_agent_stream()** (10 connections) — `ragnarok/ui/app.py`
- **swarm_chat()** (9 connections) — `ragnarok/ui/app.py`
- **TestInputValidator** (9 connections) — `tests/test_security_hardening.py`
- **add_memory()** (8 connections) — `ragnarok/ui/app.py`
- **clipboard_ask()** (7 connections) — `ragnarok/ui/app.py`
- **create_automation_from_text()** (6 connections) — `ragnarok/ui/app.py`
- **Request** (6 connections)
- **.validate_memory_text()** (5 connections) — `ragnarok/safety/input_guard.py`
- **ChatRequest** (5 connections) — `ragnarok/ui/app.py`
- **SecurityHeadersMiddleware** (4 connections) — `ragnarok/ui/app.py`
- **MemoryCreateRequest** (3 connections) — `ragnarok/ui/app.py`
- **_event_generator()** (2 connections) — `ragnarok/ui/app.py`
- **.dispatch()** (2 connections) — `ragnarok/ui/app.py`
- **.test_control_chars_stripped()** (2 connections) — `tests/test_security_hardening.py`
- **.test_empty_message_raises()** (2 connections) — `tests/test_security_hardening.py`
- **.test_memory_text_too_long_raises()** (2 connections) — `tests/test_security_hardening.py`
- **.test_memory_text_valid()** (2 connections) — `tests/test_security_hardening.py`
- **.test_too_long_message_raises()** (2 connections) — `tests/test_security_hardening.py`
- **.test_valid_message_passes()** (2 connections) — `tests/test_security_hardening.py`
- **.test_whitespace_only_raises()** (2 connections) — `tests/test_security_hardening.py`
- **BaseHTTPMiddleware** (1 connections)
- *... and 9 more nodes in this community*

## Relationships

- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (15 shared connections)
- [FastAPI Webhook & Vision Routes](FastAPI_Webhook_&_Vision_Routes.md) (7 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [App Module (60)](App_Module_60.md) (5 shared connections)
- [Multi-Session Chat & Artifacts](Multi-Session_Chat_&_Artifacts.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (3 shared connections)
- [Channel Bridges & Desktop Tray](Channel_Bridges_&_Desktop_Tray.md) (2 shared connections)

## Source Files

- `ragnarok/agent/sessions.py`
- `ragnarok/safety/input_guard.py`
- `ragnarok/ui/app.py`
- `tests/test_security_hardening.py`

## Audit Trail

- EXTRACTED: 84 (88%)
- INFERRED: 11 (12%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*