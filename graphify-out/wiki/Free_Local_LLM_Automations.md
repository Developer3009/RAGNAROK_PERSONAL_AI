# Free Local LLM Automations

> 37 nodes · cohesion 0.13

## Key Concepts

- **AutomationManager** (36 connections) — `ragnarok/triggers/automations.py`
- **Any** (12 connections)
- **ChatResult** (11 connections) — `ragnarok/llm.py`
- **.run_rule()** (9 connections) — `ragnarok/triggers/automations.py`
- **.test_scheduler_interval_fires_free_automation()** (9 connections) — `tests/test_automations.py`
- **.close()** (7 connections) — `ragnarok/triggers/automations.py`
- **.create_rule()** (7 connections) — `ragnarok/triggers/automations.py`
- **.dispatch_file_event()** (7 connections) — `ragnarok/triggers/automations.py`
- **._register_in_scheduler()** (7 connections) — `ragnarok/triggers/automations.py`
- **TestAutomationEngine** (7 connections) — `tests/test_automations.py`
- **.test_nl_llm_parser_and_free_execution()** (7 connections) — `tests/test_automations.py`
- **.create_from_natural_language()** (6 connections) — `ragnarok/triggers/automations.py`
- **.get_rule()** (6 connections) — `ragnarok/triggers/automations.py`
- **.list_rules()** (6 connections) — `ragnarok/triggers/automations.py`
- **.test_file_watch_dispatch_matches_allowed_inbox()** (6 connections) — `tests/test_automations.py`
- **._deliver_output()** (5 connections) — `ragnarok/triggers/automations.py`
- **.__init__()** (5 connections) — `ragnarok/triggers/automations.py`
- **.parse_natural_language()** (5 connections) — `ragnarok/triggers/automations.py`
- **._row_to_dict()** (5 connections) — `ragnarok/triggers/automations.py`
- **.start()** (5 connections) — `ragnarok/triggers/automations.py`
- **.test_automation_skill_create_list_delete()** (5 connections) — `tests/test_automations.py`
- **.list_runs()** (4 connections) — `ragnarok/triggers/automations.py`
- **.set_enabled()** (4 connections) — `ragnarok/triggers/automations.py`
- **.test_nl_heuristic_fallback_when_ollama_offline()** (4 connections) — `tests/test_automations.py`
- **TestAutomationSkillAndAPI** (4 connections) — `tests/test_automations.py`
- *... and 12 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (8 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (6 shared connections)
- [Cron Trigger Scheduler](Cron_Trigger_Scheduler.md) (4 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (2 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (2 shared connections)
- [Email Scheduler & IMAP Client](Email_Scheduler_&_IMAP_Client.md) (2 shared connections)
- [Scheduled Trigger Timing Rules](Scheduled_Trigger_Timing_Rules.md) (2 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `ragnarok/llm.py`
- `ragnarok/triggers/automations.py`
- `tests/test_automations.py`

## Audit Trail

- EXTRACTED: 92 (77%)
- INFERRED: 27 (23%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*