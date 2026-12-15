"""Competitor momentum from daily snapshots (point 5).

Needs weeks of daily scans (the CI job); every function returns an empty frame
when there is not enough history yet, never a fake zero.

  * rating_velocity(): new ratings per day in the last 14 days vs the 14 before
    -> "rising" (growing usage) or "stalling" competitors.
  * stale_earners(): apps still in top-grossing whose last update is > 1 year
    old - paying users, neglected product: the classic opening.
  * price hikes come from src/analysis/pricing.latest_pricing_df (price_hike).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
from sqlalchemy import select

from src.db.models import App, AppSnapshot
from src.db.session import session_scope

WINDOW_DAYS = 14
STALE_DAYS = 365


def _snapshots(country: str, days: int, genre_id: Optional[int] = None) -> pd.DataFrame:
    since = datetime.utcnow() - timedelta(days=days)
    q = select(AppSnapshot.app_id, AppSnapshot.genre_id, AppSnapshot.captured_at,
               AppSnapshot.rating_count, AppSnapshot.rank, AppSnapshot.chart_type,
               AppSnapshot.in_grossing_chart, AppSnapshot.current_version_release_date,
               AppSnapshot.rating_avg, App.name, App.developer, App.url).join(
        App, App.id == AppSnapshot.app_id).where(
        AppSnapshot.country == country, AppSnapshot.captured_at >= since)
    if genre_id:
        q = q.where(AppSnapshot.genre_id == genre_id)
    with session_scope() as s:
        rows = s.execute(q).all()
    cols = ["app_id", "genre_id", "captured_at", "rating_count", "rank", "chart_type",
            "in_grossing", "updated", "rating", "name", "developer", "url"]
    df = pd.DataFrame(rows, columns=cols)
    if not df.empty:
        df["captured_at"] = pd.to_datetime(df["captured_at"])
    return df


def rating_velocity(snaps: pd.DataFrame, now: Optional[datetime] = None,
                    window: int = WINDOW_DAYS) -> pd.DataFrame:
    """Per app: ratings/day now vs before, growth ratio, label."""
    cols = ["app_id", "name", "developer", "genre_id", "ratings", "per_day_now",
            "per_day_before", "change", "label", "url"]
    if snaps.empty:
        return pd.DataFrame(columns=cols)
    now = pd.Timestamp(now or snaps["captured_at"].max())
    t1, t0 = now - pd.Timedelta(days=window), now - pd.Timedelta(days=2 * window)
    out = []
    for app_id, g in snaps.dropna(subset=["rating_count"]).groupby("app_id"):
        g = g.sort_values("captured_at")

        def at(ts):
            prev = g[g["captured_at"] <= ts + pd.Timedelta(days=1)]
            return None if prev.empty else prev.iloc[-1]
        last, mid, first = g.iloc[-1], at(t1), at(t0)
        if mid is None or first is None or (last["captured_at"] - mid["captured_at"]).days < window - 3 \
                or (mid["captured_at"] - first["captured_at"]).days < window - 3:
            continue
        d_now = (last["captured_at"] - mid["captured_at"]).days or 1
        d_bef = (mid["captured_at"] - first["captured_at"]).days or 1
        v_now = max(0.0, (last["rating_count"] - mid["rating_count"]) / d_now)
        v_bef = max(0.0, (mid["rating_count"] - first["rating_count"]) / d_bef)
        if v_now < 1 and v_bef < 1:
            continue
        change = (v_now - v_bef) / max(v_bef, 1.0)
        label = "🚀 rośnie" if change >= 0.3 else ("🧊 hamuje" if change <= -0.3 else "→ stabilnie")
        out.append({"app_id": app_id, "name": last["name"], "developer": last["developer"],
                    "genre_id": last["genre_id"], "ratings": int(last["rating_count"]),
                    "per_day_now": round(v_now, 1), "per_day_before": round(v_bef, 1),
                    "change": round(change, 2), "label": label, "url": last["url"]})
    df = pd.DataFrame(out, columns=cols)
    return df.sort_values("change", ascending=False) if not df.empty else df


def stale_earners(snaps: pd.DataFrame, now: Optional[datetime] = None) -> pd.DataFrame:
    """Apps in top-grossing (latest scan) not updated for over a year."""
    cols = ["name", "developer", "genre_id", "rank", "days_since_update", "rating",
            "ratings", "url"]
    if snaps.empty:
        return pd.DataFrame(columns=cols)
    now = pd.Timestamp(now or snaps["captured_at"].max())
    latest = snaps.sort_values("captured_at").groupby("app_id").tail(1)
    latest = latest[(latest["in_grossing"] == True) & latest["updated"].notna()]  # noqa: E712
    if latest.empty:
        return pd.DataFrame(columns=cols)
    days = (now - pd.to_datetime(latest["updated"])).dt.days
    latest = latest.assign(days_since_update=days)
    latest = latest[latest["days_since_update"] > STALE_DAYS]
    latest = latest.assign(
        rank=latest["rank"].where(latest["chart_type"] == "topgrossingapplications"),
        ratings=latest["rating_count"])
    return latest.sort_values("days_since_update", ascending=False)[cols]


def load(country: str = "us", genre_id: Optional[int] = None) -> pd.DataFrame:
    return _snapshots(country, days=3 * WINDOW_DAYS + 3, genre_id=genre_id)
