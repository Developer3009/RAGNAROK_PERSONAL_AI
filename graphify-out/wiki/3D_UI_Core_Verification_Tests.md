# 3D UI Core Verification Tests

> 22 nodes · cohesion 0.11

## Key Concepts

- **test_ui_core.py** (13 connections) — `tests/test_ui_core.py`
- **parametrize** (6 connections)
- **test_banner_color_33ccff_3x()** (3 connections) — `tests/test_ui_core.py`
- **test_cli_banner_matches_image_typography_3x()** (3 connections) — `tests/test_ui_core.py`
- **test_core_mode_state_end_to_end_runs()** (3 connections) — `tests/test_ui_core.py`
- **test_ragnarok_branding_and_elements_removed_3x()** (3 connections) — `tests/test_ui_core.py`
- **test_security_token_voice_command_resilience_3x()** (3 connections) — `tests/test_ui_core.py`
- **test_voice_input_tool_use_and_voice_output_end_to_end_3x()** (3 connections) — `tests/test_ui_core.py`
- **starlette_testclient** (2 connections)
- **client()** (2 connections) — `tests/test_ui_core.py`
- **test_core_ui_rendered_properly()** (2 connections) — `tests/test_ui_core.py`
- **test_threejs_static_library_served()** (2 connections) — `tests/test_ui_core.py`
- **fixture** (1 connections)
- **Unit and integration tests verifying the Ragnarok 3D UI Core and its assets.** (1 connections) — `tests/test_ui_core.py`
- **Test 3 times across CLI and UI targets that banner color is #33ccff.** (1 connections) — `tests/test_ui_core.py`
- **Test that the 3D Core HTML is served properly with Three.js and no obscuring…** (1 connections) — `tests/test_ui_core.py`
- **Test end-to-end 3 times with distinct input data: 1. Voice input transcribed…** (1 connections) — `tests/test_ui_core.py`
- **Test End-to-End 3x: Validates that voice commands NEVER fail with 'Invalid or…** (1 connections) — `tests/test_ui_core.py`
- **Test that Three.js library is accessible locally without CDN requirement.** (1 connections) — `tests/test_ui_core.py`
- **Test end-to-end 3+ times with distinct modes that UI state and status respond.** (1 connections) — `tests/test_ui_core.py`
- **Test 3 times that Synapse AI is rebranded to Ragnarok, logo is present, and…** (1 connections) — `tests/test_ui_core.py`
- **Test 3 times with different criteria that CLI banner matches the stylized image…** (1 connections) — `tests/test_ui_core.py`

## Relationships

- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (1 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (1 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `tests/test_ui_core.py`

## Audit Trail

- EXTRACTED: 29 (100%)
- INFERRED: 0 (0%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*