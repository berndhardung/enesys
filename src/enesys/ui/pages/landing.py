"""Landing page — overview of the six paths and the headline finding.

Renders the headline-finding table against WEITER-SO (the status-quo
extrapolation) and a brief explainer of the six paths. All numbers are
computed from the path model at render time, so the page cannot drift
from the model; ``tests/ui/test_landing.py`` guards this.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from functools import lru_cache

import streamlit as st

from enesys.core.path_model import PATH_LABEL, compute_path
from enesys.ui.i18n import load_texts, render_sidebar_lang_toggle
from enesys.version import get_base_version

QP_LANG = "lang"


PATH_IDS = ("ee_gas", "weiterso", "kkw_gas", "ee_h2", "bestand", "kkw_h2")
BASELINE_LABEL = PATH_LABEL["weiterso"]
YEARS = tuple(range(2026, 2056))


@dataclass(frozen=True)
class PathRow:
    label: str
    cost_ct_kwh: float
    co2_mt: float


@lru_cache(maxsize=1)
def headline_rows() -> tuple[PathRow, ...]:
    """Six paths under ``neutral_default``: 30-year mean cost and cumulative
    system-boundary CO₂, cheapest path first."""
    rows = []
    for pid in PATH_IDS:
        results = compute_path(pid, list(YEARS), camp="neutral_default")
        rows.append(
            PathRow(
                label=PATH_LABEL[pid],
                cost_ct_kwh=statistics.mean(r.lcoe_ct_kwh for r in results),
                co2_mt=sum(r.co2_mt + r.co2_external_mt_per_year for r in results),
            )
        )
    return tuple(sorted(rows, key=lambda r: r.cost_ct_kwh))


def _num(value: float, digits: int, lang: str) -> str:
    text = f"{value:,.{digits}f}"
    return text.translate(str.maketrans(",.", ".,")) if lang == "de" else text


def _row(label: str) -> PathRow:
    return next(r for r in headline_rows() if r.label == label)


def _delta_text(row: PathRow, lang: str) -> str:
    base = _row(BASELINE_LABEL)
    if row.label == base.label:
        return "(Vergleichsbasis)" if lang == "de" else "(baseline)"
    diff = round(row.co2_mt) - round(base.co2_mt)
    amount = f"{_num(abs(diff), 0, lang)} Mt"
    pct = f"{abs(diff) / base.co2_mt * 100:.0f} %"
    if diff < 0:
        return f"{'spart' if lang == 'de' else 'saves'} {amount} (−{pct})"
    return f"{amount} {'mehr' if lang == 'de' else 'more'} (+{pct})"


def headline_table(lang: str) -> str:
    """Markdown table of the headline finding."""
    header = (
        [
            "Modell",
            "Kosten (Mittel über 30 Jahre)",
            "Kumuliertes CO₂ (System-Grenze)",
            f"vs {BASELINE_LABEL}",
        ]
        if lang == "de"
        else [
            "Model",
            "Cost (30-year mean)",
            "Cumulative CO₂ (system boundary)",
            f"vs {BASELINE_LABEL}",
        ]
    )
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for row in headline_rows():
        cells = [
            row.label,
            f"{_num(row.cost_ct_kwh, 2, lang)} ct/kWh",
            f"{_num(row.co2_mt, 0, lang)} Mt",
            _delta_text(row, lang),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def headline_text(lang: str) -> str:
    """Reading aid below the table, with numbers from the model."""
    rows = headline_rows()
    best, base = rows[0], _row(BASELINE_LABEL)
    low = min(rows, key=lambda r: r.co2_mt)
    gap = _num(base.cost_ct_kwh - best.cost_ct_kwh, 2, lang)
    if lang == "de":
        return (
            f"**{best.label}** hat im Mittelwert die niedrigsten Kosten und "
            f"{_delta_text(best, lang)} CO₂ gegenüber {base.label}. "
            f"**{low.label}** hat das niedrigste CO₂. {best.label} und "
            f"{base.label} liegen nur {gap} ct/kWh auseinander. Das ist weniger "
            "als die Unsicherheit der Annahmen: Welcher der beiden günstiger "
            "ist, bleibt offen. "
            f"**{base.label}** schreibt den Status quo fort: was geschieht, "
            "wenn keine Entscheidung getroffen wird."
        )
    return (
        f"**{best.label}** has the lowest mean cost and "
        f"{_delta_text(best, lang)} CO₂ versus {base.label}. "
        f"**{low.label}** has the lowest CO₂. {best.label} and {base.label} "
        f"are only {gap} ct/kWh apart. That is less than the uncertainty of "
        "the assumptions, so which of the two is cheaper remains open. "
        f"**{base.label}** extrapolates the "
        "status quo: what happens if no decision is taken."
    )


def _render_paths_matrix(lang: str) -> None:
    """Render the 6-path × 2-axis matrix (base-load × backup)."""
    st.markdown("### " + ("The six paths" if lang == "en" else "Die sechs Pfade"))
    if lang == "en":
        st.markdown(
            "Two independent strategy axes: **base-load technology** "
            "(coal/gas, existing fleet, renewables, renewables + nuclear) "
            "and **backup fuel** (natural gas or hydrogen). The six "
            "pathways below cover the realistic combinations."
        )
        header = ["", "**Backup: Gas**", "**Backup: H₂**"]
        rows = [
            ["**Status quo / inaction**", "WEITER-SO", "—"],
            ["**Existing-fleet emphasis**", "BESTAND", "—"],
            ["**Renewables-only**", "EE-GAS", "EE-H2"],
            ["**Renewables + nuclear**", "KKW-GAS", "KKW-H2"],
        ]
    else:
        st.markdown(
            "Zwei unabhängige Strategie-Achsen: **Grundlast-Technologie** "
            "(Kohle/Gas, Bestand, Erneuerbare, Erneuerbare + Kernkraft) "
            "und **Backup-Brennstoff** (Erdgas oder Wasserstoff). Die sechs "
            "Pfade decken die realistischen Kombinationen ab."
        )
        header = ["", "**Backup: Gas**", "**Backup: H₂**"]
        rows = [
            ["**Status quo / Inaktion**", "WEITER-SO", "—"],
            ["**Bestands-Fokus**", "BESTAND", "—"],
            ["**Nur Erneuerbare**", "EE-GAS", "EE-H2"],
            ["**Erneuerbare + Kernkraft**", "KKW-GAS", "KKW-H2"],
        ]
    lines = ["| " + " | ".join(header) + " |", "|---|---|---|"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    st.markdown("\n".join(lines))


def _render_camps(lang: str) -> None:
    """Render the camp-system explainer."""
    st.markdown("### " + ("The five camps" if lang == "en" else "Die fünf Lager"))
    if lang == "en":
        st.markdown(
            "Each pathway is evaluated under **five parameter camps** — "
            "each camp encodes a coherent worldview about how renewables, "
            "nuclear and fossil bridge technologies will evolve. The same "
            "model, run under different camps, produces different rankings — "
            "that is the symmetric sensitivity this app is built around."
        )
        st.markdown(
            "- **Neutral (Default)** — empirical midpoint, no political bias.\n"
            "- **EE camp** — optimistic on renewables build-out, "
            "  high CO₂ price.\n"
            "- **Nuclear camp** — optimistic on new-build nuclear, "
            "  low nuclear WACC.\n"
            "- **Existing-fleet camp** — pragmatic-conservative, slow "
            "  realisation rates.\n"
            "- **WEITER-SO** — status-quo extrapolation: market-driven, "
            "  no programme."
        )
    else:
        st.markdown(
            "Jeder Pfad wird unter **fünf Annahmen-Lagern** ausgewertet — "
            "jedes Lager kodiert eine in sich konsistente Welt-Anschauung "
            "darüber, wie sich Erneuerbare, Kernkraft und fossile "
            "Brücken-Technologien entwickeln. Dasselbe Modell unter "
            "unterschiedlichen Lagern liefert unterschiedliche Rankings — "
            "das ist die symmetrische Sensitivität, um die das Dashboard "
            "gebaut ist."
        )
        st.markdown(
            "- **Neutral (Default)** — empirische Mitte, keine "
            "  politische Färbung.\n"
            "- **EE-Lager** — optimistisch zum EE-Ausbau, hoher CO₂-Preis.\n"
            "- **Atom-Lager** — optimistisch zum KKW-Neubau, niedrige "
            "  KKW-WACC.\n"
            "- **Bestand-Lager** — pragmatisch-konservativ, gedämpfte "
            "  Realisierungsgrade.\n"
            "- **WEITER-SO** — Status-quo-Fortschreibung: markt-getrieben, "
            "  kein Programm."
        )


def _render_howto(lang: str) -> None:
    """Render a brief usage guide."""
    st.markdown("### " + ("How to use this" if lang == "en" else "So nutzt du das"))
    if lang == "en":
        st.markdown(
            "1. **Charts** — pick an anchor camp on the left and a variant "
            "   camp on the right; six core charts render side by side.\n"
            "2. **Override any slider** in the sidebar to push a single "
            "   assumption away from the variant camp's default — the "
            "   chart caption shows the override inline.\n"
            "3. **Sources** — every default in the model is one click away "
            "   from its primary citation. Slider tooltips deep-link there."
        )
    else:
        st.markdown(
            "1. **Charts** — links ein Anker-Lager wählen, rechts ein "
            "   Vergleichs-Lager; sechs Kern-Charts erscheinen nebeneinander.\n"
            "2. **Slider in der Sidebar überschreiben**, um eine Annahme "
            "   vom Variant-Lager-Default wegzuziehen — die Caption über "
            "   dem Chart zeigt den Override inline.\n"
            "3. **Sources** — jeder Default-Wert ist mit einem Klick mit "
            "   seiner Primärquelle verlinkt. Slider-Tooltips zeigen "
            "   dorthin."
        )


def _render_continue(lang: str) -> None:
    """Render the call-to-action navigation buttons."""
    st.markdown("### " + ("Continue" if lang == "en" else "Weiter"))
    col_charts, col_sources = st.columns(2)
    with col_charts:
        label = "📊 Open the charts" if lang == "en" else "📊 Charts öffnen"
        sub = (
            "Compare two camps side by side. Override any assumption."
            if lang == "en"
            else "Zwei Lager nebeneinander vergleichen. Jede Annahme überschreiben."
        )
        st.markdown(f"#### [{label}](charts?lang={lang})")
        st.markdown(sub)
    with col_sources:
        label = "📚 Browse the sources" if lang == "en" else "📚 Quellen durchsehen"
        sub = (
            "Every default in the model, backed by a primary citation."
            if lang == "en"
            else "Jeder Default im Modell, mit Primärquelle belegt."
        )
        st.markdown(f"#### [{label}](sources?lang={lang})")
        st.markdown(sub)


def render_landing_page() -> None:
    """Render the landing page (entry symbol consumed by st.navigation)."""
    lang = render_sidebar_lang_toggle()
    texts = load_texts(lang)

    title = (
        "enesys — Architecture of Germany's power system"
        if lang == "en"
        else "enesys — Architektur des Energiesystems"
    )
    st.title(title)

    intro_de = (
        "Ein offenes Modell vergleicht **sechs Pfade** für die deutsche "
        "Stromversorgung über 30 Jahre (2026–2055). Jeder Pfad kombiniert "
        "eine Erzeugungs­strategie (Erneuerbare, Kohle/Gas, Kernkraft) mit "
        "einer Backup-Strategie (Erdgas, Wasserstoff)."
    )
    intro_en = (
        "An open model compares **six pathways** for Germany's power supply "
        "over a 30-year horizon (2026–2055). Each pathway combines a "
        "generation strategy (renewables, coal/gas, nuclear) with a backup "
        "strategy (natural gas, hydrogen)."
    )
    st.markdown(intro_en if lang == "en" else intro_de)

    st.markdown("### " + ("Headline finding" if lang == "en" else "Kern­befund"))
    if lang == "en":
        st.markdown(
            "Mean LCOE over 30 years under default assumptions (``neutral_default`` "
            "camp); CO₂ on the **system boundary** — power-sector emissions plus "
            "external sector-coupling emissions from heating and mobility that "
            "remain fossil in WEITER-SO/BESTAND."
        )
    else:
        st.markdown(
            "Mittlere LCOE über 30 Jahre unter Default-Annahmen (Lager "
            "``neutral_default``); CO₂ auf der **System-Grenze** — "
            "Stromsektor-Emissionen plus externe Sektor-Kopplungs-Emissionen "
            "aus Heizung und Mobilität, die in WEITER-SO/BESTAND fossil bleiben."
        )
    st.markdown(headline_table(lang))
    st.markdown(headline_text(lang))

    st.divider()
    _render_paths_matrix(lang)

    st.divider()
    _render_camps(lang)

    st.divider()
    _render_howto(lang)

    st.divider()
    _render_continue(lang)

    st.divider()
    legal_label = "Legal & disclaimer" if lang == "en" else "Rechtliches & Haftung"
    with st.expander(legal_label):
        st.markdown(texts.RECHTLICHES_HAFTUNG_EXPANDER)
    license_label = "MIT License" if lang == "en" else "MIT-Lizenz"
    st.caption(
        f"enesys · {get_base_version()} · {license_label} · "
        f"[GitHub](https://github.com/berndhardung/enesys)"
    )


__all__ = ["render_landing_page"]
