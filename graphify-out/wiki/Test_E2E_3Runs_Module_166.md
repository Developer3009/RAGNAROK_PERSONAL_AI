# Test E2E 3Runs Module (166)

> 10 nodes · cohesion 0.24

## Key Concepts

- **test_e2e_flow_merkle_audit_integrity()** (9 connections) — `tests/test_e2e_3runs.py`
- **parametrize** (7 connections)
- **test_e2e_flow_vault_lifecycle()** (7 connections) — `tests/test_e2e_3runs.py`
- **test_e2e_flow_shadow_worker_sentinel()** (6 connections) — `tests/test_e2e_3runs.py`
- **Path** (4 connections)
- **test_e2e_flow_voice_and_gui_dispatch()** (4 connections) — `tests/test_e2e_3runs.py`
- **Run flow: Append chained events -> verify valid chain -> tamper with an event…** (1 connections) — `tests/test_e2e_3runs.py`
- **Run flow: Error occurs in log -> Sentinel detects traceback -> classifies ->…** (1 connections) — `tests/test_e2e_3runs.py`
- **Run flow: Voice skill validation + GUI action parameter dispatch validation.** (1 connections) — `tests/test_e2e_3runs.py`
- **Run flow: Hardware fingerprint -> vault set -> encrypted-at-rest check ->…** (1 connections) — `tests/test_e2e_3runs.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (6 shared connections)
- [Temporal Knowledge Graph (Yggdrasil)](Temporal_Knowledge_Graph_Yggdrasil.md) (2 shared connections)
- [Hardware-Bound Secret Vault](Hardware-Bound_Secret_Vault.md) (2 shared connections)
- [Merkle Chain Audit Trail](Merkle_Chain_Audit_Trail.md) (2 shared connections)
- [Shadow Worker Module (80)](Shadow_Worker_Module_80.md) (2 shared connections)
- [Vault Module (74)](Vault_Module_74.md) (2 shared connections)
- [MCP Hub & Auto-Forge](MCP_Hub_&_Auto-Forge.md) (1 shared connections)
- [P2P Mesh Swarm (Valhalla)](P2P_Mesh_Swarm_Valhalla.md) (1 shared connections)
- [Streaming Voice & Interrupts](Streaming_Voice_&_Interrupts.md) (1 shared connections)

## Source Files

- `tests/test_e2e_3runs.py`

## Audit Trail

- EXTRACTED: 25 (83%)
- INFERRED: 5 (17%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*