"""Weekly niche shortlist (point 2) - niche proposals without thinking up seeds.

  1. Apple's most searched terms per category (latest stored week, see
     src/pipeline/term_trends.py), ranked by popularity + recent growth.
  2. Brand / navigational terms removed (cached App Store check).
  3. Each remaining "head" term is expanded into long-tail terms with the
     search-term finder (autocomplete + top-10 competition + Apple popularity).
  4. The best long-tail terms are scored:
        score = opportunity x (0.6 + 0.4 x money) x trend factor x Android bonus
     money  = share of the term's top apps that charge (in-app purchases from the
              pricing scan) or sit in top-grossing; unknown -> 0.5
     trend  = recent vs earlier popularity of the term (or its head term)
     Android bonus = big Google Play demand while iOS leaders are small.
  5. Stored in niche_candidates; shown on the "Trendy i nisze" page and in the
     weekly digest.

Time-bounded (budget_s) so it always fits the CI job; unfinished heads simply
wait for the next run.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

from sqlalchemy import delete, select

from src.analysis.brands import COMMON, big_developer_words, check_terms
from src.analysis.keyword_finder import find_terms
from src.analysis.term_trends import MONTHS_PL, load_history, rising_terms, season_of
from src.config import settings
from src.db.models import AppPricing, AppSnapshot, NicheCandidate
from src.db.session import init_db, session_scope
from src.logging_config import get_logger
from src.scraper import google_play
from src.scraper.apple_ads import APPLE_TO_GENRE_ID

logger = get_logger(__name__)

PER_GENRE = 6               # head terms per category (diversity)
GAMES_CAP = 2               # games are rarely solo-developer niches
TERMS_PER_HEAD = 2
MIN_POP, MAX_POP = 50, 82   # >82 is almost always a giant brand / generic utility
MIN_SPREAD = 3              # descriptive: >= 3 of the top-10 app names use the words
SKIP_GENRES = {"NEW_PUBLICATION"}
NOT_A_JOB = {"video", "photo", "music", "text", "chat", "card", "bank", "mobile", "online",
             "game", "games", "tv", "phone", "call", "map", "maps", "news", "radio", "ai",
             "pay", "cash", "credit", "home", "car", "star", "sun", "moon", "sky", "night",
             "face", "best", "bright", "down", "four", "little", "mega", "pizza", "bath",
             "angel", "american", "express", "capital", "insight", "ladder", "character",
             "discovery", "epic", "planet", "brave", "calm", "fetch", "kick", "grab",
             "word", "match", "block", "bubble", "remote", "email", "mail", "time"}
DESCRIPTIVE = ((COMMON - NOT_A_JOB) | {
    "counter", "log", "journal", "diary", "manager", "organizer", "reminder", "monitor",
    "checker", "finder", "generator", "converter", "recorder", "reader", "viewer",
    "builder", "coach", "trainer", "tutor", "guide", "assistant", "planner", "list",
    "budgeting", "savings", "receipt", "estimate", "schedule", "shift", "booking",
    "fasting", "diet", "meal", "macro", "protein", "steps", "pedometer", "ovulation",
    "baby", "toddler", "pet", "dog", "cat", "garden", "plant", "identifier", "scan",
    "id", "edit", "editor", "filter", "collage", "resume", "cv", "lesson", "flashcards",
    "quiz", "test", "exam", "prep", "practice", "learning", "kids", "tracker", "maker",
})
# Crowded / trust-heavy markets and device-maker companion apps: not niches a
# solo developer can win.
SKIP_WORDS = {"vpn", "hp", "epson", "canon", "brother", "samsung", "lg", "sony", "roku",
              "printer", "login", "casino", "betting"}
HOLIDAY_WORDS = {"christmas", "xmas", "santa", "elf", "advent", "halloween", "easter",
                 "thanksgiving", "valentine", "valentines"}
SEASON_FACTOR = 0.5


def money_for(app_ids: Iterable[int], country: str = "us") -> Optional[float]:
    """Share of apps that charge (IAP) or sit in top-grossing; None = unknown."""
    ids = [int(i) for i in app_ids if i]
    if not ids:
        return None
    since = datetime.utcnow() - timedelta(days=45)
    with session_scope() as s:
        iap = dict(s.execute(select(AppPricing.app_id, AppPricing.has_iap).where(
            AppPricing.app_id.in_(ids), AppPricing.country == country,
            AppPricing.ok.is_(True)).order_by(AppPricing.captured_at)).all())
        gross = set(s.execute(select(AppSnapshot.app_id).where(
            AppSnapshot.app_id.in_(ids), AppSnapshot.country == country,
            AppSnapshot.in_grossing_chart.is_(True),
            AppSnapshot.captured_at >= since)).scalars().all())
    known = [i for i in ids if i in iap or i in gross]
    if not known:
        return None
    return round(sum(1 for i in known if iap.get(i) or i in gross) / len(known), 2)


def trend_factor(delta: Optional[float]) -> float:
    if delta is None:
        return 1.0
    return 1.0 + max(-0.3, min(0.5, delta / 30.0))


def score(opportunity: float, money: Optional[float], delta: Optional[float],
          gap: Optional[bool]) -> float:
    m = 0.5 if money is None else money
    s = opportunity * (0.6 + 0.4 * m) * trend_factor(delta)
    if gap:
        s *= 1.15
    return round(s, 1)


def is_seasonal(term: str, season: Optional[str] = None) -> bool:
    return bool(season) or bool(set(term.split()) & HOLIDAY_WORDS)


def usable_term(term: str) -> bool:
    """No skipped markets, no model numbers ("gateway g2", "hpsmart")."""
    ws = term.split()
    return not (set(ws) & SKIP_WORDS) and not any(
        any(c.isdigit() for c in w) and any(c.isalpha() for c in w) for w in ws) \
        and not any(w.startswith("hp") and w not in ("hp",) for w in ws)


def pick_heads(latest, deltas: Dict[tuple, float], n: int) -> List[dict]:
    """Head-term candidates: mid popularity, Latin, short, diversified by genre."""
    rows = []
    for r in latest.itertuples():
        words = r.term.split()
        if (len(words) == 2 and words[1] in ("app", "login")) or \
                not (MIN_POP <= r.popularity <= MAX_POP) or len(words) > 4 \
                or r.genre in SKIP_GENRES or any(ch.isdigit() for ch in r.term) \
                or not usable_term(r.term):
            continue
        d = deltas.get((r.genre, r.term))
        # Terms with a job word ("tracker", "calorie", "scanner") are far more
        # likely to be niches than brand names: check them first.
        descriptive = any(w in DESCRIPTIVE for w in words)
        rows.append({"genre": r.genre, "term": r.term, "popularity": int(r.popularity),
                     "delta": d, "priority": r.popularity + max(min(d or 0, 10), 0)
                     + (25 if descriptive else 0) + (5 if len(words) >= 2 else 0)})
    rows.sort(key=lambda x: -x["priority"])
    per: Dict[str, int] = {}
    out = []
    for x in rows:
        cap = GAMES_CAP if x["genre"] == "GAMES" else PER_GENRE
        if per.get(x["genre"], 0) >= cap * 4:     # 4x over-sample before brand filter
            continue
        per[x["genre"]] = per.get(x["genre"], 0) + 1
        out.append(x)
    return out[: n * 4]


def build_shortlist(country: str = "us", max_heads: Optional[int] = None,
                    budget_s: float = 1500.0, force: bool = False,
                    use_play: bool = True, search_per_min: float = 12.0) -> int:
    from src.scraper.itunes_client import set_search_rate

    init_db()
    set_search_rate(search_per_min)
    t0 = time.time()
    deadline = t0 + budget_s
    max_heads = max_heads or settings.shortlist_heads
    hist = load_history(country, weeks=13)
    if hist.empty:
        logger.warning("No Apple popularity history for %s - run term-trends first", country)
        return 0
    week = hist["week"].max()
    wk = week.to_pydatetime()
    with session_scope() as s:
        if force:
            s.execute(delete(NicheCandidate).where(NicheCandidate.country == country,
                                                   NicheCandidate.run_week == wk))
        done_heads = set(s.execute(select(NicheCandidate.head_term).where(
            NicheCandidate.country == country, NicheCandidate.run_week == wk)).scalars().all())
    # Incremental: every daily run continues this week's list where the last
    # one stopped (Apple's search API allows only ~20 calls/min).
    rising = rising_terms(hist, min_delta=-100)
    deltas = {(g, t): float(d) for g, t, d in zip(rising["genre"], rising["term"], rising["delta"])}
    latest = hist[hist["week"] == week]
    big = big_developer_words()
    pool = [p for p in pick_heads(latest, deltas, max_heads + len(done_heads))
            if not (set(p["term"].split()) & big)]
    brands = check_terms(country, [p["term"] for p in pool], max_checks=len(pool),
                         deadline=t0 + budget_s * 0.35)
    per: Dict[str, int] = {}
    for h in done_heads:
        g = next((p["genre"] for p in pool if p["term"] == h), None)
        if g:
            per[g] = per.get(g, 0) + 1
    heads = []
    for p in pool:
        if p["term"] in done_heads:
            continue
        branded, spread = brands.get(p["term"], (True, 0))   # unchecked -> skip
        if branded or spread < MIN_SPREAD:
            continue
        cap = GAMES_CAP if p["genre"] == "GAMES" else PER_GENRE
        if per.get(p["genre"], 0) >= cap:
            continue
        per[p["genre"]] = per.get(p["genre"], 0) + 1
        heads.append(p)
        if len(heads) >= max_heads:
            break
    logger.info("Shortlist %s: %d head terms after brand filter (pool %d)",
                country, len(heads), len(pool))

    term_delta = {t: d for (g, t), d in deltas.items()}
    rows: List[NicheCandidate] = []
    for h in heads:
        if time.time() > deadline:
            logger.warning("Shortlist: time budget reached after %d heads", len(rows))
            break
        try:
            res = find_terms(h["term"], country=country, max_evaluated=6,
                             genre_id=APPLE_TO_GENRE_ID.get(h["genre"]))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Shortlist finder failed %r: %s", h["term"], exc)
            continue
        good = [t for t in res.terms if not t.branded and t.top_apps
                and usable_term(t.term)][:TERMS_PER_HEAD]
        season = season_of(load_history(country, weeks=53, term=h["term"]))
        for i, t in enumerate(good):
            ids = [a.get("app_id") for a in t.top_apps]
            money = money_for(ids, country)
            delta = term_delta.get(t.term, h["delta"])
            play = gap = None
            if use_play and i == 0 and time.time() < deadline:
                play = google_play.search_term(t.term, country=country, n=5)
                gap = google_play.android_gap(play, t.leader_ratings)
            seasonal = is_seasonal(t.term, season)
            # A seasonal peak is not growth: no trend bonus, and half the score.
            sc = score(t.opportunity, money, None if seasonal else delta, gap)
            why = [t.why]
            if seasonal:
                sc = round(sc * SEASON_FACTOR, 1)
                why.append("sezonowa" + (f" (szczyt: {season})" if season in MONTHS_PL else ""))
            if money is not None:
                why.append(f"{money:.0%} konkurentów zarabia (IAP / top-grossing)")
            if delta and delta >= 3:
                why.append(f"popularność rośnie (+{delta:.0f} pkt)")
            if gap:
                why.append("duży popyt na Androidzie, słabi liderzy na iOS")
            rows.append(NicheCandidate(
                run_week=week.to_pydatetime(), country=country, genre=h["genre"],
                head_term=h["term"], term=t.term, score=sc, opportunity=t.opportunity,
                popularity=t.popularity, apple_popularity=t.apple_popularity,
                head_popularity=h["popularity"], trend_delta=delta, money=money,
                difficulty=round(t.difficulty, 2),
                play_top_installs=play.top_installs if play and play.apps else None,
                play_median_installs=play.median_installs if play and play.apps else None,
                android_gap=gap, why="; ".join(why),
                details={"top_apps": t.top_apps[:5], "status": t.status,
                         "play_apps": [{"name": a.name, "installs": a.installs,
                                        "label": a.installs_label, "rating": a.rating,
                                        "iap": a.has_iap, "url": a.url}
                                       for a in (play.apps if play else [])]}))
    if rows:
        with session_scope() as s:
            s.add_all(rows)
    logger.info("Shortlist %s: %d candidates in %.0fs", country, len(rows), time.time() - t0)
    return len(rows)


def latest_shortlist(country: str = "us", limit: int = 100):
    import pandas as pd

    with session_scope() as s:
        week = s.execute(select(NicheCandidate.run_week).where(
            NicheCandidate.country == country).order_by(
            NicheCandidate.run_week.desc()).limit(1)).scalar()
        if week is None:
            return pd.DataFrame(), None
        rows = s.execute(select(NicheCandidate).where(
            NicheCandidate.country == country, NicheCandidate.run_week == week).order_by(
            NicheCandidate.score.desc())).scalars().all()
        data = [{c.name: getattr(r, c.name) for c in NicheCandidate.__table__.columns}
                for r in rows]
    df = pd.DataFrame(data)
    # Overlapping runs can store a term twice; rows saved before a filter was
    # added are screened again here.
    df = df[df["term"].map(usable_term)]
    unmarked = df["term"].map(is_seasonal) & ~df["why"].fillna("").str.contains("sezonowa")
    df.loc[unmarked, "score"] = (df.loc[unmarked, "score"] * SEASON_FACTOR).round(1)
    df = df.sort_values("score", ascending=False).drop_duplicates("term")
    return df.head(limit).reset_index(drop=True), week
