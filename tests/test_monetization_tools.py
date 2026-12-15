"""Tests: App Store page parser, competitor pricing, benchmarks, scorecard."""
import json

import pandas as pd
import pytest

from src.analysis.benchmarks import ALL, unit_economics
from src.analysis.pricing import _hiked, category_pricing, plan_style
from src.analysis.scorecard import GREEN, RED, LADDER, build_scorecard, suggest_price
from src.pipeline.pricing_scan import summarize
from src.scraper.store_page import classify_period, parse_price, parse_store_page


def _page(payload) -> str:
    return ('<html><script type="application/json" id="serialized-server-data">'
            + json.dumps(payload) + "</script></html>")


MAIN = 111
PAYLOAD = {"data": [{"shelves": [
    {"$kind": "Ratings", "productId": MAIN, "ratingAverage": 4.1,
     "totalNumberOfRatings": 1000, "ratingCounts": [600, 200, 50, 50, 100]},
    {"$kind": "Badge", "type": "chartPosition", "content": {"position": "12"},
     "caption": "Productivity"},
    {"$kind": "Annotation", "title": "In-App Purchases", "summary": "Yes", "items": [
        {"$kind": "textPair", "leadingText": "Pro Weekly", "trailingText": "$4.99"},
        {"$kind": "textPair", "leadingText": "Pro Annual", "trailingText": "$39.99"},
        {"$kind": "textPair", "leadingText": "Lifetime", "trailingText": "$99.99"},
        {"$kind": "textPair", "leadingText": "500 Coins", "trailingText": "$999.99"},
    ]},
    # similar-app lockup later in the page must NOT override the main product
    {"$kind": "Ratings", "productId": 222, "ratingCounts": [1, 1, 1, 1, 1]},
    {"$kind": "Annotation", "title": "In-App Purchases", "summary": "Yes",
     "items": [{"leadingText": "Other", "trailingText": "$1.99"}]},
]}]}


def test_parse_store_page_main_product_only():
    d = parse_store_page(_page(PAYLOAD), MAIN)
    assert d.ok and d.has_iap
    assert d.rating_counts == [600, 200, 50, 50, 100]
    assert d.low_star_share == pytest.approx(0.15)
    assert d.chart_position == 12 and d.chart_caption == "Productivity"
    assert [i.name for i in d.iap] == ["Pro Weekly", "Pro Annual", "Lifetime", "500 Coins"]
    assert [i.period for i in d.iap] == ["week", "year", "lifetime", "consumable"]


def test_parse_store_page_missing_or_no_iap():
    assert not parse_store_page("<html></html>", 1).ok
    d = parse_store_page(_page({"x": [{"$kind": "Ratings", "productId": 5,
                                       "ratingCounts": [1, 0, 0, 0, 0]}]}), 5)
    assert d.ok and d.has_iap is False and d.iap == []


@pytest.mark.parametrize("txt,val", [
    ("$79.99", 79.99), ("79,99 zł", 79.99), ("1.299,00 €", 1299.0),
    ("$1,299.99", 1299.99), ("Free", None), ("¥1,200", 1200.0)])
def test_parse_price(txt, val):
    assert parse_price(txt) == val


def test_classify_period():
    assert classify_period("Premium - 1 Year") == "year"
    assert classify_period("Monthly Ad Free Subscription") == "month"
    assert classify_period("Calm Premium") is None


def test_summarize_ignores_consumables_and_caps():
    d = parse_store_page(_page(PAYLOAD), MAIN)
    s = summarize(d)
    assert s["min_price"] == 4.99 and s["max_price"] == 99.99
    assert s["has_weekly"] and s["has_lifetime"]


def test_plan_style_and_hike():
    rec = {"has_iap": True, "has_weekly": True, "has_lifetime": False,
           "min_price": 4.99, "max_price": 39.99,
           "iap_items": [{"period": "week"}, {"period": "year"}]}
    assert "tygodniowy" in plan_style(rec)
    assert plan_style({"has_iap": False}) == "bez zakupów w apce"
    assert plan_style({"has_iap": True, "iap_items": [{"period": "consumable"}]}) \
        .startswith("monety")
    assert _hiked({"max_price": 40, "min_price": 5}, {"max_price": 50, "min_price": 5})
    assert not _hiked({"max_price": 40, "min_price": 5}, {"max_price": 40, "min_price": 5})


def test_category_pricing_medians():
    df = pd.DataFrame([
        {"has_iap": True, "min_price": 5.0, "max_price": 40.0, "has_weekly": True,
         "has_lifetime": False, "low_star_share": 0.1, "price_hike": True},
        {"has_iap": True, "min_price": 9.0, "max_price": 60.0, "has_weekly": False,
         "has_lifetime": True, "low_star_share": 0.02, "price_hike": False},
        {"has_iap": False, "min_price": None, "max_price": None, "has_weekly": False,
         "has_lifetime": False, "low_star_share": 0.05, "price_hike": False},
    ])
    cp = category_pricing(df)
    assert cp.n_apps == 3 and cp.iap_share == pytest.approx(2 / 3, abs=1e-3)
    assert cp.entry_price_median == 7.0 and cp.top_price_median == 50.0
    assert cp.weekly_share == 0.5 and cp.hikes == 1
    assert not category_pricing(pd.DataFrame()).has_data


def test_unit_economics_known_and_fallback():
    hf = unit_economics(6013)
    assert hf.cpi == 3.77 and hf.rpi_y1 == 1.21 and hf.verdict == "nie zwraca się"
    assert hf.mrr_at(1000) == 1210
    fin = unit_economics(6015)
    assert "rpi_y1" in fin.fallback_fields and fin.rpi_y1 == ALL["rpi_y1"]
    unknown = unit_economics(None)
    assert unknown.cpi == ALL["asa_cpi"]


def _card(**kw):
    base = dict(category="X", demand=0.8, median_ratings=50_000, grossing_share=0.6,
                contestability=0.5, mega=0, strong=2, money_pain_share=0.15,
                unmet_share=0.1, pricing=category_pricing(pd.DataFrame()),
                econ=unit_economics(6002))
    base.update(kw)
    return build_scorecard(**base)


def test_scorecard_verdicts():
    good = _card()
    assert good.verdict == "TESTUJ" and good.score >= 7
    assert {c.key for c in good.checks} == {"demand", "money", "pain", "entry", "ads"}
    no_money = _card(grossing_share=0.05)
    assert no_money.verdict == "ODPUŚĆ" and no_money.blockers
    giants = _card(mega=3)
    assert next(c for c in giants.checks if c.key == "entry").status == RED
    assert giants.verdict == "OSTROŻNIE"
    assert next(c for c in good.checks if c.key == "demand").status == GREEN


def test_suggest_price_respects_review_ceiling():
    econ = unit_economics(6013)
    yearly, monthly, note = suggest_price(category_pricing(pd.DataFrame()), econ, 5.0)
    assert yearly == pytest.approx(38.99)  # 39.94 market median -> .99 ending
    assert monthly <= 5.0 and "recenzje" in note


def test_ladder_is_ordered():
    assert [s.n for s in LADDER] == list(range(1, len(LADDER) + 1))
    assert all(s.go and s.trap for s in LADDER)


def test_normalize_db_url_maps_to_installed_driver(monkeypatch):
    import importlib.util
    from src.config import normalize_db_url

    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a: None if name == "psycopg" else real(name, *a))
    tail = "u:p@h:5432/db?sslmode=require"
    assert normalize_db_url(f"postgresql+psycopg://{tail}") == f"postgresql+psycopg2://{tail}"
    assert normalize_db_url(f"postgres://{tail}") == f"postgresql+psycopg2://{tail}"
    assert normalize_db_url(f"postgresql://{tail}") == f"postgresql+psycopg2://{tail}"
    assert normalize_db_url(f"postgresql+psycopg2://{tail}") == f"postgresql+psycopg2://{tail}"
    assert normalize_db_url("sqlite:///x.db") == "sqlite:///x.db"
