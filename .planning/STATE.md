# Project State

- **Last Updated**: 2026-12-20
- **Branch**: `main`
- **Test Status**: 586 passed, 1 skipped, 4 deselected (`pytest -q -m "not integration"`)
- **Targeted Upgrade Suite**: 29 passed (`tests/test_major_upgrades.py`, `tests/test_automations.py`)
- **Live Server Check**: 19/19 GET API endpoints returning `200 OK` on `http://127.0.0.1:8000`
- **Docker Config**: `docker compose config --quiet` passed (Docker Engine `29.10.2`)
- **Graphify**: Enabled (`.planning/config.json`), synced to `graphify-out/` and `.planning/graphs/`

## Active Provider Configuration
- `.env` (gitignored): `openai_compatible` pointing to NVIDIA NIM (`https://integrate.api.nvidia.com/v1`), 33 live models.
- Fixed `/api/models/available` and `get_provider_status()` to report `nvidia/nemotron-3.5-embed-1b` when NVIDIA NIM is active with the default `nomic-embed-text` config placeholder.

## Optional Unconfigured Integrations (Requires User Credentials)
- **Email client** (`ragnarok/skills/email_client.py`): IMAP/SMTP credentials not set in `.env`.
- **Channel bridge** (`ragnarok/channels/bridge.py`): Telegram/Discord bot tokens not set in `.env`.
- **vLLM-Omni** (`/api/voice/omni-chat`): Optional omni-audio server URL not configured.
- **GitHub CLI (`gh`)**: Not installed (only needed for PR/autofix workflows).
