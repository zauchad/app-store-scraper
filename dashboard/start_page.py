"""Dashboard page: "Start" - the simple mode.

One question - "can I make money in this niche?" - answered on one screen:

  1. pick a niche (pre-sorted best first)
  2. verdict + five green/yellow/red checks in plain language
  3. how much a typical vs good app earns, and what price to set
  4. who to take customers from (concrete apps + the play)
  5. the next validation step, with cost and the "go" threshold

Everything else lives under "Zaawansowane" in the top menu.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd
import streamlit as st

from dashboard.wtp_page import _country, _load_store, _md_safe, _usd
from src.analysis.benchmarks import ALL as BENCH_ALL
from src.analysis.benchmarks import unit_economics
from src.analysis.keyword_finder import FinderResult, find_terms
from src.analysis.pricing import category_pricing, latest_pricing_df
from src.analysis.scorecard import (
    GREEN,
    GREY,
    LADDER,
    RED,
    YELLOW,
    Scorecard,
    build_scorecard,
)
from src.billing.credits import monetization_active
from dashboard.billing_ui import _pro_access
from src.reporting import has_any_data, latest_scores_df

_DOT = {GREEN: "🟢", YELLOW: "🟡", RED: "🔴", GREY: "⚪"}
_VERDICT_STYLE = {"TESTUJ": ("green", "✅"), "OSTROŻNIE": ("orange", "⚠️"),
                  "ODPUŚĆ": ("red", "⛔")}
_INSTALL_STEPS = [100, 250, 500, 1_000, 2_500, 5_000, 10_000, 25_000]


@st.cache_data(ttl=600, show_spinner=False)
def _pricing(country: str) -> pd.DataFrame:
    return latest_pricing_df(country=country)


@st.cache_data(ttl=600, show_spinner=False)
def _scores(country: str) -> pd.DataFrame:
    return latest_scores_df(country)


def _build_all(country: str) -> Tuple[List[Tuple[int, Scorecard]], Dict]:
    scores = _scores(country)
    wtp = _load_store(country)
    pricing = _pricing(country)
    wcat = {c.genre_id: c for c in wtp.categories}
    cards: List[Tuple[int, Scorecard]] = []
    for _, r in scores.iterrows():
        gid = int(r["genre_id"])
        w = wcat.get(gid)
        pdf = pricing[pricing["genre_id"] == gid] if not pricing.empty else pricing
        card = build_scorecard(
            category=r["category"],
            demand=r.get("demand"),
            median_ratings=r.get("median_rating_count"),
            grossing_share=w.grossing_share if w else r.get("monetization_score"),
            contestability=r.get("contestability"),
            mega=int(r.get("mega_incumbents") or 0),
            strong=int(r.get("strong_incumbents") or 0),
            money_pain_share=w.money_pain_share if w else None,
            unmet_share=w.unmet_share if w else None,
            pricing=category_pricing(pdf),
            econ=unit_economics(gid),
            accepted_monthly=w.median_monthly_paid if w else None,
        )
        cards.append((gid, card))
    order = {"TESTUJ": 0, "OSTROŻNIE": 1, "ODPUŚĆ": 2}
    cards.sort(key=lambda gc: (order[gc[1].verdict], -gc[1].score))
    meta = {"wtp": wtp, "pricing": pricing, "scores": scores}
    return cards, meta


def page_start() -> None:
    st.title("Czy na tej niszy da się zarobić?")
    st.caption("Pięć prostych pytań, jedna odpowiedź i konkretny następny krok. "
               "Szczegóły i surowe dane są w menu **Zaawansowane**.")
    if not has_any_data():
        st.info("Brak danych. Uruchom najpierw:")
        st.code("python run.py scan\npython run.py pricing", language="bash")
        return

    cc = _country()
    with st.spinner("Składam ocenę nisz…"):
        cards, meta = _build_all(cc)
    if not cards:
        st.info("Brak ocenionych kategorii — uruchom `python run.py scan`.")
        return

    by_gid = dict(cards)
    labels = {gid: f"{_DOT_VERDICT(c.verdict)} {c.category} · {c.score}/10"
              for gid, c in cards}
    gid = st.selectbox("Nisza (posortowane od najlepszej)", [g for g, _ in cards],
                       format_func=lambda g: labels[g], key="start_niche")
    card = by_gid[gid]

    _render_verdict(card)
    _render_checks(card)
    st.divider()
    left, right = st.columns(2, gap="large")
    with left:
        _render_earnings(gid)
    with right:
        _render_price(card, meta["pricing"], gid)
    st.divider()
    if monetization_active() and not _pro_access():
        st.info("🔒 Konkretne apki do przejęcia i cennik konkurencji — w planie **Pro**.")
    else:
        _render_targets(meta["wtp"], gid)
        st.divider()
    _render_keyword_finder(cc, gid)
    st.divider()
    _render_ladder(card)
    _render_footer(meta)


def _DOT_VERDICT(v: str) -> str:  # noqa: N802 - tiny label helper
    return {"TESTUJ": "🟢", "OSTROŻNIE": "🟡", "ODPUŚĆ": "🔴"}.get(v, "⚪")


def _render_verdict(card: Scorecard) -> None:
    color, icon = _VERDICT_STYLE[card.verdict]
    with st.container(border=True):
        a, b = st.columns([3, 1], vertical_alignment="center")
        with a:
            st.markdown(f"### {icon} :{color}-background[{card.verdict}] {card.category}")
            st.markdown(card.verdict_text)
        with b:
            st.metric("Ocena", f"{card.score}/10")
            st.progress(card.score / 10)


def _render_checks(card: Scorecard) -> None:
    cols = st.columns(len(card.checks))
    for col, c in zip(cols, card.checks):
        with col:
            with st.container(border=True):
                st.caption(c.question)
                st.markdown(f"{_DOT[c.status]} **{c.headline}**")
                st.caption(c.detail)


def _render_earnings(gid: int) -> None:
    econ = unit_economics(gid)
    st.markdown("#### Ile można zarobić?")
    inst = st.select_slider(
        "Instalacje miesięcznie (z wyszukiwania w App Store, bez reklam)",
        options=_INSTALL_STEPS, value=1_000, key="start_installs")
    typical = econ.mrr_at(inst)
    good = econ.mrr_at(inst, multiplier=2.0)
    m1, m2 = st.columns(2)
    m1.metric("Typowa apka", f"${typical:,.0f}/mies.".replace(",", " "),
              help="Mediana: przychód z instalacji w 1. roku × instalacje/mies. "
                   f"(${econ.rpi_y1:.2f} na instalację w tej kategorii).")
    m2.metric("Dobra apka (górne 25%)", f"${good:,.0f}/mies.".replace(",", " "),
              help="Ok. 2× lepsza konwersja niż mediana — typowe dla twardego "
                   "paywalla i wyższej ceny.")
    st.caption(
        f"Po roku stałego napływu instalacji. Dla porównania: tylko "
        f"**{econ.share_1k_mrr * 100:.0f}%** nowych apek dochodzi do $1 000/mies. "
        f"w ciągu 2 lat, a typowa apka po roku zarabia ~${BENCH_ALL['median_y1_monthly_rev']:.0f}"
        "/mies. Płatna instalacja kosztuje tu "
        f"~${econ.cpi:.2f} — reklama **{econ.verdict}**.")


def _render_price(card: Scorecard, pricing: pd.DataFrame, gid: int) -> None:
    st.markdown("#### Jaką cenę ustawić?")
    p1, p2 = st.columns(2)
    p1.metric("Plan roczny", _usd(card.price_yearly))
    p2.metric("Plan miesięczny", _usd(card.price_monthly))
    st.caption(_md_safe(card.price_note.rstrip(".")) + ".")
    if pricing.empty:
        st.info("Brak cenników konkurencji — uruchom `python run.py pricing`.")
        return
    pdf = pricing[(pricing["genre_id"] == gid) & pricing["has_iap"]]
    if pdf.empty:
        st.caption("Śledzone apki w tej kategorii nie sprzedają nic w apce.")
        return
    if monetization_active() and not _pro_access():
        return
    show = pdf.sort_values("max_price", ascending=False).head(8)
    st.dataframe(pd.DataFrame({
        "Konkurent": show["name"],
        "Od": show["min_price"].map(_usd),
        "Do": show["max_price"].map(_usd),
        "Model": show["plan_style"],
        "1–2★": show["low_star_share"].map(lambda x: f"{x * 100:.0f}%" if pd.notna(x) else "—"),
        "Podwyżka": show["price_hike"].map(lambda x: "⬆️" if x else ""),
        "Sklep": show["url"],
    }), hide_index=True, width="stretch",
        column_config={"Sklep": st.column_config.LinkColumn("Sklep", display_text="↗")})


def _render_targets(wtp, gid: int) -> None:
    st.markdown("#### Od kogo przejąć klientów?")
    st.caption("Apki, których użytkownicy płacą, ale narzekają — i jak to wykorzystać.")
    apps = [a for a in wtp.apps if a.genre_id == gid and not a.is_giant
            and a.n_reviews >= 30 and a.top_play][:3]
    if not apps:
        st.caption("Brak wyraźnych celów w tej kategorii (za mało recenzji z sygnałami).")
        return
    cols = st.columns(len(apps))
    for col, a in zip(cols, apps):
        with col, st.container(border=True):
            st.markdown(f"**{_md_safe(a.name)}**")
            st.caption(f"Gra: **{a.top_play.title}** · {a.n_reviews} recenzji")
            st.markdown(_md_safe(a.top_play.rationale))
            st.success(_md_safe(a.top_play.action))
            if a.url:
                st.link_button("App Store ↗", a.url)


def _render_ladder(card: Scorecard) -> None:
    st.markdown("#### Następny krok: sprawdź, czy zapłacą Tobie")
    st.caption("Od najtańszego do najdroższego. Przejdź dalej dopiero, gdy spełnisz "
               "próg „idź dalej”. Deklaracje („kupiłbym”) nie liczą się — liczą się "
               "pieniądze, czas albo konkretny kolejny krok.")
    current = 1 if card.verdict == "ODPUŚĆ" else 2
    for step in LADDER:
        here = step.n == current
        label = (f"{'👉 ' if here else ''}Krok {step.n}: {step.title} · {step.cost} · "
                 f"{step.time}")
        with st.expander(label, expanded=here):
            st.markdown(f"**Jak:** {step.how}")
            st.markdown(f":green[**Idź dalej, gdy:**] {step.go}")
            st.markdown(f":orange[**Pułapka:**] {step.trap}")
    if card.verdict == "ODPUŚĆ":
        st.caption("Ta kategoria nie przechodzi kroku 1 — wybierz inną niszę albo "
                   "zawęź ją w **Zaawansowane → Mikro-nisze**.")


def _render_footer(meta: Dict) -> None:
    wtp = meta["wtp"]
    pricing: pd.DataFrame = meta["pricing"]
    scores: pd.DataFrame = meta["scores"]
    when = scores["computed_at"].max() if not scores.empty else None
    priced = len(pricing) if not pricing.empty else 0
    st.divider()
    st.caption(
        f"Dane: skan {when:%Y-%m-%d} · {wtp.n_reviews:,} recenzji · cenniki {priced} apek. "
        .replace(",", " ")
        + "Benchmarki rynkowe: RevenueCat 2026, Adapty 2026, AppTweak 2025 (mediany, "
        "dane za 2025). To kierunek, nie prognoza — potwierdź krokami walidacji."
        if when is not None else "")


# --------------------------------------------------------------------------- #
#  Search-term finder (App Store SEO)
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=86_400, show_spinner=False)
def _find_terms(seed: str, brand: str, country: str) -> FinderResult:
    return find_terms(seed, country=country, brand=brand)


_STATUS_LABEL = {"green": "🟢 bierz", "yellow": "🟡 może", "red": "🔴 trudna"}


def _render_keyword_finder(cc: str, gid: int) -> None:
    st.markdown("#### Jakie frazy wpisują ludzie? (App Store SEO)")
    st.caption("Wpisz 1–2 słowa opisujące, co robi Twoja apka (po angielsku, np. "
               "„invoice”, „habit tracker”). Sprawdzimy podpowiedzi App Store, kto dziś "
               "wygrywa każdą frazę i ułożymy gotowy tytuł, podtytuł i słowa kluczowe. "
               "Ok. 10 sekund, bez klucza API.")
    _render_top_terms(gid, cc)
    with st.form("kw_finder", border=False):
        a, b, c = st.columns([3, 2, 1], vertical_alignment="bottom")
        seed = a.text_input("Czym zajmuje się apka?", placeholder="np. habit tracker",
                            max_chars=40)
        brand = b.text_input("Nazwa marki (opcjonalnie)", placeholder="np. Tally",
                             max_chars=20)
        go = c.form_submit_button("Szukaj fraz", type="primary", width="stretch")
    if go and seed.strip():
        st.session_state["kw_seed"] = (seed.strip(), brand.strip())
    if "kw_seed" not in st.session_state:
        return
    seed, brand = st.session_state["kw_seed"]
    with st.spinner(f"Sprawdzam frazy dla „{seed}”…"):
        res = _find_terms(seed, brand, cc)
    if not res.terms:
        st.warning("App Store nie podpowiada nic dla tej frazy — spróbuj prostszego, "
                   "angielskiego słowa.")
        return
    if cc != "us":
        st.caption("Podpowiedzi pochodzą z amerykańskiego App Store; wyniki wyszukiwania "
                   f"— ze sklepu {cc.upper()}.")

    if res.listing:
        L = res.listing
        with st.container(border=True):
            st.markdown("**Gotowy szkic strony w App Store** — skopiuj do App Store Connect")
            t1, t2 = st.columns(2)
            with t1:
                st.caption(f"Nazwa ({len(L.title)}/30)")
                st.code(L.title, language=None)
            with t2:
                st.caption(f"Podtytuł ({len(L.subtitle)}/30)")
                st.code(L.subtitle or "—", language=None)
            st.caption(f"Słowa kluczowe ({len(L.keywords)}/100)")
            st.code(L.keywords, language=None, wrap_lines=True)
            for n in L.notes:
                st.caption("• " + n)

    good = [t for t in res.terms if not t.branded]
    show_brands = st.toggle("Pokaż też wyszukiwania marek konkurencji",
                            value=False, key="kw_brands")
    rows = res.terms if show_brands else good
    st.dataframe(pd.DataFrame({
        "Fraza": [t.term for t in rows],
        "Ocena": [_STATUS_LABEL[t.status] if not t.branded else "⚪ marka" for t in rows],
        "Szansa": [t.opportunity for t in rows],
        "Popularność": [t.popularity for t in rows],
        "Apple (1–100)": [(str(t.apple_popularity) if t.apple_popularity is not None
                           else ("< ~50" if t.popularity_source == "apple-unlisted" else "—"))
                          for t in rows],
        "Typowy rywal (ocen)": [t.median_ratings for t in rows],
        "Fraza w tytule (top 10)": [f"{t.title_matches}/10" for t in rows],
        "Lider": [t.top_apps[0]["name"] if t.top_apps else "—" for t in rows],
        "Dlaczego": [t.why for t in rows],
    }), hide_index=True, width="stretch", column_config={
        "Szansa": st.column_config.ProgressColumn(
            "Szansa", min_value=0, max_value=100, format="%.0f",
            help="Popularność × (1 − trudność), premia gdy liderzy są przestarzali "
                 "lub słabo oceniani."),
        "Popularność": st.column_config.ProgressColumn(
            "Popularność", min_value=0, max_value=1, format="%.2f",
            help="Oficjalna popularność Apple (gdy podłączone Apple Ads) albo "
                 "przybliżenie z kolejności podpowiedzi App Store."),
        "Apple (1–100)": st.column_config.TextColumn(
            "Apple (1–100)",
            help="Oficjalna popularność z Apple Ads. Apple publikuje tylko ~500 "
                 "najczęściej wyszukiwanych fraz na kategorię — „< ~50” znaczy, że "
                 "fraza jest rzadziej wyszukiwana (typowe dla długiego ogona)."),
    })
    if res.apple_data:
        st.caption("✅ Popularność z **Apple Ads** (oficjalna, ostatni pełny tydzień).")
    else:
        st.caption("Popularność przybliżona z podpowiedzi App Store. Podłącz Apple Ads "
                   "(zmienne ASA_* w .env), żeby dostać oficjalne wartości.")
    hn_key = f"hn_start_{seed}"
    if st.button(f"🗣️ Co mówią ludzie o „{seed}”? (Hacker News)", key=f"btn_{hn_key}"):
        st.session_state[hn_key] = True
    if st.session_state.get(hn_key):
        from dashboard.hn_ui import render_hn_demand
        render_hn_demand(seed)
    gp_key = f"gp_start_{seed}"
    if st.button(f"🤖 Ile instalacji na Androidzie? (Google Play, „{seed}”)",
                 key=f"btn_{gp_key}"):
        st.session_state[gp_key] = True
    if st.session_state.get(gp_key):
        _render_play(seed, cc, res)
    n_green = sum(1 for t in good if t.status == "green")
    st.caption(
        f"Sprawdzono {len(res.terms)} z {res.n_candidates} podpowiedzi. "
        f"{n_green} fraz 🟢 — zacznij od nich: to długi ogon, w którym nowa apka może "
        "wejść do top 10. Ogólne frazy (🔴) zostaw na później, gdy apka zbierze oceny.")


@st.cache_data(ttl=86_400, show_spinner=False)
def _top_terms(gid: int, country: str) -> list:
    from src.scraper.apple_ads import get_client

    client = get_client()
    if client is None:
        return []
    try:
        return [(t.term, t.popularity) for t in client.top_terms(gid, country, limit=60)]
    except Exception:  # noqa: BLE001 - optional enrichment
        return []


def _render_top_terms(gid: int, cc: str) -> None:
    from src.scraper.apple_ads import GENRE_MAP, is_configured

    if not is_configured() or gid not in GENRE_MAP:
        return
    with st.expander("💡 Najczęściej wyszukiwane frazy w tej kategorii (Apple Ads)"):
        terms = _top_terms(gid, cc)
        if not terms:
            st.caption("Apple Ads nie zwróciło danych dla tej kategorii.")
            return
        st.caption("Oficjalna popularność 1–100, ostatni pełny tydzień. Dużo tu nazw "
                   "marek (ludzie szukają konkretnej apki) — szukaj fraz opisujących "
                   "zadanie, np. „calorie tracker”. To głowa rynku — "
                   "użyj słowa stąd jako punktu startu poniżej, a wyszukiwarka znajdzie "
                   "długi ogon, w którym nowa apka ma szansę.")
        st.dataframe(pd.DataFrame(terms, columns=["Fraza", "Popularność"]),
                     hide_index=True, width="stretch", height=280,
                     column_config={"Popularność": st.column_config.ProgressColumn(
                         "Popularność", min_value=0, max_value=100, format="%d")})


@st.cache_data(ttl=86_400, show_spinner=False)
def _play_summary(term: str, cc: str):
    from src.scraper.google_play import search_term

    return search_term(term, country=cc, n=5)


def _render_play(seed: str, cc: str, res: FinderResult) -> None:
    from src.scraper.google_play import android_gap, installs_label

    with st.spinner("Sprawdzam Google Play…"):
        play = _play_summary(seed, cc)
    if play is None or not play.apps:
        st.warning("Google Play nie odpowiedział — spróbuj za chwilę.")
        return
    leader = max((t.leader_ratings for t in res.terms if t.term == res.seed), default=0)
    gap = android_gap(play, leader)
    a, b, c = st.columns(3)
    a.metric("Lider na Androidzie", installs_label(play.top_installs) + " instalacji")
    b.metric("Mediana top 5", installs_label(play.median_installs))
    c.metric("Z zakupami w apce", f"{play.iap_share:.0%}")
    st.dataframe(pd.DataFrame([{"Apka": p.name, "Instalacje": installs_label(p.installs),
                                "Ocena": p.rating, "Ocen": p.ratings,
                                "Zakupy w apce": "tak" if p.has_iap else "nie", "url": p.url}
                               for p in play.apps]),
                 hide_index=True, width="stretch",
                 column_config={"url": st.column_config.LinkColumn("Link", display_text="↗")})
    if gap:
        st.success("Luka iOS: duży popyt na Androidzie, a liderzy na iPhonie są mali.")
    st.caption("Google Play pokazuje prawdziwe liczby instalacji — Apple nigdy. Duże "
               "liczby tutaj potwierdzają, że problem jest powszechny.")
