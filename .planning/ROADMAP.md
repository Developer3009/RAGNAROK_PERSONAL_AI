# Roadmap

## Completed
- [x] Core agent loop, memory/RAG, safety sandbox, sessions, and automations
- [x] New skills: `code_interpreter`, `rag_search`, `email_client`, `web_agent`, `gui_action`, `automation_manager`, `video_summarizer`
- [x] NVIDIA NIM (`openai_compatible`) integration with task-aware multi-model routing and 2048-dim embeddings
- [x] Voice experience: browser-first TTS, serialized `pyttsx3` / `faster-whisper` locks, wake word `"June"`, 5-minute session, echo-filtered barge-in, 3D core states
- [x] Persistent live Chrome `web_agent` with Set-of-Mark indexing and zero-LLM fast actions
- [x] Multimodal vision screen suggestions/actions and local Whisper media summarization
- [x] Speed & latency optimizations (keep-alive HTTP pool, `bolt-e4b` short-query routing, empty/short-query embedding skip, `beam_size=1` + VAD)
- [x] Dockerfiles (`Dockerfile`, `docker-compose.yml`), Graphify graph, and documentation sync
- [x] Full non-integration test suite (`586 passed`) and 19/19 live GET endpoint verification

## Optional Future Work
- [ ] Configure IMAP/SMTP credentials for `email_client`
- [ ] Configure Telegram/Discord tokens for `ragnarok/channels/bridge.py`
- [ ] Optional vLLM-Omni omni-audio server for `/api/voice/omni-chat`
- [ ] Hardware smoke check of wake word `"June"`, barge-in, and live Chrome CDP flows
- [ ] Full `docker compose up --build` container smoke test
- [ ] Backfill/rotate legacy unsigned lines in `logs/` audit trail if clean HMAC chain is desired
- [ ] Install `gh` CLI if using GitHub PR/autofix workflows
