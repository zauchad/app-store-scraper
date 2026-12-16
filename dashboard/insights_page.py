"""'Trendy i nisze' - weekly niche shortlist, rising search terms, country gaps,
competitor momentum and revenue by chart rank (roadmap points 1-6).

Everything is read from the DB (filled by the daily CI job: term-trends,
shortlist, country-gaps, scan, pricing). Nothing here calls slow APIs, except
the optional Google Play check for one term.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.wtp_page import _country
from src.scraper.apple_ads import GENRE_LABEL_PL
from src.scraper.categories import CATEGORY_SEEDS

GENRE_NAMES = {c.genre_id: c.name for c in CATEGORY_SEEDS}


def _genre_pl(g: Optional[str]) -> str:
    return GENRE_LABEL_PL.get(g or "", g or "—")


def _usd(v) -> str:
    if v is None or pd.isna(v):
        return "—"
    v = float(v)
    if v >= 1_000_000:
        return f"${v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"${v / 1_000:.0f}k"
    return f"${v:.0f}"


def _installs(n) -> str:
    from src.scraper.google_play import installs_label

    return "—" if n is None or pd.isna(n) else installs_label(int(n))


@st.cache_data(ttl=600, show_spinner=False)
def _shortlist(cc: str):
    from src.pipeline.niche_shortlist import latest_shortlist

    return latest_shortlist(cc, limit=200)


@st.cache_data(ttl=600, show_spinner=False)
def _history(cc: str, weeks: int = 53) -> pd.DataFrame:
    from src.analysis.term_trends import load_history

    return load_history(cc, weeks=weeks)


@st.cache_data(ttl=600, show_spinner=False)
def _rising(cc: str) -> pd.DataFrame:
    from src.analysis.brands import cached
    from src.analysis.term_trends import rising_terms

    r = rising_terms(_history(cc))
    if r.empty:
        return r
    brands = cached(cc, r["term"].tolist())
    r = r.assign(kind=[("marka" if brands[t][0] or brands[t][1] < 3 else "opis")
                       if t in brands else "?" for t in r["term"]])
    return r


@st.cache_data(ttl=600, show_spinner=False)
def _gaps():
    from src.pipeline.country_gaps import latest_gaps

    return latest_gaps()


@st.cache_data(ttl=600, show_spinner=False)
def _momentum(cc: str):
    from src.analysis import momentum

    snaps = momentum.load(cc)
    return momentum.rating_velocity(snaps), momentum.stale_earners(snaps)


@st.cache_data(ttl=600, show_spinner=False)
def _hikes(cc: str) -> pd.DataFrame:
    from src.analysis.pricing import latest_pricing_df

    df = latest_pricing_df(country=cc)
    if df.empty or "price_hike" not in df:
        return pd.DataFrame()
    return df[df["price_hike"] == True]  # noqa: E712


@st.cache_data(ttl=86_400, show_spinner=False)
def _play(term: str, cc: str):
    from src.scraper.google_play import search_term

    return search_term(term, country=cc, n=5)


def page_insights() -> None:
    st.title("Trendy i nisze")
    st.caption(
        "Propozycje nisz bez wymyślania słów startowych, rosnące frazy z oficjalnych "
        "danych Apple, luki w innych krajach, ruchy konkurencji i szacunek przychodów. "
        "Dane zbiera codzienny skan (GitHub) — lista nisz uzupełnia się w ciągu tygodnia."
    )
    cc = _country()
    if _locked():
        _teaser(cc)
        return
    tabs = st.tabs(["📋 Propozycje nisz", "📈 Rosnące frazy", "🌍 Luki w krajach",
                    "⚡ Ruchy konkurencji", "💰 Ile zarabia top"])
    with tabs[0]:
        _tab_shortlist(cc)
    with tabs[1]:
        _tab_rising(cc)
    with tabs[2]:
        _tab_gaps()
    with tabs[3]:
        _tab_momentum(cc)
    with tabs[4]:
        _tab_revenue(cc)


FREE_TEASER_ROWS = 3


def _locked() -> bool:
    """Pro-only page when monetization is on (same rule as Start / Radar)."""
    from dashboard.billing_ui import _pro_access
    from src.billing.credits import monetization_active

    return monetization_active() and not _pro_access()


def _teaser(cc: str) -> None:
    from dashboard.billing_ui import render_radar_pro_upsell

    df, _ = _shortlist(cc)
    st.info("🔒 Propozycje nisz, rosnące frazy, luki w krajach, ruchy konkurencji i "
            "szacunek przychodów — w planie **Pro**.")
    if not df.empty:
        st.markdown("**Przykład — 3 propozycje z tego tygodnia:**")
        st.dataframe(pd.DataFrame({
            "Fraza": df["term"].head(FREE_TEASER_ROWS),
            "Kategoria": df["genre"].head(FREE_TEASER_ROWS).map(_genre_pl)}),
            hide_index=True, width="stretch")
    render_radar_pro_upsell(hidden=max(1, len(df) - FREE_TEASER_ROWS), kind="propozycji")


# --------------------------------------------------------------------------- #
def _tab_shortlist(cc: str) -> None:
    df, week = _shortlist(cc)
    if df.empty:
        st.info("Lista jeszcze nie powstała. Buduje ją codzienny skan "
                "(`python run.py shortlist`); potrzebne są dane Apple Ads "
                "(`python run.py term-trends`).")
        return
    st.markdown(
        f"**{len(df)} propozycji** z tygodnia {pd.Timestamp(week):%d.%m.%Y}. Każda to "
        "fraza z długiego ogona, rozwinięta z najczęściej wyszukiwanych fraz Apple "
        "(bez nazw marek). Wynik łączy szansę w wyszukiwarce, to, czy konkurenci "
        "zarabiają, trend i popyt na Androidzie.")
    genres = sorted(df["genre"].dropna().unique())
    pick = st.multiselect("Kategorie", genres, format_func=_genre_pl, key="sl_genres")
    view = df[df["genre"].isin(pick)] if pick else df
    show = pd.DataFrame({
        "Fraza": view["term"],
        "Wynik": view["score"].round(0),
        "Kategoria": view["genre"].map(_genre_pl),
        "Apple (1–100)": view["apple_popularity"].map(
            lambda v: "< ~50" if v is None or pd.isna(v) else str(int(v))),
        "Trend": view["trend_delta"].map(
            lambda d: "—" if d is None or pd.isna(d) else f"{d:+.0f}"),
        "Zarabiają": view["money"].map(
            lambda m: "?" if m is None or pd.isna(m) else f"{m:.0%}"),
        "Android (top)": view["play_top_installs"].map(_installs),
        "Luka iOS": view["android_gap"].map(lambda g: "✅" if g is True else ""),
        "Od frazy": view["head_term"],
        "Dlaczego": view["why"],
    })
    st.dataframe(show, hide_index=True, width="stretch", height=460, column_config={
        "Wynik": st.column_config.ProgressColumn("Wynik", min_value=0, max_value=60,
                                                 format="%d"),
        "Dlaczego": st.column_config.TextColumn("Dlaczego", width="large"),
        "Trend": st.column_config.TextColumn(
            "Trend", help="Zmiana popularności Apple: ostatnie 4 tyg. vs 8 tyg. wcześniej."),
        "Zarabiają": st.column_config.TextColumn(
            "Zarabiają", help="Udział topowych konkurentów z zakupami w apce lub w "
                              "top-grossing (z codziennego skanu)."),
        "Luka iOS": st.column_config.TextColumn(
            "Luka iOS", help="Na Androidzie lider ma ≥ 1 mln instalacji, a liderzy iOS "
                             "< 5 tys. ocen — iPhone'owa strona niszy jest słabo obsłużona."),
    })
    term = st.selectbox("Szczegóły frazy", view["term"].tolist(), key="sl_term")
    row = view[view["term"] == term].iloc[0]
    det = row["details"] or {}
    a, b = st.columns(2)
    with a:
        st.markdown("**Top apki iOS**")
        st.dataframe(pd.DataFrame(det.get("top_apps") or []), hide_index=True,
                     width="stretch", column_config={
                         "url": st.column_config.LinkColumn("Link", display_text="↗"),
                         "app_id": None})
    with b:
        st.markdown("**Top apki Google Play**")
        play = pd.DataFrame(det.get("play_apps") or [])
        if play.empty:
            st.caption("Brak danych z Google Play dla tej frazy.")
        else:
            play["installs"] = play["installs"].map(_installs)
            st.dataframe(play.drop(columns=["label"], errors="ignore"), hide_index=True,
                         width="stretch", column_config={
                             "url": st.column_config.LinkColumn("Link", display_text="↗")})
    st.caption("Następny krok: wpisz frazę w wyszukiwarkę na stronie Start (listing, "
               "Hacker News) i sprawdź konkurentów na „Kto zapłaci?”.")


def _tab_rising(cc: str) -> None:
    hist = _history(cc)
    if hist.empty:
        st.info("Brak historii popularności dla tego kraju. Uruchom "
                "`python run.py term-trends` (dane Apple Ads; domyślnie US 53 tyg., "
                "GB i DE 13 tyg.).")
        return
    r = _rising(cc)
    st.markdown(
        f"Oficjalna popularność Apple, **{hist['week'].nunique()} tygodni** historii. "
        "Rosnąca fraza = średnia z ostatnich 4 tygodni wyższa niż z 8 tygodni "
        "wcześniej; „nowa” = dopiero weszła do top ~500 swojej kategorii.")
    c1, c2, c3 = st.columns(3)
    only_desc = c1.toggle("Bez nazw marek", value=True, key="rt_desc",
                          help="Ukrywa frazy sprawdzone jako marki/nazwy apek.")
    only_new = c2.toggle("Tylko nowe", value=False, key="rt_new")
    genres = sorted(r["genre"].unique()) if not r.empty else []
    g = c3.selectbox("Kategoria", ["(wszystkie)"] + genres,
                     format_func=lambda x: x if x.startswith("(") else _genre_pl(x),
                     key="rt_genre")
    view = r
    if only_desc and not view.empty:
        view = view[view["kind"] != "marka"]
    if only_new and not view.empty:
        view = view[view["new"]]
    if g != "(wszystkie)" and not view.empty:
        view = view[view["genre"] == g]
    if view.empty:
        st.caption("Brak rosnących fraz dla tych filtrów.")
    else:
        st.dataframe(pd.DataFrame({
            "Fraza": view["term"], "Kategoria": view["genre"].map(_genre_pl),
            "Teraz": view["now"], "Wcześniej": view["before"], "Zmiana": view["delta"],
            "Nowa": view["new"].map(lambda x: "🆕" if x else ""),
            "Sezon": view["season"].fillna("") if "season" in view else "",
            "Typ": view["kind"],
        }).head(300), hide_index=True, width="stretch", height=420, column_config={
            "Zmiana": st.column_config.NumberColumn("Zmiana", format="%+.1f"),
            "Typ": st.column_config.TextColumn(
                "Typ", help="opis = fraza opisuje zadanie (kandydat na niszę); marka = "
                            "nazwa apki; ? = jeszcze niesprawdzona."),
            "Sezon": st.column_config.TextColumn(
                "Sezon", help="Miesiąc szczytu, gdy fraza wyraźnie rośnie co roku w tym "
                              "samym czasie (potrzebny rok danych)."),
        })
    st.markdown("##### Historia frazy")
    default = view["term"].iloc[0] if not view.empty else ""
    term = st.text_input("Fraza", value=default, key="rt_term").strip().lower()
    if term:
        th = hist[hist["term"] == term]
        if th.empty:
            st.caption("Fraza nie występuje w danych Apple (poza top ~500 swojej "
                       "kategorii albo inny zapis).")
        else:
            fig = px.line(th.sort_values("week"), x="week", y="popularity", color="genre",
                          markers=True, labels={"week": "", "popularity": "Popularność",
                                                "genre": "Kategoria"})
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width="stretch")


def _tab_gaps() -> None:
    df, week = _gaps()
    if df.empty:
        st.info("Brak danych. Uruchom `python run.py country-gaps` (domyślnie GB, DE, FR, "
                "ES, IT, NL, PL, SE).")
        return
    st.markdown(
        "Frazy popularne w innym kraju, gdzie topowe apki są słabe albo **nie mają "
        "wersji w lokalnym języku**. Ta sama apka, przetłumaczona, często wchodzi tam "
        "najtaniej. Uwaga: frazy są w lokalnym języku — przetłumacz je przed oceną.")
    ccs = sorted(df["country"].unique())
    pick = st.multiselect("Kraje", ccs, format_func=str.upper, key="cg_cc")
    view = df[df["country"].isin(pick)] if pick else df
    st.dataframe(pd.DataFrame({
        "Kraj": view["country"].str.upper(), "Fraza": view["term"],
        "Kategoria": view["genre"].map(_genre_pl), "Apple (1–100)": view["popularity"],
        "Po lokalnemu": view["localized_share"], "Mediana ocen": view["median_ratings"],
        "Trudność": view["difficulty"], "Luka": view["gap_score"],
        "Top apka": view["top_apps"].map(lambda t: (t or [{}])[0].get("name", "")),
    }), hide_index=True, width="stretch", height=460, column_config={
        "Po lokalnemu": st.column_config.ProgressColumn(
            "Po lokalnemu", min_value=0, max_value=1, format="%.0f%%",
            help="Ile z top 10 apek ma język tego kraju. Mało = luka."),
        "Luka": st.column_config.ProgressColumn("Luka", min_value=0, max_value=60,
                                                format="%.0f"),
    })
    st.caption(f"Tydzień {pd.Timestamp(week):%d.%m.%Y}. Popularność z Apple Ads; "
               "konkurencja z wyszukiwarki App Store w danym kraju.")


def _tab_momentum(cc: str) -> None:
    vel, stale = _momentum(cc)
    hikes = _hikes(cc)
    st.markdown("##### 🚀 Kto rośnie, kto hamuje")
    if vel.empty:
        st.info("Potrzeba ~4 tygodni codziennych skanów (porównanie 14 dni do 14 dni "
                "wcześniej). Dane zbiera codzienny skan w GitHub.")
    else:
        st.caption("Nowe oceny dziennie (≈ nowi użytkownicy): ostatnie 14 dni vs 14 dni "
                   "wcześniej.")
        cols = {"name": "Apka", "developer": "Wydawca", "ratings": "Ocen",
                "per_day_now": "Ocen/dzień teraz", "per_day_before": "Wcześniej",
                "label": "Trend", "url": "url"}
        top = pd.concat([vel.head(15), vel.tail(10)]).drop_duplicates("app_id")
        st.dataframe(top[list(cols)].rename(columns=cols), hide_index=True,
                     width="stretch", column_config={
                         "url": st.column_config.LinkColumn("Link", display_text="↗")})
    st.markdown("##### 🕸️ Zarabiają, ale nie są rozwijane")
    if stale.empty:
        st.caption("Brak apek w top-grossing bez aktualizacji od ponad roku (albo za "
                   "mało danych).")
    else:
        st.caption("Płacący użytkownicy + zaniedbany produkt = klasyczne wejście dla "
                   "nowej apki.")
        st.dataframe(stale.rename(columns={
            "name": "Apka", "developer": "Wydawca", "rank": "Miejsce (grossing)",
            "days_since_update": "Dni od aktualizacji", "rating": "Ocena",
            "ratings": "Ocen"}).assign(Kategoria=stale["genre_id"].map(GENRE_NAMES))
            .drop(columns=["genre_id"]), hide_index=True, width="stretch",
            column_config={"url": st.column_config.LinkColumn("Link", display_text="↗")})
    st.markdown("##### 💸 Podwyżki cen")
    if hikes.empty:
        st.caption("Brak wykrytych podwyżek (cennik sprawdzany co tydzień na stronach "
                   "App Store).")
    else:
        st.caption("Podwyżka + złe recenzje o cenie = użytkownicy szukają tańszej "
                   "alternatywy.")
        keep = [c for c in ("name", "prev_max_price", "max_price", "plan_style")
                if c in hikes.columns]
        st.dataframe(hikes[keep].rename(columns={
            "name": "Apka", "prev_max_price": "Było (max)", "max_price": "Jest (max)",
            "plan_style": "Model"}), hide_index=True, width="stretch")


def _tab_revenue(cc: str) -> None:
    from src.analysis.revenue import category_revenue, monthly_revenue

    st.markdown(
        "Szacunek miesięcznego przychodu z **miejsca w top-grossing** kategorii. Model: "
        "krzywa potęgowa (Garg i Telang 2013) skalibrowana na ostatnich publicznych "
        "danych dla USA (2015) i przeskalowana do dzisiejszych wydatków. To **rząd "
        "wielkości** (pasmo ÷2…×2), nie liczba do biznesplanu. Dla top 5 (giganci) "
        "zwykle zaniżony.")
    names = {c.genre_id: c.name for c in CATEGORY_SEEDS if c.enabled}
    gid = st.selectbox("Kategoria", list(names), format_func=names.get, key="rev_g",
                       index=list(names).index(6007) if 6007 in names else 0)
    a, b, c = st.columns(3)
    for col, r in zip((a, b, c), (10, 50, 100)):
        band = monthly_revenue(r, gid, cc)
        col.metric(f"Miejsce #{r}", _usd(band.mid) + "/mies.",
                   help=band.label)
    df = category_revenue(gid, cc)
    if df.empty:
        st.caption("Brak listy top-grossing dla tej kategorii w bazie (uruchom skan).")
        return
    st.dataframe(pd.DataFrame({
        "Miejsce": df["rank"], "Apka": df["name"], "Wydawca": df["developer"],
        "Przychód (szac.)": df["band"], "url": df["url"]}), hide_index=True,
        width="stretch", height=420, column_config={
            "url": st.column_config.LinkColumn("Link", display_text="↗")})
    st.caption("Źródło kalibracji: marco.org/2015/01/19/the-shape-of-the-app-store "
               "(#871 w USA ≈ $700/dzień w 2015).")
