"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Lead, arsenic, fluoride and PFOS: verdict tables behind ES-ISSUE-0014..0018, unit scale, and monotonicity.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from disciplines.civil_water.contaminants import ARSENIC, FLUORIDE, LEAD, PFOS
from es_core._units import Q_
from es_core.cards import load_cards

CARDS = load_cards()
TOPICS = {"lead": (LEAD, "µg/L"), "arsenic": (ARSENIC, "µg/L"), "fluoride": (FLUORIDE, "mg/L"), "pfos": (PFOS, "ng/L")}


def passing(name: str, value: float, unit: str | None = None) -> set[str]:
    topic, u = TOPICS[name]
    return {j for j, v in topic.run({name: Q_(value, unit or u)}, cards=CARDS).verdicts.items() if v.passes}


@pytest.mark.parametrize("name,value,expected", [
    ("lead", 7, {"EU", "IN", "JP", "UK"}), ("lead", 5, {"CA", "EU", "IN", "JP", "UK"}), ("lead", 10.1, set()),
    ("arsenic", 10, {"CA", "EU", "IN", "JP", "UK", "US"}), ("arsenic", 10.1, set()),
    ("fluoride", 0.8, {"CA", "EU", "IN", "JP", "UK", "US"}), ("fluoride", 1.2, {"CA", "EU", "IN", "UK", "US"}),
    ("fluoride", 2, {"US"}), ("pfos", 4, {"CA", "EU", "JP", "US"}), ("pfos", 20, {"CA", "EU", "JP"}),
    ("pfos", 40, {"EU", "JP"}), ("pfos", 80, {"EU"}),
])
def test_verdicts(name, value, expected):
    assert passing(name, value) == expected


def test_same_sample_in_other_units_gives_the_same_verdict():
    assert passing("pfos", 0.000004, "mg/L") == passing("pfos", 4)
    assert passing("lead", 0.01, "mg/L") == passing("lead", 10)


@settings(max_examples=60, deadline=None)
@given(name=st.sampled_from(sorted(TOPICS)), a=st.floats(0, 200), b=st.floats(0, 200))
def test_cleaner_water_never_loses_a_pass(name, a, b):
    lo, hi = sorted((a, b))
    assert passing(name, hi) <= passing(name, lo)


def test_annexed_arsenic_row_is_not_part_of_the_indian_rule_set():
    v = ARSENIC.run(cards=CARDS).verdicts["IN"]
    assert [c.bound.card_id for c in v.checks] == ["IN-CPHEEO-2024-A-T7.6x"]
