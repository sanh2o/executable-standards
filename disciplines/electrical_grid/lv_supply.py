"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``lv_supply_voltage``: the steady-state voltage at a single-phase domestic supply point, and the
nominal frequency of the system a device is built for.

Inputs:
  voltage_pu        measured voltage / nominal voltage of the service (dimensionless)
  system_frequency  nominal frequency the device or installation is designed for (Hz)

Derived (so that texts written in volts on different nominal systems can be compared on one input):
  voltage_at_230v = voltage_pu x 230 V,  voltage_at_100v = voltage_pu x 100 V,  voltage_at_120v = voltage_pu x 120 V

Assumption (stated on every card): a jurisdiction's band is compared at the same per-unit deviation from its
own nominal voltage. This compares tolerance bands, not the nominal voltages themselves.
"""

from __future__ import annotations

from typing import Mapping

import pint

from es_core._units import Q_, clause_boundary
from es_core.cards import load_cards, rulesets_for
from es_core.comparator import Archetype, Comparison, compare

ARCHETYPE_ID = "lv_supply_voltage"
NOMINALS = {"voltage_at_230v": Q_(230, "V"), "voltage_at_100v": Q_(100, "V"), "voltage_at_120v": Q_(120, "V")}


@clause_boundary(inputs={"voltage": "voltage", "nominal": "voltage"}, output="dimensionless")
def per_unit(voltage: pint.Quantity, nominal: pint.Quantity) -> pint.Quantity:
    return (voltage / nominal).to("dimensionless")


@clause_boundary(inputs={"pu": "dimensionless", "nominal": "voltage"}, output="voltage")
def volts(pu: pint.Quantity, nominal: pint.Quantity) -> pint.Quantity:
    return (pu * nominal).to("V")


def _at(nominal: pint.Quantity):
    return lambda p: volts(p["voltage_pu"], nominal)


ARCHETYPE = Archetype(
    id=ARCHETYPE_ID,
    discipline="electrical_grid",
    title="Domestic LV supply at 1.0652 per unit (245 V on a 230 V service), device built for 50 Hz",
    parameters={"voltage_pu": Q_(245 / 230, "dimensionless"), "system_frequency": Q_(50, "Hz")},
    dims={"voltage_pu": "dimensionless", "system_frequency": "frequency"},
    derived={name: _at(nom) for name, nom in NOMINALS.items()},
)


def run(overrides: Mapping[str, pint.Quantity] | None = None, cards=None) -> Comparison:
    cards = load_cards() if cards is None else cards
    return compare(ARCHETYPE, rulesets_for(ARCHETYPE_ID, cards), overrides)
