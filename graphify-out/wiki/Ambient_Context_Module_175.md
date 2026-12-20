# Ambient Context Module (175)

> 7 nodes · cohesion 0.33

## Key Concepts

- **ScreenDiffDetector** (8 connections) — `ragnarok/triggers/ambient_context.py`
- **.capture_if_changed()** (4 connections) — `ragnarok/triggers/ambient_context.py`
- **.test_screen_diff_first_capture_always_returns()** (4 connections) — `tests/test_super_agent.py`
- **Captures a screenshot with mss and computes pixel diff vs last capture. Returns…** (1 connections) — `ragnarok/triggers/ambient_context.py`
- **Returns PNG bytes of the primary monitor screenshot if significant change…** (1 connections) — `ragnarok/triggers/ambient_context.py`
- **.__init__()** (1 connections) — `ragnarok/triggers/ambient_context.py`
- **ScreenDiffDetector should always return bytes on first call.** (1 connections) — `tests/test_super_agent.py`

## Relationships

- [Ambient Desktop Context Stream](Ambient_Desktop_Context_Stream.md) (4 shared connections)
- [Autonomous Playwright Web Agent](Autonomous_Playwright_Web_Agent.md) (1 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (1 shared connections)

## Source Files

- `ragnarok/triggers/ambient_context.py`
- `tests/test_super_agent.py`

## Audit Trail

- EXTRACTED: 10 (77%)
- INFERRED: 3 (23%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*