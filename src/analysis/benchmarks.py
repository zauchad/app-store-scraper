"""Market benchmarks for subscription-app economics, per App Store category.

Reference values from public industry reports (2025 data, published 2026).
They are MEDIANS from vendor customer bases (RevenueCat ~115k apps, Adapty
~16k apps), which skew toward iOS subscription apps - good as reference
points, not as forecasts for one app. Sources:

  RC   = RevenueCat, State of Subscription Apps 2026
         https://www.revenuecat.com/state-of-subscription-apps-2026/
  AD   = Adapty, State of In-App Subscriptions 2026
         https://adapty.io/state-of-in-app-subscriptions-report/
  AT   = AppTweak, Apple Ads benchmarks 2025 (US)
         https://www.apptweak.com/en/aso-blog/apple-ads-benchmarks

Missing category values fall back to the all-apps median (flagged `fallback`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# --- All-apps medians ---------------------------------------------------------
ALL = {
    "dl_to_paid": 0.020,        # RC: download -> paid by day 35, median
    "dl_to_paid_p75": 0.050,    # RC: "good" ~5%
    "hard_paywall_dl_to_paid": 0.107,
    "freemium_dl_to_paid": 0.021,
    "rpi_y1": 0.84,             # AD: 1-year revenue per install, average app
    "asa_cpi": 4.06,            # AT: Apple Ads US median cost per install
    "asa_cpt": 1.91,
    "yearly_price": 34.80,      # RC median yearly plan
    "monthly_price": 8.00,
    "weekly_price": 5.99,
    "share_1k_mrr": 0.173,      # RC: new apps reaching $1k/month within 2 years
    "share_10k_mrr": 0.046,
    "median_y1_monthly_rev": 72.0,   # RC: typical app 1 year after launch, $/month
}

# Retention after 12 months by plan type (RC 2026, medians).
RETENTION_12M = {"year": (0.20, 0.40), "month": (0.06, 0.14), "week": (0.01, 0.02)}


@dataclass(frozen=True)
class CategoryBenchmark:
    genre_id: int
    name: str
    asa_cpi: Optional[float] = None          # AT
    asa_cpt: Optional[float] = None          # AT
    rpi_y1: Optional[float] = None           # AD 1-year revenue per install
    dl_to_paid: Optional[float] = None       # RC download->paid (D35)
    trial_to_paid: Optional[float] = None    # RC
    yearly_price: Optional[float] = None     # RC median yearly plan
    share_1k_mrr: Optional[float] = None     # RC
    notes: List[str] = field(default_factory=list)


BENCHMARKS: Dict[int, CategoryBenchmark] = {b.genre_id: b for b in [
    CategoryBenchmark(6013, "Health & Fitness", asa_cpi=3.77, asa_cpt=1.68, rpi_y1=1.21,
                      dl_to_paid=0.029, trial_to_paid=0.377, yearly_price=39.94),
    CategoryBenchmark(6000, "Business", asa_cpi=6.86, asa_cpt=3.33, dl_to_paid=0.026,
                      share_1k_mrr=0.147),
    CategoryBenchmark(6017, "Education", asa_cpi=2.91, asa_cpt=1.52, rpi_y1=1.06,
                      yearly_price=44.99),
    CategoryBenchmark(6007, "Productivity", asa_cpi=3.58, asa_cpt=1.74, rpi_y1=1.10),
    CategoryBenchmark(6002, "Utilities", asa_cpi=2.25, asa_cpt=1.23, rpi_y1=1.09,
                      notes=["Dużo apek z planem tygodniowym — wysoka rotacja."]),
    CategoryBenchmark(6008, "Photo & Video", asa_cpi=2.79, asa_cpt=1.61, rpi_y1=0.82,
                      trial_to_paid=0.222, share_1k_mrr=0.214),
    CategoryBenchmark(6012, "Lifestyle", asa_cpi=2.62, asa_cpt=1.18, rpi_y1=0.70),
    CategoryBenchmark(6016, "Entertainment", asa_cpi=4.99, asa_cpt=2.42, rpi_y1=0.59),
    CategoryBenchmark(6003, "Travel", asa_cpi=3.70, asa_cpt=1.58, trial_to_paid=0.435),
    CategoryBenchmark(6015, "Finance", asa_cpi=9.65, asa_cpt=4.17),
    CategoryBenchmark(6004, "Sports", asa_cpi=26.70, asa_cpt=14.56),
    CategoryBenchmark(6009, "News", asa_cpi=5.86, asa_cpt=2.79),
    CategoryBenchmark(6006, "Reference", asa_cpi=2.09, asa_cpt=1.14),
    CategoryBenchmark(6001, "Weather", asa_cpi=1.86, asa_cpt=1.05),
    CategoryBenchmark(6024, "Shopping", asa_cpi=1.33, asa_cpt=0.82, dl_to_paid=0.013),
]}


@dataclass
class UnitEconomics:
    genre_id: int
    cpi: float
    rpi_y1: float
    dl_to_paid: float
    yearly_price: float
    ratio: float                    # rpi_y1 / cpi  (>1 = paid installs pay back in year 1)
    verdict: str                    # "zwraca się" | "na granicy" | "nie zwraca się"
    fallback_fields: List[str]
    share_1k_mrr: float

    def mrr_at(self, installs_per_month: float, multiplier: float = 1.0) -> float:
        """Steady-state monthly revenue for a constant install flow.

        Each monthly cohort earns ~rpi_y1 over its first year, so once a year of
        cohorts has accumulated, revenue per month ~= installs/month * rpi_y1.
        `multiplier` scales conversion (e.g. 2.0 ~ top-quartile app).
        """
        return round(installs_per_month * self.rpi_y1 * multiplier, 0)


def unit_economics(genre_id: Optional[int]) -> UnitEconomics:
    b = BENCHMARKS.get(genre_id or -1)
    fallback: List[str] = []

    def pick(attr: str, key: str) -> float:
        v = getattr(b, attr, None) if b else None
        if v is None:
            fallback.append(attr)
            return ALL[key]
        return v

    cpi = pick("asa_cpi", "asa_cpi")
    rpi = pick("rpi_y1", "rpi_y1")
    conv = pick("dl_to_paid", "dl_to_paid")
    yearly = pick("yearly_price", "yearly_price")
    share = pick("share_1k_mrr", "share_1k_mrr")
    ratio = rpi / cpi if cpi else 0.0
    verdict = ("zwraca się" if ratio >= 1.0 else
               "na granicy" if ratio >= 0.5 else "nie zwraca się")
    return UnitEconomics(genre_id=genre_id or -1, cpi=cpi, rpi_y1=rpi, dl_to_paid=conv,
                         yearly_price=yearly, ratio=round(ratio, 2), verdict=verdict,
                         fallback_fields=fallback, share_1k_mrr=share)
