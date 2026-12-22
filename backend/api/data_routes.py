"""Read-only endpoints for the news, the watchlist and the trades. Each one requires a login."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Query, Request
from loguru import logger
from pydantic import BaseModel, ConfigDict

from auth.routes import CurrentUser, SessionDep
from config import MARKET_TZ, get_settings
from db import repository as repo
from main import _ingest_news

router = APIRouter(tags=["data"])


class RefreshOut(BaseModel):
    fetched: int
    kept: int
    inserted: int
    discarded: int


class DeleteNewsOut(BaseModel):
    deleted: int


class NewsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    source: str
    title: str
    url: str
    summary: str
    ticker: str | None
    sentiment_score: float | None
    directional_bias: str | None
    catalyst_type: str | None
    is_material: bool
    rationale: str | None


class WatchlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    trade_date: date
    rank: int
    ticker: str
    bias: str
    catalyst_type: str
    target_confidence: float
    supporting_headlines: int
    generated_at: datetime | None


class TradeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: str
    trade_date: date
    mode: str
    ticker: str
    side: str
    quantity: int
    entry_price: float | None
    exit_price: float | None
    stop_loss: float
    take_profit: float
    pnl: float | None
    status: str


def _today() -> date:
    return datetime.now(MARKET_TZ).date()


@router.get("/news", response_model=list[NewsOut])
async def news(
    _: CurrentUser,
    session: SessionDep,
    limit: int = Query(50, ge=1, le=500),
    material_only: bool = False,
) -> list:
    return await repo.list_news(session, limit=limit, material_only=material_only)


@router.post("/news/refresh", response_model=RefreshOut)
async def refresh_news(request: Request, user: CurrentUser) -> RefreshOut:
    """Fetch all news sources now, using the same pipeline and age filter as the scheduled scrape."""
    logger.info("news.refresh_requested", user_id=user.id)
    summary = await _ingest_news(get_settings(), request.app.state.session_factory)
    return RefreshOut(
        fetched=summary.fetched,
        kept=summary.kept,
        inserted=summary.inserted,
        discarded=summary.discarded,
    )


@router.delete("/news", response_model=DeleteNewsOut)
async def delete_all_news(user: CurrentUser, session: SessionDep) -> DeleteNewsOut:
    """Delete every stored headline. Watchlists and trades are not touched."""
    deleted = await repo.delete_all_news(session)
    await session.commit()
    logger.info("news.deleted_all", user_id=user.id, deleted=deleted)
    return DeleteNewsOut(deleted=deleted)


@router.get("/watchlist", response_model=list[WatchlistOut])
async def watchlist(_: CurrentUser, session: SessionDep, trade_date: date | None = None) -> list:
    return await repo.load_watchlist(session, trade_date or _today())


@router.get("/trades", response_model=list[TradeOut])
async def trades(_: CurrentUser, session: SessionDep, trade_date: date | None = None) -> list:
    return await repo.list_trades(session, trade_date or _today())
