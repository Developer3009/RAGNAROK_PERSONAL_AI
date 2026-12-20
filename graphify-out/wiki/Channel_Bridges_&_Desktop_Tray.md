# Channel Bridges & Desktop Tray

> 46 nodes · cohesion 0.07

## Key Concepts

- **ChannelBridge** (16 connections) — `ragnarok/channels/bridge.py`
- **DesktopCompanion** (12 connections) — `ragnarok/desktop/tray.py`
- **tray.py** (11 connections) — `ragnarok/desktop/tray.py`
- **ChannelMessage** (8 connections) — `ragnarok/channels/bridge.py`
- **server.py** (8 connections) — `ragnarok/ui/server.py`
- **.handle_inbound()** (7 connections) — `ragnarok/channels/bridge.py`
- **start_server()** (7 connections) — `ragnarok/ui/server.py`
- **.parse_payload()** (5 connections) — `ragnarok/channels/bridge.py`
- **get_channel_bridge()** (5 connections) — `ragnarok/channels/bridge.py`
- **channels/__init__.py** (5 connections) — `ragnarok/channels/__init__.py`
- **.capabilities()** (5 connections) — `ragnarok/desktop/tray.py`
- **.start()** (5 connections) — `ragnarok/desktop/tray.py`
- **main()** (5 connections) — `ragnarok/desktop/tray.py`
- **TestChannelsEmailAndDesktop** (5 connections) — `tests/test_major_upgrades.py`
- **webbrowser** (5 connections)
- **argparse** (4 connections)
- **.test_channel_bridge_telegram_and_hmac()** (4 connections) — `tests/test_major_upgrades.py`
- **Any** (3 connections)
- **desktop/__init__.py** (3 connections) — `ragnarok/desktop/__init__.py`
- **.open_dashboard()** (3 connections) — `ragnarok/desktop/tray.py`
- **.send_clipboard_prompt()** (3 connections) — `ragnarok/desktop/tray.py`
- **._handle_channel_message()** (3 connections) — `ragnarok/ui/app.py`
- **main()** (3 connections) — `ragnarok/ui/server.py`
- **.test_desktop_companion_capabilities()** (3 connections) — `tests/test_major_upgrades.py`
- **.__init__()** (2 connections) — `ragnarok/channels/bridge.py`
- *... and 21 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (14 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (3 shared connections)
- [App Module (59)](App_Module_59.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (1 shared connections)
- [CLI & Working Memory Snapshots](CLI_&_Working_Memory_Snapshots.md) (1 shared connections)
- [Conversation History & Browser](Conversation_History_&_Browser.md) (1 shared connections)

## Source Files

- `ragnarok/channels/__init__.py`
- `ragnarok/channels/bridge.py`
- `ragnarok/desktop/__init__.py`
- `ragnarok/desktop/tray.py`
- `ragnarok/ui/app.py`
- `ragnarok/ui/server.py`
- `tests/test_major_upgrades.py`

## Audit Trail

- EXTRACTED: 86 (90%)
- INFERRED: 10 (10%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*