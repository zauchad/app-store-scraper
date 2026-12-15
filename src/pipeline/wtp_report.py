"""Willingness-to-pay report (Markdown) - CLI + niche-report building block.

    python run.py wtp                      # whole store
    python run.py wtp --genre 6013         # one category
    python run.py wtp --top 30 --out x.md

Rendered purely from data already in the DB (no network, no LLM).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.analysis.wtp import SIGNALS, WTPResult, mine_wtp
from src.logging_config import get_logger

logger = get_logger(__name__)


def _usd(x: Optional[float]) -> str:
    return f"${x:,.2f}".replace(".00", "") if x else "—"


def _pct(x: Optional[float]) -> str:
    return f"{x * 100:.0f}%" if x is not None else "—"


def _cell(text: str) -> str:
    return (text or "").replace("|", "/").replace("\n", " ")


def wtp_section(res: WTPResult, top: int = 10, heading: str = "##") -> List[str]:
    """Markdown lines for one WTP result (reused by the niche report)."""
    an = res.anchors
    lines = [
        f"{heading} Kto zapłaci? — gotowość do płacenia ({res.scope})",
        f"Przeanalizowano **{res.n_reviews}** recenzji z {res.n_apps} apek; "
        f"**{_pct(res.any_money_signal / max(res.n_reviews, 1))}** mówi o pieniądzach.",
        "",
        f"- **Płacą bez awantury (mediana):** {_usd(an.accepted_monthly)}/mies. · "
        f"**cena w skargach (mediana):** {_usd(an.resented_monthly)}/mies. · "
        f"wzmianki o cenach tygodniowych: {an.weekly_mentions}",
        "- **Sygnały (na 1 000 recenzji):** " + ", ".join(
            f"{SIGNALS[k]} {1000 * v / max(res.n_reviews, 1):.1f}"
            for k, v in res.signal_totals.items()),
        "",
    ]
    apps = [a for a in res.apps if a.n_reviews >= 20 and not a.is_giant][:top]
    if apps:
        lines += [
            f"{heading}# Najlepsze cele (pieniądze na stole)",
            "| # | Aplikacja | Kategoria | WTP | Gra | Ból pieniężny | Niespełniony popyt "
            "| Płacą $/mies. | Recenzje |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for i, a in enumerate(apps, 1):
            tp = a.top_play
            lines.append(
                f"| {i} | {_cell(a.name)}{' 🔥' if a.fresh_anger else ''} | "
                f"{_cell(a.category or '—')} | {a.wtp_score:.0f} | "
                f"{tp.title if tp else '—'} | {_pct(a.money_pain_share)} | "
                f"{_pct(a.unmet_share)} | {_usd(a.median_monthly_paid)} | {a.n_reviews} |")
        lines.append("")
        for a in apps[:3]:
            tp = a.top_play
            if not tp:
                continue
            lines += [f"**{a.name} — {tp.title}.** {tp.rationale}  ",
                      f"➡️ {tp.action}", ""]
    if res.wishlist:
        lines += [f"{heading}# Lista życzeń (za co zapłacą)"]
        for w in res.wishlist[:10]:
            paid = f", w tym {w.paid}× „zapłacę za”" if w.paid else ""
            lines.append(f"- **{w.phrase}** — {w.reviews} recenzji, {w.apps} apek{paid}. "
                         f"Np. „{w.example}” ({w.example_app})")
        lines.append("")
    intents = res.evidence.get("pay_intent", [])[:6]
    if intents:
        lines += [f"{heading}# Gotowi zapłacić — cytaty"]
        lines += [f"> „{e.snippet}” — *{e.app_name}* ({e.rating or '?'}★)  " for e in intents]
        lines.append("")
    if res.competitors:
        lines += [f"{heading}# Dokąd odchodzą",
                  ", ".join(f"{n} ({c})" for n, c, _ in res.competitors[:12]), ""]
    return lines


def build_wtp_report(genre_id: Optional[int] = None, top: int = 20,
                     country: str = "us") -> str:
    res = mine_wtp(genre_id=genre_id, country=country)
    lines = [
        f"# Raport WTP: {res.scope}",
        f"*Wygenerowano: {datetime.now():%Y-%m-%d %H:%M} · Market Intel*",
        "",
    ]
    if res.n_reviews == 0:
        return "\n".join(lines + ["Brak recenzji w bazie — uruchom `python run.py scan`."])
    if genre_id is None and res.categories:
        lines += [
            "## Kategorie",
            "| Kategoria | WTP | Free→grossing | Ból pieniężny | Płacą $/mies. | "
            "Skargi $/mies. | Najlepszy cel | Dominująca gra |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for c in res.categories:
            lines.append(
                f"| {c.category} | {c.wtp_score:.0f} | {_pct(c.grossing_share)} | "
                f"{_pct(c.money_pain_share)} | {_usd(c.median_monthly_paid)} | "
                f"{_usd(c.median_monthly_complaint)} | {_cell(c.best_app or '—')} | "
                f"{c.dominant_play or '—'} |")
        lines.append("")
    lines += wtp_section(res, top=top)
    lines += ["---", "*Metoda: deterministyczne dopasowanie fraz w pełnym korpusie "
              "recenzji (bez AI), z obsługą negacji; udziały jako dolna granica "
              "przedziału Wilsona. Kwoty znormalizowane do USD/mies.*"]
    return "\n".join(lines)


def run_wtp_report(genre_id: Optional[int] = None, top: int = 20,
                   out: Optional[str] = None, country: str = "us") -> Path:
    md = build_wtp_report(genre_id=genre_id, top=top, country=country)
    path = Path(out) if out else Path("data") / (
        f"wtp_{genre_id or 'all'}_{datetime.now():%Y%m%d}.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md, encoding="utf-8")
    logger.info("WTP report written to %s", path)
    return path
