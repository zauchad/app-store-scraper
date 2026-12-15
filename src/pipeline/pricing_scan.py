"""Competitor pricing scan: fetch App Store product pages for tracked apps.

    python run.py pricing                  # stale apps only (default: >7 days old)
    python run.py pricing --limit 50       # cap the number of page fetches
    python run.py pricing --max-age-days 0 # refresh everything

Polite by design: only apps already in our charts, one request every
PRICING_DELAY_SECONDS, and each app is refreshed at most once per week. With
~400 tracked apps that is ~60 page fetches per daily run.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import requests
from sqlalchemy import func, select

from src.db.models import AppPricing, AppSnapshot
from src.db.session import init_db, session_scope
from src.logging_config import get_logger
from src.scraper.store_page import StorePageData, fetch_store_page

logger = get_logger(__name__)

PRICING_DELAY_SECONDS = 1.5
DEFAULT_MAX_AGE_DAYS = 7
# Prices above this are almost always consumable bundles or B2B seats; they
# would distort the "top plan" price used for niche comparisons.
PLAN_PRICE_CAP = 400.0


def summarize(page: StorePageData) -> Dict:
    prices = [i.price for i in page.iap
              if i.price is not None and i.period != "consumable" and i.price <= PLAN_PRICE_CAP]
    return {
        "min_price": min(prices) if prices else None,
        "max_price": max(prices) if prices else None,
        "has_weekly": any(i.period == "week" for i in page.iap),
        "has_lifetime": any(i.period == "lifetime" for i in page.iap),
    }


def _apps_to_refresh(country: str, max_age_days: int, limit: Optional[int]) -> List[int]:
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    with session_scope() as s:
        tracked = {r[0] for r in s.execute(
            select(AppSnapshot.app_id).where(AppSnapshot.country == country).distinct())}
        fresh = {r[0] for r in s.execute(
            select(AppPricing.app_id)
            .where(AppPricing.country == country, AppPricing.ok.is_(True))
            .group_by(AppPricing.app_id)
            .having(func.max(AppPricing.captured_at) >= cutoff))} if max_age_days > 0 else set()
    todo = sorted(tracked - fresh)
    return todo[:limit] if limit else todo


def run_pricing_scan(country: str = "us", max_age_days: int = DEFAULT_MAX_AGE_DAYS,
                     limit: Optional[int] = None,
                     delay: float = PRICING_DELAY_SECONDS) -> Dict[str, int]:
    init_db()
    cc = country.lower()
    todo = _apps_to_refresh(cc, max_age_days, limit)
    logger.info("Pricing scan (%s): %d app pages to fetch", cc.upper(), len(todo))
    counters = {"fetched": 0, "ok": 0, "with_iap": 0, "failed": 0}
    session = requests.Session()
    consecutive_fail = 0
    for i, app_id in enumerate(todo):
        if i:
            time.sleep(delay)
        page = fetch_store_page(app_id, cc, session=session)
        counters["fetched"] += 1
        if page.ok:
            counters["ok"] += 1
            consecutive_fail = 0
            if page.iap:
                counters["with_iap"] += 1
        else:
            counters["failed"] += 1
            consecutive_fail += 1
            logger.warning("Pricing %s failed: %s", app_id, page.error)
        summ = summarize(page) if page.ok else {}
        with session_scope() as s:
            s.add(AppPricing(
                app_id=app_id, country=cc, ok=page.ok, has_iap=page.has_iap,
                iap_items=[i.__dict__ for i in page.iap] if page.ok else None,
                rating_counts=page.rating_counts, low_star_share=page.low_star_share,
                chart_position=page.chart_position, chart_caption=page.chart_caption,
                error=(page.error or "")[:250] or None, **summ,
            ))
        # Back off instead of hammering if Apple starts refusing.
        if consecutive_fail >= 5:
            logger.warning("5 consecutive failures - stopping pricing scan early")
            break
    logger.info("Pricing scan done: %s", counters)
    return counters
