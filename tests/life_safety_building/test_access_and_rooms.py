"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Wheelchair ramps, balcony guards, ceilings and doors: verdict tables behind ES-ISSUE-0005..0009 and 0050, and the
interpolation printed in Approved Document K Diagram 2.1.
"""

from __future__ import annotations

import pint
import pytest

from disciplines.life_safety_building.access_ramp import RAMP, adk_required_run_per_rise, run_per_rise
from disciplines.life_safety_building.room_dimensions import CEILING, DOOR, GUARD
from es_core._units import Q_
from es_core.cards import load_cards

CARDS = load_cards()


def passing(topic, **mm) -> set[str]:
    return {j for j, v in topic.run({k: Q_(x, "mm") for k, x in mm.items()}, cards=CARDS).verdicts.items() if v.passes}


@pytest.mark.parametrize("going,n", [(1, 12), (2, 12), (4, 14), (5, 15), (9, 19), (10, 20)])
def test_adk_interpolation_reproduces_the_printed_values(going, n):
    """Diagram 2.1 prints 2, 5 and 10 m; its note prints 1:14 at 4 m and 1:19 at 9 m."""
    assert adk_required_run_per_rise(Q_(going, "m")).magnitude == pytest.approx(n)


def test_ramp_tables():
    assert passing(RAMP, rise=500, going=6000) == {"CA", "IN", "JP", "US"}
    assert passing(RAMP, rise=500, going=5900) == set()
    assert passing(RAMP, rise=500, going=10000) == {"JP", "UK", "US"}
    assert passing(RAMP, rise=400, going=9000) == {"CA", "IN", "JP", "UK", "US"}


def test_no_single_run_suits_every_text_at_500_mm_but_one_does_below_9_over_19():
    everyone = {"CA", "IN", "JP", "UK", "US"}
    assert all(passing(RAMP, rise=500, going=g) != everyone for g in range(2000, 12001, 50))
    assert passing(RAMP, rise=9000 / 19 - 0.1, going=9000) == everyone
    assert passing(RAMP, rise=9000 / 19 + 0.1, going=9000) == everyone - {"UK"}


def test_ramp_rejects_bare_numbers_and_wrong_dimensions():
    with pytest.raises(TypeError):
        run_per_rise(500, Q_(6, "m"))
    with pytest.raises(pint.DimensionalityError):
        run_per_rise(Q_(500, "mm"), Q_(6, "second"))


@pytest.mark.parametrize("mm,expected", [
    (999, set()), (1000, {"AU", "IN"}), (1070, {"AU", "CA", "IN"}), (1100, {"AU", "CA", "IN", "JP", "UK"}),
    (1201, {"AU", "CA", "JP", "UK"})])
def test_guard(mm, expected):
    assert passing(GUARD, guard_height=mm) == expected


@pytest.mark.parametrize("mm,expected", [
    (2099, set()), (2100, {"CA", "JP"}), (2133.6, {"CA", "JP", "US"}), (2400, {"AU", "CA", "JP", "US"}),
    (2750, {"AU", "CA", "IN", "JP", "US"})])
def test_ceiling(mm, expected):
    assert passing(CEILING, ceiling_height=mm) == expected


@pytest.mark.parametrize("mm,expected", [
    (799, set()), (800, {"JP", "UK"}), (812.8, {"JP", "UK", "US"}), (850, {"CA", "JP", "UK", "US"}),
    (900, {"CA", "IN", "JP", "UK", "US"})])
def test_door(mm, expected):
    assert passing(DOOR, clear_width=mm) == expected
