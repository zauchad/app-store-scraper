# Roadmap

Stan na **2026-12-15**. Priorytety wynikają z badania
[docs/research/](docs/research/README.md) („jak udowodnić, że ludzie zapłacą,
zanim napiszesz kod”). Zasada: każda nowa funkcja ma skracać drogę od
„ciekawa nisza” do „obcy ludzie zapłacili” — nie dokładać kolejnych wykresów.

## ✅ Zrobione (grudzień 2026)

| Obszar | Co | Gdzie |
|---|---|---|
| Prosty tryb | Strona **Start**: 5 sprawdzeń 🟢🟡🔴 → werdykt TESTUJ / OSTROŻNIE / ODPUŚĆ, cena, przychód dla N instalacji, apki do przejęcia, drabina walidacji | `dashboard/start_page.py`, `src/analysis/scorecard.py` |
| SEO App Store | **Wyszukiwarka fraz**: podpowiedzi App Store (fraza + a…z), konkurencja top 10, filtr marek, gotowy tytuł / podtytuł / słowa kluczowe | `src/analysis/keyword_finder.py` |
| Poradnik | Strona **Jak zacząć**: jak działa wyszukiwanie, dobra apka, checklista strony, tydzień startu, rytm po premierze | `dashboard/howto_page.py` |
| Cenniki | Ceny zakupów w apce, pełny histogram ocen i pozycja w rankingu ze stron App Store (raz w tygodniu na apkę) | `src/scraper/store_page.py`, `python run.py pricing` |
| Benchmarki | RevenueCat / Adapty 2026, AppTweak (Apple Ads 2025): konwersja, ceny, przychód na instalację, koszt instalacji | `src/analysis/benchmarks.py` |
| Kto zapłaci? | Gotowość do zapłaty z recenzji: 8 sygnałów, ceny z recenzji, „zagrania”, lista życzeń, przejścia do konkurencji | `src/analysis/wtp.py`, `python run.py wtp` |
| Głos ludzi | **Hacker News** zamiast Reddita (darmowe, bez klucza): wątki Ask HN, premiery Show HN, komentarze z prośbą o narzędzie | `src/scraper/hn_demand.py` |
| Apple Ads | **Nowe Apple Ads Platform API** (zamiast v5, które kończy się 26.01.2027): oficjalna popularność 1–100 w wyszukiwarce fraz i mikro-niszach, top frazy w kategorii | `src/scraper/apple_ads.py` |
| Trendy i nisze | Rosnące i sezonowe frazy (historia Apple Ads, backfill 53 tyg.), cotygodniowe propozycje nisz, Google Play (instalacje, luka iOS), luki w innych krajach, ruchy konkurencji, przychód wg miejsca w top-grossing; podział CI na 4 joby z budżetami czasu | `src/pipeline/{term_trends,niche_shortlist,country_gaps}.py`, `src/analysis/{term_trends,brands,momentum,revenue}.py`, `src/scraper/google_play.py`, `dashboard/insights_page.py` |
| Szybszy skan | Recenzje: jedno zapytanie do bazy na apkę zamiast na recenzję, tylko potrzebne strony RSS, 4 równolegle, budżet 20 min, pomijanie apek odświeżonych w 3 dni | `src/scraper/ingest.py` |
| Poprawki | Brakujący import w codziennym skanie; sterownik bazy dla `DATABASE_URL` w stylu psycopg; zabezpieczenia (markdown, CSV, paywall) | `src/pipeline/daily_scan.py`, `src/config.py` |

## 🔥 Teraz

1. Obserwować pierwsze przebiegi nowego workflow (4 joby, czasy kroków) i
   jakość propozycji nisz (filtr marek).
2. Po ~4 tygodniach skanów: sprawdzić „Ruchy konkurencji” na realnych danych.

## ⏭️ Dalej (Q1 2027)

3. **Kalibracja przychodów.** Lepsze udziały kategorii w top-grossing i
   korekta dla czołówki (dziś zaniżona); porównanie z Google Play.
4. **Rodzaj planu z cennika.** Tygodniowy / miesięczny / roczny z proporcji
   cen (roczny ≈ 3× miesięczny ≈ 5–6× tygodniowy); oznaczać nisze „tygodniowe”
   (ekonomia płatnej reklamy) i „roczne” (przyjazne ruchowi organicznemu).
5. **Śledzenie pozycji fraz.** Codzienna pozycja Twojej apki i konkurentów na
   5–10 wybranych frazach (iTunes Search, top 50) + wykres.
6. **Dziennik eksperymentów walidacyjnych.** Zapis testu z progiem ustalonym z
   góry (landing, przedsprzedaż, Apple Ads), wynik vs próg, kalkulator budżetu
   reklam → kliknięcia → instalacje → płacący.
7. **Nowi gracze w rankingu przychodów.** Jaki udział top-grossing mają apki
   wydane w ostatnich 1–3 latach (czy nowi w ogóle zarabiają w tej niszy).

## 🔭 Później

8. **Google Play — kalibracja** „instalacje na ocenę” dla iOS z par apek
   obecnych w obu sklepach.
9. **Podpowiedzi w innych krajach** w wyszukiwarce fraz (dziś zawsze US) i
   tłumaczenie fraz w „Lukach w krajach”.
10. **Mikro-nisze z recenzjami** — skan fraz nie pobiera dziś recenzji, więc
    „Kto zapłaci?” nie działa w zakresie mikro-niszy.
11. TrustMRR API (zweryfikowane przychody).
12. FastAPI + React, gdy pojawią się zewnętrzni klienci; alerty Slack/e-mail
    przy nowej niszy powyżej progu.

## 🚫 Świadomie pomijamy

- Product Hunt API (zakaz użytku komercyjnego), pytrends (porzucone).
- Wewnętrzny token API Apple (`amp-api`) — ryzyko prawne; strona HTML wystarcza.
- Wykrywanie SDK w apkach iOS (wymaga odszyfrowanych IPA).
- Scrapowanie biblioteki paywalli Adapty — tylko linkować.

## 🐞 Znane problemy

- `newcomer_share` i `english_only_share` bywają puste w ocenach kategorii.
- Lokalnie Python 3.15, CI na 3.11; ostrzeżenia `datetime.utcnow()`
  (przestarzałe) w kilku modułach.
- Nieużywany import `NEWCOMER_MAX_AGE_DAYS` w `src/reporting.py`.
- Apple Ads publikuje popularność tylko dla ~500 fraz na kategorię; długi
  ogon ma tylko przybliżenie. Podpowiedzi słów kluczowych Apple wymagają
  własnej opublikowanej apki.
- Wyszukiwarka App Store pozwala na ~20 zapytań/min z jednego IP — propozycje
  nisz i luki krajowe budują się przez kilka dni; wykrywanie marek jest
  heurystyczne.
- Strony App Store i podpowiedzi to nieudokumentowane źródła — mogą się zmienić
  bez ostrzeżenia; regulamin Apple ogranicza automatyzację (stąd niski wolumen
  i cache).

## 🧭 Droga do własnej apki (poza kodem)

Narzędzie jest środkiem, nie celem. Kolejność kroków jest na stronie
**Jak zacząć**; skrót:

1. Wybierz 1 niszę na stronie Start (werdykt TESTUJ lub OSTROŻNIE + wąska fraza).
2. Wyszukiwarka fraz → 5–10 fraz 🟢 (z oficjalną popularnością Apple).
3. 10 rozmów z ludźmi z problemem → landing z ceną → przedsprzedaż.
4. Wąskie MVP z twardym paywallem; strona w App Store wg checklisty; tydzień startu.
