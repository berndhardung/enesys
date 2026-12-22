"""Übersichtsseite: Zahlen kommen aus dem Modell, nicht aus dem Quelltext."""

import importlib
import re
import statistics
from pathlib import Path

import pytest

from enesys.core.path_model import PATH_LABEL, compute_path

pytest.importorskip("streamlit")
landing = importlib.import_module("enesys.ui.pages.landing")

YEARS = list(range(2026, 2056))


def test_tabelle_zeigt_modellwerte():
    table = {"de": landing.headline_table("de"), "en": landing.headline_table("en")}
    for pid in landing.PATH_IDS:
        results = compute_path(pid, YEARS, camp="neutral_default")
        ct = f"{statistics.mean(r.lcoe_ct_kwh for r in results):.2f}"
        mt = f"{sum(r.co2_mt + r.co2_external_mt_per_year for r in results):,.0f}"
        assert f"| {PATH_LABEL[pid]} | {ct} ct/kWh | {mt} Mt |" in table["en"]
        de = f"| {PATH_LABEL[pid]} | {ct.replace('.', ',')} ct/kWh | {mt.replace(',', '.')} Mt |"
        assert de in table["de"]


def test_reihenfolge_und_vergleichsbasis():
    rows = landing.headline_rows()
    assert len(rows) == 6
    assert [r.cost_ct_kwh for r in rows] == sorted(r.cost_ct_kwh for r in rows)
    assert landing.headline_table("de").count("(Vergleichsbasis)") == 1
    assert landing.headline_table("en").count("(baseline)") == 1


def test_keine_eingetippten_ergebnisse():
    source = Path(landing.__file__).read_text(encoding="utf-8")
    assert not re.search(r"\b1[5-9][.,]\d{2}\b", source), "Ergebniszahl im Quelltext"


def test_app_laeuft_in_beiden_sprachen():
    from streamlit.testing.v1 import AppTest

    app = Path(__file__).resolve().parents[2] / "app" / "streamlit_app.py"
    for lang, text in (("de", "Vergleichsbasis"), ("en", "baseline")):
        at = AppTest.from_file(str(app), default_timeout=60)
        at.query_params["lang"] = lang
        at.run()
        assert not at.exception
        assert any(text in m.value for m in at.markdown)
