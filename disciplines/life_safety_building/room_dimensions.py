"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Single-dimension building archetypes: balcony guard height, bedroom ceiling height, clear door width.
"""

from __future__ import annotations

from es_core._units import Q_
from es_core.comparator import Archetype
from es_core.topic import TopicModule


def _topic(aid: str, param: str, mm: float, title: str) -> TopicModule:
    return TopicModule(Archetype(id=aid, discipline="life_safety_building", title=title,
                                 parameters={param: Q_(mm, "mm")}, dims={param: "length"}))


GUARD = _topic("balcony_guard", "guard_height", 1000, "Guard on an upper-floor apartment balcony, 1000 mm high")
CEILING = _topic("bedroom_ceiling", "ceiling_height", 2400, "Bedroom with a flat ceiling at 2400 mm")
DOOR = _topic("accessible_door", "clear_width", 800, "Door on a wheelchair route in a new public building, 800 mm clear")

__all__ = ["GUARD", "CEILING", "DOOR"]
