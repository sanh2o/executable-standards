"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Shared pint unit registry and clause-boundary enforcement.

Rule: every value that crosses a clause boundary (into or out of a clause function, an archetype parameter,
or a comparator bound) is a ``pint.Quantity``. Bare ``int``/``float`` values raise ``TypeError``; a wrong
dimension raises ``pint.DimensionalityError``. Use ``Q_(x, "dimensionless")`` for pure ratios.
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable, Mapping

import pint

ureg = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)
Q_ = ureg.Quantity
ureg.formatter.default_format = "~P"

# Units that recur across disciplines and are absent from pint's defaults.
ureg.define("capita = [population]")
ureg.define("LPCD = liter / capita / day")
ureg.define("MLD = 1e6 * liter / day")
ureg.define("cumec = meter ** 3 / second")
# A-weighted sound level. pint's own decibel is a logarithmic unit with offset arithmetic; levels here are plain
# numbers on the dBA scale, and disciplines/mechanical_thermal does the logarithms explicitly.
ureg.define("dBA = [a_weighted_level]")

DIM_DIMENSIONLESS = ureg.dimensionless.dimensionality
DIM_LENGTH = ureg.meter.dimensionality
DIM_AREA = (ureg.meter**2).dimensionality
DIM_VOLUME = ureg.liter.dimensionality
DIM_TIME = ureg.second.dimensionality
DIM_FREQUENCY = ureg.hertz.dimensionality
DIM_ANGLE = ureg.radian.dimensionality  # pint treats radian as dimensionless
DIM_VELOCITY = (ureg.meter / ureg.second).dimensionality
DIM_FLOW = (ureg.meter**3 / ureg.second).dimensionality
DIM_MASS_CONCENTRATION = (ureg.milligram / ureg.liter).dimensionality
DIM_VOLTAGE = ureg.volt.dimensionality
DIM_CURRENT = ureg.ampere.dimensionality
DIM_POWER = ureg.watt.dimensionality
DIM_TEMPERATURE = ureg.kelvin.dimensionality
DIM_PRESSURE = ureg.pascal.dimensionality
DIM_U_VALUE = (ureg.watt / ureg.meter**2 / ureg.kelvin).dimensionality
DIM_PER_CAPITA_DEMAND = ureg.LPCD.dimensionality
DIM_MASS = ureg.kilogram.dimensionality
DIM_SOUND_LEVEL = ureg.dBA.dimensionality

DIMENSIONS: dict[str, Any] = {
    "dimensionless": DIM_DIMENSIONLESS,
    "length": DIM_LENGTH,
    "area": DIM_AREA,
    "volume": DIM_VOLUME,
    "time": DIM_TIME,
    "frequency": DIM_FREQUENCY,
    "velocity": DIM_VELOCITY,
    "flow": DIM_FLOW,
    "mass_concentration": DIM_MASS_CONCENTRATION,
    "voltage": DIM_VOLTAGE,
    "current": DIM_CURRENT,
    "power": DIM_POWER,
    "temperature": DIM_TEMPERATURE,
    "pressure": DIM_PRESSURE,
    "u_value": DIM_U_VALUE,
    "per_capita_demand": DIM_PER_CAPITA_DEMAND,
    "mass": DIM_MASS,
    "sound_level": DIM_SOUND_LEVEL,
}


def is_quantity(value: object) -> bool:
    return isinstance(value, ureg.Quantity)


def check_dim(qty: object, expected_dim: Any, name: str) -> pint.Quantity:
    """Return ``qty`` unchanged if it is a Quantity of ``expected_dim``; reject bare numbers and wrong dimensions."""
    if isinstance(expected_dim, str):
        expected_dim = DIMENSIONS[expected_dim]
    if not is_quantity(qty):
        raise TypeError(f"{name} must be a pint.Quantity with units (got {type(qty).__name__}: {qty!r})")
    if qty.dimensionality != expected_dim:
        raise pint.DimensionalityError(qty.units, expected_dim, extra_msg=f" for argument '{name}'")
    return qty


def parse_quantity(text: str | Mapping[str, Any]) -> pint.Quantity:
    """Parse ``"178 mm"`` or ``{"value": 178, "unit": "mm"}`` (as used in YAML cards) into a Quantity."""
    if isinstance(text, Mapping):
        return Q_(text["value"], text["unit"])
    if isinstance(text, str):
        q = ureg.Quantity(text)
        if not is_quantity(q) or (q.unitless and "dimensionless" not in text):
            raise ValueError(f"no unit in {text!r}; write e.g. '0.5 dimensionless'")
        return q
    raise TypeError(f"cannot parse quantity from {type(text).__name__}")


def clause_boundary(*, inputs: Mapping[str, Any], output: Any | None = None) -> Callable:
    """Decorator: enforce dimensions on named arguments (and optionally on the return value).

    >>> @clause_boundary(inputs={"riser": "length", "going": "length"}, output="length")
    ... def two_r_plus_g(riser, going):
    ...     return 2 * riser + going
    """
    resolved = {k: (DIMENSIONS[v] if isinstance(v, str) else v) for k, v in inputs.items()}
    out_dim = DIMENSIONS[output] if isinstance(output, str) else output

    def wrap(fn: Callable) -> Callable:
        sig = inspect.signature(fn)
        missing = set(resolved) - set(sig.parameters)
        if missing:
            raise TypeError(f"{fn.__name__}: clause_boundary names unknown arguments {sorted(missing)}")

        @functools.wraps(fn)
        def inner(*args: Any, **kwargs: Any) -> Any:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            for name, dim in resolved.items():
                check_dim(bound.arguments[name], dim, name)
            result = fn(*bound.args, **bound.kwargs)
            if out_dim is not None:
                check_dim(result, out_dim, f"{fn.__name__}() return value")
            return result

        inner.__clause_inputs__ = dict(resolved)  # type: ignore[attr-defined]
        inner.__clause_output__ = out_dim  # type: ignore[attr-defined]
        return inner

    return wrap


__all__ = [
    "ureg",
    "Q_",
    "DIMENSIONS",
    "check_dim",
    "clause_boundary",
    "is_quantity",
    "parse_quantity",
] + [n for n in dir() if n.startswith("DIM_")]
