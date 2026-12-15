"""Search-term finder (App Store SEO / ASO) - free, no API key.

Input: one seed word or phrase describing the job of the app ("invoice",
"habit tracker"). Output:

  1. Candidate search terms people actually type - Apple autocomplete for the
     seed and for "seed + a..z" ("alphabet soup", the classic ASO trick).
  2. Per term: popularity (autocomplete position proxy), competition (ratings of
     the current top-10 results, how many of them carry the phrase in the
     title), weakness (stale / poorly rated leaders) -> 0-100 opportunity.
  3. A ready App Store listing draft: title (30), subtitle (30) and keyword
     field (100 chars) built from the best terms, following Apple's indexing
     rules (no repeated words, commas without spaces, no "app"/category words).

Popularity is a PROXY (autocomplete order) unless Apple Ads API credentials are
configured: then Apple's official 1-100 popularity replaces it for terms Apple
lists (top ~500 per genre) and caps the rest (see src/scraper/apple_ads.py).
"""
from __future__ import annotations

import math
import re
import string
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from statistics import median
from typing import Dict, Iterable, List, Optional, Protocol, Sequence

from src.logging_config import get_logger

logger = get_logger(__name__)

TITLE_MAX = 30
SUBTITLE_MAX = 30
KEYWORDS_MAX = 100
TOP_N = 10                  # results that matter: most users never scroll past ~10
MAX_EVALUATED = 25          # search calls per run (cheap, ~1 s each, parallel)
STALE_DAYS = 365

# Words Apple ignores or that waste keyword characters.
STOPWORDS = {
    "a", "an", "and", "the", "for", "of", "to", "in", "on", "with", "by", "my", "your",
    "app", "apps", "free", "best", "new", "pro", "&", "-", "+", "or", "at", "from",
    "iphone", "ipad", "ios", "lite",
}

GREEN, YELLOW, RED = "green", "yellow", "red"
# A term missing from Apple's top-500-per-genre list is less popular than ~50/100:
# its autocomplete proxy is scaled into 0..0.45.
UNLISTED_CAP = 0.45
APPLE_GREEN, APPLE_YELLOW = 18.0, 9.0      # traffic light on the official scale


def apple_lookup(terms: List[str], country: str):
    """Official popularity via Apple Ads (None when not configured/failing)."""
    from src.scraper.apple_ads import safe_popularity

    return safe_popularity(terms, country)


class SearchClient(Protocol):
    def search_hints(self, term: str) -> List[str]: ...

    def search(self, term: str, limit: int = 50, genre_id: Optional[int] = None): ...


@dataclass
class TermResult:
    term: str
    popularity: float            # 0..1 proxy
    difficulty: float            # 0..1 (1 = giants own it)
    opportunity: float           # 0..100
    status: str                  # green / yellow / red
    median_ratings: int          # top-10 median rating count
    leader_ratings: int          # #1 result rating count
    title_matches: int           # top-10 apps with every term word in their title
    stale_share: float           # top-10 share not updated for a year
    weak_share: float            # top-10 share rated below 4.3
    branded: bool                # navigational search for one app (skip it)
    top_apps: List[Dict] = field(default_factory=list)
    apple_popularity: Optional[int] = None   # official 1-100 (Apple Ads), if listed
    popularity_source: str = "proxy"         # "apple" | "apple-unlisted" | "proxy"
    why: str = ""


@dataclass
class ListingDraft:
    title: str
    subtitle: str
    keywords: str
    used_terms: List[str]
    notes: List[str]


@dataclass
class FinderResult:
    seed: str
    terms: List[TermResult]
    listing: Optional[ListingDraft]
    n_candidates: int
    apple_data: bool = False      # official popularity was available


# --------------------------------------------------------------------------- #
#  Text helpers
# --------------------------------------------------------------------------- #
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9']*")


def words(text: str) -> List[str]:
    return _WORD_RE.findall((text or "").lower())


def _singular(w: str) -> str:
    if len(w) > 3 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def _clean_name(name: str) -> str:
    """App name without the marketing tail: 'Invoice2go: Easy Invoice' -> 'invoice2go'."""
    return re.split(r"\s[-–—:|]\s|:\s", (name or "").lower(), maxsplit=1)[0].strip()


# --------------------------------------------------------------------------- #
#  1. Candidate generation (autocomplete)
# --------------------------------------------------------------------------- #
def expand_seed(seed: str, client: SearchClient,
                letters: Sequence[str] = string.ascii_lowercase) -> Dict[str, float]:
    """term -> popularity proxy 0..1 from Apple's autocomplete.

    Position in the seed's own suggestions counts most (that list is ordered by
    popularity); terms only found via "seed + letter" get a lower ceiling.
    Only terms containing every seed word are kept (stays on topic).
    """
    seed = " ".join(words(seed))
    if not seed:
        return {}
    seed_words = set(seed.split())
    queries = [seed] + [f"{seed} {ch}" for ch in letters]
    with ThreadPoolExecutor(max_workers=6) as pool:
        lists = list(pool.map(client.search_hints, queries))

    scores: Dict[str, float] = {}
    hits: Dict[str, int] = {}
    for qi, hints in enumerate(lists):
        # The seed's own list is ordered by real popularity (1.0 -> 0.5). A
        # "seed + letter" list only says "most popular term starting with that
        # letter", which can still be rare (0.5 -> 0.25).
        top, span = (1.0, 0.5) if qi == 0 else (0.5, 0.25)
        n = max(1, len(hints) - 1)
        for rank, h in enumerate(hints):
            t = " ".join(words(h))
            tw = set(t.split())
            if not t or not seed_words <= (tw | {_singular(w) for w in tw}):
                continue
            s = top - span * rank / n
            scores[t] = max(scores.get(t, 0.0), s)
            hits[t] = hits.get(t, 0) + 1
    # Appearing in many expansions = broad, popular stem.
    for t in scores:
        scores[t] = round(min(1.0, scores[t] + 0.03 * (hits[t] - 1)), 3)
    if seed not in scores:
        scores[seed] = 0.6
    return scores


# --------------------------------------------------------------------------- #
#  2. Competition for one term
# --------------------------------------------------------------------------- #
def _difficulty(median_ratings: int, leader: int, title_share: float) -> float:
    """0..1. Log scale: 100 ratings ~ 0, 100k+ ~ 1 for the median top-10 app."""
    def lg(x: int) -> float:
        return min(1.0, max(0.0, (math.log10(max(x, 1)) - 2) / 3))
    return round(0.55 * lg(median_ratings) + 0.20 * lg(leader) + 0.25 * title_share, 3)


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def name_spread(app_lists: Iterable[Sequence]) -> Dict[str, int]:
    """word -> number of DISTINCT apps whose name contains it (whole corpus).

    Descriptive words ("calendar", "generator") appear in many competing app
    names; a brand ("upwell", "invoice fly") lives in one or two.
    """
    seen: Dict[str, set] = {}
    for apps in app_lists:
        for a in apps:
            key = getattr(a, "app_id", None) or a.name
            # Real words only; callers also check the singular form themselves.
            for w in set(words(a.name)):
                seen.setdefault(w, set()).add(key)
    return {w: len(ids) for w, ids in seen.items()}


def is_branded(extra_words: Sequence[str], top: Sequence,
               spread: Optional[Dict[str, int]] = None) -> bool:
    """Navigational search for one app ("invoice ninja", "habit tracker upwell").

    True when an extra word (beyond the seed) is in the name or developer of one
    of the top-2 results AND rare across all competing app names (<= 2 apps).
    """
    if not extra_words or not top:
        return False
    spread = spread if spread is not None else name_spread([top])
    for w in extra_words:
        sw = _singular(w)
        if len(w) < 2:
            continue
        in_lead = any(w in words(a.name) or sw in words(a.name)
                      or (len(w) >= 3 and w in _compact(a.developer or ""))
                      for a in top[:2])
        if in_lead and max(spread.get(w, 0), spread.get(sw, 0)) <= 2:
            return True
    return False


def score_term(term: str, popularity: float, apps: Sequence, seed_words: Iterable[str],
               now: Optional[datetime] = None,
               spread: Optional[Dict[str, int]] = None) -> TermResult:
    now = now or datetime.utcnow()
    top = list(apps)[:TOP_N]
    tw = [w for w in term.split() if w not in STOPWORDS]
    counts = [int(a.rating_count or 0) for a in top]
    med = int(median(counts)) if counts else 0
    leader = counts[0] if counts else 0
    title_matches = sum(1 for a in top if all(w in words(a.name) for w in tw))
    title_share = title_matches / len(top) if top else 0.0
    stale = [a for a in top if a.current_version_release_date
             and (now - a.current_version_release_date).days > STALE_DAYS]
    weak = [a for a in top if a.rating_avg is not None and a.rating_avg < 4.3
            and (a.rating_count or 0) >= 20]
    stale_share = len(stale) / len(top) if top else 0.0
    weak_share = len(weak) / len(top) if top else 0.0

    # Navigational search: the extra words name one dominant app ("invoice fly").
    extra = [w for w in term.split() if w not in set(seed_words) and w not in STOPWORDS]
    branded = is_branded(extra, top, spread)

    difficulty = _difficulty(med, leader, title_share) if top else 0.0
    weakness = min(1.0, stale_share + weak_share)
    if not top:
        opp = 0.0
    else:
        opp = 100 * popularity * (1 - difficulty) * (0.8 + 0.4 * weakness)
    opp = round(min(100.0, opp), 1)
    if branded:
        opp = round(opp * 0.2, 1)
    status = GREEN if opp >= 30 else YELLOW if opp >= 15 else RED

    reasons = []
    if branded:
        reasons.append("wyszukiwanie konkretnej marki — pomiń")
    else:
        reasons.append("popularna fraza" if popularity >= 0.7 else
                       "średnio popularna" if popularity >= 0.45 else "niszowa fraza")
        reasons.append(f"typowa apka w top 10 ma {med:,} ocen".replace(",", " "))
        if title_matches >= 6:
            reasons.append(f"{title_matches}/10 ma frazę w tytule (ciasno)")
        elif title_matches <= 2 and top:
            reasons.append(f"tylko {title_matches}/10 ma frazę w tytule (luka!)")
        if stale_share >= 0.3:
            reasons.append(f"{stale_share:.0%} liderów bez aktualizacji od roku")
        if weak_share >= 0.3:
            reasons.append(f"{weak_share:.0%} liderów ma ocenę < 4.3")

    return TermResult(
        term=term, popularity=popularity, difficulty=difficulty, opportunity=opp,
        status=status, median_ratings=med, leader_ratings=leader,
        title_matches=title_matches, stale_share=round(stale_share, 2),
        weak_share=round(weak_share, 2), branded=branded,
        top_apps=[{"app_id": getattr(a, "app_id", None), "name": a.name,
                   "ratings": int(a.rating_count or 0),
                   "rating": round(a.rating_avg, 2) if a.rating_avg else None,
                   "url": a.url} for a in top[:5]],
        why="; ".join(reasons),
    )


# --------------------------------------------------------------------------- #
#  3. Listing draft
# --------------------------------------------------------------------------- #
def _fit(parts: List[str], limit: int, sep: str = " ") -> str:
    out = ""
    for p in parts:
        cand = p if not out else f"{out}{sep}{p}"
        if len(cand) <= limit:
            out = cand
    return out


def build_listing(terms: Sequence[TermResult], brand: str = "",
                  spread: Optional[Dict[str, int]] = None) -> Optional[ListingDraft]:
    """Title / subtitle / keyword field from the best non-branded terms.

    Only DESCRIPTIVE words are used: a word must appear in >= 2 competitor app
    names or in >= 2 candidate searches.
    Spare keyword space is filled with words that recur in competitors' app
    names (what the market itself uses to describe the job). This drops leftover brand names and
    foreign noise ("hoje") that autocomplete sometimes mixes in.
    """
    term_freq: Dict[str, int] = {}
    for t in terms:
        for w in set(t.term.split()):
            term_freq[w] = term_freq.get(w, 0) + 1

    def descriptive(w: str) -> bool:
        if spread is None:
            return True
        return (max(spread.get(w, 0), spread.get(_singular(w), 0)) >= 3
                or term_freq.get(w, 0) >= 2)

    good = [t for t in sorted(terms, key=lambda t: -t.opportunity)
            if not t.branded and all(descriptive(w) for w in t.term.split()
                                     if w not in STOPWORDS)]
    if not good:
        return None
    brand = brand.strip()
    main = good[0].term.title()
    title = f"{brand}: {main}" if brand and len(brand) + 2 + len(main) <= TITLE_MAX else main
    if len(title) > TITLE_MAX:
        title = _fit(main.split(), TITLE_MAX)
    used = set(words(title))
    used_terms = [good[0].term]

    subtitle = ""
    for t in good[1:]:
        new = [w for w in t.term.split() if w not in used]
        if not new:
            continue
        cand = t.term.capitalize()
        if len(cand) <= SUBTITLE_MAX:
            subtitle = cand
            used_terms.append(t.term)
            break
    used |= set(words(subtitle))

    kw: List[str] = []
    seen = set(used) | {_singular(w) for w in used}
    pool = [t.term for t in good[1:] if t.term not in used_terms]
    for term in pool:
        for w in term.split():
            if w in STOPWORDS or w in seen or _singular(w) in seen or len(w) < 2:
                continue
            seen.add(w)
            seen.add(_singular(w))
            kw.append(w)
    if spread:
        # Competitor vocabulary: frequent words in the names of ranking apps.
        for w, _n in sorted(spread.items(), key=lambda kv: -kv[1]):
            if (_n < 3 or w in STOPWORDS or w in seen or _singular(w) in seen
                    or len(w) < 3 or not w.isalpha()):
                continue
            seen.add(w)
            seen.add(_singular(w))
            kw.append(w)
    keywords = _fit(kw, KEYWORDS_MAX, sep=",")

    notes = [
        f"Tytuł {len(title)}/{TITLE_MAX}, podtytuł {len(subtitle)}/{SUBTITLE_MAX}, "
        f"słowa kluczowe {len(keywords)}/{KEYWORDS_MAX} znaków.",
        "Apple łączy słowa z tytułu, podtytułu i pola słów kluczowych w frazy — "
        "nie powtarzaj słów między polami.",
        "Pole słów kluczowych: przecinki bez spacji, bez nazw konkurentów, bez „app”.",
    ]
    if not brand:
        notes.insert(0, "Dodaj krótką nazwę marki — wtedy tytuł = „Marka: główna fraza”.")
    return ListingDraft(title=title, subtitle=subtitle, keywords=keywords,
                        used_terms=used_terms, notes=notes)


# --------------------------------------------------------------------------- #
#  Orchestration
# --------------------------------------------------------------------------- #
def find_terms(seed: str, client: Optional[SearchClient] = None, country: str = "us",
               genre_id: Optional[int] = None, brand: str = "",
               max_evaluated: int = MAX_EVALUATED, use_apple: bool = True) -> FinderResult:
    if client is None:
        from src.scraper.itunes_client import ItunesClient
        client = ItunesClient(country=country)
    seed_n = " ".join(words(seed))
    pops = expand_seed(seed_n, client)

    # Official popularity (Apple Ads) when configured. Apple lists only the top
    # ~500 terms per genre (popularity >= ~50), so an unlisted term is capped.
    apple = apple_lookup(list(pops), country) if use_apple else None
    source: Dict[str, str] = {}
    if apple is not None:
        for t in pops:
            if t in apple:
                pops[t] = round(apple[t].popularity / 100, 3)
                source[t] = "apple"
            else:
                # Keep the autocomplete ordering, but below Apple's listed range.
                pops[t] = round(pops[t] * UNLISTED_CAP, 3)
                source[t] = "apple-unlisted"
    ranked = sorted(pops.items(), key=lambda kv: -kv[1])[:max_evaluated]
    seed_words = set(seed_n.split())

    def _fetch(term: str) -> List:
        try:
            return list(client.search(term, limit=TOP_N, genre_id=genre_id))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Finder search failed %r: %s", term, exc)
            return []

    with ThreadPoolExecutor(max_workers=4) as pool:
        fetched = list(pool.map(_fetch, [t for t, _ in ranked]))
    spread = name_spread(fetched)
    results = [score_term(term, pop, apps, seed_words, spread=spread)
               for (term, pop), apps in zip(ranked, fetched)]
    for r in results:
        r.popularity_source = source.get(r.term, "proxy")
        if apple is not None and not r.branded:
            # Official scale is ~0.6x the proxy for long-tail terms: rescale the
            # traffic light so green still means "worth targeting".
            r.status = (GREEN if r.opportunity >= APPLE_GREEN else
                        YELLOW if r.opportunity >= APPLE_YELLOW else RED)
        if apple is not None and r.term in apple:
            r.apple_popularity = apple[r.term].popularity
    results.sort(key=lambda r: -r.opportunity)
    listing = build_listing(results, brand=brand, spread=spread)
    return FinderResult(seed=seed_n, terms=results, listing=listing, n_candidates=len(pops),
                        apple_data=apple is not None)
