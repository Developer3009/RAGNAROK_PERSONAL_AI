# RAGNAROK PERSONAL AI — Complete System Architecture, ER Diagram, Workflows & Minute Technical Reference

> **Repository:** `RAGNAROK_PERSONAL_AI`  
> **Branch:** `feat/openultron-upgrades` (HEAD `81d8c63`, with live uncommitted upgrades)  
> **Generated:** `2026-12-21`  
> **Design Identity:** Local-first, cross-platform (Linux / macOS / Windows), dark-glass `#0d0e13` + cyan `#00f0ff`  
> **Knowledge Graph Snapshot (`graphify-out/`):** `6,965` nodes · `14,520` edges · `251` communities · `89%` extracted / `11%` inferred  
> **Companion PDF:** `RAGNAROK_COMPLETE_ARCHITECTURE.pdf` (includes 6 vector SVG diagrams rendered via headless Chromium)

---

## Table of Contents

1. [Executive Summary & Core Principles](#1-executive-summary--core-principles)
2. [Layered System Architecture Diagram](#2-layered-system-architecture-diagram)
3. [End-to-End Workflows & Sequence Diagrams](#3-end-to-end-workflows--sequence-diagrams)
   - 3.1 `AgentLoop.chat_stream()` Turn Lifecycle & Pre-Call Reasoning Harness
   - 3.2 Always-On `"June"` Wake-Word Daemon & Floating Overlay Pill
   - 3.3 8-Stage Security, RBAC, Taint, Approval & Audit Gate
   - 3.4 Hybrid Document & Codebase RAG (`RRF k=60`)
   - 3.5 Desktop App, Watchdog & Ollama KV Cache (`keep_alive = -1`) Lifecycle
4. [Complete Entity-Relationship (ER) Diagram](#4-complete-entity-relationship-er-diagram)
5. [Databases, Storage Engines & Live File Inventory](#5-databases-storage-engines--live-file-inventory)
6. [LLM Providers, Models, Smart Routing, Prompt Engineering & KV Cache](#6-llm-providers-models-smart-routing-prompt-engineering--kv-cache)
7. [AI Agent Subsystems (Minute Breakdown)](#7-ai-agent-subsystems-minute-breakdown)
8. [Complete Skill Catalog (All 26 Registered Skills)](#8-complete-skill-catalog-all-26-registered-skills)
9. [Complete FastAPI Surface (All 77 HTTP & WebSocket Routes)](#9-complete-fastapi-surface-all-77-http--websocket-routes)
10. [MCP Server (`2025-11-25`) & Client Hub](#10-mcp-server-2025-11-25--client-hub)
11. [Security & Defense-in-Depth Architecture (All 18 Modules)](#11-security--defense-in-depth-architecture-all-18-modules)
12. [Voice, Wake-Word, Vision & Browser Automation Services](#12-voice-wake-word-vision--browser-automation-services)
13. [Desktop App, Tray, Overlay & Packaging Stack](#13-desktop-app-tray-overlay--packaging-stack)
14. [Background Triggers, Automations, Shadow Worker & Ambient Context](#14-background-triggers-automations-shadow-worker--ambient-context)
15. [Complete Configuration (`config.toml`) & Environment Variable Reference](#15-complete-configuration-configtoml--environment-variable-reference)
16. [Dependencies, Deployment, Testing & Evaluation Suite](#16-dependencies-deployment-testing--evaluation-suite)

---

## 1. Executive Summary & Core Principles

**Ragnarok** is a privacy-first, local-first autonomous personal AI assistant capable of multi-step tool calling, voice interaction (`"June"` wake word + streaming duplex + Voice ID), computer vision & GUI grounding, persistent live browser automation, hybrid document/codebase RAG, long-term semantic/episodic memory, temporal knowledge graph reasoning, multi-agent orchestration (Swarm, Council, P2P Valhalla Mesh), MCP server/client interoperability, background automations, and standalone desktop packaging.

| Attribute | Value |
|---|---|
| Runtime Language | Python `3.12+` (verified live on Python `3.14.4` in `.venv`) |
| Backend Framework | FastAPI (`>=0.115`) + Uvicorn (`>=0.30`), bound to `127.0.0.1:8000` |
| Desktop Runtime | `pywebview` (`PyQt6-WebEngine`, `gui="qt"`) → Chrome `--app=` fallback → default browser; Tauri v2 scaffold in `desktop-tauri/` |
| Floating Overlay | Frameless, translucent, always-on-top `PyQt6` pill (`ragnarok/desktop/overlay.py`) |
| Local LLM Engine | Ollama (`http://localhost:11434`), `keep_alive = -1` (KV cache pinned until exit) |
| Cloud/Hybrid Engine | OpenAI-compatible APIs (NVIDIA NIM, LM Studio, vLLM-Omni) with PII masking |
| Local Storage | 8 SQLite databases (WAL mode + FTS5 full-text indexes + BLOB NumPy vectors) |
| Cloud Storage (Optional) | Neon Postgres (`psycopg`), Pinecone (`httpx`), Redis (`redis` with local-file fallback) |
| Frontend | Single-page HTML/Tailwind/JS (`ragnarok/ui/static/index.html`, mirrored byte-identically to root `index.html`) + local `three.min.js` |
| Security Token | `TokenRotator` (30-min rotation, WebSocket push) + CSRF/Origin guard + per-IP rate limit + HMAC/Merkle audit |
| Live Latency Snapshot | `/api/security/token`: `3.09 ms` · `/api/settings`: `2.50 ms` · `/api/status`: `30.07 ms` · `/api/diagnostics/syscheck`: `100/100` |

---

## 2. Layered System Architecture Diagram

```mermaid
flowchart TB
    subgraph L1["1. PRESENTATION & DESKTOP LAYER"]
        UI["Web SPA<br/>index.html + Three.js + SSE"]
        PYW["Desktop App<br/>ragnarok/desktop/app.py<br/>pywebview Qt / Chrome --app="]
        OVL["Floating Pill Overlay<br/>PyQt6 Always-on-Top<br/>ragnarok/desktop/overlay.py"]
        TRY["System Tray & Hotkey<br/>pystray + pynput Ctrl+Alt+R"]
        TAU["Tauri v2 Scaffold<br/>desktop-tauri/"]
        CLI["Terminal CLI<br/>ragnarok/cli.py"]
        CHN["Messaging Channels<br/>Telegram / Discord / Webhook"]
    end

    subgraph L2["2. API, REALTIME & SECURITY GATEWAY (127.0.0.1:8000)"]
        API["FastAPI App (77 Routes)<br/>ragnarok/ui/app.py"]
        MW["SecurityHeadersMiddleware<br/>CSP + XFO + XCTO + Permissions-Policy"]
        CSRF["CSRF / Origin Guard<br/>require_local_origin"]
        TOK["TokenRotator (30 min)<br/>+ WS /ws/token"]
        RL["IPRateLimiter & InputValidator"]
        OAI["OpenAI-Compat Endpoint<br/>POST /v1/chat/completions"]
        MCPS["MCP Server (2025-11-25)<br/>ragnarok/mcp/server.py"]
    end

    subgraph L3["3. AI AGENT ORCHESTRATION LAYER"]
        LOOP["AgentLoop<br/>chat() / chat_stream()"]
        HARN["ReasoningHarness<br/>pre_llm / pre_tool / &lt;think&gt;"]
        PLAN["Planner & Task DAG"]
        SELF["Self-Correction<br/>DoomLoopDetector + ErrorDiagnoser"]
        SESS["SessionManager<br/>ragnarok_sessions.db"]
        SWM["SwarmOrchestrator<br/>Architect / Auditor / Executor"]
        CNC["AgentCouncil (DAG + Critic)"]
        MESH["ValhallaMeshNode<br/>P2P Zeroconf :47890"]
        WF["WorkflowEngine (DAG)"]
        PB["Playbook Replay Buffer"]
        PR["SystemPromptBuilder + TimeContext"]
    end

    subgraph L4["4. SKILL REGISTRY & TOOL EXECUTION (26 SKILLS)"]
        REG["SkillRegistry<br/>Schema Validation"]
        SAFE["8-Stage Tool Safety Gate<br/>OwnerLock → Rate → RBAC → Taint<br/>→ Approval → Sandbox → Audit"]
        TOOLS["Files / Code / Web / Browser /<br/>Vision / GUI / Voice / RAG /<br/>Agenda / Memory / MCP Hub /<br/>Stocks / News / Email / Media"]
    end

    subgraph L5["5. VOICE, WAKE-WORD & VISION PIPELINES"]
        WAKE["WakeWordDaemon ('June')<br/>RMS 0.004 + Pre-roll + Queue STT"]
        VID["Voice ID (FBank 80-dim)"]
        ECHO["EchoFilter & Barge-In"]
        STRM["Streaming Voice<br/>Silero/Energy VAD + Kokoro/Piper/Edge"]
        VIS["Screen Analyzer + mss +<br/>PilotAbortGuard (Double-Esc / 40px)"]
    end

    subgraph L6["6. LLM & MODEL ABSTRACTION (ragnarok/llm.py)"]
        RTR["ModelRouter + smart_routing"]
        OLL["Ollama (localhost:11434)<br/>keep_alive=-1 (KV pinned)"]
        NIM["OpenAI-Compat / NVIDIA NIM /<br/>vLLM-Omni (PII masked)"]
    end

    subgraph L7["7. DATA, MEMORY, RAG & OBSERVABILITY STORES"]
        DB_MEM["ragnarok_memory.db<br/>BLOB Vectors + FTS5"]
        DB_RAG["ragnarok_rag.db<br/>Chunks + RRF k=60"]
        DB_KG["ragnarok_kg.db<br/>Temporal Entities & Edges"]
        DB_SES["ragnarok_sessions.db"]
        DB_TRC["ragnarok_traces.db (FTS5)"]
        DB_AGD["ragnarok_agenda.db"]
        DB_AUT["ragnarok_automations.db"]
        DB_PB["playbooks.db"]
        CLOUD["Optional Cloud Stores<br/>Neon Postgres / Pinecone / Redis"]
    end

    subgraph L8["8. BACKGROUND SERVICES & EXTERNAL"]
        BG["AutomationManager / ShadowWorker /<br/>AmbientContext / EmailScheduler / Watchdog"]
        EXT["Chromium CDP / Playwright / OS Apps /<br/>IMAP+SMTP / Tavily / Alpha Vantage"]
    end

    UI & PYW & OVL & TRY & TAU & CHN --> API
    OVL -. pooled keep-alive + cached token .-> API
    WAKE -. pooled keep-alive + cached token .-> API
    CLI --> LOOP
    API --> MW --> CSRF --> TOK --> RL
    API --> LOOP & SWM & SESS & OAI
    LOOP --> HARN & PLAN & SELF & PR & REG
    LOOP --> RTR --> OLL & NIM
    REG --> SAFE --> TOOLS
    TOOLS --> EXT & MCPS & DB_RAG & DB_MEM & DB_AGD & DB_AUT & DB_PB
    WAKE --> OVL
    WAKE --> VID & ECHO & STRM
    VIS --> TOOLS
    LOOP --> DB_TRC & DB_SES & DB_MEM & DB_KG
    BG --> LOOP & DB_AUT
    DB_MEM -. sync option .-> CLOUD
```

---

## 3. End-to-End Workflows & Sequence Diagrams

### 3.1 `AgentLoop.chat_stream()` Turn Lifecycle & Pre-Call Reasoning Harness

```mermaid
sequenceDiagram
    actor User
    participant UI as Web SPA / Overlay
    participant API as FastAPI /api/chat/stream
    participant Loop as AgentLoop
    participant RH as ReasoningHarness
    participant Gate as Security Gate
    participant LLM as llm.py (Ollama / NIM)
    participant Tool as Skill / Browser / MCP
    participant DB as SQLite (History/Traces)

    User->>UI: Prompt (typed or voice)
    UI->>API: POST /api/chat/stream (X-Ragnarok-Token)
    API->>Loop: chat_stream(user_input, model)
    Loop->>DB: history.add_user(user_input)
    alt enable_reasoning_harness == True
        Loop->>RH: deliberate(user_input, available_tools)
        RH-->>Loop: PreCallThought(intent, effort, risk, strategy)
        Loop-->>UI: SSE event: thinking (phase=pre_llm)
    end
    Loop-->>UI: SSE event: status (phase=thinking, effort, intent)

    alt Fast Path 1: Shared Screen Context
        Loop->>Gate: capture_screen / web_agent
    else Fast Path 2: Interactive Live Browser URL
        Loop->>Gate: web_agent.run_live()
    else Fast Path 3: Direct Voice / App Command
        Loop->>Gate: open_browser.run(voice_cmd)
    else Standard Agentic ReAct Loop (max_steps=10)
        Loop->>Loop: Planner.should_plan() + SystemPromptBuilder.build()
        loop steps < max_steps
            Loop->>Loop: history.compress_context()
            Loop->>LLM: chat_with_tools(messages, tools, system, keep_alive=-1)
            LLM-->>Loop: ChatToolResult(tool_calls | final_content)
            alt has tool_calls
                Loop->>Loop: Per-turn dedup (skip duplicate open_browser if open_browser/web_agent already ran)
                Loop->>RH: deliberate_tool(name, args, risk)
                Loop-->>UI: SSE event: thinking (phase=pre_tool)
                Loop-->>UI: SSE event: tool_call (masked args)
                Loop->>Gate: owner_lock -> schema -> rate -> RBAC -> taint -> approval -> execute -> audit
                Gate->>Tool: execute(args)
                Tool-->>Gate: result (SecretMasker + untrusted fence)
                Loop->>DB: history.add_tool_result()
                Loop-->>UI: SSE event: tool_result
            else final_content
                Loop->>RH: extract_think_blocks(raw_answer)
                RH-->>Loop: (clean_answer, think_blocks[])
                Loop-->>UI: SSE event: thinking (phase=model_think)
                Note over Loop: URL fallback skipped if open_browser or web_agent already ran this turn
                Loop->>DB: history.add_assistant(clean_answer)
                Loop-->>UI: SSE event: token (24-char chunks)
                Loop-->>UI: SSE event: done (AgentResult)
            end
        end
    end
    API->>DB: TraceStore.record(...) (SQLite WAL + FTS5)
```

### 3.2 Always-On `"June"` Wake-Word Daemon & Floating Overlay Pill

```mermaid
flowchart LR
    MIC["Microphone (16 kHz mono)<br/>sounddevice / pw-record / arecord"]
    RING["Pre-Roll Ring Buffer<br/>0.5s (5 chunks x 100ms)"]
    RMS["RMS Energy Gate<br/>threshold = 0.004<br/>(near-0% CPU when quiet)"]
    Q["Non-blocking queue.Queue<br/>(maxsize=4, off audio thread)"]
    STT["Worker Thread<br/>faster-whisper (tiny, cached)<br/>RMS floor=0.0010, VAD=0.25"]
    MATCH["match_wake_phrase()<br/>Prefix: june|jun|joon|juhn|jewn|joom|jyun|dune<br/>Mid-sentence: excludes 'dune'"]
    CD["Cooldown Guard<br/>2.0s suppression"]
    OVL["PyQt6 Floating Pill Overlay<br/>Always-on-top, bottom-center<br/>Auto-listen or submit trailing cmd"]
    HTTP["Pooled httpx.Client<br/>Cached X-Ragnarok-Token<br/>(refresh on HTTP 401)"]
    CHAT["POST /api/chat"]

    MIC --> RING --> RMS
    RMS -- "silence" --> DROP["Discard (idle)"]
    RMS -- "voiced + 0.6s pause" --> Q --> STT --> MATCH
    MATCH -- "no" --> DROP
    MATCH -- "yes" --> CD
    CD -- "on_wake callback" --> OVL --> HTTP --> CHAT
    CD -- "standalone w/ trailing" --> HTTP
```

### 3.3 8-Stage Security, RBAC, Taint, Approval & Audit Gate

```mermaid
flowchart LR
    REQ["Tool Call Request<br/>(tool_name, args)"] --> S0["0. OwnerLock<br/>owner_lock.allowed()"]
    S0 --> S1["1. Schema Validator<br/>SkillRegistry.validate_call()"]
    S1 --> S2["2. Tool RateLimiter<br/>sliding window per tool"]
    S2 --> S3["3. RBAC Permissions<br/>admin / operator / guest"]
    S3 --> S4["4. Taint Tracker<br/>check_sink() dataflow"]
    S4 --> S5["5. ApprovalManager<br/>auto_approve / UI prompt"]
    S5 --> S6["6. Execution Sandbox<br/>PathSandbox / SSRF / AST"]
    S6 --> S7["7. SecretMasker + Audit<br/>HMAC-SHA256 + Merkle Chain"]
    S0 & S1 & S2 & S3 & S4 & S5 -- "deny" --> BLK["Blocked + Audit Log"]
```

### 3.4 Hybrid Document & Codebase RAG (`RRF k=60`)

```mermaid
flowchart LR
    SRC["PDF / DOCX (<=64 MiB zip) /<br/>CSV / MD / Source Code"] --> CHK["Chunker<br/>900 chars, 150 overlap<br/>MD heading breadcrumbs"]
    CHK --> EMB["Vector Embedding<br/>(float32 BLOB, NumPy cosine)"]
    CHK --> FTS["SQLite FTS5 Index<br/>porter unicode61 tokenizer"]
    QRY["User Query"] --> VEC_S["Vector Search<br/>(vectorized NumPy cosine)"]
    QRY --> BM25["BM25 Keyword Search<br/>(rag_chunks_fts)"]
    VEC_S & BM25 --> RRF["Reciprocal Rank Fusion<br/>k=60, alpha=0.65"]
    RRF --> OUT["Top-K Cited Chunks<br/>(file_name + locator)"]
```

### 3.5 Desktop App, Watchdog & Ollama KV Cache (`keep_alive = -1`) Lifecycle

```mermaid
stateDiagram-v2
    [*] --> LockAcquire: Launch ragnarok.desktop.app
    LockAcquire --> FocusExisting: Live PID holds ~/.ragnarok/desktop.lock
    LockAcquire --> ProbeBackend: Atomic O_CREAT|O_EXCL lock acquired
    ProbeBackend --> ReuseBackend: /api/security/token returns 200
    ProbeBackend --> SpawnBackend: Start ragnarok.ui.server --no-browser
    SpawnBackend --> WatchdogActive: Max 5 restarts / 300s
    ReuseBackend --> StartWake
    WatchdogActive --> StartWake: Launch WakeWordDaemon (unless --no-wake)
    StartWake --> OpenWindow: pywebview Qt -> Chrome --app= -> browser
    OpenWindow --> Active: Ollama calls send keep_alive=-1 (KV cache pinned)
    Active --> Shutdown: Window closed / SIGTERM
    Shutdown --> IdempotentUnload: _shutdown_unload_ollama_once() -> keep_alive=0
    IdempotentUnload --> ReleaseLock: Stop wake/overlay/backend, remove desktop.lock
    ReleaseLock --> [*]
```

---

## 4. Complete Entity-Relationship (ER) Diagram

> **Note:** Local storage uses 8 separate SQLite WAL databases under `db/` (foreign keys are enforced within each database; logical cross-DB references are shown as dashed edges).

```mermaid
erDiagram
    %% ragnarok_sessions.db
    SESSIONS {
        TEXT id PK
        TEXT title
        TEXT workspace_path
        TEXT model_override
        REAL created_at
        REAL updated_at
    }
    SESSION_MESSAGES {
        TEXT id PK
        TEXT session_id FK
        TEXT role
        TEXT content
        TEXT tool_calls "JSON"
        TEXT artifacts "JSON"
        REAL created_at
    }
    SESSIONS ||--o{ SESSION_MESSAGES : "ON DELETE CASCADE"

    %% ragnarok_memory.db
    MEMORIES {
        TEXT id PK
        TEXT kind "episodic|semantic"
        TEXT text
        BLOB embedding "float32"
        REAL created_at
        REAL last_used_at
        INTEGER use_count
        REAL importance
        INTEGER pinned
        TEXT source
        TEXT superseded_by
    }
    MEMORIES_FTS {
        TEXT memory_id UNINDEXED
        TEXT text "porter unicode61"
    }
    MEMORIES ||--|| MEMORIES_FTS : "indexed by"

    %% ragnarok_rag.db
    RAG_DOCUMENTS {
        TEXT id PK
        TEXT path UK
        TEXT file_name
        TEXT file_type
        TEXT sha256
        INTEGER chunk_count
        REAL indexed_at
    }
    RAG_CHUNKS {
        TEXT id PK
        TEXT doc_id FK
        INTEGER chunk_index
        TEXT locator "MD breadcrumb"
        TEXT text
        BLOB embedding
        TEXT embedding_model_version
        REAL created_at
    }
    RAG_CHUNKS_FTS {
        TEXT chunk_id UNINDEXED
        TEXT doc_id UNINDEXED
        TEXT text "porter unicode61"
    }
    RAG_DOCUMENTS ||--o{ RAG_CHUNKS : "ON DELETE CASCADE"
    RAG_CHUNKS ||--|| RAG_CHUNKS_FTS : "indexed by"

    %% ragnarok_kg.db
    KG_ENTITIES {
        TEXT id PK
        TEXT name
        TEXT entity_type
        TEXT aliases "JSON"
        REAL created_at
        REAL updated_at
    }
    KG_EDGES {
        TEXT id PK
        TEXT src_id FK
        TEXT rel
        TEXT dst_id FK
        REAL confidence
        REAL valid_from
        REAL valid_until "NULL=valid"
        TEXT source_text
        REAL created_at
    }
    KG_ENTITIES ||--o{ KG_EDGES : "src_id / dst_id"

    %% playbooks.db
    PLAYBOOKS {
        TEXT id PK
        TEXT name
        TEXT description
        TEXT template_steps "JSON"
        TEXT param_slots "JSON"
        REAL created_at
        INTEGER use_count
        BLOB embedding
    }
    TRAJECTORY_STEPS {
        INTEGER id PK "AUTOINCREMENT"
        TEXT playbook_id FK
        INTEGER step_order
        TEXT tool_name
        TEXT args_json
        TEXT result
        REAL timestamp
    }
    PLAYBOOKS ||--o{ TRAJECTORY_STEPS : "records steps"

    %% ragnarok_agenda.db
    CALENDAR_EVENTS {
        TEXT id PK
        TEXT title
        TEXT description
        TEXT start_time
        TEXT end_time
        TEXT location
        TEXT color
        TEXT source
        REAL created_at
        REAL updated_at
    }
    TODO_TASKS {
        TEXT id PK
        TEXT title
        TEXT due_date
        TEXT priority
        TEXT status
        TEXT scheduled_time
        TEXT description
        REAL completed_at
        TEXT tags "JSON"
        TEXT source
        REAL created_at
        REAL updated_at
    }

    %% ragnarok_automations.db
    AUTOMATION_RULES {
        TEXT id PK
        TEXT name
        TEXT description
        TEXT trigger_type "daily|interval|file_watch|manual"
        TEXT schedule_spec
        TEXT prompt_template
        TEXT output_target "log|memory|file|agenda|telegram"
        TEXT output_path
        INTEGER local_only
        INTEGER enabled
        REAL created_at
    }
    AUTOMATION_RUNS {
        TEXT id PK
        TEXT rule_id FK
        TEXT status "success|error|skipped"
        TEXT trigger_ctx
        TEXT output
        REAL latency_ms
        REAL cost_usd
        REAL started_at
    }
    AUTOMATION_RULES ||--o{ AUTOMATION_RUNS : "ON DELETE CASCADE"

    %% ragnarok_traces.db
    TRACES {
        TEXT id PK
        REAL timestamp
        TEXT query
        TEXT answer
        TEXT model
        TEXT route
        INTEGER steps
        TEXT tools_json
        REAL latency_ms
        REAL ttft_ms
        INTEGER prompt_tokens
        INTEGER prompt_tokens_evaluated
        INTEGER completion_tokens
        INTEGER stopped_early
        INTEGER ok
    }
    TRACES_FTS {
        TEXT id UNINDEXED
        TEXT query
        TEXT answer
        TEXT tools_json
    }
    TRACES ||--|| TRACES_FTS : "content='traces'"

    %% Ambient Context
    AMBIENT_EPISODES {
        INTEGER id PK "AUTOINCREMENT"
        REAL timestamp
        TEXT app_name
        TEXT window_title
        TEXT ocr_summary
        BLOB embedding
    }
```

---

## 5. Databases, Storage Engines & Live File Inventory

| Database File (`db/`) | Main Size (Dec 21) | WAL Size | Owner Module | Tables / Virtual Tables | Notes |
|---|---|---|---|---|---|
| `ragnarok_memory.db` | `245,760 B` | `2,006,472 B` | `ragnarok/memory/db.py`, `recall.py` | `memories`, `memories_fts` | Hybrid vector + FTS5 recall, recency boost `0.15`, forget threshold `0.25`, dedup `0.90` |
| `ragnarok_sessions.db` | `172,032 B` | `412,032 B` | `ragnarok/agent/sessions.py` | `sessions`, `session_messages` | Persistent multi-thread conversations with tool calls & artifact links |
| `ragnarok_traces.db` | `98,304 B` | `2,422,592 B` | `ragnarok/traces/store.py` | `traces`, `traces_fts` | WAL + FTS5 observability, token/savings tracking, capped `max_rows>=2000` |
| `ragnarok_rag.db` | `49,152 B` | `0 B` | `ragnarok/memory/rag.py` | `rag_documents`, `rag_chunks`, `rag_chunks_fts` | SHA-256 dedup, Markdown breadcrumb locators, RRF `k=60`, `alpha=0.65` |
| `ragnarok_kg.db` | `45,056 B` | — | `ragnarok/memory/knowledge_graph.py` | `kg_entities`, `kg_edges` | Temporal KG (`valid_from` / `valid_until`), max traversal `3` hops |
| `ragnarok_automations.db` | `24,576 B` | `0 B` | `ragnarok/triggers/automations.py` | `automation_rules`, `automation_runs` | Scheduled daily/interval/file_watch/manual local workflows |
| `playbooks.db` | `20,480 B` | — | `ragnarok/memory/playbook.py` | `playbooks`, `trajectory_steps` | Experience replay buffer, auto-records trajectories `>=3` steps |
| `ragnarok_agenda.db` | `20,480 B` | — | `ragnarok/memory/agenda.py` | `calendar_events`, `todo_tasks` | Calendar events & to-do tasks with tags & email auto-extraction |

### Optional Cloud & Encrypted Storage Backends (`ragnarok/storage/cloud_stores.py`, `ragnarok/memory/encrypted_db.py`)
- **NeonStore (PostgreSQL via `psycopg`):** 7 tables — `ragnarok_kv`, `ragnarok_memories`, `calendar_events`, `todo_tasks`, `reminders`, `timers`, `command_history`.
- **PineconeStore:** REST vector index wrapper via `httpx`.
- **RedisCache:** Redis key-value cache with automatic zero-cost local JSON file persistence fallback.
- **EncryptedMemoryDB:** Fernet-encrypted memory store wrapper (`ragnarok/memory/encrypted_db.py`).

---

## 6. LLM Providers, Models, Smart Routing, Prompt Engineering & KV Cache

### 6.1 Local Ollama Models (`config.toml` vs Installed Locally)
| Tier / Role | `config.toml` Setting | Installed in Local Ollama | Notes |
|---|---|---|---|
| `chat_small` | `qwen2.5:1.5b` | `qwen2.5:1.5b` ✅ | Fast routing & short non-question turns |
| `chat_main` | `qwen3.5:2b` | `qwen3.5:2b` ✅ | Primary reasoning & `<think>...</think>` model |
| `chat_code` | `qwen3.5:2b` | `qwen3.5:2b` ✅ | Coding/debug/refactor tasks |
| `chat_vision` | `moondream:latest` | `moondream:latest` ✅ | Screenshot & GUI grounding |
| `embed` | `nomic-embed-text` | Not pulled locally ⚠️ | Automatic fallback to FTS5 BM25 when unavailable |

### 6.2 Cloud / OpenAI-Compatible Models (`ragnarok/llm.py`)
- **Endpoints:** `NVIDIA_NIM_BASE_URL = https://integrate.api.nvidia.com/v1`, `VLLM_OMNI_DEFAULT_URL = http://localhost:8080/v1`, or custom `openai_base_url` (SSRF-checked in `/api/settings/provider`).
- **Task Routing Map (`NVIDIA_TASK_MODELS`):**
  - `vision`: `nvidia/nemotron-3.5-super-vl-120b-a12b`
  - `vision_fast`: `google/gemma-3-12b-it`
  - `reasoning`: `nvidia/nemotron-3-ultra-550b-a55b`
  - `code`: `qwen/qwen4-35b-a3b`
  - `summarize`: `nvidia/nemotron-3.5-lightning-30b-a3b`
  - `translate`: `nvidia/riva-translate-4b-instruct-v2`
  - `fast`: `nvidia/nemotron-3.5-bolt-e4b`
  - `embed`: `nvidia/nemotron-3.5-embed-1b`
- **Curated Omni Audio Models (`CURATED_OMNI_AUDIO_MODELS`):** `fishaudio/realtime1-mini-thinker`, `higurashi-ai/Haru-4B`.
- **Curated NVIDIA Models (`13`):** `nemotron-3.5-lightning-30b-a3b`, `nemotron-3.5-bolt-e4b`, `qwen4-35b-a3b`, `minimax-m3.1-flash`, `nemotron-3.5-super-vl-120b-a12b`, `nemotron-3-ultra-550b-a55b`, `kimi-k3.1-pro`, `glm-5.3-flash`, `gemma-3-12b-it`, `gemma-3-4b-it`, `cosmos-reason2-8b`, `riva-translate-4b-instruct-v2`, `starcoder2-15b`.
- **Privacy Guard:** `_sanitize_messages_for_remote()` masks secrets/PII via `SecretMasker` before any non-local HTTP request (`mask_pii_for_cloud = true`).

### 6.3 KV Cache Pinning (`keep_alive = -1`)
- Configured under `[ollama].keep_alive = -1` (override: `RAGNAROK_OLLAMA_KEEP_ALIVE`).
- Every `/api/chat` and `/api/generate` payload (`chat`, `chat_with_tools`, `stream_chat`, `route_intent_local`) sends `"keep_alive": ollama_keep_alive_value()`.
- `_LOADED_OLLAMA_MODELS` tracks active local models; on shutdown, `_shutdown_unload_ollama_once()` (idempotent guard across FastAPI `lifespan` + `atexit`) sends `keep_alive: 0` with a `3.0 s` timeout to free VRAM/RAM cleanly.

### 6.4 Prompt Engineering & Reasoning Harness
- **`ragnarok/prompt/builder.py` (`SystemPromptBuilder`):** Separates cacheable `frozen_prefix()` (persona + `<available_skills>`) from dynamic suffix (memory, plan, time context, reasoning checklist).
- **`ragnarok/prompt/time_context.py`:** Injects live local timezone & formatted timestamp.
- **`ragnarok/agent/reasoning_harness.py` (`ReasoningHarness`):**
  - Sub-millisecond heuristic intent/effort/risk classification (`use_local_router=False` default to avoid VRAM thrash & blocking HTTP calls).
  - Emits SSE `thinking` events for `pre_llm`, `pre_tool`, and `model_think`.
  - `extract_think_blocks()` strips `<think>...</think>` blocks from final answer and TTS while showing them in a collapsible UI card.
  - Toggleable live via `POST /api/settings` (`reasoning_harness`) and `/thinking on|off` (persisted via `RAGNAROK_REASONING_HARNESS`).
- **`ragnarok/agent/history.py` (`MessageHistory`):** Progressive context compression (`history_turns = 20`) + head-tail truncation.

---

## 7. AI Agent Subsystems (Minute Breakdown)

| Module | Primary Classes | Responsibility |
|---|---|---|
| `ragnarok/agent/loop.py` | `AgentLoop`, `AgentResult` | Core ReAct SSE loop, fast paths (screen, `web_agent`, `open_browser`), per-turn duplicate browser open guard, URL fallback skip when browser tool already ran, `max_steps=10` |
| `ragnarok/agent/reasoning_harness.py` | `ReasoningHarness`, `PreCallThought` | Pre-call thinking/effort/risk analysis & `<think>...</think>` extraction |
| `ragnarok/agent/planning.py` | `Planner`, `Plan`, `PlanStep` | Decomposes complex goals into ordered steps |
| `ragnarok/agent/self_correction.py` | `DoomLoopDetector`, `ErrorDiagnoser`, `CorrectionAdvice` | Detects repeated failing tool loops & injects recovery guidance |
| `ragnarok/agent/sessions.py` | `SessionManager` | Multi-thread SQLite session persistence & per-session agent instances |
| `ragnarok/agent/history.py` | `MessageHistory`, `Message` | Turn windowing, structured `tool_calls` preservation, context compression |
| `ragnarok/agent/swarm.py` | `SwarmOrchestrator`, `ArchitectAgent`, `SecurityAuditorAgent`, `ExecutorAgent` | Multi-agent code/task pipeline with built-in security review |
| `ragnarok/agent/council.py` | `AgentCouncil`, `TaskDAG`, `TaskNode`, `CritiqueReport`, `AgentRole` | Hierarchical DAG planner + critic + parallel worker execution (`max_dag_depth=5`) |
| `ragnarok/agent/mesh_swarm.py` | `ValhallaMeshNode`, `MeshDiscovery`, `MeshTransport`, `MeshPeer` | P2P encrypted LAN cluster via Zeroconf mDNS on TCP port `47890` |
| `ragnarok/agent/email_scheduler.py` | `EmailScheduler` | Periodic mailbox polling + automatic calendar/todo extraction |
| `ragnarok/workflow/engine.py` | `WorkflowEngine`, `WorkflowGraph`, `WorkflowNode`, `CycleError` | General topological DAG workflow execution with cycle detection |

---

## 8. Complete Skill Catalog (All 26 Registered Skills)

| # | Skill Name | Risk Level | Required Permissions | Summary |
|---|---|---|---|---|
| 1 | `add_note` | `low` | `[]` | Saves short note to knowledge store |
| 2 | `agenda_manager` | `low` | `[]` | CRUD calendar events & to-do tasks |
| 3 | `automation_manager` | `medium` | `[]` | Manage daily/interval/file_watch/manual local LLM automations |
| 4 | `capture_screen` | `medium` | `[]` | Screenshot + local vision model description |
| 5 | `code_interpreter` | `high` | `['code_execute']` | Sandboxed Python/Bash execution (AST allowlist, closure-safe open, optional Docker) |
| 6 | `council_plan` | `medium` | `['llm']` | Hierarchical multi-agent DAG council with critic |
| 7 | `email_client` | `high` | `['network', 'email']` | IMAP/SMTP fetch, auto-extract agenda, send mail |
| 8 | `fetch_web` | `medium` | `[]` | HTTP GET fetch with SSRF guard |
| 9 | `get_time` | `low` | `[]` | Current local date & time |
| 10 | `gui_action` | `high` | `['screen_read', 'mouse_control', 'keyboard_control']` | VLM-grounded click/type/scroll with password block & `PilotAbortGuard` |
| 11 | `list_dir` | `low` | `[]` | List allowed directory contents (`PathSandbox`) |
| 12 | `mcp_hub` | `high` | `['skill_forge', 'mcp_connect']` | Connect external MCP servers & auto-forge Python skills |
| 13 | `open_browser` | `low` | `[]` | Launch URLs/searches & allowlisted desktop apps (`shell=False`, no PATH fallback) |
| 14 | `playbook` | `low` | `['memory']` | Record/replay parameterized multi-step workflow recipes |
| 15 | `rag_search` | `low` | `[]` | Hybrid FTS5 + vector document/codebase search (`RRF k=60`) |
| 16 | `read_file` | `low` | `[]` | Sandboxed text file reader |
| 17 | `remember` | `low` | `[]` | Store personal facts/preferences in long-term memory |
| 18 | `search_files` | `low` | `[]` | Pattern/content search inside allowed folders |
| 19 | `stock_market` | `low` | `[]` | Quotes & history (Alpha Vantage / Yahoo Finance) |
| 20 | `streaming_voice` | `medium` | `[]` | Silero/energy VAD (`0.28`/`0.004`), Whisper STT, streaming Kokoro/Piper/Edge TTS |
| 21 | `tavily_news` | `low` | `[]` | Live news headlines via Tavily Search API |
| 22 | `video_summarizer` | `low` | `['audio', 'filesystem']` | Record/transcribe audio/video via Whisper + summarize |
| 23 | `voice_listen` | `medium` | `[]` | Mic capture (`sounddevice`/PipeWire/ALSA), Whisper (`RMS>=0.0010`, `VAD=0.25`) |
| 24 | `voice_speak` | `low` | `[]` | TTS cascade (Kokoro → Edge TTS → Piper → OS speech), Hinglish/Hindi auto-detect |
| 25 | `web_agent` | `high` | `['network', 'browser']` | Persistent visible Playwright/CDP autonomous browser agent |
| 26 | `write_file` | `high` | `[]` | Write/overwrite file inside allowed folders (`PathSandbox`) |

---

## 9. Complete FastAPI Surface (All 77 HTTP & WebSocket Routes)

All endpoints live in `ragnarok/ui/app.py`. OpenAPI/Swagger (`/openapi.json`, `/docs`, `/redoc`) are disabled (`None`) for attack-surface reduction.

| Method | Path | Handler | Auth | Purpose |
|---|---|---|---|---|
| `GET` | `/` | `index_page` | Local origin | Serves SPA injecting active UI token |
| `GET` | `/api/security/token` | `get_session_token` | `require_local_origin` | Returns active rotated session token |
| `POST` | `/api/security/rotate-token` | `rotate_token` | `verify_token` | Force immediate token rotation |
| `GET` | `/api/security/audit-verify` | `verify_audit_log` | `verify_token` | Verifies Merkle SHA-256 + HMAC audit chain |
| `GET` | `/api/security/phone/status` | `phone_link_status` | `verify_token` | Paired phone-link status |
| `POST` | `/api/security/phone/pair` | `phone_link_pair` | `verify_token` | Pair remote phone device |
| `POST` | `/api/security/phone/unpair` | `phone_link_unpair` | `verify_token` | Unpair remote phone device |
| `WEBSOCKET` | `/ws/token` | `token_websocket` | Manual | Pushes rotated tokens to open tabs |
| `GET` | `/api/status` | `get_system_status` | `verify_token` | Non-blocking CPU/RAM, models, `auto_approve`, `reasoning_harness`, `ollama_keep_alive` |
| `POST` | `/api/chat` | `chat_with_agent` | `verify_token` | Synchronous agent turn with explainable steps |
| `POST` | `/api/chat/stream` | `chat_with_agent_stream` | `verify_token` | SSE real-time stream (`thinking`, `status`, `plan`, `tool_call`, `tool_result`, `token`, `done`) |
| `POST` | `/api/swarm/chat` | `swarm_chat` | `verify_token` | Multi-agent Swarm pipeline |
| `GET` | `/api/chat/history` | `get_chat_history` | `verify_token` | Recent in-memory chat history |
| `DELETE` | `/api/chat/history` | `clear_chat_history` | `verify_token` | Clear chat history |
| `POST` | `/v1/chat/completions` | `openai_compat_chat` | `verify_token` | OpenAI-compatible chat/SSE endpoint |
| `POST` | `/api/voice/listen` | `voice_listen_api` | `verify_token` | Record & transcribe mic audio |
| `POST` | `/api/voice/transcribe` | `voice_transcribe_api` | `verify_token` | Transcribe uploaded WebM/WAV/OGG |
| `POST` | `/api/voice/omni-chat` | `voice_omni_chat_api` | `verify_token` | Direct audio-to-text/audio vLLM-Omni turn |
| `POST` | `/api/voice/speak` | `voice_speak_api` | `verify_token` | Local/neural TTS playback |
| `GET` | `/api/voice-id/status` | `voice_id_status` | `verify_token` | Owner voiceprint status & enrollment lines |
| `POST` | `/api/voice-id/forget` | `voice_id_forget` | `verify_token` | Delete stored voiceprint |
| `GET` | `/api/memory` | `list_or_search_memories` | `verify_token` | List or hybrid search memories |
| `POST` | `/api/memory` | `add_memory` | `verify_token` | Insert memory |
| `PUT` | `/api/memory/{memory_id}` | `update_memory` | `verify_token` | Edit text/importance/pin |
| `PATCH`/`POST` | `/api/memory/{memory_id}/pin` | `pin_memory` | `verify_token` | Pin/unpin memory |
| `DELETE` | `/api/memory/{memory_id}` | `delete_memory` | `verify_token` | Delete memory (`confirm=True`) |
| `GET` | `/api/memory/export` | `export_memories_json` | `verify_token` | Export memories JSON |
| `GET` | `/api/calendar/events` | `list_calendar_events` | `verify_token` | List calendar events |
| `POST` | `/api/calendar/events` | `create_calendar_event` | `verify_token` | Create event |
| `PUT` | `/api/calendar/events/{event_id}` | `update_calendar_event` | `verify_token` | Update event |
| `DELETE` | `/api/calendar/events/{event_id}` | `delete_calendar_event` | `verify_token` | Delete event |
| `GET` | `/api/todos` | `list_todos` | `verify_token` | List to-do tasks |
| `POST` | `/api/todos` | `create_todo` | `verify_token` | Create task |
| `PUT` | `/api/todos/{task_id}` | `update_todo` | `verify_token` | Update task |
| `DELETE` | `/api/todos/{task_id}` | `delete_todo` | `verify_token` | Delete task |
| `POST` | `/api/todos/{task_id}/toggle` | `toggle_todo` | `verify_token` | Toggle pending/completed |
| `POST` | `/api/agenda/parse-email` | `parse_email_schedule` | `verify_token` | Extract events/tasks from raw email |
| `POST` | `/api/vision/analyze` | `analyze_screen` | `verify_token` | Analyze screen frame / desktop |
| `POST` | `/api/vision/stream-frame` | `stream_screen_frame` | `verify_token` | Upload live shared screen frame |
| `GET` | `/api/vision/screen-status` | `get_screen_status` | `verify_token` | Live screen-share status |
| `POST` | `/api/vision/screen-suggest` | `screen_suggest_api` | `verify_token` | Inspect screen & suggest actions |
| `POST` | `/api/vision/screen-act` | `screen_act_api` | `verify_token` | Execute live browser action from screen context |
| `POST` | `/api/media/summarize` | `media_summarize_api` | `verify_token` | Transcribe & summarize audio/video |
| `GET` | `/api/approvals` | `get_approvals` | `verify_token` | Pending approval queue & history |
| `POST` | `/api/approvals/{request_id}/respond` | `respond_approval` | `verify_token` | Approve/deny/edit pending tool call |
| `GET` | `/api/logs` | `get_execution_logs` | `verify_token` | Execution timeline & structured events |
| `GET` | `/api/settings` | `get_settings` | `verify_token` | Models (`keep_alive`), safety, roles, paths, skills |
| `POST` | `/api/settings` | `update_settings` | `verify_token` | Live toggle role, timeout, `auto_approve`, `reasoning_harness` |
| `POST` | `/api/settings/provider` | `update_llm_provider` | `verify_token` | Switch LLM provider (SSRF-validated URL) |
| `GET` | `/api/models/available` | `list_available_models` | `verify_token` | Live models from active provider |
| `GET` | `/api/sessions` | `list_sessions` | `verify_token` | List chat threads |
| `POST` | `/api/sessions` | `create_session` | `verify_token` | Create thread |
| `GET` | `/api/sessions/{session_id}` | `get_session_detail` | `verify_token` | Thread messages |
| `PUT` | `/api/sessions/{session_id}` | `update_session_detail` | `verify_token` | Rename/update thread |
| `DELETE` | `/api/sessions/{session_id}` | `delete_session_detail` | `verify_token` | Delete thread |
| `GET` | `/api/rag/documents` | `list_rag_documents` | `verify_token` | List indexed docs |
| `POST` | `/api/rag/ingest` | `ingest_rag_path` | `verify_token` | Index local path |
| `POST` | `/api/rag/upload` | `upload_rag_document` | `verify_token` | Upload doc (blocks sensitive files like `.env`) |
| `GET` | `/api/rag/search` | `search_rag_documents` | `verify_token` | Hybrid RRF search |
| `DELETE` | `/api/rag/documents/{doc_id}` | `delete_rag_document` | `verify_token` | Delete indexed doc |
| `GET` | `/api/artifacts/{run_id}/{filename}` | `get_generated_artifact` | `verify_token` | Fetch generated artifact |
| `GET` | `/api/onboarding/hardware` | `onboarding_hardware` | `verify_token` | Hardware telemetry & recommendations |
| `GET` | `/api/traces/analytics` | `get_traces_analytics` | `verify_token` | Latency, routes, tools, cost savings |
| `GET` | `/api/diagnostics/syscheck` | `run_syscheck` | `verify_token` | 0–100 health scorecard |
| `GET` | `/api/kg/graph` | `get_kg_snapshot` | `verify_token` | Temporal KG snapshot |
| `GET` | `/api/eval/summary` | `get_eval_summary` | `verify_token` | Evaluation benchmark summary |
| `GET` | `/api/channels/status` | `channels_status` | `verify_token` | Messaging bridge status |
| `POST` | `/api/channels/webhook/{channel}` | `channels_webhook` | Webhook secret | Incoming Telegram/Discord/webhook |
| `GET` | `/api/storage/status` | `storage_status` | `verify_token` | Neon/Pinecone/Redis connector status |
| `POST` | `/api/clipboard/ask` | `clipboard_ask` | `verify_token` | Quick hotkey/tray prompt |
| `GET` | `/api/automations` | `list_automations` | `verify_token` | List automation rules |
| `POST` | `/api/automations` | `create_automation` | `verify_token` | Create rule |
| `POST` | `/api/automations/from-text` | `create_automation_from_text` | `verify_token` | NL-to-automation rule |
| `POST` | `/api/automations/{rule_id}/run` | `run_automation_now` | `verify_token` | Execute rule immediately |
| `POST` | `/api/automations/{rule_id}/toggle` | `toggle_automation` | `verify_token` | Enable/disable rule |
| `DELETE` | `/api/automations/{rule_id}` | `delete_automation` | `verify_token` | Delete rule |

---

## 10. MCP Server (`2025-11-25`) & Client Hub

- **Server (`ragnarok/mcp/server.py`):** JSON-RPC 2.0 MCP server implementing protocol version **`2025-11-25`** over stdio/HTTP dispatch.
  - Default exposed allowlist (`9` safe tools): `get_time`, `rag_search`, `read_file`, `list_dir`, `search_files`, `agenda_manager`, `stock_market`, `tavily_news`, `remember`.
  - High-risk tools (e.g. `code_interpreter`, `write_file`, `gui_action`) are **excluded** by default.
  - Emits `readOnlyHint` / `destructiveHint` annotations and enforces `owner_lock`, RBAC, `RateLimiter`, and `SecretMasker` audit logging.
- **Client Hub (`ragnarok/skills/mcp_hub.py`):** Dynamically connects to external MCP servers (via `npx`/stdio) and optionally auto-forges new Python skills.

---

## 11. Security & Defense-in-Depth Architecture (All 18 Modules)

| Module (`ragnarok/safety/`) | Key Primitives | Protection Provided |
|---|---|---|
| `approval.py` | `ApprovalManager`, `ApprovalRequest`, `ApprovalDecision` | Human-in-the-loop gates; supports `auto_approve` switch with full audit trail |
| `audit.py` | `AuditLogger`, `AuditEvent`, `AuditRecord` | Structured event logging for every tool call, denial, approval, error |
| `audit_integrity.py` | `AuditSigner` | HMAC-SHA256 signed audit records (tamper detection) |
| `vault.py` | `HardwareBoundVault`, `WindowsDPAPI`, `MerkleAuditLog` | Hardware-bound key storage + Merkle-chained tamper-evident audit log |
| `permissions.py` | `PermissionManager`, `ToolPolicy`, `PermissionLevel` | RBAC (`admin`, `operator`, `guest`) with live `active_role` switching |
| `owner_lock.py` | `locked`, `enable`, `disable`, `verify`, `allowed` | Locks sensitive actions behind `X-Ragnarok-Owner` authorization |
| `phone_link.py` | `pair`, `unpair`, `verify`, `is_local` | Paired device remote verification |
| `token_rotation.py` | `TokenRotator`, `TokenSlot` | 30-min UI token rotation with grace slot & revocation |
| `csrf_guard.py` | `require_local_origin` | Blocks cross-origin CSRF calls to localhost mutating endpoints |
| `input_guard.py` | `InputValidator`, `IPRateLimiter` | Length/control-char validation & per-IP sliding-window throttling (`30 req/min`) |
| `rate_limiter.py` | `RateLimiter`, `RateRule` | Per-tool call rate limits |
| `prompt_injection.py` | `PromptInjectionDefender`, `UntrustedData` | Fences untrusted web/file/tool outputs against indirect prompt injection |
| `taint.py` | `TaintLabel`, `TaintSet`, `auto_detect_taint` | Tracks tainted data entering sinks (`check_sink`) |
| `secret_masker.py` | `SecretMasker`, `SecretScrubbingFilter` | Redacts API keys, tokens, credentials from logs, UI, and remote LLM payloads |
| `sandbox.py` | `PathSandbox`, `ResourceGuard`, `SubprocessSandbox`, `is_sensitive_file` | Blocks path traversal & sensitive files (`.env`, SSH keys, credentials) |
| `ssrf.py` | `check_ssrf`, `safe_stream_get`, `SSRFBlockedError` | Blocks loopback/link-local/RFC1918/metadata (`169.254.169.254`) targets |
| `encryption.py` | `SecretStore`, `EncryptionError` | AES-128 Fernet encryption at rest |
| `backup.py` | `BackupManager` | Safe local state backup helper |

### Client-Side & Desktop Security Hardening
- **HTTP CSP (`ragnarok/ui/app.py`):** `default-src 'self'`; `object-src 'none'`; `base-uri 'self'`; `form-action 'self'`; `frame-ancestors 'none'`; `X-Frame-Options: DENY`; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer`; `Permissions-Policy: geolocation=(), camera=(self), microphone=(self), payment=()`.
- **Tauri CSP (`desktop-tauri/tauri.conf.json`):** Explicit restrictive CSP (replaced `null`).
- **XSS Mitigation:** Full 5-char `escapeHtml()` (`& < > " '`), delegated `data-approval-id` / `data-approval-status` click handlers, `encodeURIComponent(reqId)`.
- **Pilot Safety (`ragnarok/desktop/pilot_guard.py`):** Single-run lock, double-`Esc` (`1.0 s`, ignores self-Esc), mouse-move abort (`>=40 px`), `300 s` idle auto-off, password/PIN/OTP refusal in `gui_action.py`.
- **Note on `auto_approve`:** Currently set to `true` (`require_approval = []`, `forge_require_approval = false`) per user preference. Flip `/autoapprove off` or set `auto_approve = false` in `config.toml` to re-enable interactive confirmation prompts.

---

## 12. Voice, Wake-Word, Vision & Browser Automation Services

- **Always-on Wake Daemon (`ragnarok/voice/wake_daemon.py`):** `16 kHz` mono `sounddevice` (fallback: `pw-record`/`arecord`), `0.5 s` pre-roll buffer, RMS gate `0.004`, non-blocking `queue.Queue(maxsize=4)` STT worker (`faster-whisper` tiny), `2.0 s` cooldown, pooled keep-alive HTTP client with token caching.
- **Speaker Verification (`ragnarok/voice/voice_id.py`):** 80-dim FBank acoustic embeddings; fails open when unenrolled.
- **Echo & Barge-In (`ragnarok/voice/echo.py`):** Ordered n-gram self-echo filter (`EchoFilter`) + barge-in detector (`is_valid_barge_in`).
- **STT (`ragnarok/skills/voice_listen.py`):** `faster-whisper` (`1.2.1`), pre-STT RMS floor `0.0010`, sensitive `vad_parameters={"threshold": 0.25, "min_speech_duration_ms": 120, "min_silence_duration_ms": 400}`.
- **Streaming Duplex (`ragnarok/skills/streaming_voice.py`):** `SileroVAD` threshold `0.28`, `_energy_vad` fallback `0.004`, Kokoro → Piper → Edge TTS streaming playback.
- **TTS (`ragnarok/skills/voice_speak.py`):** Auto-detects Hindi/Hinglish (`is_hindi_or_hinglish`).
- **Screen Vision (`ragnarok/vision/screen_analyzer.py`, `capture_screen.py`):** Fast `mss` capture + local VLM (`moondream:latest`) or cloud vision + SoM window cropping (`create_som_window_crop`).
- **GUI Grounding (`ragnarok/skills/gui_action.py`):** VLM element locating, risky-combo blocker (`Alt+F4`, `Ctrl+W`), credential-field refusal, `PilotAbortGuard` live checks.
- **Browser Automation (`ragnarok/skills/web_agent.py` + `open_browser.py`):** Persistent visible Playwright/CDP browser (`_LiveBrowserRunner`); strict Linux desktop launcher allowlist (`shell=False`, no `PATH` fallback); per-turn dedup preventing duplicate browser opens.

---

## 13. Desktop App, Tray, Overlay & Packaging Stack

| Component | Path | Status / Capabilities |
|---|---|---|
| Standalone Launcher | `ragnarok/desktop/app.py` | Atomic `O_CREAT\|O_EXCL` lockfile (`~/.ragnarok/desktop.lock`), backend auto-start & watchdog (`5` restarts / `300 s`), `pywebview` Qt (`gui="qt"`) → Chrome `--app=` fallback, wake daemon lifecycle, `--check`, `--install-launcher`, `--autostart`, `--overlay`, `--no-wake` |
| Floating Pill Overlay | `ragnarok/desktop/overlay.py` | Frameless translucent `PyQt6` always-on-top pill, bottom-center, cyan glow, pooled keep-alive `/api/chat` client, cached token, mic button, `Esc` dismiss |
| System Tray & Hotkey | `ragnarok/desktop/tray.py` | `pystray` icon + menu (`Open App`, `Toggle Auto-Approve`, `Open in Browser`, `Quit`) + `pynput` `<ctrl>+<alt>+r` global hotkey |
| Pilot Abort Guard | `ragnarok/desktop/pilot_guard.py` | Double-`Esc`, `>=40 px` mouse move, `300 s` idle auto-off |
| Linux Installer | `scripts/install_desktop_app.sh` | Installs `~/.local/share/applications/ragnarok.desktop` (+ optional `~/.config/autostart/ragnarok.desktop`) |
| Tauri v2 Scaffold | `desktop-tauri/` | `Cargo.toml`, `build.rs`, `src/main.rs`, `tauri.conf.json` (explicit CSP; backend lifecycle to be wired when compiling native binary) |
| Docker Stack | `Dockerfile`, `docker-compose.yml` | `ragnarok-ollama` (`:11434`) + `ragnarok-core` (`127.0.0.1:8000`) |

---

## 14. Background Triggers, Automations, Shadow Worker & Ambient Context

- **`AutomationManager` (`ragnarok/triggers/automations.py`):** SQLite-backed rules supporting `daily`, `interval`, `file_watch`, and `manual` triggers with targets `log`, `memory`, `file`, `agenda`, `telegram`.
- **`TriggerScheduler` (`ragnarok/triggers/scheduler.py`):** Daily brief (`08:00`) and interval scheduling.
- **`ShadowWorker` (`ragnarok/triggers/shadow_worker.py`):** Morning briefing (`08:30`), `GitIntelligence`, and `ErrorSentinel` (scans logs every `30 s`, cooldown `60 s`).
- **`AmbientContextDaemon` (`ragnarok/triggers/ambient_context.py`):** Foreground window observer (`15 s` poll, `5%` pixel diff threshold, `100`-episode ring buffer).
- **`SessionCheckpoint` (`ragnarok/triggers/checkpoint.py`) & `Watchdog` (`ragnarok/triggers/watchdog.py`):** Fault recovery & health monitoring.

---

## 15. Complete Configuration (`config.toml`) & Environment Variable Reference

### Key `config.toml` Sections
| Section | Key Parameters & Values |
|---|---|
| `[ollama]` | `base_url="http://localhost:11434"`, `timeout_seconds=120`, `retry_attempts=3`, `keep_alive=-1` |
| `[models]` | `chat_small="qwen2.5:1.5b"`, `chat_main="qwen3.5:2b"`, `chat_code="qwen3.5:2b"`, `chat_vision="moondream:latest"`, `embed="nomic-embed-text"` |
| `[llm]` | `provider="ollama"`, `allow_cloud_fallback=false`, `mask_pii_for_cloud=true`, `smart_routing=true` |
| `[agent]` | `max_steps=10`, `history_turns=20`, `memory_budget_chars=2000`, `reasoning_harness=true` |
| `[paths]` | `db_dir="db"`, `allowed_folders=["data", "logs"]`, `data_inbox`, `data_processed`, `data_knowledge` |
| `[memory]` | `recall_top_k=6`, `recency_boost_weight=0.15`, `forget_threshold=0.25`, `consolidation_interval_sec=3600`, `dedup_threshold=0.90` |
| `[safety]` | `default_risk_level="low"`, `approval_timeout_sec=60`, `auto_approve=true` |
| `[permissions]` | `active_role="admin"`, roles: `admin`, `operator`, `guest` |
| `[rag]` | `chunk_size=900`, `chunk_overlap=150`, `hybrid_alpha=0.65`, `top_k=6` |
| `[streaming_voice]` | `whisper_model="base"`, `tts_engine="kokoro"`, `tts_voice="af_sarah"`, `vad_threshold=0.5`, `silence_duration_sec=1.5` |
| `[mesh]` | `enabled=true`, `port=47890`, `prefer_capability="gpu"` |
| `[council]` | `max_dag_depth=5`, `critique_enabled=true`, `worker_parallelism=3` |
| `[web_agent]` | `enabled=true`, `headless=true`, `max_steps=15`, `timeout_sec=30` |
| `[code_interpreter]` | `timeout_sec=20`, `max_output_chars=12000`, `use_docker=false`, `docker_image="python:3.12-slim"` |
| `[desktop]` | `tray_enabled=true`, `hotkey="<ctrl>+<alt>+r"`, `clipboard_watch=false` |

### All 34 Environment Variables (Names Only — No Secrets)
`ALPHAVANTAGE_API_KEY` · `ALPHA_VANTAGE_API_KEY` · `PYTEST_CURRENT_TEST` · `RAGNAROK_ALLOW_REMOTE_BIND` · `RAGNAROK_ALLOW_UNSANDBOXED_BASH` · `RAGNAROK_ALPHA_VANTAGE_API_KEY` · `RAGNAROK_AUDIT_KEY` · `RAGNAROK_AUTO_APPROVE` · `RAGNAROK_BROWSER_PROFILE` · `RAGNAROK_CHROME_CDP_URL` · `RAGNAROK_CHROMIUM_NO_SANDBOX` · `RAGNAROK_DATA_DIR` · `RAGNAROK_EDGE_VOICE` · `RAGNAROK_FALLBACK_CLOUD_MODEL` · `RAGNAROK_HINDI_VOICE` · `RAGNAROK_IGNORE_DOTENV` · `RAGNAROK_LLM_PROVIDER` · `RAGNAROK_LOCAL_ROUTER_ENABLED` · `RAGNAROK_LOCAL_ROUTER_MODEL` · `RAGNAROK_MESH_SECRET` · `RAGNAROK_MODEL_CODE` · `RAGNAROK_MODEL_EMBED` · `RAGNAROK_MODEL_MAIN` · `RAGNAROK_MODEL_SMALL` · `RAGNAROK_MODEL_VISION` · `RAGNAROK_OLLAMA_KEEP_ALIVE` · `RAGNAROK_OPENAI_BASE_URL` · `RAGNAROK_PIPER_MODEL` · `RAGNAROK_REASONING_HARNESS` · `RAGNAROK_TAVILY_API_KEY` · `RAGNAROK_UI_TOKEN` · `RAGNAROK_VAULT_KEY` · `RAGNAROK_VOICE_ID_THRESHOLD` · `TAVILY_API_KEY`

---

## 16. Dependencies, Deployment, Testing & Evaluation Suite

- **Core Python Packages (`requirements.txt`):** `httpx>=0.27`, `requests>=2.31`, `pydantic>=2.7`, `numpy>=1.26`, `pypdf>=4.0`, `cryptography>=42.0`, `fastapi>=0.115`, `uvicorn[standard]>=0.30`, `psutil>=6.0`, `apscheduler>=3.10`, `watchdog>=4.0`, `sounddevice>=0.5.0`, `soundfile>=0.12.1`, `mss>=9.0`, `Pillow>=10.0`, `pyautogui>=0.9.54`, `zeroconf>=0.131`, `faster-whisper>=1.0`, `av>=11,<19`, `playwright>=1.49`, `psycopg[binary]>=3.2`, `redis>=5.0`, `pytest>=8.0`, `pytest-asyncio>=0.23` (+ desktop runtime installed in `.venv`: `pywebview`, `PyQt6`, `PyQt6-WebEngine`, `qtpy`, `pystray`, `pynput`).
- **Evaluation Harness (`ragnarok/eval/`):** `EvaluationRunner`, `BenchmarkSuite` (`LatencyBenchmark`, `ResourceBenchmark`, `AccuracyBenchmark`), datasets covering prompts, multi-step goals, memory recall, and safety threats.
- **Test Suite (`31` test files under `tests/`):**
  - Core & Upgrades: `test_openultron_upgrades.py`, `test_agent_loop.py`, `test_history.py`, `test_llm.py`, `test_local_router.py`, `test_memory.py`, `test_major_upgrades.py`, `test_innovations.py`, `test_super_agent.py`, `test_automations.py`, `test_cloud_stores.py`
  - Phases 4–8: `test_phase4_planning.py`, `test_phase5_safety.py`, `test_phase6_triggers.py`, `test_phase7_ui.py`, `test_phase8_evaluation.py`
  - Security: `test_attack_scenarios.py`, `test_security_hardening.py`
  - Skills & UI E2E: `test_skills.py`, `test_skills_extended.py`, `test_skill_open_browser.py`, `test_stock_market.py`, `test_tavily_news.py`, `test_ui_core.py`, `test_ui_views_e2e_3runs.py`, `test_agenda_e2e_3runs.py`, `test_screen_sharing_e2e_3runs.py`, `test_e2e_3runs.py`, `test_e2e_user_flows_3x.py`
- **Quick Launch Commands:**
  ```bash
  ./run.sh                                              # Web UI server (127.0.0.1:8000)
  .venv/bin/python -m ragnarok.desktop.app --port 8000  # Desktop app + wake daemon
  .venv/bin/python -m ragnarok.desktop.app --overlay    # Floating Assistant pill only
  .venv/bin/python -m ragnarok.voice.wake_daemon        # Background "June" wake daemon
  docker compose up -d                                  # Containerized Ollama + Ragnarok
  ```
