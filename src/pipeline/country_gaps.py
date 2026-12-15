"""Country gaps (point 4): popular search terms abroad, weak or untranslated
competition. A solo developer's cheapest entry is often the same app, localised.

Per country (GAP_COUNTRIES, Europe by default):
  1. Apple's most searched terms per category in that country (Apple Ads).
  2. Brand terms dropped (big developers from the charts + cached check).
  3. One App Store search per remaining term in that storefront:
       localized_share = top-10 apps that list the country's language
       difficulty      = ratings of the leaders + title matches (finder model)
       gap_score       = popularity x (1 - difficulty) x (0.6 + 0.4 x (1 - localized))
For English-speaking countries localisation can't be a gap (factor 0.6), so
the score rests on weak leaders only. One search per term, paced for Apple's limits.
"""
from __future__ import annotations

import time
from datetime import datetime
from statistics import median
from typing import Dict, List, Optional

from sqlalchemy import delete

from src.analysis.brands import TermBrandCheck, big_developer_words, cached, is_brand, save
from src.analysis.keyword_finder import _difficulty, words
from src.config import settings
from src.db.models import CountryGap
from src.db.session import init_db, session_scope
from src.logging_config import get_logger
from src.scraper.apple_ads import APPLE_GENRES, get_client, last_full_week

logger = get_logger(__name__)

LANG = {"gb": "EN", "us": "EN", "ie": "EN", "au": "EN", "ca": "EN", "de": "DE", "at": "DE",
        "ch": "DE", "fr": "FR", "be": "FR", "es": "ES", "mx": "ES", "it": "IT", "nl": "NL",
        "pl": "PL", "se": "SV", "no": "NB", "dk": "DA", "fi": "FI", "pt": "PT", "br": "PT",
        "cz": "CS", "jp": "JA", "kr": "KO", "tr": "TR"}
MIN_POP, MAX_POP = 45, 80


def gap_score(popularity: int, difficulty: float, localized: float, english: bool) -> float:
    """Untranslated competition is the bonus; English markets can't have it."""
    loc = 0.6 if english else 0.6 + 0.4 * (1 - localized)
    return round(popularity * (1 - difficulty) * loc, 1)


def analyse_term(term: str, apps: List, country: str) -> Optional[dict]:
    top = list(apps)[:10]
    if len(top) < 3:
        return None
    lang = LANG.get(country, "EN")
    localized = sum(1 for a in top if lang in (a.language_codes or [])) / len(top)
    counts = [int(a.rating_count or 0) for a in top]
    tw = words(term)
    title_share = sum(1 for a in top if all(w in words(a.name) for w in tw)) / len(top)
    diff = _difficulty(int(median(counts)), counts[0], title_share)
    return {"localized_share": round(localized, 2), "median_ratings": int(median(counts)),
            "difficulty": round(diff, 2),
            "top_apps": [{"name": a.name, "ratings": int(a.rating_count or 0),
                          "rating": round(a.rating_avg, 2) if a.rating_avg else None,
                          "local": lang in (a.language_codes or []), "url": a.url}
                         for a in top[:5]]}


def build_country_gaps(countries: Optional[str] = None, per_country: int = 15,
                       budget_s: float = 900.0, search_per_min: float = 12.0) -> Dict[str, int]:
    from src.scraper.itunes_client import ItunesClient, set_search_rate

    client = get_client()
    if client is None:
        logger.warning("Apple Ads not configured - skipping country gaps")
        return {}
    init_db()
    set_search_rate(search_per_min)
    t0 = time.time()
    week = datetime.combine(last_full_week()[0], datetime.min.time())
    big = big_developer_words()
    ccs = [c.strip().lower() for c in (countries or settings.gap_countries).split(",") if c.strip()]
    budget_each = budget_s / max(1, len(ccs))
    out: Dict[str, int] = {}
    for cc in ccs:
        deadline = min(t0 + budget_s, time.time() + budget_each)
        cands: Dict[str, tuple] = {}
        for genre in APPLE_GENRES:
            if genre in ("GAMES", "NEW_PUBLICATION"):
                continue
            try:
                rows = client._rows([
                    {"field": "countryOrRegion", "operator": "EQUALS", "value": cc.upper()},
                    {"field": "genre", "operator": "EQUALS", "value": genre}], page_size=500)[0]
            except Exception as exc:  # noqa: BLE001
                logger.warning("Apple top terms %s/%s failed: %s", cc, genre, exc)
                continue
            for r in rows:
                t = str(r.get("searchTerm") or "").lower().strip()
                pop = int(r.get("searchPopularity1to100") or 0)
                if not t or not (MIN_POP <= pop <= MAX_POP) or any(ch.isdigit() for ch in t) \
                        or set(t.split()) & big or len(t.split()) > 4 \
                        or (len(t.split()) == 2 and t.split()[1] in ("app", "login")):
                    continue
                cands.setdefault(t, (pop, genre))
        known = cached(cc, cands)
        ranked = sorted(cands.items(), key=lambda kv: -kv[1][0])
        itc = ItunesClient(country=cc)
        results, new_checks = [], []
        for term, (pop, genre) in ranked:
            if len(results) >= per_country or time.time() > deadline:
                break
            if known.get(term, (False, 3))[0]:
                continue
            apps = itc.search(term, limit=10)
            if not apps:
                continue
            branded, spread = is_brand(term, apps)
            new_checks.append(TermBrandCheck(country=cc, term=term, branded=branded,
                                             title_spread=spread, checked_at=datetime.utcnow(),
                                             rules_version=_rules_version()))
            if branded or spread < 2:
                continue
            a = analyse_term(term, apps, cc)
            if not a:
                continue
            results.append(CountryGap(
                run_week=week, country=cc, genre=genre, term=term, popularity=pop,
                localized_share=a["localized_share"], median_ratings=a["median_ratings"],
                difficulty=a["difficulty"],
                gap_score=gap_score(pop, a["difficulty"], a["localized_share"],
                                    LANG.get(cc) == "EN"),
                top_apps=a["top_apps"]))
        save(cc, new_checks)
        with session_scope() as s:
            if results:
                s.execute(delete(CountryGap).where(CountryGap.country == cc,
                                                   CountryGap.run_week == week,
                                                   CountryGap.term.in_([r.term for r in results])))
                s.add_all(results)
        out[cc] = len(results)
        logger.info("Country gaps %s: %d terms", cc, len(results))
        if time.time() > t0 + budget_s:
            break
    return out


def _rules_version() -> int:
    from src.analysis.brands import RULES_VERSION

    return RULES_VERSION


def latest_gaps(limit: int = 200):
    import pandas as pd
    from sqlalchemy import func, select

    with session_scope() as s:
        week = s.execute(select(func.max(CountryGap.run_week))).scalar()
        if week is None:
            return pd.DataFrame(), None
        rows = s.execute(select(CountryGap).where(CountryGap.run_week >= week)
                         .order_by(CountryGap.gap_score.desc()).limit(limit)).scalars().all()
        data = [{c.name: getattr(r, c.name) for c in CountryGap.__table__.columns} for r in rows]
    return pd.DataFrame(data), week
