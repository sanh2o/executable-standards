"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Objectivity & neutrality guard.

Checks, over the project tree (tests/ is not scanned, since tests must name the patterns):

O1  Disclaimer present: module docstring of every ``.py`` under es_core/, disciplines/, archetypes/, explorer/,
    scripts/; ``disclaimer:`` field of every YAML under cards/, issues/, archetypes/, jurisdictions/; text of
    every ``.html`` page under explorer/ and docs/.
O2  Neutral wording: no blame, motive or adequacy verdicts in YAML text fields, Markdown and HTML pages.
O3  POLICY_CHOICE records carry no evaluative comparatives (better/worse/should/excessive/...).
O4  Every card and issue validates against es_core.schema (bucket rules included).

A Markdown/HTML file may explain the rules between ``<!-- OBJECTIVITY-RULES:START -->`` and
``<!-- OBJECTIVITY-RULES:END -->``; text inside that block is not scanned for O2.

Usage:  python -m es_core.objectivity_guard [--root PATH]      exit 0 = clean, 1 = violations
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

from es_core import DISCLAIMER
from es_core.schema import validate_card, validate_issue

ROOT = Path(__file__).resolve().parents[1]
RULES_START = "<!-- OBJECTIVITY-RULES:START -->"
RULES_END = "<!-- OBJECTIVITY-RULES:END -->"

PY_DIRS = ("es_core", "disciplines", "archetypes", "explorer", "scripts")
YAML_DIRS = ("cards", "issues", "archetypes", "jurisdictions")
HTML_DIRS = ("explorer", "docs")
TEXT_DIRS = ("cards", "issues", "archetypes", "jurisdictions", "docs", "explorer")
SKIP_PARTS = {".venv", "__pycache__", ".git", "node_modules", "sources", "logs", ".pytest_cache", ".hypothesis"}

# Blame, motive and unverifiable-adequacy language. Word-boundary, case-insensitive.
BLAME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, re.compile(pat, re.I))
    for label, pat in (
        ("blame", r"\b(negligen\w*|incompeten\w*|careless\w*|sloppy|lazy|blunder\w*|botched)\b"),
        ("blame", r"\b(corrupt\w*|scandal\w*|cover[- ]?up|kickback\w*)\b"),
        ("ridicule", r"\b(absurd\w*|ridiculous\w*|stupid\w*|idiotic|nonsens\w*|laughabl\w*)\b"),
        ("motive", r"\b(deliberately|intentionally|on purpose|lobb(y|ied|ying)|captured by industry)\b"),
        ("motive", r"\b(committee|drafters?|regulators?|authorit(y|ies))\s+(wanted|intended|meant|chose to hide|ignored)\b"),
        ("adequacy verdict", r"\b(too|overly|excessively|dangerously)\s+(high|low|strict|lax|lenient|conservative|permissive)\b"),
        ("adequacy verdict", r"\b(unsafe|dangerous)\s+(code|standard|limit|rule|regulation|value)s?\b"),
    )
)
POLICY_EVALUATIVE = re.compile(
    r"\b(better|worse|best|worst|should|ought|inadequate|excessive|insufficient|wrong|superior|inferior|"
    r"flawed|outdated|unjustified|arbitrary)\b",
    re.I,
)
YAML_TEXT_KEYS = {"summary", "neutral_summary", "quantitative_delta", "notes", "note", "context_note"}


@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    message: str

    def format(self) -> str:
        return f"[{self.rule}] {self.path}: {self.message}"


def _walk(root: Path, dirs: Iterable[str], suffixes: set[str]) -> list[Path]:
    out: list[Path] = []
    for d in dirs:
        base = root / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.suffix.lower() in suffixes and not (set(p.relative_to(root).parts) & SKIP_PARTS):
                out.append(p)
    return out


def _rel(p: Path, root: Path) -> str:
    return str(p.relative_to(root))


def _strip_rules_block(text: str) -> str:
    return re.sub(re.escape(RULES_START) + r".*?" + re.escape(RULES_END), "", text, flags=re.S)


def scan_text(text: str) -> list[tuple[str, str]]:
    """Return (label, matched text) for every blame/motive/adequacy pattern found."""
    hits: list[tuple[str, str]] = []
    for label, pat in BLAME_PATTERNS:
        for m in pat.finditer(text):
            hits.append((label, m.group(0)))
    return hits


def _yaml_strings(obj: Any, key: str | None = None) -> Iterable[tuple[str | None, str]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _yaml_strings(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _yaml_strings(v, key)
    elif isinstance(obj, str):
        yield key, obj


def check_py_disclaimers(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for p in _walk(root, PY_DIRS, {".py"}):
        try:
            doc = ast.get_docstring(ast.parse(p.read_text(encoding="utf-8"))) or ""
        except SyntaxError as e:
            out.append(Finding("O1", _rel(p, root), f"cannot parse: {e}"))
            continue
        if DISCLAIMER not in doc.replace("\n", " "):
            out.append(Finding("O1", _rel(p, root), "module docstring lacks the disclaimer"))
    return out


def check_yaml(root: Path) -> list[Finding]:
    out: list[Finding] = []
    card_ids: set[str] = set()
    card_ver: dict[str, str] = {}
    issues: list[tuple[Path, dict]] = []
    for p in _walk(root, YAML_DIRS, {".yaml", ".yml"}):
        rel = _rel(p, root)
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            out.append(Finding("O1", rel, f"invalid YAML: {e}"))
            continue
        if not isinstance(doc, dict) or doc.get("disclaimer") != DISCLAIMER:
            out.append(Finding("O1", rel, "YAML lacks the exact disclaimer field"))
            if not isinstance(doc, dict):
                continue
        for key, s in _yaml_strings(doc):
            if key == "disclaimer":
                continue
            for label, hit in scan_text(s):
                out.append(Finding("O2", rel, f"{label} wording in '{key}': {hit!r}"))
        top = rel.split("/", 1)[0]
        if top == "cards":
            card_ids.add(str(doc.get("id")))
            card_ver[str(doc.get("id"))] = str((doc.get("verification") or {}).get("status"))
            for e in validate_card(doc):
                out.append(Finding("O4", rel, e))
        elif top == "issues":
            issues.append((p, doc))
    for p, doc in issues:
        rel = _rel(p, root)
        for e in validate_issue(doc, project_root=root, card_ids=card_ids, card_verification=card_ver):
            out.append(Finding("O4", rel, e))
        if doc.get("bucket") == "POLICY_CHOICE":
            for key, s in _yaml_strings(doc):
                if key in YAML_TEXT_KEYS:
                    for m in POLICY_EVALUATIVE.finditer(s):
                        out.append(Finding("O3", rel, f"evaluative word in POLICY_CHOICE '{key}': {m.group(0)!r}"))
    return out


def check_pages(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for p in _walk(root, HTML_DIRS, {".html", ".htm"}):
        text = p.read_text(encoding="utf-8", errors="ignore")
        if DISCLAIMER not in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)):
            out.append(Finding("O1", _rel(p, root), "page does not show the disclaimer"))
    for p in _walk(root, TEXT_DIRS, {".md", ".html", ".htm"}) + [x for x in (root / "README.md",) if x.is_file()]:
        text = _strip_rules_block(p.read_text(encoding="utf-8", errors="ignore"))
        for label, hit in scan_text(text):
            out.append(Finding("O2", _rel(p, root), f"{label} wording: {hit!r}"))
    return out


def run(root: Path = ROOT) -> list[Finding]:
    return check_py_disclaimers(root) + check_yaml(root) + check_pages(root)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[2] if __doc__ else None)
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    findings = run(args.root.resolve())
    for f in findings:
        print(f.format())
    print(f"objectivity_guard: {len(findings)} finding(s) under {args.root}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
