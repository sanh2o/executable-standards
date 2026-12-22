"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

ES-ISSUE-0018 (UGLY, superseded_reference): the CPHEEO 2024 manual sets arsenic at 0.01 mg/L with no relaxation in
Table 7.6 and says the earlier 0.05 mg/L was withdrawn, while its annexed copy of IS 10500:2012 still prints 0.05.

Standalone reproducer: evaluates the same samples against the two clause cards.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from es_core._units import Q_
from es_core.cards import bounds_of
from es_core.comparator import evaluate_bound

BASE = Path(__file__).resolve().parents[2] / "cards/civil_water/IN"
TABLE = yaml.safe_load((BASE / "IN-CPHEEO-2024-A-T7.6x.yaml").read_text())
ANNEX = yaml.safe_load((BASE / "IN-CPHEEO-2024-A-ANN-IS10500-T3-ARSENIC.yaml").read_text())
(T_BOUND,), (A_BOUND,) = bounds_of(TABLE), bounds_of(ANNEX)


def test_both_rows_come_from_the_same_document_and_were_read():
    assert TABLE["source"]["source_id"] == ANNEX["source"]["source_id"] == "IN-CPHEEO-WS-2024-A"
    for card in (TABLE, ANNEX):
        assert card["verification"]["status"] == "verified_primary_text"
    assert "changed from 0.05 to no relaxation" in TABLE["source"]["pinpoint_quote"]


def test_verdicts_contradict_between_10_and_50_micrograms():
    for c in (11, 30, 50):
        assert not evaluate_bound(T_BOUND, Q_(c, "µg/L")).passes
        assert evaluate_bound(A_BOUND, Q_(c, "µg/L")).passes


def test_verdicts_agree_outside_the_gap():
    for c, ok in ((10, True), (51, False)):
        assert evaluate_bound(T_BOUND, Q_(c, "µg/L")).passes is ok
        assert evaluate_bound(A_BOUND, Q_(c, "µg/L")).passes is ok
