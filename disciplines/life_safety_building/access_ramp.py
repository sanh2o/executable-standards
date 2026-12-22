"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``access_ramp``: one straight wheelchair-ramp run with no intermediate landing.

Inputs are the vertical rise and the horizontal going. Derived quantities:
    run_per_rise       = going / rise; a "1 in 12" gradient is 12, and a larger number is a gentler ramp
    adk_run_ratio      = run_per_rise / required, where Approved Document K Diagram 2.1 makes the gentlest
                         acceptable gradient depend on the going: 1:12 up to 2 m, 1:20 at 10 m, linear in between
                         ("1:14 for 4m going or 1:19 for 9m going"), so required = 10 + going in metres
"""

from __future__ import annotations

from typing import Mapping

import pint

from es_core._units import Q_, clause_boundary
from es_core.comparator import Archetype
from es_core.topic import TopicModule

ADK_SHORT_GOING = Q_(2, "m")


@clause_boundary(inputs={"rise": "length", "going": "length"}, output="dimensionless")
def run_per_rise(rise: pint.Quantity, going: pint.Quantity) -> pint.Quantity:
    return (going / rise).to("dimensionless")


@clause_boundary(inputs={"going": "length"}, output="dimensionless")
def adk_required_run_per_rise(going: pint.Quantity) -> pint.Quantity:
    """Approved Document K (2013) Diagram 2.1 with its interpolation note, for goings up to 10 m."""
    g = max(going.to("m").magnitude, ADK_SHORT_GOING.magnitude)
    return Q_(10 + g, "dimensionless")


@clause_boundary(inputs={"rise": "length", "going": "length"}, output="dimensionless")
def adk_run_ratio(rise: pint.Quantity, going: pint.Quantity) -> pint.Quantity:
    return run_per_rise(rise, going) / adk_required_run_per_rise(going)


def _run_per_rise(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return run_per_rise(p["rise"], p["going"])


def _adk(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return adk_run_ratio(p["rise"], p["going"])


RAMP = TopicModule(Archetype(
    id="access_ramp", discipline="life_safety_building",
    title="Wheelchair ramp: 500 mm rise over a 6 m run (1 in 12), no intermediate landing",
    parameters={"rise": Q_(500, "mm"), "going": Q_(6, "m")},
    dims={"rise": "length", "going": "length"},
    derived={"run_per_rise": _run_per_rise, "adk_run_ratio": _adk},
))

__all__ = ["RAMP", "run_per_rise", "adk_required_run_per_rise", "adk_run_ratio"]
