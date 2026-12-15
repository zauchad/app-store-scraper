"""Dashboard page: "Kto zapłaci?" - willingness-to-pay analysis.

View-only: all logic lives in `src.analysis.wtp` (via `src.reporting`). The page
answers, in order:

  1. Where is the most money on the table right now (one recommendation)?
  2. Which categories pay AND are unhappy with the deal?
  3. Which concrete apps are the best targets, and with which play?
  4. What price do users accept vs resent (pricing anchors)?
  5. What exactly would they pay for (wishlist) and where do they go (switching)?
  6. Drill-down + evidence explorer: every number is backed by quotable reviews.
"""
from __future__ import annotations

import re
from typing import List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import dashboard.ui as ui
from dashboard.billing_ui import (
    _pro_access,
    limit_radar_apps,
    render_csv_gate,
    render_radar_pro_upsell,
)
from dashboard.theme import (
    CAUTION,
    CHART_GRID,
    CHART_PAIN,
    CHART_PLOT_BG,
    CHART_PRIMARY,
    CHART_ZEROLINE,
    INSIGHT,
    OPPORTUNITY,
    TEXT,
)
from src.analysis.wtp import SIGNALS, WTPResult
from src.billing.credits import monetization_active
from src.reporting import (
    has_any_data,
    latest_keyword_scores_df,
    wtp_for_apps,
    wtp_for_category,
    wtp_for_store,
)

_CTX_LABEL = {"willing": "Akceptowana / deklarowana", "neutral": "Płacona (neutralnie)",
              "complaint": "W skardze („za drogo”)"}
_CTX_COLOR = {"willing": OPPORTUNITY, "neutral": INSIGHT, "complaint": CHART_PAIN}
_SIGNAL_COLOR = {
    "pay_intent": OPPORTUNITY, "value_confirmed": OPPORTUNITY,
    "price_pain": CHART_PAIN, "paywall": CHART_PAIN, "sub_fatigue": CHART_PAIN,
    "billing_trust": CHART_PAIN, "feature_request": INSIGHT, "switching": CAUTION,
}


# --------------------------------------------------------------------------- #
#  Small helpers
# --------------------------------------------------------------------------- #
def _country() -> str:
    return str(st.session_state.get("dashboard_storefront", "us")).lower()


def _pct(x: Optional[float], digits: int = 0) -> str:
    if x is None or pd.isna(x):
        return "—"
    return f"{x * 100:.{digits}f}%"


def _usd(x: Optional[float]) -> str:
    if x is None or pd.isna(x):
        return "—"
    return f"${x:,.2f}".replace(".00", "")


def _num(x) -> str:
    try:
        return f"{int(x):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—"


_MD_SPECIAL = re.compile(r"([\\`*_\[\]()#+!<>|$~{}=-])")


def _md_escape(text: str) -> str:
    """Escape every markdown control character in untrusted text (reviews, app
    names): no links, images, emphasis or LaTeX ($) can be injected."""
    return _MD_SPECIAL.sub(r"\\\1", (text or "").replace("\n", " "))


def _md_safe(text: str) -> str:
    """Untrusted text for markdown, keeping only OUR `**match**` highlighting.

    Snippets from src.analysis.wtp wrap the matched phrase in `**`; every other
    character comes from a stranger's review and is escaped.
    """
    parts = (text or "").split("**")
    return "**".join(_md_escape(p) for p in parts) if len(parts) % 2 == 1 \
        else _md_escape(text)


def _csv_safe(df: pd.DataFrame) -> bytes:
    """CSV export hardened against formula injection (=, +, -, @ in Excel)."""
    out = df.copy()
    for col in out.columns:
        if not pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].map(
                lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@",
                                                                     "\t", "\r") else v)
    return out.to_csv(index=False).encode("utf-8")


def _plain(text: str) -> str:
    return re.sub(r"\*\*", "", text or "")


def _style(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=CHART_PLOT_BG,
        font=dict(color=TEXT), legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor=CHART_GRID, zerolinecolor=CHART_ZEROLINE)
    fig.update_yaxes(gridcolor=CHART_GRID, zerolinecolor=CHART_ZEROLINE)
    return fig


def entry_price(accepted: Optional[float], resented: Optional[float]) -> Optional[float]:
    """Suggested monthly entry price: what users pay calmly, capped well below
    the typical complained-about level (never above 70% of it)."""
    if not accepted or not resented:
        return None
    return round(min(accepted, 0.7 * resented), 2)


# --------------------------------------------------------------------------- #
#  Cached loaders (mining reads the whole review corpus)
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=3600, show_spinner=False)
def _load_store(country: str) -> WTPResult:
    return wtp_for_store(country)


@st.cache_data(ttl=3600, show_spinner=False)
def _load_category(genre_id: int, country: str) -> WTPResult:
    return wtp_for_category(genre_id, country)


@st.cache_data(ttl=3600, show_spinner=False)
def _load_apps(app_ids: tuple, country: str) -> WTPResult:
    return wtp_for_apps(list(app_ids), country)


@st.cache_data(ttl=300, show_spinner=False)
def _keyword_options() -> pd.DataFrame:
    return latest_keyword_scores_df()


def _apps_df(res: WTPResult) -> pd.DataFrame:
    rows = []
    for a in res.apps:
        tp = a.top_play
        rows.append({
            "app_id": a.app_id,
            "wtp_score": a.wtp_score,
            "name": a.name,
            "category": a.category or "—",
            "model": a.model,
            "money_proof": a.money_proof,
            "money_pain_share": a.money_pain_share,
            "unmet_share": a.unmet_share,
            "pay_intent": a.rates.get("pay_intent", 0),
            "billing_trust": a.rates.get("billing_trust", 0),
            "n_reviews": a.n_reviews,
            "confidence": a.confidence,
            "play": tp.title if tp else "—",
            "fresh": "🔥" if a.fresh_anger else "",
            "weekly": "tyg." if a.weekly_pricing else "",
            "paid_monthly": a.median_monthly_paid,
            "grossing": a.in_grossing,
            "price": a.price,
            "rating": a.rating_avg,
            "rating_count": a.rating_count,
            "giant": a.is_giant,
            "scale": a.scale,
            "url": a.url,
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
#  Page
# --------------------------------------------------------------------------- #
def page_wtp() -> None:
    st.title("Kto zapłaci?")
    st.caption(
        "Najlepszy dowód gotowości do płacenia to nie deklaracja, tylko zachowanie: "
        "ludzie, którzy **już płacą** i są niezadowoleni z umowy — ceny, rozliczeń "
        "albo braków. Mają budżet na ten problem i szukają lepszej oferty. "
        "Wszystko poniżej wynika z pełnego korpusu recenzji (bez AI) i jest "
        "poparte cytatami."
    )
    if not has_any_data():
        st.info("Brak danych. Uruchom `python run.py scan`, aby zebrać recenzje.")
        return

    cc = _country()
    store = _load_store_spinner(cc)
    if store.n_reviews == 0:
        st.info("Brak recenzji w bazie — uruchom `python run.py scan` (bez "
                "`--no-reviews`).")
        return

    # ---- scope -------------------------------------------------------------
    sc1, sc2 = st.columns([2, 3])
    with sc1:
        scope = st.segmented_control(
            "Zakres analizy", ["Cały sklep", "Kategoria", "Mikro-nisza"],
            default="Cały sklep", key="wtp_scope",
        ) or "Cały sklep"
    res = store
    with sc2:
        if scope == "Kategoria":
            cats = [(c.category, c.genre_id) for c in store.categories]
            if not cats:
                st.info("Brak kategorii z recenzjami.")
                return
            label = st.selectbox(
                "Kategoria", [c[0] for c in cats],
                format_func=lambda n: f"{n} — WTP "
                f"{next(c.wtp_score for c in store.categories if c.category == n):.0f}",
                key="wtp_cat",
            )
            gid = dict(cats)[label]
            with st.spinner("Analizuję recenzje kategorii…"):
                res = _load_category(gid, cc)
        elif scope == "Mikro-nisza":
            kdf = _keyword_options()
            if kdf.empty:
                st.info("Brak przeanalizowanych mikro-nisz — dodaj je w zakładce "
                        "**Mikro-nisze**.")
                return
            term = st.selectbox("Mikro-nisza (fraza)", kdf["term"].tolist(), key="wtp_kw")
            krow = kdf[kdf["term"] == term].iloc[0]
            ids = tuple(int(a["app_id"]) for a in (krow.get("top_apps") or [])
                        if a.get("app_id"))
            with st.spinner("Analizuję recenzje konkurentów frazy…"):
                res = _load_apps(ids, cc) if ids else None
            if res is None or res.n_reviews == 0:
                st.warning(
                    "Brak recenzji dla konkurentów tej frazy — skan mikro-nisz nie "
                    "pobiera recenzji, a te apki nie występują w top-chartach. "
                    "Wybierz kategorię albo cały sklep."
                )
                return

    with st.expander("Filtry", expanded=False):
        f1, f2, f3 = st.columns(3)
        min_rev = f1.slider("Min. recenzji na apkę", 10, 100, 30, step=5,
                            help="Mniej recenzji = mniej pewny wynik (szerszy przedział).")
        hide_giants = f2.toggle("Ukryj gigantów (>3 mln ocen)", value=True,
                                help="Giganci rzadko są realnym celem dla lean foundera.")
        only_paying = f3.toggle("Tylko apki z dowodem płacenia", value=False,
                                help="W top-grossing lub płatne z góry.")

    adf = _apps_df(res)
    view = adf[adf["n_reviews"] >= min_rev]
    if hide_giants:
        view = view[~view["giant"]]
    if only_paying:
        view = view[view["grossing"] | (view["price"] > 0)]

    _render_headline(res, view)
    if monetization_active() and not _pro_access():
        # Every section below names apps / quotes reviews -> one gate for all,
        # so no sibling section can leak what the ranking table hides.
        st.divider()
        st.info("🔒 Pełna analiza „Kto zapłaci?” — ranking celów, kotwice cenowe, "
                "lista życzeń, konkurenci i eksplorator cytatów — jest dostępna "
                "w planie **Pro**.")
        render_radar_pro_upsell(hidden=max(len(view), 1), kind="celów WTP")
        return
    st.divider()
    if scope == "Cały sklep" and res.categories:
        _render_categories(res)
        st.divider()
    _render_app_ranking(res, view)
    st.divider()
    _render_signals_and_map(res, view)
    st.divider()
    _render_prices(res)
    st.divider()
    _render_wishlist_and_switching(res)
    _render_trend(res)
    st.divider()
    _render_drilldown(res, view)
    st.divider()
    _render_evidence(res)


def _load_store_spinner(cc: str) -> WTPResult:
    with st.spinner("Czytam wszystkie recenzje i szukam sygnałów płacenia…"):
        return _load_store(cc)


# --------------------------------------------------------------------------- #
#  Sections
# --------------------------------------------------------------------------- #
def _render_headline(res: WTPResult, view: pd.DataFrame) -> None:
    a_all = {a.app_id: a for a in res.apps}
    top = a_all.get(int(view.iloc[0]["app_id"])) if not view.empty else None

    with st.container(border=True):
        if top is None:
            st.markdown("Brak apek spełniających filtry — poluzuj filtry powyżej.")
        else:
            tp = top.top_play
            st.markdown(
                f"💰 **Najwięcej pieniędzy na stole ({_md_safe(res.scope)}):** "
                f"**{_md_safe(top.name)}** ({top.category or '—'}) — "
                f"WTP **{top.wtp_score:.0f}/100**, pewność {top.confidence} "
                f"({top.n_reviews} recenzji)."
            )
            if tp:
                st.markdown(f":green-background[**{tp.title}**] {_md_safe(tp.rationale)}")
                st.markdown(f"➡️ **Co zbudować:** {_md_safe(tp.action)}")

    an = res.anchors
    weekly_apps = sum(1 for a in res.apps if a.weekly_pricing)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Recenzje przeanalizowane", _num(res.n_reviews),
              help=f"{res.n_apps} apek w zakresie.")
    c2.metric("Z sygnałem pieniędzy", _pct(res.any_money_signal / max(res.n_reviews, 1)),
              help="Recenzje mówiące o cenie, płaceniu, paywallu lub rozliczeniach.")
    c3.metric("Cena akceptowana", f"{_usd(an.accepted_monthly)}/mies.",
              help="Mediana cen (USD/mies.) wspominanych neutralnie lub z "
                   "akceptacją — tyle ludzie płacą bez awantury.")
    c4.metric("Cena w skargach", f"{_usd(an.resented_monthly)}/mies.",
              help="Mediana cen (USD/mies.) wymienianych w skargach „za drogo” / "
                   "„obciążyli mnie” — typowy poziom, który wywołuje bunt.")
    c5.metric("Apki z subskrypcją tygodniową", _num(weekly_apps),
              help="Tygodniowy cennik to agresywna monetyzacja — łatwy kontrast "
                   "dla uczciwej oferty.")
    ui.how_button(["wtp_score", "wtp_signals", "wtp_prices"], key="wtp_how_head")


def _render_categories(res: WTPResult) -> None:
    st.markdown("#### Kategorie: gdzie ludzie płacą i są niezadowoleni")
    st.caption("WTP kategorii = średnia ważona recenzjami z apek, które da się "
               "pobić (bez gigantów). Free→grossing = odsetek śledzonych apek "
               "w rankingu przychodów.")
    cdf = pd.DataFrame([{
        "Kategoria": c.category,
        "WTP": c.wtp_score,
        "Free→grossing": _pct(c.grossing_share),
        "Ból pieniężny": _pct(c.money_pain_share),
        "Niespełniony popyt": _pct(c.unmet_share),
        "Płacą (mediana)": f"{_usd(c.median_monthly_paid)}/mies.",
        "Skarżą się przy": f"{_usd(c.median_monthly_complaint)}/mies.",
        "Tyg. subskrypcje": _pct(c.weekly_share),
        "Najlepszy cel": c.best_app,
        "Dominująca gra": c.dominant_play or "—",
        "Recenzje": c.n_reviews,
    } for c in res.categories])
    left, right = st.columns([2, 3])
    with left:
        plot = cdf.sort_values("WTP")
        fig = go.Figure(go.Bar(
            x=plot["WTP"], y=plot["Kategoria"], orientation="h",
            marker_color=CHART_PRIMARY, text=[f"{v:.0f}" for v in plot["WTP"]],
            textposition="outside"))
        fig.update_layout(xaxis_title="WTP (0–100)")
        st.plotly_chart(_style(fig, max(320, 22 * len(plot))), width="stretch")
    with right:
        st.dataframe(
            cdf, hide_index=True, width="stretch",
            height=min(38 * (len(cdf) + 1), 620),
            column_config={"WTP": st.column_config.ProgressColumn(
                "WTP", min_value=0, max_value=100, format="%.0f")},
        )


def _render_app_ranking(res: WTPResult, view: pd.DataFrame) -> None:
    st.markdown("#### Ranking celów: konkretne apki z pieniędzmi na stole")
    st.caption("Każda apka dostaje **grę** — nazwany sposób na odebranie jej "
               "płacących użytkowników. 🔥 = ból cenowy wyraźnie wzrósł w ostatnich "
               "90 dniach (okno jest teraz).")
    if view.empty:
        st.info("Brak apek po filtrach.")
        return
    show = view.copy()
    show["Dowód płacenia"] = show["money_proof"]
    show["Ból pieniężny"] = show["money_pain_share"].map(lambda x: _pct(x))
    show["Niespełniony popyt"] = show["unmet_share"].map(lambda x: _pct(x))
    show["Płacą ($/mies.)"] = show["paid_monthly"].map(_usd)
    show["Ocena"] = show["rating"].map(lambda x: f"{x:.2f}★" if pd.notna(x) else "—")
    show = show.rename(columns={
        "wtp_score": "WTP", "name": "Aplikacja", "category": "Kategoria",
        "model": "Model", "n_reviews": "Recenzje", "confidence": "Pewność",
        "play": "Główna gra", "fresh": "🔥", "weekly": "Cennik",
    })
    cols = ["WTP", "Aplikacja", "Kategoria", "Główna gra", "🔥", "Model", "Cennik",
            "Płacą ($/mies.)", "Dowód płacenia", "Ból pieniężny", "Niespełniony popyt",
            "Ocena", "Recenzje", "Pewność", "url"]
    visible, hidden = limit_radar_apps(show[cols])
    st.dataframe(
        visible, hide_index=True, width="stretch", height=430,
        column_config={
            "WTP": st.column_config.ProgressColumn("WTP", min_value=0, max_value=100,
                                                   format="%.0f"),
            "Dowód płacenia": st.column_config.ProgressColumn(
                "Dowód płacenia", min_value=0, max_value=1, format="%.2f",
                help="Top-grossing / płatna z góry / recenzje potwierdzające płacenie."),
            "url": st.column_config.LinkColumn("Sklep", display_text="Otwórz ↗"),
        },
    )
    render_radar_pro_upsell(hidden=hidden, kind="celów WTP")
    b1, b2 = st.columns([1, 4])
    if render_csv_gate():
        b1.download_button(
            "⬇️ CSV", data=_csv_safe(view.drop(columns=["giant"])),
            file_name="wtp-ranking.csv", mime="text/csv", key="wtp_csv_rank")
    with b2:
        ui.how_button(["wtp_score", "wtp_plays"], key="wtp_how_rank")


def _render_signals_and_map(res: WTPResult, view: pd.DataFrame) -> None:
    left, right = st.columns([2, 3])
    with left:
        st.markdown("#### Sygnały w korpusie")
        st.caption("Na 1 000 recenzji. Zielone = płacenie akceptowane, czerwone = "
                   "ból pieniężny, niebieskie/pomarańczowe = niespełniony popyt.")
        n = max(res.n_reviews, 1)
        sdf = pd.DataFrame([{"sig": k, "label": SIGNALS[k],
                             "per_k": 1000 * v / n} for k, v in res.signal_totals.items()])
        sdf = sdf.sort_values("per_k")
        fig = go.Figure(go.Bar(
            x=sdf["per_k"], y=sdf["label"], orientation="h",
            marker_color=[_SIGNAL_COLOR[s] for s in sdf["sig"]],
            text=[f"{v:.1f}" for v in sdf["per_k"]], textposition="outside"))
        fig.update_layout(xaxis_title="na 1 000 recenzji")
        st.plotly_chart(_style(fig, 360), width="stretch")
    with right:
        st.markdown("#### Mapa: ból pieniężny × niespełniony popyt")
        st.caption("Prawy-górny róg = płacą, są wściekli na umowę I chcą czegoś "
                   "więcej. Kolor = dowód płacenia, wielkość = skala apki.")
        if view.empty:
            st.info("Brak apek po filtrach.")
            return
        plot = view.copy()
        plot["size"] = plot["scale"].fillna(0) * 30 + 6
        fig = px.scatter(
            plot, x="money_pain_share", y="unmet_share", size="size",
            color="money_proof", hover_name="name",
            hover_data={"size": False, "category": True, "wtp_score": ":.0f",
                        "n_reviews": True, "play": True,
                        "money_pain_share": ":.0%", "unmet_share": ":.0%"},
            labels={"money_pain_share": "Ból pieniężny (% recenzji)",
                    "unmet_share": "Niespełniony popyt (% recenzji)",
                    "money_proof": "Dowód płacenia"},
            color_continuous_scale=[[0, "#CBD5E1"], [1, OPPORTUNITY]],
        )
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(_style(fig, 360), width="stretch")


def _render_prices(res: WTPResult) -> None:
    st.markdown("#### Ile ludzie płacą — kotwice cenowe")
    st.caption("Każda kwota z recenzji (np. „$9.99 a week”) przeliczona na USD/mies. "
               "i podzielona wg kontekstu: neutralna wzmianka, deklaracja/akceptacja "
               "albo skarga. Różnica między „płacą” a „skarżą się przy” to Twoja "
               "przestrzeń cenowa.")
    an = res.anchors
    pdf = pd.DataFrame([{
        "monthly": p.monthly_usd, "ctx": _CTX_LABEL[p.context], "raw": p.context,
        "usd": p.usd, "period": p.period, "snippet": p.snippet,
    } for p in res.prices if p.monthly_usd is not None])
    if pdf.empty:
        st.info("Za mało wzmianek o cenach z okresem rozliczeniowym w tym zakresie.")
        return

    left, right = st.columns([3, 2])
    with left:
        fig = px.strip(
            pdf, x="monthly", y="ctx", color="raw",
            color_discrete_map={_k: v for _k, v in _CTX_COLOR.items()},
            hover_data={"raw": False, "snippet": False, "usd": True, "period": True},
            labels={"monthly": "USD / miesiąc (skala log.)", "ctx": ""},
            log_x=True,
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(_style(fig, 300), width="stretch")
    with right:
        acc, resn = an.accepted_monthly, an.resented_monthly
        st.metric("Płacą bez awantury (mediana)", f"{_usd(acc)}/mies.",
                  help=f"{len(an.neutral_monthly) + len(an.willing_monthly)} wzmianek.")
        st.metric("Skargi „za drogo” (mediana)", f"{_usd(resn)}/mies.",
                  help=f"{len(an.complaint_monthly)} wzmianek; 25. percentyl: "
                       f"{_usd(an.pain_threshold)}/mies.")
        st.metric("Wzmianki o cenach tygodniowych", _num(an.weekly_mentions),
                  help="Ceny „per week” — zwykle najbardziej znienawidzony model.")
        rec = entry_price(acc, resn)
        if rec:
            st.success(f"🎯 **Punkt wejścia:** ≤ {_usd(rec)}/mies. — tyle rynek "
                       f"płaci spokojnie, a skargi koncentrują się wokół "
                       f"{_usd(resn)}/mies. Rozważ też roczny lub jednorazowy "
                       "odpowiednik (≈ ×8–10 ceny miesięcznej).")
        elif acc:
            st.info(f"Rynek płaci ok. {_usd(acc)}/mies.; za mało skarg z kwotą, "
                    "by wyznaczyć próg bólu.")
    ui.how_button(["wtp_prices"], key="wtp_how_prices")

    q1, q2 = st.columns(2)
    with q1:
        st.markdown("**Gotowi zapłacić — ich własnymi słowami**")
        quotes = res.evidence.get("pay_intent", [])[:8]
        if not quotes:
            st.caption("Brak deklaracji w tym zakresie.")
        for e in quotes:
            st.caption(f"„{_md_safe(e.snippet)}” — *{_md_safe(e.app_name)}* "
                       f"({e.rating or '?'}★)")
    with q2:
        st.markdown("**Ceny, przy których ludzie się buntują**")
        comp = sorted((p for p in res.prices if p.context == "complaint"
                       and p.monthly_usd is not None),
                      key=lambda p: -(p.monthly_usd or 0))
        # Spread examples across the range instead of only the most extreme ones.
        picks = comp[:: max(1, len(comp) // 8)][:8] if comp else []
        if not picks:
            st.caption("Brak skarg z konkretną kwotą.")
        for p in picks:
            st.caption(f"**{_usd(p.monthly_usd)}/mies.** · „{_md_safe(p.snippet)}”")


def _render_wishlist_and_switching(res: WTPResult) -> None:
    left, right = st.columns(2)
    with left:
        st.markdown("#### Lista życzeń — za co zapłacą")
        st.caption("Prośby o funkcje i „zapłaciłbym za…”, zgrupowane w powtarzające "
                   "się tematy. Zostają tylko słowa nadreprezentowane w prośbach "
                   "względem wszystkich recenzji (bez ogólników).")
        if not res.wishlist:
            st.info("Za mało powtarzających się próśb w tym zakresie — zobacz "
                    "pojedyncze prośby w eksploratorze dowodów poniżej.")
        else:
            wdf = pd.DataFrame([{
                "Temat": w.phrase, "Recenzje": w.reviews, "Apki": w.apps,
                "„Zapłacę za”": w.paid, "Przykład": f"„{w.example}” — {w.example_app}",
            } for w in res.wishlist])
            st.dataframe(wdf, hide_index=True, width="stretch", height=360)
        ui.how_button(["wtp_wishlist"], key="wtp_how_wish")
    with right:
        st.markdown("#### Dokąd odchodzą — wymieniani konkurenci")
        st.caption("Marki wymieniane w recenzjach o cenie, płaceniu lub odejściu "
                   "(z wyłączeniem samej recenzowanej apki). To lista fraz do "
                   "kampanii „alternative to …” i funkcji importu.")
        if not res.competitors:
            st.info("Brak powtarzających się nazw konkurentów.")
        else:
            comp = pd.DataFrame(res.competitors, columns=["name", "mentions", "apps"])
            comp = comp.head(15).sort_values("mentions")
            fig = go.Figure(go.Bar(
                x=comp["mentions"], y=comp["name"], orientation="h",
                marker_color=CAUTION,
                text=[f"{m} ({a} apek)" for m, a in zip(comp["mentions"], comp["apps"])],
                textposition="outside"))
            fig.update_layout(xaxis_title="wzmianki")
            st.plotly_chart(_style(fig, 360), width="stretch")
        ui.how_button(["wtp_competitors"], key="wtp_how_comp")


def _render_trend(res: WTPResult) -> None:
    trend = [t for t in res.monthly_trend if t[1] >= 20]
    if len(trend) < 3:
        return
    st.divider()
    st.markdown("#### Trend bólu pieniężnego w czasie")
    st.caption("Odsetek recenzji z bólem pieniężnym per miesiąc publikacji recenzji "
               "(miesiące z ≥20 recenzjami). Wzrost = świeża fala niezadowolenia.")
    tdf = pd.DataFrame(trend, columns=["month", "reviews", "pain"])
    tdf["share"] = tdf["pain"] / tdf["reviews"]
    fig = go.Figure(go.Scatter(x=tdf["month"], y=tdf["share"], mode="lines+markers",
                               line=dict(color=CHART_PAIN),
                               customdata=tdf["reviews"],
                               hovertemplate="%{x}: %{y:.0%} z %{customdata} recenzji"))
    fig.update_yaxes(tickformat=".0%", title="ból pieniężny")
    st.plotly_chart(_style(fig, 260), width="stretch")


def _render_drilldown(res: WTPResult, view: pd.DataFrame) -> None:
    st.markdown("#### Prześwietl apkę")
    if view.empty:
        st.info("Brak apek po filtrach.")
        return
    options = view["app_id"].tolist()[:200]
    names = dict(zip(view["app_id"], view["name"]))
    scores = dict(zip(view["app_id"], view["wtp_score"]))
    aid = st.selectbox("Aplikacja", options, key="wtp_drill",
                       format_func=lambda i: f"{names[i]} — WTP {scores[i]:.0f}")
    a = res.app(int(aid))
    if a is None:
        return

    head, link = st.columns([4, 1])
    head.markdown(f"### {_md_safe(a.name)}")
    head.caption(f"{a.developer or '—'} · {a.category or '—'} · model: **{a.model}**"
                 + (" · w top-grossing" if a.in_grossing else "")
                 + (f" · cena {_usd(a.price)}" if a.price else ""))
    if a.url:
        link.link_button("App Store ↗", a.url)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("WTP", f"{a.wtp_score:.0f}/100", help=f"Pewność: {a.confidence}")
    m2.metric("Dowód płacenia", f"{a.money_proof:.2f}")
    m3.metric("Ból pieniężny", _pct(a.money_pain_share),
              help="Odsetek recenzji z bólem cenowym, paywallem, zmęczeniem "
                   "subskrypcją lub nieuczciwymi rozliczeniami.")
    m4.metric("Niespełniony popyt", _pct(a.unmet_share))
    m5.metric("Płacą (mediana)", f"{_usd(a.median_monthly_paid)}/mies.")

    left, right = st.columns([3, 2])
    with left:
        if not a.plays:
            st.info("Brak wyraźnej gry — sygnały poniżej progów.")
        for p in a.plays[:4]:
            with st.container(border=True):
                st.markdown(f"**{p.title}** · siła {p.strength:.2f}")
                st.caption(_md_safe(p.rationale))
                st.success(f"➡️ {_md_safe(p.action)}")
    with right:
        sdf = pd.DataFrame([{"sig": k, "label": SIGNALS[k], "rate": a.rates.get(k, 0)}
                            for k in SIGNALS]).sort_values("rate")
        fig = go.Figure(go.Bar(
            x=sdf["rate"], y=sdf["label"], orientation="h",
            marker_color=[_SIGNAL_COLOR[s] for s in sdf["sig"]],
            text=[f"{r * 100:.0f}%" for r in sdf["rate"]], textposition="outside"))
        fig.update_xaxes(tickformat=".0%")
        st.plotly_chart(_style(fig, 300), width="stretch")
        if a.top_competitors:
            st.caption("Wymieniani konkurenci: " + ", ".join(
                f"**{n}** ({c})" for n, c in a.top_competitors))
        if a.pain_recent_share is not None and a.pain_older_share is not None:
            st.caption(f"Ból pieniężny: ostatnie 90 dni **{_pct(a.pain_recent_share)}** "
                       f"vs wcześniej **{_pct(a.pain_older_share)}**.")

    sigs = [s for s in SIGNALS if a.counts.get(s)]
    if sigs:
        tabs = st.tabs([f"{SIGNALS[s]} ({a.counts[s]})" for s in sigs])
        for tab, s in zip(tabs, sigs):
            with tab:
                ev = [e for e in res.evidence.get(s, []) if e.app_id == a.app_id][:10]
                for e in ev:
                    st.caption(f"{e.rating or '?'}★ · „{_md_safe(e.snippet)}”")
    prices = [p for p in res.prices if p.app_id == a.app_id]
    if prices:
        with st.expander(f"Wzmianki o cenach ({len(prices)})"):
            for p in prices[:15]:
                per = f"/{p.period}" if p.period else " (jednorazowo / bez okresu)"
                st.caption(f"**{_usd(p.usd)}{per}** · {_CTX_LABEL[p.context]} · "
                           f"„{_md_safe(p.snippet)}”")


def _render_evidence(res: WTPResult) -> None:
    st.markdown("#### Eksplorator dowodów")
    st.caption("Każdy wskaźnik na tej stronie rozwija się do cytatów. Filtruj "
               "po sygnale, ocenie i tekście — np. „lifetime”, „family”, „export”.")
    e1, e2, e3 = st.columns([3, 2, 2])
    picked: List[str] = e1.multiselect(
        "Sygnały", list(SIGNALS), default=["pay_intent", "sub_fatigue"],
        format_func=lambda s: SIGNALS[s], key="wtp_ev_sig")
    stars = e2.select_slider("Ocena (★)", options=[1, 2, 3, 4, 5], value=(1, 5),
                             key="wtp_ev_stars")
    q = e3.text_input("Szukaj w treści", key="wtp_ev_q").strip().lower()

    rows = []
    for s in picked:
        for e in res.evidence.get(s, []):
            r = e.rating or 0
            if r and not (stars[0] <= r <= stars[1]):
                continue
            if q and q not in e.snippet.lower() and q not in e.app_name.lower():
                continue
            rows.append({
                "Sygnał": SIGNALS[s], "★": e.rating, "Aplikacja": e.app_name,
                "Cytat": _plain(e.snippet),
                "Data": e.review_date.strftime("%Y-%m-%d") if e.review_date else "",
            })
    st.caption(f"{len(rows)} cytatów" + (" (pokazuję 500)" if len(rows) > 500 else ""))
    if rows:
        edf = pd.DataFrame(rows)
        st.dataframe(edf.head(500), hide_index=True, width="stretch", height=380,
                     column_config={"Cytat": st.column_config.TextColumn(width="large")})
        if render_csv_gate():
            st.download_button("⬇️ CSV cytatów", data=_csv_safe(edf),
                               file_name="wtp-dowody.csv", mime="text/csv",
                               key="wtp_csv_ev")
