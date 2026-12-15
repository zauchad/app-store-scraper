# Mobile app monetization benchmarks by category (2025–2026)

How to read this file
- **RC-2026** = RevenueCat "State of Subscription Apps 2026". Covers calendar 2025. 115k+ apps, $16B+ revenue, 1B+ transactions. Published March 2026. — [RevenueCat SOSA 2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **RC-2025** = RevenueCat "State of Subscription Apps 2025". Covers calendar 2024. 75k+ apps, $10B+ revenue. — [RevenueCat SOSA 2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **AD-2026** = Adapty "State of In-App Subscriptions 2026". Covers 2025. 16k+ apps, about $3B gross revenue, mostly App Store. — [Adapty 2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **AD-2025** = Adapty 2025 report. Covers 2024. 11k+ apps, $1.9B revenue. — [Adapty 2025 summary](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)

Sample bias
- Both RevenueCat and Adapty sample only apps that use their SDKs. That means subscription apps, skewed toward indie and small-to-mid apps, iOS-heavy, and teams that already monetize.
- Apps with no paywall and the largest incumbents (Netflix, Spotify) are largely absent.
- RevenueCat medians include many hobby apps, so its medians are low and its P75/P90 are "good". Adapty's sample skews toward revenue-optimizing teams, so its averages run higher.
- Neither dataset is adjusted for PPP.
- The two datasets use different metric definitions. Do not mix them in one formula without labeling the source.
- Data was extracted from public report web pages via automated fetching. Several RC pages contradict themselves internally, and those cases are flagged below.

---

## 1. Conversion funnel benchmarks (download→trial, trial→paid, download→paid)

### Takeaway
Typical 2025 medians:
- Download→paid at Day 35: about 2% (RevenueCat, median app). Top quartile is about 5–6%. Hard-paywall apps reach about 10–12%.
- Download→trial: about 5–9%.
- Trial→paid: about 25–45%, depending on category and trial length.

Health & Fitness and Business convert best. Gaming, Shopping and Photo & Video convert worst at trial→paid.

### Cited Findings

**Table 1a: Download→trial (D30) by category, RC-2026 (2025 data), medians**

| Category | Median | Top quartile / notes |
|---|---|---|
| Business | 9.1% | >16.2% |
| Health & Fitness | 6.9% | top performers >23% |
| Education | 6.5% | |
| Utilities | 6.5% | |
| Gaming | 4.4% | |
| Travel | 4.1% | |
| Media & Entertainment | 4.0% | |
| Most non-gaming categories | 5–6% | |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 1b: Download→paid (D35), RC-2026, medians**

| Segment | Median | Upper bands |
|---|---|---|
| All apps (global) | 2.0% | |
| Health & Fitness | 2.9% | P75 >6.2% |
| Business | 2.6% | P75 >5.0% |
| Shopping | 1.3% | |
| Gaming | 1.0% | P75 >2.3% |
| North America users | 2.8% | P75 >6.0%, P90 10.9% |
| Asia-Pacific | 2.4% | P75 >5.1% |
| IN/SEA | 0.7% | P75 >1.9% |
| Hard paywall | 10.7% | P75 >20%, P90 38.7% |
| Freemium | 2.1% | P75 >4.5% |
| High-priced apps | 2.8% | P90 13.5% |
| Mid-priced apps | 2.0% | |
| Low-priced apps | 1.4% | |
| App Store | 2.6% | |
| Google Play | 0.9% | |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

The prior year (RC-2025, 2024 data) had hard paywall at 12.11% and freemium at 2.18%. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)

**Table 1c: Trial→paid by category, RC-2026 (2025 data)**

| Category | Median | Top quartile |
|---|---|---|
| Travel | 43.5% | >62.4% |
| Health & Fitness | 37.7% | >51.4% |
| Gaming | 25.0% | >39.8% |
| Photo & Video | 22.2% | >33.1% |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

- **RC-2025 trial→paid by category (2024 data).** Travel 48.7%, Media & Entertainment 43.8%, Health & Fitness 39.9% (P90 68.3%). On Google Play, Business 42.6% and Media & Entertainment 41.2%. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **Trial→paid by region, RC-2026.** North America 34.2% (P75 >47.9%), Asia-Pacific 31.9%, Western Europe 29.7%, LatAm/MEA/ROW about 20–23%, IN/SEA 15.2%. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Trial→paid by store, RC-2026.** App Store 32.6%, Google Play 32.5%. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Trial→paid by price tier, RC-2025.** Low-priced 47.8%, high-priced 28.4%. Download→trial runs the other way: high-priced 9.8%, low-priced 4.3%. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **Adapty global funnel, AD-2026 (2025).**
  - Install→trial 11.2%; trial→paid 27.8%.
  - North America install→trial 14.5%, other regions 7.6–10.2%.
  - AI apps: install→trial 5.31% vs 10.92% average, and trial→paid 20.6% vs 25.59%.
  - — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Platform gap, AD-2026.** iOS install→paid is about 3x Android. For annual plans it is about 3.6x. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Onboarding paywall, AD-2026.** An onboarding paywall with a trial gives 1.78% average install→paid, the best placement. In-app paywalls convert 1.60% vs 1.10% on web. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Timing, RC-2026.**
  - Day-0 share of trial starts: about 78–90% by category (Business 89.9%, Productivity 78%).
  - 50.6% of paid conversions happen on Day 0 (Productivity about 71.9%, Education 28.5%).
  - — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Timing, AD-2026.** About 90% of trial starts happen on Day 0. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Hard vs soft paywall: conflict.**
  - RevenueCat: hard paywalls convert about 5–6x freemium on D35 download→paid, and RPI is about 8x.
  - Adapty: "soft paywalls convert nearly 50% better than hard paywalls", while hard paywalls give about 21% higher 1-year LTV.
  - The definitions likely differ. RevenueCat means hard paywall vs freemium. Adapty probably means closable vs non-closable onboarding paywalls.
  - — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/); [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Suspect AD-2025 figure.** AD-2025's summary page states "install-to-paid (no trial): 18–38%, highest in Lifestyle and Productivity". This is implausible as an install-based rate. It is likely a share of purchases, or a mislabeled paywall-view conversion. Do not use it as a benchmark. — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)

### Inferences
- **Reference values for a niche tool (iOS, Western market, freemium):**

  | Benchmark | Download→paid D35 |
  |---|---|
  | Poor | <1% |
  | Median | about 2% |
  | Good | about 5% |
  | Excellent | about 10% |

  Hard-paywall apps should be held to roughly 5x these bars.
- Categories with "professional" or high-stakes intent (Business, Health & Fitness) beat entertainment categories (Gaming, Media, Photo & Video) at every funnel stage. Their trial→paid gap is about 1.5–2x.

### Gaps
- Full category tables for Productivity, Utilities, Lifestyle, Finance and Photo & Video download→paid sit in charts or gated PDFs. They were not available in page text.
- No Poland-specific conversion data was found. CEE falls inside "Rest of World" or "Western Europe" depending on the RC definition, and this was not confirmed.

---

## 2. Pricing benchmarks by plan, category and region

### Takeaway
Typical 2025 medians:
- About $5–6/week, $8–10/month, and $30–40/year (RevenueCat).
- Adapty's revenue-weighted averages run higher: about $8/week, $13–15/month, $42–45/year.
- Europe has become as expensive as, or more expensive than, the US in nominal terms.

### Cited Findings

**Table 2a: Median price by plan, RC-2026 (2025 data)**

| Plan | Most common | Median | High (top percentile) |
|---|---|---|---|
| Weekly | $5 | $5–5.99 | $10 |
| Monthly | $10 | $8 (was $7) | $22.70 |
| Yearly | $30 | $34.80 (was $31.60) | about $90 |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 2b: Median price by category, RC-2026**

| Category | Weekly | Monthly | Yearly |
|---|---|---|---|
| Health & Fitness | $4.99 | $9.99 | $39.94 |
| Gaming | $5.81 | $4.99 | $24.99 |
| Education | – | $9.99 | $44.99 (highest) |
| Social & Lifestyle | – | $9.99 | – |
| Business | $6.89 (highest weekly) | – | – |
| Travel | lowest | – | $20–29.99 (lowest) |

Yearly prices cluster at $29.99 or $39.99 in 8 of 11 categories. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 2c: Median price by region, RC-2026**

| Region | Weekly | Monthly | Yearly |
|---|---|---|---|
| North America | $6.99 | $9.99 | $39.99 |
| Western Europe | $7.03 | – | $39.44 (App Store $40.12) |
| Asia-Pacific | $6.49 | App Store $6.69 / Play $7.48 | – |
| IN/SEA | about $4.61 | $3.75 | $18.32 |

IN/SEA prices run at 46–54% of top-tier markets. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 2d: Average price by plan, AD-2025 (2024 data)**

| Plan | US | Europe |
|---|---|---|
| Weekly | $8.1 | $8.3 |
| Monthly | $15.2 | $13.3 |
| Annual | $44.6 | $42.0 |

- Lifestyle monthly averages $18.
- Annual-to-weekly price multiple: about 6x in Utilities and Photo & Video, about 5x in Education and Health & Fitness.
- — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)

**Regional pricing, AD-2026 (2025 data)**
- European prices rose about 18% YoY. Europe overtook North America as the most expensive region for weekly, monthly and annual plans.
- Pricing index (US = 1.0):

  | Index | Countries |
  |---|---|
  | 1.2 | UK, France, Germany, Italy, Spain |
  | 0.9 | Canada, Brazil |
  | 0.8 | Japan, Australia |
  | 0.7 | Turkey, Indonesia |
  | 0.6 | India |

- European Utilities annual prices rose 70.5% in two years.
- The median annual plan costs about 3x the monthly plan.
- — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

**Poland**
- Adapty's pricing index places Poland's weekly median about 38% above the US in nominal terms (VAT included). — [Adapty pricing index PDF](https://uploads.adapty.io/adapty_pricing_index.pdf). This came via a search snippet and was not verified in the PDF.
- Apple adjusted automatic prices for Poland, Switzerland and Türkiye on 17 Nov 2025. Auto-renewable subscriptions were excluded. — [9to5Mac 2025](https://9to5mac.com/2025/10/30/new-app-store-prices-for-poland-switzerland-and-turkiye-coming-november-17/)
- Subscription price increases in Poland, Austria and Germany require customer consent. — [Apple Developer news](https://developer.apple.com/news/?id=nomqoqfm). The year was not confirmed.

**Price tier effects**
- **Conversion.** High-priced apps have higher download→trial and download→paid but lower trial→paid. In RC-2025, trial→paid was 28.4% for high-priced apps vs 47.8% for low-priced. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **Year-1 LTV per payer.** High-priced apps reach $62.19, mid $28.75, low $10.69 (RC-2026). — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Expert view.** RevenueCat commentary suggests $99.99+/yr for Health, Business and Education. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **Monthly price sensitivity.** Monthly conversion drops about 53% when moving from low to mid price. Higher-priced weekly tiers renew about 12% better at first renewal. Weekly plans convert about 2–7x better than annual. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Price tests.** Price-change experiments produced an LTV uplift in 45.5% of tests and a conversion uplift in 28.3%. Localization tests did best: 62.3% LTV uplift. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

### Inferences
- Default reference prices for a niche tool (US/EU, 2025): $5.99/week, $9.99/month, $39.99/year.
- "Premium" niches (Business, Education, H&F prosumer) can sustain $60–100+/year.
- For PL/CEE, Apple's nominal tiers are not lower than the US. Real willingness to pay is lower, but no measured PL conversion data was found.
- Price sensitivity is concentrated in monthly plans. Weekly buyers appear price-insensitive: impulse purchases, often from paid acquisition.

### Gaps
- No verified PPP-adjusted Poland benchmark.
- Category-level medians for Productivity, Utilities and Photo & Video come only from AD-2025 averages, not RC medians.

---

## 3. Plan mix (weekly / monthly / annual / lifetime)

### Takeaway
- **Overall.** Weekly, monthly and annual are now roughly a third each by subscription volume (RC). Adapty sees weekly at about half of subscriptions and more than half of revenue in its sample.
- **Annual-led categories.** Health & Fitness and Education skew annual.
- **Weekly-led categories.** Gaming, plus (in Adapty's sample) Utilities, Photo & Video and Productivity, skew weekly.
- **AI apps.** AI apps skew monthly.

### Cited Findings
- **RC-2026 overall mix.** The annual share of subscriptions fell from 41.4% to 33.6% YoY, leaving weekly, monthly and annual at about a third each. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **RC-2026 mix by category (volume).** Gaming 82% weekly; Health & Fitness 68% annual; Education, Travel and Shopping 59–66% annual; Productivity 77% monthly. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
  - **Conflict.** A later section of the same RC page swaps these, listing Productivity 77% yearly and H&F 68% monthly. The first version matches RC-2025 (H&F 67% yearly) and is more plausible.
- **RC-2025 mix (2024 data).** H&F 67% yearly, Travel 65% yearly, Gaming 78% weekly. Yearly was the largest share in 7 of 12 categories. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **Monetization mix, RC-2026.**
  - 63.5% subscription-only; 23.2% add lifetime; 10.7% add consumables.
  - Photo & Video has the highest subscription + lifetime combo at 33.0%.
  - Business is 76.5% subscription-only.
  - — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **AI vs non-AI plan mix, RC-2026.** AI apps: 59.8% monthly, 24% yearly, 15% weekly. Non-AI apps: 41.8% yearly, 30.3% weekly, 26.2% monthly. 27.1% of apps are AI-powered (Photo & Video 61.4%, Productivity 41.1%). — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Weekly plans, Adapty.**
  - About 55.5% of revenue in 2025 (AD-2026). — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
  - More than 50% of revenue in Productivity, Utilities and Photo & Video (AD-2025). — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)
- **One-time purchases.** One-time purchases (consumables and lifetime) grew from 6.4% (2023) to 10.3% (2025) of revenue. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Plan types by RPI, RC-2026.** Apps whose top-selling plan is yearly earn D60 RPI of $0.46, vs $0.29 for monthly-led, $0.32 for weekly-led and $0.24 for lifetime-led. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

### Inferences
- Weekly dominance in Utilities and Photo & Video signals paid-acquisition-driven "scanner/cleaner/editor" economics with very low retention (see §4).
- Annual dominance signals a long-term goal-oriented need: fitness, learning.
- A niche where the top apps sell mainly weekly plans is monetizable mostly through paid UA, which needs capital.
- A niche where top apps sell annual plans favors organic or ASO-led indie entry.

### Gaps
- Superwall, Purchasely and Qonversion published no public 2025 numeric benchmarks that I could find. Searches returned Adapty and RevenueCat only.

---

## 4. Retention and churn

### Takeaway
- **12-month retention of new payers (median, 2025).** Annual about 20–40% (RC: about 27–31% median). Monthly about 6–14%. Weekly about 1–3%.
- **Trend.** Retention fell year over year.
- **AI apps.** AI apps retain about 30% worse.
- **Category.** The category effect is smaller than the plan-type effect.

### Cited Findings

**Table 4a: Year-1 retention by plan, RC-2026 (2025 data)**

| Plan | Median | Top quartile | Trend 2023→2024 |
|---|---|---|---|
| Yearly | 20–40% by category | 32–59% | 31% → 28% |
| Monthly | 6–14% | 11–25% | 10% → 8% |
| Weekly | 1–2% | | 1.7% → 1.2% |

- Yearly retention by category: Travel 39%, Productivity 23%, Social & Lifestyle about 25%.
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Year-1 retention, other cuts (RC-2026)**
- **Yearly plans by price tier.** Low 36%, mid 26%, high 23%.
- **By access model.** Freemium: yearly 28%, monthly 8%. Hard paywall: yearly 27%, monthly 9%.
- **AI vs non-AI.** Annual 21.1% vs 30.7%; monthly 6.1% vs 9.5%; weekly 1.2% vs 1.7%.
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**RC-2025 figures (2024 data, different definition — not comparable)**
- RC-2025 reports Year-1 retention of yearly 44.1%, monthly 17.0% and weekly 3.4%.
- These are much higher than the RC-2026 figures. They likely measure a different cohort definition, so treat them as non-comparable. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)

**Renewals and cancellations (RC-2026)**
- Active renewal rate: yearly 83.4%, monthly 39.2%, weekly 18.7%. Health & Fitness yearly 86.4%; Productivity yearly 85.6%.
- First yearly renewal by category ranges from 23% (Productivity) to 40% (Business).
- 35% of annual cancellations occur in Month 1. About 72% of annual subscribers cancelled within Year 1 (up from about 56%).
- Reactivation within a year: monthly 20%, weekly 9%, annual 5%.
- Refunds: Productivity 4.7% (highest); Travel 2.5%; most categories 3–4%.
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/); [RC blog 2026](https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026)

**Adapty retention figures**
- **AD-2026.** Renewal retention: 1st 59.2%, 2nd 45.1%, 3rd 37.1%, 5th 27.6%. Trials lift one-year retention on weekly plans by 43%. One-year retention: Productivity about 14% average; Utilities annual 22.1%. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **AD-2025.** 65% of weekly subscribers cancel within 30 days and 5% remain active at one year. Monthly: 43% retained at day 90 and 17% at one year. — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)

### Inferences
- Rule of thumb for LTV modeling: an annual payer pays about 1.3 years on average, and a monthly payer about 3–5 months.
- A weekly payer pays about 4–8 weeks. This follows from first-renewal rates of 35–55% and 1-year retention of about 1–3%.

### Gaps
- No numeric category breakdown of monthly-plan retention for Utilities, Lifestyle or Education in public text.

---

## 5. Revenue per install (RPI) and LTV per payer, by category

### Takeaway
- **Day-60 RPI.** The median app earns about $0.34 per install by Day 60 (RC). Health & Fitness leads at $0.66, Business $0.50, Gaming $0.14.
- **Year-1 LTV per payer.** About $23 median. Business and H&F reach about $35; Productivity about $25; Education about $23; Gaming about $11.
- **Adapty's install-LTV ranking.** H&F > Productivity ≈ Utilities ≈ Education > Photo & Video > Lifestyle > Entertainment.

### Cited Findings

**Table 5a: RPI and Year-1 realized LTV per payer, RC-2026 (2025 data, medians)**

| Segment | D14 RPI | D60 RPI | Y1 RLTV / payer |
|---|---|---|---|
| All apps | $0.23 | $0.34 | about $23 (P75 >$44) |
| Health & Fitness | $0.48 | $0.66 | $35.64 (M1 $24.23) |
| Business | $0.31 | $0.50 | $35.48 (P75 >$69.19) |
| Education | $0.30 | – | $22.82 |
| Productivity | – | – | $24.95 |
| Gaming | $0.08 | $0.14 | $11.22 |
| North America | $0.38 | $0.55 (P90 $3.19) | $26.07 |
| Western Europe | $0.25 | $0.33 (Europe) | $26.64 |
| IN/SEA | $0.08 | $0.11 | $19.32 |
| Hard paywall | $2.32 | $3.09 | – |
| Freemium | $0.27 | $0.38 | – |
| High price | $0.61 | $0.94 | $62.19 |
| Low price | $0.08 | $0.11 | $10.69 |
| AI apps | – | – | $30.16 (vs non-AI $21.37) |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 5b: Install LTV (1-year, median) by category, AD-2026 (2025 data)**

| Category | 1-yr LTV per install | 1-yr LTV per payer (all plans) |
|---|---|---|
| Health & Fitness | $1.21 | – |
| Productivity | $1.10 | $46.97 |
| Utilities | $1.09 | $46.30 |
| Education | $1.06 | $45.10 |
| Photo & Video | $0.82 | – |
| Graphics & Design | $0.78 | – |
| Lifestyle | $0.70 | – |
| Entertainment | $0.59 | – |
| AI apps | $1.44 | (avg app $0.84) |

Source: [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

**Other LTV figures**
- **AD-2025 12-month LTV per customer by plan.**

  | Plan | Category and LTV |
  |---|---|
  | Weekly | Utilities $58.4; Productivity $53.2 |
  | Annual | H&F $46.1; Education $45.8; Photo & Video $42.4 |
  | Monthly | Lifestyle $42.8 |

  — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)
- **AD-2026 median 1-year LTV per payer by country.** Switzerland $28.5, UK $23.6, US $19.9, Mexico $17.6. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **RC-2025 (2024 data) for comparison.** D60 RPI: median $0.31, H&F $0.63 (P90 $4.19), Education $0.40 (P90 $3.13), AI apps $0.63. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)

### Inferences
- **Adapty vs RevenueCat.** Adapty's LTV-per-payer figures (about $45) run about 2x RevenueCat's (about $23–35). This fits Adapty's sample of more optimized apps and its different LTV definition. Pick one source per metric.
- **Back-of-envelope revenue formula.** Expected 1-year revenue ≈ downloads × install-LTV (about $0.3–1.2 depending on category).
- **Example.** A niche whose top app gets about 10k downloads/month at a median install-LTV of about $0.5–1 yields about $5–10k/month gross before store fees. This is an inference, not a benchmark.

### Gaps
- No public RC D60 RPI values for Productivity, Utilities, Photo & Video or Lifestyle in page text.

---

## 6. Acquisition cost (CPI) and payback

### Takeaway
US Apple Ads (search) median CPI in 2025:

| CPI band | Categories |
|---|---|
| About $2–4 | Utilities, Lifestyle, Photo & Video, Education, Productivity, Health & Fitness |
| About $7–10 | Finance, Business |
| About $27 | Sports (highest) |

Compare these with D60 RPI of about $0.3–0.7: paid acquisition rarely pays back quickly for a median app.

### Cited Findings

**Table 6a: Apple Ads US search results, 2025 medians (AppTweak, about 2,800 US advertisers)**

| Category | CPT | CPI | Tap→install CR | TTR |
|---|---|---|---|---|
| Sports | $14.56 | $26.70 | 63.8% | 5.8% |
| Finance | $4.17 | $9.65 | 50.7% | 5.6% |
| Business | $3.33 | $6.86 | 55.6% | 7.8% |
| News | $2.79 | $5.86 | 50.8% | 3.0% |
| Entertainment | $2.42 | $4.99 | 57.9% | 7.6% |
| Games | $2.03 | $4.63 | 61.8% | 9.3% |
| Health & Fitness | $1.68 | $3.77 | 50.3% | 7.5% |
| Travel | $1.58 | $3.70 | 50.5% | 4.7% |
| Productivity | $1.74 | $3.58 | 56.5% | 8.3% |
| Education | $1.52 | $2.91 | 56.4% | 8.3% |
| Photo & Video | $1.61 | $2.79 | 67.5% | 11.5% |
| Lifestyle | $1.18 | $2.62 | 54.8% | 7.4% |
| Utilities | $1.23 | $2.25 | 63.2% | 10.6% |
| Reference | $1.14 | $2.09 | 57.5% | 9.8% |
| Weather | $1.05 | $1.86 | 60.9% | 8.9% |
| Shopping | $0.82 | $1.33 | 58.9% | 12.3% |

Source: [AppTweak Apple Ads benchmarks 2026 report (2025 data)](https://www.apptweak.com/en/aso-blog/apple-ads-benchmarks?format=md)

- **Country CPI, Apple Ads 2025.** US $4.06, UK $2.60, Japan $2.57, Canada $2.24, Germany $2.14, France $1.78. Poland is not shown. — [AppTweak](https://www.apptweak.com/en/aso-blog/apple-ads-benchmarks?format=md)
- **Niche-level Apple Ads CPA, Adapty 2026.**
  - Across 58 subscription niches: median $1.43, range $0.34 (Screen Recorder) to $10.34 (Exam Preparation).
  - Examples: PDF Reader $4.31, Yoga $3.97, Calorie tracker $2.69.
  - — [Adapty Apple Ads by niche](https://adapty.io/blog/apple-ads-benchmarks-by-niche/)
- **RC-2025 on CPI.** iOS CPI in North America is up to about 3x Google Play in some categories. Photo & Video iOS top-quartile CPI is above $14. — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)
- **ROAS and payback.** There is no measured public ROAS benchmark for subscription apps.
  - Adapty: about 0.3–0.5x at D7 and 1.0–2.0x at D30. Vendor figure, methodology not shown. — [Adapty ROAS](https://adapty.io/blog/what-is-roas/)
  - Moburst: B2C subscription apps recover CAC in about 4–5 months, and under 12 months counts as healthy. Opinion. — [Moburst](https://www.moburst.com/blog/mobile-marketing-saas-subscription-brands/)
  - LTV:CAC rule of thumb is about 3:1. — [Adapty glossary](https://adapty.io/glossary/roas/)

### Inferences
- **Paid-UA viability check.** Divide the niche's CPI by the category RPI. For H&F, $3.77 CPI ÷ $0.66 D60 RPI ≈ 5.7x. A median app would need about 6 months or more of retained revenue, or a hard paywall (D60 RPI about $3), to break even.
- **Organic-first.** Indie niches should therefore be judged on organic and ASO demand, not paid UA.

### Gaps
- Liftoff, AppsFlyer and Business of Apps 2025 CPI-by-category tables for non-gaming apps were not retrieved. AppTweak covers Apple Ads only, which is not blended CPI.
- No CPI data for Poland.

---

## 7. Revenue distribution and the indie long tail

### Takeaway
The market is extremely top-heavy:
- **RevenueCat.** About 17% of new subscription apps reach $1k/month within 2 years, and about 4.6% reach $10k/month. The median app earns about $72/month one year after launch.
- **Adapty.** The top 10% of apps take about 94.5% of revenue.
- **Supply.** New launches grew about 7x in 4 years.

### Cited Findings

**Table 7a: Share of new apps reaching monthly revenue milestones within 2 years, RC-2026**

| Category | ≥$1k/month | ≥$10k/month | Median days to $1k |
|---|---|---|---|
| All | 17.3% (2024: 19%) | 4.6% (2024: 5.3%) | 58 |
| Photo & Video | 21.4% | 7.3% | – |
| Gaming | 20.0% | 8.9% | 32 |
| Business | 14.7% | 1.6% | 113 |
| Social & Lifestyle | – | – | 45 |

- About 75% of apps that reach $1k never reach $10k.
- 59% of apps reaching $1k go on to reach $2.5k. — [9to5Mac 2026](https://9to5mac.com/2026/03/04/new-report-looks-into-the-sustainability-of-the-subscription-app-market-for-2026/)
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Table 7b: Monthly revenue one year after launch, RC-2026**

| Segment | Median | P75 | P90 |
|---|---|---|---|
| All | about $72 | >$429 | >$2,574 |
| Photo & Video | $124 | – | >$3,600 |
| Gaming | $56 | – | $4,554 |
| Travel | $35 | – | $822 |

Source: [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Market growth and supply (RC-2026)**
- YoY MRR growth: median 5.3%; top 25% +80%; top 10% +306%; bottom 25% −33%.
- New subscription app launches rose from about 2,000/month (Jan 2022) to 14,700+/month (Jan 2026). About 77% launch on iOS.
- Apps launched before 2020 earn 69% of subscription revenue; apps launched in 2025 or later earn 3%.
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**RC-2025 (2024 data)**
- Top 5% of new apps earn about $8,880 in their first year; the bottom 25% earn ≤$19.
- About 20% reach $1k and about 5% reach $10k. Photo & Video: 27.6% reach $1k and 8.75% reach $10k.
- — [RC-2025](https://www.revenuecat.com/state-of-subscription-apps-2025/)

**Adapty concentration (AD-2026)**
- Top 10% of apps earn 94.5% of revenue (2023: 92.7%). Lifestyle is the most concentrated category at 97.9%.
- 58% of new apps earn under $1k in year one; 7.9% reach $100k.
- The number of new apps grew 31%, while median monthly revenue per new app fell 22%.
- iOS is about 85% of subscription revenue.
- — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

**Market totals and other datasets**
- **Market size.** Sensor Tower State of Mobile 2026: global IAP revenue $167B in 2025 (+10.6%). Non-game apps overtook games for the first time: $85.6B (+21%) vs $81.8B. GenAI IAP was about $4.3–5B (sources differ). — [TechCrunch Jan 2026](https://techcrunch.com/2026/01/21/consumers-spent-more-on-mobile-apps-than-games-in-2025-driven-by-ai-app-adoption); [PocketGamer.biz](https://www.pocketgamer.biz/global-mobile-in-app-purchase-revenue-hit-167bn-in-2025)
- **Independent verified-revenue dataset.** TrustMRR / BigIdeasDB covers about 2,100 apps with verified revenue: 28.5% earn $0, 12.3% reach $1k/month, 2.8% reach $10k/month. Lower quality: self-selected sample, not isolated to indies. — [BigIdeasDB](https://bigideasdb.com/how-much-money-do-apps-make)

### Inferences
- **Base rate for a niche tool.** A random new subscription app has about a 1-in-6 chance of reaching $1k/month and about a 1-in-20 chance of reaching $10k/month within 2 years. Categories shift this only modestly, ranging about 15–21% for $1k.
- **Incumbents are entrenched.** Pre-2020 apps hold 69% of revenue. Niche validation should therefore weigh the revenue of apps launched in the last 1–3 years, not the top-grossing incumbents.

### Gaps
- No Appfigures 2025 indie-earnings report was found in search.
- No Poland/CEE-specific earnings distribution.

---

## 8. Trial strategy and pricing elasticity evidence

### Takeaway
- **Trial length.** Longer trials (17–32 days) convert about 70% better than ≤4-day trials (42.5% vs 25.5%). Yet short trials are becoming more common.
- **Trials and LTV.** Trials raise LTV and retention, especially for weekly plans, but do not raise early conversion (Adapty).
- **Price level vs LTV.** Higher price points lower trial→paid but raise LTV 3–6x.

### Cited Findings

**Trial length (RC-2026)**
- Trial→paid by length: ≤4 days 25.5%; 5–9 days 37.4%; 10–16 days about 35.4%; 17–32 days 42.5%.
- Share of apps using ≤4-day trials rose from 42.1% to 46.5%.
- 55.4% of 3-day-trial cancellations happen on Day 0.
- — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Trial effects (Adapty)**
- **AD-2026.** Weekly + trial is the highest-LTV paywall setup, at about 1.5x the average. Trials lift first renewal by 8–60%. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **AD-2025.**
  - Day-30 retention of weekly subscribers: 23% without a trial vs 42% with a trial.
  - Trial users have up to 64% higher LTV.
  - Trials do not improve early conversion.
  - — [AD-2025](https://adapty.io/blog/state-of-in-app-subscriptions-2025-in-10-minutes/)
- **Conflict, AD-2026 Lifestyle.** In Lifestyle, trial users are about 21% less valuable than direct buyers. Productivity direct buyers have LTV of $56.95 vs $49.13 for trial users. This contradicts the general claim that trials raise LTV, so the effect is category-dependent. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

**Discounts and intro offers**
- Median intro discount is −50%. About 30% of new payers come via intro offers. Top performers use offers for 0–10% of payers. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- About 9 in 10 subscriptions sell at full price. — [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)

**Regional paywalls (practitioner reports cited by RC-2026)**
- A Japan-specific paywall beat the US layout by more than 20%.
- In LatAm, showing the yearly price as a monthly equivalent raised trial starts by 30%.
- A reverse trial lifted freemium conversion from 0.4% to 4.5%.
- These are anecdotal case studies. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

**Lifetime purchases**
- 23.2% of apps sell subscriptions plus lifetime; Photo & Video leads at 33%. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- Lifetime-led apps have the lowest D60 RPI at $0.24, vs $0.46 for yearly-led apps. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

### Inferences
- **Lifetime.** Lifetime works as an add-on anchor, not as the primary plan.
- **Trial length.** A 7-day trial is the sensible default. Long trials suit high-consideration niches such as education and business.

### Gaps
- No rigorous public elasticity curves; the evidence is vendor A/B summaries.

---

## 9. Signals that predict niche monetizability

### Takeaway
The data consistently favors niches with five traits:
- Professional or prosumer intent (Business: highest trial start, high LTV)
- A recurring, long-horizon goal (H&F, Education: annual-plan dominance, best RPI)
- High-stakes outcomes (exam prep: high CPI because LTV supports it)
- iOS / North America / Western Europe audiences
- AI-powered value (higher LTV, worse retention)

Entertainment, social and casual niches monetize worse per user. Utility and Photo & Video niches monetize via weekly-plan paid UA with very low retention.

### Cited Findings
- **Business.** Business has the highest download→trial (9.1%), Y1 RLTV of $35.48 (best apps >$120), and the lowest refund and churn profile. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Recurring-goal categories.** H&F leads D60 RPI ($0.66) and annual-plan share (68%). Education has the highest median yearly price ($44.99). — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **High-stakes niches.** Exam Preparation and Study are the most expensive Apple Ads niches (CPA about $10.3), implying advertisers can recoup it. — [Adapty niche benchmarks](https://adapty.io/blog/apple-ads-benchmarks-by-niche/)
- **Price level.** High-priced apps reach Y1 LTV of $62.19 vs $10.69 for low-priced, and convert better to trial (8.9% vs 4.4%). Pricing confidence is itself a positive signal. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **AI apps.** AI apps have about 41% higher LTV per payer but about 30% faster churn. AI install-LTV is $1.44 vs $0.84 average. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/); [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Geography.** North America and Western Europe users monetize about 3–5x better per install than IN/SEA. iOS is about 85% of subscription revenue, and 66–75% of projects earn more than 80% of revenue from the App Store. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/); [AD-2026](https://adapty.io/state-of-in-app-subscriptions-report/)
- **Cancellation reasons (Google Play survey).** Cost accounts for 25–45% of cancellations (Productivity 44%); "not enough usage" accounts for 26–40%. Low-frequency-use niches churn on perceived value. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)
- **Fast-to-$1k categories.** Photo & Video and Gaming reach $1k fastest (highest hit rates, 32 days median for Gaming). Business is slow (113 days) but has more durable revenue. — [RC-2026](https://www.revenuecat.com/state-of-subscription-apps-2026/)

### Inferences
Suggested scoring heuristic for a niche tool (inference, not a published model):
- **Positive signals:**
  - Users pay for an outcome: money, career, health, exams.
  - Usage is weekly or more often, with a long goal horizon.
  - Top-grossing apps in the niche price at or above $40/yr or $10/mo.
  - Top apps sell mostly annual plans.
  - iOS-skewed, Western audience.
  - Recent (post-2023) entrants are visible in the top-grossing ranks.
- **Negative signals:**
  - Entertainment or novelty use.
  - One-off tasks (high "not enough usage" churn).
  - The niche is dominated by weekly-plan apps with heavy paid UA (capital-intensive).
  - Pre-2020 incumbents hold the top-grossing positions.
  - Free OS-level alternatives exist.

### Gaps
- No academic or vendor study directly correlates "niche attributes" with monetization outcomes. The signals above are inferred from category-level aggregates.
