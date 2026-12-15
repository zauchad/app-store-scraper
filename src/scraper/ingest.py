"""Ingestion: pull from Apple -> normalise -> persist to DB.

Flow per run:
  1. Ensure category rows exist (seed).
  2. For each enabled category: pull top chart(s) -> upsert apps.
  3. Batch-lookup exact rating metadata -> write one AppSnapshot per app
     (this is the time-series row that later powers momentum).
  4. Optionally pull reviews (best effort) -> upsert reviews.

Everything is idempotent and resilient: a failure in one category is logged and
skipped, never aborting the whole scan.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import App, AppSnapshot, Category, Review
from src.db.session import init_db, session_scope
from src.logging_config import get_logger
from src.scraper.categories import CATEGORY_SEEDS, get_category_seeds
from src.scraper.itunes_client import ChartEntry, ItunesClient
from src.scraper.review_providers import get_review_provider

logger = get_logger(__name__)


def ensure_categories(session: Session) -> None:
    """Upsert the seed categories (finite, known set)."""
    for seed in CATEGORY_SEEDS:
        cat = session.get(Category, seed.genre_id)
        if cat is None:
            session.add(
                Category(
                    genre_id=seed.genre_id,
                    name=seed.name,
                    is_games=seed.is_games,
                    enabled=seed.enabled,
                    base_cpi_usd=seed.base_cpi_usd,
                )
            )
        else:
            cat.name = seed.name
            cat.is_games = seed.is_games
            cat.enabled = seed.enabled
            cat.base_cpi_usd = seed.base_cpi_usd


def _upsert_app(session: Session, entry: ChartEntry) -> None:
    app = session.get(App, entry.app_id)
    if app is None:
        session.add(
            App(
                id=entry.app_id,
                name=entry.name,
                developer=entry.developer,
                genre_id=entry.genre_id,
                price=entry.price,
                currency=entry.currency,
                url=entry.url,
                icon_url=entry.icon_url,
            )
        )
    else:
        app.name = entry.name or app.name
        app.developer = entry.developer or app.developer
        if entry.genre_id:
            app.genre_id = entry.genre_id
        app.price = entry.price
        app.icon_url = entry.icon_url or app.icon_url
        app.url = entry.url or app.url


def scrape_all(fetch_reviews: bool = True, country: str | None = None) -> Dict[str, int]:
    """Run a full ingestion pass. Returns simple counters for logging/monitoring."""
    init_db()
    cc = (country or settings.store_country).lower()
    client = ItunesClient(country=cc)
    seeds = get_category_seeds(settings.excluded_genres)
    counters = {"categories": 0, "apps": 0, "snapshots": 0, "reviews": 0}
    import time

    # Reviews get a total time budget; apps not refreshed today are first in
    # line tomorrow (fresh apps are skipped), so the job stays well under 1 h.
    review_deadline = time.time() + REVIEW_BUDGET_MIN * 60

    for seed in seeds:
        try:
            counters["categories"] += 1
            _scrape_category(client, seed.genre_id,
                             fetch_reviews and time.time() < review_deadline,
                             counters, country=cc, review_deadline=review_deadline)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Category %s failed (%s): %s", seed.genre_id, cc, exc)

    logger.info("Ingestion done (%s): %s", cc, counters)
    return counters


def _scrape_category(
    client: ItunesClient,
    genre_id: int,
    fetch_reviews: bool,
    counters: Dict[str, int],
    country: str,
    review_deadline: Optional[float] = None,
) -> None:
    # Collect chart entries (dedupe across chart types, keep best rank and
    # remember WHICH chart that best rank came from). Full membership per chart
    # is kept too: free∩grossing overlap is the monetization signal.
    best_entry: Dict[int, ChartEntry] = {}
    chart_of: Dict[int, str] = {}
    membership: Dict[int, set] = {}
    for chart in settings.chart_list:
        for entry in client.top_chart(chart, genre_id, settings.top_n_apps):
            membership.setdefault(entry.app_id, set()).add(chart)
            existing = best_entry.get(entry.app_id)
            if existing is None or entry.rank < existing.rank:
                best_entry[entry.app_id] = entry
                chart_of[entry.app_id] = chart

    if not best_entry:
        return

    app_ids = list(best_entry.keys())
    metadata = client.lookup(app_ids)

    with session_scope() as session:
        ensure_categories(session)
        for app_id, entry in best_entry.items():
            _upsert_app(session, entry)
            counters["apps"] += 1
            meta = metadata.get(app_id)
            session.add(
                AppSnapshot(
                    app_id=app_id,
                    genre_id=genre_id,
                    country=country,
                    chart_type=chart_of.get(app_id, settings.chart_list[0]),
                    in_free_chart=any(
                        "free" in c for c in membership.get(app_id, set())
                    ),
                    in_grossing_chart=any(
                        "grossing" in c for c in membership.get(app_id, set())
                    ),
                    rank=entry.rank,
                    rating_avg=meta.rating_avg if meta else None,
                    rating_count=meta.rating_count if meta else None,
                    version=meta.version if meta else None,
                    rating_avg_current=meta.rating_avg_current if meta else None,
                    rating_count_current=meta.rating_count_current if meta else None,
                    current_version_release_date=(
                        meta.current_version_release_date if meta else None
                    ),
                )
            )
            counters["snapshots"] += 1
            # persist app-level metadata (description + free lookup signals)
            if meta:
                app = session.get(App, app_id)
                if app is not None:
                    if meta.description:
                        app.description = meta.description[:4000]
                    if meta.release_date:
                        app.release_date = meta.release_date
                    if meta.current_version_release_date:
                        app.current_version_release_date = (
                            meta.current_version_release_date
                        )
                    if meta.artist_id:
                        app.artist_id = meta.artist_id
                    if meta.genre_ids:
                        app.genre_ids = meta.genre_ids
                    if meta.language_codes:
                        app.language_codes = meta.language_codes
                    if meta.screenshot_count:
                        app.screenshot_count = meta.screenshot_count
                    if meta.ipad_screenshot_count:
                        app.ipad_screenshot_count = meta.ipad_screenshot_count
                    if meta.file_size_mb:
                        app.file_size_mb = meta.file_size_mb
                    if meta.minimum_os_version:
                        app.minimum_os_version = meta.minimum_os_version
                    if meta.content_rating:
                        app.content_rating = meta.content_rating
                    if meta.release_notes:
                        app.release_notes = meta.release_notes[:4000]

    if fetch_reviews:
        _scrape_reviews_for_category(app_ids, counters, deadline=review_deadline)


def _scrape_reviews_for_category(
    app_ids: List[int], counters: Dict[str, int], deadline: Optional[float] = None
) -> None:
    import time
    from concurrent.futures import ThreadPoolExecutor

    provider = get_review_provider()
    fresh = _recently_reviewed(list(dict.fromkeys(app_ids)))
    # An app can appear in several charts of the same category; fetch it once.
    todo = [a for a in dict.fromkeys(app_ids) if a not in fresh]
    logger.info("Fetching reviews via provider=%s for %d apps (%d fresh, skipped)",
                provider.name, len(todo), len(fresh))

    def _fetch(app_id: int):
        if deadline and time.time() > deadline:
            return app_id, None
        try:
            return app_id, provider.fetch(app_id, settings.max_reviews_per_app)
        except Exception as exc:  # noqa: BLE001 - one app must not kill the run
            logger.warning("Review fetch failed app=%s: %s", app_id, exc)
            return app_id, None

    with ThreadPoolExecutor(max_workers=REVIEW_WORKERS) as pool:
        fetched = list(pool.map(_fetch, todo))
    for app_id, reviews in fetched:
        if not reviews:
            continue
        # One IN query per app instead of one SELECT per review: Supabase is a
        # remote round trip, and per-review lookups made the daily job run for
        # over an hour once the review feed came back (Dec 2026).
        ids = list(dict.fromkeys(r.review_id for r in reviews))
        with session_scope() as session:
            existing = set(session.execute(
                select(Review.id).where(Review.id.in_(ids))).scalars().all())
            seen: set = set(existing)  # RSS can repeat the same review id across pages
            for r in reviews:
                if r.review_id in seen:
                    continue
                seen.add(r.review_id)
                session.add(
                    Review(
                        id=r.review_id,
                        app_id=app_id,
                        author=r.author,
                        title=r.title,
                        body=r.body,
                        rating=r.rating,
                        version=r.version,
                        review_date=r.review_date,
                    )
                )
                counters["reviews"] += 1


REVIEW_REFRESH_DAYS = 3
REVIEW_BUDGET_MIN = 20
REVIEW_WORKERS = 4


def _recently_reviewed(app_ids: List[int]) -> set:
    """Apps whose stored reviews are already fresh (newest < 3 days, >= 20 kept).

    Reviews are a slow-moving signal; refetching every app every day made the
    daily job exceed GitHub's 60-minute limit once the feed came back.
    """
    from datetime import datetime, timedelta

    from sqlalchemy import func

    if not app_ids:
        return set()
    cutoff = datetime.utcnow() - timedelta(days=REVIEW_REFRESH_DAYS)
    with session_scope() as session:
        rows = session.execute(
            select(Review.app_id, func.max(Review.review_date), func.count(Review.id))
            .where(Review.app_id.in_(app_ids)).group_by(Review.app_id)).all()
    return {a for a, newest, n in rows if newest and newest >= cutoff and n >= 20}
