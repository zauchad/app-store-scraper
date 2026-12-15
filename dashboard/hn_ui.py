"""Shared renderer for the Hacker News demand signal (Start + Mikro-nisze)."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.scraper.hn_demand import HNDemand, demand_scan

_LEVEL_ICON = {"wysoki": "🟢", "średni": "🟡", "niski": "⚪"}


@st.cache_data(ttl=86_400, show_spinner=False)
def load_hn(topic: str) -> HNDemand:
    return demand_scan(topic)


def render_hn_demand(topic: str) -> None:
    with st.spinner(f"Przeszukuję Hacker News dla „{topic}”…"):
        res = load_hn(topic)
    if res.error:
        st.warning("Hacker News nie odpowiedział — spróbuj za chwilę.")
        return
    if not (res.ask or res.show or res.demand_comments):
        st.info("Brak wątków na Hacker News — temat poza zainteresowaniem tej "
                "społeczności (typowe dla nisz konsumenckich), co nie znaczy, że "
                "nie ma popytu.")
        return
    a, b, c, d = st.columns(4)
    a.metric("Sygnał", f"{_LEVEL_ICON[res.level]} {res.level}",
             help="Pomocniczy: wątki „Ask HN” × 2 + komentarze z prośbą + premiery "
                  "(maks. 5), ostatnie 2 lata.")
    b.metric("Pytania „Ask HN” (2 lata)", res.ask_recent,
             help=f"Wszystkich: {len(res.ask)}. Tylko wątki o narzędziach/apkach.")
    c.metric("Premiery „Show HN” (2 lata)", res.show_recent,
             help="Ilu indie twórców wypuściło coś podobnego — konkurencja i dowód, "
                  "że temat przyciąga budujących.")
    d.metric("Komentarze z prośbą", res.demand_recent,
             help="„is there an app…”, „I'd pay…”, „alternative to…” w tym samym "
                  "zdaniu co temat.")
    rows = ([{"Typ": "❓ Ask HN", "Wątek": i.title, "Pkt": i.points, "Kom.": i.comments,
              "Data": i.created.date().isoformat(), "Cytat": "", "url": i.url}
             for i in res.ask[:8]]
            + [{"Typ": "💬 komentarz", "Wątek": i.title, "Pkt": None, "Kom.": None,
                "Data": i.created.date().isoformat(), "Cytat": i.snippet, "url": i.url}
               for i in res.demand_comments[:8]]
            + [{"Typ": "🚀 Show HN", "Wątek": i.title, "Pkt": i.points, "Kom.": i.comments,
                "Data": i.created.date().isoformat(), "Cytat": "", "url": i.url}
               for i in res.show[:5]])
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"url": st.column_config.LinkColumn("Link", display_text="↗"),
                                "Cytat": st.column_config.TextColumn("Cytat", width="large")})
    st.caption("Hacker News to głównie ludzie techniczni i indie twórcy: mocny sygnał dla "
               "apek do pracy i produktywności, słaby dla nisz konsumenckich. Autorzy "
               "pytań to dobrzy kandydaci do rozmów walidacyjnych.")
