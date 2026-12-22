"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Single-contaminant tap-water archetypes: lead, arsenic, fluoride and PFOS.

Each is one concentration compared with one limit per jurisdiction. Texts that limit a *sum* of PFAS compounds are
evaluated for a sample whose only PFAS is PFOS, so the sum equals the PFOS concentration.
"""

from __future__ import annotations

from es_core._units import Q_
from es_core.comparator import Archetype
from es_core.topic import TopicModule


def _topic(aid: str, param: str, value: float, unit: str, title: str) -> TopicModule:
    return TopicModule(Archetype(id=aid, discipline="civil_water", title=title,
                                 parameters={param: Q_(value, unit)}, dims={param: "mass_concentration"}))


LEAD = _topic("drinking_water_lead", "lead", 7, "µg/L", "Tap-water sample: lead 7 µg/L")
ARSENIC = _topic("drinking_water_arsenic", "arsenic", 8, "µg/L", "Tap-water sample: arsenic 8 µg/L")
FLUORIDE = _topic("drinking_water_fluoride", "fluoride", 1.2, "mg/L", "Tap-water sample: fluoride 1.2 mg/L")
PFOS = _topic("drinking_water_pfos", "pfos", 20, "ng/L", "Tap-water sample: PFOS 20 ng/L, no other PFAS")

__all__ = ["LEAD", "ARSENIC", "FLUORIDE", "PFOS"]
