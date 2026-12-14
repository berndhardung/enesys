"""Kernkraft-Lager auf dem Niveau des EDF-EPR2-Serienplans (erstes Werk 2038)."""

from __future__ import annotations

from enesys.core.camp_ranges import CAMP_RANGES
from enesys.core.inventories import tech_inventory as ti


def test_erstes_werk_im_kernkraft_lager_2038() -> None:
    assert ti.kkw_epr_startjahr("atom_optimistic") == 2038


def test_realgrad_tabellen_gleich() -> None:
    sensi = CAMP_RANGES["nuclear_realization_rate"]
    for lager, grad in ti.KKW_REALIZATION_BY_CAMP.items():
        assert sensi[lager] == grad, lager
