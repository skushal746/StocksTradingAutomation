from datetime import datetime, timedelta, timezone

from ingestion.news_scraper import apply_age_filter
from schemas import NewsItem

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
MAX_AGE = timedelta(hours=48)


def _item(title: str, published: datetime | None) -> NewsItem:
    return NewsItem(
        source="test",
        title=title,
        url=f"https://example.com/{title}",
        published_at=published,
        fetched_at=NOW,
        dedupe_key=title,
    )


def test_keeps_items_within_two_days():
    items = [_item("fresh", NOW - timedelta(hours=1)), _item("edge", NOW - timedelta(hours=47))]
    kept, discarded = apply_age_filter(items, now=NOW, max_age=MAX_AGE)
    assert [i.title for i in kept] == ["fresh", "edge"]
    assert discarded == []


def test_discards_items_older_than_two_days():
    kept, discarded = apply_age_filter([_item("old", NOW - timedelta(hours=49))], now=NOW, max_age=MAX_AGE)
    assert kept == []
    assert [(i.title, reason) for i, reason in discarded] == [("old", "older_than_max_age")]


def test_discards_undated_items():
    kept, discarded = apply_age_filter([_item("undated", None)], now=NOW, max_age=MAX_AGE)
    assert kept == []
    assert discarded[0][1] == "undated"


def test_discards_future_dated_items_but_allows_small_clock_skew():
    items = [_item("skew", NOW + timedelta(minutes=3)), _item("future", NOW + timedelta(days=1))]
    kept, discarded = apply_age_filter(items, now=NOW, max_age=MAX_AGE)
    assert [i.title for i in kept] == ["skew"]
    assert [(i.title, reason) for i, reason in discarded] == [("future", "future_dated")]
