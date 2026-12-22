# CLAUDE.md

@AGENTS.md

Claude Code specifics for this repo:

- Run Python commands and pytest from `backend/`. The repo root has no pytest config.
- Never read `.env` into output. It holds real Kite and LLM keys.
- Treat changes to `backend/execution/`, `backend/config.py` (safety gates), and `backend/db/` as high-stakes: confirm intent before editing them.
