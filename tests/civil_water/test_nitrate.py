"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

drinking_water_nitrate: expression-basis conversion (as N / as NO3-), pint boundaries, hypothesis invariants,
the verified verdict tables behind ES-ISSUE-0010..0013, and a cross-check of formula constants against cards.
"""

from __future__ import annotations

import pint
import pytest
from hypothesis import given
from hypothesis import strategies as st

from disciplines.civil_water.nitrate import (ARCHETYPE_ID, M_NO2, M_NO3, RATIO_SUM_CONSTANTS, nitrate_as_n,
                                             nitrate_as_no3, nitrite_as_n, ratio_sum_50_3, run)
from es_core._units import Q_, parse_quantity
from es_core.cards import load_cards, rulesets_for

CARDS = load_cards()
RULES = {rs.jurisdiction: rs for rs in rulesets_for(ARCHETYPE_ID, CARDS)}
VERIFIED = sorted(j for j, rs in RULES.items() if rs.verified)
conc = st.floats(min_value=0.0, max_value=200.0, allow_nan=False)


def verdicts(**ov):
    c = run({k: Q_(v, "mg/L") for k, v in ov.items()}, cards=CARDS)
    return {j: v.passes for j, v in c.verdicts.items() if v.verified}


def test_six_verified_tier1_jurisdictions():
    assert VERIFIED == ["CA", "EU", "IN", "JP", "UK", "US"]
    assert {"AU"} == {j for j, rs in RULES.items() if not rs.verified}


def test_molar_masses():
    assert M_NO3 == pytest.approx(62.004)
    assert M_NO2 == pytest.approx(46.005)


def test_example_10_as_n_is_44_27_as_no3():
    """Computed example (no text in the verified set states it): 10 mg/L as N = 44.27 mg/L as NO3-."""
    assert nitrate_as_no3(Q_(10, "mg/L")).magnitude == pytest.approx(44.266, abs=1e-3)


def test_bare_numbers_and_wrong_dimensions_rejected():
    with pytest.raises(TypeError):
        nitrate_as_n(47)
    with pytest.raises(pint.DimensionalityError):
        nitrate_as_n(Q_(47, "mg"))


def test_ratio_sum_constants_match_the_uk_card():
    fc = CARDS["UK-WSWQR-2016-S1"]["formula_constants"]
    for k in ("nitrate", "nitrite"):
        assert parse_quantity(fc[k]) == RATIO_SUM_CONSTANTS[k]


def test_issue_0010_table():
    assert verdicts(nitrate=47) == {"CA": False, "EU": True, "IN": False, "JP": False, "UK": True, "US": False}


def test_issue_0011_table_and_band():
    assert verdicts(nitrate=44.6) == {"CA": True, "EU": True, "IN": True, "JP": False, "UK": True, "US": False}
    band = Q_(45, "mg/L") - nitrate_as_no3(Q_(10, "mg/L"))
    assert band.magnitude == pytest.approx(0.734, abs=1e-3)
    assert all(verdicts(nitrate=44.2).values())


def test_issue_0012_table():
    assert verdicts(nitrate=40, nitrite=0.5) == {"CA": True, "EU": True, "IN": True, "JP": False, "UK": True,
                                                  "US": True}
    assert nitrite_as_n(Q_(0.5, "mg/L")).magnitude == pytest.approx(0.1522, abs=1e-4)


def test_issue_0013_uk_fails_only_on_the_combined_formula():
    c = run({"nitrate": Q_(45, "mg/L"), "nitrite": Q_(0.5, "mg/L")}, cards=CARDS)
    assert [x.bound.label for x in c.verdicts["UK"].failing] == ["reg 4(2)(d) [nitrate]/50 + [nitrite]/3 <= 1"]
    assert c.verdicts["IN"].passes
    assert ratio_sum_50_3(Q_(45, "mg/L"), Q_(0.5, "mg/L")).magnitude == pytest.approx(1.0667, abs=1e-4)


def test_clean_water_passes_everywhere():
    """Each verified rule set is satisfiable (no impossible bounds)."""
    assert all(verdicts(nitrate=0, nitrite=0).values())


@given(c=conc)
def test_round_trip(c):
    assert nitrate_as_no3(nitrate_as_n(Q_(c, "mg/L"))).magnitude == pytest.approx(c, abs=1e-9)


@given(c=conc)
def test_unit_invariance(c):
    """mg/L and g/m**3 are the same concentration; verdicts must not change."""
    a = run({"nitrate": Q_(c, "mg/L")}, cards=CARDS)
    b = run({"nitrate": Q_(c, "g/m**3")}, cards=CARDS)
    assert {j: v.passes for j, v in a.verdicts.items()} == {j: v.passes for j, v in b.verdicts.items()}


@given(n=conc, m=conc, dn=st.floats(0, 50), dm=st.floats(0, 5))
def test_more_contaminant_never_turns_fail_into_pass(n, m, dn, dm):
    lo = run({"nitrate": Q_(n, "mg/L"), "nitrite": Q_(m, "mg/L")}, cards=CARDS)
    hi = run({"nitrate": Q_(n + dn, "mg/L"), "nitrite": Q_(m + dm, "mg/L")}, cards=CARDS)
    for j in VERIFIED:
        if not lo.verdicts[j].passes:
            assert not hi.verdicts[j].passes
