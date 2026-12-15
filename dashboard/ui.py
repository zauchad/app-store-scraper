"""Reusable UI building blocks for the Streamlit dashboard.

Kept separate from app.py so the page files stay readable and the "explain how a
number is computed" content lives in one auditable place. Everything here is
presentation only - no DB or scoring logic. Rendering leans on native Streamlit
components (containers, popovers, badges) for maximum readability and robustness.
"""
from __future__ import annotations

from typing import List, Optional

import streamlit as st

# --------------------------------------------------------------------------- #
#  Methodology - the "on what data is this computed?" content.
#  Each entry: key -> (human title, markdown explaining SOURCE + FORMULA).
# --------------------------------------------------------------------------- #
METHODOLOGY = {
    "opportunity_score": (
        "Opportunity Score (0–100)",
        "**Co to jest:** jedna liczba mówiąca, jak atrakcyjna i *zdobywalna* jest "
        "nisza.\n\n"
        "**Wzór:** `Opportunity = atrakcyjność × contestability × 100`, gdzie "
        "atrakcyjność to ważona suma: popytu, luki jakościowej, niskiego nasycenia "
        "i momentum.\n\n"
        "**Dane źródłowe:** publiczne top-charty App Store (RSS) + iTunes Lookup "
        "(dokładne oceny i liczby ocen) — zebrane podczas skanów.",
    ),
    "success_probability": (
        "Szansa sukcesu (%)",
        "**Co to jest:** szacunek, czy przy Twoim budżecie realnie zdobędziesz "
        "przyczółek w niszy.\n\n"
        "**Wzór:** łączy atrakcyjność niszy, lukę jakościową, realny zasięg płatny "
        "(budżet ÷ CPI) oraz contestability (mnożnik gigantów).\n\n"
        "**Dane źródłowe:** metryki niszy + benchmark CPI kategorii + Twój budżet "
        "marketingowy z konfiguracji.",
    ),
    "demand": (
        "Popyt",
        "**Co to jest:** jak duże jest realne zainteresowanie w niszy.\n\n"
        "**Wzór:** znormalizowana (logarytmicznie) **mediana liczby ocen** apek w "
        "niszy — mediana jest odporna na 1–2 gigantów zawyżających średnią.\n\n"
        "**Dane źródłowe:** `userRatingCount` z iTunes Lookup dla apek w top-charcie "
        "/ wynikach wyszukiwania.",
    ),
    "quality_gap": (
        "Luka jakości",
        "**Co to jest:** jak słaba jest konkurencja (wyżej = gorsze apki = większa "
        "szansa dla lepszego produktu).\n\n"
        "**Wzór:** odległość średniej oceny konkurentów od progu **4.6★** "
        "(im niżej oceniona konkurencja, tym większa luka).\n\n"
        "**Dane źródłowe:** `averageUserRating` z iTunes Lookup.",
    ),
    "low_saturation": (
        "Niskie nasycenie",
        "**Co to jest:** jak mało jest silnych, ugruntowanych graczy.\n\n"
        "**Wzór:** `1 − (liczba twierdz ÷ próg nasycenia)`. Twierdza = apka z "
        "dużą liczbą ocen i wysoką oceną.\n\n"
        "**Dane źródłowe:** oceny + liczby ocen z iTunes Lookup.",
    ),
    "momentum": (
        "Momentum",
        "**Co to jest:** czy nisza rośnie w czasie.\n\n"
        "**Wzór:** miks tempa przyrostu recenzji i awansów w rankingu między "
        "kolejnymi skanami. Pojawia się po **≥2 skanach**.\n\n"
        "**Dane źródłowe:** porównanie snapshotów (`app_snapshots`) dzień do dnia.",
    ),
    "contestability": (
        "Contestability (0–1)",
        "**Co to jest:** mnożnik mówiący, czy *lean founder* w ogóle ma szansę "
        "wejść.\n\n"
        "**Wzór:** startuje od 1.0 i drastycznie spada za każdego giganta (>3 mln "
        "ocen) i za wysokie nasycenie twierdzami. To dlatego Social Networking "
        "ląduje nisko mimo ogromnego popytu.\n\n"
        "**Dane źródłowe:** liczby ocen konkurentów z iTunes Lookup.",
    ),
    "mega_incumbents": (
        "Giganci (>3 mln ocen)",
        "**Co to jest:** liczba apek z ponad 3 mln ocen — praktycznie nie do "
        "pobicia przy budżecie lean.\n\n"
        "**Dane źródłowe:** `userRatingCount` z iTunes Lookup. 2+ gigantów = "
        "automatyczny werdykt SKIP.",
    ),
    "strong_incumbents": (
        "Twierdze (silni gracze)",
        "**Co to jest:** apki jednocześnie z dużą liczbą ocen i wysoką oceną — "
        "dobrze okopani konkurenci.\n\n"
        "**Dane źródłowe:** oceny + liczby ocen z iTunes Lookup.",
    ),
    "stale_incumbents": (
        "Porzucone forty",
        "**Co to jest:** silne apki bez aktualizacji **>12 miesięcy** — dojrzałe do "
        "podbicia aktywnie rozwijanym produktem.\n\n"
        "**Dane źródłowe:** `currentVersionReleaseDate` z iTunes Lookup.",
    ),
    "installs": (
        "Instalacje (heurystyka)",
        "**Co to jest:** rząd wielkości pobrań — **nie** dokładny pomiar.\n\n"
        "**Wzór:** `instalacje ≈ liczba ocen ÷ współczynnik ocen (1–3%)`, stąd "
        "widełki. Do rankingu/filtrowania nisz, nie do wyceny.\n\n"
        "**Dane źródłowe:** publiczna liczba ocen (iTunes Lookup). Dokładne pobrania "
        "mają tylko płatne panele (Sensor Tower, data.ai).",
    ),
    "cpi": (
        "CPI (koszt instalacji)",
        "**Co to jest:** szacowany koszt pozyskania jednego użytkownika płatnie.\n\n"
        "**Dane źródłowe:** benchmark per kategoria (edytowalny w seedzie), "
        "przeliczony na PLN.",
    ),
    "est_installs_month": (
        "Instalacje/mies. przy budżecie",
        "**Wzór:** `budżet marketingowy ÷ CPI`. Ile płatnych instalacji miesięcznie "
        "kupisz za swój budżet.\n\n"
        "**Dane źródłowe:** Twój budżet z konfiguracji + benchmark CPI kategorii.",
    ),
    "search_interest": (
        "Popyt wyszukiwań (0–1)",
        "**Co to jest:** czy ludzie *faktycznie szukają* tej frazy.\n\n"
        "**Dane źródłowe:** podpowiedzi autouzupełniania App Store (MZSearchHints) — "
        "darmowy proxy popularności wyszukiwań.",
    ),
    "difficulty": (
        "Trudność ASO (0–1)",
        "**Co to jest:** jak trudno wyprzedzić apki już rankujące na tę frazę.\n\n"
        "**Wzór:** rośnie z medianą liczby ocen i liczbą twierdz/gigantów na "
        "zapytaniu.\n\n"
        "**Dane źródłowe:** wyniki iTunes Search API dla frazy.",
    ),
    "growth": (
        "Wzrost N-tygodniowy",
        "**Co to jest:** mediana przyrostu zaangażowania (liczby ocen) na apkę w "
        "oknie N tygodni.\n\n"
        "**Dane źródłowe:** porównanie snapshotów (`app_snapshots`). Wymaga historii "
        "obejmującej wybrane okno.",
    ),
    "candidates": (
        "Kandydaci do „sklonuj i ulepsz\"",
        "**Co to jest:** do 5 apek, które najlepiej nadają się jako wzorzec do "
        "zbudowania lepszej wersji.\n\n"
        "**Wzór (beatability):** `0.45×popyt + 0.40×luka_jakości + 0.15×porzucenie`. "
        "Nagradzamy apki z **udowodnionym popytem** (dużo ocen) ale z **słabością** "
        "(przeciętna ocena lub brak aktualizacji). Apka kochana (4.9★) dostaje niski "
        "wynik — nie jest realnym celem.\n\n"
        "**Dane źródłowe:** oceny, liczby ocen i data ostatniej aktualizacji z iTunes "
        "Lookup / Search.",
    ),
    "pain_mining": (
        "Analiza recenzji (pełny korpus, bez AI)",
        "**Co to jest:** systematyczna wersja rady „przeczytaj minimum 100 recenzji "
        "każdego konkurenta\" — czytamy **wszystkie** zebrane recenzje (dziesiątki "
        "tysięcy), nie próbkę.\n\n"
        "**Wzór:** recenzje ≤3★ są dopasowywane do leksykonu tematów bólu "
        "(crashe, reklamy, subskrypcje, synchronizacja…); do tego najczęstsze "
        "frazy (bigramy) i apki z największym odsetkiem złych ocen.\n\n"
        "**Dane źródłowe:** pełna tabela `reviews` zebrana ze skanów (RSS Apple).",
    ),
    "wtp_score": (
        "WTP Score — pieniądze na stole (0–100)",
        "**Co to jest:** jak dużo *płacących* użytkowników tej apki jest "
        "niezadowolonych z umowy i czeka na lepszą ofertę.\n\n"
        "**Wzór:** `WTP = 100 × (0.35×dowód_płacenia + 0.40×ból_pieniężny + "
        "0.25×niespełniony_popyt) × (0.55 + 0.45×skala)`.\n\n"
        "- **Dowód płacenia (0–1):** top-grossing → 0.70, płatna z góry → 0.60, "
        "+ do 0.15 za recenzje „worth it”, + do 0.15 za recenzje podające kwoty.\n"
        "- **Ból pieniężny:** odsetek recenzji z bólem cenowym, paywallem, "
        "zmęczeniem subskrypcją lub nieuczciwymi rozliczeniami — **dolna granica "
        "przedziału Wilsona (90%)**, nasycenie przy 30%. Mała próbka nie wygra "
        "rankingu przypadkiem.\n"
        "- **Niespełniony popyt:** to samo dla gotowości zapłaty, próśb o funkcje "
        "i odchodzenia (nasycenie 20%).\n"
        "- **Skala:** liczba ocen 1k→1M (log) — tylko tłumi bardzo małe apki.\n\n"
        "Apki z <20 recenzjami są dodatkowo proporcjonalnie obniżane.\n\n"
        "**Dane źródłowe:** tabela `reviews` + najnowszy snapshot apki (grossing, "
        "liczba ocen) + cena z iTunes Lookup.",
    ),
    "wtp_signals": (
        "Sygnały płacenia w recenzjach",
        "Każda recenzja jest dopasowywana do 8 sygnałów (słowniki fraz, z obsługą "
        "negacji: „would **not** pay”, „**not** worth it” odwracają znaczenie, a "
        "retoryczne „who would pay…?” trafia do bólu cenowego):\n\n"
        "- **Gotowość zapłaty** — „would pay / willing to pay / take my money”\n"
        "- **Potwierdzona wartość** — „worth every penny / glad I upgraded” (tylko ≥3★)\n"
        "- **Ból cenowy** — „too expensive / price hike / rip-off”\n"
        "- **Paywall** — „behind a paywall / used to be free”\n"
        "- **Zmęczenie subskrypcją** — „another subscription / one-time purchase / lifetime”\n"
        "- **Nieuczciwe rozliczenia** — „charged after cancelling / can't cancel / no refund”\n"
        "- **Prośby o funkcje** — „please add / I wish it had” (bez „please fix” — "
        "to błędy, nie funkcje)\n"
        "- **Odchodzenie** — „switched to / alternative / deleted the app” (bez "
        "„usunąłem i zainstalowałem ponownie”)\n\n"
        "**Dane źródłowe:** pełny korpus recenzji, bez AI — deterministyczne i "
        "każdy wynik ma cytat w eksploratorze dowodów.",
    ),
    "wtp_prices": (
        "Kotwice cenowe",
        "**Co to jest:** kwoty, które użytkownicy sami podają w recenzjach.\n\n"
        "**Wzór:** wyciągamy kwoty ($9.99, 40$, 59.99 yearly) z okresem "
        "(dzień/tydzień/miesiąc/rok) i normalizujemy do **USD/mies.** "
        "(tydzień ×4.33, rok ÷12). Liczymy tylko kwoty ze zdań o płaceniu za "
        "apkę (nie „wygrałem $300”). Kontekst zdania decyduje o koszyku: "
        "akceptacja/deklaracja, neutralnie, skarga.\n\n"
        "- **Cena akceptowana** = mediana kwot neutralnych i akceptowanych.\n"
        "- **Cena w skargach** = mediana kwot ze skarg (25. percentyl w podpowiedzi).\n"
        "- **Punkt wejścia** = niższa z: ceny akceptowanej i 70% ceny w skargach.\n\n"
        "To kierunek cenowy, nie badanie cenowe — zweryfikuj testem (np. ASA / "
        "landing z ceną).",
    ),
    "wtp_plays": (
        "Gry (jak odebrać płacących użytkowników)",
        "Reguły zamieniają mieszankę sygnałów apki na nazwaną strategię:\n\n"
        "- **Uczciwa cena** — ból cenowy + zmęczenie subskrypcją ≥6% → jednorazowy "
        "zakup / tańszy plan roczny\n"
        "- **Uczciwe rozliczenia** — skargi na obciążenia ≥4% → przejrzysty trial, "
        "łatwe anulowanie\n"
        "- **Hojny darmowy plan** — paywall ≥4% → oddaj za darmo to, co zamknęli\n"
        "- **Brakująca funkcja** — prośby + 2×gotowość zapłaty ≥6% → zbuduj to, "
        "o co proszą\n"
        "- **Przejmij uciekających** — odchodzenie ≥5% → import + kampania na "
        "nazwę konkurenta\n"
        "- **Udowodniona wartość** — „worth it” ≥4% przy niskim bólu → nie "
        "konkuruj ceną, wejdź węższym segmentem\n"
        "- **Świeży gniew** 🔥 — ból w ostatnich 90 dniach ≥2× wyższy niż wcześniej\n\n"
        "**Siła gry** = udział sygnału (nasycony) × dowód płacenia.",
    ),
    "wtp_wishlist": (
        "Lista życzeń",
        "**Wzór:** z próśb („please add…”, „I wish it had…”, „would pay for…”) "
        "wycinamy przedmiot prośby, liczymy frazy 2-wyrazowe i słowa. Zostają "
        "tylko te, które są **≥4× częstsze w prośbach niż we wszystkich "
        "recenzjach** (lift) — ogólniki („before”, „little”) odpadają. Pojedyncze "
        "słowa muszą wystąpić u ≥2 apek. Liczymy różne recenzje, nie powtórzenia.",
    ),
    "wtp_competitors": (
        "Wymieniani konkurenci",
        "**Wzór:** (1) nazwy po frazach typu „switched to X / better than X / "
        "apps like X”, (2) słownik marek z nazw ~wszystkich śledzonych apek — "
        "liczone tylko, gdy recenzenci piszą je wielką literą w ≥60% przypadków "
        "(odsiewa zwykłe słowa jak „scan”). Tylko recenzje z sygnałem płacenia "
        "lub odchodzenia; własna marka recenzowanej apki jest pomijana.",
    ),
    "dev_concentration": (
        "Koncentracja wydawców",
        "**Co to jest:** czy niszę kontroluje 10 niezależnych firm, czy 1 firma "
        "z 10 aplikacjami (portfolio play — dużo trudniejszy przeciwnik).\n\n"
        "**Wzór:** udział największego wydawcy w łącznej liczbie ocen top-apek. "
        "Blisko 1.0 = rynek jednej firmy.\n\n"
        "**Dane źródłowe:** `artistName`/`artistId` z iTunes Lookup.",
    ),
    "localization_gap": (
        "Luka lokalizacyjna",
        "**Co to jest:** odsetek dużych konkurentów wydających apkę **tylko po "
        "angielsku**. Wysoki = popyt istnieje, ale nikt nie obsługuje innych "
        "języków — gotowa nisza „ta sama apka, ale po polsku/niemiecku/…\".\n\n"
        "**Dane źródłowe:** `languageCodesISO2A` z iTunes Lookup.",
    ),
    "declining": (
        "Psujące się apki (wersja bieżąca vs lifetime)",
        "**Co to jest:** apki, których **bieżąca wersja** jest oceniana wyraźnie "
        "gorzej niż średnia całego życia apki — użytkownicy właśnie się "
        "odwracają. Najświeższy darmowy sygnał otwierającej się luki.\n\n"
        "**Wzór:** `ocena lifetime − ocena bieżącej wersji ≥ 0.3★` przy ≥5 tys. "
        "ocen.\n\n"
        "**Dane źródłowe:** `averageUserRatingForCurrentVersion` z iTunes Lookup.",
    ),
    "release_notes": (
        "Co konkurencja właśnie wydała",
        "**Co to jest:** najnowsze release notes konkurentów — tempo rozwoju "
        "i kierunek funkcji (czy dodają AI? czy tylko „bug fixes\"?).\n\n"
        "**Dane źródłowe:** `releaseNotes` z iTunes Lookup.",
    ),
    "monetization": (
        "Monetyzacja (free→grossing)",
        "**Co to jest:** jedyny darmowy dowód, że w niszy się PŁACI: odsetek "
        "top-free apek, które są jednocześnie w top-**grossing** (ranking "
        "przychodów).\n\n"
        "**Wzór:** `|free ∩ grossing| ÷ |free|` na dziennym skanie obu chartów.\n\n"
        "**Dane źródłowe:** charty RSS `topfreeapplications` + "
        "`topgrossingapplications`. Wysoki odsetek = freemium/subskrypcje "
        "działają; niski = uwaga bez portfeli.",
    ),
    "newcomer_share": (
        "Świeżość rynku (nowi gracze)",
        "**Co to jest:** czy rynek wciąż wpuszcza nowych — odsetek top-apek "
        "wydanych w ciągu ostatnich **2 lat**.\n\n"
        "**Dane źródłowe:** `releaseDate` z iTunes Lookup. Nisko (top ma 10-letnie "
        "apki) = rynek zabetonowany; wysoko = udowodnione okno wejścia.",
    ),
    "young_winners": (
        "Młodzi zwycięzcy",
        "**Co to jest:** apki wydane <24 mies. temu, które już są w top-chartach "
        "— żywy dowód, że w tej niszy da się dziś wejść, oraz katalog "
        "działających strategii pozycjonowania.\n\n"
        "**Dane źródłowe:** `releaseDate` + pozycje z top-chartów.",
    ),
    "geo_scan": (
        "Geo-radar (arbitraż rynków)",
        "**Co to jest:** porównanie konkurencji dla tej samej frazy w kilku "
        "krajach (US, GB, DE, FR, PL). Nisza oblężona w US bywa otwarta w DE/PL "
        "— ta sama apka, zlokalizowana, wchodzi taniej.\n\n"
        "**Dane źródłowe:** iTunes Search API per storefront + trudność ASO "
        "liczona tym samym wzorem co lokalnie.",
    ),
    "autocomplete_discovery": (
        "Rozszerzanie fraz przez autocomplete",
        "**Co to jest:** crawl podpowiedzi App Store (fraza + a–z) → long-tail "
        "frazy, które użytkownicy **faktycznie wpisują** (w odróżnieniu od "
        "propozycji AI, które trzeba dopiero zweryfikować).\n\n"
        "**Dane źródłowe:** endpoint MZSearchHints (autocomplete Apple).",
    ),
    "reddit_demand": (
        "Popyt na Reddicie (upstream)",
        "**Co to jest:** posty w stylu „is there an app for…\", „looking for "
        "an app…\" — ludzie proszą o aplikację, zanim nisza będzie widoczna "
        "w danych App Store. Dużo świeżych postów = potwierdzony, rosnący "
        "problem.\n\n"
        "**Dane źródłowe:** oficjalne API Reddita (darmowa aplikacja typu "
        "script, 100 zapytań/min). Sygnał pomocniczy — nie wpływa na scoring.",
    ),
    "asa_popularity": (
        "Apple Ads search popularity",
        "**Co to jest:** oficjalny wskaźnik popularności wyszukiwań Apple "
        "(5–100) — najdokładniejszy dostępny sygnał wolumenu w App Store.\n\n"
        "**Koszt:** darmowe konto Apple Ads (bez wydawania na reklamy). Po "
        "ustawieniu `VOLUME_PROVIDER=asa` zastępuje proxy autocomplete; przy "
        "braku danych (Apple zwraca score tylko dla fraz ≥35) automatyczny "
        "fallback do proxy.\n\n"
        "**Uwaga:** od października 2025 Apple ukrywa score dla nisz o małym "
        "wolumenie — brak wartości nie znaczy „zero popytu\".",
    ),
    "niche_checklist": (
        "Checklist weryfikacji niszy (5 pytań)",
        "**Co to jest:** 5 pytań-testów przed wejściem w niszę: 1) czy problem "
        "jest dotkliwy, 2) czy możesz być znacząco lepszy, 3) czy nisza "
        "monetyzuje, 4) czy rośnie, 5) czy masz unikalną przewagę.\n\n"
        "Pytania 1–4 wypełniamy automatycznie danymi (pain-mining, luka "
        "jakościowa, ceny/subskrypcje, wzrost). Pytanie 5 możesz ocenić tylko Ty.",
    ),
    "verdict": (
        "Werdykt (STRONG / WATCH / SKIP)",
        "**Reguły:**\n"
        "- **SKIP** — 2+ gigantów lub contestability <0.25 (rynek gigantów), albo "
        "słaby sygnał / za drogo.\n"
        "- **STRONG** — Opportunity ≥55 i szansa ≥45%.\n"
        "- **WATCH** — Opportunity ≥35 (obiecujące, obserwuj momentum).\n\n"
        "Guardrail gigantów ma priorytet nad wysokim score.",
    ),
}


def how_button(keys: List[str], *, key: str, label: str = "Na jakich danych?") -> None:
    """Inline popover that explains the sources & formulas for the given metrics."""
    with st.popover(f":material/info: {label}", use_container_width=False):
        st.caption(
            "Pełna transparentność — źródła i wzory każdego wskaźnika w tej sekcji."
        )
        for k in keys:
            entry = METHODOLOGY.get(k)
            if not entry:
                continue
            title, body = entry
            st.markdown(f"**{title}**")
            st.markdown(body)
            st.divider()
        st.caption(
            "Wszystkie dane pochodzą z darmowych, publicznych endpointów Apple. "
            "Płatne panele (Sensor Tower / data.ai) dają dokładniejsze pobrania, "
            "ale nie są potrzebne do rankingu okazji."
        )


# --------------------------------------------------------------------------- #
#  Clone-and-improve candidate cards (native containers, no raw HTML)
# --------------------------------------------------------------------------- #
def render_candidates(candidates: List, missing_features: Optional[list] = None) -> None:
    """Render up to 5 clone-and-improve candidate apps as native cards."""
    if not candidates:
        st.info(
            "Brak wyraźnych kandydatów (za mało apek z udowodnionym popytem "
            "w tej niszy). Spróbuj szerszej kategorii lub innej frazy."
        )
        return

    for i, c in enumerate(candidates, start=1):
        with st.container(border=True):
            head, score = st.columns([0.72, 0.28], vertical_alignment="center")
            with head:
                st.markdown(f"**#{i} · {c.name or '—'}**")
                rating_txt = f"{c.rating:.2f}★" if c.rating is not None else "b/d"
                ratings_txt = f"{c.ratings:,}".replace(",", " ")
                meta = f"{c.developer or '—'} · {rating_txt} · {ratings_txt} ocen"
                st.caption(meta)
            with score:
                st.markdown(
                    f":violet-background[**beatability {c.beatability:.0f}/100**]"
                )
                if c.url:
                    st.markdown(f"[App Store ↗]({c.url})")

            for r in c.reasons:
                st.markdown(f"- {r}")
            st.success(f"🎯 **Jak wygrać:** {c.angle}")

    if missing_features:
        feats = ", ".join(
            f.get("label", "") for f in missing_features[:5] if f.get("label")
        )
        if feats:
            st.caption(
                "💡 Dodatkowo, brakujące funkcje w tej niszy (z analizy recenzji): "
                f"**{feats}** — to gotowa lista przewag konkurencyjnych."
            )


# --------------------------------------------------------------------------- #
#  Glossary
# --------------------------------------------------------------------------- #
GLOSSARY = [
    ("Opportunity Score", "Łączna atrakcyjność niszy × szansa wejścia (0–100)."),
    ("Contestability", "Czy lean founder ma szansę (0–1). Giganci ją zabijają."),
    ("Twierdza", "Silny konkurent: dużo ocen + wysoka ocena."),
    ("Gigant", "Apka z >3 mln ocen — praktycznie nie do pobicia."),
    ("Luka jakości", "Jak słaba jest konkurencja pod progiem 4.6★."),
    ("Porzucony fort", "Silna apka bez aktualizacji >12 mies. = okazja."),
    ("CPI", "Koszt jednej instalacji z reklam (per kategoria)."),
    ("Beatability", "Jak dobrze apka nadaje się jako wzorzec do ulepszenia."),
    ("Instalacje (heur.)", "Rząd wielkości pobrań z liczby ocen — nie pomiar."),
    ("Pain-mining", "Automatyczna analiza WSZYSTKICH negatywnych recenzji (bez AI)."),
    ("Koncentracja wydawców", "Czy niszę trzyma 1 firma (trudno) czy wiele (łatwiej)."),
    ("Luka lokalizacyjna", "Duzi konkurenci tylko po angielsku = nisza językowa."),
    ("Psująca się apka", "Bieżąca wersja oceniana dużo gorzej niż średnia lifetime."),
    ("WTP Score", "Ilu PŁACĄCYCH użytkowników jest niezadowolonych z umowy (0–100)."),
    ("Ból pieniężny", "Recenzje o cenie, paywallu, subskrypcji lub rozliczeniach."),
    ("Gra", "Nazwana strategia odebrania płacących użytkowników konkretnej apce."),
]


def render_glossary() -> None:
    for term, desc in GLOSSARY:
        st.markdown(f"**{term}** — {desc}")
