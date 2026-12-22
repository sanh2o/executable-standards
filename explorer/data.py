"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Read-only data access for the owner dashboard: cards, issues, sources, jurisdictions, gates, git branches and the
last check snapshot. The parsed snapshot is cached and keyed on every YAML file's path and mtime, so an edit to
a card or issue shows on the next request.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from es_core import ACTIVE_DISCIPLINES
from es_core.cards import ROOT, is_verified, load_cards, load_issues
from es_core.schema import TIER1_CODES

STATUS_FILE = ROOT / "logs" / "status.json"
BRANCH_RE = re.compile(r"^(main|eng/[a-z0-9-]+|edition/[a-z0-9.-]+|g\d/[a-z0-9-]+)$")


@dataclass
class IndiaPack:
    clauses: list[dict[str, Any]]
    issues: list[dict[str, Any]]
    queue: dict[str, Any]
    candidates: dict[str, Any] | None


@dataclass
class Snapshot:
    cards: dict[str, dict[str, Any]]
    issues: dict[str, dict[str, Any]]
    sources: dict[str, dict[str, Any]]
    registry: dict[str, Any]
    placeholders: list[dict[str, Any]]
    gates: dict[str, Any]
    india_pack: IndiaPack


def _yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


_CACHE: dict[Path, tuple[tuple, Snapshot]] = {}


def _signature(root: Path) -> tuple:
    files = []
    for sub in ("cards", "issues", "config", "jurisdictions"):
        for p in sorted((root / sub).rglob("*.yaml")):
            st = p.stat()
            files.append((str(p), st.st_mtime_ns, st.st_size))
    idx = root / "jurisdictions" / "in" / "candidates" / "index.json"
    if idx.is_file():
        st = idx.stat()
        files.append((str(idx), st.st_mtime_ns, st.st_size))
    return tuple(files)


def load(root: Path = ROOT) -> Snapshot:
    sig = _signature(root)
    hit = _CACHE.get(root)
    if hit and hit[0] == sig:
        return hit[1]
    snap = _load(root)
    _CACHE[root] = (sig, snap)
    return snap


def _load_india_pack(root: Path) -> IndiaPack:
    base = root / "jurisdictions" / "in"
    clauses = []
    if (base / "clauses").is_dir():
        for p in sorted((base / "clauses").glob("*.yaml")):
            doc = _yaml(p)
            if isinstance(doc, dict):
                clauses.append(doc)
    issues = []
    if (base / "issues").is_dir():
        for p in sorted((base / "issues").glob("*.yaml")):
            doc = _yaml(p)
            if isinstance(doc, dict):
                issues.append(doc)
    queue = _yaml(base / "audit_queue.yaml") if (base / "audit_queue.yaml").is_file() else {}
    candidates = None
    idx = base / "candidates" / "index.json"
    if idx.is_file():
        try:
            candidates = json.loads(idx.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            candidates = None
    return IndiaPack(
        clauses=clauses,
        issues=issues,
        queue=queue if isinstance(queue, dict) else {},
        candidates=candidates if isinstance(candidates, dict) else None,
    )


def _load(root: Path) -> Snapshot:
    srcs = (_yaml(root / "config" / "sources.yaml") or {}).get("sources") or []
    ph = [_yaml(p) for p in sorted((root / "jurisdictions" / "placeholders").glob("*.yaml"))]
    return Snapshot(
        cards=load_cards(root),
        issues={i["id"]: i for i in sorted(load_issues(root), key=lambda i: i["id"])},
        sources={s["id"]: s for s in srcs},
        registry=_yaml(root / "jurisdictions" / "registry.yaml") or {},
        placeholders=[p for p in ph if isinstance(p, dict)],
        gates=_yaml(root / "config" / "gate_approvals.yaml") or {},
        india_pack=_load_india_pack(root),
    )


def coverage(snap: Snapshot) -> dict[str, dict[str, dict[str, int]]]:
    """discipline -> jurisdiction -> {"verified": n, "unverified": n} over cards used by an archetype."""
    out: dict[str, dict[str, dict[str, int]]] = {d: {j: {"verified": 0, "unverified": 0} for j in TIER1_CODES}
                                                 for d in ACTIVE_DISCIPLINES}
    for c in snap.cards.values():
        if c["discipline"] in out and c["jurisdiction"] in out[c["discipline"]] and c.get("archetypes"):
            out[c["discipline"]][c["jurisdiction"]]["verified" if is_verified(c) else "unverified"] += 1
    return out


def funnel(snap: Snapshot) -> dict[str, Any]:
    cards = list(snap.cards.values())
    issues = list(snap.issues.values())
    return {
        "sources": len(snap.sources),
        "sources_hashed": sum(1 for s in snap.sources.values() if s.get("sha256")),
        "sources_excluded": sum(1 for s in snap.sources.values() if s.get("role") == "excluded"),
        "cards": len(cards),
        "cards_verified": sum(1 for c in cards if is_verified(c)),
        "issues": len(issues),
        "by_bucket": dict(Counter(i["bucket"] for i in issues)),
        "by_state": dict(Counter(i["state"] for i in issues)),
    }


def _git(*args: str, root: Path = ROOT) -> str:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
    return r.stdout.strip() if r.returncode == 0 else ""


def branches(root: Path = ROOT) -> list[dict[str, Any]]:
    fmt = "%(refname:short)\x1f%(objectname:short)\x1f%(committerdate:iso-strict)\x1f%(subject)"
    out = []
    for line in _git("for-each-ref", f"--format={fmt}", "refs/heads", root=root).splitlines():
        name, sha, date, subject = (line.split("\x1f") + ["", "", "", ""])[:4]
        if not BRANCH_RE.match(name):
            continue
        ahead = behind = 0
        if name != "main":
            counts = _git("rev-list", "--left-right", "--count", f"main...{name}", root=root).split()
            if len(counts) == 2:
                behind, ahead = int(counts[0]), int(counts[1])
        merged = name != "main" and subprocess.run(["git", "merge-base", "--is-ancestor", name, "main"], cwd=root,
                                                   capture_output=True, timeout=10).returncode == 0
        out.append({"name": name, "sha": sha, "date": date[:16].replace("T", " "), "subject": subject,
                    "ahead": ahead, "behind": behind, "merged": merged})
    order = {"main": 0}
    return sorted(out, key=lambda b: (order.get(b["name"], 1), b["name"]))


def tags(root: Path = ROOT) -> list[dict[str, str]]:
    fmt = ("%(refname:short)\x1f%(if)%(*objectname)%(then)%(*objectname:short)%(else)%(objectname:short)%(end)"
           "\x1f%(creatordate:short)\x1f%(contents:subject)")
    rows = []
    for line in _git("for-each-ref", "--sort=-creatordate", f"--format={fmt}", "refs/tags", root=root).splitlines():
        name, sha, date, subject = (line.split("\x1f") + ["", "", "", ""])[:4]
        rows.append({"name": name, "sha": sha, "date": date, "subject": subject})
    return rows


def head(root: Path = ROOT) -> dict[str, str]:
    return {"branch": _git("rev-parse", "--abbrev-ref", "HEAD", root=root),
            "sha": _git("rev-parse", "--short", "HEAD", root=root),
            "dirty": "yes" if _git("status", "--porcelain", root=root) else "no"}


def check_status(path: Path = STATUS_FILE) -> dict[str, Any] | None:
    """Last result of ``scripts/status_snapshot.py`` (tests and guards), or None if never run."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


__all__ = ["IndiaPack", "Snapshot", "load", "coverage", "funnel", "branches", "tags", "head", "check_status", "STATUS_FILE"]
