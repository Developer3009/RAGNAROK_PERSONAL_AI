# Screen Capture & GUI Grounding

> 71 nodes · cohesion 0.05

## Key Concepts

- **gui_action.py** (23 connections) — `ragnarok/skills/gui_action.py`
- **test_screen_sharing_e2e_3runs.py** (17 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **run()** (13 connections) — `ragnarok/skills/gui_action.py`
- **base64** (12 connections)
- **io** (12 connections)
- **capture_screen.py** (12 connections) — `ragnarok/skills/capture_screen.py`
- **screen_analyzer.py** (12 connections) — `ragnarok/vision/screen_analyzer.py`
- **analyze_screen_frame()** (12 connections) — `ragnarok/vision/screen_analyzer.py`
- **get_screen_metadata()** (11 connections) — `ragnarok/vision/screen_analyzer.py`
- **_query_vlm_grounding()** (8 connections) — `ragnarok/skills/gui_action.py`
- **ScreenCoord** (8 connections) — `ragnarok/skills/gui_action.py`
- **_create_test_image_bytes()** (8 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **TestGuiActionManifest** (7 connections) — `tests/test_innovations.py`
- **_capture_screenshot()** (6 connections) — `ragnarok/skills/capture_screen.py`
- **run()** (6 connections) — `ragnarok/skills/capture_screen.py`
- **_annotate_grid_overlay()** (6 connections) — `ragnarok/skills/gui_action.py`
- **test_capture_screen_uses_shared_laptop_frame()** (6 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **_detect_human_gate()** (5 connections) — `ragnarok/skills/web_agent.py`
- **parametrize** (5 connections)
- **test_rest_api_analyze_screen()** (5 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **test_rest_api_stream_frame_and_status()** (5 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **test_screen_metadata_extraction()** (5 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **test_screen_vision_analysis_mocked()** (5 connections) — `tests/test_screen_sharing_e2e_3runs.py`
- **_describe_image()** (4 connections) — `ragnarok/skills/capture_screen.py`
- **_capture_screenshot()** (4 connections) — `ragnarok/skills/gui_action.py`
- *... and 46 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (38 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (5 shared connections)
- [FastAPI Webhook & Vision Routes](FastAPI_Webhook_&_Vision_Routes.md) (4 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (2 shared connections)
- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (1 shared connections)
- [Autonomous Playwright Web Agent](Autonomous_Playwright_Web_Agent.md) (1 shared connections)

## Source Files

- `ragnarok/skills/capture_screen.py`
- `ragnarok/skills/gui_action.py`
- `ragnarok/skills/web_agent.py`
- `ragnarok/vision/__init__.py`
- `ragnarok/vision/screen_analyzer.py`
- `tests/test_e2e_user_flows_3x.py`
- `tests/test_innovations.py`
- `tests/test_major_upgrades.py`
- `tests/test_screen_sharing_e2e_3runs.py`

## Audit Trail

- EXTRACTED: 171 (99%)
- INFERRED: 2 (1%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*