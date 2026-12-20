# Offline Agenda & Calendar DB

> 47 nodes · cohesion 0.08

## Key Concepts

- **AgendaDB** (28 connections) — `ragnarok/memory/agenda.py`
- **._get_conn()** (14 connections) — `ragnarok/memory/agenda.py`
- **TodoTask** (10 connections) — `ragnarok/memory/agenda.py`
- **CalendarEvent** (9 connections) — `ragnarok/memory/agenda.py`
- **.get_task()** (7 connections) — `ragnarok/memory/agenda.py`
- **.update_task()** (7 connections) — `ragnarok/memory/agenda.py`
- **.get_event()** (6 connections) — `ragnarok/memory/agenda.py`
- **.list_events()** (6 connections) — `ragnarok/memory/agenda.py`
- **.list_tasks()** (6 connections) — `ragnarok/memory/agenda.py`
- **.update_event()** (6 connections) — `ragnarok/memory/agenda.py`
- **.close()** (5 connections) — `ragnarok/memory/agenda.py`
- **.create_event()** (5 connections) — `ragnarok/memory/agenda.py`
- **.create_task()** (5 connections) — `ragnarok/memory/agenda.py`
- **._row_to_event()** (5 connections) — `ragnarok/memory/agenda.py`
- **._row_to_task()** (5 connections) — `ragnarok/memory/agenda.py`
- **.toggle_task()** (5 connections) — `ragnarok/memory/agenda.py`
- **test_client()** (5 connections) — `tests/test_agenda_e2e_3runs.py`
- **tmp_agenda_db()** (5 connections) — `tests/test_agenda_e2e_3runs.py`
- **.__init__()** (3 connections) — `ragnarok/agent/email_scheduler.py`
- **.delete_event()** (3 connections) — `ragnarok/memory/agenda.py`
- **.delete_task()** (3 connections) — `ragnarok/memory/agenda.py`
- **.__init__()** (3 connections) — `ragnarok/memory/agenda.py`
- **._init_schema()** (3 connections) — `ragnarok/memory/agenda.py`
- **._new_id()** (3 connections) — `ragnarok/memory/agenda.py`
- **Any** (2 connections)
- *... and 22 more nodes in this community*

## Relationships

- [Email Scheduler & IMAP Client](Email_Scheduler_&_IMAP_Client.md) (9 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [Agenda CRUD API Routes](Agenda_CRUD_API_Routes.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (2 shared connections)

## Source Files

- `ragnarok/agent/email_scheduler.py`
- `ragnarok/memory/agenda.py`
- `tests/test_agenda_e2e_3runs.py`

## Audit Trail

- EXTRACTED: 95 (94%)
- INFERRED: 6 (6%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*