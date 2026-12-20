# P2P Mesh Swarm (Valhalla)

> 65 nodes · cohesion 0.05

## Key Concepts

- **ValhallaMeshNode** (20 connections) — `ragnarok/agent/mesh_swarm.py`
- **MeshTransport** (13 connections) — `ragnarok/agent/mesh_swarm.py`
- **TestMeshSwarm** (13 connections) — `tests/test_innovations.py`
- **MeshPeer** (12 connections) — `ragnarok/agent/mesh_swarm.py`
- **MeshTaskRequest** (10 connections) — `ragnarok/agent/mesh_swarm.py`
- **test_e2e_flow_mesh_swarm()** (10 connections) — `tests/test_e2e_3runs.py`
- **MeshDiscovery** (9 connections) — `ragnarok/agent/mesh_swarm.py`
- **.dispatch_to_peer()** (8 connections) — `ragnarok/agent/mesh_swarm.py`
- **.best_peer_for()** (6 connections) — `ragnarok/agent/mesh_swarm.py`
- **.route_or_local()** (6 connections) — `ragnarok/agent/mesh_swarm.py`
- **.status()** (6 connections) — `ragnarok/agent/mesh_swarm.py`
- **.from_passphrase()** (5 connections) — `ragnarok/agent/mesh_swarm.py`
- **socket** (5 connections)
- **.peers()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.start()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.is_private_address()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.to_json()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **MeshTaskResult** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.recv()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **._detect_capabilities()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **._handle_connection()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.__init__()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **._run_local_llm()** (4 connections) — `ragnarok/agent/mesh_swarm.py`
- **.ping()** (3 connections) — `ragnarok/agent/mesh_swarm.py`
- **._recvn()** (3 connections) — `ragnarok/agent/mesh_swarm.py`
- *... and 40 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (18 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (1 shared connections)

## Source Files

- `ragnarok/agent/mesh_swarm.py`
- `tests/test_e2e_3runs.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 109 (87%)
- INFERRED: 17 (13%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*