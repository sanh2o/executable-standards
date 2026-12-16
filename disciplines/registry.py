"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

The pilot archetypes and their named scenarios, shared by ``scripts/findings_report.py`` and the dashboard.

A scenario is a set of parameter overrides that reproduces one or more issue records; the dashboard links an
issue page to its scenario in the comparator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import ModuleType
from typing import Mapping

import pint

from disciplines.civil_water import nitrate
from disciplines.electrical_grid import lv_supply
from disciplines.life_safety_building import private_stair
from es_core._units import Q_


@dataclass(frozen=True)
class Scenario:
    key: str
    label: str
    overrides: Mapping[str, pint.Quantity] = field(default_factory=dict)
    issues: tuple[str, ...] = ()


@dataclass(frozen=True)
class Pilot:
    module: ModuleType
    scenarios: tuple[Scenario, ...]

    @property
    def archetype(self):
        return self.module.ARCHETYPE

    @property
    def id(self) -> str:
        return self.module.ARCHETYPE_ID

    @property
    def discipline(self) -> str:
        return self.module.ARCHETYPE.discipline


PILOTS: dict[str, Pilot] = {p.id: p for p in (
    Pilot(private_stair, (
        Scenario("default", "178 / 254 mm stair, 12 risers", {}, ("ES-ISSUE-0002", "ES-ISSUE-0004")),
        Scenario("jp-steep", "220 / 200 mm stair (Japanese dwelling proviso)",
                 {"riser": Q_(220, "mm"), "going": Q_(200, "mm")}, ("ES-ISSUE-0003",)),
    )),
    Pilot(nitrate, (
        Scenario("default", "Nitrate 47 mg/L, no nitrite", {}, ("ES-ISSUE-0010",)),
        Scenario("band", "Nitrate 44.6 mg/L (inside the 44.27–45 band)", {"nitrate": Q_(44.6, "mg/L")},
                 ("ES-ISSUE-0011",)),
        Scenario("nitrite", "Nitrate 40 + nitrite 0.5 mg/L", {"nitrate": Q_(40, "mg/L"), "nitrite": Q_(0.5, "mg/L")},
                 ("ES-ISSUE-0012",)),
        Scenario("ratio", "Nitrate 45 + nitrite 0.5 mg/L (UK combined formula)",
                 {"nitrate": Q_(45, "mg/L"), "nitrite": Q_(0.5, "mg/L")}, ("ES-ISSUE-0013",)),
    )),
    Pilot(lv_supply, (
        Scenario("default", "245 V on 230 V (1.0652 pu), 50 Hz device", {}, ("ES-ISSUE-0020",)),
        Scenario("low", "216.1 V on 230 V (lower-threshold band)", {"voltage_pu": Q_(216.1 / 230, "")},
                 ("ES-ISSUE-0022",)),
        Scenario("high", "1.08 pu (upper tolerance)", {"voltage_pu": Q_(1.08, "")}, ("ES-ISSUE-0023",)),
        Scenario("60hz", "1.00 pu, 60 Hz device", {"voltage_pu": Q_(1.0, ""), "system_frequency": Q_(60, "Hz")},
                 ("ES-ISSUE-0021",)),
    )),
)}


def scenario_for_issue(issue_id: str) -> tuple[Pilot, Scenario] | None:
    for p in PILOTS.values():
        for s in p.scenarios:
            if issue_id in s.issues:
                return p, s
    return None


__all__ = ["PILOTS", "Pilot", "Scenario", "scenario_for_issue"]
