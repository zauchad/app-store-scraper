"""Google Play - the only free source of REAL install numbers (point 3).

Apple never shows downloads; Google Play shows install counts per app. For a
search term we read the Play search page (app ids) and each app's page (exact
install count, rating, rating count, in-app purchases). Plain HTTP, no account,
no extra library; polite delay between pages. Fails soft (None / []).

"Android gap": the term has big Android demand (top app >= 1M installs) while
the iOS leaders are small - a sign the iPhone side of the niche is under-served.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from statistics import median
from typing import List, Optional

import requests

from src.logging_config import get_logger

logger = get_logger(__name__)

BASE = "https://play.google.com/store"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
}
TIMEOUT = 20
DELAY_S = 0.6
_ID_RE = re.compile(r"/store/apps/details\?id=([\w.]+)")
_INSTALLS_RE = re.compile(r'\["([\d,]+\+)",(\d+),(\d+),"([^"]+)"\]')
_LD_RE = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
ANDROID_BIG = 1_000_000
IOS_SMALL_RATINGS = 5_000


@dataclass
class PlayApp:
    app_id: str
    name: str
    installs: int              # exact count when published, else the "+" bucket
    installs_label: str        # "5M+"
    rating: Optional[float]
    ratings: Optional[int]
    has_iap: bool
    url: str


@dataclass
class PlaySummary:
    term: str
    apps: List[PlayApp]

    @property
    def top_installs(self) -> int:
        return max((a.installs for a in self.apps), default=0)

    @property
    def median_installs(self) -> int:
        return int(median([a.installs for a in self.apps])) if self.apps else 0

    @property
    def iap_share(self) -> float:
        return sum(a.has_iap for a in self.apps) / len(self.apps) if self.apps else 0.0


def _get(session: requests.Session, path: str, params: dict) -> str:
    resp = session.get(f"{BASE}/{path}", params=params, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.text


def parse_search(html: str, limit: int = 10) -> List[str]:
    ids: List[str] = []
    for m in _ID_RE.finditer(html):
        if m.group(1) not in ids:
            ids.append(m.group(1))
        if len(ids) >= limit:
            break
    return ids


def parse_app(html: str, app_id: str) -> Optional[PlayApp]:
    m = _INSTALLS_RE.search(html)
    ld = _LD_RE.search(html)
    if not m or not ld:
        return None
    try:
        data = json.loads(ld.group(1))
    except ValueError:
        return None
    agg = data.get("aggregateRating") or {}
    exact = int(m.group(3) or 0)
    bucket = int(m.group(2) or 0)
    return PlayApp(
        app_id=app_id, name=str(data.get("name") or app_id)[:120],
        installs=exact or bucket, installs_label=m.group(4),
        rating=round(float(agg["ratingValue"]), 2) if agg.get("ratingValue") else None,
        ratings=int(agg["ratingCount"]) if agg.get("ratingCount") else None,
        has_iap="In-app purchases" in html,
        url=f"{BASE}/apps/details?id={app_id}",
    )


def search_term(term: str, country: str = "us", n: int = 5,
                session: Optional[requests.Session] = None) -> Optional[PlaySummary]:
    sess = session or requests.Session()
    try:
        ids = parse_search(_get(sess, "search", {"q": term, "c": "apps", "hl": "en",
                                                 "gl": country.upper()}), limit=n)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Google Play search failed %r: %s", term, exc)
        return None
    apps: List[PlayApp] = []
    for aid in ids:
        time.sleep(DELAY_S)
        try:
            app = parse_app(_get(sess, "apps/details", {"id": aid, "hl": "en",
                                                         "gl": country.upper()}), aid)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Google Play app %s failed: %s", aid, exc)
            continue
        if app:
            apps.append(app)
    return PlaySummary(term=term, apps=apps)


def android_gap(play: Optional[PlaySummary], ios_leader_ratings: int) -> Optional[bool]:
    if play is None or not play.apps:
        return None
    return play.top_installs >= ANDROID_BIG and ios_leader_ratings < IOS_SMALL_RATINGS


def installs_label(n: Optional[int]) -> str:
    if not n:
        return "—"
    for div, suf in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if n >= div:
            v = n / div
            return f"{v:.1f}{suf}".replace(".0", "")
    return str(n)
