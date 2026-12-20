"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Re-exports the India CPHEEO Pint unit registry under ``exc._units`` for candidate clause compatibility.
"""

from __future__ import annotations

import sys
from pathlib import Path

_IN_DIR = Path(__file__).resolve().parents[1]
if str(_IN_DIR) not in sys.path:
    sys.path.insert(0, str(_IN_DIR))

from _units import (  # noqa: E402, F401
    DIM_AREA,
    DIM_DIMENSIONLESS,
    DIM_FLOW,
    DIM_LENGTH,
    DIM_PER_CAPITA_DEMAND,
    DIM_POP_RATE,
    DIM_POPULATION,
    DIM_TIME,
    DIM_VELOCITY,
    DIM_VOLUME,
    Q_,
    check_dim,
    ureg,
)
