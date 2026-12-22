"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

ExecutableStandards core engine: unit registry, card/issue schema, objectivity and publish guards, comparator.
"""

from __future__ import annotations

DISCLAIMER = (
    "Research, education, and cross-code comparison tool. Not for engineering design. "
    "Always verify against the current official published standard."
)

DISCIPLINES = (
    "civil_water",
    "electrical_grid",
    "life_safety_building",
    "mechanical_thermal",
    "structural_loads",
)

PILOT_DISCIPLINES = ("civil_water", "electrical_grid", "life_safety_building")

# Every discipline with at least one archetype in the registry (mechanical and structural opened at Gate G4).
ACTIVE_DISCIPLINES = DISCIPLINES

__all__ = ["DISCLAIMER", "DISCIPLINES", "PILOT_DISCIPLINES", "ACTIVE_DISCIPLINES"]
