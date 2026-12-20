# CLI & Working Memory Snapshots

> 15 nodes · cohesion 0.13

## Key Concepts

- **main()** (37 connections) — `ragnarok/cli.py`
- **.reset()** (7 connections) — `ragnarok/agent/loop.py`
- **.history_snapshot()** (4 connections) — `ragnarok/agent/loop.py`
- **_ensure_ui_server_running()** (4 connections) — `ragnarok/cli.py`
- **.snapshot()** (3 connections) — `ragnarok/agent/history.py`
- **.history()** (3 connections) — `ragnarok/agent/loop.py`
- **ragnarok/__main__.py** (3 connections) — `ragnarok/__main__.py`
- **.clear()** (2 connections) — `ragnarok/agent/history.py`
- **Serialise for working-memory checkpointing.** (1 connections) — `ragnarok/agent/history.py`
- **Clear conversation history, plan, and reset safety session states.** (1 connections) — `ragnarok/agent/loop.py`
- **_run()** (1 connections) — `ragnarok/cli.py`
- **cli_approval()** (1 connections) — `ragnarok/cli.py`
- **_daily_brief()** (1 connections) — `ragnarok/cli.py`
- **Ensure the FastAPI/uvicorn server is active in a background daemon thread.** (1 connections) — `ragnarok/cli.py`
- **ragnarok/__main__.py ───────────────────── Allows `python -m ragnarok` to…** (1 connections) — `ragnarok/__main__.py`

## Relationships

- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (7 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [Test Phase6 Triggers Module (66)](Test_Phase6_Triggers_Module_66.md) (5 shared connections)
- [Cron Trigger Scheduler](Cron_Trigger_Scheduler.md) (5 shared connections)
- [Watchdog Module (61)](Watchdog_Module_61.md) (4 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (3 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (2 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (2 shared connections)
- [Self Correction Module (78)](Self_Correction_Module_78.md) (1 shared connections)
- [Channel Bridges & Desktop Tray](Channel_Bridges_&_Desktop_Tray.md) (1 shared connections)
- [Scheduled Trigger Timing Rules](Scheduled_Trigger_Timing_Rules.md) (1 shared connections)
- [Offline Voice Speech Recognition](Offline_Voice_Speech_Recognition.md) (1 shared connections)

## Source Files

- `ragnarok/__main__.py`
- `ragnarok/agent/history.py`
- `ragnarok/agent/loop.py`
- `ragnarok/cli.py`

## Audit Trail

- EXTRACTED: 27 (48%)
- INFERRED: 29 (52%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*