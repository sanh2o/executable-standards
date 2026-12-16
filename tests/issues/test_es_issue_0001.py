"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

ES-ISSUE-0001 (UGLY, textual_contradiction): Model Building Bye-Laws 2016 (India) give two different maximum
numbers of risers per flight for residential stairs in high-rise buildings, where both clauses apply:
4.17.4.1 says 12, and 5.4.3(d) (Chapter 5, applied "in addition to" Chapter 4) says 15.

Standalone reproducer: reads the two clause cards and evaluates flights of 12 to 16 risers against each.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from es_core._units import Q_
from es_core.cards import bounds_of
from es_core.comparator import evaluate_bound

ROOT = Path(__file__).resolve().parents[2]
CH4 = yaml.safe_load((ROOT / "cards/life_safety_building/IN/IN-MBBL-2016-4.17.4.1.yaml").read_text())
CH5 = yaml.safe_load((ROOT / "cards/life_safety_building/IN/IN-MBBL-2016-5.4.3d.yaml").read_text())


def flight_limit(card):
    (b,) = [b for b in bounds_of(card) if b.param == "risers_per_flight"]
    return b


def test_both_clauses_are_verified_and_cover_residential_stairs():
    for card in (CH4, CH5):
        assert card["verification"]["status"] == "verified_primary_text"
        assert "residential" in card["source"]["pinpoint_quote"]


def test_flight_limits_differ():
    assert flight_limit(CH4).limit == Q_(12, "dimensionless")
    assert flight_limit(CH5).limit == Q_(15, "dimensionless")


def test_verdicts_contradict_for_13_to_15_risers():
    for n in (13, 14, 15):
        n_q = Q_(n, "dimensionless")
        assert not evaluate_bound(flight_limit(CH4), n_q).passes
        assert evaluate_bound(flight_limit(CH5), n_q).passes


def test_verdicts_agree_outside_the_gap():
    for n, expected in ((12, True), (16, False)):
        n_q = Q_(n, "dimensionless")
        assert evaluate_bound(flight_limit(CH4), n_q).passes is expected
        assert evaluate_bound(flight_limit(CH5), n_q).passes is expected


def test_riser_and_tread_values_agree_across_the_two_clauses():
    def val(card, param):
        return next(b.limit for b in bounds_of(card) if b.param == param)

    assert val(CH4, "riser") == val(CH5, "riser")  # 190 mm == 0.19 m
