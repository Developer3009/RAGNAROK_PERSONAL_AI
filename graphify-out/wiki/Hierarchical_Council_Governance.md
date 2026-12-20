# Hierarchical Council Governance

> 45 nodes · cohesion 0.07

## Key Concepts

- **AgentCouncil** (18 connections) — `ragnarok/agent/council.py`
- **TaskDAG** (14 connections) — `ragnarok/agent/council.py`
- **TestAgentCouncil** (14 connections) — `tests/test_super_agent.py`
- **TaskNode** (10 connections) — `ragnarok/agent/council.py`
- **._chat()** (7 connections) — `ragnarok/agent/council.py`
- **.critique()** (7 connections) — `ragnarok/agent/council.py`
- **.run_full()** (7 connections) — `ragnarok/agent/council.py`
- **_make_llm_mock()** (7 connections) — `tests/test_super_agent.py`
- **.test_critique_parses_report()** (7 connections) — `tests/test_super_agent.py`
- **.test_execute_completes_all_nodes()** (7 connections) — `tests/test_super_agent.py`
- **.decompose()** (6 connections) — `ragnarok/agent/council.py`
- **.execute()** (6 connections) — `ragnarok/agent/council.py`
- **.test_dag_topological_order()** (6 connections) — `tests/test_super_agent.py`
- **.test_decompose_valid_dag()** (5 connections) — `tests/test_super_agent.py`
- **.synthesize()** (4 connections) — `ragnarok/agent/council.py`
- **.topological_order()** (4 connections) — `ragnarok/agent/council.py`
- **.test_decompose_fallback_on_bad_json()** (4 connections) — `tests/test_super_agent.py`
- **CritiqueReport** (3 connections) — `ragnarok/agent/council.py`
- **.from_dict()** (2 connections) — `ragnarok/agent/council.py`
- **.__init__()** (2 connections) — `ragnarok/agent/council.py`
- **.to_dict()** (2 connections) — `ragnarok/agent/council.py`
- **.test_manifest_valid()** (2 connections) — `tests/test_super_agent.py`
- **.test_skill_run_missing_goal()** (2 connections) — `tests/test_super_agent.py`
- **.__init__()** (1 connections) — `ragnarok/agent/council.py`
- **.to_str()** (1 connections) — `ragnarok/agent/council.py`
- *... and 20 more nodes in this community*

## Relationships

- [Test Super Agent Module (135)](Test_Super_Agent_Module_135.md) (6 shared connections)
- [Autonomous Playwright Web Agent](Autonomous_Playwright_Web_Agent.md) (5 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (4 shared connections)
- [Playbook Experience Replay](Playbook_Experience_Replay.md) (2 shared connections)
- [Council Module (182)](Council_Module_182.md) (1 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)
- [Test Super Agent Module (188)](Test_Super_Agent_Module_188.md) (1 shared connections)

## Source Files

- `ragnarok/agent/council.py`
- `tests/test_super_agent.py`

## Audit Trail

- EXTRACTED: 87 (93%)
- INFERRED: 7 (7%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*