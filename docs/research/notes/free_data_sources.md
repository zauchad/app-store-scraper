# Free public data sources for app monetization, pricing and demand signals (2025–2026)

Method note: several Apple, Google Play and HN endpoints were **probed live on 2026-12-15** from a residential macOS machine with curl/Python, using Calm (iOS id 571800810, Android com.calm.android) as the test app. Those findings are marked "[live probe 2026-12-15]". There is no public URL for a live probe, so the cited "source" is the endpoint URL itself. Everything else comes from web sources.

## 1. App Store product web pages (apps.apple.com/{cc}/app/id...)

### Takeaway
Yes. The current Svelte-based App Store web page embeds a large JSON blob (`<script type="application/json" id="serialized-server-data">`, about 677 KB for Calm). It holds **IAP names and prices** (the "In-App Purchases" annotation, up to about 10 items), `hasInAppPurchases` and `hasExternalPurchases` flags, the **ratings histogram** (`ratingCounts`), the **chart-position badge** ("#53 in Health & Fitness"), and the **App Privacy** labels. A plain GET with a browser User-Agent gets all of it, no token needed. This is the single richest free monetization signal on iOS. The underlying `amp-api-edge.apps.apple.com` catalog API returns 401 without a bearer token.

### Cited Findings
- `GET https://apps.apple.com/us/app/id571800810` returns a 301 to `/us/app/calm/id571800810`. With redirects followed (`curl -L`) it returns HTTP 200, about 979 KB of HTML. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- The page contains `<script type="application/json" id="serialized-server-data">` (valid JSON, 677,293 chars). There is also a `<script id="organization" type="application/ld+json">` block. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **IAP list**: inside the JSON there is an object `{"$kind":"Annotation","title":"In-App Purchases","summary":"Yes","items":[{"$kind":"textPair","leadingText":"Calm Premium","trailingText":"$79.99"}, ... {"leadingText":"Calm Subscription","trailingText":"$14.99"} ...]}`. The same list is also rendered in the HTML `<dt>In-App Purchases</dt>` / `<span>Calm Premium</span> <span>$69.99</span>`. Names repeat because different SKUs or durations share a display name. **No duration or period is given and no subscription-group structure is exposed**, only name and localized price string. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **Flags**: `"hasInAppPurchases":true,"hasExternalPurchases":false,"isFree":true,"isPreorder":false,"offerLabelStyle":"none"` (occurs 36 times, once per platform or offer object). [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **Ratings histogram**: `{"productId":"571800810","ratingAverage":4.8,"totalNumberOfRatings":2000413,"ratingCounts":[1730147,167055,53029,16798,33384]}`, ordered 5★ to 1★. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **Chart rank badge**: `{"$kind":"Badge","type":"chartPosition","content":{"position":"53"},"heading":"Chart","caption":"Health & Fitness","accessibilityTitle":"#53"}`. This appears only for apps currently ranked in a category chart. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **App Privacy**: `privacyTypes` shelf with `{"$kind":"PrivacyType","identifier":"DATA_USED_TO_TRACK_YOU", ...}` and `DATA_LINKED_TO_YOU` items with data categories. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- **Shelf ordering keys** list `appEvents`, `subscriptions`, `inAppPurchases`, `editorsChoice`, `productRatings`, `allProductReviews`, `privacyTypes`, `similarItems` and `moreByDeveloper` as possible page sections. For Calm no `AppEvent` objects were present, so events show up only when an app has live In-App Events. [live probe 2026-12-15] — [endpoint](https://apps.apple.com/us/app/calm/id571800810)
- The JSON includes the backing API URL `https://amp-api-edge.apps.apple.com/v1/catalog/us/apps/571800810?platform=web&additionalPlatforms=appletv,ipad,iphone,mac,realityDevice,watch&extend=accessibility,accessibilityDetails,ageRating,...`. A direct call without a token returns **HTTP 401** on both `amp-api-edge.apps.apple.com` and `amp-api.apps.apple.com`. [live probe 2026-12-15] — [endpoint](https://amp-api-edge.apps.apple.com/v1/catalog/us/apps/571800810?platform=web)
- facundoolano/app-store-scraper (Node), which uses the amp-api with a token scraped from the web page for `privacy`, has open issues "401 unauthorized when trying to use store.privacy" (Jul 17 2025), "Privacy broken" (Feb 10 2026), "versionHistory does not work" (May 5 2025), "403 when trying find reviews" (Nov 4 2025), "Empty results" (Apr 10 2026), and "App Store Ratings Truncated Due to Comma in Number Format" (Apr 22 2025). — [GitHub issues](https://github.com/facundoolano/app-store-scraper/issues)
- Paid commercial scrapers (SerpApi Apple Product API, Apify actors) advertise IAP names and prices parsed from apps.apple.com pages. That confirms page scraping is the standard way to get this data. — [SerpApi apple-product](https://serpapi.com/apple-product); [Apify foxlabs](https://apify.com/foxlabs/apple-app-store-scraper)

### Inferences
- For a Python tool: `requests.get(url, headers={'User-Agent': browser UA}, allow_redirects=True)`, then regex out `id="serialized-server-data"`, then `json.loads`, then walk recursively for `$kind == "Annotation" and title == "In-App Purchases"`. Titles are localized, so for non-US storefronts match on structure (the `textPair` items next to a `hasInAppPurchases` flag) rather than the English title. Prices come as localized strings ("$69.99", "69,99 zł") and need parsing per storefront.
- Monetization signals from one fetch:
  - presence and price ladder of IAPs (subscription price points such as $14.99/mo vs $69.99/yr are inferable from typical pricing, not labeled)
  - max IAP price (a proxy for ARPU ceiling)
  - number of distinct IAP SKUs
  - `hasExternalPurchases` (web checkout, mostly US/EU after the 2025 rulings)
  - chart position in category
  - ratings histogram (polarization means unmet needs)
- The probe was done through the Svelte page. The older "shoebox" `<script type="fastboot/shoebox">` format, which older scrapers parse, was **not seen**. Any library parsing shoebox is likely broken.
- Getting a token for amp-api: the token is reportedly a JWT embedded in the web app's JS bundle (the pattern known from music.apple.com: [Apple forum](https://developer.apple.com/forums/thread/702228)). I did **not** verify this, because extracting and reusing Apple's internal web token was blocked by the sandbox permission policy as unauthorized-access-like. Using a scraped private token is a clear ToS and legal grey area. The HTML route gives almost everything needed without it.

### Gaps
- Rate limits for apps.apple.com page fetches are undocumented. There were no problems at 1 request, and anecdotally aggressive crawling triggers 403/429, but this was not tested.
- No subscription duration or group info was found in the page JSON. A "subscriptions" shelf key exists in the ordering lists but Calm's page had no populated subscriptions shelf. Whether it is populated for other apps is unverified.
- Apple's website Terms of Use are generally understood to prohibit automated scraping ("robot, spider, page-scrape"). I did not fetch them to quote. Treat as ToS risk: low volume, cache results, no redistribution of raw data.

## 2. iTunes Lookup / Search API fields relevant to monetization

### Takeaway
The Lookup API exposes **only the upfront price** (`price`, `formattedPrice`, `currency`) plus rating counts, dates and seller. There is **no IAP flag or IAP price** in the Lookup/Search JSON. Use the product page (section 1) for IAPs.

### Cited Findings
- Full key list returned for id=571800810 (US): advisories, appletvScreenshotUrls, artistId, artistName, artistViewUrl, artworkUrl100/512/60, averageUserRating, averageUserRatingForCurrentVersion, bundleId, contentAdvisoryRating, currency, currentVersionReleaseDate, description, features, fileSizeBytes, formattedPrice, genreIds, genres, ipadScreenshotUrls, isGameCenterEnabled, isVppDeviceBasedLicensingEnabled, kind, languageCodesISO2A, minimumOsVersion, price, primaryGenreId, primaryGenreName, releaseDate, releaseNotes, screenshotUrls, sellerName, sellerUrl, supportedDevices, trackCensoredName, trackContentRating, trackId, trackName, trackViewUrl, userRatingCount, userRatingCountForCurrentVersion, version, wrapperType. [live probe 2026-12-15] — [endpoint](https://itunes.apple.com/lookup?id=571800810&country=us)
- Sample values: `price: 0.0, formattedPrice: "Free", currency: "USD", isVppDeviceBasedLicensingEnabled: true, userRatingCount: 2000365, averageUserRating: 4.77`. [live probe 2026-12-15] — [endpoint](https://itunes.apple.com/lookup?id=571800810&country=us)

### Inferences
- Monetization-relevant fields:
  - `price`/`formattedPrice` (paid-upfront vs free)
  - `userRatingCount` (a demand proxy; downloads are commonly estimated as ratings × 50–100, a heuristic and not Apple data)
  - `releaseDate` vs `currentVersionReleaseDate` (whether the app is maintained)
  - `sellerName` (indie or company)
  - `description` text (grep for "subscription", "auto-renew", "free trial", "$" to detect subscription apps without fetching the page)
- `isVppDeviceBasedLicensingEnabled` is about Volume Purchase Program licensing for organizations. It is not a monetization signal.
- `userRatingCountForCurrentVersion` equalled the total for Calm. Apple seems to have stopped resetting per-version counts, so don't rely on it for velocity.

### Gaps
- Official rate limit: Apple's old guidance was "approximately 20 calls per minute" for the Search API. This was not re-verified in 2025–2026.

## 3. Apple RSS feeds: new generator vs legacy

### Takeaway
Confirmed: the new generator (`rss.marketingtools.apple.com/api/v2`) has **no top-grossing feed** (HTTP 404). It serves top-free and top-paid, max 100 entries, and was flaky (504s) during testing. The **legacy `itunes.apple.com/{cc}/rss/topgrossingapplications/...` feeds still work** in Dec 2026, including genre filtering, and remain the only free top-grossing chart source.

### Cited Findings
- `rss.marketingtools.apple.com/api/v2/us/apps/top-grossing/3/apps.json` returned **404** `{"status":404,"error":"Not Found"}`. [live probe 2026-12-15] — [endpoint](https://rss.marketingtools.apple.com/api/v2/us/apps/top-grossing/3/apps.json)
- `.../us/apps/top-paid/3/apps.json` returned 200. `.../us/apps/top-free/3/apps.json` returned **504 Gateway Time-out** on the first try and 200 on retry. `.../pl/apps/top-paid/50/apps.json` returned 504 twice. [live probe 2026-12-15] — [endpoint](https://rss.marketingtools.apple.com/api/v2/us/apps/top-free/3/apps.json)
- The old domain `rss.applemarketingtools.com` now 301-redirects (to marketingtools.apple.com). [live probe 2026-12-15] — [endpoint](https://rss.applemarketingtools.com/api/v2/us/apps/top-free/3/apps.json)
- Legacy `itunes.apple.com/us/rss/topgrossingapplications/limit=3/genre=6013/json` returned 200 with entries (e.g. "LADDER Strength Training Plans" in Health & Fitness). Legacy `itunes.apple.com/pl/rss/toppaidapplications/limit=200/genre=6013/json` returned 96 entries with keys im:name, im:image, summary, **im:price**, im:contentType, rights, title, link, id, im:artist, category, im:releaseDate. [live probe 2026-12-15] — [endpoint](https://itunes.apple.com/us/rss/topgrossingapplications/limit=3/genre=6013/json)
- Legacy customer-review RSS (`itunes.apple.com/us/rss/customerreviews/page=1/id=.../sortby=mostrecent/json`) returned 200. MZSearchHints returned 200. [live probe 2026-12-15] — [endpoint](https://itunes.apple.com/us/rss/customerreviews/page=1/id=571800810/sortby=mostrecent/json)

### Inferences
- Keep using the legacy itunes.apple.com feeds (top-free, top-paid, top-grossing, per genre, limit up to 200) as primary. Use the new generator only as a fallback for free and paid, with retry and backoff for 504s.
- Top-grossing per genre per country is the strongest free revenue signal. An app that is top-grossing but not top-free means high ARPU, a validated niche. Legacy feeds are undocumented and deprecated in spirit, so build a health check.

### Gaps
- Exact cap of legacy entries per genre (returned 96 when 200 was requested for a PL genre, so feeds can be shorter than the limit) and whether Apple plans a shutdown: no public statement found.

## 4. Google Play (google-play-scraper) for cross-platform validation

### Takeaway
Google Play exposes far more monetization data than Apple:
- `realInstalls` (exact install count, not just a range)
- `offersIAP`
- `inAppProductPrice` ("$0.99 - $399.99 per item")
- `containsAds`
- full histogram

All of it is free via JoMingyu/google-play-scraper (Python, v1.4.0 installed and working on 2026-12-15).

### Cited Findings
- `google_play_scraper.app('com.calm.android', lang='en', country='us')` returned `installs: '50,000,000+', minInstalls: 50000000, realInstalls: 70827917, score: 4.48, ratings: 618292, reviews: 63943, histogram: [45404, 11978, 23217, 60161, 477523], price: 0, free: True, offersIAP: True, inAppProductPrice: '$0.99 - $399.99 per item', containsAds: False, adSupported: False, genre: 'Health & Fitness', released: 'Jul 30, 2014', lastUpdatedOn: 'Dec 9, 2026'`. Package version 1.4.0. [live probe 2026-12-15] — [PyPI google-play-scraper](https://pypi.org/project/google-play-scraper/)

### Inferences
- Cross-platform validation:
  - Find the Android counterpart via search by name or developer.
  - Use `realInstalls` as a hard demand number.
  - Use the IAP price range to cap price points.
  - Combine with the iOS IAP ladder to triangulate pricing.
  - Use the ratio iOS ratings / Android ratings to calibrate the ratings-to-downloads heuristic.
- ToS: Google Play ToS prohibit automated access. The library scrapes undocumented endpoints (batchexecute), so breakage risk is moderate. Keep volume low.

### Gaps
- Google Play top charts / list functions in the Python library have historically broken. Not tested here.

## 5. Demand / trend sources: Google Trends, Product Hunt, HN, others

### Takeaway
- **pytrends** was archived in April 2025. It is fragile (429s; trending endpoints 404).
- The **official Google Trends API** (alpha, announced 24 Jul 2025) is still application-gated in late 2026.
- **HN Algolia API**: free, no auth, works.
- **Product Hunt API v2**: free with a developer token but **explicitly non-commercial**.

### Cited Findings
- Google announced the Trends API alpha on 24 Jul 2025 with rolling access for a limited number of developers, offering consistently scaled data over a rolling 5-year window. — [Google Search Central blog](https://developers.google.com/search/blog/2025/07/trends-api); [alpha signup](https://developers.google.com/search/apis/trends)
- Third-party sources in 2026 report it is still an application-gated alpha. The pytrends repo was archived 17 Apr 2025 (last PyPI release 4.9.2, Apr 2023). One Sep 2026 test reports Explore methods work but trending-search methods return 404. — [apiserpent](https://apiserpent.com/blog/pytrends-dead-google-trends-data-2026); [scrapebadger](https://scrapebadger.com/blog/does-google-trends-have-an-api-what-to-use-in-2026). These are secondary sources; Google's own page didn't state GA.
- HN Algolia `https://hn.algolia.com/api/v1/search?query=habit%20tracker%20app&tags=story` returned 200 with no auth and `nbHits: 319`. Hit fields: title, url, author, points, num_comments, created_at(_i), story_text, objectID. [live probe 2026-12-15] — [endpoint](https://hn.algolia.com/api/v1/search?query=habit%20tracker%20app&tags=story)
- Product Hunt docs: "The Product Hunt API must not be used for commercial purposes", with business use via hello@producthunt.com. Auth is by a non-expiring developer token, client-only token (public endpoints) or OAuth. Fair-use rate limiting applies; the headers page shows limits per application (third-party sources quote 6,250 complexity points / 15 min for GraphQL, figures conflict). — [PH API docs](https://www.producthunt.com/v2/docs); [PH rate limits](https://www.producthunt.com/v2/docs/rate_limits/headers)

### Inferences
- For a personal research tool, PH is acceptable (non-commercial). If the tool is sold, PH data needs permission.
- HN signals (points, comments on "Show HN" / "Ask HN: what app do you pay for") are a qualitative willingness-to-pay signal. Not quantitative.
- For Google Trends, use pytrends `interest_over_time` with heavy throttling and caching, or apply for the alpha.

### Gaps (not researched within tool-call budget; verify before relying)
- Indie Hackers (no known public API; product pages show self-reported or Stripe-verified revenue).
- Kickstarter (unofficial `/discover/advanced.json` endpoint).
- Gumroad / Etsy (Etsy Open API v3 needs an API key; Gumroad has no public marketplace search API).
- YouTube Data API v3 (free key, 10,000 units/day quota; search costs 100 units).
- G2/Capterra (no free API; aggressive anti-bot).

These are from background knowledge and **not verified in 2025–2026** in this session.

## 6. Public revenue-disclosure sources (TrustMRR, Indie Hackers, RevenueCat, Open Startups)

### Takeaway
**TrustMRR has an official API** (bearer token from a free account, 20 requests/min) exposing payment-provider-verified revenue and MRR for listed startups, plus an MCP server. It is the best queryable "verified revenue" source in 2026, but it skews to SaaS/web rather than iOS apps.

### Cited Findings
- TrustMRR API: base `https://trustmrr.com/api/v1`, bearer token from the developer dashboard, **20 req/min per key**. You can browse and filter startups by revenue, MRR, asking price and growth. Endpoints are `GET /api/v1/startups` and `GET /api/v1/startups/{slug}`. — [TrustMRR API docs](https://trustmrr.com/docs/api); [TrustMRR MCP](https://trustmrr.com/mcp)
- Revenue is verified by connecting the payment provider with a read-only API key. The platform is free. — [TrustMRR FAQ](https://www.trustmrr.com/faq)
- llms.txt says full timelines and deeper metric history need an account and the authenticated API, and asks automated tools **not to scrape the website**. — [trustmrr.com/llms.txt](https://trustmrr.com/llms.txt)
- Multiple third-party Apify scrapers exist, with inconsistent coverage claims (470+ vs 15,000+ startups). — [Apify innolabs](https://apify.com/innolabs/trustmrr-scraper); [Apify memo23](https://apify.com/memo23/trustmrr-scraper)

### Inferences
- Filter TrustMRR by category or keywords (e.g. "app", "iOS") to find niches where real indie revenue exists. Use the API rather than scraping (scraping is explicitly disallowed).

### Gaps
- Not verified this session:
  - Indie Hackers verified-Stripe product revenue (no public API known)
  - RevenueCat "Indie Apps" stories and State of Subscription Apps report (static content and PDFs, useful for category benchmarks such as conversion rates and prices by category, but not an API)
  - Baremetrics Open Startups (open pages per company; status in 2026 unknown)
  - X/Twitter #buildinpublic (the X API free tier is write-only or very limited; reading search needs a paid tier, from background knowledge, unverified)

## 7. Apple Search Ads / Apple Ads: free keyword popularity via API

### Takeaway
The new **Apple Ads Platform API** (released 14 Aug 2026; the old Campaign Management API v5 shuts down 26 Jan 2027) has an official **Search Term Popularity Query** endpoint. It returns the top search terms per genre and country with `rankInGenre`, `searchPopularity1to100` and `searchPopularity1to5`, weekly or monthly. Access needs an Apple Ads account with OAuth API credentials. Apple Ads accounts are free to create; whether active spend is required for these insights endpoints was not confirmed.

### Cited Findings
- `POST /v1/insights/apps/search-term-popularity/query`. Filters: week/month, countryOrRegion (EQUALS/IN), genre (15 enums: BUSINESS, EDUCATION, ENTERTAINMENT, FINANCE, FOOD_DRINK, GAMES, HEALTH_FITNESS, LIFESTYLE, NEW_PUBLICATION, PHOTO_VIDEO, PRODUCTIVITY_UTILITIES, SHOPPING, SOCIAL_NETWORKING, SPORTS, TRAVEL), searchTerm (EQUALS/IN/CONTAINS/STARTS_WITH), rankInGenre, searchPopularityInGenre, searchPopularity1to100, searchPopularity1to5. Granularity is WEEKLY_SUN_SAT or MONTHLY. The response rows contain those fields. — [Apple docs: Search Term Popularity Query](https://developer.apple.com/documentation/apple-ads-platform-api/query-app-search-term-popularity-data.md)
- There is also a keyword suggestions endpoint returning `text` plus a relative `popularity`. — [Apple docs: Query keyword suggestions](https://developer.apple.com/documentation/apple-ads-platform-api/query-keyword-suggestions.md)
- Platform API released 14 Aug 2026. Campaign Management API v5 shuts down 26 Jan 2027. Popularity is scored 1–100 by category and country, and niche terms may not appear. — [Adapty blog](https://adapty.io/blog/apple-ads-platform-api/)
- Between 29 Sep and 7 Oct 2025, US keywords with popularity above 5 dropped 77.4% (165,875 to 37,520), with the API returning 5 for almost everything. Apple also introduced a Monthly Search Term Rank Report excluding terms below 35. Counts recovered above pre-drop levels by 28 Oct 2026, with a different distribution. — [ASO.dev](https://aso.dev/blog/apple-ads-popularity-massive-drop/)

### Inferences
- This is the only official, free App Store search-volume signal. It is worth setting up an Apple Ads account (OAuth client credentials) to pull top terms per genre and country monthly.
- Historical popularity values from before Oct 2025 are not comparable with later ones.

### Gaps
- Exact access prerequisites (billing info, active campaign, minimum spend) and rate limits for the insights endpoints were not found in the sources fetched.
- Whether the popularity of an arbitrary long-tail term can be queried (vs only top terms per genre) is unclear. Adapty mentions a SEARCH mode for phrases; the doc page shows `searchTerm CONTAINS` filters.
