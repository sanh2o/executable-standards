"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Unit engine: bare numbers rejected at clause boundaries, dimensions enforced, conversions stable.
"""

from __future__ import annotations

import pint
import pytest
from hypothesis import given
from hypothesis import strategies as st

from es_core._units import DIMENSIONS, Q_, check_dim, clause_boundary, parse_quantity, ureg

finite = st.floats(min_value=1e-6, max_value=1e6, allow_nan=False, allow_infinity=False)


@clause_boundary(inputs={"riser": "length", "going": "length"}, output="length")
def two_r_plus_g(riser, going):
    return 2 * riser + going


@clause_boundary(inputs={"riser": "length", "going": "length"}, output="length")
def broken_returns_ratio(riser, going):
    return riser / going  # wrong output dimension on purpose


def test_bare_float_rejected():
    with pytest.raises(TypeError, match="pint.Quantity"):
        two_r_plus_g(178.0, Q_(254, "mm"))


def test_bare_int_rejected_by_check_dim():
    with pytest.raises(TypeError):
        check_dim(5, "length", "x")


def test_wrong_dimension_rejected():
    with pytest.raises(pint.DimensionalityError):
        two_r_plus_g(Q_(178, "mm"), Q_(254, "second"))


def test_output_dimension_enforced():
    with pytest.raises(pint.DimensionalityError):
        broken_returns_ratio(Q_(178, "mm"), Q_(254, "mm"))


def test_mixed_units_compute_correctly():
    assert two_r_plus_g(Q_(7, "inch"), Q_(10, "inch")).to("mm").magnitude == pytest.approx(609.6)


def test_decorator_rejects_unknown_argument_name():
    with pytest.raises(TypeError, match="unknown arguments"):
        @clause_boundary(inputs={"nope": "length"})
        def f(x):
            return x


@pytest.mark.parametrize("text,dim", [
    ("178 mm", "length"),
    ("230 V", "voltage"),
    ("50 Hz", "frequency"),
    ("50 mg/L", "mass_concentration"),
    ("0.3 W/m**2/K", "u_value"),
    ("40 degC", "temperature"),
    ("1 / 12", None),
])
def test_parse_quantity_dimensions(text, dim):
    if dim is None:
        with pytest.raises(ValueError):
            parse_quantity(text)
        return
    q = parse_quantity(text)
    assert q.dimensionality == DIMENSIONS[dim]


def test_parse_quantity_from_card_mapping():
    assert parse_quantity({"value": 254, "unit": "mm"}) == Q_(254, "mm")


def test_temperature_offset_units_convert():
    assert Q_(40, "degC").to("K").magnitude == pytest.approx(313.15)


def test_custom_units_defined():
    assert Q_(1, "MLD").to("L/day").magnitude == pytest.approx(1e6)
    assert Q_(1, "cumec").to("L/s").magnitude == pytest.approx(1000)
    assert ureg.LPCD.dimensionality == DIMENSIONS["per_capita_demand"]


@given(r=finite, g=finite)
def test_unit_choice_does_not_change_result(r, g):
    mm = two_r_plus_g(Q_(r, "mm"), Q_(g, "mm"))
    inch = two_r_plus_g(Q_(r / 25.4, "inch"), Q_(g / 25.4, "inch"))
    assert inch.to("mm").magnitude == pytest.approx(mm.magnitude, rel=1e-9)


@given(r=finite, g=finite, k=st.floats(min_value=1.0, max_value=10.0))
def test_two_r_plus_g_monotonic(r, g, k):
    base = two_r_plus_g(Q_(r, "mm"), Q_(g, "mm"))
    assert two_r_plus_g(Q_(r * k, "mm"), Q_(g, "mm")) >= base
