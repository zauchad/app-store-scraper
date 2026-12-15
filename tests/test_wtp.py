"""Willingness-to-pay mining: classification, prices, scoring, plays, DB path."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

import pytest

from src.analysis.wtp import (
    AppMeta,
    analyze_corpus,
    brand_dictionary,
    classify_review,
    cluster_wishes,
    money_proof_score,
    wilson_lower,
    wtp_score,
)


# --------------------------------------------------------------------------- #
#  Review-level classification
# --------------------------------------------------------------------------- #
def sigs(text, rating=None):
    return set(classify_review(text, rating).signals)


def test_pay_intent_detected():
    assert "pay_intent" in sigs("I would happily pay for a family plan.", 2)
    assert "pay_intent" in sigs("Take my money already!", 5)


def test_negated_pay_intent_becomes_price_resistance():
    s = sigs("I would not pay for this ever.", 1)
    assert "pay_intent" not in s
    assert "price_pain" in s


def test_rhetorical_pay_intent_is_price_pain():
    s = sigs("Who would pay $9.99 a week for this?", 1)
    assert "pay_intent" not in s
    assert "price_pain" in s


def test_not_worth_is_pain_not_value():
    s = sigs("Honestly not worth the money.", 2)
    assert "price_pain" in s
    assert "value_confirmed" not in s


def test_value_confirmed_requires_non_negative_rating():
    assert "value_confirmed" in sigs("Worth every penny, love it", 5)
    assert "value_confirmed" not in sigs("worth it lol", 1)


def test_curly_apostrophes_are_normalised():
    s = sigs("I’d pay for this if it synced", 3)
    assert "pay_intent" in s


def test_please_fix_is_not_a_feature_request():
    assert "feature_request" not in sigs("Please fix the login bug", 1)
    res = classify_review("Please add dark mode to the reader", 4)
    assert "feature_request" in res.signals
    assert any("dark mode" in w for w in res.wishes)


def test_zero_stars_wish_is_not_a_feature_request():
    assert "feature_request" not in sigs("I wish I could give zero stars", 1)


def test_reinstall_is_not_switching():
    assert "switching" not in sigs("I deleted the app and reinstalled it, still broken", 1)
    res = classify_review("Too expensive, I switched to Spotify last month.", 1)
    assert "switching" in res.signals
    assert "Spotify" in res.competitors


def test_billing_trust():
    assert "billing_trust" in sigs("They charged me after I cancelled the trial!", 1)
    assert "billing_trust" in sigs("Impossible to cancel, total scam", 1)


def test_sub_fatigue():
    assert "sub_fatigue" in sigs("Please offer a one-time purchase, not another subscription", 2)


# --------------------------------------------------------------------------- #
#  Prices
# --------------------------------------------------------------------------- #
def prices(text, rating=1):
    return [(p[0], p[1], p[2]) for p in classify_review(text, rating).prices]


def test_weekly_price_normalised_and_complaint():
    got = prices("$9.99 a week is ridiculous for a subscription")
    assert got == [(9.99, "week", "complaint")]


def test_unprefixed_yearly_price():
    got = prices("It is 7.99 per week or 59.99 yearly for the subscription", 4)
    assert (59.99, "year", "neutral") in got
    assert (7.99, "week", "neutral") in got


def test_dollar_after_number():
    got = prices("40$ a month for this app is crazy")
    assert got == [(40.0, "month", "complaint")]


def test_irrelevant_amounts_are_ignored():
    assert prices("I won $300 but can't withdraw my winnings") == []
    assert prices("Amtrak has $600.") == []


def test_refusal_price_is_complaint():
    got = prices("I'm not paying you 9.99 a month for an AI app", 1)
    assert got == [(9.99, "month", "complaint")]


def test_willing_price_context():
    got = prices("I would happily pay $5 a month for an ad-free version", 3)
    assert got == [(5.0, "month", "willing")]


# --------------------------------------------------------------------------- #
#  Statistics + scores
# --------------------------------------------------------------------------- #
def test_wilson_penalises_small_samples():
    assert wilson_lower(3, 10) < wilson_lower(30, 100) < wilson_lower(300, 1000) < 0.3
    assert wilson_lower(0, 0) == 0.0


def test_money_proof():
    assert money_proof_score(True, 0.0, 0, 0) == pytest.approx(0.70)
    assert money_proof_score(False, 4.99, 0, 0) == pytest.approx(0.60)
    assert money_proof_score(False, 0.0, 0, 0) == 0.0
    assert money_proof_score(True, 0.0, 1.0, 1.0) == 1.0


def test_wtp_score_bounds_and_monotonicity():
    assert wtp_score(0, 0, 0, 0) == 0
    assert wtp_score(1, 1, 1, 1) == 100
    assert wtp_score(1, 0.8, 0.2, 0.5) > wtp_score(0.2, 0.8, 0.2, 0.5)


# --------------------------------------------------------------------------- #
#  Corpus analysis
# --------------------------------------------------------------------------- #
NOW = datetime(2026, 12, 1)


def _corpus():
    meta = {
        1: AppMeta(1, "Pricey Pro: Planner", genre_id=10, category="Productivity",
                   in_grossing=True, rating_count=200_000),
        2: AppMeta(2, "Calm Notes", genre_id=10, category="Productivity",
                   rating_count=200_000),
    }
    rows = []
    for i in range(60):
        old = NOW - timedelta(days=200 + i)
        new = NOW - timedelta(days=5 + i % 30)
        if i < 30:
            # old reviews: mostly happy
            rows.append((1, 4, "Great planner, works well.", old))
        else:
            rows.append((1, 1, "Way too expensive since the price hike, $9.99 a week is "
                               "ridiculous. Please add a lifetime option.", new))
    for i in range(60):
        rows.append((2, 5, "Lovely simple notes app.", NOW - timedelta(days=i)))
    return rows, meta


def test_corpus_ranks_paying_angry_app_first_and_detects_plays():
    rows, meta = _corpus()
    res = analyze_corpus(rows, meta, scope="test", now=NOW,
                         grossing_share_by_genre={10: 0.5})
    assert res.n_reviews == 120
    top = res.apps[0]
    assert top.app_id == 1
    assert top.wtp_score > res.app(2).wtp_score
    keys = [p.key for p in top.plays]
    assert "fair_price" in keys
    assert "fresh_anger" in keys          # pain only in the last 90 days
    assert top.weekly_pricing
    assert top.model == "subskrypcja tygodniowa"
    assert res.app(2).plays == []
    cat = res.categories[0]
    assert cat.grossing_share == 0.5
    assert res.anchors.resented_monthly == pytest.approx(43.26, abs=0.01)
    assert res.evidence["price_pain"]
    assert "**" in res.evidence["price_pain"][0].snippet


def test_cluster_wishes_keeps_specific_drops_generic():
    items = [
        ("dark mode for the reader", "A", 1, False),
        ("a dark mode toggle", "B", 2, True),
        ("dark mode please", "C", 3, False),
        ("something before bed", "A", 1, False),
        ("before i sleep", "B", 2, False),
        ("before work", "C", 3, False),
    ]
    df = Counter({"dark": 3, "mode": 3, "before": 3000, "bed": 50, "sleep": 50,
                  "work": 900, "reader": 10, "toggle": 3})
    out = cluster_wishes(items, corpus_df=df, corpus_n=10_000)
    phrases = [w.phrase for w in out]
    assert "dark mode" in phrases
    assert "before" not in phrases
    dm = next(w for w in out if w.phrase == "dark mode")
    assert dm.reviews == 3 and dm.paid == 1 and dm.apps == 3


def test_brand_dictionary_and_capitalisation_filter():
    brands = brand_dictionary(["Duolingo: Learn", "Scan QR Code.", "The Planner"])
    assert brands["duolingo"] == "Duolingo"
    assert "the" not in brands
    meta = {
        1: AppMeta(1, "Lingo Cards", genre_id=1, category="Education", in_grossing=True),
        2: AppMeta(2, "Duolingo: Learn", genre_id=1, category="Education"),
        3: AppMeta(3, "Scan QR Code.", genre_id=1, category="Utilities"),
    }
    rows = [
        (1, 1, "Too expensive, going back to Duolingo.", NOW),
        (1, 1, "Overpriced. Duolingo is free and better.", NOW),
        (1, 1, "Too expensive, I had to scan my receipt to get a refund.", NOW),
        (3, 4, "I scan stuff every day.", NOW),
    ]
    res = analyze_corpus(rows, meta, now=NOW)
    names = [c[0] for c in res.competitors]
    assert "Duolingo" in names
    assert "Scan" not in names


# --------------------------------------------------------------------------- #
#  DB entry point
# --------------------------------------------------------------------------- #
@pytest.fixture()
def wtp_db(monkeypatch, tmp_path):
    import src.config as config_mod
    import src.db.session as db_session
    from src.config import get_settings

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'wtp.db'}")
    get_settings.cache_clear()
    fresh = get_settings()
    monkeypatch.setattr(config_mod, "settings", fresh)
    monkeypatch.setattr(db_session, "settings", fresh)
    db_session._engine = None
    db_session._SessionFactory = None
    db_session.init_db()
    yield db_session
    db_session._engine = None
    db_session._SessionFactory = None
    get_settings.cache_clear()


def test_mine_wtp_from_database(wtp_db):
    from src.analysis.wtp import mine_wtp
    from src.db.models import App, AppSnapshot, Category, Review

    with wtp_db.session_scope() as s:
        s.merge(Category(genre_id=6000, name="Business"))
        s.add(App(id=1, name="Invoice Maker", genre_id=6000, price=0.0, url="u"))
        s.add(App(id=2, name="Free Notes", genre_id=6000, price=0.0))
        s.add(AppSnapshot(app_id=1, genre_id=6000, country="us", chart_type="topfree",
                          in_grossing_chart=True, rating_avg=4.1, rating_count=50_000))
        s.add(AppSnapshot(app_id=2, genre_id=6000, country="us", chart_type="topfree",
                          in_grossing_chart=False, rating_avg=4.8, rating_count=900))
        for i in range(40):
            s.add(Review(id=f"a{i}", app_id=1, rating=1, title="Rip off",
                         body="Charged me after I cancelled. $14.99 a month is too much.",
                         review_date=datetime(2026, 11, 1)))
            s.add(Review(id=f"b{i}", app_id=2, rating=5, title="Nice",
                         body="Does what it says.", review_date=datetime(2026, 11, 1)))

    res = mine_wtp(genre_id=6000)
    assert res.scope == "Business"
    assert res.n_reviews == 80
    assert res.apps[0].name == "Invoice Maker"
    assert res.apps[0].in_grossing
    assert res.categories[0].grossing_share == pytest.approx(0.5)
    assert res.signal_totals["billing_trust"] == 40

    from src.pipeline.wtp_report import build_wtp_report

    md = build_wtp_report(genre_id=6000)
    assert "Invoice Maker" in md and "Kto zapłaci?" in md


# --------------------------------------------------------------------------- #
#  Dashboard output hardening (untrusted review text)
# --------------------------------------------------------------------------- #
def test_markdown_escape_keeps_only_our_highlight():
    from dashboard.wtp_page import _md_safe

    out = _md_safe("I **would pay** [x](http://evil) $5 *now*")
    assert "**would pay**" in out
    assert r"\[x\]\(http://evil\)" in out
    assert r"\$5" in out and r"\*now\*" in out


def test_csv_export_neutralises_formulas():
    import pandas as pd

    from dashboard.wtp_page import _csv_safe

    csv = _csv_safe(pd.DataFrame({"q": ["=HYPERLINK(1)", "ok", "@cmd"], "n": [1, 2, 3]}))
    text = csv.decode()
    assert "'=HYPERLINK(1)" in text and "'@cmd" in text and "\nok," in text
