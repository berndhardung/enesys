"""Bio-Grenze in Strom-Einheiten und Wind-Vollaststunden der Flotte."""

from __future__ import annotations

import pytest

from enesys.core.inventories import FUEL_INVENTORY, TECH_INVENTORY
from enesys.core.inventories import fuel_inventory as fi
from enesys.core.path_model import compute_path


def test_bio_wirkungsgrad_gleich_tech() -> None:
    assert fi._BIO_STROM_WIRKUNGSGRAD == TECH_INVENTORY["bio"].efficiency_el


def test_bio_grenze_traegt_den_bestand() -> None:
    """Grenze in Strom gedacht: Brennstoff × η ≥ Bestand × VLH."""
    bio = TECH_INVENTORY["bio"]
    strom_aus_grenze = (
        FUEL_INVENTORY["bio_strom"].duration_max_twh_per_year(2026, "neutral_default")
        * bio.efficiency_el
    )
    assert strom_aus_grenze == pytest.approx(50.0)
    r = compute_path("weiterso", [2026], camp="neutral_default")[0]
    assert r.dispatch_used["bio"] == pytest.approx(bio.existing_gw_2026 * bio.vlh_normal / 1000)


@pytest.mark.parametrize(
    ("tech", "start", "ziel"),
    [("wind_onshore", 1850.0, 2200.0), ("wind_offshore", 2900.0, 4200.0)],
)
def test_wind_bestand_vlh_repowering(tech: str, start: float, ziel: float) -> None:
    t = TECH_INVENTORY[tech]
    assert t.vlh_bestand is not None
    assert t.vlh_bestand(2026) == pytest.approx(start)
    assert t.vlh_bestand(2051) == pytest.approx(ziel)
    assert t.vlh_bestand(2060) == pytest.approx(ziel)
    assert start < t.vlh_bestand(2038) < ziel


def test_wind_flotte_mischt_bestand_und_zubau() -> None:
    t = TECH_INVENTORY["wind_onshore"]
    bestand = t.decay_curve(2030)
    gw = bestand + 20.0
    erwartet = (bestand * t.vlh_bestand(2030) + 20.0 * t.vlh_normal) / gw
    assert t._vlh_flotte(2030, gw) == pytest.approx(erwartet)
    assert t._vlh_flotte(2030, bestand / 2) == pytest.approx(t.vlh_bestand(2030))


def test_startjahr_wind_auf_bestandsniveau() -> None:
    r = compute_path("weiterso", [2026], camp="neutral_default")[0]
    for tech in ("wind_onshore", "wind_offshore"):
        vlh = r.dispatch_used[tech] / r.capacity_buildup[tech] * 1000
        assert vlh == pytest.approx(TECH_INVENTORY[tech].vlh_bestand(2026), rel=1e-6)


def test_bio_lcoe_in_ise_spanne() -> None:
    """Bio-Strom mit Wärmegutschrift liegt in der ISE-2024-Spanne Biogas."""
    import importlib.util
    from pathlib import Path

    pfad = Path(__file__).resolve().parents[2] / "audit" / "bio_preis.py"
    if not pfad.exists():
        pytest.skip("Auswertungsskript nur im privaten Repo")
    spec = importlib.util.spec_from_file_location("bio_preis_t", pfad)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert 20.2 <= mod.bio_lcoe_ct() <= 32.5
    assert fi._bio_waermegutschrift("neutral_default") == pytest.approx(25.0)
