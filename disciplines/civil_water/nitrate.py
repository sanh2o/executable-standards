"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``drinking_water_nitrate``: one tap-water sample with nitrate and nitrite.

Concentrations are entered as mass of the ion per litre (``nitrate`` as NO3-, ``nitrite`` as NO2-). Some texts
state limits "as N" (mass of nitrogen only). pint has no notion of an expression basis, so the conversion is
explicit and stoichiometric, using IUPAC conventional atomic weights N 14.007 and O 15.999:

    NO3- = 62.004 g/mol, NO2- = 46.005 g/mol
    c(as N) = c(as NO3-) * 14.007 / 62.004        (10 mg/L as N = 44.27 mg/L as NO3-)

Derived quantities:
    nitrate_as_n, nitrite_as_n, nitrate_plus_nitrite_as_n
    ratio_sum_50_3 = [nitrate]/50 + [nitrite]/3   (mg/L as NO3- and NO2-; the UK reg 4(2)(d) formula, which the
                                                    card records as formula_constants and a test cross-checks)
"""

from __future__ import annotations

from typing import Mapping

import pint

from es_core._units import Q_, clause_boundary
from es_core.cards import load_cards, rulesets_for
from es_core.comparator import Archetype, Comparison, compare

ARCHETYPE_ID = "drinking_water_nitrate"

M_N = 14.007
M_O = 15.999
M_NO3 = M_N + 3 * M_O  # 62.004
M_NO2 = M_N + 2 * M_O  # 46.005

RATIO_SUM_CONSTANTS = {"nitrate": Q_(50, "mg/L"), "nitrite": Q_(3, "mg/L")}


@clause_boundary(inputs={"c": "mass_concentration"}, output="mass_concentration")
def nitrate_as_n(c: pint.Quantity) -> pint.Quantity:
    """Nitrate (as NO3-) -> nitrate-nitrogen (as N)."""
    return c * (M_N / M_NO3)


@clause_boundary(inputs={"c": "mass_concentration"}, output="mass_concentration")
def nitrate_as_no3(c: pint.Quantity) -> pint.Quantity:
    """Nitrate-nitrogen (as N) -> nitrate (as NO3-)."""
    return c * (M_NO3 / M_N)


@clause_boundary(inputs={"c": "mass_concentration"}, output="mass_concentration")
def nitrite_as_n(c: pint.Quantity) -> pint.Quantity:
    """Nitrite (as NO2-) -> nitrite-nitrogen (as N)."""
    return c * (M_N / M_NO2)


@clause_boundary(inputs={"nitrate": "mass_concentration", "nitrite": "mass_concentration"}, output="dimensionless")
def ratio_sum_50_3(nitrate: pint.Quantity, nitrite: pint.Quantity) -> pint.Quantity:
    """[nitrate]/50 + [nitrite]/3, concentrations in mg/L as NO3- and NO2-."""
    return (nitrate / RATIO_SUM_CONSTANTS["nitrate"] + nitrite / RATIO_SUM_CONSTANTS["nitrite"]).to("dimensionless")


def _derive(name: str):
    def f(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
        if name == "nitrate_as_n":
            return nitrate_as_n(p["nitrate"])
        if name == "nitrite_as_n":
            return nitrite_as_n(p["nitrite"])
        if name == "nitrate_plus_nitrite_as_n":
            return nitrate_as_n(p["nitrate"]) + nitrite_as_n(p["nitrite"])
        if name == "ratio_sum_50_3":
            return ratio_sum_50_3(p["nitrate"], p["nitrite"])
        raise KeyError(name)
    return f


ARCHETYPE = Archetype(
    id=ARCHETYPE_ID,
    discipline="civil_water",
    title="Tap-water sample: nitrate 47 mg/L as NO3-, nitrite 0 mg/L",
    parameters={"nitrate": Q_(47, "mg/L"), "nitrite": Q_(0, "mg/L")},
    dims={"nitrate": "mass_concentration", "nitrite": "mass_concentration"},
    derived={n: _derive(n) for n in ("nitrate_as_n", "nitrite_as_n", "nitrate_plus_nitrite_as_n", "ratio_sum_50_3")},
)


def run(overrides: Mapping[str, pint.Quantity] | None = None, cards=None) -> Comparison:
    cards = load_cards() if cards is None else cards
    return compare(ARCHETYPE, rulesets_for(ARCHETYPE_ID, cards), overrides)
