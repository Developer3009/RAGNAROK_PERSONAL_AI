# MCP Stdio Server Client

> 14 nodes · cohesion 0.22

## Key Concepts

- **MCPStdioClient** (11 connections) — `ragnarok/skills/mcp_hub.py`
- **.add_server()** (6 connections) — `ragnarok/skills/mcp_hub.py`
- **._send_request()** (5 connections) — `ragnarok/skills/mcp_hub.py`
- **.start()** (5 connections) — `ragnarok/skills/mcp_hub.py`
- **.list_tools()** (4 connections) — `ragnarok/skills/mcp_hub.py`
- **MCPServer** (2 connections) — `ragnarok/skills/mcp_hub.py`
- **.call_tool()** (2 connections) — `ragnarok/skills/mcp_hub.py`
- **._next_id()** (2 connections) — `ragnarok/skills/mcp_hub.py`
- **._send_notification()** (2 connections) — `ragnarok/skills/mcp_hub.py`
- **.__init__()** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **.stop()** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Minimal MCP client communicating with a server over stdio (JSON-RPC 2.0).…** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Start the MCP server subprocess.** (1 connections) — `ragnarok/skills/mcp_hub.py`
- **Register and connect to a new MCP server.** (1 connections) — `ragnarok/skills/mcp_hub.py`

## Relationships

- [MCP Hub & Auto-Forge](MCP_Hub_&_Auto-Forge.md) (2 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (2 shared connections)

## Source Files

- `ragnarok/skills/mcp_hub.py`

## Audit Trail

- EXTRACTED: 22 (92%)
- INFERRED: 2 (8%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*