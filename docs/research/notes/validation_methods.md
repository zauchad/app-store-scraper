# Validating willingness to pay for a mobile app idea before (or with a minimal) build (2025–2026)

Research date: 2026-12-15. Scope: consumer and prosumer iOS apps, solo indie developer. Costs in USD. The year of each benchmark is noted. Most benchmarks come from vendors (RevenueCat, Superwall, AppTweak, WordStream, Unbounce) with commercial interests, so treat them as directional.

## 1. Fake-door / smoke tests (landing page with pricing + buy or waitlist button)

### Takeaway
A landing page that shows the real price, with a "Buy / Pre-order" button that ends in "not available yet" (or a real checkout), is the cheapest way to get a medium-strength WTP signal. Practitioner heuristics: at least 200 targeted visitors before reading any rate; a visit-to-email rate of 3–5% or more (some use above 5%) counts as interest. Waitlist emails are weak: only about 2–12% later pay, so the "go" metric should be a click on a priced buy button or an actual payment, not emails.

### Cited Findings
- Spectrum of commitment: a page with an email signup is low commitment; a simulated purchase ("buy now" button, then a "not available yet" page) is medium; an actual pre-order is the highest and tests WTP with real money — [Kromatic, Real Startup Book: Landing Page Smoke Test](https://kromatic.com/real-startup-book/2-evaluative-market-experiments/value-proposition-test/landing-page-smoke-test/); [Amplitude: Fake Door Testing](https://amplitude.com/explore/experiment/fake-door-testing)
- Average landing-page conversion across industries is about 6.6% (Unbounce, Q4 2024, 41,000 pages). Practitioner guidance: about 200 targeted visitors is the minimum before a conversion rate means anything. A 3–5%+ conversion signals real interest (vendor heuristic, not a validated standard) — [IdeaProof: landing page validation](https://ideaproof.io/guides/landing-page-validation); [Echai Ventures: landing page fake door test](https://echai.ventures/startingup/validate-idea/how-to-run-a-landing-page-fake-door-test)
- Waitlist-to-customer conversion is about 2–5% for cold traffic. "A thousand waitlist signups that never convert to a single pre-order… validated nothing." Fix a pass/fail threshold before sending traffic, and measure strangers, not friends — [IdeaProof](https://ideaproof.io/guides/landing-page-validation); [Echai Ventures](https://echai.ventures/startingup/validate-idea/how-to-run-a-landing-page-fake-door-test)
- RevenueCat (Sept 2025): in one case about 500 waitlist members who said they'd buy produced about 60 purchases at launch (~12%). The author has seen pre-launch email lists where only about 2% converted. Fake door tests "overestimate conversion since no payment is taken" — [RevenueCat: customer validation for subscription apps (2025-09-30)](https://www.revenuecat.com/blog/growth/customer-validation-subscription-app.md)
- RevenueCat's method ladder (2025): Communities (low cost, low signal) → Talking to users (low–medium signal) → Fake door test (medium signal; tests positioning and pricing) → Paid waitlist / founder's offer (high signal; proves intent to pay) → Pre-selling subscriptions / MVP access (very high signal; best for near-launch apps). Process: define success metrics first, track section-level clicks on the landing page, take payments via Stripe, Paddle or RevenueCat redemption links — [RevenueCat (2025-09-30)](https://www.revenuecat.com/blog/growth/customer-validation-subscription-app.md)
- AppOpportunity's green-light checklist for an app idea: competitors already have paying subscribers, the landing page ("notify me" signup) converts above 5%, and Apple Search Ads cost under $1 per tap on core keywords, tested with about $50 of spend — [AppOpportunity: app idea validation with data](https://appopportunity.com/blog/app-idea-validation-with-data)
- Gummicube suggests about $500 on Google or Facebook ads to an ultra-relevant audience, sent to a free landing page, to test interest before investing further — [Gummicube: I have an idea for an app](https://www.gummicube.com/blog/i-have-an-idea-for-an-app)
- Pre-order or deposit validation rule of thumb: 30–50 independent buyers (rule of thumb, no primary source) — [IdeaProof](https://ideaproof.io/guides/landing-page-validation)
- Historic example: Buffer collected more than 5,000 signups through a fake-door landing page (plans/pricing page) before writing code (2010) — [IdeaProof](https://ideaproof.io/guides/landing-page-validation)
- Tool costs:
  - Carrd: Pro Lite about $9/yr, Pro Standard about $19/yr (adds forms, custom domain, embeds, GA), Pro Plus about $49/yr; annual billing only (2026 listings) — [One Page Love: Carrd pricing](https://onepagelove.com/carrd-pricing); [Carrd docs: plans](https://carrd.co/docs/pro/plans)
  - Lemon Squeezy: 5% + 50¢ per transaction as merchant of record (includes sales tax/VAT handling); a third party estimates about +1.5% for international sales — [Lemon Squeezy fees docs](https://docs.lemonsqueezy.com/help/getting-started/fees); [Freemius fee comparison](https://freemius.com/blog/payment-processing-fees/)
  - Stripe web checkout: roughly 3% card processing, versus a 15–30% App Store commission (RevenueCat, 2025) — [RevenueCat: pre-sell on the web (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)

### Inferences
- For a "go" decision, a tool should weigh a priced-button click rate (visitors who click "Buy at $X") and actual payments far above email signups. A reasonable stack of thresholds from the sources: ≥200 targeted (non-friend) visitors; email conversion ≥5% = interest; priced-CTA clicks or pre-orders, with at least a few dozen (30–50) strangers paying = strong.
- Budget for a typical smoke test: $0–19 for the page plus $50–500 in ads, run over 1–2 weeks.
- Show the real price on the page. A waitlist without a price does not test WTP.

### Gaps
- I found no rigorous, mobile-app-specific benchmark for "visit → click priced buy button" or "signup → pre-order". The 3–5% and above-5% figures are vendor or blog heuristics.
- Tally and Framer pricing were not verified in this pass. Tally is widely known to have a generous free tier, but that is unverified here.
- I could not verify Stripe's current standard per-transaction rate for Payment Links (the commonly quoted 2.9% + 30¢ in the US) from a primary page in this pass. RevenueCat's "roughly 3%" is the cited figure.

## 2. Pre-sales / pre-orders (App Store pre-order, web pre-sales via Stripe/RevenueCat)

### Takeaway
App Store pre-orders exist (up to 180 days ahead) but require an approved build, and they charge nothing for free apps. For subscription apps, web pre-sales (Stripe + RevenueCat redemption links, or Lemon Squeezy) are the strongest pre-build WTP proof. They work best with an existing audience and a value proposition that is easy to grasp without a demo. There is no published benchmark for "strong" pre-order conversion; the evidence is case studies.

### Cited Findings
- Apple pre-orders: brand-new apps can set a release date 2–180 days after the pre-order is published (raised from 90 days in Oct 2020). Customers who pre-order a paid app are not charged until release day — [App Store Connect Help: publish for pre-order](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/publish-for-pre-order); [MacRumors 2020](https://www.macrumors.com/2020/10/15/app-developers-preorders-180-days-before-launch)
- Pre-order setup is done before submission for review, and the pre-order is offered once the app is approved. A limited product page is published, and the app is discoverable in search. Apple Ads can promote an app during pre-order — [Apple: Offering apps and games for pre-order](https://developer.apple.com/app-store/pre-orders); [App Store Connect API: app pre-orders](https://developer.apple.com/documentation/appstoreconnectapi/app-pre-orders.md)
- App Store Connect Analytics reports net pre-orders (placed minus canceled), pre-order conversion rate, and downloads from pre-orders. These metrics appear once at least 5 individual users have pre-ordered — [App Store Connect Analytics: pre-orders](https://developer.apple.com/help/app-store-connect-analytics/acquisition/pre-orders)
- Web pre-sale mechanics (RevenueCat, May 2025): connect Stripe to RevenueCat and sell via a hosted web paywall link or web SDK. A redemption deep link unlocks the entitlement on first app launch. The subscription starts at purchase, not at first app open. A custom build without RevenueCat takes an estimated 2–4 weeks of engineering — [RevenueCat: pre-sell app subscriptions on the web (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)
- Economics: a $99 annual plan nets about $96 on the web, versus as low as $69 after store fees — [RevenueCat (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)
- Case studies:
  - The Pump: 5,000 founding annual subscribers at $99.99/yr sold out in 72 hours, about $500K before launch, sold to an existing newsletter audience.
  - Marvel Move: $99 upfront for 2 years, versus $74.99/yr in-app.
  - Fluent Forever: about $500K on Kickstarter for a not-yet-built app; the $40 tier drew 1,500+ backers.
  - Headspace started with in-person sessions and built the app only after those kept selling out.
  - Sources: [RevenueCat (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md); [RevenueCat (2025-09-30)](https://www.revenuecat.com/blog/growth/customer-validation-subscription-app.md)
- Good fit vs. skip: good fit with an existing fanbase, email list or community and a value proposition clear without a demo. Probably skip for casual games, impulse utilities, apps relying purely on organic store discovery, and apps where Family Sharing is central — [RevenueCat (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)
- Apple rules for pre-selling and selling on the web:
  - Guideline 3.1.1 requires In-App Purchase for digital goods sold inside the app. 3.1.3(f) allows a free login-only build for content bought elsewhere.
  - An app with no functionality without a paid account risks rejection.
  - RevenueCat says Apple dropped anti-steering for U.S. users in May 2025, allowing a web purchase button in U.S. paywalls.
  - Source: [RevenueCat (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)
- Indie Hackers pre-sale anecdotes (self-reported, mostly SaaS rather than mobile): $350, $1,400 and $2K in pre-orders.
  - A $75K pre-sale came from a founder who already had 3,000+ paying users, so it is not comparable to a cold start.
  - Commenters note pre-sales work best with an existing audience, a low price and one-time purchases rather than subscriptions.
  - Lemon Squeezy is preferred by some because it is a merchant of record (no business license or tax setup needed).
  - Sources: [IH: $1,400 in pre-sales](https://www.indiehackers.com/post/1-400-in-pre-sales-step-by-step-1b03e6f030); [IH: $2k in pre-orders](https://www.indiehackers.com/post/how-i-made-2k-in-pre-orders-in-just-days-ef69b7fd8a); [IH: $75k pre-selling](https://www.indiehackers.com/post/i-made-75-000-pre-selling-a-saas-i-havent-built-yet-89d28bb772); [IH: pre-order page](https://www.indiehackers.com/post/building-a-pre-order-page-has-been-the-best-decision-of-my-indie-hacking-career-effb6e0699)

### Inferences
- App Store pre-order is a poor pre-build validation tool for subscription apps. It needs an approved build, and for a free download with IAP a pre-order costs the user nothing, so it measures interest, not WTP. It is more useful for paid-upfront apps and as a launch-day download booster.
- The highest-signal pre-build test for a solo dev is a "founder's lifetime / discounted annual" offer sold on the web (Lemon Squeezy or Stripe Payment Link) to a community audience, refundable if the app doesn't ship. A practical "go" from the anecdotes: dozens of paying strangers (for example ≥30) within 2–4 weeks of promotion, or ≥10% of an engaged waitlist paying.

### Gaps
- No published benchmark for App Store pre-order → download conversion or for what pre-order volume is "strong".
- Few indie mobile (not SaaS) pre-sale case studies with numbers from 2024–2026 were found. Most examples are large brands (The Pump, Marvel) or SaaS.

## 3. Apple Search Ads and Google/Meta ads micro-tests (CPT, TTR, CR, CPI)

### Takeaway
Apple Ads (formerly Apple Search Ads) can only promote an app that has an App Store product page: a live app, or an approved app in pre-order. Before building, keyword demand and cost can be checked through Apple Ads' keyword popularity, while real traffic tests go through Google or Meta ads to a landing page. With a minimal live app, $50–500 on Apple Ads gives CPT, TTR, CR and CPI to compare against 2025 category medians. U.S. medians (2025): TTR ~6.6%, CR ~55%, CPT ~$1.91, CPI ~$4.06.

### Cited Findings
- AppTweak, U.S. search-results campaigns, Jan–Dec 2025: overall TTR 6.60%, CR (installs/taps) 55%, CPT $1.91, CPI $4.06 (Campaign Manager dataset, ~3,500 apps) — [AppTweak: Apple Ads benchmarks 2026](https://www.apptweak.com/en/aso-blog/apple-ads-benchmarks?format=md)
- AppTweak U.S. category medians, 2025 (~2,800 advertisers; medians, not spend-weighted):

| Category | TTR | CR | CPT | CPI |
|---|---|---|---|---|
| Books | 7.6% | 57.9% | $0.88 | $1.53 |
| Business | 7.8% | 55.6% | $3.33 | $6.86 |
| Education | 8.3% | 56.4% | $1.52 | $2.91 |
| Entertainment | 7.6% | 57.9% | $2.42 | $4.99 |
| Finance | 5.6% | 50.7% | $4.17 | $9.65 |
| Games | 9.3% | 61.8% | $2.03 | $4.63 |
| Health & Fitness | 7.5% | 50.3% | $1.68 | $3.77 |
| Lifestyle | 7.4% | 54.8% | $1.18 | $2.62 |
| Music | 9.0% | 61.4% | $1.14 | $1.92 |
| Navigation | 7.3% | 57.9% | $1.01 | $1.96 |
| News | 3.0% | 50.8% | $2.79 | $5.86 |
| Photo & Video | 11.5% | 67.5% | $1.61 | $2.79 |
| Productivity | 8.3% | 56.5% | $1.74 | $3.58 |
| Reference | 9.8% | 57.5% | $1.14 | $2.09 |
| Shopping | 12.3% | 58.9% | $0.82 | $1.33 |
| Social Networking | 8.5% | 65.3% | $0.90 | $1.45 |
| Sports | 5.8% | 63.8% | $14.56 | $26.70 |
| Travel | 4.7% | 50.5% | $1.58 | $3.70 |
| Utilities | 10.6% | 63.2% | $1.23 | $2.25 |
| Weather | 8.9% | 60.9% | $1.05 | $1.86 |

  Source: [AppTweak (2025 data)](https://www.apptweak.com/en/aso-blog/apple-ads-benchmarks?format=md)
- AppTweak (2025): median CPT across all countries and categories is about $0.92, and median CPI about $1.80. By campaign type for apps, Brand campaigns have TTR 25.3%, CR 73.5% and CPI $2.84; Competitor campaigns have the highest CPI at $6.78 — [AppTweak](https://www.apptweak.com/aso-blog/apple-ads-benchmarks)
- MobileAction 2026 report (2025 data): Food & Drink had the highest TTR (12.55%) and Games the highest CR (72.51%). Search-tab ads averaged 1.25% TTR and 54.58% CR — [MobileAction Apple Ads 2026 benchmark report](https://www.mobileaction.co/report/apple-ads-2026-benchmark-report/executive-summary/)
- SplitMetrics: search-results campaigns averaged a 67.2% CR in 2024 (65.37% in 2023). Note that dataset definitions differ from AppTweak's — [SplitMetrics Apple Ads benchmarks 2025](https://splitmetrics.com/apple-ads-search-results-benchmarks-2025/)
- A low-budget pre-build signal: run about $50 of Apple Ads on core keywords; a CPT under $1 is a green light (needs a product page) — [AppOpportunity](https://appopportunity.com/blog/app-idea-validation-with-data)
- Appfigures cautions that running Apple Ads just to speed up testing is effective only with real money behind it. Product page optimization variants are not true A/B tests — [Appfigures: pre-launch research](https://cf.appfigures.com/resources/guides/app-pre-launch-research)
- Meta (Facebook) ads, 2025 (WordStream):
  - Lead-campaign CPC averaged $1.92 (traffic campaigns about $0.70).
  - Lead conversion rate averaged 7.72% (8.54% in the 2026 report).
  - Cost per lead was $27.66, up 21% YoY.
  - These are on-platform lead forms; landing pages typically convert worse.
  - Sources: [WordStream 2025 Facebook ads benchmarks](https://www.wordstream.com/blog/facebook-ads-benchmarks-2025); [WebFX Meta benchmarks](https://www.webfx.com/blog/social-media/meta-benchmarks/)

### Inferences
- Judging an Apple Ads micro-test:
  - (a) Compare CPT and CPI with the category median above. A CPI at or below the median suggests normal acquisition economics.
  - (b) TTR above the category median means the icon, name and screenshots resonate with the keyword intent.
  - (c) The real WTP check is CPI against expected revenue per install. RevenueCat's Day-60 revenue per install (hard paywall $3.09, freemium $0.38; 2025 data) implies a freemium app with a CPI of about $3–4 cannot be paid-acquisition-profitable early, while a hard-paywall app can be near break-even.
  - A common practitioner rule is CPI ≤ LTV/3 (equivalently LTV:CAC ≥ 3:1). It was not sourced in this pass (see Gaps).
- Budget math: at a ~$1.9 CPT, $100 buys about 50 taps and $500 about 260 taps. That is enough to read TTR/CPT and rough CR, but not paywall conversion. 260 taps × 55% CR ≈ 140 installs; at a 2–10% download-to-paid rate that is 3–14 payers, which is directional only.
- Pre-build alternative: Meta or Google ads at about $0.70–2 CPC to a priced landing page. $200–500 yields about 150–500 visitors, which meets the ≥200-visitor minimum.

### Gaps
- No primary Apple Ads documentation was retrieved stating eligibility rules. The inference that an App Store product page is required comes from Apple's pre-order page saying ads can promote pre-order apps, plus how the product works; it is not an explicit quote.
- Google App Campaign / Google Search CPC benchmarks for app-like keywords were not collected.
- The "CPI < LTV/3" threshold is widely repeated but was not found in a citable 2025–2026 source in this pass.

## 4. Price research methods (Van Westendorp, Gabor-Granger, conjoint) and cheap panels

### Takeaway
Survey-based price research gives a starting price, not proof of WTP, because it measures stated intent. Use 100+ screened target respondents for directional results and 150–300+ for decisions. Panels cost about $1 per response (PickFu, Pollfish) for short polls, more on Prolific; a full study typically costs $150–3,000.

### Cited Findings
- RevenueCat guide (Mar 2025), Van Westendorp:
  - Method: give a 30-second pitch, then ask four questions (too cheap / bargain / expensive / too expensive) and plot cumulative curves. Outputs are the OPP, IPP, PMC and range of acceptable prices.
  - Pitfalls: filter out inconsistent answers; sliders anchor answers (use open text); it covers only one plan type (e.g. monthly or annual) per survey.
  - Source: [RevenueCat: app pricing research methods (2025-03-06)](https://www.revenuecat.com/blog/growth/guide-to-app-pricing-research-methods.md)
- Gabor-Granger: ask purchase intent at a series of price points and pick the price with the highest share of willing buyers (or the highest revenue). The price-laddering variant starts at the Van Westendorp OPP. It relies on stated intent and assumes a linear demand relationship — [RevenueCat (2025-03-06)](https://www.revenuecat.com/blog/growth/guide-to-app-pricing-research-methods.md); [SurveyMonkey: Gabor-Granger](https://www.surveymonkey.com/learn/product-development/gabor-granger/)
- Conjoint: show 3–4 packages (features, price, billing period) and ask respondents to choose; use no more than 4 packages. It suits tiered plans but is poor for initial pricing, since it assumes you roughly know the price — [RevenueCat (2025-03-06)](https://www.revenuecat.com/blog/growth/guide-to-app-pricing-research-methods.md)
- Sample sizes:
  - RevenueCat: at least 100 responses for directional guidance and 300+ for major decisions. Prefer non-customers. Screen with a Jobs To Be Done (JTBD) question and ask about prior paid-app use. Separate iOS and Android results — [RevenueCat (2025-03-06)](https://www.revenuecat.com/blog/growth/guide-to-app-pricing-research-methods.md)
  - Another 2026 iOS guide: 150–200 respondents minimum; panel cost about $500–3,000; screen for smartphone ownership and having paid for at least one subscription app — [AppsOps: iOS subscription pricing research 2026](https://appsops.store/blog/ios-subscription-pricing-research-methods-2026)
- Panel costs:
  - PickFu: from $1 per response on pay-as-you-go, polls from $15 total — [PickFu help: pricing](https://www.pickfu.com/help/how-does-pickfu-s-pricing-work); [PickFu pricing](https://www.pickfu.com/pricing)
  - Pollfish: self-serve from $0.95 per complete; full service from $5,000 — [Pollfish vs Prolific](https://try.pollfish.com/comparisons/pollfish-vs-prolific)
  - Prolific: you set the participant reward (minimum $8/hr, recommended $12/hr) plus a platform fee reported at 42.8% for corporate users (33.3% academic). Third-party figures, so verify — [CleverX: Prolific pricing 2026](https://cleverx.com/blog/prolific-pricing-2026/); [Prolific pricing](https://www.prolific.com/pricing)

### Inferences
- Cost example: a 5-minute Van Westendorp plus Gabor-Granger survey on Prolific at a $12/hr reward ($1.00 per respondent) plus ~43% fee comes to about $1.43 per respondent, so about $215 for 150 respondents and about $430 for 300. Screening for niche audiences adds cost. On PickFu or Pollfish, 150–300 responses cost about $150–300+ before targeting surcharges.
- Reddit, Discord and Facebook-group surveys are free but self-selected. Use them for discovery and run the price study on a screened panel or the real target community.
- A tool should present a survey price as a hypothesis to be confirmed by a behavioral test (fake-door with price, pre-sale, or paywall test).

### Gaps
- No 2024–2026 indie case study found that compares a Van Westendorp-predicted price with the realized optimal App Store price.
- PickFu targeting surcharges and current Prolific fee rates were not verified from primary pages.

## 5. Mom Test interviews, community validation, concierge / Wizard-of-Oz

### Takeaway
Interviews validate the problem and past spending, not WTP for the idea. A successful conversation ends in commitment (time, reputation or money) or advancement (a next step). Compliments and "I would pay" are noise. Community posts are low cost and low signal; concierge or manual service that people pay for (as Headspace did) is high signal.

### Cited Findings
- Mom Test rules: talk about their life, not your idea; ask about specific past behavior, not hypotheticals; talk less and listen more. A meeting must produce commitment (giving up time, reputation or money) or advancement (moving to the next funnel step); if it produces neither, the meeting failed. Leaving with good feelings but no next step means you got a compliment, not a commitment — [mtlynch.io: The Mom Test book report](https://mtlynch.io/book-reports/the-mom-test/); [Dev.to: Mom Test ch. 5 commitment and advancement](https://dev.to/egepakten/the-mom-test-chapter-5-commitment-and-advancement-1k27); [The Mom Test PDF excerpt](https://theforge.mcmaster.ca/wp-content/uploads/2024/02/The-Mom-Test.pdf)
- Hot signals include questions about price or a pilot. Warm signals include introductions or "show this to my team" (a B2B framing that maps onto prosumer apps) — [Dev.to summary](https://dev.to/egepakten/the-mom-test-chapter-5-commitment-and-advancement-1k27)
- RevenueCat (2025): past spending predicts future spending better than stated intent, and people say they'd pay to be nice. Targeting too broadly gives mixed feedback.
  - Cautionary case: Shot Pattern's founder spent years building an earlier app, contacted 300+ instructors and went through 5 years of redesigns before learning golfers didn't want it.
  - Headspace started as in-person meditation sessions and built the app only after the sessions kept selling out (a concierge-style validation).
  - Source: [RevenueCat (2025-09-30)](https://www.revenuecat.com/blog/growth/customer-validation-subscription-app.md)
- Reddit as a channel: a founder reports going from 0 to $3K MRR in 6 months using Reddit (secondhand, via Setapp) — [Setapp: launch an app](https://setapp.com/how-to/launch-an-app)

### Inferences
- Interview go-signals a tool can ask the user to log, for about 10–15 interviews with strangers in the target segment:
  - At least half describe the problem unprompted and have already spent money or significant time on a workaround or a competitor app.
  - Several ask "when can I get it / how much".
  - Some commit, by joining a paid beta or paying a deposit.
- Concierge / Wizard-of-Oz for apps: deliver the outcome manually (spreadsheet, WhatsApp, Notion, a no-code prototype) to 5–20 paying users. If people pay and keep paying for the manual version for several weeks, that is close to proof.

### Gaps
- No quantitative benchmark found for interview or community-post conversion (e.g. "% of Reddit commenters who join a waitlist").
- No 2024–2026 sourced mobile Wizard-of-Oz case study with numbers was found in this pass.

## 6. Early paywall A/B testing (RevenueCat Experiments, Superwall, Adapty) and hard paywall vs. freemium

### Takeaway
With a minimal live app, a hard paywall is the fastest WTP readout: RevenueCat 2025–2026 data shows about 10–12% median conversion for hard paywalls versus about 2% for freemium, with similar 1-year retention. Statistically valid paywall A/B tests need thousands of paywall views per variant, so indie developers at low volume should test large differences (e.g. $29.99 vs $49.99 annual) and treat results as directional.

### Cited Findings
- RevenueCat SOSA 2026 (2025 data):
  - Hard paywall median Day-35 conversion is 10.7% (12.1% in the 2025 report); freemium is 2.1%.
  - Year-1 subscriber retention: freemium 28%, hard paywall 27%.
  - Revenue per install at Day 60: $3.09 (hard paywall) vs $0.38 (freemium).
  - Trial-to-paid: 42.5% for 17–32-day trials vs 25.5% for trials under 4 days; 55.4% of 3-day-trial cancellations happen on Day 0.
  - About 72% of annual subscribers cancel in Year 1, and 35% of annual cancellations happen in Month 1.
  - AI apps' median Year-1 LTV is $30.16 vs $21.37 for non-AI apps.
  - The blog labels the paywall chart "download-to-paid" but the text calls it "trial-to-paid"; the 2025 report described it as download-to-paid.
  - Sources: [RevenueCat: subscription app trends & benchmarks 2026 (2026-03-19)](https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026.md); [Subscription Insider on SOSA 2025](https://subscriptioninsider.com/article-type/news/revenuecats-state-of-subscription-apps-2025-report-ais-dominance-retention-challenges-and-the-shift-away-from-pure-subscriptions)
- SOSA 2025: 80% of trial starts happen on Day 1, and 17–32-day trials converted best (45.7%) — [Subscription Insider](https://subscriptioninsider.com/article-type/news/revenuecats-state-of-subscription-apps-2025-report-ais-dominance-retention-challenges-and-the-shift-away-from-pure-subscriptions)
- Sample sizes for paywall tests:
  - Superwall: at a 5% baseline trial-start rate, detecting a 20% relative lift needs about 9,000 paywall views per variant. Run tests for at least 14 days if the metric is trial-to-paid, and at most 30 days. Pre-register stopping rules, because stopping when results "look significant" inflates false positives — [Superwall: How to A/B test a paywall](https://superwall.com/blog/how-to-ab-test-a-paywall)
  - Adapty (via Airbridge): about 200 paid conversions per variant are needed to detect a ≥20% lift.
  - Airbridge: at a 30% trial-to-paid baseline, a 10% lift needs about 2,500–3,500 users per variant. Pricing tests need 4–8 weeks to see renewals. Live testing makes sense once installs are about 1,000+ per month.
  - Sources: [Airbridge: A/B test paywall](https://www.airbridge.io/en/blog/ab-test-paywall-setup-duration-results); [Airbridge: app pricing test](https://airbridge.io/en/blog/app-pricing-test)
- Superwall's indie advice (Oct 2024): indies tend to underprice, so a price test is the first test to run. Example lineup: Annual with a 1-week free trial at $39.99; Annual with a 3-day trial at $39.99; Annual with no trial at $29.99; Annual with a 1-week free trial at $49.99. Split 50/50 or 60/40 and run for 1–2 weeks — [Superwall: 3 paywall and pricing experiments for indie apps (2024-10-23)](https://superwall.com/blog/3-proven-paywall-and-pricing-experiments-to-boost-indie-app-revenue)
- The median subscription app earns under $50/month after 12 months (2026 report, cited secondhand) — [TheSwiftKit blog citing RevenueCat](https://theswiftk.it.com/blog/zero-to-10k-mrr-indie-ios-app)

### Inferences
- "Minimal build" validation path: ship a narrow v0 with a hard paywall (or a soft paywall after a single "aha" moment), then buy about 100–300 installs via Apple Ads ($300–1,200 at a ~$4 U.S. CPI; cheaper in categories like Utilities or Photo & Video).
  - Hard paywall go-signal: about ≥5–10% install-to-trial or install-to-paid (relative to the 10–12% median).
  - Freemium go-signal: ≥2% to paid.
  - Trial-to-paid near or above 25–40% depending on trial length.
- Below the ~1,000 installs/month level, split tests are not statistically valid. Use sequential tests (price A for 2 weeks, then price B) and only act on large differences.

### Gaps
- Category-specific trial-to-paid and price-point data from SOSA 2025/2026 sits in the gated full report and was not extracted.
- No official RevenueCat/Superwall/Adapty statement of a minimum install count was found.

## 7. Indie case studies (2023–2026) and go/no-go thresholds used by practitioners

### Takeaway
Well-documented pre-build pricing validations with numbers are mostly from audience-backed brands (The Pump, Fluent Forever, Marvel Move). Indie anecdotes are small (hundreds to a few thousand dollars in pre-sales) and mostly SaaS. The practical thresholds cluster around: landing page ≥5% email conversion; CPT under $1 on core keywords; ≥30–50 paying strangers in a pre-sale; ≥100–300 screened respondents for price surveys; a hard-paywall download-to-paid rate near the ~10% median.

### Cited Findings
- AppOpportunity go-checklist: competitors have paying subscribers, the landing page converts above 5%, and Apple Ads CPT is under $1 — [AppOpportunity](https://appopportunity.com/blog/app-idea-validation-with-data)
- Pre-order/deposit rule of thumb: 30–50 independent buyers — [IdeaProof](https://ideaproof.io/guides/landing-page-validation)
- Waitlist reality checks: about 12% of a "would buy" waitlist bought (500 → 60), and about 2% of some email lists — [RevenueCat (2025-09-30)](https://www.revenuecat.com/blog/growth/customer-validation-subscription-app.md)
- Large pre-launch cases:
  - The Pump: $500K, 5,000 × $99.99/yr in 72 hours.
  - Fluent Forever: about $500K on Kickstarter; 1,500+ backers at $40.
  - Marvel Move: $99 for 2 years.
  - Sources: [RevenueCat (2025-05-07)](https://www.revenuecat.com/blog/growth/how-to-pre-sell-app-subscriptions-on-the-web-before-launch.md)
- Indie pre-sale anecdotes ($350, $1,400, $2K; $75K with a prior audience) — [Indie Hackers threads](https://www.indiehackers.com/post/did-anyone-actually-pay-you-before-you-built-the-full-product-1a9d71e0c6); [IH: $75k](https://www.indiehackers.com/post/i-made-75-000-pre-selling-a-saas-i-havent-built-yet-89d28bb772)
- Counter-example: a Dev.to indie had 4 apps on TestFlight and $0 paying customers by Day 60 — [Dev.to: 60-day data](https://dev.to/snake_sun/why-i-stopped-trusting-mrr-is-everything-indie-advice-60-day-data-18do)

### Inferences
Proposed decision ladder for a recommender tool, cheapest to most expensive. Each step's "go" unlocks the next.

1. **Desk check (free, 1–3 days).**
   - Go: competitors in the niche have paying users or subscriptions (visible IAPs, revenue estimates).
   - Optionally check keyword CPT against the category median. A CPT under $1–2 means affordable demand.
2. **Problem interviews and community posts ($0, 1–2 weeks).**
   - Go: about 10+ strangers confirm the pain from past behavior, many already pay or spend effort on workarounds, and some volunteer to pay or join a beta.
3. **Price survey (Van Westendorp + Gabor-Granger; $150–500, 3–7 days).**
   - Run with 100–300 screened respondents (Prolific, PickFu or Pollfish).
   - Output: a price range. It gives a price, not a go decision, unless the acceptable range is below viability.
4. **Priced smoke test ($20 page + $200–500 Meta/Google ads; 1–2 weeks).**
   - Use at least 200 targeted visitors.
   - Go: email conversion ≥5%, plus a meaningful share clicking the priced "Buy" button.
5. **Pre-sale or founder's offer (Lemon Squeezy or Stripe Payment Link, refundable; 2–4 weeks).**
   - Go: ≥30–50 paying strangers, or ≥10% of the engaged waitlist paying.
6. **Minimal app with a hard paywall plus Apple Ads ($300–1,200; 2–4 weeks).**
   - Go: CPI near or below the category median.
   - Download-to-paid rate approaching the ~10% hard-paywall median (≥5% acceptable at v0).
   - Projected Year-1 LTV at least about 3× CPI.
   - Then A/B test prices only once installs reach about 1,000+ per month.

Pitfalls to flag:
- Friends-and-family traffic.
- Waitlists without a price.
- Stopping A/B tests early.
- Stated WTP (surveys, interviews) treated as proof.
- Freemium conversion judged against hard-paywall benchmarks.
- Annual pre-sales hiding churn (about 72% of annual subscribers cancel in Year 1, per SOSA 2026).
- Apple steering rules when linking to web payments from inside the app.

### Gaps
- No sourced 2024–2026 benchmark for the "% of landing visitors clicking a priced button" threshold.
- "CPI ≤ LTV/3" is a common practitioner heuristic but was not found in a citable 2025–2026 source.
- Lenny's Newsletter, Phiture and First Round Review were not reached in this pass. Their thresholds, if any, are not included.
