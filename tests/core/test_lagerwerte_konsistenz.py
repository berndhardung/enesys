"""Lagerwerte: Pfadrechnung (Inventare) und ``CAMP_RANGES`` driften nicht unbemerkt.

Gleiche Größe, gleiche Einheit → gleicher Wert, außer die Abweichung steht
mit Begründung in ``BEGRUENDETE_ABWEICHUNGEN``.
"""

from enesys.core.camp_ranges import CAMP_RANGES
from enesys.core.inventories import tech_inventory as ti
from enesys.core.realization_belief import CAMP_NEP_WORLD_BELIEF

LAGER = ("neutral_default", "ee_optimistic", "atom_optimistic", "bestand_optimistic")

# (Parameter, Lager): Begründung. Abweichung ist bekannt und gewollt.
BEGRUENDETE_ABWEICHUNGEN = {
    (
        "nuclear_full_load_hours",
        "neutral_default",
    ): "Sensitivität um 6.500 h (ISE-Bandbreite); Pfadrechnung 5.500 h im 80-%-EE-System",
    (
        "nuclear_full_load_hours",
        "bestand_optimistic",
    ): "Bestands-Lager ohne Kernkraft-Position; Sensitivität neutral, Pfadrechnung wie Kernkraft-Lager",
    (
        "wacc_nuclear",
        "bestand_optimistic",
    ): "Bestands-Lager ohne Kernkraft-Position; Sensitivität neutral, Pfadrechnung wie EE-Lager",
}

PAARE = {
    "nep_realization_rate": CAMP_NEP_WORLD_BELIEF,
    "nuclear_realization_rate": ti.KKW_REALIZATION_BY_CAMP,
    "nuclear_full_load_hours": ti._KKW_VLH_LAGER,
    "wacc_nuclear": ti._KKW_WACC_LAGER,
}


def test_gleiche_groessen_stimmen_oder_sind_begruendet():
    """Jede Abweichung zwischen den Tabellen ist begründet, und jede Begründung ist noch nötig."""
    offen, ueberfluessig = [], []
    for param, inventar in PAARE.items():
        for lager in LAGER:
            gleich = abs(float(CAMP_RANGES[param][lager]) - float(inventar[lager])) < 1e-9
            begruendet = (param, lager) in BEGRUENDETE_ABWEICHUNGEN
            if not gleich and not begruendet:
                offen.append(
                    f"{param}/{lager}: CAMP_RANGES {CAMP_RANGES[param][lager]} ≠ Inventar {inventar[lager]}"
                )
            if gleich and begruendet:
                ueberfluessig.append(f"{param}/{lager}")
    assert not offen, "Unbegründete Abweichung:\n" + "\n".join(offen)
    assert not ueberfluessig, "Begründung nicht mehr nötig: " + ", ".join(ueberfluessig)
