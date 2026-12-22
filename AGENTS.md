# AGENTS.md

Guide for coding agents working in this repository. `README.md` has the full user-facing docs; this file covers what you need to work safely and quickly.

## What this project is

**Stocks Trading Automation**: a prototype intraday trading platform for NSE equities. It is a single-process Python modular monolith (asyncio) plus a small React dashboard.

Pipeline:

```
pre-market RSS/news APIs -> LLM analysis -> top-N watchlist (by 08:45 IST)
live Kite WebSocket ticks -> ORB + VWAP breakout -> risk checks -> order router (paper | live)
```

It is a learning and paper-trading prototype. Treat any change to execution, risk, or order routing as high-stakes.

## Layout

- `backend/`: all Python code (the Python project root). Run every Python command from here.
  - `main.py`: Typer CLI (`run-premarket`, `run-live`, `backfill-news`, `init-db`, `kite-login-url`, `kite-session`)
  - `server.py`: FastAPI app (uvicorn). `api/`, `auth/` hold its routes.
  - `config.py`: pydantic-settings config from `.env`, with startup validation and safety gates
  - `schemas.py`: pydantic contracts between layers
  - `core/`: logging (loguru, JSON, audit trail), retry/backoff, Kite client factory
  - `ingestion/`: news clients (RSS scraper, NewsData, CurrentsAPI) and the Kite tick listener
  - `analysis/`: LLM analyzer (OpenAI / Anthropic, with fallback) and watchlist scoring
  - `execution/`: ORB strategy (pure logic), risk manager, order router (paper or live), engine
  - `db/`: SQLAlchemy async models, session, repository
  - `tests/`: pytest unit tests (no network, DB, or broker needed)
  - `logs/`: runtime JSON logs and `trade_audit.jsonl`. Generated, do not hand-edit.
- `frontend/`: React + TypeScript + Vite dashboard (`src/components/`, `src/api.ts`, `src/types.ts`).
- `docker-compose.yml`: Postgres + app containers.
- `.env` (repo root): real secrets. Never read it into output, never commit it. `.env.example` is the blank template.

## Commands

Backend (from `backend/`):

```bash
pytest -q                          # unit tests (84 pass; no external services needed)
python -m compileall -q .          # syntax check
python main.py --help              # list CLI commands
```

Frontend (from `frontend/`):

```bash
npm install
npm run build                      # tsc --noEmit && vite build
npm run dev                        # local dev server
```

Infrastructure:

```bash
docker compose up -d --build       # Postgres on :5432 plus the app container
```

Python 3.11+ is required (`backend/.python-version` pins the dev version). Dependencies are declared in `backend/pyproject.toml`, with pinned lock files in `backend/requirements*.txt` and `backend/uv.lock`.

## Safety rules (read before touching execution code)

1. **Default mode is paper.** `TRADING_MODE=paper` simulates fills. Do not change defaults to enable live trading.
2. **Live trading is gated.** `TRADING_MODE=live` requires `LIVE_TRADING_ACK` to equal the constant `LIVE_TRADING_ACK` in `backend/config.py` (`I-UNDERSTAND-LIVE-TRADING-RISK`). Do not weaken, bypass, or hardcode around this check.
3. **Do not place real orders** (Kite REST or otherwise) from tests, scripts, or experiments. Tests must stay I/O-free.
4. **Keep the risk limits intact.** The daily loss cap, max open positions, margin utilisation cap, and the config validation rules (for example `TARGET_PCT > STOP_LOSS_PCT`, `RISK_PER_TRADE_PCT <= MAX_DAILY_LOSS_PCT`) are deliberate. If a change would relax them, call it out explicitly.
5. **Never commit secrets.** `.env`, API keys, Kite access tokens, and `logs/` stay out of git.

## Conventions

- Execution logic (`orb_strategy`, `risk_manager`, `watchlist`, `news_scraper.dedupe`, `llm_analyzer.parse_llm_response`, `PaperOrderRouter`) is pure and I/O-free. Keep it that way, and cover it with unit tests.
- Broker, network, and database code sits behind protocols or thin clients. The engine is decoupled from the broker through `OrderRouter`.
- Use the existing loguru logger and the trade audit trail for anything that affects orders or positions.
- To add a news source, append its URL to `NEWS_FEED_URLS` (or add a client under `ingestion/`). To add an LLM provider, implement `complete(system, user) -> str` and register it in `build_llm_client`.
- Schema changes currently use `create_all`. Flag any change that needs a migration; Alembic is not set up yet.
- When you add or change an env var, update `backend/config.py`, `.env.example` (keys stay blank, no values or inline comments), and the README table.

## Verification before you finish

- Backend changes: `cd backend && pytest -q` must pass. Add or update tests in `backend/tests/`.
- Frontend changes: `cd frontend && npm run build` must pass.
- Config or env changes: confirm `.env.example` still has no values.
- The network, DB, and broker paths are only exercised against real services. Say so when you could not verify them.

## Known gaps

- No backtester yet. The ORB edge is unmeasured.
- The README test count is out of date. Trust `pytest -q`.
- Pytest config lives in `backend/pyproject.toml`, so run pytest from `backend/`, not from the repo root.
