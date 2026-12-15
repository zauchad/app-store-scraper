"""Top-grossing rank -> estimated monthly revenue (heuristic, point 6).

There is no current public rank-to-revenue table. The model is the standard
power law used in the literature (Garg & Telang 2013): revenue(rank) = A·rank^-b,
anchored on the last published US data point (Charles Perry, 2015: overall
top-grossing #871 made ~$700/day) and scaled by ~3x for App Store spending
growth since 2015. A category chart rank is mapped to an overall rank through
the category's approximate share of the overall top-grossing list.

Everything here is an ORDER OF MAGNITUDE: shown as a band (÷2 … ×2) and labelled
"heur.". Good for "do the top apps make $5k or $500k a month?", not for
valuations. Sources: https://marco.org/2015/01/19/the-shape-of-the-app-store
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import func, select

from src.db.models import App, AppSnapshot
from src.db.session import session_scope

ANCHOR_RANK, ANCHOR_USD_DAY = 871, 700.0
GROWTH_SINCE_2015 = 3.0
EXPONENT = 1.0
BAND = 2.0

# Approximate share of the overall US top-grossing list per category (heur.).
CATEGORY_SHARE: Dict[int, float] = {
    6014: 0.45, 6016: 0.08, 6005: 0.06, 6008: 0.05, 6013: 0.05, 6007: 0.04,
    6012: 0.04, 6017: 0.04, 6011: 0.03, 6002: 0.03, 6015: 0.02, 6018: 0.02,
    6000: 0.015, 6006: 0.01, 6003: 0.01, 6023: 0.01, 6024: 0.01, 6009: 0.01,
    6004: 0.01, 6010: 0.005, 6020: 0.005, 6001: 0.005, 6026: 0.005, 6027: 0.005,
}
DEFAULT_SHARE = 0.01
# Country App Store spend relative to the US (heur., recent public estimates).
COUNTRY_FACTOR: Dict[str, float] = {
    "us": 1.0, "jp": 0.55, "gb": 0.12, "de": 0.11, "ca": 0.08, "au": 0.07, "fr": 0.07,
    "kr": 0.15, "it": 0.04, "es": 0.04, "nl": 0.03, "br": 0.03, "se": 0.02,
    "ch": 0.03, "pl": 0.012, "mx": 0.02, "in": 0.02,
}
DEFAULT_COUNTRY = 0.03


@dataclass
class RevenueBand:
    low: float
    mid: float
    high: float

    @property
    def label(self) -> str:
        return f"≈ {_usd(self.low)}–{_usd(self.high)}/mies. (heur.)"


def _usd(v: float) -> str:
    if v >= 1_000_000:
        return f"${v / 1_000_000:.1f}M".replace(".0M", "M")
    if v >= 1_000:
        return f"${v / 1_000:.0f}k"
    return f"${v:.0f}"


def overall_rank(category_rank: int, genre_id: Optional[int]) -> float:
    share = CATEGORY_SHARE.get(int(genre_id or 0), DEFAULT_SHARE)
    return max(1.0, category_rank / share)


def monthly_revenue(category_rank: int, genre_id: Optional[int],
                    country: str = "us") -> RevenueBand:
    r = overall_rank(category_rank, genre_id)
    a = ANCHOR_USD_DAY * GROWTH_SINCE_2015 * ANCHOR_RANK ** EXPONENT
    mid = a * r ** -EXPONENT * 30 * COUNTRY_FACTOR.get(country.lower(), DEFAULT_COUNTRY)
    return RevenueBand(mid / BAND, mid, mid * BAND)


def category_revenue(genre_id: int, country: str = "us", limit: int = 50) -> pd.DataFrame:
    """Latest top-grossing apps of a category with an estimated monthly revenue."""
    with session_scope() as s:
        last = s.execute(select(func.max(AppSnapshot.captured_at)).where(
            AppSnapshot.genre_id == genre_id, AppSnapshot.country == country,
            AppSnapshot.chart_type == "topgrossingapplications")).scalar()
        if last is None:
            return pd.DataFrame()
        day = pd.Timestamp(last).normalize().to_pydatetime()
        rows = s.execute(select(App.name, App.developer, AppSnapshot.rank, App.url).join(
            App, App.id == AppSnapshot.app_id).where(
            AppSnapshot.genre_id == genre_id, AppSnapshot.country == country,
            AppSnapshot.chart_type == "topgrossingapplications",
            AppSnapshot.captured_at >= day, AppSnapshot.rank.is_not(None))
            .order_by(AppSnapshot.rank)).all()
    seen, out = set(), []
    for name, dev, rank, url in rows:
        if name in seen:
            continue
        seen.add(name)
        b = monthly_revenue(rank, genre_id, country)
        out.append({"rank": rank, "name": name, "developer": dev, "mid": b.mid,
                    "band": b.label, "url": url})
        if len(out) >= limit:
            break
    return pd.DataFrame(out)


def category_summary(genre_id: int, country: str = "us") -> Dict[str, RevenueBand]:
    """Revenue at ranks 1 / 10 / 50 of a category's top-grossing chart."""
    return {f"#{r}": monthly_revenue(r, genre_id, country) for r in (1, 10, 50)}


def ranks_table(genre_ids: List[int], country: str = "us") -> pd.DataFrame:
    rows = []
    for gid in genre_ids:
        s = category_summary(gid, country)
        rows.append({"genre_id": gid, **{k: v.mid for k, v in s.items()}})
    return pd.DataFrame(rows)
