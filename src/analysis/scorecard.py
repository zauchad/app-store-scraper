"""Niche scorecard: five plain-language checks -> one verdict -> next step.

This is the "simple mode" of the platform. It condenses every signal into the
five questions a founder actually asks, each answered green / yellow / red with
one sentence and the number behind it:

  1. Do people want this?            (demand: rating volume of top apps)
  2. Does anyone already make money? (grossing share + competitors selling IAP)
  3. Are paying users unhappy?       (money-pain reviews + 1-2 star share)
  4. Can a small player get in?      (contestability: giants / fortresses)
  5. Would paid ads pay back?        (1-yr revenue per install vs Apple Ads CPI)

Thresholds are explicit constants so the verdict is auditable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from src.analysis.benchmarks import UnitEconomics
from src.analysis.pricing import CategoryPricing

GREEN, YELLOW, RED, GREY = "green", "yellow", "red", "grey"
_POINTS = {GREEN: 2, YELLOW: 1, RED: 0, GREY: 1}

# Thresholds (green, yellow)
DEMAND_T = (0.60, 0.35)
GROSSING_T = (0.45, 0.25)       # share of tracked apps in top-grossing
IAP_T = (0.60, 0.35)            # share of tracked apps selling IAP
PAIN_T = (0.12, 0.07)           # share of reviews with money pain
LOWSTAR_T = (0.08, 0.04)        # share of ALL ratings that are 1-2 stars
CONTEST_T = (0.35, 0.20)
ECON_T = (1.0, 0.5)             # 1-yr revenue per install / CPI


@dataclass
class Check:
    key: str
    question: str
    status: str
    headline: str          # one short answer, e.g. "Tak — 64% apek zarabia"
    detail: str            # the number behind it + what it means


@dataclass
class Scorecard:
    category: str
    checks: List[Check]
    score: int             # 0..10
    verdict: str           # "TESTUJ" | "OSTROŻNIE" | "ODPUŚĆ"
    verdict_text: str
    price_yearly: Optional[float]
    price_monthly: Optional[float]
    price_note: str
    blockers: List[str] = field(default_factory=list)


def _band(value: Optional[float], t: tuple) -> str:
    if value is None:
        return GREY
    return GREEN if value >= t[0] else YELLOW if value >= t[1] else RED


def _pct(x: Optional[float]) -> str:
    return f"{x * 100:.0f}%" if x is not None else "b/d"


def _usd(x: Optional[float]) -> str:
    return f"${x:,.2f}".replace(".00", "") if x else "b/d"


def _round_price(x: float) -> float:
    """Psychological price ending .99 (e.g. 37.2 -> 36.99, 8.4 -> 7.99)."""
    if x <= 1:
        return 0.99
    return float(int(x)) - 0.01


def suggest_price(pricing: CategoryPricing, econ: UnitEconomics,
                  accepted_monthly: Optional[float] = None) -> tuple:
    """Yearly + monthly price suggestion anchored on the market.

    Yearly = median of (category benchmark yearly price, competitors' median top
    price when it looks like a yearly plan, $15-200). Monthly ~= yearly / 4.35
    (RevenueCat medians: $34.80/yr vs $8/mo). Capped below what reviewers call
    too expensive when that is known.
    """
    anchors = [econ.yearly_price]
    if pricing.top_price_median and 15 <= pricing.top_price_median <= 200:
        anchors.append(pricing.top_price_median)
    yearly = sum(anchors) / len(anchors)
    monthly = yearly / 4.35
    if accepted_monthly and monthly > accepted_monthly:
        monthly = accepted_monthly
    note_parts = [f"rynek: mediana planu rocznego w kategorii {_usd(econ.yearly_price)}"]
    if pricing.top_price_median:
        note_parts.append(f"konkurenci: najtańszy plan {_usd(pricing.entry_price_median)}, "
                          f"najdroższy {_usd(pricing.top_price_median)} (mediany)")
    if accepted_monthly:
        note_parts.append(f"recenzje: spokojnie płacą ~{_usd(accepted_monthly)}/mies.")
    return _round_price(yearly), _round_price(monthly), "; ".join(note_parts)


def build_scorecard(
    category: str,
    demand: Optional[float],
    median_ratings: Optional[int],
    grossing_share: Optional[float],
    contestability: Optional[float],
    mega: int,
    strong: int,
    money_pain_share: Optional[float],
    unmet_share: Optional[float],
    pricing: CategoryPricing,
    econ: UnitEconomics,
    accepted_monthly: Optional[float] = None,
) -> Scorecard:
    checks: List[Check] = []

    # 1. demand
    st = _band(demand, DEMAND_T)
    checks.append(Check(
        "demand", "Czy ludzie tego chcą?", st,
        {GREEN: "Tak, duży popyt", YELLOW: "Umiarkowany popyt", RED: "Mały popyt",
         GREY: "Brak danych"}[st],
        f"Typowa apka w top ma ~{int(median_ratings or 0):,} ocen (to ok. 30–100× tyle "
        "instalacji).".replace(",", " "),
    ))

    # 2. money proof: best of grossing share / IAP share
    s_gross = _band(grossing_share, GROSSING_T)
    s_iap = _band(pricing.iap_share, IAP_T) if pricing.has_data else GREY
    st = max((s_gross, s_iap), key=lambda s: _POINTS[s] if s != GREY else -1)
    if s_gross == GREY and s_iap == GREY:
        st = GREY
    detail = f"{_pct(grossing_share)} śledzonych apek jest w rankingu przychodów"
    if pricing.has_data:
        detail += (f"; {_pct(pricing.iap_share)} sprzedaje coś w apce, typowo od "
                   f"{_usd(pricing.entry_price_median)} do {_usd(pricing.top_price_median)}")
    checks.append(Check(
        "money", "Czy ktoś już na tym zarabia?", st,
        {GREEN: "Tak, ludzie tu płacą", YELLOW: "Częściowo", RED: "Rzadko ktoś płaci",
         GREY: "Brak danych"}[st], detail + "."))

    # 3. pain (money pain in reviews OR broad dissatisfaction in ratings)
    s_pain = _band(money_pain_share, PAIN_T)
    s_low = _band(pricing.low_star_median, LOWSTAR_T) if pricing.has_data else GREY
    cands = [s for s in (s_pain, s_low) if s != GREY]
    st = max(cands, key=lambda s: _POINTS[s]) if cands else GREY
    detail = f"{_pct(money_pain_share)} recenzji narzeka na cenę/rozliczenia/paywall"
    if pricing.low_star_median is not None:
        detail += f"; {_pct(pricing.low_star_median)} wszystkich ocen to 1–2★ (mediana)"
    if unmet_share:
        detail += f"; {_pct(unmet_share)} prosi o funkcje lub odchodzi"
    checks.append(Check(
        "pain", "Czy płacący są niezadowoleni?", st,
        {GREEN: "Tak — jest kogo przejąć", YELLOW: "Trochę", RED: "Raczej zadowoleni",
         GREY: "Brak danych"}[st], detail + "."))

    # 4. contestability (giants override)
    st = _band(contestability, CONTEST_T)
    if mega >= 2:
        st = RED
    checks.append(Check(
        "entry", "Czy mały gracz może wejść?", st,
        {GREEN: "Tak", YELLOW: "Trudno, ale możliwe", RED: "Rynek gigantów",
         GREY: "Brak danych"}[st],
        f"{mega} gigantów (>3 mln ocen), {strong} mocnych graczy w top."
        + ("" if st == GREEN else " Szukaj wąskiej mikro-niszy (menu Zaawansowane).")))

    # 5. unit economics
    st = _band(econ.ratio, ECON_T)
    fb = (" (średnia rynkowa — brak danych dla kategorii)"
          if {"asa_cpi", "rpi_y1"} & set(econ.fallback_fields) else "")
    checks.append(Check(
        "ads", "Czy płatna reklama się zwraca?", st,
        {GREEN: "Tak", YELLOW: "Na granicy", RED: "Nie — potrzebny ruch organiczny",
         GREY: "Brak danych"}[st],
        f"Instalacja z Apple Ads kosztuje ~{_usd(econ.cpi)}, typowa apka zarabia "
        f"~{_usd(econ.rpi_y1)} na instalacji w 1. roku{fb}."))

    score = sum(_POINTS[c.status] for c in checks)
    by_key = {c.key: c for c in checks}
    blockers = [c.question for c in checks if c.status == RED and c.key in ("money", "demand")]
    if blockers:
        verdict = "ODPUŚĆ"
        text = "Kluczowy warunek nie jest spełniony: " + ", ".join(blockers).lower()
    elif score >= 7:
        verdict = "TESTUJ"
        text = "Warto sprawdzić płatnym testem (krok 2–4 poniżej) — zanim cokolwiek zbudujesz."
    elif score >= 4:
        verdict = "OSTROŻNIE"
        text = ("Sygnały mieszane. Szukaj węższej mikro-niszy w tej kategorii albo "
                "zacznij od tanich kroków walidacji.")
    else:
        verdict = "ODPUŚĆ"
        text = "Za mało sygnałów, że da się tu zarobić jako mały gracz."
    if by_key["entry"].status == RED and verdict == "TESTUJ":
        verdict = "OSTROŻNIE"
        text = "Popyt i pieniądze są, ale kategoria należy do gigantów — wejdź mikro-niszą."

    yearly, monthly, note = suggest_price(pricing, econ, accepted_monthly)
    return Scorecard(category=category, checks=checks, score=score, verdict=verdict,
                     verdict_text=text, price_yearly=yearly, price_monthly=monthly,
                     price_note=note, blockers=blockers)


# --------------------------------------------------------------------------- #
#  Validation ladder (cheapest -> most expensive; each "go" unlocks the next)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LadderStep:
    n: int
    title: str
    cost: str
    time: str
    how: str
    go: str
    trap: str


LADDER: List[LadderStep] = [
    LadderStep(1, "Analiza zza biurka (ta strona)", "0 zł", "1 dzień",
               "Sprawdź, czy konkurenci mają płacących użytkowników i czy są niezadowoleni.",
               "Ktoś już zarabia (ranking przychodów, ceny w apce) i jest kogo przejąć.",
               "Kategoria to za szeroko — zawęź do konkretnej frazy w Mikro-niszach."),
    LadderStep(2, "Rozmowy z ludźmi z problemem", "0 zł", "1–2 tyg.",
               "10+ rozmów (Reddit, grupy FB, Discord). Pytaj o przeszłość: co dziś "
               "używają, ile płacą, co ich wkurza — nie „czy kupiłbyś?”.",
               "10+ obcych osób potwierdza ból z własnego doświadczenia; część już płaci "
               "za obejście problemu lub sama prosi o dostęp.",
               "Komplementy i „kupiłbym” to nie dowód. Liczy się czas, pieniądze lub kolejny krok."),
    LadderStep(3, "Landing z ceną (fake door)", "~80–2 000 zł", "1–2 tyg.",
               "Strona (Carrd ~$19/rok) z konkretną ceną i przyciskiem „Kup”; ruch z reklam "
               "Meta/Google ($200–500). Mierz kliknięcia w cenę, nie tylko maile.",
               "≥200 obcych odwiedzin; ≥5% zostawia e-mail i wyraźna część klika przycisk z ceną.",
               "Lista oczekujących bez ceny niczego nie dowodzi (płaci tylko 2–12% zapisanych)."),
    LadderStep(4, "Przedsprzedaż / oferta założycielska", "prowizja ~5%", "2–4 tyg.",
               "Lemon Squeezy lub Stripe Payment Link — np. dożywotni dostęp lub rok w "
               "promocji, z gwarancją zwrotu, jeśli apka nie powstanie.",
               "≥30–50 płacących obcych albo ≥10% zaangażowanej listy płaci.",
               "Roczne przedpłaty ukrywają rezygnacje (~72% rocznych subskrybentów odchodzi w 1. roku)."),
    LadderStep(5, "Minimalna apka + twardy paywall + Apple Ads", "~1 200–5 000 zł", "2–4 tyg.",
               "Najprostsza wersja z płatnością od razu; Apple Ads na 3–5 głównych fraz.",
               "Koszt instalacji ≤ mediana kategorii; ≥5% pobrań płaci (mediana twardego "
               "paywalla ~10,7%); przychód roczny ≥ 3× koszt instalacji.",
               "Nie porównuj freemium (mediana 2,1%) z twardym paywallem (10,7%). "
               "Testy A/B cen dopiero od ~1 000 instalacji/mies."),
]
