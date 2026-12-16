"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Load clause cards and issue records, and build comparator rule sets from the cards' ``bounds``.

Numbers live in exactly one place, the clause card. A discipline module defines the archetype (its parameters,
dimensions and derived quantities). This module turns the cards that list that archetype into one ``RuleSet``
per jurisdiction.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

import yaml

from es_core._units import Q_
from es_core.comparator import Bound, RuleSet

ROOT = Path(__file__).resolve().parents[1]


def _load_dir(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*.yaml")):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and "id" in doc:
            doc["_path"] = p.relative_to(base.parent).as_posix()
            out.append(doc)
    return out


def load_cards(root: Path = ROOT) -> dict[str, dict[str, Any]]:
    cards = _load_dir(root / "cards")
    ids = [c["id"] for c in cards]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate card ids: {sorted(dupes)}")
    return {c["id"]: c for c in cards}


def load_issues(root: Path = ROOT) -> list[dict[str, Any]]:
    return _load_dir(root / "issues")


def is_verified(card: Mapping[str, Any]) -> bool:
    return (card.get("verification") or {}).get("status") == "verified_primary_text"


def bounds_of(card: Mapping[str, Any]) -> tuple[Bound, ...]:
    return tuple(
        Bound(b["param"], b["op"], Q_(b["value"], b["unit"]), card["id"], b.get("label", ""))
        for b in card.get("bounds") or []
    )


def rulesets_for(archetype_id: str, cards: Mapping[str, Mapping[str, Any]] | Iterable[Mapping[str, Any]],
                 *, jurisdictions: Iterable[str] | None = None) -> list[RuleSet]:
    """One RuleSet per jurisdiction from every card that lists ``archetype_id`` and has bounds."""
    items = cards.values() if isinstance(cards, Mapping) else cards
    by_j: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for c in items:
        if archetype_id in (c.get("archetypes") or []) and c.get("bounds"):
            by_j[c["jurisdiction"]].append(c)
    wanted = set(jurisdictions) if jurisdictions is not None else None
    out: list[RuleSet] = []
    for j in sorted(by_j):
        if wanted is not None and j not in wanted:
            continue
        cs = sorted(by_j[j], key=lambda c: c["id"])
        bounds = tuple(b for c in cs for b in bounds_of(c))
        applicability = "; ".join(str(c.get("applicability", "")).strip() for c in cs if c.get("applicability"))
        out.append(RuleSet(j, archetype_id, bounds, applicability, verified=all(is_verified(c) for c in cs)))
    return out


__all__ = ["load_cards", "load_issues", "rulesets_for", "bounds_of", "is_verified"]
