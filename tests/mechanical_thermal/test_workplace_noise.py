"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Workplace noise: both averaging rules are checked against the tables printed in the primary texts, then the
verdict tables behind ES-ISSUE-0030 and 0031.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from disciplines.mechanical_thermal.workplace_noise import NOISE, lex_8h_3db, twa_8h_5db
from es_core._units import Q_
from es_core.cards import load_cards

CARDS = load_cards()
# 29 CFR 1910.95 Table G-16: level (dBA) -> hours
US_G16 = {90: 8, 92: 6, 95: 4, 97: 3, 100: 2, 102: 1.5, 105: 1, 110: 0.5, 115: 0.25}
# SOR/86-304 schedule to s. 7.4: level (dBA) -> hours
CA_SCHEDULE = {87: 8.0, 88: 6.4, 89: 5.0, 90: 4.0, 91: 3.2, 92: 2.5, 93: 2.0, 94: 1.6, 95: 1.3, 96: 1.0, 97: 0.80, 98: 0.64}


def passing(level: float, hours: float) -> set[str]:
    c = NOISE.run({"level": Q_(level, "dBA"), "duration": Q_(hours, "hour")}, cards=CARDS)
    return {j for j, v in c.verdicts.items() if v.passes}


@pytest.mark.parametrize("level,hours", US_G16.items())
def test_five_db_rule_reproduces_table_g16(level, hours):
    """Hours in the table are rounded, so the average is 90 dBA to within 0.1 dB."""
    assert twa_8h_5db(Q_(level, "dBA"), Q_(hours, "hour")).magnitude == pytest.approx(90, abs=0.1)


@pytest.mark.parametrize("level,hours", CA_SCHEDULE.items())
def test_three_db_rule_reproduces_the_canadian_schedule(level, hours):
    assert lex_8h_3db(Q_(level, "dBA"), Q_(hours, "hour")).magnitude == pytest.approx(87, abs=0.15)


def test_full_shift_average_is_the_level_itself():
    for fn in (lex_8h_3db, twa_8h_5db):
        assert fn(Q_(86, "dBA"), Q_(480, "minute")).magnitude == pytest.approx(86)


def test_verdict_tables():
    assert passing(100, 2) == {"US"}
    assert passing(86, 8) == {"CA", "EU", "UK", "US"}
    assert passing(85, 8) == {"AU", "CA", "EU", "UK", "US"}
    assert passing(91, 8) == set()


@settings(max_examples=50, deadline=None)
@given(level=st.floats(70, 115), a=st.floats(0.1, 12), b=st.floats(0.1, 12))
def test_a_shorter_exposure_never_loses_a_pass(level, a, b):
    lo, hi = sorted((a, b))
    assert passing(level, hi) <= passing(level, lo)
