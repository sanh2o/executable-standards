"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``residential_private_stair``: one straight flight in a single dwelling, rectangular treads.

Inputs (pint Quantities):
  riser              rise per step (nosing to nosing, vertical)
  going              horizontal nosing-to-nosing distance per step
  risers_per_flight  number of risers between landings (dimensionless count)

Derived:
  two_r_plus_g       2R + G (the "slope relationship" used by UK and AU texts)
  pitch              atan(R / G)

Assumption (stated on every card): nosing projection is zero, so the tread depth equals the going. Texts that
limit "tread", "tread width without nosing" or "run" are then compared on the same physical dimension.
"""

from __future__ import annotations

import math
from typing import Mapping

import pint

from es_core._units import Q_, clause_boundary
from es_core.cards import load_cards, rulesets_for
from es_core.comparator import Archetype, Comparison, compare

ARCHETYPE_ID = "residential_private_stair"


@clause_boundary(inputs={"riser": "length", "going": "length"}, output="length")
def two_r_plus_g(riser: pint.Quantity, going: pint.Quantity) -> pint.Quantity:
    return 2 * riser + going


@clause_boundary(inputs={"riser": "length", "going": "length"}, output="dimensionless")
def pitch(riser: pint.Quantity, going: pint.Quantity) -> pint.Quantity:
    """Angle of the pitch line, returned in degrees (pint treats angles as dimensionless)."""
    return Q_(math.degrees(math.atan2(riser.to("mm").magnitude, going.to("mm").magnitude)), "degree")


def _derived_2rg(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return two_r_plus_g(p["riser"], p["going"])


def _derived_pitch(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return pitch(p["riser"], p["going"])


ARCHETYPE = Archetype(
    id=ARCHETYPE_ID,
    discipline="life_safety_building",
    title="Residential private stair, 178 mm riser / 254 mm going (7 in / 10 in)",
    parameters={"riser": Q_(178, "mm"), "going": Q_(254, "mm"), "risers_per_flight": Q_(12, "dimensionless")},
    dims={"riser": "length", "going": "length", "risers_per_flight": "dimensionless"},
    derived={"two_r_plus_g": _derived_2rg, "pitch": _derived_pitch},
)


def run(overrides: Mapping[str, pint.Quantity] | None = None, cards=None) -> Comparison:
    cards = load_cards() if cards is None else cards
    return compare(ARCHETYPE, rulesets_for(ARCHETYPE_ID, cards), overrides)
