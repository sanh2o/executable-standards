"""Tests for formal Z3 SMT contradiction & feasibility prover."""
from __future__ import annotations

import pytest

pytest.importorskip("z3")

from es_core.smt_prover import ARCHETYPE_SPECS, prove_global_intersection, prove_pairwise_matrix, run_full_smt_audit


def test_global_intersections_and_unsat_core() -> None:
    stair = prove_global_intersection("residential_private_stair")
    assert stair["status"] == "SAT"
    assert stair["feasible_intervals"]["riser"]["min"] <= stair["feasible_intervals"]["riser"]["max"]
    assert stair["feasible_intervals"]["going"]["min"] <= stair["feasible_intervals"]["going"]["max"]

    water = prove_global_intersection("drinking_water_nitrate")
    assert water["status"] == "SAT"
    assert water["feasible_intervals"]["nitrate"]["min"] == 0.0
    assert water["feasible_intervals"]["nitrate"]["max"] < 50.0

    # LV supply MUST be UNSAT because 50 Hz (AU/UK) conflicts with 60 Hz (US)
    lv = prove_global_intersection("lv_supply_voltage")
    assert lv["status"] == "UNSAT"
    assert "US" in lv["unsat_core"]
    assert any(j in lv["unsat_core"] for j in ("AU", "UK"))


def test_pairwise_witnesses_agree_with_comparator() -> None:
    for aid in ARCHETYPE_SPECS:
        pw = prove_pairwise_matrix(aid)
        assert pw["total_pairs"] > 0
        assert pw["verified_witnesses"] == pw["sat_pairs"], f"Unverified witness in {aid}"


def test_full_audit_structure() -> None:
    report = run_full_smt_audit()
    assert len(report["archetypes"]) == 13
    assert set(report["archetypes"]) == set(ARCHETYPE_SPECS)
