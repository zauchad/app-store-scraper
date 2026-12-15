"""Apple Ads Platform API client (offline, mocked HTTP)."""
from datetime import date

import pytest

from src.analysis import keyword_finder
from src.scraper import apple_ads


def test_last_full_week_is_sun_to_sat():
    for today in (date(2026, 12, 15), date(2026, 12, 13), date(2026, 12, 19)):
        sun, sat = apple_ads.last_full_week(today)
        assert sun.weekday() == 6 and sat.weekday() == 5
        assert (sat - sun).days == 6 and sat < today


class FakeResp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    def __init__(self, rows):
        self.rows, self.bodies = rows, []

    def post(self, url, data=None, headers=None, timeout=None):
        if "oauth2" in url:
            return FakeResp({"access_token": "t", "expires_in": 3600})
        self.bodies.append((url, headers, data))
        return FakeResp({"result": {"rows": self.rows}})


def test_popularity_parses_rows_and_sends_context(monkeypatch):
    monkeypatch.setattr(apple_ads.settings, "asa_org_id", "123")
    rows = [{"searchTerm": "Habit Tracker", "searchPopularity1to100": 57,
             "genre": "PRODUCTIVITY_UTILITIES", "rankInGenre": 436, "week": "2026-12-06"}]
    sess = FakeSession(rows)
    client = apple_ads.AppleAdsClient(session=sess)
    monkeypatch.setattr(client, "_client_secret", lambda: "jwt")
    out = client.popularity(["habit tracker", "habit tracker widget"], "us")
    assert out["habit tracker"].popularity == 57
    assert "habit tracker widget" not in out          # not in Apple's top list
    url, headers, body = sess.bodies[0]
    assert url.endswith("/insights/apps/search-term-popularity/query")
    assert headers["X-AP-Context"] == "adAccountId=123"
    assert '"WEEKLY_SUN_SAT"' in body and '"US"' in body


def test_top_terms_skips_non_latin(monkeypatch):
    rows = [{"searchTerm": "calorie tracker", "searchPopularity1to100": 67, "rankInGenre": 8},
            {"searchTerm": "数字人民币", "searchPopularity1to100": 52, "rankInGenre": 9}]
    client = apple_ads.AppleAdsClient(session=FakeSession(rows))
    monkeypatch.setattr(client, "_client_secret", lambda: "jwt")
    assert [t.term for t in client.top_terms(6013)] == ["calorie tracker"]
    assert client.top_terms(6020) == []                # Medical: no Apple Ads genre


def test_finder_uses_official_popularity(monkeypatch):
    from tests.test_keyword_finder import FakeClient

    listed = apple_ads.TermPopularity("habit tracker", 57, "PRODUCTIVITY_UTILITIES", 436, "w")
    monkeypatch.setattr(keyword_finder, "apple_lookup",
                        lambda terms, country: {"habit tracker": listed})
    res = keyword_finder.find_terms("habit tracker", client=FakeClient())
    by = {t.term: t for t in res.terms}
    assert res.apple_data
    assert by["habit tracker"].apple_popularity == 57
    assert by["habit tracker"].popularity == pytest.approx(0.57)
    assert by["habit tracker widget"].popularity_source == "apple-unlisted"
    assert by["habit tracker widget"].popularity <= keyword_finder.UNLISTED_CAP


def test_finder_without_apple_keeps_proxy(monkeypatch):
    from tests.test_keyword_finder import FakeClient

    monkeypatch.setattr(keyword_finder, "apple_lookup", lambda terms, country: None)
    res = keyword_finder.find_terms("habit tracker", client=FakeClient())
    assert not res.apple_data
    assert all(t.popularity_source == "proxy" for t in res.terms)
