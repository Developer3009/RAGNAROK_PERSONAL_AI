# Email Scheduler & IMAP Client

> 54 nodes · cohesion 0.06

## Key Concepts

- **test_agenda_e2e_3runs.py** (26 connections) — `tests/test_agenda_e2e_3runs.py`
- **email_client.py** (20 connections) — `ragnarok/skills/email_client.py`
- **EmailScheduler** (18 connections) — `ragnarok/agent/email_scheduler.py`
- **.parse_and_schedule()** (12 connections) — `ragnarok/agent/email_scheduler.py`
- **run()** (9 connections) — `ragnarok/skills/agenda_manager.py`
- **run()** (8 connections) — `ragnarok/skills/email_client.py`
- **fetch_recent_emails()** (7 connections) — `ragnarok/skills/email_client.py`
- **parametrize** (7 connections)
- **test_email_ai_parsing()** (7 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_agenda_manager_skill_run()** (6 connections) — `tests/test_agenda_e2e_3runs.py`
- **send_email()** (5 connections) — `ragnarok/skills/email_client.py`
- **_get_credentials()** (4 connections) — `ragnarok/skills/email_client.py`
- **test_email_parsing_handles_llm_error()** (4 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_email_parsing_handles_markdown_fences()** (4 connections) — `tests/test_agenda_e2e_3runs.py`
- **._extract_json()** (3 connections) — `ragnarok/agent/email_scheduler.py`
- **test_agenda_manager_unknown_action()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_calendar_crud()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_rest_api_full_flow()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_rest_api_todos_date_time_filter()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_todo_crud()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **test_todo_date_time_range_filter()** (3 connections) — `tests/test_agenda_e2e_3runs.py`
- **email** (2 connections)
- **imaplib** (2 connections)
- **_decode_hdr()** (2 connections) — `ragnarok/skills/email_client.py`
- **Any** (2 connections)
- *... and 29 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (17 shared connections)
- [Offline Agenda & Calendar DB](Offline_Agenda_&_Calendar_DB.md) (9 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (3 shared connections)
- [App Module (195)](App_Module_195.md) (2 shared connections)
- [Free Local LLM Automations](Free_Local_LLM_Automations.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)
- [Agenda CRUD API Routes](Agenda_CRUD_API_Routes.md) (1 shared connections)
- [Prompt Injection Defense](Prompt_Injection_Defense.md) (1 shared connections)

## Source Files

- `ragnarok/agent/email_scheduler.py`
- `ragnarok/skills/agenda_manager.py`
- `ragnarok/skills/email_client.py`
- `tests/test_agenda_e2e_3runs.py`

## Audit Trail

- EXTRACTED: 106 (90%)
- INFERRED: 12 (10%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*