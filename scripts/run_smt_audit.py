#!/usr/bin/env python3
"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Run formal Z3 SMT contradiction & feasibility proofs across all ExecutableStandards archetypes.
"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

MAIN_DIR = Path(__file__).resolve().parent.parent
META_SCRIPTS = MAIN_DIR.parent.parent / "Meta" / "scripts"
sys.path.insert(0, str(MAIN_DIR))
if META_SCRIPTS.is_dir():
    sys.path.insert(0, str(META_SCRIPTS))
    from compute_yield import urgent_compute_claim  # noqa: E402
else:
    def urgent_compute_claim(*_args, **_kwargs):
        return nullcontext()

from es_core.smt_prover import run_full_smt_audit  # noqa: E402

OUT_JSON = MAIN_DIR / "docs" / "smt_proofs.json"
OUT_MD = MAIN_DIR / "docs" / "SMT_PROOFS.md"


def _render_md(report: dict) -> str:
    lines = [
        "# Formal Z3 SMT Cross-Jurisdiction Proofs",
        "",
        f"> {report['disclaimer']}",
        "",
        f"_Generated {report['generated_at']} using **{report['solver']}** in {report['elapsed_s']:.3f}s._",
        "",
    ]
    for aid, block in report["archetypes"].items():
        ga = block["global_all"]
        gv = block["global_verified"]
        pw = block["pairwise"]
        lines.append(f"## `{aid}`")
        lines.append("")
        lines.append(f"- **All jurisdictions ({', '.join(ga['jurisdictions'])}):** **{ga['status']}**"
                     + (f" — UNSAT core: `{ga['unsat_core']}`" if ga["unsat_core"] else ""))
        lines.append(f"- **Verified-only ({', '.join(gv['jurisdictions'])}):** **{gv['status']}**"
                     + (f" — UNSAT core: `{gv['unsat_core']}`" if gv["unsat_core"] else ""))
        if ga["feasible_intervals"]:
            parts = [f"`{k}` ∈ [{v['min']}, {v['max']}] {v['unit']}" for k, v in ga["feasible_intervals"].items()]
            lines.append("- **Global feasible box:** " + ", ".join(parts))
        lines.append(
            f"- **Pairwise matrix:** `{pw['sat_pairs']}/{pw['total_pairs']}` SAT divergence witnesses "
            f"(`{pw['verified_witnesses']}/{pw['sat_pairs']}` cross-verified by `es_core.comparator`), "
            f"`{pw['strict_subset_pairs']}` strict-subset proofs."
        )
        if pw["strict_subsets"]:
            lines.append("- **Strict subsets (A ⊆ B proven):** " + ", ".join(f"`{a} ⊆ {b}`" for a, b in pw["strict_subsets"]))
        # Show up to 6 example concrete counterexamples
        sat_examples = [p for p in pw["pairs"] if p["status"] == "SAT" and p["comparator_verified"]][:6]
        if sat_examples:
            lines.extend(["", "| Works in | Fails in | Proven witness |", "|---|---|---|"])
            for ex in sat_examples:
                w = ", ".join(f"{k}={v}" for k, v in ex["witness"].items())
                lines.append(f"| `{ex['works_in']}` | `{ex['fails_in']}` | `{w}` |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    t0 = time.monotonic()
    with urgent_compute_claim("ExecutableStandards", ttl_min=15, reason="Z3 SMT cross-code audit"):
        report = run_full_smt_audit()
    report["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report["elapsed_s"] = round(time.monotonic() - t0, 3)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(_render_md(report), encoding="utf-8")
    print(f"Wrote {OUT_JSON} and {OUT_MD} ({report['elapsed_s']:.3f}s)")
    for aid, block in report["archetypes"].items():
        ga = block["global_all"]
        pw = block["pairwise"]
        print(f"  {aid:28s} global={ga['status']:5s} core={ga['unsat_core']} sat={pw['sat_pairs']}/{pw['total_pairs']} verified={pw['verified_witnesses']} subsets={pw['strict_subset_pairs']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
