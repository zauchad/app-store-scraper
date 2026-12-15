"""Competitor pricing analysis (from App Store product pages, see store_page.py).

Answers, per app and per category:
  * Does the app sell anything at all (IAP)?        -> monetisation proof
  * Entry price (cheapest plan) and top price        -> price corridor
  * Weekly / lifetime plans offered?                  -> monetisation style
  * 1-2 star share across ALL ratings                 -> dissatisfaction (full population)
  * Price hikes between fetches                       -> fresh opening

Plan periods are only labelled when the IAP NAME says so ("Annual", "Weekly");
Apple's page does not expose billing periods. A top/entry ratio >= 4 is a
strong hint of a monthly + annual pair (annual ~ 4-10x monthly).
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import select

from src.db.models import App, AppPricing
from src.db.session import session_scope

HIKE_MIN_PCT = 0.05     # >= 5% increase of top or entry price = hike


def latest_pricing_df(genre_id: Optional[int] = None, country: str = "us") -> pd.DataFrame:
    """One row per app: latest successful fetch + previous one (for hikes)."""
    with session_scope() as s:
        stmt = (select(AppPricing, App.name, App.genre_id, App.url, App.developer)
                .join(App, App.id == AppPricing.app_id)
                .where(AppPricing.country == country.lower(), AppPricing.ok.is_(True))
                .order_by(AppPricing.captured_at.desc()))
        if genre_id is not None:
            stmt = stmt.where(App.genre_id == genre_id)
        rows = s.execute(stmt).all()

    latest: Dict[int, dict] = {}
    prev: Dict[int, dict] = {}
    for p, name, gid, url, dev in rows:
        rec = {
            "app_id": p.app_id, "name": name, "genre_id": gid, "url": url,
            "developer": dev, "captured_at": p.captured_at, "has_iap": bool(p.has_iap),
            "min_price": p.min_price, "max_price": p.max_price,
            "has_weekly": bool(p.has_weekly), "has_lifetime": bool(p.has_lifetime),
            "low_star_share": p.low_star_share, "rating_counts": p.rating_counts,
            "chart_position": p.chart_position, "chart_caption": p.chart_caption,
            "iap_items": p.iap_items or [],
        }
        if p.app_id not in latest:
            latest[p.app_id] = rec
        elif p.app_id not in prev:
            prev[p.app_id] = rec

    out = []
    for aid, rec in latest.items():
        pr = prev.get(aid)
        rec["prev_max_price"] = pr["max_price"] if pr else None
        rec["prev_min_price"] = pr["min_price"] if pr else None
        rec["price_hike"] = bool(pr and _hiked(pr, rec))
        rec["price_points"] = sorted({i.get("price") for i in rec["iap_items"]
                                      if i.get("price") is not None
                                      and i.get("period") != "consumable"})
        rec["plan_style"] = plan_style(rec)
        out.append(rec)
    return pd.DataFrame(out)


def _hiked(prev: dict, cur: dict) -> bool:
    for key in ("max_price", "min_price"):
        a, b = prev.get(key), cur.get(key)
        if a and b and b >= a * (1 + HIKE_MIN_PCT):
            return True
    return False


def plan_style(rec: dict) -> str:
    """Human label for how the app charges (best effort, see module doc)."""
    if not rec.get("has_iap"):
        return "bez zakupów w apce"
    items = rec.get("iap_items") or []
    periods = {i.get("period") for i in items}
    if periods and periods <= {"consumable", None} and "consumable" in periods:
        return "monety / jednorazowe paczki"
    parts = []
    if rec.get("has_weekly"):
        parts.append("tygodniowy")
    lo, hi = rec.get("min_price"), rec.get("max_price")
    if "month" in periods or (lo and hi and hi / lo >= 4):
        parts.append("miesięczny + roczny")
    elif "year" in periods:
        parts.append("roczny")
    if rec.get("has_lifetime"):
        parts.append("lifetime")
    return ", ".join(parts) if parts else "subskrypcja / IAP (okres nieznany)"


@dataclass
class CategoryPricing:
    n_apps: int
    iap_share: Optional[float]           # share of tracked apps selling anything
    entry_price_median: Optional[float]
    top_price_median: Optional[float]
    weekly_share: Optional[float]
    lifetime_share: Optional[float]
    low_star_median: Optional[float]
    hikes: int

    @property
    def has_data(self) -> bool:
        return self.n_apps > 0


def category_pricing(df: pd.DataFrame) -> CategoryPricing:
    if df is None or df.empty:
        return CategoryPricing(0, None, None, None, None, None, None, 0)
    sell = df[df["has_iap"] & df["max_price"].notna()]

    def _med(col: pd.Series) -> Optional[float]:
        vals: List[float] = [float(v) for v in col.dropna()]
        return round(median(vals), 2) if vals else None

    return CategoryPricing(
        n_apps=len(df),
        iap_share=round(float(df["has_iap"].mean()), 4),
        entry_price_median=_med(sell["min_price"]),
        top_price_median=_med(sell["max_price"]),
        weekly_share=round(float(sell["has_weekly"].mean()), 4) if len(sell) else None,
        lifetime_share=round(float(sell["has_lifetime"].mean()), 4) if len(sell) else None,
        low_star_median=_med(df["low_star_share"]),
        hikes=int(df["price_hike"].sum()),
    )
