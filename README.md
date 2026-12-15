# Market Research Intelligence Platform

Automatyczne wykrywanie **nisz w App Store**, w których istnieje popyt, ludzie
już płacą, a obecne aplikacje zawodzą — i sprawdzanie, **czy zapłacą Tobie**,
zanim napiszesz kod.

Dashboard zaczyna się od prostego trybu:

- **Start** — jedno pytanie: *czy na tej niszy da się zarobić?* Pięć sprawdzeń
  🟢🟡🔴, werdykt **TESTUJ / OSTROŻNIE / ODPUŚĆ**, sugerowana cena, szacunek
  przychodu, konkretne apki do przejęcia, **wyszukiwarka fraz App Store** z
  gotowym tytułem / podtytułem / słowami kluczowymi oraz drabina walidacji z
  kosztami i progami „idź dalej”.
- **Jak zacząć** — poradnik od pomysłu do klientów z App Store (SEO, dobra apka,
  strona produktu, tydzień startu, rytm po premierze).
- **Zaawansowane** — Radar kategorii, Analiza kategorii, Mikro-nisze, Kto
  zapłaci?, Zmiany.

📚 Badanie, na którym opierają się benchmarki i progi:
[docs/research/](docs/research/README.md) · 🗺️ Plan rozwoju: [ROADMAP.md](ROADMAP.md)

## Dlaczego to działa (model dwupoziomowy)

```
POZIOM 1 (codziennie, tanio, bez LLM)
  Scraping rankingów + metadanych  ->  Opportunity Score dla WSZYSTKICH kategorii
  Sygnały: popyt, luka jakościowa, nasycenie, momentum
  + warstwa marketingu: ile instalacji kupisz za budżet, szansa sukcesu

POZIOM 2 (tylko TOP-K nisz, LLM)
  Recenzje (zwł. 1-3 gwiazdki)  ->  Gemini  ->  Executive Summary,
  pain points, brakujące funkcje, sugerowany kierunek dla Twojej apki
```

### Analizy bez LLM na pełnym korpusie recenzji

Niezależnie od LLM, system mieli **wszystkie** zebrane recenzje (100k+) w
deterministyczny pain-mining: leksykon tematów bólu (crashe, reklamy,
subskrypcje, synchronizacja, logowanie…), najczęstsze frazy (bigramy) z
negatywnych recenzji oraz ranking apek o najwyższym odsetku złych ocen.
To systematyczna wersja zasady „przeczytaj min. 100 recenzji konkurenta" —
wyniki trafiają też do promptu LLM jako twarde statystyki całego korpusu.

### Sygnały monetyzacji i płynności rynku

* **Monetyzacja (free→grossing)** — skanujemy `topfree` **i** `topgrossing`;
  odsetek top-free apek obecnych też w top-grossing = jedyny darmowy dowód,
  że użytkownicy w tej niszy realnie płacą. Zasila pytanie 3 checklisty.
* **Świeżość rynku** — odsetek top-apek wydanych <2 lata temu; nisko =
  rynek zabetonowany. Sekcja **Młodzi zwycięzcy** pokazuje konkretne nowe
  apki, które już się przebiły (dowód wykonalności + wzorce wejścia).
* **Instalacje/mies. per apka** — tempo przyrostu ocen między skanami →
  popyt DZIŚ, nie suma historyczna.

### Keyword discovery i geo-arbitraż (Mikro-nisze)

* **Crawl autocomplete Apple** (fraza + a–z) → long-tail frazy, które ludzie
  faktycznie wpisują — weryfikowalny popyt zamiast zgadywania.
* **Geo-radar** — ta sama fraza porównana w US/GB/DE/FR/PL: gdzie konkurencja
  najsłabsza, tam zlokalizowana wersja apki wchodzi najtaniej.

### Zewnętrzne sygnały popytu (opcjonalne, darmowe)

* **Apple Ads search popularity (1–100)** — oficjalna popularność fraz z
  darmowego konta Apple Ads (bez wydatków). Apple podaje ją tylko dla ~500
  najpopularniejszych fraz na kategorię; reszta → przybliżenie z podpowiedzi.
  Konfiguracja: sekcja „Oficjalna popularność fraz z Apple Ads” niżej.
* **Głos ludzi — Hacker News** (`src/scraper/hn_demand.py`) — wątki „Ask HN”
  o narzędziach dla tematu, premiery „Show HN” (konkurencja indie) i
  komentarze typu „is there an app…”, „I'd pay…”, „alternative to…”. Darmowe,
  bez konta i klucza (publiczne API HN Algolia). Mocne dla apek do pracy i
  produktywności, słabe dla nisz konsumenckich. Przycisk na Start (pod
  wyszukiwarką fraz) i w Mikro-niszach. Reddit odpada: od końca 2025 jego API
  wymaga ręcznie zatwierdzanej rejestracji.
* **Sensor Tower / data.ai — celowo pominięte**: $2–10k+/rok, a do *rankingu*
  nisz (nie wyceny firm) darmowe heurystyki wystarczają. Najtańsza realna
  walidacja to i tak mała kampania Apple Search Ads (200–500 zł) na frazę
  z Mikro-nisz — daje PRAWDZIWE CPI i konwersję.

### Eksport i raporty

* Eksport CSV tabel (Radar, Mikro-nisze) oraz **jednoklikowy raport niszy
  (.md)** łączący scoring, pain-mining, AI, kandydatów i checklist — gotowy
  artefakt do udostępnienia.

### Sygnały strukturalne niszy (darmowe, z iTunes Lookup)

* **Koncentracja wydawców** — czy niszę trzyma 10 firm, czy 1 firma z 10
  apkami (`artistId`); udział największego wydawcy w ocenach.
* **Luka lokalizacyjna** — odsetek dużych konkurentów wydających apkę tylko
  po angielsku (`languageCodesISO2A`) = otwarcie na rynki językowe.
* **Psujące się apki** — ocena bieżącej wersji vs lifetime
  (`averageUserRatingForCurrentVersion`): użytkownicy odwracają się TERAZ,
  bez czekania na historię skanów.
* **Release notes konkurencji** — co i jak szybko konkurenci wydają.
* **Checklist 5 pytań weryfikacji niszy** (dotkliwość problemu, przewaga,
  monetyzacja, wzrost, unikalna przewaga) — auto-wypełniany danymi
  w zakładce Analiza.

Nie musisz ręcznie wskazywać kategorii — lista kategorii App Store jest skończona,
więc system skanuje je **wszystkie automatycznie**. **Gry są domyślnie wykluczone**
(kapitałochłonna produkcja) — zmienisz to w `.env`.

### POZIOM 3 — Micro-Niche Explorer (poniżej top-chartów)

Top-charty każdej kategorii są z definicji własnością gigantów, więc na ich
poziomie „wszystko wygląda na nasycone". Prawdziwe okazje żyją niżej — na
poziomie słów kluczowych / długiego ogona. Pętla:

```
LLM proponuje konkretne mikro-nisze (np. "budgeting for couples")
   -> Search API zwraca apki realnie konkurujące o to zapytanie
   -> sygnał search-interest (autocomplete App Store) + zaangażowanie apek = POPYT
   -> ten sam scoring (Opportunity = atrakcyjność x contestability)
   -> ranking mikro-nisz z guardrailem gigantów
```

Przykład z żywych danych: kategoria *Finance* = 3/100 (rynek gigantów), ale
mikro-nisza *"budgeting for couples"* = **55/100** (zero gigantów, konkurencja
fatalnie oceniana). Tego nie widać na poziomie kategorii.

**Sygnał search-interest (popyt wyszukiwań).** Prawdziwy wolumen wyszukiwań to
domena płatnych API (Apple Search Ads popularity 5–100, AppTweak, Sensor Tower).
Domyślnie używamy **darmowego proxy**: autocomplete App Store (`MZSearchHints`),
które Apple sortuje ~wg popularności. Odpowiada na pytanie „czy ludzie w ogóle to
wyszukują?" (0..1). Dzięki temu odróżniamy nisze z realnym popytem (*"speech
therapy practice"*, *"adhd focus timer"* → ~1.0) od czystych luk jakości bez
ruchu (*"post surgery recovery"* → 0.05: świetna luka, ale cienki popyt).
Provider jest wymienny (`VOLUME_PROVIDER`) — podmienisz proxy na płatne ASO API
bez dotykania scoringu. Waga miksu popytu: `DEMAND_SEARCH_WEIGHT` (domyślnie 0.5).

```bash
# Waliduj własne pomysły na nisze:
python run.py keywords --genre 6015 --terms "budgeting for couples, invoice for freelancers"
# Albo pozwól LLM zaproponować kandydatów dla motywu:
python run.py keywords --generate --theme "personal finance for gig workers" --genre 6015 --n 15
```

**Automatyczne drążenie (Poziom 3 bez klikania).** `python run.py discover` bierze
najlepsze *kontestowalne* kategorie z Poziomu 1 (pomija rynki gigantów), LLM sam
generuje dla nich mikro-nisze, skanuje je i zapisuje (`source="auto"`). Odpala się
w codziennym cronie po `scan` + `deep-dive`, więc dashboard zawsze pokazuje świeże,
wygrywalne nisze bez ręcznej pracy.

```bash
python run.py discover                      # top kategorie -> auto mikro-nisze
python run.py discover --top-k 5 --per-category 12
```

W dashboardzie: zakładka **Micro-Niche Explorer** (generuj AI / wpisz ręcznie ->
ranking + szczegóły konkurentów + search-interest).

### Sygnały „jak w płatnych narzędziach" (za darmo)

Trzy dodatki zbliżające analizę do AppTweak / data.ai / Sensor Tower — wszystkie
z danych, które już przepływają przez system (zero płatnych zapytań):

- **Update cadence / porzucone forty** — z `currentVersionReleaseDate` (Lookup)
  liczymy, ile silnych apek nie było aktualizowanych >12 mies. Zaniedbany, duży
  incumbent = świeża okazja mimo starych recenzji. Widoczne w *Niche Deep Dive*.
- **Rank velocity / Breakout** — porównujemy pozycję w rankingu między skanami i
  pokazujemy apki najszybciej pnące się w górę (odpowiednik listy *Rising* z
  data.ai). Wpięte też w *momentum* score. Sekcja **Breakout** w *Opportunity
  Radar* (wymaga ≥2 dni historii).
- **Keyword difficulty (ASO)** — dla mikro-niszy liczymy trudność wyprzedzenia
  apek już rankujących (autorytet = wolumen ocen + twierdze). W parze z
  search-interest daje kwadrant AppTweak: **wysoki popyt + niska trudność = sweet
  spot**. Kolumny *Popyt wysz.* i *Trudność* w *Micro-Niche Explorer*.
- **Heurystyczne pasma instalacji/przychodów** — z liczby ocen szacujemy *rząd
  wielkości* instalacji (lifetime: `oceny / 1–3%`), pokazywany jako szerokie
  pasmo z etykietą `≈ … (heur.)`. To NIE są zmierzone pobrania (te wymagają
  paneli), ale do rankingu/filtrowania („hobby na 5k vs biznes na 500k")
  oddają ~80% wartości Sensor Tower. Przychód liczymy tylko dla apek płatnych
  (cena × instalacje); dla freemium/IAP uczciwie zostawiamy puste.
- **Trend jakości + spadki ocen** — z historii `avg_rating_top` rysujemy, czy
  jakość konkurencji rośnie czy spada (spadek = świeża luka). Sekcja
  *Spadki jakości* w *Opportunity Radar* wskazuje apki z osuwającą się oceną
  (użytkownicy niezadowoleni = okno na lepszy produkt). Wymaga ≥2 skanów.

### Warstwa trendów (zwrot z miesięcy zbierania danych)

Trzy rzeczy, które nabierają wartości dopiero z historią — dlatego warto zbierać
codziennie od teraz:

- **Wzrost N-tygodniowy** — zamiast szumu dzień-do-dnia liczymy medianę wzrostu
  zaangażowania (liczby ocen) w oknie N tygodni. Kolumna *Wzrost 4-tyg.* w
  *Opportunity Radar* (pokazuje `n/d` do czasu uzbierania historii). Kod:
  `src/analysis/trends.py`.
- **Retencja / downsampling** — `python run.py retention` (**domyślnie WYŁĄCZONA**,
  `RETENTION_ENABLED=false` → trzymamy wszystkie surowe snapshoty bezterminowo;
  uruchom ręcznie flagą `--force` albo włącz `RETENTION_ENABLED=true`). Gdy
  włączona: pełne dzienne snapshoty przez 60 dni (`RETENTION_DAILY_DAYS`), starsze
  redukowane do jednego na apkę na tydzień → baza pozostaje płaska.
  **Ważne — co retencja KASUJE, a co ZOSTAJE NA ZAWSZE:** rusza wyłącznie
  `app_snapshots` (surowa seria czasowa) i nawet tam nie usuwa całości —
  punkty tygodniowe zostają bezterminowo (trendy się nie urywają). **Nigdy** nie
  tyka "wniosków": `category_insights` (podsumowania LLM), `category_scores`
  (dzienna historia Opportunity), `keywords`/`keyword_scores` (mikro-nisze),
  `reviews` ani `apps` — te trzymamy w całości, na zawsze.
- **Cotygodniowy digest** — `python run.py digest` (i zakładka **Co się zmieniło**
  w dashboardzie) składa jeden brief: rosnące nisze, najlepsze osiągalne okazje,
  nowe mikro-nisze, breakouty, spadki jakości i porzucone forty. Zapisywany też
  do `data/digest_YYYYMMDD.md`.

### Limity darmowego LLM (Gemini)

Domyślny model to `gemini-flash-latest` (alias zawsze wskazujący aktualny model
Flash). **Uwaga:** stary `gemini-2.5-flash` zwraca dla nowych projektów API błąd
`404 „no longer available to new users"` — dlatego używamy aliasu. Darmowy tier
Flasha ma dzienny limit, więc pełny `all` uruchomiony **dwa razy tego samego dnia
może trafić na 429**. Zabezpieczenia w kodzie: throttling (`LLM_MIN_INTERVAL_
SECONDS`), retry na przejściowe 429 (`LLM_MAX_RETRIES`), *circuit breaker* po
wyczerpaniu limitu oraz wyłączone „myślenie" (thinking_budget=0) dla stabilnego
JSON.

**Pula kluczy (zwielokrotnienie limitu).** Ustaw `GEMINI_API_KEYS` na kilka kluczy
po przecinku — gdy jeden wyczerpie dzienny limit (429 PerDay), aplikacja
automatycznie rotuje na następny. Klucze z **różnych projektów Google Cloud** mają
niezależne pule (np. 3 klucze ≈ 60 zapytań/dzień). Circuit breaker aktywuje się
dopiero, gdy padną wszystkie. (Uwaga: mnożenie projektów wyłącznie dla obejścia
limitów bywa w szarej strefie ToS Google — na własną odpowiedzialność.)

Inne opcje: uruchamiaj `deep-dive`/`discover` **max raz dziennie**, ustaw
wyżej-limitowy/szybszy model (`GEMINI_MODEL`, np. `gemini-flash-lite-latest`),
albo włącz płatny plan.

## Architektura

```mermaid
flowchart LR
  A["Apple: RSS charts, Lookup/Search, reviews RSS"] --> B[Scraper / Ingest]
  P["Apple: product pages (IAP prices, rating histogram)"] --> B
  H["Apple: search autocomplete"] --> K[Keyword finder]
  B --> C[(PostgreSQL / SQLite)]
  C --> D["Level 1: Opportunity Score + marketing"]
  C --> W["WTP mining + pricing + benchmarks"]
  C --> E["Level 2: LLM synthesis (Gemini, optional)"]
  D --> F[Streamlit: Start / Jak zacząć / Zaawansowane]
  W --> F
  E --> F
  K --> F
  G["GitHub Actions (daily cron)"] --> B
```

## Stos technologiczny

| Warstwa       | Technologia                        | Hosting (darmowy MVP)          |
|---------------|------------------------------------|--------------------------------|
| Scraping      | `requests` + iTunes RSS/Lookup     | GitHub Actions (cron)          |
| Baza danych   | SQLAlchemy (SQLite / Postgres)     | Supabase (free Postgres)       |
| Analiza LLM   | Google Gemini (`google-genai`)     | Google AI Studio (free tier)   |
| Dashboard     | Streamlit + Plotly                 | Streamlit Community Cloud      |

Kod jest DB-agnostyczny: **lokalnie działa na SQLite bez żadnej instalacji**,
a na produkcji wystarczy podać `DATABASE_URL` do Supabase.

## Szybki start (lokalnie, ~5 min)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # opcjonalnie wpisz GEMINI_API_KEYS
python run.py scan            # Poziom 1: scrape + Opportunity Score (SQLite)
python run.py pricing         # cenniki konkurencji (ceny planów, histogram ocen)
python run.py deep-dive       # Poziom 2: analiza LLM (wymaga GEMINI_API_KEYS)
streamlit run dashboard/app.py
```

Bez klucza LLM Poziom 1 (heatmapa okazji + marketing) działa w pełni; Deep Dive
pokaże instrukcję, jak go włączyć.

### Dashboard

Górny pasek nawigacji:

| Strona | Do czego |
|---|---|
| **Start** (domyślna) | Werdykt dla niszy, cena, przychód, apki do przejęcia, wyszukiwarka fraz, drabina walidacji |
| **Jak zacząć** | Poradnik: wyszukiwanie w App Store, dobra apka, checklista strony, start, po starcie |
| **Trendy i nisze** | Propozycje nisz tygodnia, rosnące frazy (Apple, z sezonowością), luki w innych krajach, ruchy konkurencji, przychód wg miejsca w top-grossing |
| Zaawansowane → **Radar kategorii** | Ranking nisz, mapa popyt × jakość, breakouty, spadki jakości |
| Zaawansowane → **Analiza kategorii** | Problemy użytkowników, brakujące funkcje, do 5 kandydatów „sklonuj i ulepsz” |
| Zaawansowane → **Mikro-nisze** | Walidacja konkretnych fraz (kliknij wiersz → szczegóły) |
| Zaawansowane → **Kto zapłaci?** | Gotowość do zapłaty z recenzji: sygnały, ceny, „zagrania”, lista życzeń, dowody |
| Zaawansowane → **Zmiany** | Cotygodniowy digest |

Każda sekcja ma **„ℹ️ Na jakich danych?”** (źródło i wzór wskaźnika), wszystkie
apki są podlinkowane do App Store, a w sidebarze jest słowniczek pojęć.

## CLI

```bash
python run.py init                  # utwórz schemat bazy
python run.py scan                  # Poziom 1 (codzienny)
python run.py scan --no-reviews     # szybciej, bez pobierania recenzji
python run.py deep-dive             # LLM dla TOP-K nisz
python run.py deep-dive --genre 6013
python run.py discover              # Poziom 3: auto-drążenie top kategorii w mikro-nisze
python run.py keywords --terms "..."  # ręczna walidacja mikro-nisz
python run.py retention            # downsampling starych snapshotów (płaska baza)
python run.py digest               # cotygodniowy brief "co się zmieniło"
python run.py pricing --limit 250   # cenniki konkurencji ze stron App Store (raz w tyg. na apkę)
python run.py wtp --genre 6013      # raport "kto zapłaci?" z recenzji (markdown)
python run.py all                   # scan + deep-dive + discover + retention (pełny job)
python run.py term-trends           # historia popularności fraz z Apple Ads (backfill, potem tydzień)
python run.py shortlist             # propozycje nisz tygodnia (Apple → długi ogon → pieniądze + Google Play)
python run.py country-gaps          # popularne frazy w innych krajach, słaba / nieprzetłumaczona konkurencja
```

## Wdrożenie produkcyjne (darmowe) — krok po kroku

Architektura hostingu: **Supabase** (baza) + **GitHub Actions** (codzienny scan)
+ **Streamlit Cloud** (dashboard). Wszystko na darmowych tierach.

### 1. Baza danych — Supabase

1. Załóż projekt na [supabase.com](https://supabase.com) (free tier).
2. *Project Settings -> Database -> Connection string*. Wybierz **Connection
   pooler** (nie „Direct") — pooler ma adres **IPv4**, którego wymagają runnery
   GitHub Actions (direct `db.xxx.supabase.co` jest dziś IPv6-only).
3. Zbuduj `DATABASE_URL` w formacie SQLAlchemy (dopisz `+psycopg2` i `sslmode`):
   ```
   postgresql+psycopg2://postgres.PROJECTREF:HASLO@aws-0-REGION.pooler.supabase.com:5432/postgres?sslmode=require
   ```
   (port `5432` = session pooler; działa najprościej z SQLAlchemy.)
4. Schemat utworzy się sam przy pierwszym `run.py scan` (`init_db()`), nie musisz
   ręcznie odpalać SQL.

### 2. LLM — Google AI Studio

Wygeneruj darmowy klucz (lub kilka) na [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
-> `GEMINI_API_KEYS` (po przecinku, jeśli pula).

### 3. Codzienny scan — GitHub Actions

1. Wypchnij repo na GitHub.
2. *Settings -> Secrets and variables -> Actions -> New repository secret*:
   - `DATABASE_URL` (string z kroku 1)
   - `GEMINI_API_KEYS` (jeden klucz albo kilka po przecinku)
   - (opcjonalnie) `RAPIDAPI_KEY` — jeśli chcesz MODE A.
3. (opcjonalnie) *Variables*: `STORE_COUNTRY`, `TOP_N_APPS`, `MARKETING_BUDGET_PLN`,
   `DEEP_DIVE_TOP_K`.
4. Workflow [.github/workflows/daily-scan.yml](.github/workflows/daily-scan.yml)
   uruchomi się codziennie (05:10 UTC) — albo ręcznie przez *Run workflow*.
   Workflow ma **4 joby**, każdy z własnym limitem GitHub (60 min) i własnym
   budżetem czasu kroków, więc żaden nie zbliża się do limitu:
   - `scan`: skan US (recenzje z budżetem 20 min, apki odświeżone w ostatnich
     3 dniach są pomijane) i PL;
   - `enrich` (po `scan`): cenniki konkurencji, deep-dive LLM, mikro-nisze,
     retencja;
   - `insights` (równolegle): trendy fraz Apple, propozycje nisz, luki krajowe —
     długie kroki kontynuują pracę następnego dnia;
   - `digest` (na końcu): cotygodniowy brief.

### 4. Dashboard — Streamlit Community Cloud

1. Na [share.streamlit.io](https://share.streamlit.io) *New app* -> wskaż repo
   i plik `dashboard/app.py`. W *Advanced settings* wybierz **Python 3.11**.
2. W *Settings -> Secrets* wklej zawartość według
   [.streamlit/secrets.toml.example](.streamlit/secrets.toml.example)
   (minimum `DATABASE_URL` + `GEMINI_API_KEYS`). Dashboard mostkuje sekrety do
   zmiennych środowiskowych automatycznie — zero zmian w kodzie.
3. Deploy. Dashboard czyta tę samą bazę Supabase, którą zasila cron.

### 5. Digest na Slacka / e-mail (żeby system raportował do Ciebie)

Cron po każdym skanie wysyła digest (`python run.py digest --send`) na
skonfigurowane kanały — wystarczy dodać sekrety w GitHub Actions:

* **Slack** (2 min): utwórz [Incoming Webhook](https://api.slack.com/messaging/webhooks)
  -> sekret `SLACK_WEBHOOK_URL`.
* **E-mail** (Gmail): włącz 2FA -> *App Passwords* -> sekrety `SMTP_HOST`
  (`smtp.gmail.com`), `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_TO`
  (wielu odbiorców po przecinku).

Brak konfiguracji = krok jest pomijany bez błędu. Lokalnie przetestujesz przez
`python run.py digest --send`.

Kolejność uruchomienia: najpierw odpal raz workflow (żeby były dane), potem
otwórz dashboard.

## Jak czytać wyniki (perspektywa analityka)

- **Opportunity Score (0-100)** — łączy popyt, lukę jakościową, niskie nasycenie
  i momentum. Wysoki = strukturalnie atrakcyjna nisza.
- **Momentum** — najważniejszy filtr szumu. Na dzień 1 jest neutralny; wyostrza
  się z każdym kolejnym skanem. Nisza z rosnącym momentum > statyczna nisza.
- **Twierdze (strong incumbents)** — apki z oceną ≥4.5 i ≥5000 recenzji. Dużo
  twierdz = trudno wygryźć konkurencję nawet przy dobrym produkcie.
- **Szansa sukcesu** — łączy atrakcyjność niszy, potencjał organiczny (luka
  jakościowa) i realny zasięg płatny vs skala konkurencji przy Twoim budżecie.
- **CPI / instalacje** — benchmarki edytowalne w
  [src/scraper/categories.py](src/scraper/categories.py). To filtr „czy w ogóle
  Cię na to stać", nie prognoza.

## Dostęp do tekstu recenzji (stan: grudzień 2026)

Klasyczny RSS recenzji Apple (`.../rss/customerreviews/...`) bywał pusty w
2026, ale w **grudniu 2026 znów zwracał tekst** (skan zebrał ~22 tys. recenzji
z ~400 apek). Traktuj go jako źródło *best effort*: może zniknąć bez
ostrzeżenia, dlatego system działa też bez niego.

Poziom 2 (LLM) działa w **dwóch trybach**, wybieranych automatycznie:

- **MODE A — recenzje** (preferowany): pełne pain-pointy z recenzji 1-3 gwiazdki.
  Wymaga tekstu recenzji → podepnij tani provider (patrz niżej).
- **MODE B — pozycjonowanie konkurencji** (darmowy fallback, gdy brak recenzji): LLM
  analizuje **opisy konkurentów** (darmowe z iTunes Lookup) + sygnały ilościowe
  i wnioskuje luki w pozycjonowaniu oraz słabe punkty liderów.

### Jak odblokować MODE A (pełne recenzje)

Warstwa providerów recenzji jest już wbudowana
([src/scraper/review_providers.py](src/scraper/review_providers.py)). Wystarczy
konfiguracja — zero zmian w kodzie pipeline'u/dashboardu.

**Opcja 1 — RapidAPI (rekomendowana, tania, headless):**

1. Wejdź na RapidAPI i zasubskrybuj dowolne API typu "App Store Reviews"
   (większość ma darmowy tier lub ~0-15 USD/mies.).
2. W `.env` (lub sekretach) ustaw:
   ```
   REVIEW_PROVIDER=rapidapi
   RAPIDAPI_KEY=twoj_klucz
   RAPIDAPI_HOST=host-z-rapidapi.p.rapidapi.com
   RAPIDAPI_REVIEWS_URL=https://host-z-rapidapi.p.rapidapi.com/reviews?app_id={app_id}&country={country}&page={page}
   ```
   Parser jest odporny — akceptuje typowe nazwy pól (`rating`/`score`,
   `review`/`body`/`content`/`text`, `author`/`userName`, ...), więc działa z
   wieloma różnymi API bez zmian w kodzie.
3. `python run.py scan` — recenzje wpadają do bazy, a `deep-dive` automatycznie
   przełącza się na MODE A.

**Opcja 2 — własny provider:** dodaj podklasę `ReviewProvider` i zwróć ją w
`get_review_provider()`. Reszta systemu pozostaje bez zmian.

## Ograniczenia (świadome, MVP)

- **Recenzje**: patrz sekcja wyżej — Poziom 2 działa na fallbacku bez dopłat.
- **CPI/prawdopodobieństwo**: heurystyki do rankowania, nie prognozy księgowe.
- **Momentum**: wymaga historii — wartość rośnie po kilku dniach skanów.

## Roadmap

Zobacz [ROADMAP.md](ROADMAP.md) — zrobione, priorytety, dalsze kroki i znane problemy.

## Monetyzacja

System kredytów + odblokowanie pełnej **Analizy** (1 kredyt/nisza) oraz plan **Pro**
(CSV + 15 kredytów/mies.). Lokalnie wyłączone domyślnie (`MONETIZATION_ENABLED=false`).

Jak wygląda ścieżka zakupu:

1. **Landing** pokazuje dzisiejszy Radar na żywo (top 5 realnych nisz, reszta zasłonięta).
2. **Rejestracja** — Google jednym kliknięciem albo kod z e-maila (bez hasła);
   nowe konto dostaje **1 darmowe odblokowanie** (`SIGNUP_BONUS_CREDITS=1`).
3. **Paywall** pokazuje konkretny sygnał z zamkniętej części (np. najczęstszy ból
   z recenzji konkurencji), nie samą listę obietnic.
4. **Zakup** — link checkout niesie e-mail kupującego i klucz niszy, więc webhook
   **odblokowuje dokładnie tę niszę**, a otwarta karta odświeża się sama.
   Zakup bez zalogowania trafia do `pending_grants` i jest przyznawany przy
   pierwszym logowaniu na ten e-mail.

**Pełna instrukcja go-live:** [docs/MONETIZATION.md](docs/MONETIZATION.md)

Szybka walidacja konfiguracji i konwersji:

```bash
python run.py billing-check --strict
python run.py billing-check --simulate-webhook --user-id YOUR_SUPABASE_UUID
python run.py funnel --days 30      # rejestracja → paywall → zakup
pytest tests/ -v
```

## Jak liczona jest strona „Start”

| Sprawdzenie | Dane | Zielone, gdy |
|---|---|---|
| Czy ludzie tego chcą? | liczba ocen apek w top (popyt) | wynik popytu ≥ 0,60 |
| Czy ktoś już zarabia? | udział apek w rankingu przychodów, % sprzedających zakupy w apce | ≥ 45% w rankingu lub ≥ 60% z zakupami |
| Czy płacący są niezadowoleni? | % recenzji o cenie/rozliczeniach/paywallu, % ocen 1–2★ | ≥ 12% recenzji lub ≥ 8% ocen |
| Czy mały gracz może wejść? | contestability, liczba gigantów (> 3 mln ocen) | ≥ 0,35 i < 2 gigantów |
| Czy płatna reklama się zwraca? | przychód z instalacji w 1. roku ÷ koszt instalacji Apple Ads | ≥ 1,0 |

Werdykt: 2 pkt za 🟢, 1 za 🟡; ≥ 7/10 = TESTUJ, ≥ 4 = OSTROŻNIE, brak popytu
lub pieniędzy = ODPUŚĆ. Progi są jawnymi stałymi w `src/analysis/scorecard.py`.
Benchmarki (`src/analysis/benchmarks.py`) to mediany RevenueCat *State of
Subscription Apps 2026*, Adapty 2026 i AppTweak (Apple Ads 2025, US) —
źródła i ograniczenia w [docs/research/](docs/research/README.md).

**Cenniki konkurencji** (`python run.py pricing`) pochodzą z publicznych stron
App Store: ceny zakupów w apce, pełny histogram ocen, pozycja w rankingu. Każda
apka jest odświeżana najwyżej raz w tygodniu, 1,5 s przerwy między zapytaniami,
w CI maks. 250 stron dziennie (regulamin Apple ogranicza automatyzację).

**Wyszukiwarka fraz (App Store SEO)** — wpisz 1–2 słowa („habit tracker”).
Narzędzie pobiera podpowiedzi App Store (fraza + a…z), ocenia konkurencję w top
10 dla każdej frazy (oceny liderów, fraza w tytułach, przestarzali / słabo
oceniani liderzy), odfiltrowuje wyszukiwania marek i układa gotowy tytuł (30),
podtytuł (30) i pole słów kluczowych (100 znaków) bez powtórzeń
(`src/analysis/keyword_finder.py`). Popularność to przybliżenie z kolejności
podpowiedzi albo — z Apple Ads — oficjalna wartość 1–100 (niżej).

### Trendy i nisze (Apple Ads + Google Play)

Strona **Trendy i nisze** i kroki joba `insights` (wymagają Apple Ads, niżej):

| Funkcja | Jak działa | Dane |
|---|---|---|
| **Rosnące frazy** | Średnia popularność z ostatnich 4 tyg. vs 8 tyg. wcześniej; „nowa” = weszła do top ~500 kategorii; sezon = miesiąc szczytu (rok danych) | Apple Ads, tygodniowo; US 53 tyg., GB i DE 13 tyg. (`TREND_COUNTRIES`) |
| **Propozycje nisz** | Top frazy Apple → bez marek → rozwinięcie w długi ogon (wyszukiwarka fraz) → wynik = szansa × pieniądze × trend × luka Android | Apple Ads, wyszukiwarka App Store, cenniki, top-grossing, Google Play |
| **Google Play** | Prawdziwe instalacje top 5 apek dla frazy; „luka iOS” = lider na Androidzie ≥ 1 mln, liderzy iOS < 5 tys. ocen. Przycisk także na Start | Publiczne strony Google Play (mały wolumen) |
| **Luki w krajach** | Frazy popularne w GB/DE/FR/ES/IT/NL/PL/SE, gdzie top apki są słabe lub nie mają lokalnego języka | Apple Ads + wyszukiwarka App Store danego kraju (`GAP_COUNTRIES`) |
| **Ruchy konkurencji** | Nowe oceny/dzień: 14 dni vs 14 dni wcześniej; apki w top-grossing bez aktualizacji > 1 roku; podwyżki cen | Codzienne snapshoty (po ~4 tyg. skanów) |
| **Ile zarabia top** | Miejsce w top-grossing kategorii → przychód/mies. (krzywa potęgowa, kalibracja USA 2015 ×3, pasmo ÷2…×2) | Snapshoty top-grossing |

Ograniczenia: wyszukiwarka App Store pozwala na ~20 zapytań/min, więc joby
mają ograniczone tempo, a propozycje nisz dopisują się przez kolejne dni
tygodnia (marki są zapamiętywane na 60 dni). Wykrywanie marek jest
heurystyczne. Szacunek przychodu to rząd wielkości (dla top 5 zwykle zaniżony).
Google Play nie ma oficjalnego API do wyszukiwania; regulamin ogranicza
automatyzację, więc pobieramy tylko 5 apek na frazę i z przerwami.

### Oficjalna popularność fraz z Apple Ads (opcjonalnie, darmowe)

Zweryfikowane 2026-12-15: nowe **Apple Ads Platform API**
(`api.ads.apple.com/v1`, `src/scraper/apple_ads.py`) zwraca oficjalną
popularność **1–100** bez żadnych wydatków na reklamy. Ograniczenie: Apple
publikuje tylko **~500 najczęściej wyszukiwanych fraz na kategorię i kraj**
(najniższe ≈ 48–56/100). Fraza spoza listy jest więc rzadziej wyszukiwana —
wyszukiwarka fraz pokazuje ją jako „< ~50” i skaluje przybliżenie z podpowiedzi
w dół. Podpowiedzi słów kluczowych Apple działają dopiero dla Twojej własnej
opublikowanej apki.

Konfiguracja:

1. Konto Apple Ads **Advanced** (Basic nie ma API).
2. *User Management* → zaproś **osobne konto Apple** z rolą *API Account Read
   Only* (właściciel konta nie może sam używać API; zaproszony e-mail musi być
   głównym adresem tego konta Apple).
3. Klucz EC P-256, trzymany **poza repo**:
   `openssl ecparam -genkey -name prime256v1 -noout -out private-key.pem` i
   `openssl ec -in private-key.pem -pubout -out public-key.pem`. Jako użytkownik
   API: *Account Settings → API* → wklej klucz publiczny.
4. W `.env`: `ASA_CLIENT_ID`, `ASA_TEAM_ID`, `ASA_KEY_ID`, `ASA_ORG_ID` (ID
   konta), `ASA_PRIVATE_KEY` (ścieżka do `.pem`) i `VOLUME_PROVIDER=asa`.
5. (CI, opcjonalnie) sekrety repo `ASA_*` — `ASA_PRIVATE_KEY` jako treść PEM — i
   zmienna `VOLUME_PROVIDER=asa`.

Efekt: kolumna **Apple (1–100)** w wyszukiwarce fraz, lista **najczęściej
wyszukiwanych fraz w kategorii** na stronie Start oraz oficjalna popularność w
mikro-niszach. Każdy błąd API → cichy powrót do darmowego przybliżenia.
Bez API: popularność widać też ręcznie w kroku słów kluczowych szkicu kampanii
(nie uruchamiaj jej).
