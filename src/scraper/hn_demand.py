"""Hacker News demand mining - free, no account, no key.

Replaces Reddit as the "people asking for an app like this" signal (Reddit's
API needs a manually approved registration since late 2025). Uses the public
HN Algolia search API (https://hn.algolia.com/api), verified 2026-12-15.

HN's audience is technical people and indie founders: strong for productivity,
work and developer niches, weak for consumer niches (fitness, parenting...).

Three signals per topic:
  * Ask HN threads about tools/apps for the topic (title) -> people asking
  * Show HN launches with the topic in the title -> indie competition + traction
  * Comments where a demand phrase ("is there an app", "I'd pay", "looking for
    a tool", "switched from") sits in the SAME sentence as the topic words

Best effort: any API failure returns an empty result flagged `error`.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional

import requests

from src.logging_config import get_logger

logger = get_logger(__name__)

API = "https://hn.algolia.com/api/v1/search"
ITEM_URL = "https://news.ycombinator.com/item?id={id}"
TIMEOUT = 20
RECENT_DAYS = 730

DEMAND_RE = re.compile(
    r"\b(?:is there an? (?:app|tool|service)|looking for an? (?:app|tool|service|way)|"
    r"i wish (?:there (?:was|were)|someone|an app)|"
    r"(?:i'?d|i would|would happily|happy to) pay|i pay for|paying for|"
    r"(?:any|good) (?:app|tool) (?:for|to|that)|what do you use for|"
    r"alternative to|switched (?:from|to)|can'?t find an? (?:app|tool))", re.I)
# An Ask HN thread counts only when it is about tools/apps, not the topic in
# general ("Stripe closed us after one invoice" is not demand for an invoice app).
TOOLISH_RE = re.compile(
    r"\b(?:apps?|tools?|software|services?|saas|recommend\w*|what do you use|"
    r"how do you|alternatives?|looking for|best|want in|built|track(?:ing|er)?|"
    r"manage|planner|system)\b", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_SENT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass
class HNItem:
    title: str
    url: str
    points: int
    comments: int
    created: datetime
    kind: str                    # "ask" | "show" | "comment"
    snippet: str = ""


@dataclass
class HNDemand:
    topic: str
    ask: List[HNItem] = field(default_factory=list)
    show: List[HNItem] = field(default_factory=list)
    demand_comments: List[HNItem] = field(default_factory=list)
    ask_recent: int = 0
    show_recent: int = 0
    demand_recent: int = 0
    error: bool = False

    @property
    def level(self) -> str:
        """Plain-language demand level (signal is auxiliary, not scored)."""
        score = self.ask_recent * 2 + self.demand_recent + min(self.show_recent, 5)
        return "wysoki" if score >= 12 else "średni" if score >= 5 else "niski"


def clean_text(raw: str) -> str:
    return html.unescape(_TAG_RE.sub(" ", raw or "")).replace("\xa0", " ").strip()


def _topic_words(topic: str) -> List[str]:
    stop = {"app", "apps", "the", "a", "an", "for", "and", "of", "to", "tracker"}
    ws = [w for w in re.findall(r"[a-z0-9]+", topic.lower()) if len(w) > 2]
    core = [w for w in ws if w not in stop]
    return core or ws


def demand_sentence(text: str, topic: str) -> Optional[str]:
    """The first sentence holding BOTH a demand phrase and every topic word."""
    words = _topic_words(topic)
    for sent in _SENT_RE.split(clean_text(text)):
        low = sent.lower()
        if DEMAND_RE.search(sent) and all(w in low for w in words):
            return sent.strip()[:280]
    return None


def _search(session: requests.Session, query: str, tags: str,
            per_page: int = 100, title_only: bool = False) -> List[dict]:
    params = {"query": query, "tags": tags, "hitsPerPage": per_page}
    if title_only:
        params["restrictSearchableAttributes"] = "title"
    resp = session.get(API, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("hits") or []


def _item(h: dict, kind: str, snippet: str = "") -> HNItem:
    created = datetime.utcfromtimestamp(int(h.get("created_at_i") or 0))
    oid = h.get("story_id") if kind == "comment" else h.get("objectID")
    title = h.get("title") or h.get("story_title") or ""
    return HNItem(title=clean_text(title)[:200], url=ITEM_URL.format(id=oid or h.get("objectID")),
                  points=int(h.get("points") or 0), comments=int(h.get("num_comments") or 0),
                  created=created, kind=kind, snippet=snippet)


def demand_scan(topic: str, session: Optional[requests.Session] = None,
                now: Optional[datetime] = None) -> HNDemand:
    topic = " ".join(topic.split())
    res = HNDemand(topic=topic)
    if not topic:
        return res
    sess = session or requests.Session()
    now = now or datetime.utcnow()
    cutoff = now - timedelta(days=RECENT_DAYS)
    words = _topic_words(topic)
    try:
        for h in _search(sess, topic, "ask_hn", title_only=True):
            title = h.get("title") or ""
            if all(w in title.lower() for w in words) and TOOLISH_RE.search(title):
                res.ask.append(_item(h, "ask"))
        for h in _search(sess, topic, "show_hn", title_only=True):
            if all(w in (h.get("title") or "").lower() for w in words):
                res.show.append(_item(h, "show"))
        seen = set()
        for h in _search(sess, topic, "comment", per_page=300):
            sent = demand_sentence(h.get("comment_text") or "", topic)
            if sent and h.get("objectID") not in seen:
                seen.add(h.get("objectID"))
                res.demand_comments.append(_item(h, "comment", sent))
    except Exception as exc:  # noqa: BLE001 - auxiliary signal
        logger.warning("HN demand scan failed for %r: %s", topic, exc)
        res.error = True
        return res

    res.ask.sort(key=lambda i: (-i.points, -i.comments))
    res.show.sort(key=lambda i: -i.points)
    res.demand_comments.sort(key=lambda i: i.created, reverse=True)
    res.ask_recent = sum(1 for i in res.ask if i.created >= cutoff)
    res.show_recent = sum(1 for i in res.show if i.created >= cutoff)
    res.demand_recent = sum(1 for i in res.demand_comments if i.created >= cutoff)
    logger.info("HN demand %r: ask=%d show=%d demand=%d", topic, len(res.ask),
                len(res.show), len(res.demand_comments))
    return res
