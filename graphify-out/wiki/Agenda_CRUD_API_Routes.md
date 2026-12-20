# Agenda CRUD API Routes

> 20 nodes · cohesion 0.11

## Key Concepts

- **get_agenda_db()** (18 connections) — `ragnarok/memory/agenda.py`
- **delete** (7 connections)
- **create_calendar_event()** (6 connections) — `ragnarok/ui/app.py`
- **delete_calendar_event()** (5 connections) — `ragnarok/ui/app.py`
- **delete_todo()** (5 connections) — `ragnarok/ui/app.py`
- **toggle_todo()** (5 connections) — `ragnarok/ui/app.py`
- **CalendarEventCreate** (4 connections) — `ragnarok/ui/app.py`
- **clear_chat_history()** (4 connections) — `ragnarok/ui/app.py`
- **delete_memory()** (4 connections) — `ragnarok/ui/app.py`
- **delete_automation()** (3 connections) — `ragnarok/ui/app.py`
- **delete_rag_document()** (3 connections) — `ragnarok/ui/app.py`
- **delete_session_detail()** (3 connections) — `ragnarok/ui/app.py`
- **Return (or lazily create) the module-level AgendaDB singleton.** (1 connections) — `ragnarok/memory/agenda.py`
- **Clear in-memory chat history records.** (1 connections) — `ragnarok/ui/app.py`
- **Permanently delete a memory. Requires confirm=True.** (1 connections) — `ragnarok/ui/app.py`
- **Request body for creating a calendar event.** (1 connections) — `ragnarok/ui/app.py`
- **Create a new calendar event.** (1 connections) — `ragnarok/ui/app.py`
- **Permanently delete a calendar event.** (1 connections) — `ragnarok/ui/app.py`
- **Permanently delete a to-do task.** (1 connections) — `ragnarok/ui/app.py`
- **Toggle a task between pending and completed.** (1 connections) — `ragnarok/ui/app.py`

## Relationships

- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (12 shared connections)
- [App Module (60)](App_Module_60.md) (11 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (3 shared connections)
- [Offline Agenda & Calendar DB](Offline_Agenda_&_Calendar_DB.md) (2 shared connections)
- [App Module (143)](App_Module_143.md) (2 shared connections)
- [FastAPI Webhook & Vision Routes](FastAPI_Webhook_&_Vision_Routes.md) (2 shared connections)
- [Email Scheduler & IMAP Client](Email_Scheduler_&_IMAP_Client.md) (1 shared connections)
- [App Module (194)](App_Module_194.md) (1 shared connections)
- [App Module (195)](App_Module_195.md) (1 shared connections)

## Source Files

- `ragnarok/memory/agenda.py`
- `ragnarok/ui/app.py`

## Audit Trail

- EXTRACTED: 55 (100%)
- INFERRED: 0 (0%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*