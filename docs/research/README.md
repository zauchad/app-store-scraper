# Research: validating app-niche monetization (December 2026)

Deep research done on 2026-12-15 to answer: *how can a solo developer prove
that people will pay in an App Store niche before building, using free or cheap
data?* It is the source of the benchmarks, thresholds and validation ladder
used by the dashboard (Start page, `src/analysis/benchmarks.py`,
`src/analysis/scorecard.py`).

| File | What it covers |
|---|---|
| [monetization-validation-2026-12.md](monetization-validation-2026-12.md) | **Final report**: conclusions, data sources, benchmarks, feature priorities, go/no-go ladder |
| [notes/tools_landscape.md](notes/tools_landscape.md) | Paid tools (Sensor Tower, Appfigures, AppTweak, AppMagic, Astro…): signals, prices, what can be replicated for free |
| [notes/free_data_sources.md](notes/free_data_sources.md) | Free endpoints verified live: App Store product page JSON, iTunes Lookup/RSS, Google Play scraper, Apple Ads API, TrustMRR, HN |
| [notes/validation_methods.md](notes/validation_methods.md) | Fake-door tests, pre-sales, Apple Ads micro-tests, Van Westendorp / Gabor-Granger, thresholds |
| [notes/monetization_benchmarks.md](notes/monetization_benchmarks.md) | RevenueCat / Adapty / AppTweak 2025 data: conversion, prices, revenue per install, CPI by category |

## Key numbers (all 2025 data, medians)

- Only **17.3%** of new subscription apps reach **$1k/month** within 2 years; **4.6%** reach $10k/month (RevenueCat 2026).
- Download → paid: **2.0%** overall, **10.7%** with a hard paywall vs **2.1%** freemium.
- Typical prices: **~$5.99/week, ~$8–10/month, ~$34.80/year**.
- 1-year revenue per install: **$0.59–1.21** depending on category (Adapty); Apple Ads US cost per install **$1.33–26.70** (AppTweak). In most categories paid installs do **not** pay back in year 1, so organic search matters most.
- Only behavior with a price attached counts as validation. Surveys, interviews and waitlists measure intent, not payment.

## Status of the report's recommendations

The report's section "What the scraper should add next" was written **before**
the features below were built. Status as of 2026-12-15:

| # | Recommendation | Status |
|---|---|---|
| 1 | In-app purchase price lists from App Store product pages | ✅ Done: `src/scraper/store_page.py`, `python run.py pricing` |
| 2 | Revenue bands for free apps with IAP | ⏳ Planned, see [ROADMAP](../../ROADMAP.md) |
| 3 | Migrate Apple Ads provider to the new API (old one ends **26 Jan 2027**) | ✅ Done: `src/scraper/apple_ads.py` (popularity in finder, micro-niches, top terms per category) |
| 4 | Category benchmark tables + unit economics | ✅ Done: `src/analysis/benchmarks.py`, Start page |
| 5 | Plan-mix classifier (weekly / monthly / annual) | 🟡 Partial: plan style inferred from IAP names and price ratios |
| 6 | Google Play cross-check | ⏳ Planned |
| 7 | Share of top-grossing held by recent entrants | ⏳ Planned |
| 8 | Validation tracker + calculators | 🟡 Partial: validation ladder with thresholds on Start page; tracker planned |
| 9 | TrustMRR API | ⏳ Backlog |
| 10 | Hacker News demand mining | ⏳ Backlog |
| — | App Store search-term finder + listing draft (added after the report) | ✅ Done: `src/analysis/keyword_finder.py` |
| — | Willingness-to-pay mining from reviews | ✅ Done: `src/analysis/wtp.py`, "Kto zapłaci?" page |

Corrections since the report:
- The legacy review RSS (`itunes.apple.com/{cc}/rss/customerreviews/...`) **returned review text** during testing in December 2026 (22k reviews collected). It is still best-effort.
- Apple Ads API access requires inviting a **separate Apple Account** with an API role; the account owner cannot use the API directly.
- Verified live on 2026-12-15 (the report could not confirm these):
  - The popularity endpoint (`POST https://api.ads.apple.com/v1/insights/apps/search-term-popularity/query` with header `X-AP-Context: adAccountId=<id>`) works on a free account with **no ad spend**.
  - It covers only about the **top 500 terms per genre and country**; the lowest listed popularity is about 48–56. Long-tail terms are not listed.
  - Keyword suggestions require the advertiser's **own** app, so competitors' apps can't be used.

Limitations: vendor benchmarks skew toward iOS subscription apps that use those
vendors; revenue estimates for individual small apps are unreliable (±50% or
worse). Treat all numbers as direction, not forecasts.
