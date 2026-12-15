"""Rising and seasonal search terms from Apple's weekly popularity history.

rising_terms(): average popularity in the last 4 weeks vs the 8 weeks before.
A term that newly entered Apple's top list counts as rising from ~45 (just
below the listed range). Seasonality needs a year of weeks: the month whose
average beats the yearly average by >= 5 points is the term's season.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
from sqlalchemy import select

from src.db.models import SearchTermPopularity
from src.db.session import session_scope

RECENT_WEEKS, BASE_WEEKS = 4, 8
UNLISTED_FLOOR = 45          # "not in the top ~500" ~ just below the listed range
SEASON_POINTS = 5.0
MONTHS_PL = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź",
             "lis", "gru"]


def load_history(country: str = "us", weeks: int = 53,
                 genre: Optional[str] = None, term: Optional[str] = None) -> pd.DataFrame:
    since = datetime.utcnow() - timedelta(weeks=weeks + 1)
    q = select(SearchTermPopularity.week, SearchTermPopularity.genre,
               SearchTermPopularity.term, SearchTermPopularity.popularity,
               SearchTermPopularity.rank_in_genre).where(
        SearchTermPopularity.country == country, SearchTermPopularity.week >= since)
    if genre:
        q = q.where(SearchTermPopularity.genre == genre)
    if term:
        q = q.where(SearchTermPopularity.term == term.lower().strip())
    with session_scope() as s:
        rows = s.execute(q).all()
    df = pd.DataFrame(rows, columns=["week", "genre", "term", "popularity", "rank"])
    if not df.empty:
        df["week"] = pd.to_datetime(df["week"])
    return df


def rising_terms(hist: pd.DataFrame, min_delta: float = 3.0) -> pd.DataFrame:
    """Per (genre, term): recent avg, base avg, delta, new entry flag, season."""
    cols = ["genre", "term", "now", "before", "delta", "new", "season", "weeks"]
    if hist.empty:
        return pd.DataFrame(columns=cols)
    weeks = sorted(hist["week"].unique())
    if len(weeks) < RECENT_WEEKS + 2:
        return pd.DataFrame(columns=cols)
    recent = set(weeks[-RECENT_WEEKS:])
    base = set(weeks[-(RECENT_WEEKS + BASE_WEEKS):-RECENT_WEEKS])
    h = hist.copy()
    h["period"] = h["week"].map(lambda w: "recent" if w in recent else
                                ("base" if w in base else "old"))
    g = h.groupby(["genre", "term"])
    now = h[h.period == "recent"].groupby(["genre", "term"])["popularity"].mean()
    before_sum = h[h.period == "base"].groupby(["genre", "term"])["popularity"].sum()
    before_cnt = h[h.period == "base"].groupby(["genre", "term"])["popularity"].count()
    out = pd.DataFrame({"now": now})
    n_base = max(1, len(base))
    # Weeks missing from the list count as just below Apple's listed range.
    bs = before_sum.reindex(out.index).fillna(0)
    bc = before_cnt.reindex(out.index).fillna(0)
    out["before"] = (bs + (n_base - bc) * UNLISTED_FLOOR) / n_base
    out["new"] = bc == 0
    out["delta"] = out["now"] - out["before"]
    out["weeks"] = g["week"].nunique().reindex(out.index)
    out = out.reset_index()
    out = out[out["delta"] >= min_delta]
    out["season"] = out.apply(lambda r: season_of(h[(h.genre == r.genre) & (h.term == r.term)]),
                              axis=1) if len(weeks) >= 40 and not out.empty else None
    return out.sort_values("delta", ascending=False)[cols].round(1)


def season_of(term_hist: pd.DataFrame) -> Optional[str]:
    """'sty' etc. when one month clearly beats the yearly average (needs ~1 year)."""
    if term_hist.empty or term_hist["week"].nunique() < 40:
        return None
    m = term_hist.groupby(term_hist["week"].dt.month)["popularity"].mean()
    if len(m) < 10:
        return None
    peak = m.idxmax()
    if m.max() - m.mean() >= SEASON_POINTS:
        return MONTHS_PL[int(peak) - 1]
    return None


def trend_lookup(country: str = "us") -> dict:
    """term -> delta (recent vs base) for every listed term, for scoring."""
    hist = load_history(country, weeks=RECENT_WEEKS + BASE_WEEKS + 1)
    if hist.empty:
        return {}
    r = rising_terms(hist, min_delta=-100)
    return {t: float(d) for t, d in zip(r["term"], r["delta"])}
