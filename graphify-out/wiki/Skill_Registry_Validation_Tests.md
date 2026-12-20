# Skill Registry Validation Tests

> 18 nodes · cohesion 0.17

## Key Concepts

- **.get()** (22 connections) — `ragnarok/skills/registry.py`
- **TestReadFile** (5 connections) — `tests/test_skills.py`
- **TestAddNote** (4 connections) — `tests/test_skills.py`
- **TestGetTime** (4 connections) — `tests/test_skills.py`
- **TestSearchFiles** (4 connections) — `tests/test_skills.py`
- **.test_empty_content_error()** (2 connections) — `tests/test_skills.py`
- **.test_saves_note()** (2 connections) — `tests/test_skills.py`
- **.test_too_long_error()** (2 connections) — `tests/test_skills.py`
- **.test_human_format()** (2 connections) — `tests/test_skills.py`
- **.test_iso_format()** (2 connections) — `tests/test_skills.py`
- **.test_returns_string()** (2 connections) — `tests/test_skills.py`
- **.test_blocked_outside_allowed()** (2 connections) — `tests/test_skills.py`
- **.test_file_not_found()** (2 connections) — `tests/test_skills.py`
- **.test_reads_allowed_file()** (2 connections) — `tests/test_skills.py`
- **.test_truncation()** (2 connections) — `tests/test_skills.py`
- **.test_finds_gitkeep()** (2 connections) — `tests/test_skills.py`
- **.test_no_results_message()** (2 connections) — `tests/test_skills.py`
- **.test_returns_string()** (2 connections) — `tests/test_skills.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (4 shared connections)
- [Test Skills Module (170)](Test_Skills_Module_170.md) (3 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (3 shared connections)
- [Registry Module (181)](Registry_Module_181.md) (1 shared connections)
- [Working Memory Checkpoints](Working_Memory_Checkpoints.md) (1 shared connections)
- [Built-in Agent Skills Suite](Built-in_Agent_Skills_Suite.md) (1 shared connections)

## Source Files

- `ragnarok/skills/registry.py`
- `tests/test_skills.py`

## Audit Trail

- EXTRACTED: 20 (51%)
- INFERRED: 19 (49%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*