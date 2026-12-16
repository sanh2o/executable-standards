"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Card / issue / source / registry schema rules, including the four-bucket classification rules.
Fixtures use synthetic values; they are not taken from any standard.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from es_core import DISCLAIMER
from es_core.schema import (BUCKETS, validate_card, validate_issue, validate_registry, validate_source)

CARD = {
    "id": "UK-TESTCODE-2099-1.1",
    "disclaimer": DISCLAIMER,
    "discipline": "life_safety_building",
    "jurisdiction": "UK",
    "source": {"source_id": "UK-TEST", "clause": "1.1", "pinpoint_quote": "a short synthetic quote"},
    "kind": "limit",
    "summary": "Synthetic limit used only to test the schema.",
    "inputs": [{"name": "riser", "unit": "mm", "range": [0, 1000]}],
    "outputs": [{"name": "passes", "unit": "dimensionless"}],
    "implementation": "disciplines/x.py::f",
    "tests": ["tests/test_x.py::test_f"],
    "verifiable_claims": ["the limit is a maximum in mm"],
    "non_verifiable_boundaries": ["whether the limit is appropriate"],
    "status": "drafted",
    "archetypes": ["synthetic_stair"],
    "verification": {"status": "verified_primary_text", "checked": "2026-12-16", "method": "read PDF"},
    "bounds": [{"param": "riser", "op": "<=", "value": 200, "unit": "mm"}],
}


def issue(bucket: str, **extra):
    base = {
        "id": "ES-ISSUE-0001",
        "disclaimer": DISCLAIMER,
        "discipline": "life_safety_building",
        "archetype": "synthetic_stair",
        "jurisdictions": {"works_in": "UK", "fails_in": "CA"},
        "bucket": bucket,
        "bucket_code": BUCKETS[bucket],
        "quantitative_delta": "riser limit differs by 20 mm",
        "cards": ["UK-TESTCODE-2099-1.1"],
        "verifiable_claims": ["both limits are maxima in mm"],
        "non_verifiable_boundaries": ["committee reasoning"],
        "neutral_summary": "The two limits differ by 20 mm.",
        "state": "candidate",
    }
    base.update(extra)
    return base


def test_valid_card_passes():
    assert validate_card(CARD, jurisdictions={"UK"}) == []


@pytest.mark.parametrize("field", ["verifiable_claims", "non_verifiable_boundaries", "disclaimer", "tests"])
def test_card_requires_field(field):
    c = copy.deepcopy(CARD)
    del c[field]
    assert any(field in e for e in validate_card(c))


@pytest.mark.parametrize("field", ["verifiable_claims", "non_verifiable_boundaries"])
def test_card_rejects_empty_claim_lists(field):
    c = copy.deepcopy(CARD)
    c[field] = []
    assert validate_card(c)


def test_card_rejects_altered_disclaimer():
    c = copy.deepcopy(CARD)
    c["disclaimer"] = "Not for design."
    assert any("disclaimer" in e for e in validate_card(c))


def test_card_rejects_long_pinpoint_quote():
    c = copy.deepcopy(CARD)
    c["source"]["pinpoint_quote"] = " ".join(["word"] * 26)
    assert any("pinpoint_quote" in e for e in validate_card(c))


def test_card_rejects_unitless_input():
    c = copy.deepcopy(CARD)
    c["inputs"] = [{"name": "riser"}]
    assert any("unit" in e for e in validate_card(c))


def test_card_rejects_placeholder_jurisdiction():
    c = copy.deepcopy(CARD)
    c["jurisdiction"] = "SG"
    c["id"] = "SG-TESTCODE-2099-1.1"
    assert any("not an active jurisdiction" in e for e in validate_card(c))


def test_card_unknown_source_id():
    assert any("source_id" in e for e in validate_card(CARD, sources={"OTHER": {}}))


# ---- buckets ------------------------------------------------------------------------------------------


def test_good_requires_physical_parameter():
    assert any("physical_parameter" in e for e in validate_issue(issue("GOOD")))
    ok = issue("GOOD", physical_parameter={"name": "grid frequency", "values": ["50 Hz", "60 Hz"],
                                           "citation": "card X"})
    assert validate_issue(ok) == []


def test_bad_requires_evidence_status():
    assert any("evidence_status" in e for e in validate_issue(issue("BAD")))
    assert any("evidence_status" in e for e in validate_issue(issue("BAD", evidence_status="probably_lazy")))
    for status in ("documented_historical", "no_physical_basis_found_in_primary_text"):
        assert validate_issue(issue("BAD", evidence_status=status)) == []


def test_evidence_status_only_on_bad():
    assert any("only used with BAD" in e for e in
               validate_issue(issue("GOOD", evidence_status="documented_historical",
                                    physical_parameter={"name": "n", "values": ["1 m"], "citation": "c"})))


def test_ugly_requires_matching_reproducer(tmp_path: Path):
    ugly = issue("UGLY", jurisdictions=["UK"], defect_type="impossible_bounds")
    assert any("reproducer" in e for e in validate_issue(ugly))
    ugly["reproducer"] = "tests/issues/test_es_issue_0002.py"
    assert any("match the issue number" in e for e in validate_issue(ugly))
    ugly["reproducer"] = "tests/issues/test_es_issue_0001.py"
    assert any("does not exist" in e for e in validate_issue(ugly, project_root=tmp_path))
    (tmp_path / "tests" / "issues").mkdir(parents=True)
    (tmp_path / "tests" / "issues" / "test_es_issue_0001.py").write_text("def test_x():\n    assert True\n")
    assert validate_issue(ugly, project_root=tmp_path) == []


def test_ugly_requires_defect_type():
    ugly = issue("UGLY", jurisdictions=["UK"], reproducer="tests/issues/test_es_issue_0001.py")
    assert any("defect_type" in e for e in validate_issue(ugly))


def test_policy_choice_states_delta_only():
    assert validate_issue(issue("POLICY_CHOICE")) == []
    assert any("POLICY_CHOICE" in e for e in validate_issue(issue("POLICY_CHOICE", reproducer="x")))
    assert any("quantitative_delta" in e for e in validate_issue(issue("POLICY_CHOICE", quantitative_delta=" ")))


def test_bucket_must_be_one_of_four():
    bad = issue("GOOD")
    bad["bucket"] = "MEH"
    assert any("exactly one of" in e for e in validate_issue(bad))


def test_bucket_code_must_match():
    bad = issue("POLICY_CHOICE")
    bad["bucket_code"] = BUCKETS["BAD"]
    assert any("bucket_code" in e for e in validate_issue(bad))


def test_unknown_card_reference():
    assert any("unknown card" in e for e in validate_issue(issue("POLICY_CHOICE"), card_ids=set()))


# ---- sources & registry -------------------------------------------------------------------------------

SRC = {
    "id": "UK-TEST", "jurisdiction": "UK", "discipline": "civil_water", "title": "t", "issuer": "i",
    "url": "https://example.org/x", "access": "open_licence", "licence_note": "OGL", "store": "hash_only",
    "sha256": None, "checked": "2026-12-16", "http_status": "200",
}


def test_source_valid():
    assert validate_source(SRC) == []


def test_paywalled_source_must_not_be_stored():
    s = dict(SRC, access="paywalled")
    assert any("store: never" in e for e in validate_source(s))
    s = dict(SRC, access="paywalled", store="never", sha256="a" * 64)
    assert any("sha256 must be null" in e for e in validate_source(s))


def test_source_requires_https_and_hex_hash():
    assert validate_source(dict(SRC, url="http://example.org"))
    assert validate_source(dict(SRC, sha256="XYZ"))


def test_registry_rejects_overlap_and_missing_tier1():
    reg = {"disclaimer": DISCLAIMER, "tier_1_active": {"US": {"name": "x", "context": {}, "disciplines": {}}},
           "community_placeholders": {"US": {"status": "community_placeholder", "stub": "p"}}}
    errs = validate_registry(reg)
    assert any("tier_1_active must be exactly" in e for e in errs)
    assert any("both active and placeholder" in e for e in errs)


def test_registry_rejects_non_string_code():
    # YAML 1.1 reads an unquoted NO (Norway) as boolean false.
    reg = {"disclaimer": DISCLAIMER, "tier_1_active": {}, "community_placeholders": {False: {}}}
    assert any("country code" in e for e in validate_registry(reg))


def test_card_verification_required_and_checked():
    c = copy.deepcopy(CARD)
    c["verification"] = {"status": "probably", "checked": "2026-12-16", "method": "x"}
    assert any("verification.status" in e for e in validate_card(c, jurisdictions={"UK"}))
    c["verification"] = {"status": "unverified", "checked": "yesterday", "method": ""}
    errs = validate_card(c, jurisdictions={"UK"})
    assert any("checked" in e for e in errs) and any("method" in e for e in errs)


@pytest.mark.parametrize("bound,needle", [
    ({"param": "riser", "op": "=<", "value": 1, "unit": "mm"}, "op"),
    ({"param": "riser", "op": "<=", "value": "200 mm", "unit": "mm"}, "number"),
    ({"param": "riser", "op": "<=", "value": 200, "unit": ""}, "unit"),
    ({"param": "riser", "op": "<="}, "needs"),
])
def test_card_bounds_rules(bound, needle):
    c = copy.deepcopy(CARD)
    c["bounds"] = [bound]
    assert any(needle in e for e in validate_card(c, jurisdictions={"UK"}))


def test_non_candidate_issue_needs_verified_cards():
    iss = issue("POLICY_CHOICE", state="agent_verified")
    assert validate_issue(iss, card_verification={"UK-TESTCODE-2099-1.1": "verified_primary_text"}) == []
    errs = validate_issue(iss, card_verification={"UK-TESTCODE-2099-1.1": "unverified"})
    assert any("verified in the primary text" in e for e in errs)
    assert validate_issue(issue("POLICY_CHOICE"), card_verification={"UK-TESTCODE-2099-1.1": "unverified"}) == []
