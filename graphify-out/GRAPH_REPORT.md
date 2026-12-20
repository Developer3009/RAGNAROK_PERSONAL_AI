# Graph Report - RAGNAROK_PERSONAL_AI  (2026-12-21)

## Corpus Check
- 165 files · ~718,979 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 8, .bat 2, .toml 1)

## Summary
- 6781 nodes · 14171 edges · 233 communities (132 shown, 101 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1654 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `92010d26`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.py
- Three.js WebGL Bundle (1)
- test_skills_extended.py
- Three.js WebGL Bundle (3)
- vt
- Lt
- vt
- post
- .setAttribute
- en
- test_phase7_ui.py
- Three.js WebGL Bundle (11)
- NeonStore
- Three.js WebGL Bundle (13)
- ValhallaMeshNode
- Playbook Experience Replay
- AutomationManager
- Lt
- ol
- Ambient Desktop Context Stream
- time
- SystemPromptBuilder
- SkillForge
- ol
- Settings
- Legacy Frontend Client Logic
- Autonomous Playwright Web Agent
- check_ssrf
- Three.js WebGL Bundle (28)
- Three.js WebGL Bundle (29)
- TestKnowledgeGraph
- AgendaDB
- loop.py
- MemoryStore
- engine.py
- Hierarchical Council Governance
- AgentLoop
- gui_action.py
- chat
- voice_id.py
- TriggerScheduler
- Communities (217 total, 91 thin omitted)
- ChannelBridge
- Three.js WebGL Bundle (44)
- Ce
- Three.js WebGL Bundle (46)
- Conversation History & Browser
- .analyze
- Jt
- Pt
- Ne
- benchmarks.py
- Kn
- Three.js WebGL Bundle (54)
- _LiveBrowserRunner
- test_major_upgrades.py
- Three.js WebGL Bundle (57)
- Three.js WebGL Bundle (58)
- InputValidator
- Kn
- Watchdog Module (61)
- Index Module (62)
- ai
- Permissions Module (64)
- Rag Module (65)
- Test Phase6 Triggers Module (66)
- Three.js WebGL Bundle (67)
- Planner
- Three.js WebGL Bundle (69)
- ._execute_single_tool
- Three.js WebGL Bundle (71)
- Three.js WebGL Bundle (72)
- Audit Module (73)
- HardwareBoundVault
- ShadowWorker
- test_e2e_user_flows_3x.py
- parseObject
- Self Correction Module (78)
- Token Rotation Module (79)
- Jt
- EncryptedMemoryDB
- Three.js WebGL Bundle (82)
- Three.js WebGL Bundle (83)
- mi
- constructor
- Three.js WebGL Bundle (86)
- Three.js WebGL Bundle (87)
- Three.js WebGL Bundle (88)
- parseObject
- kl
- bt
- Index Module (92)
- Al
- se
- test_skill_open_browser.py
- MCPHub
- HMAC Audit Log Integrity
- get_agenda_db
- zl
- _fake_embed
- RateLimiter
- SileroVAD
- test_innovations.py
- 3D UI Core Verification Tests
- yo
- test_major_upgrades.py
- Three.js WebGL Bundle (107)
- Three.js WebGL Bundle (108)
- Plan
- echo.py
- ec
- nl
- .start
- nl
- Ne
- Docker Compose Deployment Stack
- fe
- get_agenda_db
- test_openultron_upgrades.py
- is_local_router_available
- MemoryDB
- TestSkillRegistry
- yo
- Architecture Docs & Pillars
- SkillRegistry
- WorkingMemoryManager
- ml
- Three.js WebGL Bundle (128)
- Three.js WebGL Bundle (129)
- ErrorSentinel
- phone_link.py
- Three.js WebGL Bundle (132)
- RedisCache
- GitIntelligence
- Ce
- nc
- ml
- PlanStep
- MerkleAuditLog
- MCPStdioClient
- EvaluationRunner
- MCPStreamableHTTPClient
- WebAgentLoop
- yt
- .copy
- ScreenCoord
- Tt
- package.json
- ScheduledTrigger
- AmbientContextDaemon
- System Requirements & Pillars
- Ragnarok Architecture Specs
- .get
- get_council
- UntrustedData
- Any
- ShadowWorker
- tavily_news.py
- ds
- ge
- setup_logging
- PineconeStore
- Three.js WebGL Bundle (163)
- Roadmap
- ia
- Project State
- parametrize
- test_cloud_stores.py
- WorkingMemory
- email_client.py
- TestAuthSecurity
- ScreenDiffDetector
- s
- Problem Statement Module (174)
- Rl
- App Module (176)
- TraceStore
- Test Major Upgrades Module (179)
- .parse
- TestPlan
- ._load_or_create_fernet
- test_agenda_manager_skill_run
- parametrize
- Problem Statement Module (186)
- TestMemoryManager
- s
- Gemini Module (189)
- Problem Statement Module (190)
- main
- Knowledge Graph Module (192)
- run
- bt
- bc
- is_ollama_alive
- AgentResult
- IPRateLimiter
- test_e2e_flow_vault_lifecycle
- Run Module (201)
- Problem Statement Module (202)
- Ragnarok Logo Module (203)
- App Module (205)
- Ragnarok Logo Orig Module (206)
- app.py
- create_som_window_crop
- Path
- _extract_a11y_tree
- _extract_ws_token
- .db_dir
- channels_webhook
- mi
- TestWebAgent
- test_live_recall_latency
- wo
- ensure_model
- TestIntegration
- .test_openai_compatible_chat_and_pii_masking
- qo
- _get_db_path
- _load_dotenv

## God Nodes (most connected - your core abstractions)
1. `Lt` - 135 edges
2. `Lt` - 135 edges
3. `Communities (217 total, 100 thin omitted)` - 118 edges
4. `vt` - 90 edges
5. `vt` - 90 edges
6. `AgentLoop` - 80 edges
7. `tn` - 65 edges
8. `tn` - 65 edges
9. `MemoryDB` - 60 edges
10. `St` - 60 edges

## Surprising Connections (you probably didn't know these)
- `God Nodes (most connected - your core abstractions)` --references--> `AgentLoop`  [INFERRED]
  .planning/graphs/GRAPH_REPORT.md → ragnarok/agent/loop.py
- `Active Provider Configuration` --references--> `get_provider_status()`  [INFERRED]
  .planning/STATE.md → ragnarok/llm.py
- `Subsystem Comparison Matrix` --references--> `Planner`  [INFERRED]
  OPENULTRON_VS_RAGNAROK.md → ragnarok/agent/planning.py
- `Subsystem Comparison Matrix` --references--> `CorrectionAdvice`  [INFERRED]
  OPENULTRON_VS_RAGNAROK.md → ragnarok/agent/self_correction.py
- `Subsystem Comparison Matrix` --references--> `DoomLoopDetector`  [INFERRED]
  OPENULTRON_VS_RAGNAROK.md → ragnarok/agent/self_correction.py

## Import Cycles
- None detected.

## Communities (233 total, 101 thin omitted)

### Community 0 - "app.py"
Cohesion: 0.06
Nodes (29): channels_status(), clear_chat_history(), delete_automation(), delete_memory(), delete_rag_document(), delete_session_detail(), delete_todo(), export_memories_json() (+21 more)

### Community 1 - "Three.js WebGL Bundle (1)"
Cohesion: 0.02
Nodes (114): _allocateTargets(), ao(), _applyPMREM(), as(), Ba, bi(), _blur(), br() (+106 more)

### Community 2 - "test_skills_extended.py"
Cohesion: 0.05
Nodes (45): execute(), execute(), run(), execute(), run(), execute(), execute(), execute() (+37 more)

### Community 3 - "Three.js WebGL Bundle (3)"
Cohesion: 0.02
Nodes (104): _allocateTargets(), ao(), _applyPMREM(), as(), Ba, bi(), bind(), bindSkeletons() (+96 more)

### Community 4 - "vt"
Cohesion: 0.03
Nodes (7): bl, dc, eh, Oo, Rs, Vs, vt

### Community 5 - "Lt"
Cohesion: 0.03
Nodes (9): hs, i(), je, jn(), Lt, rh, update(), w() (+1 more)

### Community 6 - "vt"
Cohesion: 0.03
Nodes (8): bl, dc, eh, Ll, Oo, Rs, Vs, vt

### Community 7 - "post"
Cohesion: 0.06
Nodes (31): ApprovalActionRequest, AutomationCreateRequest, AutomationNLRequest, create_automation(), create_automation_from_text(), create_session(), media_summarize_api(), MediaSummarizeRequest (+23 more)

### Community 8 - ".setAttribute"
Cohesion: 0.04
Nodes (27): Ao, bo, ci, clone(), Co, Da, v(), en (+19 more)

### Community 9 - "en"
Cohesion: 0.03
Nodes (28): Ao, bo, ci, Co, Da, v(), en, t() (+20 more)

### Community 10 - "test_phase7_ui.py"
Cohesion: 0.06
Nodes (19): ApprovalDecision, ApprovalManager, _worker(), ApprovalRequest, ApprovalStatus, AppState, unresponsive_handler(), test_flow8_approvals_run1_approved() (+11 more)

### Community 11 - "Three.js WebGL Bundle (11)"
Cohesion: 0.03
Nodes (16): _a, Do, dt(), $e(), fl, Fo, gl, Ho (+8 more)

### Community 13 - "Three.js WebGL Bundle (13)"
Cohesion: 0.03
Nodes (16): _a, Do, dt(), $e(), fl, Fo, gl, Ho (+8 more)

### Community 14 - "ValhallaMeshNode"
Cohesion: 0.05
Nodes (10): _default_mesh_secret(), get_mesh_node(), MeshDiscovery, MeshPeer, MeshTaskRequest, MeshTaskResult, MeshTransport, ValhallaMeshNode (+2 more)

### Community 15 - "Playbook Experience Replay"
Cohesion: 0.08
Nodes (5): Playbook, PlaybookExtractor, PlaybookStore, WorkflowTrajectory, TestPlaybook

### Community 16 - "AutomationManager"
Cohesion: 0.13
Nodes (4): AutomationManager, _heuristic_parse_nl(), TestAutomationEngine, TestAutomationSkillAndAPI

### Community 17 - "Lt"
Cohesion: 0.03
Nodes (10): hs, je, jn(), Lo, Lt, rh, update(), w() (+2 more)

### Community 18 - "ol"
Cohesion: 0.03
Nodes (19): cl, dl, ei, hl, l(), i(), ic, load() (+11 more)

### Community 19 - "Ambient Desktop Context Stream"
Cohesion: 0.10
Nodes (4): AmbientEpisode, ContextStreamAnalyzer, EpisodicRingBuffer, TestAmbientContext

### Community 20 - "time"
Cohesion: 0.04
Nodes (17): AgentRole, EvalPrompt, MultiStepGoal, SafetyThreatCase, _forget_score(), _decode_embedding(), _encode_embedding(), extract_and_save_facts() (+9 more)

### Community 21 - "SystemPromptBuilder"
Cohesion: 0.14
Nodes (6): head_tail_truncate(), PromptSection, SystemPromptBuilder, format_time_context(), get_current_tz_name(), set_request_timezone()

### Community 22 - "SkillForge"
Cohesion: 0.11
Nodes (6): get_mcp_hub(), get_skill_forge(), run(), SkillForge, Skill, TestMCPHub

### Community 23 - "ol"
Cohesion: 0.04
Nodes (12): cl, dl, ic, load(), Ml(), ol, parseMaterials(), pl (+4 more)

### Community 25 - "Legacy Frontend Client Logic"
Cohesion: 0.04
Nodes (53): addMemoryForm, addMemoryModal, approvalsBadge, approvalsHistoryBody, cancelAddModalBtn, cancelApprModalBtn, cancelDeleteModalBtn, cancelEditModalBtn (+45 more)

### Community 27 - "check_ssrf"
Cohesion: 0.07
Nodes (11): check_ssrf(), _is_blocked_ip(), _parse_literal_or_disguised_ip(), safe_stream_get(), SSRFBlockedError, get_live_browser(), get_web_agent(), _is_safe_url() (+3 more)

### Community 28 - "Three.js WebGL Bundle (28)"
Cohesion: 0.04
Nodes (12): ac, an, cn, dn, fn, hn, la, ln (+4 more)

### Community 29 - "Three.js WebGL Bundle (29)"
Cohesion: 0.04
Nodes (12): ac, an, cn, dn, fn, hn, la, ln (+4 more)

### Community 30 - "TestKnowledgeGraph"
Cohesion: 0.08
Nodes (6): ingest_fact_text(), KGEdge, KGEntity, KnowledgeGraph, test_e2e_flow_knowledge_graph(), TestKnowledgeGraph

### Community 31 - "AgendaDB"
Cohesion: 0.09
Nodes (5): AgendaDB, _run(), CalendarEvent, TodoTask, get_neon_store()

### Community 32 - "loop.py"
Cohesion: 0.06
Nodes (13): _detect_interactive_browser_url(), _strip_leaked_tool_markup(), ErrorDiagnoser, AuditEvent, PermissionLevel, RateRule, SecretMasker, SecretScrubbingFilter (+5 more)

### Community 33 - "MemoryStore"
Cohesion: 0.05
Nodes (8): _print_status(), MemoryRecallCase, consolidate(), MemoryStore, BackupManager, EncryptionError, SecretStore, TestSecretStore

### Community 34 - "engine.py"
Cohesion: 0.14
Nodes (6): CycleError, safe_eval_expr(), _eval(), WorkflowEngine, WorkflowGraph, WorkflowNode

### Community 35 - "Hierarchical Council Governance"
Cohesion: 0.07
Nodes (6): AgentCouncil, _run_one(), CritiqueReport, TaskDAG, TaskNode, TestAgentCouncil

### Community 36 - "AgentLoop"
Cohesion: 0.08
Nodes (12): AgentLoop, ChatResult, ChatToolResult, _final_result(), _make_registry(), TestAgentLoop, capture(), _tool_result() (+4 more)

### Community 37 - "gui_action.py"
Cohesion: 0.18
Nodes (12): _annotate_grid_overlay(), _capture_screenshot(), _check_pyautogui(), _clamp_coord(), is_password_target(), _perform_click(), _perform_scroll(), _perform_type() (+4 more)

### Community 39 - "chat"
Cohesion: 0.05
Nodes (42): active_model(), _active_provider(), audio_chat(), chat(), _call(), chat_with_tools(), _call(), embed() (+34 more)

### Community 40 - "voice_id.py"
Cohesion: 0.13
Nodes (14): _cosine_similarity(), voice_id_forget(), active(), embed(), enroll(), fbank(), forget(), is_owner() (+6 more)

### Community 42 - "Communities (217 total, 91 thin omitted)"
Cohesion: 0.02
Nodes (118): Communities (217 total, 100 thin omitted), Community 0 - "MemoryDB", Community 101 - "Al", Community 102 - "streaming_voice.py", Community 103 - "test_innovations.py", Community 104 - "3D UI Core Verification Tests", Community 109 - "select_model_for_task", Community 10 - "test_e2e_user_flows_3x.py" (+110 more)

### Community 43 - "ChannelBridge"
Cohesion: 0.09
Nodes (5): ChannelBridge, ChannelMessage, DesktopCompanion, main(), TestChannelsEmailAndDesktop

### Community 45 - "Ce"
Cohesion: 0.03
Nodes (10): Ce, ge, hh, ia, qn, $s, se, sh (+2 more)

### Community 46 - "Three.js WebGL Bundle (46)"
Cohesion: 0.05
Nodes (14): bs, Et, jt(), Mh, mt(), ni, Pt, ws() (+6 more)

### Community 47 - "Conversation History & Browser"
Cohesion: 0.12
Nodes (4): Message, MessageHistory, _estimate_effort(), TestMessageHistory

### Community 49 - "Jt"
Cohesion: 0.06
Nodes (4): ai, Ea(), Jt, re

### Community 50 - "Pt"
Cohesion: 0.05
Nodes (14): bs, Et, jt(), mt(), ni, oi(), Pt, ws() (+6 more)

### Community 52 - "benchmarks.py"
Cohesion: 0.10
Nodes (11): AccuracyBenchmark, LatencyBenchmark, MetricSummary, ResourceBenchmark, test_crash_recovery_latency_sla(), test_datasets_integrity(), test_multi_step_goal_planning_accuracy(), test_resource_benchmark_cpu_sla() (+3 more)

### Community 53 - "Kn"
Cohesion: 0.06
Nodes (8): fs, Kn, oi(), rt, ti, updateMatrixWorld(), Vl, xs

### Community 56 - "test_major_upgrades.py"
Cohesion: 0.04
Nodes (33): detect_gpu_info(), ensure_directories(), get_onboarding_status(), recommend_models(), _clear_interrupt(), interrupt_speech(), _play_audio_interruptible(), run() (+25 more)

### Community 59 - "InputValidator"
Cohesion: 0.15
Nodes (4): add_memory(), MemoryCreateRequest, swarm_chat(), TestInputValidator

### Community 60 - "Kn"
Cohesion: 0.09
Nodes (4): fs, Kn, Vl, Wl

### Community 61 - "Watchdog Module (61)"
Cohesion: 0.11
Nodes (4): Watchdog, bad_callback(), TestWatchdog, test_phase_6_triggers()

### Community 62 - "Index Module (62)"
Cohesion: 0.08
Nodes (33): Agenda, Calendar, To-Do Board & AI Email Parser Module, Create/Edit Calendar Event Modal (#agenda-event-modal), Create/Edit Task Modal (#agenda-task-modal), Backend Agenda & Email Parser API (/api/calendar/events, /api/todos, /api/agenda/parse-email), Backend Chat & SSE Streaming API (/api/chat/stream, /api/chat), Backend Hybrid RAG API (/api/rag/documents, /api/rag/upload, /api/rag/ingest, /api/rag/search), Backend Security Token API (/api/security/token, /ws/token), Backend Conversation Sessions API (/api/sessions) (+25 more)

### Community 63 - "ai"
Cohesion: 0.07
Nodes (6): ai, Jl, kl, Ql, vl(), Yl

### Community 64 - "Permissions Module (64)"
Cohesion: 0.11
Nodes (4): PermissionManager, CheckResult, ToolPolicy, TestPermissionManager

### Community 65 - "Rag Module (65)"
Cohesion: 0.12
Nodes (13): _chunk_code_lines(), _chunk_markdown_breadcrumbs(), _breadcrumb(), _flush(), _chunk_plain_text(), DocumentRAGStore, _encode_vec(), _extract_csv_chunks() (+5 more)

### Community 66 - "Test Phase6 Triggers Module (66)"
Cohesion: 0.13
Nodes (4): SessionCheckpoint, _sha256(), TestCrashRecoveryScenario, TestSessionCheckpoint

### Community 69 - "Three.js WebGL Bundle (69)"
Cohesion: 0.06
Nodes (4): bind(), getValue(), jc, setValue()

### Community 70 - "._execute_single_tool"
Cohesion: 0.06
Nodes (13): Executive Summary, OpenUltron vs. Ragnarok — Deep Code-Level Comparison & Upgrade Plan, Subsystem Comparison Matrix, Upgrades Implemented on `feat/openultron-upgrades`, Verification, ModelRouter, log_tool_event(), _env_secret_values() (+5 more)

### Community 73 - "Audit Module (73)"
Cohesion: 0.17
Nodes (3): AuditLogger, AuditRecord, TestAuditLogger

### Community 74 - "HardwareBoundVault"
Cohesion: 0.20
Nodes (3): get_vault(), HardwareBoundVault, TestHardwareBoundVault

### Community 75 - "ShadowWorker"
Cohesion: 0.14
Nodes (4): BriefingReport, _get_pending_tasks(), _get_recent_memory_snippets(), MorningBriefingEngine

### Community 76 - "test_e2e_user_flows_3x.py"
Cohesion: 0.06
Nodes (16): is_sensitive_file(), PathSandbox, ResourceGuard, SandboxViolation, SubprocessSandbox, run(), run(), run() (+8 more)

### Community 77 - "parseObject"
Cohesion: 0.05
Nodes (14): Ah, ca, clone(), fa, fh, $l, Mh, parseObject() (+6 more)

### Community 78 - "Self Correction Module (78)"
Cohesion: 0.15
Nodes (4): CorrectionAdvice, DoomLoopDetector, TestDoomLoopDetector, TestErrorDiagnoser

### Community 79 - "Token Rotation Module (79)"
Cohesion: 0.14
Nodes (4): TokenRotator, TokenSlot, test_flow1_auth_run3_grace_period_rotation(), TestTokenRotator

### Community 84 - "mi"
Cohesion: 0.14
Nodes (11): cs, mi(), f(), g(), h(), m(), x(), y() (+3 more)

### Community 85 - "constructor"
Cohesion: 0.06
Nodes (20): bc, compileCubemapShader(), compileEquirectangularShader(), _compileMaterial(), constructor(), d(), u(), $h() (+12 more)

### Community 89 - "parseObject"
Cohesion: 0.06
Nodes (12): Ah, fa, fh, gs, $l, parseObject(), ta, tc (+4 more)

### Community 90 - "kl"
Cohesion: 0.08
Nodes (6): Jl, kl, Ql, updateMatrixWorld(), vl(), Yl

### Community 91 - "bt"
Cohesion: 0.03
Nodes (27): Aa, bindSkeletons(), bt, ct(), ei, Es, hl, l() (+19 more)

### Community 92 - "Index Module (92)"
Cohesion: 0.13
Nodes (24): Agenda, Calendar, To-Do & AI Email Auto-Scheduler JS Module, Ragnarok Backend REST & WebSocket API Endpoints, Artifact Canvas Preview Modal (#artifact-canvas-modal), Free Local LLM Automations Panel, Ragnarok CLI Terminal Controller (initRagnarokCli), DSP Pipeline Controls Toolbar (Temperature & Voice Style), Top Navigation Header & Single-Page View Router, Chronological Date & Time Schedule Watcher (+16 more)

### Community 93 - "Al"
Cohesion: 0.15
Nodes (3): Al, el, Tl()

### Community 95 - "test_skill_open_browser.py"
Cohesion: 0.11
Nodes (11): test_agent_voice_command_execution_end_to_end_3x(), test_desktop_applications_launch_3x(), test_extended_apps_flow_end_to_end_3x(), test_gmail_and_gamil_flow_end_to_end_3x(), test_google_search_flow_end_to_end_3x(), test_maps_flow_end_to_end_3x(), test_open_browser_execution_3x_runs(), test_ui_api_chat_voice_command_end_to_end_3x() (+3 more)

### Community 96 - "MCPHub"
Cohesion: 0.19
Nodes (3): MCPHub, test_e2e_flow_mcp_and_forge(), test_e2e_flow_voice_and_gui_dispatch()

### Community 97 - "HMAC Audit Log Integrity"
Cohesion: 0.14
Nodes (3): AuditSigner, _derive_signing_key(), TestAuditSigner

### Community 98 - "get_agenda_db"
Cohesion: 0.14
Nodes (8): CalendarEventUpdate, MemoryUpdateRequest, SessionUpdateRequest, TodoTaskUpdate, update_calendar_event(), update_memory(), update_session_detail(), update_todo()

### Community 99 - "zl"
Cohesion: 0.16
Nodes (3): n(), parseShapes(), zl

### Community 100 - "_fake_embed"
Cohesion: 0.23
Nodes (5): forget(), _fake_embed(), _make_store(), TestForgetting, TestMemoryStore

### Community 104 - "3D UI Core Verification Tests"
Cohesion: 0.11
Nodes (9): client(), test_banner_color_33ccff_3x(), test_cli_banner_matches_image_typography_3x(), test_core_mode_state_end_to_end_runs(), test_core_ui_rendered_properly(), test_ragnarok_branding_and_elements_removed_3x(), test_security_token_voice_command_resilience_3x(), test_threejs_static_library_served() (+1 more)

### Community 106 - "test_major_upgrades.py"
Cohesion: 0.12
Nodes (7): get_rag_store(), reciprocal_rank_fusion(), execute_code(), run(), _validate_python_ast(), run(), TestCodeInterpreter

### Community 110 - "echo.py"
Cohesion: 0.17
Nodes (6): EchoFilter, is_own_echo(), is_valid_barge_in(), match_ratio(), _norm_words(), _word_match()

### Community 114 - "nl"
Cohesion: 0.07
Nodes (5): n(), il(), nl, parseShapes(), zl

### Community 115 - "Ne"
Cohesion: 0.04
Nodes (4): Ea(), ec, Ne, re

### Community 116 - "Docker Compose Deployment Stack"
Cohesion: 0.11
Nodes (18): container_name, image, ports, restart, volumes, build, container_name, depends_on (+10 more)

### Community 118 - "get_agenda_db"
Cohesion: 0.11
Nodes (9): get_agenda_db(), CalendarEventCreate, create_calendar_event(), create_todo(), delete_calendar_event(), parse_email_schedule(), ParseEmailRequest, TodoTaskCreate (+1 more)

### Community 119 - "test_openultron_upgrades.py"
Cohesion: 0.04
Nodes (25): SwarmResult, _allowed_hosts(), _host_is_local(), require_local_origin(), run(), get_automation_manager(), test_agenda_manager_skill_manifest(), test_rest_api_email_parse_mocked() (+17 more)

### Community 120 - "is_local_router_available"
Cohesion: 0.14
Nodes (13): get_provider_status(), is_local_router_available(), list_models(), _local_router_enabled(), _local_router_model(), local_router_status(), route_intent_local(), _current_embed_model() (+5 more)

### Community 121 - "MemoryDB"
Cohesion: 0.11
Nodes (4): MemoryDB, run(), TestHybridRAG, TestMemoryDB

### Community 124 - "Architecture Docs & Pillars"
Cohesion: 0.12
Nodes (19): 11 Pillars of Super AI Agents, Ambient Cognitive Context Stream (ambient_context.py), Hierarchical Multi-Agent Governance The Council (council.py), Offline VLM GUI Grounding (gui_action.py), Temporal Knowledge Graph Memory Yggdrasil (knowledge_graph.py), Native MCP Client Hub & Auto-Forge (mcp_hub.py), P2P Local LAN Mesh Swarm Valhalla Cluster (mesh_swarm.py), Experience Replay Buffer & Playbooks (playbook.py) (+11 more)

### Community 125 - "SkillRegistry"
Cohesion: 0.06
Nodes (8): SessionManager, RagnarokMCPServer, SkillRegistry, fresh_history(), loaded_registry(), TestStreamingAndSessions, test_open_browser_manifest(), test_phase_1_agent_loop()

### Community 126 - "WorkingMemoryManager"
Cohesion: 0.27
Nodes (3): WorkingMemoryManager, TestWorkingMemory, test_phase_2_memory_and_skills()

### Community 129 - "Three.js WebGL Bundle (129)"
Cohesion: 0.24
Nodes (16): ps(), B(), F(), H(), I(), J(), K(), N() (+8 more)

### Community 130 - "ErrorSentinel"
Cohesion: 0.15
Nodes (3): ErrorSentinel, test_e2e_flow_shadow_worker_sentinel(), TestShadowWorker

### Community 131 - "phone_link.py"
Cohesion: 0.12
Nodes (16): allowed(), disable(), enable(), _key_path(), locked(), verify(), host_of(), is_local() (+8 more)

### Community 132 - "Three.js WebGL Bundle (132)"
Cohesion: 0.24
Nodes (16): ps(), B(), F(), H(), I(), J(), K(), N() (+8 more)

### Community 133 - "RedisCache"
Cohesion: 0.24
Nodes (3): RedisCache, test_local_file_redis_persists_across_restart(), test_redis_cache_roundtrip()

### Community 135 - "Ce"
Cohesion: 0.08
Nodes (3): Ce, sh, ts()

### Community 137 - "ml"
Cohesion: 0.06
Nodes (6): Al, el, Ll, ml, Rl, Tl()

### Community 139 - "MerkleAuditLog"
Cohesion: 0.16
Nodes (6): audit_with_merkle(), get_merkle_log(), MerkleAuditLog, verify_audit_integrity(), test_e2e_flow_merkle_audit_integrity(), TestAuditWithMerkle

### Community 141 - "EvaluationRunner"
Cohesion: 0.20
Nodes (5): BenchmarkResult, BenchmarkSuite, main(), EvaluationRunner, test_runner_markdown_generation()

### Community 146 - "ScreenCoord"
Cohesion: 0.16
Nodes (4): ScreenCoord, _detect_human_gate(), TestGuiActionManifest, TestSoMAndGUIGrounding

### Community 148 - "package.json"
Cohesion: 0.38
Nodes (5): dependencies, @neon/config@^1.18.1, @neon/env@^2.1.30, @neon/config, @neon/env

### Community 151 - "System Requirements & Pillars"
Cohesion: 0.17
Nodes (13): FR2.1 Skill Registration (Dwarven Forge), FR2.2 Dynamic Tool Selection, FR2.3 Sandboxed Execution (Shield-Wall), FR3.1 Multi-step Planning (Nine Realms Voyage), FR3.2 Cross-Application Integration (Bifrost Bridge), FR3.3 Self-Correction & Reflection (Odin at the Well), NFR4.1 Explainability, NFR4.3 Permission Granularity (RBAC) (+5 more)

### Community 152 - "Ragnarok Architecture Specs"
Cohesion: 0.18
Nodes (13): Four Roles of Ragnarok (Heimdall, Mimir, Odin, Thor), Complete Project Explanation & Requirements Guide, 8-Step Prompt Processing Workflow, Ragnarok Technology Stack, Personal Agenda, Calendar, To-Do & Schedule Watcher Suite, Local Memory & Data Storage (db/ragnarok_memory.db, data/, logs/), WebRTC Screen Sharing & Multimodal Vision Stream, Ragnarok README Overview (+5 more)

### Community 153 - ".get"
Cohesion: 0.17
Nodes (4): TestAddNote, TestGetTime, TestReadFile, TestSearchFiles

### Community 158 - "tavily_news.py"
Cohesion: 0.24
Nodes (8): execute(), fetch_news(), _format_news(), _get_api_key(), run(), test_tavily_news_http_error(), test_tavily_news_missing_key(), test_tavily_news_success()

### Community 159 - "ds"
Cohesion: 0.19
Nodes (7): ds(), F(), G(), k(), V(), z(), jo

### Community 163 - "Three.js WebGL Bundle (163)"
Cohesion: 0.33
Nodes (6): ds(), F(), G(), k(), V(), z()

### Community 164 - "Roadmap"
Cohesion: 0.50
Nodes (3): Completed, Optional Future Work, Roadmap

### Community 166 - "Project State"
Cohesion: 0.50
Nodes (3): Active Provider Configuration, Optional Unconfigured Integrations (Requires User Credentials), Project State

### Community 167 - "parametrize"
Cohesion: 0.15
Nodes (6): test_calendar_crud(), test_email_ai_parsing(), test_rest_api_full_flow(), test_rest_api_todos_date_time_filter(), test_todo_crud(), test_todo_date_time_range_filter()

### Community 168 - "test_cloud_stores.py"
Cohesion: 0.23
Nodes (6): _env(), get_pinecone_store(), get_redis_cache(), get_storage_status(), storage_status(), test_storage_status_unconfigured()

### Community 170 - "email_client.py"
Cohesion: 0.10
Nodes (10): EmailScheduler, run(), _decode_hdr(), fetch_recent_emails(), _get_credentials(), run(), send_email(), test_agenda_manager_unknown_action() (+2 more)

### Community 173 - "s"
Cohesion: 0.36
Nodes (7): s(), C(), G(), H(), O(), U(), z()

### Community 174 - "Problem Statement Module (174)"
Cohesion: 0.29
Nodes (7): Contextual Amnesia, FR1.1 Episodic Memory (Muninn Saga-Log), FR1.2 Semantic Memory (Mimir's Well), FR1.3 Memory Consolidation & Forgetting (Norns), FR4.2 Contextual Proactivity (Odin's Ravens), NFR2.1 Responsiveness (<800ms), NFR4.2 User Control over Memory

### Community 176 - "App Module (176)"
Cohesion: 0.57
Nodes (7): apiFetch(), escapeHtml(), loadApprovals(), loadLogs(), loadMemories(), loadSettings(), switchView()

### Community 177 - "TraceStore"
Cohesion: 0.16
Nodes (3): estimate_cloud_cost_usd(), TraceStore, ExecutionTraceStore

### Community 180 - ".parse"
Cohesion: 0.24
Nodes (3): i(), sc, yn()

### Community 183 - "test_agenda_manager_skill_run"
Cohesion: 0.25
Nodes (3): test_agenda_manager_skill_run(), test_client(), tmp_agenda_db()

### Community 184 - "parametrize"
Cohesion: 0.15
Nodes (7): _FakeChatResult, _make_llm_mock(), _patched_chat(), _side_effect(), _fake_chat(), _fake_llm_chat(), _fake_llm_chat()

### Community 186 - "Problem Statement Module (186)"
Cohesion: 0.50
Nodes (5): Loss of Data Sovereignty, FR4.1 Always-On Background Processing (Heimdall), Local Ollama Inference (127.0.0.1:11434), NFR2.2 Resource Footprint (<=30%), Ragnarok Sovereign Personal AI Agent

### Community 188 - "s"
Cohesion: 0.36
Nodes (7): s(), C(), G(), H(), O(), U(), z()

### Community 189 - "Gemini Module (189)"
Cohesion: 0.50
Nodes (4): graphify-out/graph.json, graphify-out/GRAPH_REPORT.md, Graphify Knowledge Graph Rules, graphify-out/wiki/index.md

### Community 190 - "Problem Statement Module (190)"
Cohesion: 0.50
Nodes (4): NFR1.1 Local-First Architecture, NFR1.2 Encrypted Memory at Rest (AES-128 Fernet), NFR1.3 Fully Local LLM Inference, Security & Encryption Dependency (cryptography>=42.0)

### Community 193 - "run"
Cohesion: 0.25
Nodes (3): get_extractor(), run(), TrajectoryStep

### Community 194 - "bt"
Cohesion: 0.05
Nodes (10): Aa, bt, ct(), Es, gs, li(), Ra, rt (+2 more)

### Community 198 - "AgentResult"
Cohesion: 0.06
Nodes (22): Community Hubs (Navigation), Corpus Check, God Nodes (most connected - your core abstractions), Graph Freshness, Graph Report - RAGNAROK_PERSONAL_AI  (2026-12-18), Import Cycles, Knowledge Gaps, Suggested Questions (+14 more)

### Community 199 - "IPRateLimiter"
Cohesion: 0.15
Nodes (7): check_ip_rate_limit(), get_client_ip(), IPRateLimiter, test_flow9_ratelimit_run1_within_limit(), test_flow9_ratelimit_run2_burst_throttled(), test_flow9_ratelimit_run3_independent_client_ips(), TestIPRateLimiter

### Community 207 - "app.py"
Cohesion: 0.03
Nodes (41): extract_artifacts(), get_channel_bridge(), get_kg(), get_audit_signer(), InputValidator, InjectionCheckResult, get_rotator(), _capture_screenshot() (+33 more)

### Community 208 - "create_som_window_crop"
Cohesion: 0.29
Nodes (3): create_som_window_crop(), is_risky_combo(), TestMultimodalRAGAndMCPUpgrades

### Community 211 - "_extract_a11y_tree"
Cohesion: 0.33
Nodes (3): _extract_a11y_tree(), _walk(), _extract_som_elements()

### Community 219 - "mi"
Cohesion: 0.24
Nodes (7): mi(), f(), g(), h(), m(), x(), y()

### Community 223 - "wo"
Cohesion: 0.20
Nodes (3): jo, wo, xo

## Knowledge Gaps
- **51 isolated node(s):** `Ambient Cognitive Context Stream (ambient_context.py)`, `Hierarchical Multi-Agent Governance The Council (council.py)`, `Temporal Knowledge Graph Memory Yggdrasil (knowledge_graph.py)`, `Native MCP Client Hub & Auto-Forge (mcp_hub.py)`, `Experience Replay Buffer & Playbooks (playbook.py)` (+46 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2589 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **101 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Graph Report - RAGNAROK_PERSONAL_AI  (2026-12-18)` connect `AgentResult` to `Communities (217 total, 91 thin omitted)`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **What connects `Ambient Cognitive Context Stream (ambient_context.py)`, `Hierarchical Multi-Agent Governance The Council (council.py)`, `Temporal Knowledge Graph Memory Yggdrasil (knowledge_graph.py)` to the rest of the system?**
  _51 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05803921568627451 - nodes in this community are weakly interconnected._
- **Why does `Communities (217 total, 100 thin omitted)` connect `Communities (217 total, 91 thin omitted)` to `AgentResult`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Three.js WebGL Bundle (1)` be split into smaller, more focused modules?**
  _Cohesion score 0.01688187470109995 - nodes in this community are weakly interconnected._
- **Why does `AgentLoop` connect `AgentLoop` to `test_phase7_ui.py`, `AutomationManager`, `time`, `SystemPromptBuilder`, `loop.py`, `Conversation History & Browser`, `main`, `Planner`, `AgentResult`, `._execute_single_tool`, `Audit Module (73)`, `Self Correction Module (78)`, `app.py`, `test_skill_open_browser.py`, `RateLimiter`, `test_major_upgrades.py`, `Plan`, `test_openultron_upgrades.py`, `SkillRegistry`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `test_skills_extended.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05129561078794289 - nodes in this community are weakly interconnected._