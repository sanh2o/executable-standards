#!/usr/bin/env python3
"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Staged clause candidate drafter and verifier for the India (IN) CPHEEO 2024 water-supply pack.

Finds the next un-implemented clause in ``jurisdictions/in/audit_queue.yaml`` (and once
those finish, discovers subsequent numbered tables/equations from
``jurisdictions/in/docs/cpheeo_ws_2024_toc.md`` and private extracted text in
``sources/raw/in_cpheeo/cpheeo_ws_2024_part_a.txt``), uses ``_llm_workhorse.call_openrouter``
(``live=True``, SHA-256 cached, ``$10/mo`` cap) to draft a candidate YAML clause card + Pint-checked
Python implementation + pytest suite under gitignored ``jurisdictions/in/candidates/<clause_id>/``,
runs ``pytest`` in a subprocess, and records pass/discrepancy status in
``jurisdictions/in/candidates/index.json`` without mutating promoted clauses or pushing publicly.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

IN_DIR = Path(__file__).resolve().parent
MAIN_DIR = IN_DIR.parents[1]
for _p in (str(IN_DIR), str(MAIN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from _llm_workhorse import LLMBudgetOrPolicyError, call_openrouter  # noqa: E402
from es_core import DISCLAIMER  # noqa: E402

PART_A_SHA256 = "5e476f3bcd2e30d1db09121f425a845a9b2b018048a659a23cf7582b45c01279"
TOC_MD = IN_DIR / "docs" / "cpheeo_ws_2024_toc.md"
QUEUE_YAML = IN_DIR / "audit_queue.yaml"
CLAUSES_DIR = IN_DIR / "clauses"
CANDIDATES_DIR = IN_DIR / "candidates"
INDEX_JSON = CANDIDATES_DIR / "index.json"
DISCOVERED_JSON = CANDIDATES_DIR / "discovered_queue.json"
RUNLOG_MD = MAIN_DIR / "logs" / "in_runlog.md"
LOCK_FILE = MAIN_DIR / "logs" / "in_audit_next.lock"

VALID_KINDS = {"formula", "table", "limit", "procedure", "definition", "requirement", "cross_ref"}
REQUIRED_CARD_KEYS = (
    "disclaimer",
    "id",
    "source",
    "kind",
    "summary",
    "equation_latex",
    "inputs",
    "outputs",
    "depends_on",
    "conditions",
    "assumptions",
    "implementation",
    "tests",
    "worked_examples",
    "status",
    "issues",
    "ffa_card",
)


def resolve_part_a_txt() -> Path:
    """Locate the private extracted CPHEEO 2024 Part A text without hardcoding user paths."""
    env_override = os.environ.get("EXC_PART_A_TXT", "").strip()
    if env_override:
        p = Path(env_override)
        if p.is_file():
            return p
    local_raw = MAIN_DIR / "sources" / "raw" / "in_cpheeo" / "cpheeo_ws_2024_part_a.txt"
    if local_raw.is_file():
        return local_raw
    sibling_archive = MAIN_DIR.parent.parent / "exc-india" / "main" / "sources" / "cpheeo_ws_2024_part_a.txt"
    if sibling_archive.is_file():
        return sibling_archive
    return local_raw


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_implemented_card_ids() -> set[str]:
    ids: set[str] = set()
    if not CLAUSES_DIR.is_dir():
        return ids
    for p in sorted(CLAUSES_DIR.glob("**/*.yaml")):
        try:
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            if isinstance(data, dict) and data.get("id"):
                ids.add(str(data["id"]))
        except Exception:
            continue
    return ids


def load_index() -> dict[str, Any]:
    if INDEX_JSON.is_file():
        try:
            data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("items"), list):
                return data
        except Exception:
            pass
    return {"updated_at": utc_now_iso(), "summary": {}, "items": []}


def save_index(items: list[dict[str, Any]], ch2_remaining: int, disc_remaining: int) -> None:
    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    counts = {"pass": 0, "discrepancy": 0, "error": 0}
    for it in items:
        st = str(it.get("test_status") or "error")
        if st.startswith("pass"):
            counts["pass"] += 1
        elif st == "discrepancy":
            counts["discrepancy"] += 1
        else:
            counts["error"] += 1
    payload = {
        "updated_at": utc_now_iso(),
        "summary": {
            "total_staged": len(items),
            "pass": counts["pass"],
            "discrepancy": counts["discrepancy"],
            "error": counts["error"],
            "remaining_ch2_queue": ch2_remaining,
            "discovered_queue_remaining": disc_remaining,
        },
        "items": items,
    }
    INDEX_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_part_a_pages() -> list[str]:
    part_a_txt = resolve_part_a_txt()
    if not part_a_txt.is_file():
        raise FileNotFoundError(f"Missing private source text: {part_a_txt}")
    return part_a_txt.read_text(encoding="utf-8", errors="replace").split("\f")


def compact_page_text(raw: str) -> str:
    lines: list[str] = []
    for ln in raw.splitlines():
        cleaned = re.sub(r"[ \t]{3,}", "  ", ln.rstrip())
        if cleaned or (lines and lines[-1] != ""):
            lines.append(cleaned)
    return "\n".join(lines).strip()


def parse_toc_ranges() -> list[dict[str, Any]]:
    if not TOC_MD.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in TOC_MD.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith("| Chapter") or line.startswith("|---"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 5:
            continue
        ch = cols[0].replace("*", "").strip()
        title = cols[1].replace("*", "").strip()
        m_pdf = re.search(r"(\d+)[–-](\d+)", cols[3])
        m_prt = re.search(r"(\d+)[–-](\d+)", cols[2])
        if m_pdf:
            out.append(
                {
                    "chapter": ch,
                    "title": title,
                    "printed_start": int(m_prt.group(1)) if m_prt else 1,
                    "pdf_start": int(m_pdf.group(1)),
                    "pdf_end": int(m_pdf.group(2)),
                    "notes": cols[4],
                }
            )
    return out


def discover_subsequent_clauses(pages: list[str], known_ids: set[str]) -> list[dict[str, Any]]:
    """Discover numbered tables and equations from Part A chapters (using TOC ranges) once Ch. 2 finishes."""
    if DISCOVERED_JSON.is_file():
        try:
            cached = json.loads(DISCOVERED_JSON.read_text(encoding="utf-8"))
            if isinstance(cached, list) and cached:
                return cached
        except Exception:
            pass

    toc_rows = parse_toc_ranges()
    discovered: list[dict[str, Any]] = []
    seen_ids: set[str] = set(known_ids)

    table_rx = re.compile(r"\bTable\s+(\d+\.\d+)\s*[:.\-–]?\s*([A-Z][^\n]{4,80})")
    eq_rx = re.compile(r"\b(?:Equation|Eq\.?)\s*\(?(\d+\.\d+)\)?")

    ordered_toc = sorted(
        [r for r in toc_rows if r["chapter"] != "2"],
        key=lambda r: (
            0 if r["chapter"] == "1" else (2 if not r["chapter"].isdigit() else 1),
            int(r["chapter"]) if r["chapter"].isdigit() else 99,
        ),
    )

    for row in ordered_toc:
        p_start = max(1, int(row["pdf_start"]))
        p_end = min(len(pages), int(row["pdf_end"]))
        offset = p_start - int(row["printed_start"])
        for pdf_p in range(p_start, p_end + 1):
            pg_txt = compact_page_text(pages[pdf_p - 1])
            printed_est = max(1, pdf_p - offset)
            for m in table_rx.finditer(pg_txt):
                num, raw_title = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip(" .:-")
                ch_prefix = num.split(".")[0]
                if row["chapter"].isdigit() and ch_prefix != row["chapter"]:
                    continue
                cid = f"CPHEEO-WS-2024-A-TABLE-{num}"
                if cid in seen_ids:
                    continue
                seen_ids.add(cid)
                discovered.append(
                    {
                        "id": cid,
                        "label": f"Table {num} {raw_title[:52]}",
                        "kind": "table",
                        "page": printed_est,
                        "pdf_page": pdf_p,
                        "chapter": row["chapter"],
                        "source_queue": "discovered_toc",
                    }
                )
            for m in eq_rx.finditer(pg_txt):
                num = m.group(1)
                ch_prefix = num.split(".")[0]
                if row["chapter"].isdigit() and ch_prefix != row["chapter"]:
                    continue
                cid = f"CPHEEO-WS-2024-A-EQ-{num}"
                if cid in seen_ids:
                    continue
                seen_ids.add(cid)
                discovered.append(
                    {
                        "id": cid,
                        "label": f"Eq {num} ({row['title'][:44]})",
                        "kind": "formula",
                        "page": printed_est,
                        "pdf_page": pdf_p,
                        "chapter": row["chapter"],
                        "source_queue": "discovered_toc",
                    }
                )

    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    DISCOVERED_JSON.write_text(json.dumps(discovered, indent=2), encoding="utf-8")
    return discovered


def locate_and_extract_excerpt(entry: dict[str, Any], pages: list[str], max_bytes: int = 8500) -> tuple[int, str]:
    printed_page = int(entry.get("page") or 1)
    if entry.get("pdf_page"):
        est_pdf = int(entry["pdf_page"])
    else:
        est_pdf = printed_page + (96 if printed_page < 877 else 136)
    est_pdf = max(1, min(len(pages), est_pdf))

    cid = str(entry["id"])
    label = str(entry.get("label") or "")
    search_phrases: list[str] = []
    for m in re.findall(r"Table\s+\d+\.\d+|Eq\s+\d+\.\d+|Annex(?:ure)?\s+\d+\.\d+", label, re.I):
        search_phrases.append(re.sub(r"^Annex\b", "Annexure", m, flags=re.I))
    tail = cid.removeprefix("CPHEEO-WS-2024-A-")
    if tail and not tail.startswith(("ANN", "TABLE", "EQ")):
        clause_num = re.sub(r"\.(i|ii|iii|iv|v|vi)$", r"(\1)", tail)
        search_phrases.append(clause_num)
        search_phrases.append(tail)
    for word in re.findall(r"[A-Za-z]{4,}", label):
        if word.lower() not in {"table", "annex", "annexure", "clause"}:
            search_phrases.append(word)

    lo = max(1, est_pdf - 12)
    hi = min(len(pages), est_pdf + 16)
    best_pdf = est_pdf
    best_score = -1
    for p in range(lo, hi + 1):
        txt_low = pages[p - 1].lower()
        score = 0
        for idx, ph in enumerate(search_phrases):
            if ph.lower() in txt_low:
                score += 10 if idx < 2 else 3
        score_adj = score * 100 - abs(p - est_pdf)
        if score > 0 and score_adj > best_score:
            best_score = score_adj
            best_pdf = p

    window_pages = [p for p in (best_pdf, best_pdf + 1, best_pdf + 2) if 1 <= p <= len(pages)]
    chunks: list[str] = []
    used = 0
    for p in window_pages:
        block = (
            f"--- [PDF page {p} | approx printed page {printed_page + (p - best_pdf)}] ---\n"
            + compact_page_text(pages[p - 1])
        )
        b_len = len(block.encode("utf-8"))
        if used + b_len > max_bytes:
            rem = max(0, max_bytes - used)
            if rem > 300:
                chunks.append(block.encode("utf-8")[:rem].decode("utf-8", errors="ignore"))
            break
        chunks.append(block)
        used += b_len
    return best_pdf, "\n\n".join(chunks)


def trim_words(text: str, limit: int = 58) -> str:
    words = text.strip().split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit]).rstrip(".,;:") + "."


def ensure_disclaimer_docstring(code: str, fallback_desc: str) -> str:
    stripped = code.lstrip()
    if stripped.startswith('"""') and DISCLAIMER in stripped[:280]:
        return stripped
    return f'"""{DISCLAIMER}\n\n{fallback_desc}\n"""\n\n' + stripped


def build_draft_messages(entry: dict[str, Any], best_pdf: int, excerpt: str) -> list[dict[str, str]]:
    cid = str(entry["id"])
    label = str(entry.get("label") or cid)
    kind = str(entry.get("kind") or "formula")
    printed_page = int(entry.get("page") or 1)

    system = (
        "You are an engineering standards audit drafter for ExecutableStandards (India CPHEEO 2024 pack). "
        "You convert verbatim excerpts of Indian engineering codes (CPHEEO Water Supply Manual 2024 Part A) "
        "into a structured YAML clause card, a Pint unit-checked Python module (`clause_impl.py`), "
        "and a deterministic pytest suite (`test_clause.py`).\n"
        "STRICT RULES:\n"
        "1. Use ONLY `exc._units` (`from exc._units import Q_, ureg, check_dim, DIM_POPULATION, DIM_TIME, "
        "DIM_POP_RATE, DIM_LENGTH, DIM_AREA, DIM_VOLUME, DIM_FLOW, DIM_PER_CAPITA_DEMAND, DIM_VELOCITY, DIM_DIMENSIONLESS`). "
        "Defined custom units in `ureg` include `capita`, `census_decade`, `LPCD`, `MLD`, `cumec`, `kiloliter`, plus standard Pint units (`year`, `day`, `meter`, `km`, `percent`, `dimensionless`, etc.).\n"
        "2. All physical numerical inputs and outputs MUST be `pint.Quantity` validated via `check_dim(...)` (bare floats/ints for physical quantities must raise `TypeError`; wrong dimensions must raise `pint.DimensionalityError`). Categorical selectors may be `str` or `bool`. Check output units via `qty.dimensionality == DIM_...` or `qty.to(ureg....)`; NEVER guess raw `.check('[...]')` strings.\n"
        "3. Both `implementation_py` and `test_py` MUST begin with docstring: "
        f'"""{DISCLAIMER}"""\n'
        "4. `test_py` imports the primary function from `clause_impl` (`from clause_impl import <function_name>`) and tests: "
        "(a) exact table rows / equation values from the excerpt, (b) bare-number `TypeError` and wrong-unit `pint.DimensionalityError` where applicable, and (c) any worked example printed in the excerpt.\n"
        "5. SCIENTIFIC INTEGRITY & NEUTRALITY: NEVER alter formulas, constants, or worked-example targets to force a broken manual worked example to pass. Use strictly neutral, factual language with no blame or motive commentary.\n"
        "6. Return strictly valid JSON with keys: `function_name`, `clause_ref`, `kind`, `summary` (<=55 words), "
        "`equation_latex`, `inputs` (list of `{name, unit, range, source_clause}`), `outputs` (list of `{name, unit}`), "
        "`depends_on` (list of strings), `conditions` (string), `assumptions` (list of strings), "
        "`worked_examples` (list of `{location, inputs, expected, tolerance}`), `implementation_py`, `test_py`, "
        "`manual_discrepancy_detected` (bool), `discrepancy_note` (string)."
    )

    user = (
        f"Target clause ID: {cid}\n"
        f"Queue label: {label}\n"
        f"Expected kind: {kind}\n"
        f"Printed page: {printed_page} (located at PDF page {best_pdf})\n\n"
        f"CPHEEO 2024 Part A verbatim excerpt:\n{excerpt}\n"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def parse_llm_json(raw_content: str) -> dict[str, Any]:
    txt = raw_content.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt)
    return json.loads(txt)


def write_candidate_bundle(entry: dict[str, Any], best_pdf: int, spec: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
    cid = str(entry["id"])
    cand_dir = CANDIDATES_DIR / cid
    cand_dir.mkdir(parents=True, exist_ok=True)

    fn_name = re.sub(r"[^A-Za-z0-9_]", "_", str(spec.get("function_name") or "evaluate_clause")).strip("_") or "evaluate_clause"
    impl_code = ensure_disclaimer_docstring(
        str(spec.get("implementation_py") or ""),
        f"Staged candidate implementation for {cid}.",
    )
    test_code = ensure_disclaimer_docstring(
        str(spec.get("test_py") or ""),
        f"Staged candidate tests for {cid}.",
    )

    impl_path = cand_dir / "clause_impl.py"
    test_path = cand_dir / "test_clause.py"
    impl_path.write_text(impl_code, encoding="utf-8")
    test_path.write_text(test_code, encoding="utf-8")

    test_names = re.findall(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(", test_code, re.M)
    if not test_names:
        test_names = ["test_clause"]

    kind = str(spec.get("kind") or entry.get("kind") or "formula")
    if kind not in VALID_KINDS:
        kind = str(entry.get("kind") or "formula") if entry.get("kind") in VALID_KINDS else "formula"

    card_data: dict[str, Any] = {
        "disclaimer": DISCLAIMER,
        "id": cid,
        "source": {
            "code": "CPHEEO-WS",
            "edition": "4th Edition (Drink from Tap), March 2024",
            "amendment": "None",
            "part": "A",
            "clause": str(spec.get("clause_ref") or entry.get("label") or cid),
            "page": int(entry.get("page") or 1),
            "pdf_page": best_pdf,
            "sha256_of_pdf": PART_A_SHA256,
        },
        "kind": kind,
        "summary": trim_words(str(spec.get("summary") or entry.get("label") or cid), 56),
        "equation_latex": str(spec.get("equation_latex") or ""),
        "inputs": list(spec.get("inputs") or []),
        "outputs": list(spec.get("outputs") or []),
        "depends_on": [str(x) for x in (spec.get("depends_on") or [])],
        "conditions": str(spec.get("conditions") or "Staged candidate awaiting review."),
        "assumptions": [str(x) for x in (spec.get("assumptions") or [])],
        "implementation": f"candidates/{cid}/clause_impl.py::{fn_name}",
        "tests": [f"candidates/{cid}/test_clause.py::{tn}" for tn in test_names],
        "worked_examples": list(spec.get("worked_examples") or []),
        "status": "drafted",
        "issues": [],
        "ffa_card": None,
    }
    for k in REQUIRED_CARD_KEYS:
        assert k in card_data, f"Missing required card key {k}"

    card_path = cand_dir / "card.yaml"
    card_path.write_text(yaml.safe_dump(card_data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return cand_dir, card_data


def run_candidate_pytest(cand_dir: Path) -> tuple[int, str]:
    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{cand_dir}:{IN_DIR}:{MAIN_DIR}" + (f":{existing_pp}" if existing_pp else "")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(cand_dir / "test_clause.py"), "-v", "--tb=short"],
        cwd=str(IN_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    return proc.returncode, combined


def is_mechanical_code_error(output: str) -> bool:
    if "where False = check(" in output:
        return True
    mechanical_markers = (
        "SyntaxError",
        "ImportError",
        "ModuleNotFoundError",
        "UndefinedUnitError",
        "NameError",
        "AttributeError",
        "IndentationError",
    )
    return any(m in output for m in mechanical_markers) and "AssertionError" not in output


def process_one_clause(entry: dict[str, Any], pages: list[str], live: bool) -> dict[str, Any]:
    cid = str(entry["id"])
    best_pdf, excerpt = locate_and_extract_excerpt(entry, pages)
    msgs = build_draft_messages(entry, best_pdf, excerpt)
    resp = call_openrouter(
        messages=msgs,
        task=f"audit_next:{cid}",
        max_tokens=4096,
        json_object=True,
        live=live,
        timeout_sec=90,
        reasoning=False,
    )
    total_cost = float(resp.get("cost_usd") or 0.0)
    spec = parse_llm_json(resp["content"])
    cand_dir, _ = write_candidate_bundle(entry, best_pdf, spec)
    rc, out = run_candidate_pytest(cand_dir)

    if rc != 0 and is_mechanical_code_error(out):
        fix_msgs = [
            msgs[0],
            msgs[1],
            {"role": "assistant", "content": resp["content"][:4000]},
            {
                "role": "user",
                "content": (
                    "The generated module raised a mechanical Python/Pint error (NOT a formula discrepancy):\n"
                    f"{out[-2200:]}\n\n"
                    "Return the corrected full JSON object fixing ONLY the syntax/import/Pint unit error. "
                    "NEVER alter any manual formula, table constant, or worked-example expected value."
                ),
            },
        ]
        fix_resp = call_openrouter(
            messages=fix_msgs,
            task=f"audit_next_fix:{cid}",
            max_tokens=4096,
            json_object=True,
            live=live,
            timeout_sec=90,
            reasoning=False,
        )
        total_cost += float(fix_resp.get("cost_usd") or 0.0)
        resp = fix_resp
        spec = parse_llm_json(fix_resp["content"])
        cand_dir, _ = write_candidate_bundle(entry, best_pdf, spec)
        rc, out = run_candidate_pytest(cand_dir)

    discrepancy_flag = bool(spec.get("manual_discrepancy_detected"))
    discrepancy_note = str(spec.get("discrepancy_note") or "").strip()

    if rc == 0:
        test_status = "discrepancy" if discrepancy_flag else "pass"
    elif "AssertionError" in out or discrepancy_flag:
        test_status = "discrepancy"
        if not discrepancy_note:
            discrepancy_note = "Candidate pytest surfaced an AssertionError against printed values; inspect for potential manual discrepancy."
    else:
        test_status = "error"

    tail_lines = [ln.strip() for ln in out.splitlines() if ln.strip()][-6:]
    joined = " | ".join(tail_lines)
    clean_tail = joined.replace(str(IN_DIR) + "/", "").replace(str(MAIN_DIR) + "/", "")[:500]

    return {
        "id": cid,
        "label": str(entry.get("label") or cid),
        "kind": str(entry.get("kind") or ""),
        "page": int(entry.get("page") or 1),
        "pdf_page": best_pdf,
        "source_queue": str(entry.get("source_queue") or "audit_queue.yaml"),
        "test_status": test_status,
        "pytest_exit_code": rc,
        "pytest_summary": clean_tail,
        "discrepancy_note": discrepancy_note[:400],
        "card_path": f"candidates/{cid}/card.yaml",
        "impl_path": f"candidates/{cid}/clause_impl.py",
        "test_path": f"candidates/{cid}/test_clause.py",
        "llm_sha256": str(resp.get("sha256") or "")[:16],
        "cache_hit": bool(resp.get("cache_hit")),
        "cost_usd": round(total_cost, 6),
        "drafted_at": utc_now_iso(),
    }


def append_runlog(record: dict[str, Any]) -> None:
    RUNLOG_MD.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    line = (
        f"- {ts} · `jurisdictions/in/audit_next.py` staged `{record['id']}` ({record['label']}, PDF p. {record['pdf_page']}) "
        f"→ status `{record['test_status']}` (pytest rc={record['pytest_exit_code']}, cost=${record['cost_usd']:.6f})\n"
    )
    with RUNLOG_MD.open("a", encoding="utf-8") as fh:
        fh.write(line)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=1, help="Maximum clauses to draft in this run (default: 1)")
    ap.add_argument("--clause-id", type=str, default="", help="Specific clause ID to draft/re-draft")
    ap.add_argument("--offline", action="store_true", help="Replay from SHA-256 LLM cache only (no live network call)")
    ap.add_argument("--discover-only", action="store_true", help="Refresh discovered_queue.json and print queue counts")
    ap.add_argument("--status", action="store_true", help="Print queue and staged candidate status without drafting")
    ap.add_argument("--dry-run", action="store_true", help="Show next target clause(s) and source readiness without calling LLM")
    args = ap.parse_args()

    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOCK_FILE.open("a+", encoding="utf-8") as lf:
        try:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another audit_next.py instance holds the lock; exiting cleanly.")
            return 0

        pages = load_part_a_pages()
        implemented = load_implemented_card_ids()
        idx = load_index()
        items_by_id: dict[str, dict[str, Any]] = {str(it["id"]): it for it in idx.get("items") or [] if it.get("id")}
        done_staged = {
            cid for cid, it in items_by_id.items() if it.get("test_status") in {"pass", "discrepancy"}
        }

        q_raw = yaml.safe_load(QUEUE_YAML.read_text(encoding="utf-8")) if QUEUE_YAML.is_file() else {}
        ch2_clauses = [
            {**dict(c), "source_queue": "audit_queue.yaml"}
            for c in ((q_raw.get("active_pilot") or {}).get("clauses") or [])
        ]
        all_ch2_ids = {str(c["id"]) for c in ch2_clauses}
        discovered = discover_subsequent_clauses(pages, implemented | all_ch2_ids)

        ch2_rem = sum(1 for c in ch2_clauses if str(c["id"]) not in (implemented | done_staged))
        disc_rem = sum(1 for c in discovered if str(c["id"]) not in (implemented | done_staged))

        combined_queue = ch2_clauses + discovered
        if args.clause_id:
            targets = [c for c in combined_queue if str(c["id"]) == args.clause_id]
            if not targets:
                raise SystemExit(f"Clause ID {args.clause_id!r} not found in audit_queue.yaml or discovered_queue.json")
        else:
            targets = [
                c for c in combined_queue if str(c["id"]) not in implemented and str(c["id"]) not in done_staged
            ][: max(0, args.limit)]

        if args.discover_only or args.status or args.dry_run:
            summary = {
                "source_pages": len(pages),
                "promoted_clauses": len(implemented),
                "staged_total": len(items_by_id),
                "staged_done": len(done_staged),
                "ch2_remaining": ch2_rem,
                "discovered_total": len(discovered),
                "discovered_remaining": disc_rem,
                "next_targets": [str(t["id"]) for t in targets],
            }
            print(json.dumps(summary, indent=2))
            return 0

        if not targets:
            print("No un-implemented, un-staged clauses remaining in queue.")
            return 0

        processed = 0
        for entry in targets:
            try:
                rec = process_one_clause(entry, pages, live=not args.offline)
            except LLMBudgetOrPolicyError as exc:
                print(f"Stopped cleanly on LLM budget/policy guard for {entry['id']}: {exc}")
                break
            items_by_id[rec["id"]] = rec
            append_runlog(rec)
            processed += 1
            print(
                f"Staged {rec['id']} ({rec['label']}) -> {rec['test_status']} "
                f"[pdf_page={rec['pdf_page']}, rc={rec['pytest_exit_code']}, cost=${rec['cost_usd']:.6f}]"
            )

        done_after = {
            cid for cid, it in items_by_id.items() if it.get("test_status") in {"pass", "discrepancy"}
        }
        ch2_rem = sum(1 for c in ch2_clauses if str(c["id"]) not in (implemented | done_after))
        disc_rem = sum(1 for c in discovered if str(c["id"]) not in (implemented | done_after))
        ordered_items = list(items_by_id.values())
        save_index(ordered_items, ch2_rem, disc_rem)
        print(f"Processed {processed} clause(s); ch2_remaining={ch2_rem}, discovered_remaining={disc_rem}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
