"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Publish guard: blocks any public staging or push until every check passes, including Gate G3 human approval.

P1  Gate G3: ``config/gate_approvals.yaml`` -> ``g3_public_release.approved: true`` with ``approved_by`` and
    ``approved_on``. ``method: file`` (default) = the owner edited the file; ``method: chat`` = the agent recorded
    the owner's explicit chat yes and must include ``evidence`` (question naming G3 + reply, verbatim; see
    PROJECT_SPEC.md, Gate approvals). Skipped only with ``--ci`` (hygiene checks in CI, never a release).
P2  Clean room: no standard/document binaries (.pdf .doc .docx .epub .djvu .xps) or extracted source text in the
    publishable tree; ``sources/`` (raw downloads, gitignored) is never publishable.
P3  Source register: every ``config/sources.yaml`` entry validates; paywalled entries are store: never, sha256 null.
P4  Quotes: every ``pinpoint_quote`` in cards/issues is <= 25 words.
P5  Hygiene: no home-directory paths, tailnet IPs, personal e-mail addresses, tokens or private-network hosts.
P6  Objectivity guard (es_core.objectivity_guard) is clean.
P7  Size: no file over 5 MB in the publishable tree.

Usage:
  python -m es_core.publish_guard --ci           # CI / local hygiene (P2-P7)
  python -m es_core.publish_guard                # full release check (P1-P7); exit 1 blocks staging
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

from es_core import objectivity_guard
from es_core.schema import MAX_PINPOINT_WORDS, validate_source, word_count

ROOT = Path(__file__).resolve().parents[1]
APPROVALS = Path("config/gate_approvals.yaml")
SOURCES = Path("config/sources.yaml")

NEVER_PUBLISH_DIRS = {"sources", "logs", ".venv", "__pycache__", ".git", ".pytest_cache", ".hypothesis", "cache"}
BLOCKED_EXTS = {".pdf", ".doc", ".docx", ".epub", ".djvu", ".xps", ".log", ".pid", ".pem", ".key", ".env"}
TEXT_EXTS = {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".html", ".css", ".js", ".sh", ".txt", ".csv", ".cfg"}
MAX_BYTES = 5 * 1024 * 1024

HYGIENE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("home-directory path", re.compile(r"/home/[a-z_][a-z0-9_-]*/")),
    ("tailnet IP", re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
    ("personal e-mail", re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail|proton)\.[a-z.]+", re.I)),
    ("API key", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{15,}|ghp_[A-Za-z0-9]{20,})\b")),
    ("token assignment", re.compile(r"(?:API_KEY|API_TOKEN|SECRET)\s*=\s*['\"]?[A-Za-z0-9_-]{16,}")),
    ("quick tunnel URL", re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")),
    ("private tailnet host", re.compile(r"\b[a-z0-9-]+\.ts\.net\b")),
)
# Files allowed to *name* the patterns above (they define them).
HYGIENE_EXEMPT = {"es_core/publish_guard.py", "tests/test_publish_guard.py"}


@dataclass(frozen=True)
class Violation:
    rule: str
    path: str
    message: str

    def format(self) -> str:
        return f"[{self.rule}] {self.path}: {self.message}"


def publishable_files(root: Path) -> list[Path]:
    """Files that would be published: ``git ls-files`` when in a repo, else a walk minus never-publish dirs."""
    try:
        res = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True)
        names = [n for n in res.stdout.decode().split("\0") if n]
        files = [root / n for n in names]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in NEVER_PUBLISH_DIRS]
            files += [Path(dirpath) / f for f in filenames]
    # A file git tracks inside a never-publish dir stays in the list on purpose, so check_files flags it.
    return sorted(p for p in files if p.is_file())


def _rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def check_g3(root: Path) -> list[Violation]:
    path = root / APPROVALS
    if not path.is_file():
        return [Violation("P1", str(APPROVALS), "missing; Gate G3 approval cannot be confirmed")]
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    g3 = doc.get("g3_public_release") or {}
    if g3.get("approved") is not True:
        return [Violation("P1", str(APPROVALS), "Gate G3 not approved by the owner: public staging/push is blocked")]
    if not g3.get("approved_by") or not g3.get("approved_on"):
        return [Violation("P1", str(APPROVALS), "G3 approval needs approved_by and approved_on")]
    if g3.get("method", "file") == "chat":
        ev = g3.get("evidence")
        ev = ev if isinstance(ev, list) else [ev] if ev else []
        ok = [e for e in ev if isinstance(e, dict) and str(e.get("question", "")).strip()
              and str(e.get("reply", "")).strip()]
        if not ok:
            return [Violation("P1", str(APPROVALS), "chat approval needs evidence: the gate question and the owner's "
                                                   "reply, verbatim")]
        if not any("G3" in str(e["question"]) for e in ok):
            return [Violation("P1", str(APPROVALS), "chat approval: the recorded question must name Gate G3")]
    elif g3.get("method", "file") != "file":
        return [Violation("P1", str(APPROVALS), "method must be 'chat' or 'file'")]
    return []


def check_files(root: Path, files: Iterable[Path]) -> list[Violation]:
    out: list[Violation] = []
    for p in files:
        rel = _rel(p, root)
        parts = set(Path(rel).parts)
        if parts & NEVER_PUBLISH_DIRS:
            out.append(Violation("P2", rel, "file inside a never-publish directory is tracked"))
            continue
        if p.suffix.lower() in BLOCKED_EXTS:
            out.append(Violation("P2", rel, f"blocked file type {p.suffix}"))
        size = p.stat().st_size
        if size > MAX_BYTES:
            out.append(Violation("P7", rel, f"{size / 1e6:.1f} MB exceeds the 5 MB cap"))
        if p.suffix.lower() in TEXT_EXTS and size < 2_000_000 and rel not in HYGIENE_EXEMPT:
            text = p.read_text(encoding="utf-8", errors="ignore")
            for label, pat in HYGIENE_PATTERNS:
                m = pat.search(text)
                if m:
                    out.append(Violation("P5", rel, f"{label}: {m.group(0)[:60]!r}"))
    return out


def check_sources(root: Path) -> list[Violation]:
    path = root / SOURCES
    if not path.is_file():
        return [Violation("P3", str(SOURCES), "missing source register")]
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: list[Violation] = []
    seen: set[str] = set()
    for src in doc.get("sources", []):
        if src.get("id") in seen:
            out.append(Violation("P3", str(SOURCES), f"duplicate id {src.get('id')}"))
        seen.add(src.get("id"))
        out += [Violation("P3", str(SOURCES), e) for e in validate_source(src)]
    return out


def _walk_quotes(obj: Any) -> Iterable[str]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "pinpoint_quote" and isinstance(v, str):
                yield v
            else:
                yield from _walk_quotes(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_quotes(v)


def check_quotes(root: Path) -> list[Violation]:
    out: list[Violation] = []
    for d in ("cards", "issues", "archetypes"):
        base = root / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.y*ml")):
            try:
                doc = yaml.safe_load(p.read_text(encoding="utf-8"))
            except yaml.YAMLError:
                continue  # reported by the objectivity guard
            for q in _walk_quotes(doc):
                if word_count(q) > MAX_PINPOINT_WORDS:
                    out.append(Violation("P4", _rel(p, root), f"pinpoint_quote has {word_count(q)} words (max 25)"))
    return out


def run(root: Path = ROOT, *, ci: bool = False) -> list[Violation]:
    root = root.resolve()
    files = publishable_files(root)
    out: list[Violation] = [] if ci else check_g3(root)
    out += check_files(root, files)
    out += check_sources(root)
    out += check_quotes(root)
    out += [Violation("P6", f.path, f"{f.rule}: {f.message}") for f in objectivity_guard.run(root)]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ExecutableStandards publish guard")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--ci", action="store_true", help="skip the G3 approval gate (hygiene only; never a release)")
    args = ap.parse_args(argv)
    violations = run(args.root, ci=args.ci)
    for v in violations:
        print(v.format())
    mode = "CI hygiene" if args.ci else "release"
    print(f"publish_guard ({mode}): {'BLOCKED' if violations else 'PASS'} — {len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
