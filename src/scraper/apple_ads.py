"""Apple Ads Platform API client - official App Store search popularity.

Verified live 2026-12-15 on a free Apple Ads Advanced account with NO ad spend
and an "API Account Read Only" user:

  POST https://api.ads.apple.com/v1/insights/apps/search-term-popularity/query
  headers: Authorization: Bearer <token>, X-AP-Context: adAccountId=<org id>

Coverage: the top ~500 search terms per App Store genre and country (weekly or
monthly), each with `searchPopularity1to100`. Long-tail terms are NOT listed -
which is itself a signal: "not in the top 500 of its genre" ~ popularity below
~50. Keyword suggestions need your OWN promoted app, so they are not used yet.

Replaces the Campaign Management API v5 (shut down 2027-01-26).
Auth: OAuth2 client_credentials with an ES256 client-secret JWT, see
`.env.example` (ASA_* variables). Everything fails soft: callers get {} / None.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional

import requests

from src.config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)

API = "https://api.ads.apple.com/v1"
TOKEN_URL = "https://appleid.apple.com/auth/oauth2/token"
AUDIENCE = "https://appleid.apple.com"
POPULARITY_PATH = "/insights/apps/search-term-popularity/query"
MAX_TERMS_PER_CALL = 100

# Our App Store genre ids -> Apple Ads genre enum (15 values; some of our
# categories have no Apple Ads counterpart).
APPLE_GENRES = ("BUSINESS", "EDUCATION", "ENTERTAINMENT", "FINANCE", "FOOD_DRINK",
                "GAMES", "HEALTH_FITNESS", "LIFESTYLE", "NEW_PUBLICATION", "PHOTO_VIDEO",
                "PRODUCTIVITY_UTILITIES", "SHOPPING", "SOCIAL_NETWORKING", "SPORTS",
                "TRAVEL")
GENRE_LABEL_PL = {
    "BUSINESS": "Biznes", "EDUCATION": "Edukacja", "ENTERTAINMENT": "Rozrywka",
    "FINANCE": "Finanse", "FOOD_DRINK": "Jedzenie", "GAMES": "Gry",
    "HEALTH_FITNESS": "Zdrowie i fitness", "LIFESTYLE": "Styl życia",
    "NEW_PUBLICATION": "Wiadomości", "PHOTO_VIDEO": "Foto i wideo",
    "PRODUCTIVITY_UTILITIES": "Produktywność i narzędzia", "SHOPPING": "Zakupy",
    "SOCIAL_NETWORKING": "Społeczności", "SPORTS": "Sport", "TRAVEL": "Podróże",
}
# Apple genre -> one representative App Store genre id (for search filters).
APPLE_TO_GENRE_ID = {
    "BUSINESS": 6000, "EDUCATION": 6017, "ENTERTAINMENT": 6016, "FINANCE": 6015,
    "FOOD_DRINK": 6023, "GAMES": 6014, "HEALTH_FITNESS": 6013, "LIFESTYLE": 6012,
    "NEW_PUBLICATION": 6009, "PHOTO_VIDEO": 6008, "PRODUCTIVITY_UTILITIES": 6007,
    "SHOPPING": 6024, "SOCIAL_NETWORKING": 6005, "SPORTS": 6004, "TRAVEL": 6003,
}

GENRE_MAP: Dict[int, str] = {
    6000: "BUSINESS", 6017: "EDUCATION", 6016: "ENTERTAINMENT", 6015: "FINANCE",
    6023: "FOOD_DRINK", 6014: "GAMES", 6013: "HEALTH_FITNESS", 6012: "LIFESTYLE",
    6009: "NEW_PUBLICATION", 6008: "PHOTO_VIDEO", 6007: "PRODUCTIVITY_UTILITIES",
    6002: "PRODUCTIVITY_UTILITIES", 6024: "SHOPPING", 6005: "SOCIAL_NETWORKING",
    6004: "SPORTS", 6003: "TRAVEL",
}


@dataclass
class TermPopularity:
    term: str
    popularity: int            # 1..100, Apple's official scale
    genre: str
    rank_in_genre: int
    period: str                # week start date


def is_configured() -> bool:
    return all([settings.asa_client_id, settings.asa_team_id, settings.asa_key_id,
                settings.asa_private_key, settings.asa_org_id])


def last_full_week(today: Optional[date] = None) -> tuple:
    """(Sunday, Saturday) of the last complete Sun-Sat week."""
    today = today or date.today()
    days_since_sat = (today.weekday() - 5) % 7 or 7
    sat = today - timedelta(days=days_since_sat)
    return sat - timedelta(days=6), sat


class AppleAdsClient:
    def __init__(self, session: Optional[requests.Session] = None) -> None:
        self._session = session or requests.Session()
        self._token: Optional[str] = None
        self._token_exp = 0.0

    # ---- auth -----------------------------------------------------------
    def _private_key(self) -> str:
        val = settings.asa_private_key
        if "BEGIN" in val:
            return val.replace("\\n", "\n")
        from pathlib import Path

        return Path(val).expanduser().read_text()

    def _client_secret(self) -> str:
        import jwt  # PyJWT + cryptography

        now = int(time.time())
        return jwt.encode(
            {"sub": settings.asa_client_id, "aud": AUDIENCE, "iat": now,
             "exp": now + 3600, "iss": settings.asa_team_id},
            self._private_key(), algorithm="ES256",
            headers={"kid": settings.asa_key_id},
        )

    def token(self) -> str:
        if self._token and time.time() < self._token_exp - 300:
            return self._token
        resp = self._session.post(TOKEN_URL, data={
            "grant_type": "client_credentials", "client_id": settings.asa_client_id,
            "client_secret": self._client_secret(), "scope": "searchadsorg",
        }, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_exp = time.time() + int(data.get("expires_in", 3600))
        return self._token

    def _post(self, path: str, body: dict) -> dict:
        resp = self._session.post(
            API + path, data=json.dumps(body), timeout=30,
            headers={"Authorization": f"Bearer {self.token()}",
                     "Content-Type": "application/json",
                     "X-AP-Context": f"adAccountId={settings.asa_org_id}"})
        if resp.status_code == 429:
            time.sleep(2)
            resp = self._session.post(API + path, data=json.dumps(body), timeout=30,
                                      headers=resp.request.headers)
        resp.raise_for_status()
        return resp.json()

    # ---- popularity -----------------------------------------------------
    def _query(self, filters: List[dict], week: tuple, page_size: int = 500,
               offset: int = 0) -> List[dict]:
        body = {
            "filters": filters,
            "timeRange": {"start": str(week[0]), "end": str(week[1]),
                          "granularity": "WEEKLY_SUN_SAT"},
            "sorting": [{"field": "searchPopularity1to100", "order": "DESC"}],
            "pagination": {"offset": offset, "pageSize": page_size},
        }
        return (self._post(POPULARITY_PATH, body).get("result") or {}).get("rows") or []

    def _rows(self, filters: List[dict], page_size: int = 500) -> tuple:
        """Rows for the latest week that has data (Apple may lag a week)."""
        week = last_full_week()
        for _ in range(3):
            rows = self._query(filters, week, page_size)
            if rows:
                return rows, week
            week = (week[0] - timedelta(days=7), week[1] - timedelta(days=7))
        return [], week

    def popularity(self, terms: Iterable[str], country: str = "us") -> Dict[str, TermPopularity]:
        """term -> official popularity, for terms Apple lists (top ~500/genre).

        Missing key = not among the most searched terms of its genre.
        """
        clean = sorted({t.strip().lower() for t in terms if t and t.strip()})
        out: Dict[str, TermPopularity] = {}
        week = last_full_week()
        for i in range(0, len(clean), MAX_TERMS_PER_CALL):
            chunk = clean[i:i + MAX_TERMS_PER_CALL]
            filters = [{"field": "countryOrRegion", "operator": "EQUALS",
                        "value": country.upper()},
                       {"field": "searchTerm", "operator": "IN", "value": chunk}]
            rows = self._query(filters, week, page_size=500)
            if not rows and i == 0:
                # Data for the last week may not be published yet.
                week = (week[0] - timedelta(days=7), week[1] - timedelta(days=7))
                rows = self._query(filters, week, page_size=500)
            for r in rows:
                t = str(r.get("searchTerm", "")).lower()
                pop = int(r.get("searchPopularity1to100") or 0)
                if t and (t not in out or pop > out[t].popularity):
                    out[t] = TermPopularity(t, pop, r.get("genre", ""),
                                            int(r.get("rankInGenre") or 0),
                                            str(r.get("week") or week[0]))
        return out

    def history(self, genre: str, country: str, start: date, end: date,
                page_size: int = 1000) -> List[dict]:
        """All weekly rows for one Apple genre and country between two Sundays.

        Apple keeps 60+ weeks; several weeks fit in one paginated query.
        """
        filters = [{"field": "countryOrRegion", "operator": "EQUALS", "value": country.upper()},
                   {"field": "genre", "operator": "EQUALS", "value": genre}]
        week = (start, end + timedelta(days=6))
        out: List[dict] = []
        offset = 0
        while True:
            rows = self._query(filters, week, page_size=page_size, offset=offset)
            out.extend(rows)
            if len(rows) < page_size:
                return out
            offset += page_size

    def top_terms(self, genre_id: int, country: str = "us",
                  limit: int = 100) -> List[TermPopularity]:
        """Most searched terms in a genre (Latin-script only, for readability)."""
        genre = GENRE_MAP.get(genre_id)
        if not genre:
            return []
        rows, week = self._rows([
            {"field": "countryOrRegion", "operator": "EQUALS", "value": country.upper()},
            {"field": "genre", "operator": "EQUALS", "value": genre}])
        out = []
        for r in rows:
            t = str(r.get("searchTerm", ""))
            if not t or not all(ord(c) < 0x250 for c in t):
                continue
            out.append(TermPopularity(t.lower(), int(r.get("searchPopularity1to100") or 0),
                                      genre, int(r.get("rankInGenre") or 0), str(week[0])))
            if len(out) >= limit:
                break
        return out


_client: Optional[AppleAdsClient] = None


def get_client() -> Optional[AppleAdsClient]:
    """Shared client, or None when Apple Ads is not configured."""
    global _client
    if not is_configured():
        return None
    if _client is None:
        _client = AppleAdsClient()
    return _client


def safe_popularity(terms: Iterable[str], country: str = "us") -> Optional[Dict[str, TermPopularity]]:
    """popularity() that never raises; None = API unavailable (vs {} = none listed)."""
    client = get_client()
    if client is None:
        return None
    try:
        return client.popularity(terms, country)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Apple Ads popularity unavailable: %s", exc)
        return None
