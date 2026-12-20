# Autonomous Playwright Web Agent

> 55 nodes · cohesion 0.05

## Key Concepts

- **test_super_agent.py** (34 connections) — `tests/test_super_agent.py`
- **.run_async()** (16 connections) — `ragnarok/skills/web_agent.py`
- **BrowserSession** (15 connections) — `ragnarok/skills/web_agent.py`
- **TestWebAgent** (14 connections) — `tests/test_super_agent.py`
- **WebAgentLoop** (10 connections) — `ragnarok/skills/web_agent.py`
- **.test_web_agent_loop_async()** (8 connections) — `tests/test_super_agent.py`
- **.test_browser_session_navigate_safe()** (7 connections) — `tests/test_super_agent.py`
- **_is_safe_url()** (6 connections) — `ragnarok/skills/web_agent.py`
- **asyncio** (5 connections)
- **.navigate()** (5 connections) — `ragnarok/skills/web_agent.py`
- **_extract_a11y_tree()** (5 connections) — `ragnarok/skills/web_agent.py`
- **.test_browser_session_blocked_url()** (5 connections) — `tests/test_super_agent.py`
- **_extract_som_elements()** (4 connections) — `ragnarok/skills/web_agent.py`
- **get_web_agent()** (4 connections) — `ragnarok/skills/web_agent.py`
- **run()** (4 connections) — `ragnarok/skills/web_agent.py`
- **._decide()** (4 connections) — `ragnarok/skills/web_agent.py`
- **.start()** (3 connections) — `ragnarok/skills/web_agent.py`
- **.stop()** (3 connections) — `ragnarok/skills/web_agent.py`
- **_walk()** (3 connections) — `ragnarok/skills/web_agent.py`
- **.run_sync()** (3 connections) — `ragnarok/skills/web_agent.py`
- **.click()** (2 connections) — `ragnarok/skills/web_agent.py`
- **.extract_text()** (2 connections) — `ragnarok/skills/web_agent.py`
- **.scroll()** (2 connections) — `ragnarok/skills/web_agent.py`
- **.type_text()** (2 connections) — `ragnarok/skills/web_agent.py`
- **Any** (2 connections)
- *... and 30 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (16 shared connections)
- [Playbook Experience Replay](Playbook_Experience_Replay.md) (7 shared connections)
- [Test Super Agent Module (135)](Test_Super_Agent_Module_135.md) (6 shared connections)
- [Ambient Desktop Context Stream](Ambient_Desktop_Context_Stream.md) (6 shared connections)
- [Hierarchical Council Governance](Hierarchical_Council_Governance.md) (5 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)
- [Screen Capture & GUI Grounding](Screen_Capture_&_GUI_Grounding.md) (1 shared connections)
- [Ambient Context Module (175)](Ambient_Context_Module_175.md) (1 shared connections)
- [Test Super Agent Module (188)](Test_Super_Agent_Module_188.md) (1 shared connections)

## Source Files

- `ragnarok/skills/web_agent.py`
- `tests/test_super_agent.py`

## Audit Trail

- EXTRACTED: 110 (89%)
- INFERRED: 13 (11%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*