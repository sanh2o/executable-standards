"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Every archetype and its named scenarios, shared by ``scripts/findings_report.py`` and the dashboard.

A scenario is a set of parameter overrides that reproduces one or more issue records; the dashboard links an
issue page to its scenario in the comparator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import ModuleType
from typing import Mapping

import pint

from disciplines.civil_water import contaminants, nitrate
from disciplines.electrical_grid import lv_supply
from disciplines.life_safety_building import access_ramp, private_stair, room_dimensions
from disciplines.mechanical_thermal import workplace_noise
from disciplines.structural_loads import truck_weight
from es_core._units import Q_
from es_core.topic import TopicModule


@dataclass(frozen=True)
class Scenario:
    key: str
    label: str
    overrides: Mapping[str, pint.Quantity] = field(default_factory=dict)
    issues: tuple[str, ...] = ()


@dataclass(frozen=True)
class Pilot:
    module: ModuleType | TopicModule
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
    Pilot(contaminants.LEAD, (
        Scenario("default", "Lead 7 µg/L", {}, ("ES-ISSUE-0014",)),
    )),
    Pilot(contaminants.FLUORIDE, (
        Scenario("default", "Fluoride 1.2 mg/L", {}, ("ES-ISSUE-0016",)),
        Scenario("us-only", "Fluoride 2 mg/L", {"fluoride": Q_(2, "mg/L")}, ("ES-ISSUE-0015",)),
    )),
    Pilot(contaminants.PFOS, (
        Scenario("default", "PFOS 20 ng/L, no other PFAS", {}, ("ES-ISSUE-0017",)),
    )),
    Pilot(contaminants.ARSENIC, (
        Scenario("default", "Arsenic 8 µg/L"),
        Scenario("annex", "Arsenic 30 µg/L (between the two Indian values)", {"arsenic": Q_(30, "µg/L")},
                 ("ES-ISSUE-0018",)),
    )),
    Pilot(access_ramp.RAMP, (
        Scenario("default", "500 mm rise, 6 m run (1 in 12)", {}, ("ES-ISSUE-0005",)),
        Scenario("ten-metre", "500 mm rise, 10 m run (1 in 20)", {"going": Q_(10, "m")}, ("ES-ISSUE-0050",)),
        Scenario("low-rise", "400 mm rise, 9 m run", {"rise": Q_(400, "mm"), "going": Q_(9, "m")}),
    )),
    Pilot(room_dimensions.DOOR, (
        Scenario("default", "800 mm clear width", {}, ("ES-ISSUE-0008",)),
        Scenario("wide", "900 mm clear width", {"clear_width": Q_(900, "mm")}),
    )),
    Pilot(room_dimensions.GUARD, (
        Scenario("default", "1000 mm guard", {}, ("ES-ISSUE-0006",)),
        Scenario("tall", "1100 mm guard", {"guard_height": Q_(1100, "mm")}),
    )),
    Pilot(room_dimensions.CEILING, (
        Scenario("default", "2400 mm ceiling", {}, ("ES-ISSUE-0007",)),
        Scenario("seven-feet", "2110 mm ceiling (between 2.1 m and 7 ft)", {"ceiling_height": Q_(2110, "mm")},
                 ("ES-ISSUE-0009",)),
    )),
    Pilot(workplace_noise.NOISE, (
        Scenario("default", "100 dBA for 2 hours", {}, ("ES-ISSUE-0030",)),
        Scenario("full-shift", "86 dBA for 8 hours", {"level": Q_(86, "dBA"), "duration": Q_(8, "hour")},
                 ("ES-ISSUE-0031",)),
    )),
    Pilot(truck_weight.TRUCK, (
        Scenario("default", "40 t gross, 11 t drive axle", {}, ("ES-ISSUE-0040",)),
        Scenario("axle", "35 t gross, 9.05 t drive axle",
                 {"gross_weight": Q_(35, "tonne"), "drive_axle": Q_(9.05, "tonne")}, ("ES-ISSUE-0041",)),
    )),
)}


def scenario_for_issue(issue_id: str) -> tuple[Pilot, Scenario] | None:
    for p in PILOTS.values():
        for s in p.scenarios:
            if issue_id in s.issues:
                return p, s
    return None


__all__ = ["PILOTS", "Pilot", "Scenario", "scenario_for_issue"]
