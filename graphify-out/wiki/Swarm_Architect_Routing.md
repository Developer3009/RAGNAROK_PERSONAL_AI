# Swarm Architect Routing

> 12 nodes · cohesion 0.18

## Key Concepts

- **ExecutorAgent** (9 connections) — `ragnarok/agent/swarm.py`
- **ArchitectAgent** (8 connections) — `ragnarok/agent/swarm.py`
- **.classify()** (6 connections) — `ragnarok/agent/swarm.py`
- **.__init__()** (5 connections) — `ragnarok/agent/swarm.py`
- **test_flow6_swarm_run1_architect_classification()** (4 connections) — `tests/test_e2e_user_flows_3x.py`
- **.__init__()** (2 connections) — `ragnarok/agent/swarm.py`
- **.__init__()** (2 connections) — `ragnarok/agent/swarm.py`
- **Any** (1 connections)
- **Classify a user request via the small LLM model. Returns a dict with keys:…** (1 connections) — `ragnarok/agent/swarm.py`
- **Wraps the main AgentLoop to execute tool-using tasks. Can be given a pre-…** (1 connections) — `ragnarok/agent/swarm.py`
- **Lightweight task classifier and planner. Uses the small model to quickly…** (1 connections) — `ragnarok/agent/swarm.py`
- **Run 1: ArchitectAgent classifies request complexity and tool needs.** (1 connections) — `tests/test_e2e_user_flows_3x.py`

## Relationships

- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (5 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (4 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (3 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)
- [Agent Loop Execution Engine](Agent_Loop_Execution_Engine.md) (2 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)

## Source Files

- `ragnarok/agent/swarm.py`
- `tests/test_e2e_user_flows_3x.py`

## Audit Trail

- EXTRACTED: 23 (79%)
- INFERRED: 6 (21%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*