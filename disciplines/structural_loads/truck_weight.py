"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``truck_weight``: a five-axle articulated truck (two-axle tractor, tri-axle semi-trailer with a 2.6 m
spread, dual tyres on the drive axle) in normal trunk-road use, without a permit.

Inputs are the gross weight and the weight on the single drive axle. Where a text limits a vehicle by the sum of its
axle-group limits, the clause card carries that sum for this vehicle and shows the addition in the label.
"""

from __future__ import annotations

from es_core._units import Q_
from es_core.comparator import Archetype
from es_core.topic import TopicModule

TRUCK = TopicModule(Archetype(
    id="truck_weight", discipline="structural_loads",
    title="Five-axle articulated truck: 40 t gross, 11 t on the drive axle",
    parameters={"gross_weight": Q_(40, "tonne"), "drive_axle": Q_(11, "tonne")},
    dims={"gross_weight": "mass", "drive_axle": "mass"},
))

__all__ = ["TRUCK"]
