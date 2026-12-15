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
| Poprawki | Brakujący import w codziennym skanie; zabezpieczenia (markdown, CSV, paywall) | `src/pipeline/daily_scan.py` |

## 🔥 Teraz (do 26 stycznia 2027)

1. **Migracja Apple Ads na nowe API.** Stare API (Campaign Management v5)
   przestaje działać **26.01.2027**. Przepisać `AsaVolumeProvider` na nowe
   endpointy popularności i podpowiedzi fraz; dodać „top frazy w kategorii”
   jako źródło mikro-nisz.
   - Wymaga: drugiego konta Apple z rolą *API Account Read Only*
     (właściciel konta nie może sam korzystać z API).
   - Klucz jest już wygenerowany lokalnie (poza repo).
   - Nie porównywać popularności sprzed i po październiku 2025.
2. **Popularność z Apple w wyszukiwarce fraz.** Gdy API działa — zastąpić
   przybliżenie z podpowiedzi prawdziwym wynikiem 5–100.

## ⏭️ Dalej (Q1 2027)

3. **Przedziały przychodu dla darmowych apek z zakupami.** Pozycja w rankingu
   przychodów → przedział (tabela pasm per kategoria) oraz instalacje ×
   przychód na instalację. Pokazywać tylko szerokie przedziały.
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

8. **Google Play jako drugie źródło** (`google-play-scraper`): dokładne
   instalacje, zakresy cen; kalibracja „instalacje na ocenę” dla iOS. Niski
   wolumen — regulamin Google zabrania automatyzacji.
9. **Lokalizacje / inne kraje w wyszukiwarce fraz** (podpowiedzi są teraz
   zawsze z US).
10. **Mikro-nisze z recenzjami** — skan fraz nie pobiera dziś recenzji, więc
    „Kto zapłaci?” nie działa w zakresie mikro-niszy.
11. TrustMRR API (zweryfikowane przychody), Hacker News (Algolia) jako sygnał
    popytu.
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
- `PyJWT` / `cryptography` są zakomentowane w `requirements.txt` — potrzebne
  dopiero dla Apple Ads API.
- Strony App Store i podpowiedzi to nieudokumentowane źródła — mogą się zmienić
  bez ostrzeżenia; regulamin Apple ogranicza automatyzację (stąd niski wolumen
  i cache).

## 🧭 Droga do własnej apki (poza kodem)

Narzędzie jest środkiem, nie celem. Kolejność kroków jest na stronie
**Jak zacząć**; skrót:

1. Wybierz 1 niszę na stronie Start (werdykt TESTUJ lub OSTROŻNIE + wąska fraza).
2. Wyszukiwarka fraz → 5–10 fraz 🟢; ręcznie sprawdź popularność w szkicu
   kampanii Apple Ads.
3. 10 rozmów z ludźmi z problemem → landing z ceną → przedsprzedaż.
4. Wąskie MVP z twardym paywallem; strona w App Store wg checklisty; tydzień startu.
