"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Archetype ``workplace_noise``: a steady A-weighted level for a number of hours in one working day.

Two ways of averaging the same exposure over eight hours:
    lex_8h_3db = L + 10 * log10(T / 8)                  equal energy: halving the time offsets 3 dB
    twa_8h_5db = L + 5 * log2(T / 8) = 16.61 * log10    29 CFR 1910.95 Table G-16: halving the time offsets 5 dB
Levels are measured outside any hearing protection.
"""

from __future__ import annotations

import math
from typing import Mapping

import pint

from es_core._units import Q_, clause_boundary
from es_core.comparator import Archetype
from es_core.topic import TopicModule

SHIFT_HOURS = 8.0


@clause_boundary(inputs={"level": "sound_level", "duration": "time"}, output="sound_level")
def lex_8h_3db(level: pint.Quantity, duration: pint.Quantity) -> pint.Quantity:
    hours = duration.to("hour").magnitude
    return Q_(level.to("dBA").magnitude + 10 * math.log10(hours / SHIFT_HOURS), "dBA")


@clause_boundary(inputs={"level": "sound_level", "duration": "time"}, output="sound_level")
def twa_8h_5db(level: pint.Quantity, duration: pint.Quantity) -> pint.Quantity:
    hours = duration.to("hour").magnitude
    return Q_(level.to("dBA").magnitude + 5 * math.log2(hours / SHIFT_HOURS), "dBA")


def _lex(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return lex_8h_3db(p["level"], p["duration"])


def _twa(p: Mapping[str, pint.Quantity]) -> pint.Quantity:
    return twa_8h_5db(p["level"], p["duration"])


NOISE = TopicModule(Archetype(
    id="workplace_noise", discipline="mechanical_thermal",
    title="Machine noise: 100 dBA for 2 hours of the working day",
    parameters={"level": Q_(100, "dBA"), "duration": Q_(2, "hour")},
    dims={"level": "sound_level", "duration": "time"},
    derived={"lex_8h_3db": _lex, "twa_8h_5db": _twa},
))

__all__ = ["NOISE", "lex_8h_3db", "twa_8h_5db"]
