"""Willingness-to-pay (WTP) mining - "who already pays, and is unhappy with the deal?"

The other analyses answer "where is demand?" and "where is quality weak?".
This one answers the question that decides whether a niche can be MONETISED:

    Do users in this niche already spend money, and are they dissatisfied with
    what they get for it - the price, the billing, or missing features?

The best evidence of willingness to pay is not hypothetical ("would you pay?")
but behavioural: people who pay today and complain about the deal. They have a
budget line for this problem and are actively looking for a better offer.

Everything here is LLM-free and deterministic over the FULL review corpus, so
every number traces back to quotable reviews (the "evidence" lists).

Signals (one review can carry several):

  pay_intent       "would pay / willing to pay / take my money" (conditional
                   demand - often in 1-2 star reviews: "I'd pay IF ...")
  value_confirmed  "worth every penny / glad I upgraded" (the price is accepted)
  price_pain       "too expensive / not worth the money / price hike"
  paywall          "behind a paywall / used to be free / have to pay to ..."
  sub_fatigue      "another subscription / one-time purchase / lifetime option"
  billing_trust    "charged after cancelling / can't cancel / refund refused"
  feature_request  "please add / I wish it had / would be great if ..."
  switching        "switched to X / going back to X / looking for alternative"

Extracted entities:
  * price points ($ + period) normalised to USD/month, split by context
    (willing / complaint / neutral) -> what price users ACCEPT vs RESENT
  * "would pay for ..." and feature-request phrases, clustered -> paid wishlist
  * competitor names users switch to -> who is winning the churn

Scores (per app, aggregated per category) are documented next to each formula.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import median
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from src.logging_config import get_logger

logger = get_logger(__name__)

# --------------------------------------------------------------------------- #
#  Signal lexicon
# --------------------------------------------------------------------------- #
# Display order + Polish labels used by the dashboard / reports.
SIGNALS: Dict[str, str] = {
    "pay_intent": "Gotowość zapłaty",
    "value_confirmed": "Potwierdzona wartość",
    "price_pain": "Ból cenowy",
    "paywall": "Paywall / koniec darmowego",
    "sub_fatigue": "Zmęczenie subskrypcją",
    "billing_trust": "Nieuczciwe rozliczenia",
    "feature_request": "Prośby o funkcje",
    "switching": "Odchodzenie do konkurencji",
}

# "Money pain" = the deal itself is the problem (price, model, billing).
MONEY_PAIN_SIGNALS = ("price_pain", "paywall", "sub_fatigue", "billing_trust")
# "Unmet demand" = users want something they are not getting (yet).
UNMET_SIGNALS = ("pay_intent", "feature_request", "switching")

_NEG = r"(?:not|n't|never|no longer|hardly|without|less|nobody|no one)"

_PATTERNS: Dict[str, List[str]] = {
    "pay_intent": [
        r"\bwould (?:happily |gladly |definitely |absolutely |totally |honestly )?"
        r"(?:pay|buy|subscribe|purchase)\b",
        r"\bi'?d (?:happily |gladly |definitely |totally )?(?:pay|buy|subscribe)\b",
        r"\b(?:willing|happy|glad|ready) to (?:pay|buy|subscribe|purchase)\b",
        r"\btake my money\b",
        r"\bshut up and take\b",
        r"\bgladly pay\b",
        r"\bpay (?:good |real )?money for\b",
        r"\bwould pay (?:extra|more)\b",
        r"\bwhere do i pay\b",
    ],
    "value_confirmed": [
        r"\bworth every (?:penny|cent|dime)\b",
        r"\bworth (?:the|its|it's) (?:money|price|cost|subscription|investment|fee)\b",
        r"\bworth paying\b",
        r"\bmoney well spent\b",
        r"\bbest (?:money|purchase|investment|\$\d+) i(?:'ve| have)? (?:ever )?(?:spent|made)\b",
        r"\bglad i (?:paid|upgraded|subscribed|bought|purchased)\b",
        r"\b(?:pays|paid) for itself\b",
        r"\bworth it\b",
    ],
    "price_pain": [
        r"\b(?:would|will|wo|i'd|i)(?:n't| not| never) (?:ever )?(?:pay|buy|subscribe|purchase)\b",
        r"\bnot (?:willing|going) to (?:pay|buy|subscribe)\b",
        r"\btoo (?:expensive|pricey|costly|much money)\b",
        r"\b(?:over ?priced|overcharg\w*)\b",
        r"\bnot worth (?:it|the (?:money|price|cost|subscription)|paying)\b",
        r"\b(?:ridiculous|outrageous|insane|absurd|crazy|steep) (?:price|pricing|cost|fee|amount)s?\b",
        r"\bprice (?:hike|increase|went up|jump)\w*\b",
        r"\b(?:raised|increased|doubled|tripled) (?:the|their|its) (?:price|prices|subscription|cost)\b",
        r"\brip[- ]?off\b",
        r"\b(?:money|cash) grab\w*\b",
        r"\bgreed(?:y)?\b",
        r"\bcan'?t afford\b",
        r"\bway too much\b",
        r"\bhighway robbery\b",
        r"\bwaste of money\b",
        r"\bexpensive\b",
    ],
    "paywall": [
        r"\bpay ?wall\w*\b",
        r"\blocked behind\b",
        r"\bused to be free\b",
        r"\bno longer free\b",
        r"\bnot free anymore\b",
        r"\bnow (?:you|i|we) (?:have|need) to pay\b",
        r"\b(?:have|need) to pay (?:to|for|just)\b",
        r"\bpay to (?:use|unlock|see|access|read|watch|play|continue)\b",
        r"\beverything (?:costs|requires|is behind)\b",
        r"\b(?:premium|pro|subscribers?) only\b",
        r"\bfree version is (?:useless|pointless|worthless|limited)\b",
        r"\bnothing (?:is )?free\b",
    ],
    "sub_fatigue": [
        r"\banother subscription\b",
        r"\bno subscription\b",
        r"\b(?:hate|tired of|sick of|enough with|not a fan of) (?:\w+ )?subscriptions?\b",
        r"\bsubscription[- ](?:based|model|only|trap)\b",
        r"\bone[- ]time (?:purchase|payment|fee|price|buy|option|charge)\b",
        r"\b(?:lifetime|perpetual) (?:purchase|license|licence|option|access|deal|plan|membership)\b",
        r"\bbuy (?:it )?outright\b",
        r"\bpay once\b",
        r"\bflat (?:fee|rate|price)\b",
        r"\b(?:weekly|per week|a week) subscription\b",
        r"\bsubscription (?:for|to) (?:everything|every)\b",
    ],
    "billing_trust": [
        r"\bcharged (?:me )?(?:without|after|even (?:though|after|tho)|again|twice|anyway|despite)\b",
        r"\bstill (?:got |getting |being )?charg\w*\b",
        r"\b(?:can'?t|cannot|couldn'?t|unable to|impossible to|hard to|no way to) cancel\b",
        r"\bauto[- ]?renew\w*\b",
        r"\bhidden (?:fee|charge|cost|subscription)s?\b",
        r"\b(?:no|denied|refused|won'?t give|wouldn'?t give|never got)(?: me)?(?: a| my)? refund\b",
        r"\bunauthori[sz]ed (?:charge|payment|transaction)s?\b",
        r"\bsteal(?:s|ing)? (?:my|your|our) money\b",
        r"\bscam\w*\b",
        r"\bfree trial\b[^.!?]{0,80}\bcharg\w*\b",
        r"\btricked\b",
        r"\bdispute\b[^.!?]{0,40}\b(?:charge|bank|apple)\b",
    ],
    "feature_request": [
        r"\bi wish (?:it|this|there|they|you|the app|i could)\b",
        r"\bplease (?:add|bring|make|allow|include|let|consider|implement|give us)\b",
        r"\bwould (?:love|like) (?:to see|it if|if|an? option|the ability)\b",
        r"\bwould be (?:nice|great|perfect|awesome|amazing|helpful|better|cool|ideal) if\b",
        r"\bif only\b",
        r"\b(?:should|needs to|need to) (?:add|have (?!been)|include|allow|offer|support)",
        r"\b(?:only|one) (?:thing|feature) (?:missing|i(?:'d| would) (?:add|change|like))\b",
        r"\bfeature request\b",
        r"\bhope (?:they|you) (?:add|bring|make|will add)\b",
        r"\badd (?:an? |the )?(?:option|ability|feature|way|setting|mode)\b",
        r"\bis missing\b",
        r"\blacks? (?:an? |the )?(?:option|ability|feature|way)\b",
    ],
    "switching": [
        r"\bswitch(?:ed|ing) (?:over )?(?:to|back to|from)\b",
        r"\b(?:went|going|gone|go) back to (?:using|my old|the old app|paper|pen|excel|spreadsheets?|[a-z]+(?:'s)? app)\b",
        r"\bmov(?:ed|ing) over to\b",
        r"\b(?:cancel+ed|unsubscribed)\b[^.!?]{0,40}\b(?:switched|went|moved|signed up|use)\b",
        r"\b(?:looking|search(?:ing)?|shopping) (?:for|around for) (?:an? )?(?:another|different|better|new|alternative)\b",
        r"\balternatives?\b",
        r"\b(?:deleted|deleting|uninstalled|uninstalling) (?:the app|this app|it)\b",
        r"\bfind (?:a |another )?(?:different|better) app\b",
        r"\binstead of (?:this|paying)\b",
        r"\bbetter off (?:with|using)\b",
    ],
}

# Sentence-level vetoes: the match is there, but the meaning is not.
_EXCLUDE: Dict[str, re.Pattern] = {
    # troubleshooting, not churn ("deleted the app and redownloaded it")
    "switching": re.compile(r"re-?download|re-?install|reinstall|and download(?:ed)? (?:it )?again"),
    # venting, not a feature ("I wish I could give zero stars")
    "feature_request": re.compile(
        r"\b(?:wish|could|can)\b[^.!?]{0,25}\b(?:zero|0|no|negative|less|lower|fewer) stars?\b"
        r"|\bwish i (?:never|hadn'?t|didn'?t|had read|would have read|read)\b"
        r"|\bwish i could (?:rate|give)\b"),
    # rhetorical / ironic "who would pay ...?"
    "pay_intent": re.compile(
        r"\b(?:who|why) (?:would|in their right mind|on earth would)\b|\bif you(?:'re| are)? "
        r"(?:would )?(?:willing to )?pay\b|brain ?dead|\bnobody\b|\bno one\b"),
}

_COMPILED: Dict[str, List[re.Pattern]] = {
    sig: [re.compile(p) for p in pats] for sig, pats in _PATTERNS.items()
}

# A negation within this many chars BEFORE a match flips its meaning
# ("would NOT pay", "NOT worth every penny", "never worth it").
_NEG_RE = re.compile(_NEG + r"\b[^.!?]{0,14}$")

# Positive "worth" signals that only count with a non-negative star rating:
# "worth it" in a 1-star review is usually "NOT worth it" written loosely.
_VALUE_MIN_RATING = 3

# --------------------------------------------------------------------------- #
#  Price extraction
# --------------------------------------------------------------------------- #
_PERIOD_WORDS = {
    "day": "day", "daily": "day",
    "week": "week", "wk": "week", "weekly": "week",
    "month": "month", "mo": "month", "monthly": "month", "mth": "month",
    "year": "year", "yr": "year", "yearly": "year", "annual": "year",
    "annually": "year",
}
_TO_MONTH = {"day": 30.0, "week": 4.33, "month": 1.0, "year": 1 / 12.0}

_PRICE_RE = re.compile(
    r"(?:(?<![\w.])(?:us)?\$\s?(?P<a>\d{1,4}(?:[.,]\d{1,2})?)"
    r"|(?<![\w.$])(?P<b>\d{1,4}(?:\.\d{2}))(?=\s*(?:/|a |per |for a |for one |each |every |usd|dollars|"
    r"weekly|monthly|yearly|annually|a year|a month|a week))"
    r"|(?<![\w.$])(?P<c>\d{1,4}(?:\.\d{2})?)\s?(?:usd|dollars|bucks|\$)(?!\w))"
    r"(?:\s?(?:usd|dollars|bucks))?"
    r"(?:\s*(?:/|a|an|per|for a|for one|each|every|for the|for 1)\s*"
    r"(?P<period>day|daily|week|wk|weekly|month|mo|mth|monthly|year|yr|yearly|annual|annually)\b)?"
)
# Period words written after the price but not directly attached
# ("$59.99 which renews yearly").
_LOOSE_PERIOD_RE = re.compile(
    r"\b(?:a|per|each|every|the|whole|entire|one|1|full)\s+(week|month|year)\b"
    r"|\b(weekly|monthly|yearly|annually|annual)\b"
)
# A $ amount only counts as an APP price when its sentence talks about
# paying for software (not "I won $300", "Amtrak has $600", "owed $900").
_PRICE_RELEVANT = re.compile(
    r"\b(?:subscri\w*|charg\w*|trial|premium|pro\b|plus\b|pay\w*|paid|plan|cost\w*|"
    r"price\w*|fee|renew\w*|purchas\w*|unlock\w*|upgrad\w*|membership|bill\w*|"
    r"week|month|year|annual\w*|app|coins?|tokens?|credits?|in-app|version)\b"
)
_PRICE_IRRELEVANT = re.compile(
    r"\b(?:won|win|winnings|withdraw\w*|cash ?out|deposit\w*|loan\w*|owed?|earn\w*|"
    r"tip|tips|salary|paycheck|balance|bet|wager|payout|settlement|order came to)\b"
)
_PRICE_MIN, _PRICE_MAX = 0.99, 999.0

# Words that mark a price mention as a COMPLAINT about that price.
_COMPLAINT_CUES = re.compile(
    r"\b(?:ridiculous|outrageous|insane|absurd|crazy|too much|too expensive|"
    r"overpriced|steep|rip|scam|greed|charged|ripoff|robbery|joke|seriously|"
    r"refund|no way|not worth|can'?t afford|expensive|charging|not paying|"
    r"won'?t pay|wouldn'?t pay|refuse|justify|who (?:the |he )?(?:heck|hell) pays|"
    r"who pays|nobody pays|too high|absurd|insane|greedy|predatory)\b"
)

# --------------------------------------------------------------------------- #
#  Phrase / competitor extraction
# --------------------------------------------------------------------------- #
_WISH_CAPTURE = re.compile(
    r"(?:please (?:add|bring back|bring|make|allow|include|let us|consider adding|implement)"
    r"|i wish (?:it|this app|the app|this|there was|there were|they would|they'd|you would|you could|it would|it had|it could|i could)"
    r"|would (?:love|like) (?:to see|an? option to|the ability to|it if)"
    r"|would be (?:nice|great|perfect|awesome|amazing|helpful|cool|ideal) (?:if|to have)"
    r"|(?:should|needs to|need to) (?:add|have (?!been)|include|allow|offer|support)"
    r"|hope (?:they|you) (?:add|bring|will add)"
    r"|would (?:happily |gladly |definitely )?pay (?:extra |more |good money )?for"
    r"|i'?d (?:happily |gladly )?pay (?:extra |more )?for"
    r"|willing to pay (?:extra |more )?for"
    r"|is missing)"
    r"\s+(?P<obj>[^.!?;\n]{3,90})"
)
_WILLING_PAY_CAPTURE = re.compile(
    r"(?:would (?:happily |gladly |definitely )?pay|i'?d (?:happily |gladly )?pay|"
    r"willing to pay|happy to pay)\s+(?:extra |more |good money )?(?:for|if)\s+"
    r"(?P<obj>[^.!?;\n]{3,90})"
)

_COMPETITOR_RE = re.compile(
    r"(?:switch(?:ed|ing)? (?:over )?(?:to|back to|from)|go(?:ing|ne)? back to|went to|"
    r"mov(?:ed|ing) (?:over )?to|alternative(?:s)? (?:to|like|such as)|unlike|compared to|"
    r"better than|cheaper than|instead (?:use|try|get)|recommend|prefer|try|use|using|"
    r"apps? like|services? like|over to|like) "
    r"(?P<name>[A-Z][\w&+'’.-]{1,24}(?: (?:[A-Z][\w&+'’.-]{1,24}|\+|&)){0,2})"
)
_COMPETITOR_STOP = {
    "i", "the", "this", "that", "it", "its", "my", "a", "an", "app", "apps",
    "store", "app store", "apple", "ios", "iphone", "ipad", "android", "premium",
    "pro", "plus", "free", "please", "also", "and", "but", "so", "now", "then",
    "they", "you", "your", "we", "he", "she", "it's", "im", "i'm", "ive", "i've",
    "settings", "support", "customer", "google play", "play store", "ok", "okay",
    "if", "when", "after", "dont", "don't", "no", "yes", "just", "all", "one",
    "another", "other", "some", "any", "every", "anything", "something",
    "nothing", "there", "here", "update", "version", "safari", "wifi", "ai",
    "chatgpt", "app's", "these", "those", "what", "why", "how", "who", "which",
    "facebook login", "face id", "touch id", "siri", "apple pay", "paypal",
    "venmo", "visa", "us", "usa", "uk", "tv", "pc", "mac", "web", "i'd", "i'll",
    "i'm", "id", "ill", "dont", "doesn't", "didn't", "can't", "won't", "everyone",
    "nobody", "people", "god", "lord", "jesus", "christmas", "monday", "friday",
    "january", "december", "america", "american", "english", "spanish",
}

_STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "you", "your", "have", "has",
    "was", "are", "but", "not", "can", "all", "its", "it's", "app", "just",
    "get", "out", "very", "too", "than", "then", "them", "when", "what", "why",
    "how", "would", "will", "there", "their", "they", "from", "been", "being",
    "into", "only", "even", "also", "some", "still", "much", "more", "most",
    "other", "which", "were", "had", "about", "again", "here", "any", "our",
    "off", "own", "an", "of", "to", "in", "on", "it", "is", "as", "at", "by",
    "or", "be", "if", "so", "no", "do", "did", "does", "my", "me", "we", "us",
    "am", "one", "now", "way", "use", "using", "used", "don't", "dont", "i'm",
    "really", "like", "want", "make", "makes", "time", "able", "could", "should",
    "option", "options", "ability", "feature", "features", "add", "added",
    "please", "maybe", "something", "thing", "things", "who", "where", "these",
    "those", "able", "let", "lets", "see", "back", "people", "users", "user",
    "i", "a", "pay", "paid", "money", "extra", "good", "great", "nice", "love",
    "able", "allow", "allowed", "have", "having", "need", "needs", "app's",
    "apps", "lot", "lots", "every", "everything", "anything", "same", "well",
    "know", "think", "much", "many", "new", "keep", "give", "go", "going",
    "it.", "etc", "ever", "possible", "into", "kind", "sort", "actually",
    "didn", "doesn", "isn", "wasn", "won", "wouldn", "couldn", "shouldn", "aren",
    "stars", "star", "rating", "review", "better", "available", "while", "order",
    "easier", "easy", "work", "works", "working", "fix", "fixed", "problem",
    "issue", "issues", "way", "able", "free", "app.", "already", "instead",
    "anymore", "longer", "find", "found", "right", "since", "last", "first",
    "help", "seems", "seem", "says", "said", "tried", "try", "come", "came",
    "put", "made", "take", "look", "looking", "thank", "thanks", "too",
    "best", "bad", "worse", "better.", "useful", "nicer", "more.", "also",
    "currently", "different", "page", "screen", "data", "account", "update",
    "updates", "version", "phone", "iphone", "ipad", "information", "service",
    "less", "full", "part", "both", "few", "use.", "start", "end", "show", "shows",
}
_WORD_RE = re.compile(r"[a-z][a-z'+-]{1,}")

# --------------------------------------------------------------------------- #
#  Scoring constants (documented, editable)
# --------------------------------------------------------------------------- #
MIN_REVIEWS_APP = 20          # below this an app is listed but flagged low-confidence
CONF_MEDIUM, CONF_HIGH = 40, 90
WILSON_Z = 1.64               # 90% one-sided lower bound -> penalises small samples
PAIN_SATURATION = 0.30        # money-pain share at which the component saturates
UNMET_SATURATION = 0.20       # unmet-demand share at which the component saturates
SCALE_LOW, SCALE_HIGH = 1_000, 1_000_000   # rating_count range mapped to 0..1
MEGA_RATINGS = 3_000_000      # same giant threshold as scoring.py
RECENT_DAYS = 90              # window for "fresh price anger"
WEIGHTS = {"money_proof": 0.35, "money_pain": 0.40, "unmet": 0.25}

MAX_EVIDENCE_PER_SIGNAL = 3000


# --------------------------------------------------------------------------- #
#  Data structures
# --------------------------------------------------------------------------- #
@dataclass
class PriceMention:
    usd: float
    period: Optional[str]            # day/week/month/year or None (one-off/unknown)
    monthly_usd: Optional[float]     # normalised when period known
    context: str                     # "willing" | "complaint" | "neutral"
    app_id: int
    snippet: str


@dataclass
class Evidence:
    signal: str
    app_id: int
    app_name: str
    rating: Optional[int]
    snippet: str                     # sentence-ish window, match in **bold**
    review_date: Optional[datetime]


@dataclass
class ReviewSignals:
    signals: Dict[str, str]          # signal -> matched text
    prices: List[Tuple[float, Optional[str], str, int, int]]  # usd, period, ctx, start, end
    wishes: List[str]                # captured feature/paid-wish objects
    paid_wishes: List[str]           # subset captured after "would pay for"
    competitors: List[str]


@dataclass
class Play:
    key: str
    title: str
    strength: float                  # 0..1
    rationale: str
    action: str


@dataclass
class AppWTP:
    app_id: int
    name: str
    developer: Optional[str]
    genre_id: Optional[int]
    category: Optional[str]
    url: Optional[str]
    price: float
    rating_avg: Optional[float]
    rating_count: Optional[int]
    in_grossing: bool
    n_reviews: int
    counts: Dict[str, int]
    rates: Dict[str, float]          # share of reviews carrying each signal
    money_pain_share: float
    unmet_share: float
    money_proof: float
    money_pain: float
    unmet: float
    scale: float
    wtp_score: float                 # 0..100
    confidence: str                  # "niska" | "średnia" | "wysoka"
    model: str                       # inferred monetisation model
    weekly_pricing: bool
    median_monthly_paid: Optional[float]
    pain_recent_share: Optional[float]
    pain_older_share: Optional[float]
    fresh_anger: bool
    plays: List[Play] = field(default_factory=list)
    top_competitors: List[Tuple[str, int]] = field(default_factory=list)

    @property
    def is_giant(self) -> bool:
        return (self.rating_count or 0) >= MEGA_RATINGS

    @property
    def top_play(self) -> Optional[Play]:
        return self.plays[0] if self.plays else None


@dataclass
class CategoryWTP:
    genre_id: int
    category: str
    n_apps: int
    n_reviews: int
    grossing_share: Optional[float]  # share of tracked apps in the grossing chart
    paid_app_share: float
    rates: Dict[str, float]
    money_pain_share: float
    unmet_share: float
    wtp_score: float                 # review-weighted mean of contestable apps' scores
    best_app: Optional[str]
    best_app_score: float
    dominant_play: Optional[str]
    median_monthly_paid: Optional[float]
    median_monthly_complaint: Optional[float]
    weekly_share: float              # share of apps using weekly pricing


@dataclass
class WishItem:
    phrase: str
    reviews: int
    paid: int                        # how many came from "would pay for ..."
    apps: int
    example: str
    example_app: str


@dataclass
class PriceAnchors:
    n: int
    willing_monthly: List[float]
    complaint_monthly: List[float]
    neutral_monthly: List[float]
    one_off: List[float]
    weekly_mentions: int

    @staticmethod
    def _q(xs: List[float], q: float) -> Optional[float]:
        if not xs:
            return None
        s = sorted(xs)
        idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
        return round(s[idx], 2)

    @property
    def accepted_monthly(self) -> Optional[float]:
        """Median monthly price in willing/neutral mentions (what users pay calmly)."""
        xs = self.willing_monthly + self.neutral_monthly
        return round(median(xs), 2) if xs else None

    @property
    def resented_monthly(self) -> Optional[float]:
        """Median monthly price in complaint mentions (the 'too much' level)."""
        return round(median(self.complaint_monthly), 2) if self.complaint_monthly else None

    @property
    def pain_threshold(self) -> Optional[float]:
        """25th percentile of complained-about prices: complaints start ~here."""
        return self._q(self.complaint_monthly, 0.25)


@dataclass
class WTPResult:
    scope: str
    n_reviews: int
    n_apps: int
    signal_totals: Dict[str, int]
    any_money_signal: int
    apps: List[AppWTP]
    categories: List[CategoryWTP]
    prices: List[PriceMention]
    anchors: PriceAnchors
    wishlist: List[WishItem]
    paid_wishlist: List[WishItem]
    competitors: List[Tuple[str, int, int]]   # (name, mentions, distinct apps)
    evidence: Dict[str, List[Evidence]]
    monthly_trend: List[Tuple[str, int, int]]  # (YYYY-MM, reviews, money-pain reviews)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def app(self, app_id: int) -> Optional[AppWTP]:
        for a in self.apps:
            if a.app_id == app_id:
                return a
        return None


# --------------------------------------------------------------------------- #
#  Review-level classification
# --------------------------------------------------------------------------- #
_APOS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"'})


def normalize_text(text: str) -> str:
    """Same-length normalisation (curly quotes -> ASCII) so offsets stay valid."""
    return (text or "").translate(_APOS)


def _negated(text: str, start: int) -> bool:
    return bool(_NEG_RE.search(text[max(0, start - 22):start]))


def _snippet(text: str, start: int, end: int, width: int = 230) -> str:
    """Sentence-ish window around a match, with the match in bold."""
    left = max(0, start - width // 2)
    right = min(len(text), end + width // 2)
    # Snap to sentence boundaries when they are close.
    lb = max(text.rfind(". ", left, start), text.rfind("! ", left, start),
             text.rfind("? ", left, start), text.rfind(" | ", left, start))
    if lb != -1:
        left = lb + 2
    rb_candidates = [i for i in (text.find(". ", end, right), text.find("! ", end, right),
                                 text.find("? ", end, right)) if i != -1]
    if rb_candidates:
        right = min(rb_candidates) + 1
    pre = "…" if left > 0 else ""
    post = "…" if right < len(text) else ""
    body = (text[left:start] + "**" + text[start:end] + "**" + text[end:right])
    return (pre + body.strip() + post).replace("\n", " ")


# Sentence end = . ! ? | followed by whitespace/end - NOT a decimal point ($9.99).
_SENT_END = re.compile(r"[.!?|](?=\s|$)")


def _sentence_bounds(text: str, pos: int) -> Tuple[int, int]:
    left = 0
    for m in _SENT_END.finditer(text, 0, pos):
        left = m.end()
    m = _SENT_END.search(text, pos)
    right = m.start() if m else len(text)
    return left, right


def _clean_obj(obj: str) -> str:
    obj = obj.strip(" ,:-\"'“”")
    # Cut at clause boundaries - we want the WHAT, not the whole rant.
    obj = re.split(r"\b(?:but|because|since|so that|so i|and then|which|however|though)\b|,",
                   obj, maxsplit=1)[0]
    words = obj.split()
    return " ".join(words[:9]).strip(" ,:-")


def _parse_price(m: re.Match) -> Optional[float]:
    raw = m.group("a") or m.group("b") or m.group("c")
    if not raw:
        return None
    try:
        val = float(raw.replace(",", "."))
    except ValueError:
        return None
    if not (_PRICE_MIN <= val <= _PRICE_MAX):
        return None
    return val


def classify_review(text: str, rating: Optional[int] = None) -> ReviewSignals:
    """Detect WTP signals + extract prices / wishes / competitors from ONE review.

    `text` should be the raw (original-case) review text; matching is done on a
    lowercase copy, competitor extraction on the original (capitalised names).
    """
    text = normalize_text(text)
    low = text.lower()
    found: Dict[str, str] = {}

    for sig, pats in _COMPILED.items():
        for p in pats:
            for m in p.finditer(low):
                excl = _EXCLUDE.get(sig)
                if excl is not None:
                    sl, sr = _sentence_bounds(low, m.start())
                    if excl.search(low[sl:sr]):
                        if sig == "pay_intent":
                            found.setdefault("price_pain", m.group(0))
                        continue
                neg = _negated(low, m.start())
                if sig in ("pay_intent", "value_confirmed"):
                    if neg:
                        # "would NOT pay" / "NOT worth it" -> price resistance.
                        found.setdefault("price_pain", m.group(0))
                        continue
                    if sig == "value_confirmed" and rating is not None \
                            and rating < _VALUE_MIN_RATING:
                        continue
                elif sig == "price_pain" and m.group(0) == "expensive" and neg:
                    continue  # "not expensive"
                found.setdefault(sig, m.group(0))
                break
            if sig in found:
                break

    # "worth it" is also matched by value_confirmed while "not worth it" goes to
    # price_pain via the explicit pattern - avoid double counting in that case.
    if "value_confirmed" in found and re.search(r"\bnot worth\b", low) \
            and found["value_confirmed"].startswith("worth"):
        found.pop("value_confirmed", None)

    # ---- prices -------------------------------------------------------------
    prices: List[Tuple[float, Optional[str], str, int, int]] = []
    for m in _PRICE_RE.finditer(low):
        val = _parse_price(m)
        if val is None:
            continue
        s_left, s_right = _sentence_bounds(low, m.start())
        sentence = low[s_left:s_right]
        if not _PRICE_RELEVANT.search(sentence) or _PRICE_IRRELEVANT.search(sentence):
            continue
        period = _PERIOD_WORDS.get(m.group("period") or "")
        if period is None:
            loose = _LOOSE_PERIOD_RE.search(low, m.end(), min(len(low), m.end() + 28))
            if loose:
                period = _PERIOD_WORDS.get(loose.group(1) or loose.group(2))
        intent_here = any(p.search(sentence) for p in _COMPILED["pay_intent"]) \
            and not _EXCLUDE["pay_intent"].search(sentence)
        value_here = any(p.search(sentence) for p in _COMPILED["value_confirmed"][:-1])
        if (intent_here or value_here) and not _NEG_RE.search(
                sentence[: max(0, m.start() - s_left)][-22:]) \
                and not re.search(r"(?:\bnot|n't)\b[^.!?]{0,15}\bworth", sentence):
            ctx = "willing"
        elif _COMPLAINT_CUES.search(sentence) or "billing_trust" in found:
            ctx = "complaint"
        else:
            ctx = "neutral"
        prices.append((val, period, ctx, m.start(), m.end()))

    # ---- wishes (feature requests + "would pay for ...") --------------------
    wishes: List[str] = []
    paid_wishes: List[str] = []
    if "feature_request" in found or "pay_intent" in found:
        for m in _WISH_CAPTURE.finditer(low):
            sl, sr = _sentence_bounds(low, m.start())
            if _EXCLUDE["feature_request"].search(low[sl:sr]):
                continue
            obj = _clean_obj(m.group("obj"))
            if len(obj) >= 3:
                wishes.append(obj)
        for m in _WILLING_PAY_CAPTURE.finditer(low):
            obj = _clean_obj(m.group("obj"))
            if len(obj) >= 3:
                paid_wishes.append(obj)

    # ---- competitors (original case) ----------------------------------------
    competitors: List[str] = []
    if found.keys() & {"switching", "price_pain", "sub_fatigue", "paywall",
                       "billing_trust", "pay_intent", "value_confirmed"}:
        for m in _COMPETITOR_RE.finditer(text):
            name = m.group("name").strip(" .,'’-")
            if name.lower() in _COMPETITOR_STOP or len(name) < 3:
                continue
            first = name.split()[0].lower()
            if first in _COMPETITOR_STOP:
                continue
            competitors.append(name)

    return ReviewSignals(found, prices, wishes, paid_wishes, competitors)


# --------------------------------------------------------------------------- #
#  Statistics helpers
# --------------------------------------------------------------------------- #
def wilson_lower(k: int, n: int, z: float = WILSON_Z) -> float:
    """Lower bound of the Wilson score interval for a proportion.

    Penalises small samples: 3/10 -> 0.13, 30/100 -> 0.23, 300/1000 -> 0.28.
    So an app with 10 reviews cannot top the ranking on noise.
    """
    if n <= 0:
        return 0.0
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - margin) / denom)


def _scale(rating_count: Optional[int]) -> float:
    rc = max(int(rating_count or 0), 0)
    if rc <= SCALE_LOW:
        return 0.0
    return min(1.0, math.log10(rc / SCALE_LOW) / math.log10(SCALE_HIGH / SCALE_LOW))


def _confidence(n: int) -> str:
    if n >= CONF_HIGH:
        return "wysoka"
    if n >= CONF_MEDIUM:
        return "średnia"
    return "niska"


def money_proof_score(in_grossing: bool, price: float, value_rate: float,
                      paid_mention_rate: float) -> float:
    """0..1 - hard evidence that users of this app ALREADY spend money.

    * in the top-grossing chart                -> 0.70 (Apple's own revenue ranking)
    * paid upfront (price > 0)                 -> 0.60
    * reviews confirming value ("worth it")    -> up to +0.15
    * reviews quoting what they pay ($ / mo)   -> up to +0.15
    """
    base = 0.0
    if in_grossing:
        base = 0.70
    if price and price > 0:
        base = max(base, 0.60)
    bonus = min(value_rate / 0.05, 1.0) * 0.15 + min(paid_mention_rate / 0.08, 1.0) * 0.15
    return round(min(1.0, base + bonus), 4)


def wtp_score(money_proof: float, money_pain: float, unmet: float, scale: float) -> float:
    """0..100 - "money on the table" for a better offer.

    attractiveness = 0.35*money_proof + 0.40*money_pain + 0.25*unmet
    score          = 100 * attractiveness * (0.55 + 0.45*scale)

    money_pain/unmet are Wilson lower bounds of review shares, saturated at
    30% / 20%. Scale (rating volume) only dampens tiny apps, it never dominates:
    a small, angry, paying audience is exactly what a lean founder can win.
    """
    attr = (WEIGHTS["money_proof"] * money_proof + WEIGHTS["money_pain"] * money_pain
            + WEIGHTS["unmet"] * unmet)
    return round(100.0 * attr * (0.55 + 0.45 * scale), 1)


def _infer_model(price: float, low_texts_hit: Counter, weekly: bool, in_grossing: bool) -> str:
    if price and price > 0:
        return "płatna z góry"
    if weekly:
        return "subskrypcja tygodniowa"
    if low_texts_hit["coins"] >= 3 and low_texts_hit["coins"] >= low_texts_hit["subscription"]:
        return "mikropłatności / tokeny"
    if low_texts_hit["subscription"] >= 2:
        return "subskrypcja"
    if low_texts_hit["coins"] >= 2:
        return "mikropłatności / tokeny"
    if low_texts_hit["ads"] >= 2 and not in_grossing:
        return "reklamy"
    if in_grossing:
        return "freemium (IAP)"
    return "darmowa / nieznany"


_MODEL_CUES = {
    "subscription": re.compile(r"\bsubscri\w*|\bper month\b|\ba month\b|\bannual plan\b"),
    "coins": re.compile(r"\b(?:coins?|tokens?|credits?|gems?|tickets?|episodes? cost)\b"),
    "ads": re.compile(r"\bads?\b|\badvert\w*"),
}


def detect_plays(a: AppWTP) -> List[Play]:
    """Turn an app's signal mix into concrete, named business plays.

    Each play states WHY (which numbers) and WHAT TO BUILD. Strength is 0..1 and
    combines the signal share with the money proof, so the top play is the one
    most likely to convert into revenue.
    """
    r = a.rates
    plays: List[Play] = []
    proof = max(a.money_proof, 0.3)

    fair = r.get("price_pain", 0) + 1.5 * r.get("sub_fatigue", 0)
    if fair >= 0.06:
        extra = " Tygodniowy cennik = łatwy kontrast." if a.weekly_pricing else ""
        if a.model.startswith("mikropłatności"):
            # Coin/token economies: users ask for the OPPOSITE of a one-off -
            # a predictable flat plan ("monthly fee rather than coin by coin").
            action = ("Zastąp monety/tokeny przewidywalną płaską subskrypcją "
                      "(„all you can read/watch”) — użytkownicy wprost wolą stałą "
                      "opłatę niż płacenie za odcinek.")
        else:
            action = ("Zbuduj odpowiednik z jednorazowym zakupem lub tańszym planem "
                      "rocznym; komunikuj cenę wprost w nazwie/screenshotach "
                      "(„bez subskrypcji”).")
        plays.append(Play(
            "fair_price", "Uczciwa cena",
            min(1.0, fair / 0.25) * proof,
            f"{r.get('price_pain', 0) * 100:.0f}% recenzji skarży się na cenę, "
            f"{r.get('sub_fatigue', 0) * 100:.0f}% na model rozliczeń.{extra}",
            action,
        ))
    if r.get("billing_trust", 0) >= 0.04:
        plays.append(Play(
            "honest_billing", "Uczciwe rozliczenia",
            min(1.0, r["billing_trust"] / 0.15) * proof,
            f"{r['billing_trust'] * 100:.0f}% recenzji to skargi na obciążenia, "
            "anulowanie lub zwroty — użytkownicy płacą, ale czują się oszukani.",
            "Przejrzysty trial, przypomnienie przed odnowieniem, anulowanie jednym "
            "kliknięciem — i zrób z tego główny argument marketingowy.",
        ))
    if r.get("paywall", 0) >= 0.04:
        plays.append(Play(
            "generous_free", "Hojny darmowy plan",
            min(1.0, r["paywall"] / 0.15) * max(proof, 0.5),
            f"{r['paywall'] * 100:.0f}% recenzji to frustracja paywallem / "
            "zabraniem darmowych funkcji.",
            "Daj za darmo to, co konkurent zamknął; monetyzuj dopiero funkcje "
            "„pro”, które naprawdę oszczędzają czas.",
        ))
    feat = r.get("feature_request", 0) + 2 * r.get("pay_intent", 0)
    if feat >= 0.06:
        plays.append(Play(
            "feature_gap", "Brakująca funkcja",
            min(1.0, feat / 0.25) * max(proof, 0.5),
            f"{r.get('feature_request', 0) * 100:.0f}% recenzji prosi o funkcje, "
            f"{r.get('pay_intent', 0) * 100:.0f}% deklaruje gotowość zapłaty.",
            "Zbuduj najczęściej proszoną funkcję (lista życzeń poniżej) jako rdzeń "
            "płatnego planu — ludzie już powiedzieli, za co zapłacą.",
        ))
    if r.get("switching", 0) >= 0.05:
        dest = ", ".join(n for n, _ in a.top_competitors[:2])
        tail = f" Najczęściej wymieniani: {dest}." if dest else ""
        plays.append(Play(
            "catch_switchers", "Przejmij uciekających",
            min(1.0, r["switching"] / 0.15) * proof,
            f"{r['switching'] * 100:.0f}% recenzji mówi o odejściu lub szukaniu "
            f"alternatywy.{tail}",
            "Import danych z tej apki + porównanie na landing page; kampania ASA "
            "na nazwę konkurenta i „alternative”.",
        ))
    if r.get("value_confirmed", 0) >= 0.04 and a.money_pain_share < 0.08:
        plays.append(Play(
            "proven_value", "Udowodniona wartość (nie konkuruj ceną)",
            min(1.0, r["value_confirmed"] / 0.12) * 0.6,
            f"{r['value_confirmed'] * 100:.0f}% recenzji potwierdza, że cena jest "
            "warta — rynek akceptuje płacenie.",
            "Wejdź węższym segmentem (konkretny zawód / przypadek użycia) przy "
            "podobnej cenie; nie licz na wojnę cenową.",
        ))
    if a.fresh_anger:
        plays.append(Play(
            "fresh_anger", "Świeży gniew",
            0.9 * proof,
            f"Ból cenowy w ostatnich {RECENT_DAYS} dniach: "
            f"{(a.pain_recent_share or 0) * 100:.0f}% vs wcześniej "
            f"{(a.pain_older_share or 0) * 100:.0f}% — prawdopodobna podwyżka / "
            "zmiana modelu.",
            "Okno czasowe jest teraz: użytkownicy szukają zamiennika w tej chwili.",
        ))
    plays.sort(key=lambda p: p.strength, reverse=True)
    return plays


# --------------------------------------------------------------------------- #
#  Phrase clustering for the wishlist
# --------------------------------------------------------------------------- #
def _content_tokens(phrase: str) -> List[str]:
    out = []
    for w in _WORD_RE.findall(phrase.lower()):
        w = w.strip("'-+")
        if "'" in w or len(w) < 3 or w in _STOPWORDS:
            continue
        out.append(w)
    return out


WISH_MIN_LIFT = 4.0   # a wish word must be >= 4x more common in wishes than in reviews


def cluster_wishes(
    items: Sequence[Tuple[str, str, int, bool]],
    top: int = 25,
    corpus_df: Optional[Counter] = None,
    corpus_n: int = 0,
) -> List[WishItem]:
    """Group free-text wishes into repeated themes.

    items: (phrase, app_name, app_id, is_paid_wish)
    Bigram keys win over unigrams (more specific: "dark mode" > "mode"); a
    unigram is only reported when it is not already covered by a chosen bigram
    and appears for 2+ apps. Counts are distinct reviews, so one long rant
    cannot inflate a theme.

    With `corpus_df` (document frequency of each word across ALL reviews) words
    are kept only when they are over-represented in wishes ("lift"): generic
    words ("before", "little") appear everywhere and drop out, feature words
    ("landscape", "widget", "export") are concentrated in requests and stay.
    """
    n_items = max(len(items), 1)

    def _lift(key: str, k: int) -> float:
        if not corpus_df or not corpus_n:
            return WISH_MIN_LIFT
        df = min(corpus_df.get(w, 0) for w in key.split()) or 1
        return (k / n_items) / (df / corpus_n)

    bi: Dict[str, List[int]] = defaultdict(list)
    uni: Dict[str, List[int]] = defaultdict(list)
    for idx, (phrase, _app, _aid, _paid) in enumerate(items):
        toks = _content_tokens(phrase)
        for t in set(toks):
            uni[t].append(idx)
        for b in {f"{x} {y}" for x, y in zip(toks, toks[1:])}:
            bi[b].append(idx)

    def _item(key: str, idxs: List[int]) -> WishItem:
        sub = [items[i] for i in idxs]
        ex = min(sub, key=lambda s: abs(len(s[0]) - 40))
        return WishItem(
            phrase=key,
            reviews=len(idxs),
            paid=sum(1 for s in sub if s[3]),
            apps=len({s[2] for s in sub}),
            example=ex[0],
            example_app=ex[1],
        )

    chosen: List[WishItem] = []
    covered: set = set()
    seen_sets: set = set()
    for key, idxs in sorted(bi.items(), key=lambda kv: -len(kv[1])):
        if len(idxs) < 2:
            break
        if _lift(key, len(idxs)) < WISH_MIN_LIFT / 2:
            continue
        sig = frozenset(idxs)
        if sig in seen_sets:          # "frame rate" + "normal frame" = same reviews
            continue
        seen_sets.add(sig)
        chosen.append(_item(key, idxs))
        covered.update(key.split())
    for key, idxs in sorted(uni.items(), key=lambda kv: -len(kv[1])):
        if len(idxs) < 3:
            break
        if key in covered or len({items[i][2] for i in idxs}) < 2:
            continue
        if _lift(key, len(idxs)) < WISH_MIN_LIFT:
            continue
        chosen.append(_item(key, idxs))
    # Rank: paid wishes weigh double, breadth across apps breaks ties.
    chosen.sort(key=lambda w: (w.reviews + w.paid + (1 if " " in w.phrase else 0), w.apps),
                reverse=True)
    return chosen[:top]


_BRAND_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9+&]{3,}")
BRAND_MIN_CAP_RATIO = 0.6   # reviewers must capitalise it like a name >= 60% of the time


def brand_dictionary(app_names: Iterable[str]) -> Dict[str, str]:
    """lowercase brand token -> display name, from tracked apps' names.

    Uses the first word of each app name (e.g. "Duolingo: Language Lessons" ->
    duolingo). Common words that happen to start a name ("Scan", "Your") are
    filtered later by how reviewers capitalise them (see BRAND_MIN_CAP_RATIO).
    """
    out: Dict[str, str] = {}
    for name in app_names:
        m = _BRAND_TOKEN.match((name or "").strip())
        if not m:
            continue
        tok = m.group(0)
        low = tok.lower()
        if low in _COMPETITOR_STOP or low in _STOPWORDS:
            continue
        out.setdefault(low, tok)
    return out


# --------------------------------------------------------------------------- #
#  Corpus analysis (pure - testable without a database)
# --------------------------------------------------------------------------- #
@dataclass
class AppMeta:
    app_id: int
    name: str
    developer: Optional[str] = None
    genre_id: Optional[int] = None
    category: Optional[str] = None
    url: Optional[str] = None
    price: float = 0.0
    rating_avg: Optional[float] = None
    rating_count: Optional[int] = None
    in_grossing: bool = False


ReviewRow = Tuple[int, Optional[int], str, Optional[datetime]]  # app_id, rating, text, date


def analyze_corpus(
    reviews: Iterable[ReviewRow],
    meta: Dict[int, AppMeta],
    scope: str = "",
    now: Optional[datetime] = None,
    grossing_share_by_genre: Optional[Dict[int, float]] = None,
) -> WTPResult:
    now = now or datetime.utcnow()
    recent_cut = now - timedelta(days=RECENT_DAYS)

    per_app_n: Counter = Counter()
    per_app_counts: Dict[int, Counter] = defaultdict(Counter)
    per_app_any_pain: Counter = Counter()
    per_app_any_unmet: Counter = Counter()
    per_app_recent: Dict[int, List[int]] = defaultdict(lambda: [0, 0, 0, 0])  # rn, rp, on, op
    per_app_model_cues: Dict[int, Counter] = defaultdict(Counter)
    per_app_competitors: Dict[int, Counter] = defaultdict(Counter)
    per_app_paid_mentions: Counter = Counter()

    totals: Counter = Counter()
    any_money = 0
    prices: List[PriceMention] = []
    wish_items: List[Tuple[str, str, int, bool]] = []
    comp_counts: Counter = Counter()
    comp_apps: Dict[str, set] = defaultdict(set)
    evidence: Dict[str, List[Evidence]] = {s: [] for s in SIGNALS}
    month_n: Counter = Counter()
    month_pain: Counter = Counter()
    n_reviews = 0
    corpus_df: Counter = Counter()

    brands = brand_dictionary(m.name for m in meta.values())
    brand_total: Counter = Counter()
    brand_cap: Counter = Counter()
    brand_hits: List[Tuple[str, int]] = []   # (brand, reviewing app_id) in money/switch reviews
    own_brand: Dict[int, str] = {}
    for aid, mm in meta.items():
        bm = _BRAND_TOKEN.match((mm.name or "").strip())
        if bm:
            own_brand[aid] = bm.group(0).lower()

    for app_id, rating, text, rdate in reviews:
        if not text:
            continue
        n_reviews += 1
        text = normalize_text(text)
        m = meta.get(app_id) or AppMeta(app_id=app_id, name=str(app_id))
        res = classify_review(text, rating)
        per_app_n[app_id] += 1
        low = text.lower()
        corpus_df.update({t for t in _content_tokens(low)})
        if brands:
            signal_review = bool(res.signals.keys() & {
                "switching", "price_pain", "sub_fatigue", "paywall", "billing_trust",
                "pay_intent", "value_confirmed"})
            seen_b: set = set()
            for tok in _BRAND_TOKEN.findall(text):
                b = tok.lower()
                if b not in brands:
                    continue
                brand_total[b] += 1
                if tok[0].isupper():
                    brand_cap[b] += 1
                if signal_review and b != own_brand.get(app_id) and b not in seen_b:
                    seen_b.add(b)
                    brand_hits.append((b, app_id))
        for k, rx in _MODEL_CUES.items():
            if rx.search(low):
                per_app_model_cues[app_id][k] += 1

        has_pain = any(s in res.signals for s in MONEY_PAIN_SIGNALS)
        has_unmet = any(s in res.signals for s in UNMET_SIGNALS)
        if has_pain:
            per_app_any_pain[app_id] += 1
        if has_unmet:
            per_app_any_unmet[app_id] += 1
        if res.signals:
            any_money += int(has_pain or "pay_intent" in res.signals
                             or "value_confirmed" in res.signals)

        if rdate is not None:
            bucket = per_app_recent[app_id]
            if rdate >= recent_cut:
                bucket[0] += 1
                bucket[1] += int(has_pain)
            else:
                bucket[2] += 1
                bucket[3] += int(has_pain)
            mk = rdate.strftime("%Y-%m")
            month_n[mk] += 1
            month_pain[mk] += int(has_pain)

        for sig, matched in res.signals.items():
            per_app_counts[app_id][sig] += 1
            totals[sig] += 1
            if len(evidence[sig]) < MAX_EVIDENCE_PER_SIGNAL:
                pos = low.find(matched)
                if pos >= 0:
                    evidence[sig].append(Evidence(
                        signal=sig, app_id=app_id, app_name=m.name, rating=rating,
                        snippet=_snippet(text, pos, pos + len(matched)),
                        review_date=rdate,
                    ))

        if res.prices:
            per_app_paid_mentions[app_id] += 1
        for usd, period, ctx, ps, pe in res.prices:
            monthly = round(usd * _TO_MONTH[period], 2) if period else None
            prices.append(PriceMention(
                usd=usd, period=period, monthly_usd=monthly, context=ctx,
                app_id=app_id, snippet=_snippet(text, ps, pe, 200),
            ))

        paid_set = set(res.paid_wishes)
        for w in dict.fromkeys(res.wishes):
            wish_items.append((w, m.name, app_id, w in paid_set))
        for w in paid_set:
            if w not in res.wishes:
                wish_items.append((w, m.name, app_id, True))

        own = {t.lower() for t in re.findall(r"[A-Za-z]{3,}", m.name)[:2]}
        for c in set(res.competitors):
            if c.split()[0].lower() in own:
                continue
            comp_counts[c] += 1
            comp_apps[c].add(app_id)
            per_app_competitors[app_id][c] += 1

    # ---- per-app aggregation ------------------------------------------------
    weekly_by_app: Dict[int, int] = Counter(p.app_id for p in prices if p.period == "week")
    paid_monthly_by_app: Dict[int, List[float]] = defaultdict(list)
    for p in prices:
        if p.monthly_usd is not None and p.context != "willing":
            paid_monthly_by_app[p.app_id].append(p.monthly_usd)

    apps: List[AppWTP] = []
    for app_id, n in per_app_n.items():
        m = meta.get(app_id) or AppMeta(app_id=app_id, name=str(app_id))
        counts = dict(per_app_counts[app_id])
        rates = {s: counts.get(s, 0) / n for s in SIGNALS}
        pain_share = per_app_any_pain[app_id] / n
        unmet_share = per_app_any_unmet[app_id] / n
        money_pain = min(wilson_lower(per_app_any_pain[app_id], n) / PAIN_SATURATION, 1.0)
        unmet = min(wilson_lower(per_app_any_unmet[app_id], n) / UNMET_SATURATION, 1.0)
        proof = money_proof_score(
            m.in_grossing, m.price, rates["value_confirmed"],
            per_app_paid_mentions[app_id] / n,
        )
        scale = _scale(m.rating_count)
        score = wtp_score(proof, money_pain, unmet, scale)
        if n < MIN_REVIEWS_APP:
            score = round(score * n / MIN_REVIEWS_APP, 1)

        rn, rp, on, op = per_app_recent[app_id]
        recent_share = rp / rn if rn else None
        older_share = op / on if on else None
        fresh = bool(rn >= 10 and on >= 10 and recent_share is not None
                     and older_share is not None
                     and recent_share >= max(2 * older_share, older_share + 0.10))
        weekly = weekly_by_app.get(app_id, 0) >= 2 or (
            weekly_by_app.get(app_id, 0) >= 1 and n < 60)
        paid_monthly = paid_monthly_by_app.get(app_id) or []

        a = AppWTP(
            app_id=app_id, name=m.name, developer=m.developer, genre_id=m.genre_id,
            category=m.category, url=m.url, price=m.price or 0.0,
            rating_avg=m.rating_avg, rating_count=m.rating_count,
            in_grossing=m.in_grossing, n_reviews=n, counts=counts,
            rates={k: round(v, 4) for k, v in rates.items()},
            money_pain_share=round(pain_share, 4), unmet_share=round(unmet_share, 4),
            money_proof=proof, money_pain=round(money_pain, 4), unmet=round(unmet, 4),
            scale=round(scale, 4), wtp_score=score, confidence=_confidence(n),
            model=_infer_model(m.price, per_app_model_cues[app_id], weekly, m.in_grossing),
            weekly_pricing=weekly,
            median_monthly_paid=round(median(paid_monthly), 2) if paid_monthly else None,
            pain_recent_share=round(recent_share, 4) if recent_share is not None else None,
            pain_older_share=round(older_share, 4) if older_share is not None else None,
            fresh_anger=fresh,
            top_competitors=per_app_competitors[app_id].most_common(5),
        )
        a.plays = detect_plays(a)
        apps.append(a)
    apps.sort(key=lambda a: a.wtp_score, reverse=True)

    # ---- per-category aggregation -------------------------------------------
    categories: List[CategoryWTP] = []
    by_genre: Dict[int, List[AppWTP]] = defaultdict(list)
    for a in apps:
        if a.genre_id is not None:
            by_genre[a.genre_id].append(a)
    for gid, group in by_genre.items():
        n_rev = sum(a.n_reviews for a in group)
        if n_rev == 0:
            continue
        rates = {s: sum(a.counts.get(s, 0) for a in group) / n_rev for s in SIGNALS}
        contest = [a for a in group if not a.is_giant and a.n_reviews >= MIN_REVIEWS_APP] \
            or group
        w = sum(a.n_reviews for a in contest)
        cat_score = sum(a.wtp_score * a.n_reviews for a in contest) / w if w else 0.0
        best = max(contest, key=lambda a: a.wtp_score)
        play_votes: Counter = Counter()
        for a in contest:
            if a.top_play:
                play_votes[a.top_play.title] += a.top_play.strength
        ids = {a.app_id for a in group}
        cat_prices = [p for p in prices if p.app_id in ids and p.monthly_usd is not None]
        paid_m = [p.monthly_usd for p in cat_prices if p.context != "willing"
                  and p.context != "complaint"]
        comp_m = [p.monthly_usd for p in cat_prices if p.context == "complaint"]
        categories.append(CategoryWTP(
            genre_id=gid,
            category=group[0].category or str(gid),
            n_apps=len(group), n_reviews=n_rev,
            grossing_share=(grossing_share_by_genre or {}).get(gid),
            paid_app_share=round(sum(1 for a in group if a.price > 0) / len(group), 4),
            rates={k: round(v, 4) for k, v in rates.items()},
            money_pain_share=round(sum(a.money_pain_share * a.n_reviews for a in group)
                                   / n_rev, 4),
            unmet_share=round(sum(a.unmet_share * a.n_reviews for a in group) / n_rev, 4),
            wtp_score=round(cat_score, 1),
            best_app=best.name, best_app_score=best.wtp_score,
            dominant_play=play_votes.most_common(1)[0][0] if play_votes else None,
            median_monthly_paid=round(median(paid_m), 2) if paid_m else None,
            median_monthly_complaint=round(median(comp_m), 2) if comp_m else None,
            weekly_share=round(sum(1 for a in group if a.weekly_pricing) / len(group), 4),
        ))
    categories.sort(key=lambda c: c.wtp_score, reverse=True)

    # ---- corpus-level -------------------------------------------------------
    anchors = PriceAnchors(
        n=len(prices),
        willing_monthly=[p.monthly_usd for p in prices
                         if p.context == "willing" and p.monthly_usd is not None],
        complaint_monthly=[p.monthly_usd for p in prices
                           if p.context == "complaint" and p.monthly_usd is not None],
        neutral_monthly=[p.monthly_usd for p in prices
                         if p.context == "neutral" and p.monthly_usd is not None],
        one_off=[p.usd for p in prices if p.period is None],
        weekly_mentions=sum(1 for p in prices if p.period == "week"),
    )
    wishlist = cluster_wishes(wish_items, corpus_df=corpus_df, corpus_n=n_reviews)
    paid_wishlist = cluster_wishes([w for w in wish_items if w[3]], top=15,
                                   corpus_df=corpus_df, corpus_n=n_reviews)

    # Merge pattern-extracted names with dictionary brands that reviewers
    # capitalise like names (filters "scan", "collect", "value"...).
    for b, aid in brand_hits:
        tot = brand_total[b]
        if tot < 2 or brand_cap[b] / tot < BRAND_MIN_CAP_RATIO:
            continue
        disp = brands[b]
        comp_counts[disp] += 1
        comp_apps[disp].add(aid)
        per_app_competitors[aid][disp] += 1
    merged: Dict[str, Tuple[str, int, set]] = {}
    for c, n in comp_counts.items():
        key = c.split()[0].lower()
        cur = merged.get(key)
        if cur is None or n > cur[1]:
            apps_set = comp_apps[c] | (cur[2] if cur else set())
            merged[key] = (c, n + (cur[1] if cur else 0), apps_set)
        else:
            merged[key] = (cur[0], cur[1] + n, cur[2] | comp_apps[c])
    competitors = sorted(
        ((name, n, len(aset)) for name, n, aset in merged.values() if n >= 2),
        key=lambda x: (x[1], x[2]), reverse=True)[:25]
    trend = [(k, month_n[k], month_pain[k]) for k in sorted(month_n)]

    logger.info("WTP %s: %d reviews, %d apps, money signals in %d",
                scope, n_reviews, len(apps), any_money)
    return WTPResult(
        scope=scope, n_reviews=n_reviews, n_apps=len(apps),
        signal_totals={s: totals.get(s, 0) for s in SIGNALS},
        any_money_signal=any_money, apps=apps, categories=categories,
        prices=prices, anchors=anchors, wishlist=wishlist,
        paid_wishlist=paid_wishlist, competitors=competitors,
        evidence=evidence, monthly_trend=trend,
    )


# --------------------------------------------------------------------------- #
#  DB entry point
# --------------------------------------------------------------------------- #
def mine_wtp(
    genre_id: Optional[int] = None,
    app_ids: Optional[List[int]] = None,
    country: str = "us",
    max_reviews: int = 200_000,
) -> WTPResult:
    """Run WTP mining over the stored corpus.

    Scope: whole store (default), one category (`genre_id`) or an explicit
    competitor set (`app_ids`, e.g. a micro-niche). App context (grossing
    membership, rating volume) comes from each app's latest snapshot in
    `country`.
    """
    from sqlalchemy import case, func, select

    from src.db.models import App, AppSnapshot, Category, Review
    from src.db.session import session_scope

    cc = country.lower()
    with session_scope() as session:
        cat_names = dict(session.execute(select(Category.genre_id, Category.name)).all())

        latest = (
            select(AppSnapshot.app_id, func.max(AppSnapshot.id).label("sid"))
            .where(AppSnapshot.country == cc)
            .group_by(AppSnapshot.app_id)
            .subquery()
        )
        snap_rows = session.execute(
            select(AppSnapshot.app_id, AppSnapshot.genre_id, AppSnapshot.in_grossing_chart,
                   AppSnapshot.rating_avg, AppSnapshot.rating_count)
            .join(latest, latest.c.sid == AppSnapshot.id)
        ).all()
        snaps = {r[0]: r for r in snap_rows}

        app_stmt = select(App.id, App.name, App.developer, App.genre_id, App.url, App.price)
        if app_ids:
            app_stmt = app_stmt.where(App.id.in_(app_ids))
        elif genre_id is not None:
            app_stmt = app_stmt.where(App.genre_id == genre_id)
        meta: Dict[int, AppMeta] = {}
        for aid, name, dev, gid, url, price in session.execute(app_stmt).all():
            s = snaps.get(aid)
            g = gid if gid is not None else (s[1] if s else None)
            meta[aid] = AppMeta(
                app_id=aid, name=name, developer=dev, genre_id=g,
                category=cat_names.get(g), url=url, price=float(price or 0.0),
                rating_avg=s[3] if s else None, rating_count=s[4] if s else None,
                in_grossing=bool(s[2]) if s else False,
            )

        rev_stmt = (
            select(Review.app_id, Review.rating, Review.title, Review.body,
                   Review.review_date)
            .where(Review.app_id.in_(list(meta)) if meta else Review.app_id == -1)
            .order_by(Review.fetched_at.desc())
            .limit(max_reviews)
        )
        rows = session.execute(rev_stmt).all()

        # Free -> grossing share per genre (the category-level "do people pay?" proof).
        gs_rows = session.execute(
            select(AppSnapshot.genre_id,
                   func.count(),
                   func.sum(case((AppSnapshot.in_grossing_chart.is_(True), 1), else_=0)))
            .join(latest, latest.c.sid == AppSnapshot.id)
            .group_by(AppSnapshot.genre_id)
        ).all()
    grossing_share = {g: (s or 0) / n for g, n, s in gs_rows if g is not None and n}

    def _text(title: Optional[str], body: Optional[str]) -> str:
        t = (title or "").strip()
        b = (body or "").strip()
        return f"{t}. {b}" if t and b else (t or b)

    reviews = ((aid, rating, _text(title, body), rdate)
               for aid, rating, title, body, rdate in rows)
    if app_ids:
        scope = f"{len(app_ids)} apek (mikro-nisza)"
    elif genre_id is not None:
        scope = cat_names.get(genre_id, str(genre_id))
    else:
        scope = "cały sklep"
    return analyze_corpus(reviews, meta, scope=scope,
                          grossing_share_by_genre=grossing_share)

