# OpenUltron vs. Ragnarok — Deep Code-Level Comparison & Upgrade Plan

> **Branch:** `feat/openultron-upgrades` (branched from `backup/pre-openultron-snapshot`, which preserves the exact pre-upgrade working tree). `main` (`89f20aa`) remains untouched.
>
> **Scope:** Every major subsystem of `OpenUltron-main.zip` (2,293 files: 1,489 `.py`, 136 `.rs`, 113 `.ts`/`.tsx`) was audited against Ragnarok (94 Python modules, 23,151 LOC + Web UI + test suite). Ragnarok stays **distinct** (local-first, cross-platform Linux/macOS/Windows, Nordic cyan `#33ccff` identity, Playbooks/Council/Valhalla/Yggdrasil/Shadow Worker).

---

## Executive Summary

OpenUltron (built on top of OpenJarvis + custom Ultron desktop/voice/Pilot layers) excels in **safety rails around autonomous execution, SSRF/taint/secret-redaction defense, streaming tool loops, hybrid search (RRF + vectorized NumPy), bidirectional MCP, local Voice ID (WeSpeaker ONNX), WebGL2 Neural Orb shaders, and ordered n-gram echo cancellation**.

Ragnarok is **already stronger or unique** in **cross-platform baseline, Temporal Knowledge Graph (Yggdrasil), Experience Replay Playbooks, Shadow Worker (`GitIntelligence` + `ErrorSentinel`), Ambient Context Stream, NL-to-Automation local engine, Valhalla P2P Mesh Swarm, Hierarchical Council DAG, hardware-bound DPAPI/Fernet encryption & backups, persistent multi-session workspaces + artifacts, live Chrome CDP attach + CAPTCHA/2FA human-takeover gates, and media/video summarization**.

The audit also uncovered **real latent bugs and security vulnerabilities** in Ragnarok (e.g., `fetch_web` SSRF, `write_file` validating `target.parent`, `code_interpreter` 2-module denylist, `open_browser` `shell=True`, `capture_screen`/`screen_analyzer` bypassing cloud vision, `AgentLoop` dropping `tool_calls`/`tool_call_id` and bypassing `_execute_single_tool` on fast paths, `llm.chat()` sending Ollama tags to cloud fallback, `ValhallaMeshNode.ping()` framing mismatch, `streaming_voice` Piper missing `--model`, `index.html` loading Three.js from CDN instead of bundled local `three.min.js`, and `av 19.1.0` breaking `faster-whisper 1.2.1`).

---

## Subsystem Comparison Matrix

| Subsystem | OpenUltron | Ragnarok (Pre-Upgrade) | Winner |
|---|---|---|---|
| **Agent Loop & Streaming** | True token streaming, delta `tool_calls` merging, `\x1e` effort/tool status frames, prefix holdback, anti-stall checks | Simulated 24-char chunk slicing, drops `tool_calls`/`tool_call_id` from history, fast paths bypass `_execute_single_tool` | OpenUltron |
| **Loop Guard & Self-Correction** | `LoopGuard` (SHA-256 non-consecutive, period-2/3 ping-pong, poll budget, 4-stage context compress) | `DoomLoopDetector` (consecutive errors only) + typed `ErrorDiagnoser` / `CorrectionAdvice` | Split (combine both) |
| **LLM Failover & Parsing** | `can_serve()`, non-splicing `not sent` stream fallback, strict JSON envelope parser, pooled async HTTP, `ModelSpec` catalog | Sync HTTP, Ollama tag leaked to cloud fallback, 1-level regex tool parser, dead `ModelRouter` in loop, `audio_chat`/`vision_chat` | OpenUltron |
| **Multi-Agent & Planning** | Domain loops (`ResearchAgent` citations, `ProactiveAgent` tiers), `WorkflowEngine` DAG + AST `safe_eval_expr`, A2A server/client | Dedicated `Planner`, `AgentCouncil` DAG, `SwarmOrchestrator`, `ValhallaMeshNode` P2P LAN cluster | Ragnarok (with bug fixes) |
| **Secret Redaction & Privacy** | Provider prefixes, env secret values, PEM, JWT, OTP/PIN/CVV, Luhn cards, creator local swap-in, `_FINAL` private screen answers | 3 generic regexes, misses `tool_calls`/logs/PII, no `_FINAL` bypass | OpenUltron |
| **SSRF, Taint & Sandboxing** | Full `check_ssrf()` (IPv4/IPv6/disguised/redirect hops), `TaintSet` IFC, AST allowlist + `-I -B -S` + `RLIMIT_*`, Docker `--read-only`/`--pids-limit` | No SSRF check, no taint tracking, `write_file` checks `target.parent`, 2-module denylist, unvalidated bash, orphan subprocesses | OpenUltron |
| **Auth, CSRF, Audit & RBAC** | `Sec-WebSocket-Protocol` WS auth, `phone_link.py`, `owner_lock.py`, active SQLite Merkle audit, `file_policy.py` 40-hop symlink walk | Always-on localhost auth (good!), but broken token rotation fallback, `?token=` WS auth, `Origin: null` bypass, unwired RBAC & Merkle audit, weak Linux vault derivation | Split (fix RK wiring) |
| **Encryption & Backups** | Ed25519 manifest signing | Fernet `SecretStore`, encrypted `BackupManager`, Windows DPAPI `HardwareBoundVault` | Ragnarok (fix Linux key) |
| **Pilot / Desktop / Browser** | Streaming DSL, UIA AXTree + window-cropped visual SoM, double-Esc / mouse-move abort, password refusal, `_enter_sends()`, risky combo norm | Cross-platform baseline, Chrome CDP attach, tab CRUD, DOM `[eN]` SoM, CAPTCHA/2FA gate; lacks Pilot safety rails & SSRF | Split (combine both) |
| **Vision Mode** | 120s `_DOWN` circuit breaker, `reasoning_effort: "none"`, magic-byte check, untrusted fencing, MediaPipe gesture iframe | Live screen-share frame reuse + suggested actions; bug silently bypassed cloud NIM | OpenUltron (fix RK bug) |
| **Voice STT/TTS & Voice ID** | WeSpeaker ResNet34 ONNX Voice ID (pinned SHA-256), Kokoro LRU, TTS discovery chain, Hinglish routing, ordered n-gram echo filter | Linux PipeWire/ALSA fallback, PyAV decoding, `video_summarizer`; post-`pyttsx3` TTS void, missing `--model` on Piper, unordered 50% echo filter, `av 19` conflict | OpenUltron |
| **Memory, RAG & Hybrid Search** | RRF (`k=60`), vectorized NumPy matmul, `argpartition`, markdown breadcrumbs, DOCX 64 MiB zip-bomb cap, binary sniff, trust tiers | Richer lifecycle (pinning, decay, consolidation, forgetting, `EncryptedMemoryDB`), **Yggdrasil Temporal KG**, **Playbooks** | Split (upgrade RAG + facts) |
| **MCP & Skills** | Bidirectional MCP (reader/stderr drain threads, `RLock`, StreamableHTTP, MCP `2025-11-25` Server), TOML/`SKILL.md`, trust tiers | Client-only stdio MCP (deadlock risk), 26+ built-in skills + Pydantic coercion + `SkillForge` | OpenUltron |
| **UI, Neural Orb & Assets** | WebGL2 Neural Orb (10 states, 16-param easing, bloom, synapse web, tool rings), real audio level, MediaPipe PiP | 6 rich workspace views (Agenda, RAG, Benchmarks, Orchestrator); CDN Three.js breaks offline, simulated sine-wave audio, ignores `status`/`tool_result` SSE | OpenUltron (orb/offline/SSE) |
| **Traces & Diagnostics** | SQLite WAL+FTS5 `TraceStore`, `TraceAnalyzer`, KV-cache-aware savings, `syscheck()` 0–100 scorecard | Unlocked 200-item in-memory list | OpenUltron |
| **Triggers & Shadow Worker** | `croniter` + `ZoneInfo` IANA tz + `once` + pause/resume | `ShadowWorker` (`GitIntelligence` + `ErrorSentinel`), `AmbientContextStream`, NL-to-automation local `$0.00` engine | Ragnarok (add cron/pause) |

---

## Upgrades Implemented on `feat/openultron-upgrades`

1. **Security & Sandboxing:** `safety/ssrf.py` (with pinned DNS / manual redirect check), `safety/taint.py`, `safety/phone_link.py`, `safety/owner_lock.py`, upgraded `safety/secret_masker.py` (provider keys, env secrets, PEM, JWT, OTP, Luhn cards, PII), hardened `safety/sandbox.py` (30+ sensitive patterns, 40-hop symlink walk, process-group kill), fixed `skills/write_file.py` (`target` not `target.parent`), hardened `skills/code_interpreter.py` (strict AST allowlist, `-I -B -S`, `RLIMIT_*`, hardened Docker flags), hardened `safety/prompt_injection.py` (chat-template tokens + fence breakout escape), fixed `safety/csrf_guard.py`, `safety/rate_limiter.py`, `safety/approval.py`, `safety/vault.py`, and `channels/bridge.py`.
2. **Agent Core, LLM & Workflows:** Fixed `agent/history.py` (`tool_calls`/`tool_call_id` + atomic turn trimming + 4-stage `compress_context`), upgraded `llm.py` (failover model mapping, strict balanced JSON tool-call parser, pooled HTTP, stream error/fallback safety, LRU embed cache, tier override fix), upgraded `agent/self_correction.py` (`LoopGuard` + false-positive fix + preserved `ErrorDiagnoser`), fixed `agent/loop.py` (real streaming, live `ModelRouter`, gated fast paths, central injection/taint/RBAC), fixed `agent/planning.py`, `agent/sessions.py`, `agent/council.py`, `agent/swarm.py`, `agent/mesh_swarm.py` (`ping()` framing fix), added `prompt/builder.py`, `prompt/time_context.py`, `traces/store.py` (SQLite WAL + FTS5 + analyzer + savings), and `workflow/engine.py`.
3. **Pilot, Browser, Vision, Voice & Voice ID:** Fixed `capture_screen.py` + `screen_analyzer.py` (cloud NIM first + 120s `_DOWN` breaker + `reasoning_effort: "none"` + untrusted fencing), fixed `open_browser.py` (eliminated `shell=True` injection + cross-platform launcher + URL validation), hardened `web_agent.py` (SSRF, sandbox, password guard, CSS escaping, iframe click ladder, visible/enabled filtering, SoM 150 cap, `run_sync` fix), upgraded `gui_action.py` (failsafe everywhere, coordinate clamp, Unicode typing fallback, risky-combo & `_enter_sends` guards, window-cropped numbered SoM), fixed/upgraded `voice_speak.py`, `streaming_voice.py`, `voice_listen.py`, `video_summarizer.py` (cross-platform TTS discovery chain, Kokoro LRU, Piper `--model` fix, shared Whisper cache, audio mono/resample, ordered echo guard), added `voice/voice_id.py` (WeSpeaker ResNet34 ONNX speaker verification), and pinned `av>=11,<19` in `requirements.txt`.
4. **Memory, RAG, MCP, Server & UI:** Upgraded `memory/rag.py` & `memory/recall.py` (RRF `k=60`, vectorized NumPy matmul, DOCX 64 MiB cap, binary sniff, sensitive-file skip, markdown breadcrumb chunking), hardened `skills/remember.py` & `memory/facts.py` (trust tier + `looks_secret` + no dummy vectors), fixed `skills/mcp_hub.py` (stderr drain thread, reader queue, `RLock`, `StreamableHTTPTransport`), added `mcp/server.py` (MCP `2025-11-25` server), hardened `ui/app.py` & `ui/server.py` (rotation revoke, WS subprotocol auth, `openapi_url=None`, CORS order, upload sandbox, shared RBAC, real Merkle audit, `TraceStore`, `/api/diagnostics/syscheck`, `/api/voice-id/*`, `/v1/chat/completions`, bind safety), updated `index.html` & `ragnarok/ui/static/index.html` (offline bundled `three.min.js`, ordered n-gram echo filter + 20s history + 0.6s tail, SSE `status`/`tool_result` handling, real Web Audio `AnalyserNode` + multi-state Ragnarok Cyan Neural Orb with tool gyroscope rings), and fixed `desktop/tray.py` fragment token (`/#token=`).

---

## Verification

- See pytest output and `tests/test_openultron_upgrades.py` for full regression + new-feature test coverage on this branch.
