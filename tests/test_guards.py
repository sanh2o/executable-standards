"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Objectivity guard and publish guard, on synthetic trees (tmp_path) and on the real project tree.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from es_core import DISCLAIMER, objectivity_guard, publish_guard
from es_core.schema import BUCKETS

ROOT = Path(__file__).resolve().parents[1]
DOC = f'"""{DISCLAIMER}\n\nModule."""\n'


def _tree(tmp: Path) -> Path:
    """Minimal clean project: guards' own config files plus one module."""
    (tmp / "es_core").mkdir()
    (tmp / "es_core" / "m.py").write_text(DOC)
    (tmp / "config").mkdir()
    shutil.copy(ROOT / "config" / "sources.yaml", tmp / "config" / "sources.yaml")
    (tmp / "config" / "gate_approvals.yaml").write_text(
        "g3_public_release: {approved: false, approved_by: null, approved_on: null}\n")
    return tmp


def _policy_issue(summary: str) -> dict:
    return {"id": "ES-ISSUE-0001", "disclaimer": DISCLAIMER, "discipline": "civil_water", "archetype": "a",
            "jurisdictions": {"works_in": "EU", "fails_in": "US"}, "bucket": "POLICY_CHOICE",
            "bucket_code": BUCKETS["POLICY_CHOICE"], "quantitative_delta": "5 mg/L",
            "cards": ["EU-X-1-1"], "verifiable_claims": ["c"], "non_verifiable_boundaries": ["b"],
            "neutral_summary": summary, "state": "candidate"}


# ---- objectivity guard ------------------------------------------------------------------------------


def test_objectivity_clean_tree(tmp_path):
    assert objectivity_guard.run(_tree(tmp_path)) == []


def test_objectivity_flags_missing_module_disclaimer(tmp_path):
    t = _tree(tmp_path)
    (t / "es_core" / "bad.py").write_text('"""No disclaimer."""\n')
    assert any(f.rule == "O1" and f.path.endswith("bad.py") for f in objectivity_guard.run(t))


def test_objectivity_flags_yaml_and_page_without_disclaimer(tmp_path):
    t = _tree(tmp_path)
    (t / "cards").mkdir()
    (t / "cards" / "x.yaml").write_text("id: X\n")
    (t / "docs").mkdir()
    (t / "docs" / "index.html").write_text("<html><body>Comparator</body></html>")
    rules = {(f.rule, Path(f.path).name) for f in objectivity_guard.run(t)}
    assert ("O1", "x.yaml") in rules and ("O1", "index.html") in rules


def test_objectivity_page_with_disclaimer_split_by_tags_passes(tmp_path):
    t = _tree(tmp_path)
    (t / "docs").mkdir()
    a, b = DISCLAIMER.split(". ", 1)
    (t / "docs" / "index.html").write_text(f"<footer><p>{a}.</p>\n<p>{b}</p></footer>")
    assert objectivity_guard.run(t) == []


def test_objectivity_flags_blame_and_motive(tmp_path):
    t = _tree(tmp_path)
    (t / "docs").mkdir()
    (t / "docs" / "note.md").write_text("The committee intended this. A negligent table. Limit is too high.\n")
    labels = {f.message.split(" wording")[0] for f in objectivity_guard.run(t) if f.rule == "O2"}
    assert {"blame", "motive", "adequacy verdict"} <= labels


def test_objectivity_rules_block_is_exempt(tmp_path):
    t = _tree(tmp_path)
    (t / "docs").mkdir()
    (t / "docs" / "rules.md").write_text(
        f"{objectivity_guard.RULES_START}\nNever write 'negligent' or 'too high'.\n{objectivity_guard.RULES_END}\n")
    assert objectivity_guard.run(t) == []


def test_objectivity_policy_choice_evaluative_word(tmp_path):
    t = _tree(tmp_path)
    (t / "issues").mkdir()
    (t / "cards").mkdir()
    (t / "cards" / "c.yaml").write_text(yaml.safe_dump({"disclaimer": DISCLAIMER, "id": "EU-X-1-1"}))
    (t / "issues" / "i.yaml").write_text(yaml.safe_dump(_policy_issue("The EU limit is better by 5 mg/L.")))
    assert any(f.rule == "O3" for f in objectivity_guard.run(t))
    (t / "issues" / "i.yaml").write_text(yaml.safe_dump(_policy_issue("The limits differ by 5 mg/L.")))
    assert not any(f.rule == "O3" for f in objectivity_guard.run(t))


# ---- publish guard ----------------------------------------------------------------------------------


def test_publish_blocked_without_g3(tmp_path):
    t = _tree(tmp_path)
    assert any(v.rule == "P1" for v in publish_guard.run(t))
    assert not any(v.rule == "P1" for v in publish_guard.run(t, ci=True))


def test_publish_g3_needs_approver_and_date(tmp_path):
    t = _tree(tmp_path)
    (t / "config" / "gate_approvals.yaml").write_text("g3_public_release: {approved: true}\n")
    assert any(v.rule == "P1" for v in publish_guard.run(t))
    (t / "config" / "gate_approvals.yaml").write_text(
        "g3_public_release: {approved: true, approved_by: owner, approved_on: '2027-01-01'}\n")
    assert publish_guard.run(t) == []


def test_publish_blocks_pdf_and_hygiene(tmp_path):
    t = _tree(tmp_path)
    (t / "docs").mkdir()
    (t / "docs" / "standard.pdf").write_bytes(b"%PDF-1.4")
    # Built by concatenation so this test file itself stays clean for the hygiene scan.
    (t / "docs" / "notes.txt").write_text("see /" + "home/someone/projects and " + "100." + "100.1.2\n")
    rules = {(v.rule, Path(v.path).name) for v in publish_guard.run(t, ci=True)}
    assert ("P2", "standard.pdf") in rules
    assert ("P5", "notes.txt") in rules


def test_publish_ignores_gitignored_sources_dir_in_walk(tmp_path):
    t = _tree(tmp_path)
    (t / "sources" / "raw").mkdir(parents=True)
    (t / "sources" / "raw" / "doc.pdf").write_bytes(b"%PDF-1.4")
    assert publish_guard.run(t, ci=True) == []


def test_publish_flags_long_quote(tmp_path):
    t = _tree(tmp_path)
    (t / "cards").mkdir()
    (t / "cards" / "c.yaml").write_text(yaml.safe_dump(
        {"disclaimer": DISCLAIMER, "source": {"pinpoint_quote": " ".join(["w"] * 30)}}))
    assert any(v.rule == "P4" for v in publish_guard.run(t, ci=True))


def test_publish_flags_bad_source_register(tmp_path):
    t = _tree(tmp_path)
    (t / "config" / "sources.yaml").write_text(yaml.safe_dump({"sources": [
        {"id": "XX-PAY", "jurisdiction": "XX", "discipline": "civil_water", "title": "t", "issuer": "i",
         "url": "https://example.org", "access": "paywalled", "licence_note": "sale", "store": "hash_only",
         "sha256": None, "checked": "2026-12-16", "http_status": "n/a"}]}))
    assert any(v.rule == "P3" for v in publish_guard.run(t, ci=True))


# ---- the real tree ----------------------------------------------------------------------------------


def test_real_tree_objectivity_clean():
    findings = objectivity_guard.run(ROOT)
    assert findings == [], "\n".join(f.format() for f in findings)


def test_real_tree_ci_hygiene_clean():
    violations = publish_guard.run(ROOT, ci=True)
    assert violations == [], "\n".join(v.format() for v in violations)


def test_real_tree_release_matches_g3_record():
    """Release is blocked unless G3 is approved with a valid record (owner edit, or chat yes with evidence)."""
    g3 = yaml.safe_load((ROOT / "config" / "gate_approvals.yaml").read_text())["g3_public_release"]
    p1 = [v for v in publish_guard.run(ROOT) if v.rule == "P1"]
    if g3.get("approved") is True:
        assert p1 == [], p1
        if g3.get("method") == "chat":
            assert any("G3" in e["question"] and e["reply"].strip() for e in g3["evidence"])
    else:
        assert p1


def test_publish_g3_chat_approval_needs_evidence(tmp_path):
    t = _tree(tmp_path)
    f = t / "config" / "gate_approvals.yaml"
    base = "g3_public_release: {approved: true, approved_by: owner (chat), approved_on: '2027-01-01', method: chat"
    f.write_text(base + "}\n")
    assert any(v.rule == "P1" for v in publish_guard.run(t))
    f.write_text(base + ", evidence: [{question: 'Shall I publish?', reply: 'yes'}]}\n")
    assert any("name Gate G3" in v.message for v in publish_guard.run(t))
    f.write_text(base + ", evidence: [{question: 'Do you approve G3 (public repo x)?', reply: ''}]}\n")
    assert any(v.rule == "P1" for v in publish_guard.run(t))
    f.write_text(base + ", evidence: [{question: 'Do you approve G3 (public repo x)?', reply: 'yes'}]}\n")
    assert publish_guard.run(t) == []
    f.write_text("g3_public_release: {approved: true, approved_by: owner, approved_on: '2027-01-01', method: email}\n")
    assert any(v.rule == "P1" for v in publish_guard.run(t))


def test_cli_exit_codes():
    py = sys.executable
    assert subprocess.run([py, "-m", "es_core.objectivity_guard"], cwd=ROOT).returncode == 0
    assert subprocess.run([py, "-m", "es_core.publish_guard", "--ci"], cwd=ROOT).returncode == 0
    release = subprocess.run([py, "-m", "es_core.publish_guard"], cwd=ROOT, capture_output=True)
    assert release.returncode == (0 if publish_guard.run(ROOT) == [] else 1)
