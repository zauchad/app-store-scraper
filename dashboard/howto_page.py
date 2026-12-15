"""Dashboard page: "Jak zacząć" - from idea to organic installs.

A static, practical playbook for a solo developer: how App Store search works,
how to build an app that ranks and converts, the listing checklist, launch week
and the weekly routine after launch. Each step points to the tool in this
dashboard that answers it.
"""
from __future__ import annotations

import streamlit as st

_ROADMAP = [
    ("1", "Wybierz niszę", "Start → werdykt i 5 sprawdzeń", "1 dzień"),
    ("2", "Znajdź frazy", "Start → „Jakie frazy wpisują ludzie?”", "1 godz."),
    ("3", "Sprawdź, czy zapłacą", "Start → drabina walidacji (kroki 2–4)", "2–6 tyg."),
    ("4", "Zbuduj wąskie MVP", "Ten poradnik → „Dobra apka”", "4–8 tyg."),
    ("5", "Przygotuj stronę w App Store", "Ten poradnik → checklista strony", "2–3 dni"),
    ("6", "Tydzień startu", "Ten poradnik → plan startu", "1 tydz."),
    ("7", "Co tydzień: mierz i poprawiaj", "App Store Connect → Analytics", "stale"),
]


def page_howto() -> None:
    st.title("Jak zacząć: od pomysłu do klientów z App Store")
    st.caption("Praktyczny plan dla jednej osoby. Większość darmowych instalacji to "
               "**wyszukiwanie w App Store** — dlatego zaczynasz od fraz, nie od kodu.")

    st.markdown("#### Mapa drogi")
    st.markdown("| # | Co zrobić | Gdzie | Czas |\n|---|---|---|---|\n" + "\n".join(
        f"| {n} | **{title}** | {where} | {time} |" for n, title, where, time in _ROADMAP))

    tabs = st.tabs(["🔎 Jak działa wyszukiwanie", "🧱 Dobra apka", "🖼️ Strona w sklepie",
                    "🚀 Tydzień startu", "📈 Po starcie", "⚠️ Błędy"])
    with tabs[0]:
        _search_basics()
    with tabs[1]:
        _good_app()
    with tabs[2]:
        _listing_checklist()
    with tabs[3]:
        _launch_week()
    with tabs[4]:
        _after_launch()
    with tabs[5]:
        _mistakes()

    st.caption("Limity i zasady wg dokumentacji Apple (App Store Connect, App Review "
               "Guidelines) na grudzień 2026. Czynniki rankingu nie są publiczne — opis "
               "to konsensus praktyków ASO, nie oficjalny algorytm.")


def _search_basics() -> None:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### Co App Store czyta (i co ignoruje)")
        st.markdown(
            "| Pole | Limit | Indeksowane? |\n|---|---|---|\n"
            "| **Nazwa apki** | 30 znaków | ✅ najsilniej |\n"
            "| **Podtytuł** | 30 znaków | ✅ |\n"
            "| **Słowa kluczowe** (ukryte) | 100 znaków | ✅ |\n"
            "| Nazwy zakupów w apce | 30 znaków | ✅ (widoczne w wynikach) |\n"
            "| Nazwa dewelopera | — | ✅ |\n"
            "| Opis | 4000 znaków | ❌ nie wpływa na wyszukiwanie |\n"
            "| Tekst promocyjny | 170 znaków | ❌ (ale zmienisz go bez aktualizacji) |")
        st.markdown(
            "Apple **łączy słowa ze wszystkich pól** w frazy: jeśli w nazwie jest "
            "„Habit Tracker”, a w słowach kluczowych „widget”, apka może się pojawić na "
            "„habit tracker widget”. Dlatego **nie powtarzaj słów** między polami — "
            "każde powtórzenie to zmarnowane znaki.")
    with b:
        st.markdown("##### Co decyduje o pozycji")
        st.markdown(
            "1. **Dopasowanie tekstu** — fraza w nazwie > podtytuł > słowa kluczowe.\n"
            "2. **Konwersja** — ilu oglądających stronę pobiera apkę (ikona, "
            "screenshoty, ocena).\n"
            "3. **Tempo pobrań** — nagły wzrost pobrań podnosi pozycje na wszystkie frazy.\n"
            "4. **Oceny** — ich liczba i świeżość; poniżej ~4.0 ludzie rzadziej pobierają.\n"
            "5. **Retencja i zwroty** — apki, które ludzie od razu usuwają, spadają.")
        st.info("**Strategia dla nowej apki:** wygraj 5–10 wąskich fraz (🟢 w wyszukiwarce "
                "fraz), gdzie liderzy mają setki, a nie dziesiątki tysięcy ocen. Każda "
                "wygrana fraza daje pobrania → oceny → siłę na trudniejsze frazy.")


def _good_app() -> None:
    st.markdown("Apka „dobra dla App Store” to taka, którą ludzie **pobierają, zostawiają "
                "i oceniają** — bo to trzy sygnały, które Apple widzi.")
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### Produkt")
        st.markdown(
            "- **Jedno zadanie, zrobione świetnie.** Nazwa = fraza = obietnica. "
            "„Invoice for freelancers” ma działać w 30 sekund, nie po 10 ekranach.\n"
            "- **Wartość w pierwszej minucie.** Pierwsza faktura / pierwszy nawyk zanim "
            "poprosisz o konto lub płatność.\n"
            "- **Paywall po pokazaniu wartości** (albo twardy paywall po onboardingu — "
            "konwertuje ~5× lepiej, ale wymaga mocnej obietnicy). Pokaż cenę, okres, "
            "przycisk „Przywróć zakupy” i linki do regulaminu.\n"
            "- **Prośba o ocenę w szczęśliwym momencie** — po wykonanym zadaniu, przez "
            "systemowe okno Apple (max 3× w roku). Nigdy przy starcie ani po błędzie.\n"
            "- **Odpowiadaj na każdą złą recenzję** — część osób podnosi ocenę.\n"
            "- **Stabilność:** crash = 1★. Testuj na najstarszym wspieranym iPhonie.")
    with b:
        st.markdown("##### Zasady Apple, na których najczęściej się odpada")
        st.markdown(
            "- **4.3 Spam / kopie** — „sklonuj i ulepsz” nie znaczy „skopiuj”. Musi być "
            "widoczna różnica (funkcja, model cenowy, grupa docelowa).\n"
            "- **3.1.1 Zakupy w apce** — treści cyfrowe sprzedajesz przez Apple IAP.\n"
            "- **3.1.2 Subskrypcje** — jasna cena, okres, co dostaje użytkownik, "
            "co się dzieje po trialu.\n"
            "- **5.1.1 Prywatność** — etykiety prywatności zgodne z prawdą; jeśli jest "
            "konto, musi być też usuwanie konta w apce.\n"
            "- **4.8 Logowanie** — jeśli dajesz logowanie Google/Facebook, potrzebna "
            "opcja prywatnego logowania (np. Sign in with Apple).\n"
            "- **2.1 Kompletność** — działające linki, brak placeholderów, konto "
            "testowe dla recenzenta.")
        st.success("Wskazówka: przejrzyj 1–2★ recenzje liderów (strona **Kto zapłaci?**) — "
                   "to gotowa lista tego, czego Twoja apka ma NIE robić.")


def _listing_checklist() -> None:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### Tekst (wyszukiwanie)")
        st.checkbox("Nazwa: „Marka: główna fraza” (≤30 znaków)", key="h_t1")
        st.checkbox("Podtytuł: druga fraza z nowymi słowami (≤30)", key="h_t2")
        st.checkbox("Słowa kluczowe: przecinki bez spacji, bez powtórzeń, ≤100", key="h_t3")
        st.checkbox("Bez nazw konkurentów, „app”, nazwy kategorii, liczby mnogiej "
                    "dla słów już użytych", key="h_t4")
        st.checkbox("Nazwy zakupów w apce opisowe (np. „Pro – faktury bez limitu”)",
                    key="h_t5")
        st.checkbox("Druga lokalizacja (np. angielski UK / hiszpański) = dodatkowe "
                    "pole słów kluczowych", key="h_t6")
    with b:
        st.markdown("##### Wygląd (konwersja)")
        st.checkbox("Ikona prosta, czytelna w małym rozmiarze, inna niż liderów", key="h_v1")
        st.checkbox("3 pierwsze screenshoty = 3 największe korzyści, duży napis", key="h_v2")
        st.checkbox("Pierwszy screenshot powtarza frazę z wyszukiwania", key="h_v3")
        st.checkbox("Krótki film podglądu (do 30 s) pokazuje efekt w 5 s", key="h_v4")
        st.checkbox("Opis: pierwsze 2 linijki = obietnica + dla kogo", key="h_v5")
        st.checkbox("Ocena ≥ 4.5 zanim zaczniesz płacić za reklamy", key="h_v6")
    st.caption("Słowa kluczowe zmienisz tylko z nową wersją apki — planuj zmiany razem z "
               "aktualizacjami. Tekst promocyjny zmienisz w dowolnej chwili.")


def _launch_week() -> None:
    st.markdown(
        "Nowa apka nie ma ocen ani historii — **pierwszy tydzień decyduje**, czy App Store "
        "da jej szansę. Cel: skumulować pobrania w 3–5 dni.")
    st.markdown(
        "| Kiedy | Co zrobić |\n|---|---|\n"
        "| −4 tyg. | Zbieraj listę: rozmówcy z walidacji, przedsprzedaż, Reddit/FB/Discord "
        "niszy. Cel: 100+ osób, które czekają. |\n"
        "| −1 tydz. | TestFlight dla 20–50 osób z listy: poprawki + pierwsze opinie. |\n"
        "| Dzień 0 | Premiera: e-mail do listy, posty w społecznościach (z historią, nie "
        "reklamą), prośba o ocenę po pierwszym sukcesie w apce. |\n"
        "| Dzień 0–14 | Apple Ads: $5–20/dzień, **tylko dokładne frazy** z wyszukiwarki fraz. "
        "Cel to dane (które frazy konwertują), nie zysk. |\n"
        "| Dzień 7 | Zgłoszenie do wyróżnienia: App Store Connect → Featuring Nominations "
        "(dla dopracowanej premiery lub dużej aktualizacji). |\n"
        "| Dzień 14 | Pierwsza aktualizacja: poprawki z recenzji + korekta słów kluczowych. |")


def _after_launch() -> None:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### Co tydzień (15 minut)")
        st.markdown(
            "1. **App Store Connect → Analytics:** wyświetlenia → odsłony strony → "
            "pobrania, osobno dla „App Store Search”.\n"
            "2. **Pozycje na 5–10 fraz** (wyszukaj je na iPhonie albo dodaj do "
            "Mikro-nisz w tym panelu).\n"
            "3. **Nowe recenzje** — odpowiedz, dopisz prośby do listy funkcji.\n"
            "4. Fraza bez ruchu po ~4 tyg. → wymień ją przy następnej aktualizacji.")
    with b:
        st.markdown("##### Co miesiąc")
        st.markdown(
            "- **Aktualizacja co 2–4 tygodnie** (poprawki + słowa kluczowe).\n"
            "- **Test strony produktu** (Product Page Optimization): ikona / screenshoty, "
            "do 3 wariantów.\n"
            "- **Własne strony produktu** pod różne frazy w Apple Ads.\n"
            "- **Wydarzenia w apce** (In-App Events) — dodatkowe miejsce w wynikach "
            "wyszukiwania.\n"
            "- **Nowy kraj:** lokalizacja na rynek z mniejszą konkurencją.")
    st.info("Kiedy płacić za reklamę? Gdy przychód z instalacji w 1. roku ≥ koszt "
            "instalacji (porównanie per kategoria jest na stronie **Start**). Do tego "
            "czasu reklama służy do testowania fraz, nie do wzrostu.")


def _mistakes() -> None:
    st.markdown(
        "- **Celowanie w ogólną frazę** („invoice”, „meditation”) — top 10 ma po "
        "dziesiątki tysięcy ocen; nowa apka będzie na 50. miejscu.\n"
        "- **Te same słowa w nazwie, podtytule i słowach kluczowych** — zero zysku.\n"
        "- **Nazwa marki zamiast frazy** — „Tally” nic nie mówi wyszukiwarce; "
        "„Tally: Invoice for Freelancers” mówi.\n"
        "- **Prośba o ocenę przy starcie** — zbierasz 1★ od ludzi, którzy jeszcze nic "
        "nie zrobili.\n"
        "- **Klon bez różnicy** — odrzucenie (4.3) albo brak powodu, by ktoś zmienił apkę.\n"
        "- **Reklama przed konwersją** — płacisz za ruch na stronę, która nie przekonuje.\n"
        "- **Brak aktualizacji** — algorytm i użytkownicy nagradzają żywe apki.")
