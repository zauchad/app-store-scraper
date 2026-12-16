"""Trends, brand detection, shortlist scoring, Google Play parsing, country gaps,
revenue model and momentum (offline)."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import List, Optional

import pandas as pd
import pytest

from src.analysis import brands, momentum, revenue, term_trends
from src.pipeline import country_gaps, niche_shortlist
from src.pipeline.term_trends import _missing_ranges, parse_spec
from src.scraper import google_play


@dataclass
class A:
    name: str
    developer: str = ""
    rating_count: int = 0
    rating_avg: Optional[float] = 4.5
    language_codes: List[str] = field(default_factory=list)
    url: str = ""


# ---- term trends ----------------------------------------------------------
def _hist(rows):
    df = pd.DataFrame(rows, columns=["week", "genre", "term", "popularity", "rank"])
    df["week"] = pd.to_datetime(df["week"])
    return df


def test_rising_terms_recent_vs_base_and_new_entries():
    weeks = [datetime(2026, 9, 6) + timedelta(weeks=i) for i in range(12)]
    rows = []
    for i, w in enumerate(weeks):
        rows.append((w, "HEALTH_FITNESS", "calorie tracker", 55 if i < 8 else 65, 100))
        rows.append((w, "HEALTH_FITNESS", "steady", 60, 50))
        if i >= 8:
            rows.append((w, "HEALTH_FITNESS", "glp1 tracker", 58, 400))
    r = term_trends.rising_terms(_hist(rows))
    by = {t: x for t, x in zip(r["term"], r.to_dict("records"))}
    assert by["calorie tracker"]["delta"] == pytest.approx(10.0)
    assert by["glp1 tracker"]["new"] and by["glp1 tracker"]["before"] == 45
    assert "steady" not in by


def test_season_needs_a_year_and_a_clear_peak():
    weeks = [datetime(2025, 12, 7) + timedelta(weeks=i) for i in range(53)]
    rows = [(w, "FINANCE", "budget", 75 if w.month == 1 else 55, 10) for w in weeks]
    assert term_trends.season_of(_hist(rows)) == "sty"
    assert term_trends.season_of(_hist(rows[:20])) is None


def test_spec_and_missing_week_ranges():
    assert parse_spec("us:53, gb:13,de") == [("us", 53), ("gb", 13), ("de", 13)]
    sun = date(2026, 12, 6)
    weeks = [sun - timedelta(weeks=i) for i in range(20)]
    have = {sun, sun - timedelta(weeks=1)}
    ranges = _missing_ranges(weeks, have)
    assert ranges[0][0] == sun - timedelta(weeks=19)
    assert ranges[-1][1] == sun - timedelta(weeks=2)
    assert all((b - a).days // 7 < 8 for a, b in ranges)
    assert sum((b - a).days // 7 + 1 for a, b in ranges) == 18


# ---- brands ---------------------------------------------------------------
def test_brand_rules():
    pf = [A("Planet Fitness", "Planet Fitness Holdings", 816758), A("PF Panama", "PF", 4),
          A("Planet Fitness AU", "Perfect Gym", 2), A("Planet Fitness ZA", "PF ZA", 0)]
    assert brands.is_brand("planet fitness", pf)[0]
    tinder = [A("Tinder Dating App: Date & Chat", "Tinder LLC", 1763090),
              A("Bumble Dating App", "Bumble", 1776459), A("Hinge Dating App", "Hinge", 1151841)]
    assert brands.is_brand("tindar", tinder)[0]                 # typo of the leader
    assert brands.is_brand("tinder for friends", tinder)[0]
    uber = [A("Uber Eats: Food Delivery", "Uber Technologies, Inc.", 5_000_000),
            A("Uber Eats Orders", "Uber Technologies, Inc.", 50_000),
            A("Uber Eats Manager", "Uber Technologies, Inc.", 20_000),
            A("DoorDash", "DoorDash", 9_000_000)]
    assert brands.is_brand("uber eats", uber)[0]
    calorie = [A(n, d, c) for n, d, c in [
        ("Lose It! – Calorie Counter", "FitNow", 600_000),
        ("Calorie Counter - MyNetDiary", "MyNetDiary", 80_000),
        ("Calorie Counter by FatSecret", "FatSecret", 70_000),
        ("Cal AI - Calorie Tracker", "Viral", 200_000),
        ("Calorie Tracker - Food Log", "X", 5_000)]]
    assert not brands.is_brand("calorie tracker", calorie)[0]


# ---- shortlist ------------------------------------------------------------
def test_shortlist_score_and_head_picking():
    assert niche_shortlist.score(30, 1.0, 15, True) > niche_shortlist.score(30, 0.0, 15, False)
    assert niche_shortlist.score(30, None, None, None) == pytest.approx(30 * 0.8)
    assert niche_shortlist.trend_factor(100) == 1.5 and niche_shortlist.trend_factor(-100) == 0.7
    latest = pd.DataFrame([
        ("HEALTH_FITNESS", "calorie tracker", 67), ("HEALTH_FITNESS", "strava", 72),
        ("GAMES", "dls2027", 66), ("NEW_PUBLICATION", "news today", 60),
        ("FINANCE", "chase app", 70), ("FINANCE", "budget planner", 55),
        ("FINANCE", "mega", 95)], columns=["genre", "term", "popularity"])
    heads = niche_shortlist.pick_heads(latest, {}, 10)
    terms = [h["term"] for h in heads]
    assert terms[:2] == ["calorie tracker", "budget planner"]    # job words first
    assert "dls2027" not in terms and "news today" not in terms
    assert "chase app" not in terms and "mega" not in terms


# ---- Google Play ----------------------------------------------------------
PLAY_SEARCH = ('<a href="/store/apps/details?id=org.isoron.uhabits">x</a>'
               '<a href="/store/apps/details?id=org.isoron.uhabits">dup</a>'
               '<a href="/store/apps/details?id=com.roehl.habitkit">y</a>')
PLAY_APP = ('<script type="application/ld+json">{"name": "Habit Tracker - HabitKit", '
            '"aggregateRating": {"ratingValue": "4.568", "ratingCount": "12420"}}</script>'
            '... ["500,000+",500000,789847,"500K+"] ... In-app purchases')


def test_google_play_parsing_and_gap():
    assert google_play.parse_search(PLAY_SEARCH) == ["org.isoron.uhabits", "com.roehl.habitkit"]
    app = google_play.parse_app(PLAY_APP, "com.roehl.habitkit")
    assert app.installs == 789847 and app.installs_label == "500K+"
    assert app.rating == 4.57 and app.ratings == 12420 and app.has_iap
    s = google_play.PlaySummary("habit", [app])
    assert google_play.android_gap(s, 1_000) is False                 # < 1M on Android
    big = google_play.PlaySummary("habit", [google_play.PlayApp(
        "a", "A", 5_000_000, "5M+", 4.5, 1, True, "")])
    assert google_play.android_gap(big, 1_000) is True
    assert google_play.android_gap(big, 50_000) is False
    assert google_play.android_gap(None, 0) is None
    assert google_play.installs_label(10_500_371) == "10.5M"


# ---- country gaps ---------------------------------------------------------
def test_country_gap_localisation():
    apps = [A(f"Budget App {i}", rating_count=300, language_codes=["EN"]) for i in range(8)]
    apps += [A("Haushaltsbuch", rating_count=200, language_codes=["DE", "EN"]),
             A("Budget DE", rating_count=100, language_codes=["DE"])]
    a = country_gaps.analyse_term("budget", apps, "de")
    assert a["localized_share"] == 0.2
    de = country_gaps.gap_score(60, a["difficulty"], a["localized_share"], english=False)
    gb = country_gaps.gap_score(60, a["difficulty"], 1.0, english=True)
    assert de > gb                                 # untranslated competition = bonus
    assert country_gaps.gap_score(60, 0.0, 0.0, False) == 60.0
    assert country_gaps.gap_score(60, 0.0, 1.0, False) == pytest.approx(36.0)


# ---- revenue --------------------------------------------------------------
def test_revenue_power_law_and_country_scale():
    r10 = revenue.monthly_revenue(10, 6007)
    r100 = revenue.monthly_revenue(100, 6007)
    assert r10.mid == pytest.approx(r100.mid * 10, rel=1e-6)          # exponent 1
    assert r10.low == r10.mid / 2 and r10.high == r10.mid * 2
    assert revenue.monthly_revenue(10, 6007, "pl").mid < r10.mid / 50
    assert revenue.monthly_revenue(10, 6014).mid > r10.mid           # games share
    assert "heur." in r10.label


# ---- momentum -------------------------------------------------------------
def _snaps():
    rows = []
    now = datetime(2026, 12, 15)
    for d in range(0, 29):
        ts = now - timedelta(days=28 - d)
        rows.append((1, 6013, ts, 1000 + (d * 10 if d < 14 else 140 + (d - 14) * 40), 5,
                     "topgrossingapplications", True, datetime(2024, 1, 1), 4.2,
                     "Old Earner", "Dev", ""))
        rows.append((2, 6013, ts, 5000 + d * 5, 9, "topfreeapplications", False,
                     datetime(2026, 12, 1), 4.7, "Steady", "Dev2", ""))
    df = pd.DataFrame(rows, columns=["app_id", "genre_id", "captured_at", "rating_count",
                                     "rank", "chart_type", "in_grossing", "updated",
                                     "rating", "name", "developer", "url"])
    df["captured_at"] = pd.to_datetime(df["captured_at"])
    return df, now


def test_momentum_velocity_and_stale_earners():
    df, now = _snaps()
    v = momentum.rating_velocity(df, now=now)
    by = {r["name"]: r for r in v.to_dict("records")}
    assert by["Old Earner"]["label"].startswith("🚀")
    assert by["Steady"]["label"].startswith("→")
    s = momentum.stale_earners(df, now=now)
    assert list(s["name"]) == ["Old Earner"] and s.iloc[0]["days_since_update"] > 365
    assert momentum.rating_velocity(df.head(0)).empty


# ---- throttle -------------------------------------------------------------
def test_search_throttle_spacing(monkeypatch):
    from src.scraper import itunes_client

    t = itunes_client._SearchThrottle()
    clock = {"now": 100.0}
    sleeps = []
    monkeypatch.setattr("time.time", lambda: clock["now"])
    monkeypatch.setattr("time.sleep", lambda s: (sleeps.append(s), clock.__setitem__("now", clock["now"] + s)))
    t.wait()                                   # disabled: no sleep
    t.interval = 5.0
    t.wait(); t.wait()
    assert sleeps and sleeps[-1] == pytest.approx(5.0)


def test_init_db_retries_when_a_parallel_job_creates_the_same_table(monkeypatch):
    from sqlalchemy.exc import IntegrityError

    from src.db import session as sess

    calls = {"n": 0}

    def flaky(engine):
        calls["n"] += 1
        if calls["n"] == 1:
            raise IntegrityError("CREATE TABLE x", {}, Exception("pg_type_typname_nsp_index"))

    monkeypatch.setattr(sess.Base.metadata, "create_all", flaky)
    monkeypatch.setattr("time.sleep", lambda s: None)
    sess._create_all_with_retry(object())
    assert calls["n"] == 2


def test_shortlist_screens_holiday_vendor_and_model_terms():
    ok = niche_shortlist.usable_term
    assert ok("smart lock") and ok("budget planner")
    assert not ok("secure vpn") and not ok("smart lock gateway g2")
    assert not ok("hp smart printer app hpsmart")
    assert niche_shortlist.is_seasonal("free santa tracker")
    assert niche_shortlist.is_seasonal("budget", "sty") and not niche_shortlist.is_seasonal("budget")


def test_llm_client_uses_v1beta_and_falls_back_when_overloaded(monkeypatch):
    from types import SimpleNamespace

    from src.analysis import llm

    seen = []

    def generate_content(model, contents, config):
        seen.append(model)
        if model != llm.FALLBACK_MODEL:
            raise RuntimeError("503 UNAVAILABLE high demand")
        return SimpleNamespace(text='{"ok": true}')

    cls = next(c for c in vars(llm).values()
               if isinstance(c, type) and hasattr(c, "_call_with_retries"))
    c = cls.__new__(cls)
    c.model_name, c._clients, c._keys, c._use_thinking_config = "main", {}, ["k"], False
    opts = {}
    c._genai = SimpleNamespace(Client=lambda **kw: opts.update(kw) or SimpleNamespace())
    c._client_for(0)
    assert opts["http_options"].api_version == "v1beta"
    monkeypatch.setattr(llm, "_throttle", lambda: None)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    assert c._call_with_retries(client, "x", 2, "key#1") == {"ok": True}
    assert seen == ["main", llm.FALLBACK_MODEL]
