"""Collect Apple's weekly search-term popularity into the DB (backfill + weekly).

One query per Apple genre and country covers several weeks (paginated), so the
first run backfills the whole window in a few minutes and later runs only add
the newest week. Old weeks beyond the window are deleted to keep the DB small.

Window per country: TREND_COUNTRIES, e.g. "us:53,gb:13,de:13" (weeks). The US
gets a full year so seasonality ("peaks in January") is visible.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, func, select

from src.config import settings
from src.db.models import SearchTermPopularity
from src.db.session import init_db, session_scope
from src.logging_config import get_logger
from src.scraper.apple_ads import APPLE_GENRES, get_client, last_full_week

logger = get_logger(__name__)

CHUNK_WEEKS = 8


def parse_spec(spec: str) -> List[Tuple[str, int]]:
    out = []
    for part in (spec or "").split(","):
        part = part.strip().lower()
        if not part:
            continue
        cc, _, weeks = part.partition(":")
        out.append((cc, max(1, int(weeks or 13))))
    return out


def _is_latin(term: str) -> bool:
    return all(ord(c) < 0x250 for c in term)


def _stored_weeks(session, country: str, genre: str) -> set:
    rows = session.execute(
        select(SearchTermPopularity.week).where(
            SearchTermPopularity.country == country,
            SearchTermPopularity.genre == genre).distinct()).scalars().all()
    return {(w.date() if isinstance(w, datetime) else w) for w in rows}


def _missing_ranges(weeks_needed: List[date], have: set) -> List[Tuple[date, date]]:
    """Group missing Sundays into contiguous chunks of at most CHUNK_WEEKS."""
    missing = sorted(w for w in weeks_needed if w not in have)
    ranges: List[Tuple[date, date]] = []
    for w in missing:
        if ranges and (w - ranges[-1][1]).days == 7 and \
                ((w - ranges[-1][0]).days // 7) < CHUNK_WEEKS:
            ranges[-1] = (ranges[-1][0], w)
        else:
            ranges.append((w, w))
    return ranges


def collect(spec: Optional[str] = None, budget_s: float = 1200.0,
            client=None) -> Dict[str, int]:
    """Fill missing weeks for every country/genre in the spec. Returns rows added."""
    client = client or get_client()
    if client is None:
        logger.warning("Apple Ads not configured - skipping term trends")
        return {}
    init_db()
    t0 = time.time()
    newest, _ = last_full_week()
    added: Dict[str, int] = {}
    for country, n_weeks in parse_spec(spec or settings.trend_countries):
        weeks = [newest - timedelta(weeks=i) for i in range(n_weeks)]
        added[country] = 0
        for genre in APPLE_GENRES:
            if time.time() - t0 > budget_s:
                logger.warning("Term trends: time budget reached, continuing next run")
                return added
            with session_scope() as s:
                have = _stored_weeks(s, country, genre)
            for start, end in _missing_ranges(weeks, have):
                try:
                    rows = client.history(genre, country, start, end)
                except Exception as exc:  # noqa: BLE001 - next run retries
                    logger.warning("Apple history %s/%s %s..%s failed: %s",
                                   country, genre, start, end, exc)
                    continue
                objs, seen = [], set()
                for r in rows:
                    term = str(r.get("searchTerm") or "").strip().lower()
                    wk = str(r.get("week") or "")[:10]
                    if not term or not wk or not _is_latin(term) or len(term) > 128:
                        continue
                    key = (wk, term)
                    if key in seen:
                        continue
                    seen.add(key)
                    objs.append(SearchTermPopularity(
                        week=datetime.fromisoformat(wk), country=country, genre=genre,
                        term=term, popularity=int(r.get("searchPopularity1to100") or 0),
                        rank_in_genre=int(r.get("rankInGenre") or 0) or None))
                if objs:
                    with session_scope() as s:
                        s.add_all(objs)
                    added[country] += len(objs)
        # Retention: keep the window (+2 weeks slack).
        cutoff = datetime.combine(newest - timedelta(weeks=n_weeks + 2), datetime.min.time())
        with session_scope() as s:
            s.execute(delete(SearchTermPopularity).where(
                SearchTermPopularity.country == country,
                SearchTermPopularity.week < cutoff))
        logger.info("Term trends %s: +%d rows", country, added[country])
    return added


def latest_week(country: str = "us") -> Optional[date]:
    with session_scope() as s:
        w = s.execute(select(func.max(SearchTermPopularity.week)).where(
            SearchTermPopularity.country == country)).scalar()
    return w.date() if isinstance(w, datetime) else w


def check_rising_brands(country: str = "us", n: int = 60, budget_s: float = 300.0) -> int:
    """Brand-check the top rising terms so the UI/digest can hide brand names."""
    from src.analysis.brands import big_developer_words, check_terms
    from src.analysis.term_trends import load_history, rising_terms
    from src.scraper.itunes_client import set_search_rate

    r = rising_terms(load_history(country, weeks=13))
    if r.empty:
        return 0
    big = big_developer_words()
    terms = [t for g, t in zip(r["genre"], r["term"])
             if g not in ("GAMES", "NEW_PUBLICATION") and not (set(t.split()) & big)][:n]
    set_search_rate(12)
    done = check_terms(country, terms, max_checks=n, deadline=time.time() + budget_s)
    return len(done)
