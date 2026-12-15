"""Search-term finder: autocomplete expansion, competition, brands, listing."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from src.analysis.keyword_finder import (
    KEYWORDS_MAX,
    SUBTITLE_MAX,
    TITLE_MAX,
    build_listing,
    expand_seed,
    find_terms,
    is_branded,
    name_spread,
    score_term,
)

NOW = datetime(2026, 12, 15)


@dataclass
class FakeApp:
    app_id: int
    name: str
    rating_count: int
    rating_avg: Optional[float] = 4.7
    developer: str = "Dev"
    current_version_release_date: Optional[datetime] = NOW - timedelta(days=10)
    url: str = "https://apps.apple.com/x"


HINTS = {
    "habit tracker": ["habit tracker", "habit tracker free", "habit tracker widget",
                      "habit tracker upwell"],
    "habit tracker c": ["habit tracker calendar"],
    "habit tracker w": ["habit tracker widget", "habit tracker with friends"],
}
GIANTS = [FakeApp(i, f"Habit Tracker {n}", 50_000) for i, n in enumerate("ABCDEFGHIJ")]
SMALL = [FakeApp(100 + i, n, 40) for i, n in enumerate(
    ["Widget Habits", "Streak Widget", "Daily Widget Goals", "Calm Widget", "Focus Widget",
     "Planner", "Routine Widget", "Habit Widget", "Mood Board", "Goal Widget"])]
CAL = [FakeApp(200 + i, f"Calendar {n}", 300) for i, n in enumerate("ABCDEFGHIJ")]
UPWELL = [FakeApp(300, "Habit Tracker - Upwell", 25, developer="Alessio")] + SMALL[:5]


class FakeClient:
    def search_hints(self, term):
        return HINTS.get(term, [])

    def search(self, term, limit=50, genre_id=None):
        if "upwell" in term:
            return UPWELL
        if "widget" in term or "friends" in term:
            return SMALL
        if "calendar" in term:
            return CAL
        return GIANTS


def test_expand_seed_ranks_own_list_above_letter_lists():
    pops = expand_seed("Habit Tracker", FakeClient(), letters="cw")
    assert pops["habit tracker"] == 1.0
    assert pops["habit tracker widget"] > pops["habit tracker calendar"]
    assert pops["habit tracker calendar"] <= 0.5          # only via "seed + c"
    assert all("habit" in t and "tracker" in t for t in pops)


def test_score_term_easy_vs_hard():
    easy = score_term("habit tracker widget", 0.8, SMALL, {"habit", "tracker"}, now=NOW)
    hard = score_term("habit tracker", 1.0, GIANTS, {"habit", "tracker"}, now=NOW)
    assert easy.opportunity > hard.opportunity
    assert hard.difficulty > 0.7 and hard.title_matches == 10
    assert easy.status == "green" and hard.status == "red"


def test_stale_and_weak_leaders_boost_opportunity():
    old = [FakeApp(i, f"X{i}", 300, rating_avg=4.0,
                   current_version_release_date=NOW - timedelta(days=800)) for i in range(10)]
    fresh = [FakeApp(i, f"X{i}", 300) for i in range(10)]
    a = score_term("habit tracker x", 0.6, old, {"habit", "tracker"}, now=NOW)
    b = score_term("habit tracker x", 0.6, fresh, {"habit", "tracker"}, now=NOW)
    assert a.stale_share == 1.0 and a.weak_share == 1.0
    assert a.opportunity > b.opportunity


def test_brand_detection_uses_corpus_spread():
    spread = name_spread([GIANTS, SMALL, CAL, UPWELL])
    assert is_branded(["upwell"], UPWELL, spread)              # 1 app has it
    assert not is_branded(["widget"], SMALL, spread)           # many apps have it
    assert not is_branded([], UPWELL, spread)


def test_listing_respects_apple_limits_and_rules(monkeypatch):
    monkeypatch.setattr("src.analysis.keyword_finder.apple_lookup", lambda t, c: None)
    res = find_terms("habit tracker", client=FakeClient(), brand="Tally")
    branded = [t.term for t in res.terms if t.branded]
    assert "habit tracker upwell" in branded
    L = res.listing
    assert L and len(L.title) <= TITLE_MAX and len(L.subtitle) <= SUBTITLE_MAX
    assert len(L.keywords) <= KEYWORDS_MAX
    kws = L.keywords.split(",")
    assert " " not in L.keywords and "upwell" not in kws and "app" not in kws
    title_sub = set((L.title + " " + L.subtitle).lower().replace(":", " ").split())
    assert not (set(kws) & title_sub)                           # no repeated words
    assert len(kws) == len(set(kws))


def test_build_listing_none_when_only_brands():
    t = score_term("habit tracker upwell", 0.5, UPWELL, {"habit", "tracker"}, now=NOW,
                   spread=name_spread([UPWELL]))
    assert t.branded and build_listing([t]) is None


def test_singular_keeps_us_is_words():
    from src.analysis.keyword_finder import _singular

    assert _singular("habits") == "habit" and _singular("diaries") == "diary"
    assert _singular("focus") == "focus" and _singular("analysis") == "analysis"
    assert _singular("glass") == "glass"
