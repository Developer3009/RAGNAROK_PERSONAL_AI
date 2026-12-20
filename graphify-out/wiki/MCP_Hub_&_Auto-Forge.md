# MCP Hub & Auto-Forge

> 16 nodes · cohesion 0.16

## Key Concepts

- **MCPHub** (19 connections) — `ragnarok/skills/mcp_hub.py`
- **.inject_into_registry()** (7 connections) — `ragnarok/skills/mcp_hub.py`
- **test_e2e_flow_mcp_and_forge()** (7 connections) — `tests/test_e2e_3runs.py`
- **get_mcp_hub()** (3 connections) — `ragnarok/skills/mcp_hub.py`
- **.list_all_tools()** (3 connections) — `ragnarok/skills/mcp_hub.py`
- **.list_servers()** (3 connections) — `ragnarok/skills/mcp_hub.py`
- **MCPTool** (3 connections) — `ragnarok/skills/mcp_hub.py`
- **.test_call_tool_unknown_server()** (3 connections) — `tests/test_innovations.py`
- **.test_list_servers_empty()** (3 connections) — `tests/test_innovations.py`
- **.call_tool()** (2 connections) — `ragnarok/skills/mcp_hub.py`
- **.__init__()** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **_run()** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **.shutdown()** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Manages multiple MCP server connections. Provides unified tool discovery and…** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Inject discovered MCP tools as Ragnarok skills into the skill registry. Returns…** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Run flow: MCP tool schema injection check + Auto-Forge safety filter against…** (1 connections) — `tests/test_e2e_3runs.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (8 shared connections)
- [Mcp Hub Module (89)](Mcp_Hub_Module_89.md) (6 shared connections)
- [MCP Stdio Server Client](MCP_Stdio_Server_Client.md) (2 shared connections)
- [Tool Schema & Skill Registry](Tool_Schema_&_Skill_Registry.md) (2 shared connections)
- [Registry Module (181)](Registry_Module_181.md) (2 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (1 shared connections)

## Source Files

- `ragnarok/skills/mcp_hub.py`
- `tests/test_e2e_3runs.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 31 (78%)
- INFERRED: 9 (22%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*