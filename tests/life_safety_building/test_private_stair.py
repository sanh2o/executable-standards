"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

residential_private_stair: pint boundaries, hypothesis invariants, regression examples and the verified
cross-jurisdiction verdict table. The texts carry no numeric worked examples for stairs, so the "examples"
here are deterministic computations on the archetype, checked by hand in the docstrings.
"""

from __future__ import annotations

import math

import pint
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from disciplines.life_safety_building.private_stair import ARCHETYPE_ID, pitch, run, two_r_plus_g
from es_core._units import Q_
from es_core.cards import is_verified, load_cards, rulesets_for
from es_core.comparator import evaluate

CARDS = load_cards()
RULES = {rs.jurisdiction: rs for rs in rulesets_for(ARCHETYPE_ID, CARDS)}
VERIFIED = sorted(j for j, rs in RULES.items() if rs.verified)

mm = st.floats(min_value=50.0, max_value=500.0, allow_nan=False)


def test_at_least_four_verified_tier1_jurisdictions():
    assert len(VERIFIED) >= 4, VERIFIED
    assert set(VERIFIED) == {"AU", "CA", "IN", "JP", "UK"}


def test_bare_numbers_rejected():
    with pytest.raises(TypeError):
        two_r_plus_g(178, Q_(254, "mm"))
    with pytest.raises(pint.DimensionalityError):
        pitch(Q_(178, "mm"), Q_(1, "second"))


def test_example_178_254():
    """2*178 + 254 = 610 mm; atan(178/254) = 35.02 degrees."""
    c = run()
    assert c.params["two_r_plus_g"] == Q_(610, "mm")
    assert c.params["pitch"].to("degree").magnitude == pytest.approx(35.02, abs=0.01)


def test_verdict_table_178_254():
    c = run()
    got = {j: v.passes for j, v in c.verdicts.items() if v.verified}
    assert got == {"AU": True, "CA": False, "IN": True, "JP": True, "UK": True}
    (fail,) = c.verdicts["CA"].failing
    assert fail.bound.card_id == "CA-NBC-2020-9.8.4.2" and fail.margin == Q_(-1, "mm")


def test_verdict_table_japanese_dwelling_stair_220_200():
    c = run({"riser": Q_(220, "mm"), "going": Q_(200, "mm")})
    got = {j: v.passes for j, v in c.verdicts.items() if v.verified}
    assert got == {"AU": False, "CA": False, "IN": False, "JP": True, "UK": False}


def test_imperial_input_gives_same_verdicts():
    a = run()
    b = run({"riser": Q_(178 / 25.4, "inch"), "going": Q_(10, "inch")})
    assert {j: v.passes for j, v in a.verdicts.items()} == {j: v.passes for j, v in b.verdicts.items()}


def test_every_verified_ruleset_is_satisfiable():
    """No impossible bounds (an UGLY check): a 1 mm grid search finds a passing stair for each jurisdiction."""
    arch_params = {"risers_per_flight": Q_(10, "dimensionless")}
    for j in VERIFIED:
        found = False
        for r in range(100, 251, 2):
            for g in range(140, 361, 2):
                p = {"riser": Q_(r, "mm"), "going": Q_(g, "mm"), **arch_params}
                p["two_r_plus_g"] = two_r_plus_g(p["riser"], p["going"])
                p["pitch"] = pitch(p["riser"], p["going"])
                if evaluate(RULES[j], p).passes:
                    found = True
                    break
            if found:
                break
        assert found, f"{j}: no stair satisfies all bounds"


def test_uk_corner_cases_need_the_notes():
    """Table 1.1 min/max alone would allow 220/220; the 42 degree note excludes it (pitch 45 degrees)."""
    c = run({"riser": Q_(220, "mm"), "going": Q_(220, "mm")})
    labels = {x.bound.label for x in c.verdicts["UK"].failing}
    assert labels == {"max pitch (note 1)"}


@given(r=mm, g=mm)
def test_two_r_plus_g_unit_invariant(r, g):
    a = two_r_plus_g(Q_(r, "mm"), Q_(g, "mm"))
    b = two_r_plus_g(Q_(r / 25.4, "inch"), Q_(g / 1000, "m"))
    assert b.to("mm").magnitude == pytest.approx(a.magnitude, rel=1e-9)


@given(r=mm, g=mm)
def test_pitch_range_and_monotonicity(r, g):
    p = pitch(Q_(r, "mm"), Q_(g, "mm")).to("degree").magnitude
    assert 0 < p < 90
    assert pitch(Q_(r * 1.01, "mm"), Q_(g, "mm")).to("degree").magnitude > p
    assert pitch(Q_(r, "mm"), Q_(g * 1.01, "mm")).to("degree").magnitude < p
    assert p == pytest.approx(math.degrees(math.atan(r / g)))


@settings(max_examples=200)
@given(r=mm, g=mm, dr=st.floats(0, 40), dg=st.floats(0, 40))
def test_jp_and_in_monotone(r, g, dr, dg):
    """JP and IN only cap the riser and floor the going: a lower riser and a longer going never turn pass into fail."""
    base = run({"riser": Q_(r, "mm"), "going": Q_(g, "mm")}, cards=CARDS)
    moved = run({"riser": Q_(max(r - dr, 1), "mm"), "going": Q_(g + dg, "mm")}, cards=CARDS)
    for j in ("JP", "IN"):
        if base.verdicts[j].passes:
            assert moved.verdicts[j].passes


def test_cards_all_list_the_disclaimer_and_verification():
    for c in CARDS.values():
        if c["discipline"] == "life_safety_building":
            assert c["verification"]["status"] in {"verified_primary_text", "unverified"}
            if c["jurisdiction"] == "US" and "residential_private_stair" in c["archetypes"]:
                assert not is_verified(c)
