"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Truck weight: verdict tables behind ES-ISSUE-0040 and 0041, pound conversion, and the axle-limit sums on the cards.
"""

from __future__ import annotations

import re

import pytest

from disciplines.structural_loads.truck_weight import TRUCK
from es_core._units import Q_
from es_core.cards import load_cards

CARDS = load_cards()
EVERYONE = {"AU", "CA", "EU", "IN", "JP", "UK", "US"}


def passing(gross: float, axle: float, unit: str = "tonne") -> set[str]:
    c = TRUCK.run({"gross_weight": Q_(gross, unit), "drive_axle": Q_(axle, unit)}, cards=CARDS)
    return {j for j, v in c.verdicts.items() if v.passes}


def test_verdict_tables():
    assert passing(40, 11) == {"EU", "IN", "UK"}
    assert passing(35, 9.05) == EVERYONE - {"AU"}
    assert passing(36, 9) == EVERYONE
    assert passing(36.2, 9) == EVERYONE - {"AU", "CA", "JP"}
    assert passing(47, 9) == set()


def test_us_limits_in_pounds_sit_exactly_on_the_boundary():
    assert "US" in passing(80000, 20000, "pound")
    assert "US" not in passing(80001, 20000, "pound")
    assert Q_(80000, "pound").to("tonne").magnitude == pytest.approx(36.287, abs=1e-3)


@pytest.mark.parametrize("cid", ["IN-SO3467E-2018-1", "AU-HVNL-MDL-S1", "CA-COMT-MOU-2026-C1"])
def test_axle_sums_on_the_cards_add_up(cid):
    b = next(b for b in CARDS[cid]["bounds"] if b["param"] == "gross_weight")
    parts = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", b["label"])]
    assert len(parts) == 3 and sum(parts) == pytest.approx(b["value"])
