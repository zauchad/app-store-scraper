"""SQLAlchemy models.

Design principle: every table is here to feed a *business conclusion*, not just
to store raw data. Notes on each table explain the analytical purpose.

Kept intentionally DB-agnostic (no Postgres-only types) so the exact same models
run on local SQLite and on Supabase Postgres.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Category(Base):
    """App Store category (Apple genre).

    Analytical purpose: the unit of niche discovery. `enabled=False` lets us
    exclude capital-heavy verticals (e.g. Games) from opportunity ranking.
    """

    __tablename__ = "categories"

    genre_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    is_games: Mapped[bool] = mapped_column(Boolean, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # Base cost-per-install benchmark (USD) for this vertical -> marketing math.
    base_cpi_usd: Mapped[float] = mapped_column(Float, default=3.0)

    apps: Mapped[list["App"]] = relationship(back_populates="category")


class App(Base):
    """An app we track. Identity that persists across daily snapshots."""

    __tablename__ = "apps"

    # Apple track ids now exceed 32-bit INTEGER (e.g. 6_460_258_044).
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(512))
    developer: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    genre_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("categories.genre_id"), nullable=True, index=True
    )
    price: Mapped[float] = mapped_column(Float, default=0.0)
    currency: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    icon_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    # Free signals from Lookup: app age + update cadence ("abandoned fort").
    release_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    current_version_release_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    # Publisher identity -> developer-concentration analysis (1 firm w/ 10 apps
    # is a very different niche than 10 independent firms).
    artist_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, index=True)
    # All genres the app ranks in -> cross-category positioning ("styk kategorii").
    genre_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    # Supported languages -> localization-gap analysis (English-only = opening).
    language_codes: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    screenshot_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ipad_screenshot_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    file_size_mb: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    minimum_os_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    content_rating: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # What the incumbent just shipped (competitive feature velocity).
    release_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    category: Mapped[Optional[Category]] = relationship(back_populates="apps")
    snapshots: Mapped[list["AppSnapshot"]] = relationship(back_populates="app")


class AppSnapshot(Base):
    """Point-in-time metrics for an app in a chart.

    Analytical purpose: THIS is the time series. Comparing snapshots day over day
    gives us *momentum* (rank change, review velocity) - the single best signal
    to separate a real emerging niche from static noise.
    """

    __tablename__ = "app_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("apps.id"), index=True)
    genre_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    # App Store storefront (us, pl, …) — same app can rank differently per country.
    country: Mapped[str] = mapped_column(String(8), default="us", index=True)
    chart_type: Mapped[str] = mapped_column(String(48))
    # Chart membership this run (an app can rank in several charts; chart_type
    # keeps only the best-rank one). Grossing membership = the free
    # "people actually PAY for this" monetization proxy.
    in_free_chart: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    in_grossing_chart: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    rating_avg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rating_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    # Current-version rating vs lifetime: the freshest free "app is getting
    # worse/better RIGHT NOW" signal, no history needed.
    rating_avg_current: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rating_count_current: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # Update cadence at scan time -> lets us compute "days since last update".
    current_version_release_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )

    app: Mapped[App] = relationship(back_populates="snapshots")


class Review(Base):
    """A customer review. Raw fuel for the LLM intelligence layer.

    Analytical purpose: pain points, missing features and sentiment are mined
    from here (esp. 1-3 star reviews) to produce actionable product direction.
    """

    __tablename__ = "reviews"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # Apple review id
    app_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("apps.id"), index=True)
    author: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rating: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class AppPricing(Base):
    """Competitor price list + full rating histogram, from the App Store page.

    Analytical purpose: what competitors ACTUALLY charge (IAP names + prices),
    whether they offer lifetime / weekly plans, and how unhappy their whole
    rating population is (1-2 star share). One row per fetch -> history, so
    price hikes are detectable (fresh opening when paired with angry reviews).
    """

    __tablename__ = "app_pricing"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("apps.id"), index=True)
    country: Mapped[str] = mapped_column(String(8), default="us", index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)
    ok: Mapped[bool] = mapped_column(Boolean, default=True)
    has_iap: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    # [{"name": str, "price": float|None, "price_text": str, "period": str|None}]
    iap_items: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    min_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    has_weekly: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    has_lifetime: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    # Full star histogram [5,4,3,2,1] + derived dissatisfaction share.
    rating_counts: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    low_star_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    chart_position: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    chart_caption: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)


class CategoryScore(Base):
    """Quantitative opportunity metrics per category, per run (Level 1).

    Analytical purpose: the daily, LLM-free heatmap. Answers "where is demand
    high AND incumbent quality low AND saturation low AND momentum positive?"
    Plus the marketing feasibility layer (can my budget realistically compete?).
    """

    __tablename__ = "category_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey("categories.genre_id"), index=True)
    country: Mapped[str] = mapped_column(String(8), default="us", index=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )

    # Raw aggregates (auditable)
    num_apps: Mapped[int] = mapped_column(Integer, default=0)
    avg_rating_top: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_rating_count: Mapped[int] = mapped_column(Integer, default=0)
    median_rating_count: Mapped[int] = mapped_column(Integer, default=0)
    num_strong_incumbents: Mapped[int] = mapped_column(Integer, default=0)
    num_mega_incumbents: Mapped[int] = mapped_column(Integer, default=0)
    # Update cadence: how many top incumbents look "abandoned" (>12m no update)
    # and the median days-since-update across the niche. Stale forts = openings.
    num_stale_incumbents: Mapped[int] = mapped_column(Integer, default=0)
    median_days_since_update: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    # Publisher concentration: distinct developers + share of ratings held by
    # the single biggest publisher (near 1.0 = one firm owns the niche).
    num_developers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    top_dev_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # Localization gap: share of sizeable incumbents shipping English-only.
    english_only_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # How many sizeable incumbents rate visibly worse on the CURRENT version
    # than lifetime (users souring right now = fresh opening).
    num_declining_incumbents: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    # Monetization proxies: share of top-free apps that ALSO rank in
    # top-grossing (freemium works here), and share of paid apps in the top.
    monetization_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    paid_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # Market fluidity: share of top apps released in the last ~2 years.
    # High = newcomers break in; low = ossified, incumbent-locked market.
    newcomer_share: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Normalised 0..1 component scores
    demand_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_gap_score: Mapped[float] = mapped_column(Float, default=0.0)
    low_saturation_score: Mapped[float] = mapped_column(Float, default=0.0)
    momentum_score: Mapped[float] = mapped_column(Float, default=0.0)
    # Avg rank improvement across the niche (breakout pressure); needs history.
    rank_momentum: Mapped[float] = mapped_column(Float, default=0.0)
    # 0..1 multiplier: can a lean founder realistically compete here?
    contestability: Mapped[float] = mapped_column(Float, default=1.0)

    # Final 0..100
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)

    # Marketing feasibility
    est_cpi_pln: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    est_installs_month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    marketing_cost_pln: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    success_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class Keyword(Base):
    """A candidate micro-niche expressed as an App Store search term.

    Analytical purpose: top charts are owned by giants, so real openings live at
    the keyword / long-tail level. A keyword is a *hypothesis* ("sleep tracker
    for shift workers") that we then validate quantitatively via the Search API.
    """

    __tablename__ = "keywords"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    term: Mapped[str] = mapped_column(String(256), index=True)
    genre_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="manual")  # manual|llm|seed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class KeywordScore(Base):
    """Quantitative micro-niche score for a keyword, per run.

    Same model as categories (Opportunity = attractiveness x contestability) but
    computed on the apps that actually rank for the term - so it answers: "is
    THIS specific niche winnable by a lean founder?"
    """

    __tablename__ = "keyword_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    keyword_id: Mapped[int] = mapped_column(ForeignKey("keywords.id"), index=True)
    term: Mapped[str] = mapped_column(String(256), index=True)  # denormalised
    genre_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )

    num_results: Mapped[int] = mapped_column(Integer, default=0)
    avg_rating_top: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    median_rating_count: Mapped[int] = mapped_column(Integer, default=0)
    total_rating_count: Mapped[int] = mapped_column(Integer, default=0)
    num_strong_incumbents: Mapped[int] = mapped_column(Integer, default=0)
    num_mega_incumbents: Mapped[int] = mapped_column(Integer, default=0)

    demand_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_gap_score: Mapped[float] = mapped_column(Float, default=0.0)
    low_saturation_score: Mapped[float] = mapped_column(Float, default=0.0)
    contestability: Mapped[float] = mapped_column(Float, default=1.0)
    # 0..1 search-interest proxy (autocomplete popularity); None if unknown.
    search_interest: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # 0..1 ASO difficulty of out-ranking apps already on this term.
    difficulty: Mapped[float] = mapped_column(Float, default=0.0)
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)

    est_cpi_pln: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    est_installs_month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    marketing_cost_pln: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    success_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Snapshot of the top competing apps (name, developer, rating, count).
    top_apps: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)


class SearchTermPopularity(Base):
    """Apple's official weekly search popularity (Apple Ads, top ~500/genre).

    Analytical purpose: the time series behind "which search terms are RISING"
    and "which are seasonal". Apple keeps 60+ weeks of history, so the table is
    backfilled on the first run instead of waiting months.
    """

    __tablename__ = "search_term_popularity"
    __table_args__ = (UniqueConstraint("week", "country", "genre", "term",
                                       name="uq_term_pop_week"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # The unique (week, country, genre, term) index serves the time-window
    # queries; only `term` gets its own index (history of one term).
    week: Mapped[datetime] = mapped_column(DateTime)                    # Sunday
    country: Mapped[str] = mapped_column(String(8))
    genre: Mapped[str] = mapped_column(String(32))                      # Apple enum
    term: Mapped[str] = mapped_column(String(128), index=True)
    popularity: Mapped[int] = mapped_column(Integer)                    # 1..100
    rank_in_genre: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class TermBrandCheck(Base):
    """Cache: is a search term navigational (one brand / app name)?

    Apple's top terms are mostly brands ("strava", "planet fitness"); those are
    useless as niches. One App Store search decides it, cached for 60 days.
    """

    __tablename__ = "term_brand_checks"
    __table_args__ = (UniqueConstraint("country", "term", name="uq_brand_check"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country: Mapped[str] = mapped_column(String(8))
    term: Mapped[str] = mapped_column(String(128))
    branded: Mapped[bool] = mapped_column(Boolean)
    title_spread: Mapped[int] = mapped_column(Integer, default=0)
    rules_version: Mapped[int] = mapped_column(Integer, default=1)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class NicheCandidate(Base):
    """Weekly auto-generated niche shortlist (one row per proposed search term).

    Built from Apple's most searched terms per category -> brands removed ->
    expanded into long-tail terms -> scored on opportunity, money (competitors
    charge / sit in top-grossing), trend and Google Play demand.
    """

    __tablename__ = "niche_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_week: Mapped[datetime] = mapped_column(DateTime, index=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    country: Mapped[str] = mapped_column(String(8), index=True)
    genre: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    head_term: Mapped[str] = mapped_column(String(128))
    term: Mapped[str] = mapped_column(String(160), index=True)
    score: Mapped[float] = mapped_column(Float, index=True)
    opportunity: Mapped[float] = mapped_column(Float)
    popularity: Mapped[float] = mapped_column(Float)            # 0..1
    apple_popularity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    head_popularity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    trend_delta: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    money: Mapped[Optional[float]] = mapped_column(Float, nullable=True)   # 0..1
    difficulty: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    play_top_installs: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    play_median_installs: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    android_gap: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    why: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)


class CountryGap(Base):
    """Search terms popular in a country where the top results are weak or not
    translated into the local language (cheapest entry for a solo developer)."""

    __tablename__ = "country_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_week: Mapped[datetime] = mapped_column(DateTime, index=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    country: Mapped[str] = mapped_column(String(8), index=True)
    genre: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    term: Mapped[str] = mapped_column(String(128))
    popularity: Mapped[int] = mapped_column(Integer)
    localized_share: Mapped[float] = mapped_column(Float)     # top-10 in local language
    median_ratings: Mapped[int] = mapped_column(Integer)
    difficulty: Mapped[float] = mapped_column(Float)
    gap_score: Mapped[float] = mapped_column(Float, index=True)
    top_apps: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)


class CategoryInsight(Base):
    """LLM-generated synthesis per category (Level 2 - the expensive step).

    Analytical purpose: turns hundreds of reviews into an Executive Summary,
    clustered pain points, missing features and a concrete suggested direction
    for *your* app. This is the deliverable the dashboard shows.
    """

    __tablename__ = "category_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey("categories.genre_id"), index=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )
    llm_model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reviews_analyzed: Mapped[int] = mapped_column(Integer, default=0)

    executive_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    market_saturation_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suggested_direction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Lists of {label, description, frequency/severity}
    pain_points: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    missing_features: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    raw_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)


# --------------------------------------------------------------------------- #
#  Monetization (Phase 1: credits + niche unlocks)
# --------------------------------------------------------------------------- #


class User(Base):
    """App user synced from Supabase Auth on first login."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    plan: Mapped[str] = mapped_column(String(16), default="free")
    credits_balance: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )


class CreditLedger(Base):
    """Immutable credit movements (purchases, unlocks, subscription grants)."""

    __tablename__ = "credit_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    delta: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(64))
    reference_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )


class UnlockedNiche(Base):
    """Niches a user paid to unlock (1 credit, permanent access)."""

    __tablename__ = "unlocked_niches"
    __table_args__ = (UniqueConstraint("user_id", "niche_key", name="uq_user_niche"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    niche_key: Mapped[str] = mapped_column(String(128), index=True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class WebhookEvent(Base):
    """Processed payment webhooks — idempotency guard for Lemon Squeezy."""

    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    event_name: Mapped[str] = mapped_column(String(64))
    processed_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class WebhookFailure(Base):
    """Failed webhook processing — for support and monitoring."""

    __tablename__ = "webhook_failures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_name: Mapped[str] = mapped_column(String(64), default="")
    error_message: Mapped[str] = mapped_column(String(512))
    payload_preview: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), index=True
    )


class DailyUsage(Base):
    """Per-user daily quotas (keyword scans, etc.)."""

    __tablename__ = "daily_usage"
    __table_args__ = (UniqueConstraint("user_id", "usage_date", name="uq_user_usage_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    usage_date: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    keyword_scans: Mapped[int] = mapped_column(Integer, default=0)


class PendingGrant(Base):
    """Paid credits waiting for an account.

    Analytical purpose: a purchase made outside a logged-in session (Product Hunt
    link, shared pricing page) has no Supabase user_id. Instead of dropping the
    payment we park it on the buyer's e-mail and claim it the moment that e-mail
    logs in for the first time.
    """

    __tablename__ = "pending_grants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    credits: Mapped[int] = mapped_column(Integer, default=0)
    plan: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    niche_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reason: Mapped[str] = mapped_column(String(64), default="")
    reference_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    claimed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    claimed_by: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)


class FunnelEvent(Base):
    """Signup → paywall → purchase funnel steps.

    Analytical purpose: the only way to tell *where* buyers drop off. Deliberately
    minimal (no PII beyond the user id) and written fire-and-forget: a failed
    insert must never break a page render or a webhook.
    """

    __tablename__ = "funnel_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event: Mapped[str] = mapped_column(String(32), index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    detail: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)
