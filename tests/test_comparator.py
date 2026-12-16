"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Comparator: identical physical inputs across rule sets, unit invariance, boundary handling, and the rule that
buckets come only from reviewed issue records. All limits here are synthetic (jurisdictions AA/BB/CC).
"""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from es_core import DISCLAIMER
from es_core._units import Q_
from es_core.comparator import UNCLASSIFIED, Archetype, Bound, RuleSet, compare, evaluate_bound

STAIR = Archetype(
    id="synthetic_stair",
    discipline="life_safety_building",
    title="Synthetic stair",
    parameters={"riser": Q_(178, "mm"), "going": Q_(254, "mm")},
    dims={"riser": "length", "going": "length"},
    derived={"two_r_plus_g": lambda p: 2 * p["riser"] + p["going"]},
)


def rules():
    return [
        RuleSet("AA", "synthetic_stair", (Bound("riser", "<=", Q_(200, "mm"), "AA-T-1-1"),
                                          Bound("going", ">=", Q_(250, "mm"), "AA-T-1-2"))),
        RuleSet("BB", "synthetic_stair", (Bound("riser", "<=", Q_(170, "mm"), "BB-T-1-1"),)),
        RuleSet("CC", "synthetic_stair", (Bound("two_r_plus_g", "<=", Q_(600, "mm"), "CC-T-1-1"),)),
    ]


def test_verdicts_on_identical_inputs():
    c = compare(STAIR, rules())
    assert c.verdicts["AA"].passes
    assert not c.verdicts["BB"].passes
    assert not c.verdicts["CC"].passes  # 2*178 + 254 = 610 > 600
    assert c.params["two_r_plus_g"] == Q_(610, "mm")


def test_divergences_unclassified_without_issue():
    divs = compare(STAIR, rules()).divergences()
    assert {(d.works_in, d.fails_in) for d in divs} == {("AA", "BB"), ("AA", "CC")}
    assert all(d.bucket == UNCLASSIFIED for d in divs)


def test_divergence_takes_bucket_from_issue_record():
    iss = {"id": "ES-ISSUE-0009", "disclaimer": DISCLAIMER, "archetype": "synthetic_stair",
           "jurisdictions": {"works_in": "AA", "fails_in": ["BB"]}, "bucket": "POLICY_CHOICE"}
    divs = {(d.works_in, d.fails_in): d for d in compare(STAIR, rules()).divergences([iss])}
    assert divs[("AA", "BB")].bucket == "POLICY_CHOICE"
    assert divs[("AA", "BB")].issue_id == "ES-ISSUE-0009"
    assert divs[("AA", "CC")].bucket == UNCLASSIFIED


def test_override_changes_verdict():
    c = compare(STAIR, rules(), overrides={"riser": Q_(165, "mm")})
    assert c.verdicts["BB"].passes


def test_override_rejects_bare_float_and_unknown_param():
    with pytest.raises(TypeError):
        compare(STAIR, rules(), overrides={"riser": 165.0})
    with pytest.raises(KeyError):
        compare(STAIR, rules(), overrides={"nosing": Q_(10, "mm")})


def test_bound_rejects_bare_limit():
    with pytest.raises(TypeError):
        Bound("riser", "<=", 200, "X")


def test_ruleset_for_other_archetype_rejected():
    with pytest.raises(ValueError):
        compare(STAIR, [RuleSet("AA", "other", ())])


def test_missing_parameter_fails_closed():
    c = compare(STAIR, [RuleSet("AA", "synthetic_stair", (Bound("headroom", ">=", Q_(2, "m"), "AA-T-1-3"),))])
    assert not c.verdicts["AA"].passes
    assert c.verdicts["AA"].missing == ("headroom",)


def test_imperial_boundary_is_not_flipped_by_conversion():
    # 7.75 in = 196.85 mm exactly; float round trips must not turn "equal" into "exceeds".
    r = evaluate_bound(Bound("riser", "<=", Q_(7.75, "inch"), "X"), Q_(196.85, "mm"))
    assert r.passes and r.margin.magnitude == 0
    strict = evaluate_bound(Bound("riser", "<", Q_(7.75, "inch"), "X"), Q_(196.85, "mm"))
    assert not strict.passes


lengths = st.floats(min_value=1.0, max_value=2000.0, allow_nan=False)


@given(v=lengths, lim=lengths)
def test_margin_sign_agrees_with_pass(v, lim):
    for op in ("<=", ">="):
        r = evaluate_bound(Bound("x", op, Q_(lim, "mm"), "X"), Q_(v, "mm"))
        assert r.passes == (r.margin.magnitude >= 0)


@given(v=lengths, lim=lengths)
def test_verdict_independent_of_input_unit(v, lim):
    b = Bound("x", "<=", Q_(lim, "mm"), "X")
    assert evaluate_bound(b, Q_(v, "mm")).passes == evaluate_bound(b, Q_(v / 1000, "m")).passes


@given(v=lengths, lim=lengths, shrink=st.floats(min_value=0.0, max_value=1.0))
def test_max_bound_monotonic(v, lim, shrink):
    """If a value passes a maximum, any smaller value passes too."""
    b = Bound("x", "<=", Q_(lim, "mm"), "X")
    if evaluate_bound(b, Q_(v, "mm")).passes:
        assert evaluate_bound(b, Q_(v * shrink, "mm")).passes
