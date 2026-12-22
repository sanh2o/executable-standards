"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

A small archetype container for topics that need no module of their own.

The first three disciplines keep one module per archetype. Topics whose inputs map straight onto a limit (a lead
concentration, a door width) are ``TopicModule`` objects instead: same ``ARCHETYPE``, ``ARCHETYPE_ID`` and
``run`` interface, so the registry, the findings report and the dashboard treat both alike.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import pint

from es_core.cards import load_cards, rulesets_for
from es_core.comparator import Archetype, Comparison, compare


@dataclass(frozen=True)
class TopicModule:
    ARCHETYPE: Archetype

    @property
    def ARCHETYPE_ID(self) -> str:  # noqa: N802 - mirrors the module constant
        return self.ARCHETYPE.id

    def run(self, overrides: Mapping[str, pint.Quantity] | None = None, cards=None) -> Comparison:
        cards = load_cards() if cards is None else cards
        return compare(self.ARCHETYPE, rulesets_for(self.ARCHETYPE.id, cards), overrides)


__all__ = ["TopicModule"]
