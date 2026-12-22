"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

The committed project tree: jurisdiction registry and placeholder stubs, source register and SOURCES.md freshness.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

from es_core import ACTIVE_DISCIPLINES, DISCLAIMER, DISCIPLINES
from es_core.schema import TIER1_CODES, validate_registry, validate_source

ROOT = Path(__file__).resolve().parents[1]
REG = yaml.safe_load((ROOT / "jurisdictions" / "registry.yaml").read_text())
SOURCES = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text())["sources"]


def test_registry_valid():
    assert validate_registry(REG) == []


def test_placeholders_present_and_consistent():
    expected = {"SG", "NZ", "BR", "ZA", "NO", "KR", "MX", "AE"}
    assert expected <= set(REG["community_placeholders"])
    for code, entry in REG["community_placeholders"].items():
        stub = yaml.safe_load((ROOT / "jurisdictions" / entry["stub"]).read_text())
        assert stub["code"] == code
        assert stub["disclaimer"] == DISCLAIMER
        assert stub["status"] == "community_placeholder"
        assert set(stub["disciplines"]) == set(DISCIPLINES)


def test_every_placeholder_stub_is_registered():
    stubs = {p.stem for p in (ROOT / "jurisdictions" / "placeholders").glob("*.yaml")}
    assert stubs == set(REG["community_placeholders"])


def test_source_register_valid_and_unique():
    errs = [e for s in SOURCES for e in validate_source(s)]
    assert errs == []
    ids = [s["id"] for s in SOURCES]
    assert len(ids) == len(set(ids))


def test_each_pilot_has_open_sources_in_at_least_four_tier1():
    for disc in ACTIVE_DISCIPLINES:
        jur = {s["jurisdiction"] for s in SOURCES
               if s["role"] == "pilot" and disc in (s["discipline"] if isinstance(s["discipline"], list)
                                                     else [s["discipline"]])}
        assert jur <= set(TIER1_CODES)
        assert len(jur) >= 4, f"{disc}: only {sorted(jur)}"


def test_pilot_sources_are_not_paywalled():
    assert not [s["id"] for s in SOURCES if s["role"] == "pilot" and s["access"] == "paywalled"]


def test_sources_md_is_fresh():
    r = subprocess.run([sys.executable, "scripts/render_sources.py", "--check"], cwd=ROOT, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stdout


def test_raw_sources_are_gitignored():
    gi = (ROOT / ".gitignore").read_text().splitlines()
    assert "sources/" in gi


def test_g1_findings_report_is_fresh():
    r = subprocess.run([sys.executable, "scripts/findings_report.py", "--check"], cwd=ROOT, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stdout


def test_issue_ids_unique_and_in_discipline_ranges():
    from es_core.cards import load_issues
    ranges = {"life_safety_building": [*range(1, 10), *range(50, 60)], "civil_water": range(10, 20),
              "electrical_grid": range(20, 30), "mechanical_thermal": range(30, 40), "structural_loads": range(40, 50)}
    seen = set()
    for i in load_issues(ROOT):
        n = int(i["id"].split("-")[-1])
        assert n not in seen
        seen.add(n)
        assert n in ranges[i["discipline"]], i["id"]
