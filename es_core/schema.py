"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Schemas for clause cards, divergence/issue records, the source registry and the jurisdiction registry.

Validators return a list of human-readable error strings (empty list = valid) so that contributors see every
problem at once. No third-party schema library: the rules are short and read top to bottom.

The four divergence buckets (exactly one per record):

* ``GOOD``  / ``physical_context_grounded``  — divergence explained by a cited physical/climatic/grid/hazard parameter.
* ``BAD``   / ``path_dependent_unharmonized`` — same physical regime, differing by convention; needs ``evidence_status``.
* ``UGLY``  / ``deterministic_defect``        — a machine-verifiable defect inside one text; needs a pytest reproducer.
* ``POLICY_CHOICE`` / ``value_tradeoff_unverifiable`` — risk-tolerance or return-period choice; delta stated, no verdict.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

from es_core import DISCIPLINES, DISCLAIMER

MAX_PINPOINT_WORDS = 25
MAX_SUMMARY_WORDS = 60
MAX_NEUTRAL_SUMMARY_WORDS = 80

BUCKETS: dict[str, str] = {
    "GOOD": "physical_context_grounded",
    "BAD": "path_dependent_unharmonized",
    "UGLY": "deterministic_defect",
    "POLICY_CHOICE": "value_tradeoff_unverifiable",
}
BAD_EVIDENCE_STATUSES = {"documented_historical", "no_physical_basis_found_in_primary_text"}
UGLY_DEFECT_TYPES = {
    "unit_mismatch",
    "dimensional_error",
    "formula_table_mismatch",
    "worked_example_mismatch",
    "impossible_bounds",
    "broken_cross_ref",
    "circular_cross_ref",
    "superseded_reference",
    "textual_contradiction",
}
CARD_KINDS = {"limit", "formula", "table", "procedure", "definition", "requirement", "cross_ref"}
CARD_STATUSES = {"drafted", "implemented", "tested", "reviewed", "issue_found"}
ISSUE_STATES = {"candidate", "agent_verified", "human_reviewed", "published", "reported", "resolved"}
# verified_primary_text: the agent read the clause in the primary text itself (file hashed or URL fetched).
# unverified: value known only from a secondary route (search summary, agent summary, memory); shown in the
# comparator but never used in a finding.
VERIFICATION_STATUSES = {"verified_primary_text", "unverified"}
BOUND_OPS = {"<=", ">=", "<", ">"}
ACCESS_CLASSES = {
    "public_domain",  # e.g. US federal works (17 USC 105), statutes in jurisdictions that exclude them from copyright
    "open_licence",  # OGL, CC BY, EU reuse decision, Japan government standard terms
    "free_to_read",  # readable free of charge, redistribution not licensed
    "registration_required",  # free after sign-up, redistribution not licensed
    "paywalled",  # sale/subscription only: never stored, never quoted beyond facts
}
STORE_POLICIES = {"hash_only", "never"}
TIER1_CODES = ("US", "CA", "IN", "UK", "EU", "JP", "AU")

CARD_ID_RE = re.compile(r"^[A-Z]{2}-[A-Z0-9]+(?:-[A-Z0-9]+)*-[A-Za-z0-9.()_]+$")
ISSUE_ID_RE = re.compile(r"^ES-ISSUE-(\d{4})$")
SOURCE_ID_RE = re.compile(r"^[A-Z]{2}-[A-Z0-9][A-Z0-9-]*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REPRODUCER_RE = re.compile(r"^tests/issues/test_es_issue_(\d{4})\.py$")

CARD_REQUIRED = (
    "id",
    "disclaimer",
    "discipline",
    "jurisdiction",
    "source",
    "kind",
    "summary",
    "inputs",
    "outputs",
    "implementation",
    "tests",
    "verifiable_claims",
    "non_verifiable_boundaries",
    "status",
    "archetypes",
    "verification",
)
ISSUE_REQUIRED = (
    "id",
    "disclaimer",
    "discipline",
    "archetype",
    "jurisdictions",
    "bucket",
    "bucket_code",
    "quantitative_delta",
    "cards",
    "verifiable_claims",
    "non_verifiable_boundaries",
    "neutral_summary",
    "state",
)
SOURCE_REQUIRED = (
    "id",
    "jurisdiction",
    "discipline",
    "title",
    "issuer",
    "url",
    "access",
    "licence_note",
    "store",
    "sha256",
    "checked",
    "http_status",
)


def word_count(text: str) -> int:
    return len(str(text).split())


def _missing(doc: Mapping[str, Any], keys: tuple[str, ...], label: str) -> list[str]:
    return [f"{label}: missing required field '{k}'" for k in keys if k not in doc]


def _nonempty_str_list(doc: Mapping[str, Any], key: str, label: str) -> list[str]:
    val = doc.get(key)
    if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
        return [f"{label}: '{key}' must be a non-empty list of non-empty strings"]
    return []


def _disclaimer(doc: Mapping[str, Any], label: str) -> list[str]:
    if doc.get("disclaimer") != DISCLAIMER:
        return [f"{label}: 'disclaimer' must equal the project disclaimer verbatim"]
    return []


def validate_card(card: Mapping[str, Any], *, sources: Mapping[str, Any] | None = None,
                  jurisdictions: set[str] | None = None) -> list[str]:
    """Validate a clause card dict (as loaded from ``cards/<discipline>/<JUR>/<id>.yaml``)."""
    label = f"card {card.get('id', '<no id>')}"
    errs = _missing(card, CARD_REQUIRED, label)
    if errs:
        return errs
    errs += _disclaimer(card, label)
    if not CARD_ID_RE.match(str(card["id"])):
        errs.append(f"{label}: id must look like <JUR>-<CODE>-<EDITION>-<CLAUSE>")
    elif not str(card["id"]).startswith(f"{card['jurisdiction']}-"):
        errs.append(f"{label}: id prefix must be the jurisdiction code '{card['jurisdiction']}'")
    if card["discipline"] not in DISCIPLINES:
        errs.append(f"{label}: unknown discipline '{card['discipline']}'")
    allowed_j = jurisdictions if jurisdictions is not None else set(TIER1_CODES)
    if card["jurisdiction"] not in allowed_j:
        errs.append(f"{label}: jurisdiction '{card['jurisdiction']}' is not an active jurisdiction")
    if card["kind"] not in CARD_KINDS:
        errs.append(f"{label}: kind must be one of {sorted(CARD_KINDS)}")
    if card["status"] not in CARD_STATUSES:
        errs.append(f"{label}: status must be one of {sorted(CARD_STATUSES)}")
    if word_count(card["summary"]) > MAX_SUMMARY_WORDS:
        errs.append(f"{label}: summary exceeds {MAX_SUMMARY_WORDS} words (write it in your own words)")

    src = card["source"]
    if not isinstance(src, Mapping):
        errs.append(f"{label}: 'source' must be a mapping")
    else:
        for k in ("source_id", "clause", "pinpoint_quote"):
            if k not in src:
                errs.append(f"{label}: source missing '{k}'")
        if word_count(src.get("pinpoint_quote", "")) > MAX_PINPOINT_WORDS:
            errs.append(f"{label}: pinpoint_quote exceeds {MAX_PINPOINT_WORDS} words")
        if sources is not None and src.get("source_id") not in sources:
            errs.append(f"{label}: source_id '{src.get('source_id')}' is not in config/sources.yaml")

    for key in ("inputs", "outputs"):
        items = card[key]
        if not isinstance(items, list):
            errs.append(f"{label}: '{key}' must be a list")
            continue
        for i, item in enumerate(items):
            if not isinstance(item, Mapping) or not item.get("name") or not item.get("unit"):
                errs.append(f"{label}: {key}[{i}] needs 'name' and 'unit' (bare numbers are not allowed)")
    if not isinstance(card["tests"], list) or not card["tests"]:
        errs.append(f"{label}: 'tests' must list at least one pytest node id")
    errs += _nonempty_str_list(card, "verifiable_claims", label)
    errs += _nonempty_str_list(card, "non_verifiable_boundaries", label)
    if not isinstance(card["archetypes"], list):
        errs.append(f"{label}: 'archetypes' must be a list of archetype ids (may be empty)")
    ver = card["verification"]
    if not isinstance(ver, Mapping) or ver.get("status") not in VERIFICATION_STATUSES:
        errs.append(f"{label}: verification.status must be one of {sorted(VERIFICATION_STATUSES)}")
    else:
        if not ISO_DATE_RE.match(str(ver.get("checked", ""))):
            errs.append(f"{label}: verification.checked must be YYYY-MM-DD")
        if not str(ver.get("method", "")).strip():
            errs.append(f"{label}: verification.method must say how the clause was read")
    for i, b in enumerate(card.get("bounds") or []):
        if not isinstance(b, Mapping) or not all(k in b for k in ("param", "op", "value", "unit")):
            errs.append(f"{label}: bounds[{i}] needs param, op, value, unit")
            continue
        if b["op"] not in BOUND_OPS:
            errs.append(f"{label}: bounds[{i}].op must be one of {sorted(BOUND_OPS)}")
        if not isinstance(b["value"], (int, float)) or isinstance(b["value"], bool):
            errs.append(f"{label}: bounds[{i}].value must be a number (its unit goes in 'unit')")
        if not str(b["unit"]).strip():
            errs.append(f"{label}: bounds[{i}].unit must not be empty (use 'dimensionless' for ratios)")
    return errs


def validate_issue(issue: Mapping[str, Any], *, project_root: Path | None = None,
                   card_ids: set[str] | None = None,
                   card_verification: Mapping[str, str] | None = None) -> list[str]:
    """Validate a divergence/issue record (``issues/ES-ISSUE-NNNN.yaml``) and its bucket-specific rules."""
    label = f"issue {issue.get('id', '<no id>')}"
    errs = _missing(issue, ISSUE_REQUIRED, label)
    if errs:
        return errs
    errs += _disclaimer(issue, label)
    m = ISSUE_ID_RE.match(str(issue["id"]))
    if not m:
        errs.append(f"{label}: id must be ES-ISSUE-NNNN")
    if issue["discipline"] not in DISCIPLINES:
        errs.append(f"{label}: unknown discipline '{issue['discipline']}'")
    if issue["state"] not in ISSUE_STATES:
        errs.append(f"{label}: state must be one of {sorted(ISSUE_STATES)}")
    if word_count(issue["neutral_summary"]) > MAX_NEUTRAL_SUMMARY_WORDS:
        errs.append(f"{label}: neutral_summary exceeds {MAX_NEUTRAL_SUMMARY_WORDS} words")
    if not str(issue["quantitative_delta"]).strip():
        errs.append(f"{label}: quantitative_delta must state the numeric difference with units")
    if not isinstance(issue["cards"], list) or not issue["cards"]:
        errs.append(f"{label}: 'cards' must list at least one clause card id")
    elif card_ids is not None:
        for cid in issue["cards"]:
            if cid not in card_ids:
                errs.append(f"{label}: unknown card id '{cid}'")
    if card_verification is not None and issue["state"] != "candidate" and isinstance(issue["cards"], list):
        for cid in issue["cards"]:
            if card_verification.get(cid) != "verified_primary_text":
                errs.append(f"{label}: state '{issue['state']}' needs every card verified in the primary text; "
                            f"'{cid}' is not")
    errs += _nonempty_str_list(issue, "verifiable_claims", label)
    errs += _nonempty_str_list(issue, "non_verifiable_boundaries", label)

    bucket = issue["bucket"]
    if bucket not in BUCKETS:
        return errs + [f"{label}: bucket must be exactly one of {list(BUCKETS)}"]
    if issue["bucket_code"] != BUCKETS[bucket]:
        errs.append(f"{label}: bucket_code for {bucket} must be '{BUCKETS[bucket]}'")

    jur = issue["jurisdictions"]
    if bucket == "UGLY":
        if not isinstance(jur, list) or len(jur) < 1:
            errs.append(f"{label}: UGLY needs the jurisdiction(s) whose text contains the defect")
    elif not (isinstance(jur, Mapping) and jur.get("works_in") and jur.get("fails_in")):
        errs.append(f"{label}: {bucket} needs jurisdictions.works_in and jurisdictions.fails_in")

    if bucket == "GOOD":
        p = issue.get("physical_parameter")
        if not isinstance(p, Mapping) or not all(p.get(k) for k in ("name", "values", "citation")):
            errs.append(f"{label}: GOOD must cite physical_parameter with name, values (with units) and citation")
    if bucket == "BAD":
        if issue.get("evidence_status") not in BAD_EVIDENCE_STATUSES:
            errs.append(f"{label}: BAD must set evidence_status to one of {sorted(BAD_EVIDENCE_STATUSES)}")
    elif "evidence_status" in issue:
        errs.append(f"{label}: evidence_status is only used with BAD")
    if bucket == "UGLY":
        if issue.get("defect_type") not in UGLY_DEFECT_TYPES:
            errs.append(f"{label}: UGLY must set defect_type to one of {sorted(UGLY_DEFECT_TYPES)}")
        rep = str(issue.get("reproducer", ""))
        rm = REPRODUCER_RE.match(rep)
        if not rm:
            errs.append(f"{label}: UGLY needs reproducer: tests/issues/test_es_issue_NNNN.py")
        elif m and rm.group(1) != m.group(1):
            errs.append(f"{label}: reproducer number must match the issue number")
        elif project_root is not None and not (project_root / rep).is_file():
            errs.append(f"{label}: reproducer {rep} does not exist")
    if bucket == "POLICY_CHOICE":
        for k in ("evidence_status", "defect_type", "reproducer"):
            if k in issue:
                errs.append(f"{label}: POLICY_CHOICE states the delta only; remove '{k}'")
    return errs


def validate_source(src: Mapping[str, Any]) -> list[str]:
    """Validate one entry of ``config/sources.yaml`` (the machine-readable source-rights register)."""
    label = f"source {src.get('id', '<no id>')}"
    errs = _missing(src, SOURCE_REQUIRED, label)
    if errs:
        return errs
    if not SOURCE_ID_RE.match(str(src["id"])):
        errs.append(f"{label}: id must look like <JUR>-<SHORTNAME>")
    if not str(src["url"]).startswith("https://"):
        errs.append(f"{label}: url must be https")
    if src["access"] not in ACCESS_CLASSES:
        errs.append(f"{label}: access must be one of {sorted(ACCESS_CLASSES)}")
    if src["store"] not in STORE_POLICIES:
        errs.append(f"{label}: store must be one of {sorted(STORE_POLICIES)}")
    if src["access"] == "paywalled":
        if src["store"] != "never":
            errs.append(f"{label}: paywalled sources must have store: never")
        if src["sha256"] is not None:
            errs.append(f"{label}: paywalled sources are not downloaded, so sha256 must be null")
    if src["sha256"] is not None and not SHA256_RE.match(str(src["sha256"])):
        errs.append(f"{label}: sha256 must be 64 lowercase hex characters or null")
    if not ISO_DATE_RE.match(str(src["checked"])):
        errs.append(f"{label}: checked must be YYYY-MM-DD")
    disc = src["discipline"]
    for d in disc if isinstance(disc, list) else [disc]:
        if d not in DISCIPLINES:
            errs.append(f"{label}: unknown discipline '{d}'")
    return errs


def validate_registry(reg: Mapping[str, Any]) -> list[str]:
    """Validate ``jurisdictions/registry.yaml``."""
    errs: list[str] = []
    if reg.get("disclaimer") != DISCLAIMER:
        errs.append("registry: disclaimer missing or altered")
    active = reg.get("tier_1_active") or {}
    placeholders = reg.get("community_placeholders") or {}
    if set(active) != set(TIER1_CODES):
        errs.append(f"registry: tier_1_active must be exactly {list(TIER1_CODES)} (got {sorted(active)})")
    for code in list(active) + list(placeholders):
        if not (isinstance(code, str) and re.fullmatch(r"[A-Z]{2}", code)):
            errs.append(f"registry: country code {code!r} must be a quoted two-letter string (YAML reads NO as false)")
    overlap = set(active) & set(placeholders)
    if overlap:
        errs.append(f"registry: codes both active and placeholder: {sorted(overlap)}")
    for code, entry in active.items():
        for k in ("name", "context", "disciplines"):
            if k not in (entry or {}):
                errs.append(f"registry: {code} missing '{k}'")
        for d in (entry or {}).get("disciplines", {}):
            if d not in DISCIPLINES:
                errs.append(f"registry: {code} has unknown discipline '{d}'")
    for code, entry in placeholders.items():
        if (entry or {}).get("status") != "community_placeholder":
            errs.append(f"registry: placeholder {code} must have status community_placeholder")
        if not (entry or {}).get("stub"):
            errs.append(f"registry: placeholder {code} must point to its stub file")
    return errs


__all__ = [
    "BUCKETS",
    "TIER1_CODES",
    "validate_card",
    "validate_issue",
    "validate_source",
    "validate_registry",
    "word_count",
]
