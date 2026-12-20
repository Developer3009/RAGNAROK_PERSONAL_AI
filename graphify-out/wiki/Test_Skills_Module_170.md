# Test Skills Module (170)

> 9 nodes · cohesion 0.28

## Key Concepts

- **TestSkillRegistry** (8 connections) — `tests/test_skills.py`
- **.validate_call()** (7 connections) — `ragnarok/skills/registry.py`
- **.test_get_known_skill()** (2 connections) — `tests/test_skills.py`
- **.test_get_unknown_returns_none()** (2 connections) — `tests/test_skills.py`
- **.test_validate_call_missing_required()** (2 connections) — `tests/test_skills.py`
- **.test_validate_call_unknown_tool()** (2 connections) — `tests/test_skills.py`
- **.test_validate_call_valid()** (2 connections) — `tests/test_skills.py`
- **Validate a tool call against its schema before execution. Returns: (True, "")…** (1 connections) — `ragnarok/skills/registry.py`
- **.test_loads_builtin_skills()** (1 connections) — `tests/test_skills.py`

## Relationships

- [Skill Registry Validation Tests](Skill_Registry_Validation_Tests.md) (3 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (2 shared connections)
- [Registry Module (181)](Registry_Module_181.md) (1 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (1 shared connections)

## Source Files

- `ragnarok/skills/registry.py`
- `tests/test_skills.py`

## Audit Trail

- EXTRACTED: 12 (71%)
- INFERRED: 5 (29%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*