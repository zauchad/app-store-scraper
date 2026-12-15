"""Brand / navigational search-term detection, cached in the DB.

A term is a BRAND when the App Store results show one owner: the top-1/2 app
(name or developer) contains the term, and at most 2 of the top 10 app names
contain all its words. "strava", "planet fitness", "talking john dog" -> brand;
"calorie tracker", "habit tracker" -> descriptive (many apps use the words).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Dict, Iterable, Optional, Sequence

from sqlalchemy import select

from src.db.models import TermBrandCheck
from src.db.session import session_scope
from src.logging_config import get_logger

logger = get_logger(__name__)

CACHE_DAYS = 60
RULES_VERSION = 3          # bump when is_brand() changes -> old verdicts ignored
_WORD = re.compile(r"[a-z0-9]+")
# Generic words never make a term a brand on their own.
GENERIC = {"app", "apps", "free", "game", "games", "tracker", "maker", "editor",
           "scanner", "planner", "calculator", "timer", "music", "photo", "video",
           "card", "bank", "banking", "mobile", "online", "the", "my", "for", "and"}


def _compact(text: str) -> str:
    return "".join(_WORD.findall((text or "").lower()))


def is_brand(term: str, apps: Sequence) -> tuple:
    """(branded, title_spread) from the term's App Store search results.

    Brand when any of:
      * the whole term sits in the top-1/2 app's name or developer and at most
        2 of the top 10 names carry all its words ("nj gift card");
      * one of its words belongs to the top app and few others use it, or the
        top app dwarfs the other users of that word ("costco membership app",
        "planet fitness", "tinder for friends");
      * no app uses the words, but the term is a typo of the top app ("tindar").
    """
    from difflib import SequenceMatcher

    words = [w for w in _WORD.findall(term.lower()) if w not in GENERIC] or \
        _WORD.findall(term.lower())
    top = list(apps)[:10]
    if not top or not words:
        return False, 0
    names = [set(_WORD.findall((a.name or "").lower())) for a in top]
    spread = sum(1 for n in names if all(w in n for w in words))
    comp = _compact(term)
    if any(comp and (comp in _compact(a.name) or comp in _compact(getattr(a, "developer", "") or ""))
           for a in top[:2]) and spread <= 2:
        return True, spread
    lead = top[0]
    # Every app using the words comes from the lead's developer ("uber eats").
    users_all = [a for a, n in zip(top, names) if all(w in n for w in words)]
    devs = {(getattr(a, "developer", "") or "").lower() for a in users_all}
    if len(users_all) >= 2 and len(devs) == 1 and \
            (getattr(lead, "developer", "") or "").lower() in devs:
        return True, spread
    lead_words = names[0] | set(_WORD.findall((getattr(lead, "developer", "") or "").lower()))
    lead_ratings = int(getattr(lead, "rating_count", 0) or 0)
    for w in words:
        if w not in lead_words or len(w) < 3:
            continue
        users = [i for i, n in enumerate(names) if w in n]
        others = max([int(getattr(top[i], "rating_count", 0) or 0) for i in users if i != 0],
                     default=0)
        if len(users) <= 2 or (len(users) <= 4 and lead_ratings >= 20 * max(others, 1)):
            return True, spread
    if not any(w in n for n in names for w in words):
        lw = _WORD.findall((lead.name or "").lower())
        for cand in (lw[:1], lw[:2]):
            if cand and SequenceMatcher(None, comp, "".join(cand)).ratio() >= 0.8:
                return True, spread
    return False, spread


def cached(country: str, terms: Iterable[str]) -> Dict[str, tuple]:
    """term -> (branded, title_spread) for fresh verdicts of the current rules."""
    terms = list({t.lower() for t in terms})
    if not terms:
        return {}
    since = datetime.utcnow() - timedelta(days=CACHE_DAYS)
    out: Dict[str, tuple] = {}
    with session_scope() as s:
        for i in range(0, len(terms), 500):
            rows = s.execute(select(TermBrandCheck.term, TermBrandCheck.branded,
                                    TermBrandCheck.title_spread).where(
                TermBrandCheck.country == country, TermBrandCheck.term.in_(terms[i:i + 500]),
                TermBrandCheck.rules_version == RULES_VERSION,
                TermBrandCheck.checked_at >= since)).all()
            out.update({t: (b, sp) for t, b, sp in rows})
    return out


def check_terms(country: str, terms: Sequence[str], client=None,
                max_checks: int = 200, deadline: Optional[float] = None) -> Dict[str, tuple]:
    """term -> (branded, title_spread): cache first, then one search per unknown term."""
    import time

    known = cached(country, terms)
    todo = [t for t in dict.fromkeys(x.lower() for x in terms) if t not in known][:max_checks]
    if todo:
        if client is None:
            from src.scraper.itunes_client import ItunesClient
            client = ItunesClient(country=country)
        new = []
        for t in todo:
            if deadline and time.time() > deadline:
                break
            try:
                apps = client.search(t, limit=10)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Brand check failed %r: %s", t, exc)
                continue
            if not apps:
                continue
            known[t] = is_brand(t, apps)
            new.append(TermBrandCheck(country=country, term=t, branded=known[t][0],
                                      title_spread=known[t][1], rules_version=RULES_VERSION,
                                      checked_at=datetime.utcnow()))
        save(country, new)
    return known


def save(country: str, objs: Sequence[TermBrandCheck]) -> None:
    if not objs:
        return
    with session_scope() as s:
        s.query(TermBrandCheck).filter(TermBrandCheck.country == country,
                                       TermBrandCheck.term.in_([o.term for o in objs])).delete(
            synchronize_session=False)
        s.add_all(objs)


def big_developer_words(min_ratings: int = 100_000) -> set:
    """First words of big chart developers / app names (free pre-filter).

    A term containing "uber", "costco", "strava" ... is navigational - no
    search needed. Built from apps already in the DB (top charts).
    """
    from sqlalchemy import func

    from src.db.models import App, AppSnapshot

    out: set = set()
    with session_scope() as s:
        rows = s.execute(select(App.name, App.developer).join(
            AppSnapshot, AppSnapshot.app_id == App.id).group_by(App.id, App.name, App.developer)
            .having(func.max(AppSnapshot.rating_count) >= min_ratings)).all()
    for name, dev in rows:
        nw = _WORD.findall((name or "").lower())
        dw = _WORD.findall((dev or "").lower())
        # Brand = the app is named after its company ("Uber Eats" / "Uber Technologies").
        if nw and dw and nw[0] == dw[0] and len(nw[0]) >= 4 \
                and nw[0] not in GENERIC and nw[0] not in COMMON:
            out.add(nw[0])
    return out


# Descriptive first words that big apps also start with (never brand on their own).
COMMON = {"calorie", "habit", "period", "sleep", "budget", "photo", "video", "pdf", "fasting",
          "meditation", "weather", "bible", "white", "daily", "smart", "simple", "easy",
          "word", "language", "learn", "workout", "fitness", "health", "baby", "pregnancy",
          "money", "expense", "invoice", "scanner", "translate", "translator", "voice",
          "fax", "vpn", "ai", "chat", "dating", "radio", "news", "recipe", "food", "golf",
          "home", "family", "kids", "car", "dog", "cat", "plant", "book", "books", "music",
          "guitar", "piano", "drum", "yoga", "pilates", "run", "running", "walk", "step",
          "water", "blood", "heart", "body", "mind", "night", "sun", "moon", "star", "sky",
          "map", "maps", "gps", "travel", "flight", "hotel", "parking", "remote", "tv",
          "phone", "call", "text", "email", "mail", "note", "notes", "todo", "task",
          "calendar", "time", "clock", "alarm", "timer", "focus", "study", "math",
          "spanish", "english", "french", "german", "cleaner", "cleanup", "storage",
          "wallpaper", "widget", "font", "keyboard", "emoji", "sticker", "face", "hair",
          "skin", "nail", "tattoo", "art", "draw", "drawing", "color", "coloring",
          "puzzle", "word", "solitaire", "chess", "sudoku", "block", "bubble", "match",
          "cash", "credit", "tax", "stock", "stocks", "crypto", "bank", "pay", "loan",
          "best", "bright", "down", "four", "little", "mega", "pizza", "bath", "angel",
          "american", "express", "capital", "insight", "ladder", "character", "discovery",
          "epic", "planet", "brave", "calm", "fetch", "kick", "grab"}
