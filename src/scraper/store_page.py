"""App Store product page parser - competitor PRICING without paid tools.

The public product page (https://apps.apple.com/{cc}/app/id{ID}) embeds the
data the page renders as JSON in:

    <script type="application/json" id="serialized-server-data">

Verified 2026-12-15 (no token needed, only a normal browser request). Fields we
use, all for the MAIN product only (the page also lists "similar apps"):

  * Annotation "In-App Purchases" -> up to ~10 (name, price) pairs. This is the
    competitor price list that paid tools sell as "pricing intelligence".
  * Ratings {productId, ratingCounts[5..1], totalNumberOfRatings} -> the FULL
    star histogram (every rating, not our 50-100 review sample).
  * Badge type=chartPosition -> current chart rank + category caption.

Politeness: callers must throttle (see pipeline/pricing_scan.py) and cache.
Apple's terms restrict automated access; we fetch only apps we already track,
at most once per week each.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional

import requests

from src.logging_config import get_logger

logger = get_logger(__name__)

PAGE_URL = "https://apps.apple.com/{cc}/app/id{app_id}"
# The product page is a website, not an API: it is only served to browsers.
BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 "
                   "(KHTML, like Gecko) Version/17.0 Safari/605.1.15"),
    "Accept-Language": "en-US,en;q=0.9",
}
_DATA_RE = re.compile(
    r'<script type="application/json" id="serialized-server-data">(.*?)</script>', re.S)
_NUM_RE = re.compile(r"(\d{1,3}(?:[ ,. ]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)")

# Plan period from the IAP display name ("Premium Annual", "Pro - 1 Week"...).
_PERIOD_PATTERNS = [
    ("lifetime", re.compile(r"lifetime|forever|permanent|one[- ]time|for life|"
                            r"\blifelong|unlimited forever|buy once", re.I)),
    ("week", re.compile(r"\bweek|\bweekly|\b7[- ]?days?\b|\bwk\b", re.I)),
    ("year", re.compile(r"\byear|\byearly|\bannual|\b12[- ]?months?\b|\b1[- ]?yr\b|\byr\b", re.I)),
    ("quarter", re.compile(r"\b3[- ]?months?\b|quarter", re.I)),
    ("month", re.compile(r"\bmonth|\bmonthly|\b1[- ]?mo\b|\bmo\b|30[- ]?days?", re.I)),
    ("consumable", re.compile(r"\bcoins?\b|\bgems?\b|\btokens?\b|\bcredits?\b|"
                              r"\bpoints?\b|\bpack\b|\bbundle\b|\btickets?\b|\bdiamonds?\b",
                              re.I)),
]


@dataclass
class IAPItem:
    name: str
    price: Optional[float]
    price_text: str
    period: Optional[str]          # week/month/quarter/year/lifetime/consumable/None


@dataclass
class StorePageData:
    app_id: int
    ok: bool
    iap: List[IAPItem] = field(default_factory=list)
    has_iap: Optional[bool] = None
    rating_counts: Optional[List[int]] = None     # [5★, 4★, 3★, 2★, 1★]
    rating_total: Optional[int] = None
    rating_avg: Optional[float] = None
    chart_position: Optional[int] = None
    chart_caption: Optional[str] = None
    error: Optional[str] = None

    @property
    def low_star_share(self) -> Optional[float]:
        """Share of ALL ratings that are 1-2 stars (dissatisfaction, full population)."""
        if not self.rating_counts or not sum(self.rating_counts):
            return None
        return round((self.rating_counts[3] + self.rating_counts[4]) / sum(self.rating_counts), 4)


def parse_price(text: str) -> Optional[float]:
    """'$79.99' -> 79.99, '79,99 zł' -> 79.99, '1.299,00 €' -> 1299.0."""
    m = _NUM_RE.search(text or "")
    if not m:
        return None
    raw = m.group(1).replace(" ", "").replace(" ", "")
    if "," in raw and "." in raw:
        # The LAST separator is the decimal one.
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        head, _, tail = raw.rpartition(",")
        raw = f"{head.replace(',', '')}.{tail}" if len(tail) == 2 else raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def classify_period(name: str) -> Optional[str]:
    for period, rx in _PERIOD_PATTERNS:
        if rx.search(name or ""):
            return period
    return None


def _walk(node: Any) -> Iterator[Dict[str, Any]]:
    stack = [node]
    while stack:
        cur = stack.pop()
        # Reversed push keeps document order: the main product comes first.
        if isinstance(cur, dict):
            yield cur
            stack.extend(reversed(list(cur.values())))
        elif isinstance(cur, list):
            stack.extend(reversed(cur))


def parse_store_page(html: str, app_id: int) -> StorePageData:
    """Extract pricing / ratings / chart data for `app_id` from page HTML."""
    m = _DATA_RE.search(html or "")
    if not m:
        return StorePageData(app_id=app_id, ok=False, error="no serialized-server-data")
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return StorePageData(app_id=app_id, ok=False, error="invalid JSON")

    out = StorePageData(app_id=app_id, ok=True)
    pid = str(app_id)
    iap_found = False
    for d in _walk(data):
        kind = d.get("$kind")
        if kind == "Ratings" and str(d.get("productId")) == pid and out.rating_counts is None:
            counts = d.get("ratingCounts")
            if isinstance(counts, list) and len(counts) == 5:
                out.rating_counts = [int(c or 0) for c in counts]
            out.rating_total = d.get("totalNumberOfRatings")
            out.rating_avg = d.get("ratingAverage")
        elif kind == "Annotation" and d.get("title") == "In-App Purchases" and not iap_found:
            iap_found = True
            out.has_iap = str(d.get("summary", "")).strip().lower() not in ("no", "")
            for it in d.get("items") or []:
                if not isinstance(it, dict):
                    continue
                name = str(it.get("leadingText") or "").strip()
                ptxt = str(it.get("trailingText") or "").strip()
                if not name and not ptxt:
                    continue
                out.iap.append(IAPItem(name=name, price=parse_price(ptxt),
                                       price_text=ptxt, period=classify_period(name)))
        elif kind == "Badge" and d.get("type") == "chartPosition" \
                and out.chart_position is None:
            try:
                out.chart_position = int((d.get("content") or {}).get("position"))
            except (TypeError, ValueError):
                pass
            out.chart_caption = d.get("caption")
    if not iap_found:
        out.has_iap = False
    return out


def fetch_store_page(app_id: int, country: str = "us",
                     session: Optional[requests.Session] = None,
                     timeout: int = 25) -> StorePageData:
    """Fetch + parse one product page. Never raises: errors land in `.error`."""
    sess = session or requests.Session()
    url = PAGE_URL.format(cc=country.lower(), app_id=app_id)
    try:
        resp = sess.get(url, headers=BROWSER_HEADERS, timeout=timeout, allow_redirects=True)
    except requests.RequestException as exc:
        return StorePageData(app_id=app_id, ok=False, error=f"request: {exc}")
    if resp.status_code != 200:
        return StorePageData(app_id=app_id, ok=False, error=f"HTTP {resp.status_code}")
    return parse_store_page(resp.text, app_id)
