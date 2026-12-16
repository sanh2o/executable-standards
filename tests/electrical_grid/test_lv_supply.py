"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

lv_supply_voltage: per-unit arithmetic, pint boundaries, hypothesis invariants, and the verified verdict tables
behind ES-ISSUE-0020..0023. "Worked examples" are the texts' own figures cross-checked against each other
(GB percentages vs Victorian volts; Japan's 101 +/- 6 V).
"""

from __future__ import annotations

import pint
import pytest
from hypothesis import given
from hypothesis import strategies as st

from disciplines.electrical_grid.lv_supply import ARCHETYPE_ID, per_unit, run, volts
from es_core._units import Q_
from es_core.cards import bounds_of, load_cards, rulesets_for

CARDS = load_cards()
RULES = {rs.jurisdiction: rs for rs in rulesets_for(ARCHETYPE_ID, CARDS)}
VERIFIED = sorted(j for j, rs in RULES.items() if rs.verified)
pu = st.floats(min_value=0.5, max_value=1.5, allow_nan=False)


def verdicts(v_pu, f=50):
    c = run({"voltage_pu": Q_(v_pu, "dimensionless"), "system_frequency": Q_(f, "Hz")}, cards=CARDS)
    return {j: v.passes for j, v in c.verdicts.items() if v.verified}


def test_four_verified_tier1_jurisdictions():
    assert VERIFIED == ["AU", "JP", "UK", "US"]
    assert {"CA", "IN"} == {j for j, rs in RULES.items() if not rs.verified}


def test_bare_numbers_rejected():
    with pytest.raises(TypeError):
        per_unit(245, Q_(230, "V"))
    with pytest.raises(pint.DimensionalityError):
        per_unit(Q_(245, "V"), Q_(230, "A"))


def test_gb_percentages_vs_victorian_volts():
    """Text cross-check: GB +10 % / -6 % of 230 V against Victoria's 253 V / 216 V."""
    uk = {b.label: b.limit for b in bounds_of(CARDS["UK-ESQCR-2002-27"])}
    au = {b.label: b.limit for b in bounds_of(CARDS["AU-VIC-EDCOP-20.4"])}
    assert volts(uk["+10 % of declared voltage"], Q_(230, "V")).magnitude == pytest.approx(253.0)
    assert au["253 V (Table 2 note)"] == Q_(253, "V")
    assert volts(uk["-6 % of declared voltage"], Q_(230, "V")).magnitude == pytest.approx(216.2)
    assert au["216 V (Table 2 note)"] == Q_(216, "V")


def test_japan_101_plus_minus_6():
    b = {x.label: x.limit for x in bounds_of(CARDS["JP-EBA-ORD-38"])}
    assert b["101 V + 6 V"] - b["101 V - 6 V"] == Q_(12, "V")
    assert (b["101 V + 6 V"] + b["101 V - 6 V"]) / 2 == Q_(101, "V")


def test_issue_0020_and_0021_frequency():
    assert verdicts(245 / 230, 50) == {"AU": True, "JP": True, "UK": True, "US": False}
    assert verdicts(1.0, 60) == {"AU": False, "JP": True, "UK": False, "US": True}


def test_issue_0022_rounding_band():
    assert verdicts(216.1 / 230)["AU"] is True
    assert verdicts(216.1 / 230)["UK"] is False
    assert verdicts(216.25 / 230)["UK"] is True
    assert verdicts(215.9 / 230)["AU"] is False


def test_issue_0023_upper_tolerance():
    assert verdicts(1.08) == {"AU": True, "JP": False, "UK": True, "US": False}
    assert verdicts(1.07)["JP"] is True


def test_every_verified_ruleset_is_satisfiable():
    """Nominal voltage at each jurisdiction's own frequency passes (no impossible bounds)."""
    assert verdicts(1.0, 50)["UK"] and verdicts(1.0, 50)["AU"] and verdicts(1.0, 50)["JP"]
    assert verdicts(1.0, 60)["US"]


@given(v=pu)
def test_per_unit_round_trip_and_scale_invariance(v):
    nominal = Q_(230, "V")
    assert per_unit(volts(Q_(v, ""), nominal), nominal).magnitude == pytest.approx(v)
    a = per_unit(Q_(v * 230, "V"), nominal).magnitude
    assert per_unit(Q_(v * 230_000, "mV"), Q_(230_000, "mV")).magnitude == pytest.approx(a)


@given(v=pu)
def test_unit_invariance_of_frequency(v):
    a = run({"voltage_pu": Q_(v, ""), "system_frequency": Q_(50, "Hz")}, cards=CARDS)
    b = run({"voltage_pu": Q_(v, ""), "system_frequency": Q_(0.05, "kHz")}, cards=CARDS)
    assert {j: x.passes for j, x in a.verdicts.items()} == {j: x.passes for j, x in b.verdicts.items()}


@given(v=pu)
def test_bands_are_intervals(v):
    """Pass sets are intervals around 1.0 pu: if v passes, every value between 1.0 and v also passes."""
    here = verdicts(v)
    for mid in (1.0 + (v - 1.0) * k for k in (0.25, 0.5, 0.75)):
        there = verdicts(mid)
        for j in ("AU", "JP", "UK"):
            if here[j]:
                assert there[j]
