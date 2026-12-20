"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Shared Pint unit registry and dimensional enforcement helpers for the India CPHEEO 2024 water-supply pack.
"""

from __future__ import annotations

import pint

ureg = pint.UnitRegistry()
Q_ = ureg.Quantity

# Water-supply engineering units
ureg.define("capita = [population]")
ureg.define("census_decade = 10 * year")
ureg.define("LPCD = liter / capita / day")
ureg.define("MLD = 1e6 * liter / day")
ureg.define("cumec = meter ** 3 / second")
ureg.define("kiloliter = 1000 * liter = kL")

DIM_POPULATION = ureg.capita.dimensionality
DIM_TIME = ureg.year.dimensionality
DIM_POP_RATE = (ureg.capita / ureg.year).dimensionality
DIM_LENGTH = ureg.meter.dimensionality
DIM_AREA = (ureg.meter ** 2).dimensionality
DIM_VOLUME = ureg.liter.dimensionality
DIM_FLOW = (ureg.meter ** 3 / ureg.second).dimensionality
DIM_PER_CAPITA_DEMAND = ureg.LPCD.dimensionality
DIM_VELOCITY = (ureg.meter / ureg.second).dimensionality
DIM_DIMENSIONLESS = ureg.dimensionless.dimensionality


def check_dim(qty: object, expected_dim: pint.util.UnitsContainer, name: str) -> pint.Quantity:
    """Validate that qty is a pint.Quantity matching expected_dim; reject bare numbers."""
    if not isinstance(qty, pint.Quantity):
        raise TypeError(
            f"{name} must be a pint.Quantity with units (got {type(qty).__name__}: {qty!r})"
        )
    if qty.dimensionality != expected_dim:
        raise pint.DimensionalityError(
            qty.units,
            expected_dim,
            extra_msg=f" for argument '{name}'",
        )
    return qty
