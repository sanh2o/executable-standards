"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Plain-language layer over the archetypes: the question each topic answers, its sliders, the picture that goes with
it, why a jurisdiction has no verdict, and the figures derived from the clause cards for display.

Nothing here holds a limit. ``spec`` turns the cards' bounds into plain numbers in the slider's unit, ``lanes``
finds where along a slider each jurisdiction passes, and ``headline_limits`` reads one comparable figure per
jurisdiction. ``explorer/static/live.js`` repeats ``evaluate`` and ``lanes`` in the browser; a test runs both on
the same inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping

from disciplines.registry import PILOTS
from es_core._units import Q_
from es_core.cards import is_verified
from es_core.comparator import Comparison
from es_core.schema import TIER1_CODES

COUNTRIES = {"US": "United States", "CA": "Canada", "EU": "European Union", "UK": "United Kingdom", "IN": "India",
             "AU": "Australia", "JP": "Japan"}
ORDER = ("US", "CA", "EU", "UK", "IN", "AU", "JP")
KINDS = {
    "GOOD": ("Local conditions", "sage", "The clause cites a measured local condition behind the difference."),
    "BAD": ("Rounding gap", "ochre", "The gap is about the size of a unit conversion, and the texts read give no "
                                     "physical basis for it."),
    "UGLY": ("Mistake in the text", "terra", "One document contradicts itself or keeps a withdrawn value. A test "
                                             "reproduces it."),
    "POLICY_CHOICE": ("Judgement call", "indigo", "The texts set different limits. The size of the gap is stated and "
                                                  "nothing more."),
    "UNCLASSIFIED": ("Not yet reviewed", "muted", "No reviewed finding matches this pattern."),
}


@dataclass(frozen=True)
class Slider:
    param: str
    label: str
    lo: float
    hi: float
    step: float


@dataclass(frozen=True)
class Headline:
    param: str
    side: str  # "max" (largest value allowed) or "min" (smallest value allowed)
    label: str


@dataclass(frozen=True)
class Topic:
    id: str
    group: str
    short: str
    question: str
    note: str
    scene: str
    sliders: tuple[Slider, ...]
    headlines: tuple[Headline, ...]
    ref: Mapping[str, Any]  # the other inputs while a headline limit is read off
    everywhere: Mapping[str, Any] | None  # a design every verified text accepts
    everywhere_text: str
    gaps: Mapping[str, str] = field(default_factory=dict)
    names: Mapping[str, str] = field(default_factory=dict)  # plain names of derived quantities
    say: Mapping[str, tuple[str, str]] = field(default_factory=dict)  # (fails, passes) where numbers would not read well


_AS1428 = "The limits are in AS 1428, which is sold, not free to read."
_EU_STATES = "Set by each member state, not by the EU."
_NCC = "Not read yet: covered by the National Construction Code."
_ADWG = "The guideline site refuses automated reading, so its value has not been checked."

TOPICS: dict[str, Topic] = {t.id: t for t in (
    Topic("residential_private_stair", "At home", "Home stair", "Is this home stair allowed?",
          "Steps inside a private home. Step height is the riser; step depth is the going.", "stair",
          (Slider("riser", "Step height", 100, 240, 1), Slider("going", "Step depth", 140, 380, 1),
           Slider("risers_per_flight", "Steps in one flight", 3, 20, 1)),
          (Headline("riser", "max", "Tallest step"), Headline("going", "min", "Shallowest step depth")),
          {}, {"riser": Q_(175, "mm"), "going": Q_(265, "mm"), "risers_per_flight": Q_(12, "")},
          "175 mm high, 265 mm deep, 12 steps", {"EU": _EU_STATES},
          {"two_r_plus_g": "Twice the height plus the depth", "pitch": "Slope"}),
    Topic("access_ramp", "At home", "Wheelchair ramp", "Is this wheelchair ramp gentle enough?",
          "One straight run with no landing part-way.", "ramp",
          (Slider("rise", "Height to climb", 50, 900, 10), Slider("going", "Length along the ground", 1, 12, 0.1)),
          (Headline("going", "min", "Shortest ramp for a 500 mm climb"),), {"rise": Q_(500, "mm")},
          {"rise": Q_(400, "mm"), "going": Q_(9, "m")}, "400 mm climb over 9 m",
          {"EU": _EU_STATES, "AU": _AS1428},
          {"run_per_rise": "Gradient", "adk_run_ratio": "Gradient for this length"},
          {"run_per_rise": ("steeper than 1 in 12", "no steeper than 1 in 12"),
           "adk_run_ratio": ("steeper than allowed at this length", "gentle enough at this length")}),
    Topic("accessible_door", "At home", "Accessible door", "Is this doorway wide enough?",
          "Clear opening of a door on a wheelchair route, approached straight on.", "door",
          (Slider("clear_width", "Clear width", 600, 1100, 5),), (Headline("clear_width", "min", "Narrowest door"),),
          {}, {"clear_width": Q_(900, "mm")}, "900 mm clear", {"EU": _EU_STATES, "AU": _AS1428}),
    Topic("balcony_guard", "At home", "Balcony guard", "Is this balcony railing high enough?",
          "A railing at an upper-floor balcony or roof edge.", "guard",
          (Slider("guard_height", "Railing height", 800, 1300, 5),),
          (Headline("guard_height", "min", "Lowest railing"),), {}, {"guard_height": Q_(1100, "mm")}, "1100 mm high",
          {"EU": _EU_STATES, "US": "The model residential code refuses automated reading, so it has not been checked."}),
    Topic("bedroom_ceiling", "At home", "Bedroom ceiling", "Is this bedroom ceiling high enough?",
          "An ordinary bedroom without air-conditioning. The US text covers manufactured homes only.", "ceiling",
          (Slider("ceiling_height", "Ceiling height", 1900, 3000, 10),),
          (Headline("ceiling_height", "min", "Lowest ceiling"),), {}, {"ceiling_height": Q_(2750, "mm")},
          "2750 mm high", {"EU": _EU_STATES, "UK": "No minimum in the approved documents read so far."}),
    Topic("drinking_water_lead", "At the tap", "Lead in water", "Is there more lead than allowed?",
          "One sample at the kitchen tap.", "glass", (Slider("lead", "Lead", 0, 15, 0.1),),
          (Headline("lead", "max", "Most lead"),), {}, {"lead": Q_(5, "µg/L")}, "5 µg/L or less",
          {"US": "No limit on a single tap. Utilities must act when 1 sample in 10 goes above 10 µg/L.",
           "AU": _ADWG}),
    Topic("drinking_water_arsenic", "At the tap", "Arsenic in water", "Is there more arsenic than allowed?",
          "The one topic here where every text read agrees.", "glass", (Slider("arsenic", "Arsenic", 0, 60, 0.5),),
          (Headline("arsenic", "max", "Most arsenic"),), {}, {"arsenic": Q_(10, "µg/L")}, "10 µg/L or less",
          {"AU": _ADWG}),
    Topic("drinking_water_fluoride", "At the tap", "Fluoride in water", "Is there more fluoride than allowed?",
          "Upper limits only. Texts on adding fluoride are separate.", "glass",
          (Slider("fluoride", "Fluoride", 0, 5, 0.05),), (Headline("fluoride", "max", "Most fluoride"),), {},
          {"fluoride": Q_(0.8, "mg/L")}, "0.8 mg/L or less", {"AU": _ADWG}),
    Topic("drinking_water_nitrate", "At the tap", "Nitrate in water", "Is there more nitrate than allowed?",
          "The US and Japan count only the nitrogen in it, so their figures look smaller but are close.", "glass",
          (Slider("nitrate", "Nitrate", 0, 60, 0.5), Slider("nitrite", "Nitrite", 0, 4, 0.02)),
          (Headline("nitrate", "max", "Most nitrate"),), {"nitrite": Q_(0, "mg/L")},
          {"nitrate": Q_(44, "mg/L"), "nitrite": Q_(0, "mg/L")}, "44 mg/L or less, no nitrite", {},
          {"nitrate_as_n": "Nitrate counted as nitrogen", "nitrite_as_n": "Nitrite counted as nitrogen",
           "nitrate_plus_nitrite_as_n": "Both counted as nitrogen", "ratio_sum_50_3": "Combined formula"}),
    Topic("drinking_water_pfos", "At the tap", "PFOS in water", "Is there more PFOS than allowed?",
          "PFOS is one of the “forever chemicals”. This sample has no others, since the texts add up different lists.",
          "glass", (Slider("pfos", "PFOS", 0, 120, 1),), (Headline("pfos", "max", "Most PFOS"),), {},
          {"pfos": Q_(4, "ng/L")}, "4 ng/L or less",
          {"UK": "The regulations read have no value for it.", "IN": "The manual read has no value for it.",
           "AU": _ADWG}),
    Topic("workplace_noise", "At work", "Noise at work", "How long can someone work beside this machine?",
          "Noise at the ear without hearing protection. Texts trade time against loudness by two different rules.",
          "noise", (Slider("level", "Loudness", 75, 115, 0.5), Slider("duration", "Time beside it", 0.25, 12, 0.25)),
          (Headline("level", "max", "Loudest 8-hour shift"),), {"duration": Q_(8, "hour")},
          {"level": Q_(85, "dBA"), "duration": Q_(8, "hour")}, "85 dBA for 8 hours",
          {"IN": "Set in state factory rules; no official copy could be opened.",
           "JP": "The ordinance read requires measurement and protection but gives no figure."},
          {"lex_8h_3db": "8-hour average, equal-energy rule", "twa_8h_5db": "8-hour average, US rule"}),
    Topic("truck_weight", "On the road", "Truck weight", "Can this truck use the road?",
          "The same five-axle truck, before any permit.", "truck",
          (Slider("gross_weight", "Total weight", 20, 60, 0.25), Slider("drive_axle", "Weight on the drive axle", 6, 13, 0.05)),
          (Headline("gross_weight", "max", "Heaviest five-axle truck"), Headline("drive_axle", "max", "Heaviest drive axle")),
          {"gross_weight": Q_(30, "tonne"), "drive_axle": Q_(8, "tonne")},
          {"gross_weight": Q_(36, "tonne"), "drive_axle": Q_(9, "tonne")}, "36 t in total, 9 t on the drive axle"),
    Topic("lv_supply_voltage", "At the socket", "Mains supply", "Is this mains supply within limits?",
          "Voltage is shown as a share of the local nominal: 1.00 is 230 V in the UK and 100 V in Japan.", "socket",
          (Slider("voltage_pu", "Voltage, share of nominal", 0.85, 1.15, 0.001),
           Slider("system_frequency", "Frequency", 45, 65, 1)),
          (Headline("voltage_pu", "max", "Highest voltage"), Headline("voltage_pu", "min", "Lowest voltage")),
          {}, None, "None: the UK and Victoria use 50 Hz, the US uses 60 Hz",
          {"EU": "The band is in EN 50160, which is sold, not free to read."},
          {"voltage_at_230v": "Voltage on a 230 V supply", "voltage_at_100v": "Voltage on a 100 V supply",
           "voltage_at_120v": "Voltage on a 120 V supply"}),
)}
GROUPS = tuple(dict.fromkeys(t.group for t in TOPICS.values()))


def num(x: float, digits: int = 4) -> str:
    """Significant digits without an exponent; live.js formats the same way."""
    if x == 0 or not math.isfinite(x):
        return "0" if x == 0 else "—"
    x = float(f"{x:.{digits}g}")
    return f"{x:.10f}".rstrip("0").rstrip(".") if abs(x) < 1000 else f"{x:.0f}"


def unit_of(q) -> str:
    u = f"{q.units:~P}".replace("μ", "µ").replace("/l", "/L")
    return {"deg": "°"}.get(u, u)


def plain(topic: Topic, param: str) -> str:
    return next((s.label for s in topic.sliders if s.param == param), topic.names.get(param, param))


def spec(topic: Topic, comp: Comparison, issues: Mapping[str, Mapping[str, Any]], *, light: bool = False) -> dict[str, Any]:
    """Everything the browser needs, as plain numbers in each quantity's display unit."""
    rules: dict[str, Any] = {}
    for j in ORDER:
        v = comp.verdicts.get(j)
        if v is None:
            continue
        rules[j] = {"verified": v.verified, "bounds": [
            {"p": c.bound.param, "op": c.bound.op, "v": float(c.bound.limit.to(comp.params[c.bound.param].units).magnitude),
             "card": c.bound.card_id} for c in v.checks]}
    out = {"id": topic.id, "scene": topic.scene, "rules": rules,
           "values": {s.param: float(comp.params[s.param].magnitude) for s in topic.sliders},
           "sliders": [{"p": s.param, "label": s.label, "lo": s.lo, "hi": s.hi, "step": s.step} for s in topic.sliders],
           "units": {p: unit_of(q) for p, q in comp.params.items()},
           "names": {p: plain(topic, p) for p in comp.params}, "say": {k: list(v) for k, v in topic.say.items()}}
    if light:
        return out
    out["issues"] = [
        {"id": i["id"], "w": i["jurisdictions"]["works_in"], "f": i["jurisdictions"]["fails_in"]}
        for i in issues.values() if i.get("archetype") == topic.id and isinstance(i.get("jurisdictions"), Mapping)]
    return out


def derive(topic: Topic, values: Mapping[str, float]) -> dict[str, float]:
    arch = PILOTS[topic.id].archetype
    params = arch.resolve({k: Q_(v, arch.parameters[k].units) for k, v in values.items()})
    return {k: float(q.magnitude) for k, q in params.items()}


def _ok(v: float, op: str, lim: float) -> bool:
    if math.isclose(v, lim, rel_tol=1e-9, abs_tol=0.0):
        return True
    return v < lim if op == "<=" else v > lim


def evaluate(sp: Mapping[str, Any], params: Mapping[str, float]) -> dict[str, dict[str, Any]]:
    """Verdict per jurisdiction with the reason in words: the failing bound furthest out, else the closest bound."""
    out = {}
    for j, r in sp["rules"].items():
        worst, best, ok = None, None, True
        for b in r["bounds"]:
            v, lim = params[b["p"]], b["v"]
            passes = _ok(v, b["op"], lim)
            gap = abs(v - lim)
            rel = gap / (abs(lim) or 1.0)
            if not passes:
                ok = False
                if worst is None or rel > worst[0]:
                    worst = (rel, gap, b)
            elif best is None or rel < best[0]:
                best = (rel, gap, b)
        rel, gap, b = worst if worst is not None else best
        out[j] = {"ok": ok, "why": reason(sp, b, gap, ok), "p": b["p"]}
    return out


def reason(sp: Mapping[str, Any], b: Mapping[str, Any], gap: float, ok: bool) -> str:
    unit = sp["units"][b["p"]]
    unit = f" {unit}" if unit and unit != "°" else unit
    kind = "maximum" if b["op"] == "<=" else "minimum"
    name = sp["names"][b["p"]]
    if b["p"] in sp["say"]:
        return f'{name}: {sp["say"][b["p"]][1 if ok else 0]}'
    limit = f'the {num(b["v"])}{unit} {kind}'
    if ok and gap <= 1e-9 * (abs(b["v"]) or 1):
        return f"{name}: exactly at {limit}"
    side = ("below" if ok else "over") if b["op"] == "<=" else ("above" if ok else "under")
    return f"{name}: {num(gap, 3)}{unit.replace("dBA", "dB")} {side} {limit}"


def lanes(topic: Topic, sp: Mapping[str, Any], slider: Slider, values: Mapping[str, float]) -> dict[str, list[tuple[float, float]]]:
    """Per jurisdiction, the intervals of this slider that pass with every other input as given."""
    n = round((slider.hi - slider.lo) / slider.step)
    xs = [slider.lo + (slider.hi - slider.lo) * k / n for k in range(n + 1)]

    def passes(j: str, x: float) -> bool:
        p = derive(topic, {**values, slider.param: x})
        return all(_ok(p[b["p"]], b["op"], b["v"]) for b in sp["rules"][j]["bounds"])

    grid = [derive(topic, {**values, slider.param: x}) for x in xs]
    out = {}
    for j, r in sp["rules"].items():
        flags = [all(_ok(p[b["p"]], b["op"], b["v"]) for b in r["bounds"]) for p in grid]
        segs, start = [], None
        for k, f in enumerate(flags):
            if f and start is None:
                start = xs[k] if k == 0 else _edge(lambda x: passes(j, x), xs[k], xs[k - 1])
            if start is not None and (not f or k == n):
                segs.append((start, xs[k] if f else _edge(lambda x: passes(j, x), xs[k - 1], xs[k])))
                start = None
        out[j] = segs
    return out


def _edge(passes, good: float, bad: float) -> float:
    for _ in range(40):
        mid = (good + bad) / 2
        if passes(mid):
            good = mid
        else:
            bad = mid
    return float(f"{good:.8g}")  # drops the comparator's 1e-9 tolerance from the edge


def lane_label(x: float, unit: str) -> str:
    return f"{x * 60:.0f} min" if unit == "h" and x < 1 else num(x)


@dataclass(frozen=True)
class Limit:
    value: float
    unit: str
    verified: bool
    card_id: str


_LIMITS: list[Any] = [None, {}]


def headline_limits(snap) -> dict[tuple[str, int], dict[str, Limit]]:
    """(topic id, headline index) -> jurisdiction -> Limit, in the slider's unit.

    A bound written on the headline quantity itself is used as printed. Otherwise the limit is found with the
    comparator's own rule set (US nitrate is written as nitrogen, for example), the other inputs held at ``ref``.
    """
    if _LIMITS[0] is snap:
        return _LIMITS[1]
    out: dict[tuple[str, int], dict[str, Limit]] = {}
    for t in TOPICS.values():
        pilot = PILOTS[t.id]
        comp = pilot.module.run(dict(t.ref), cards=snap.cards)
        sp = spec(t, comp, snap.issues, light=True)
        base = dict(sp["values"])
        for i, hl in enumerate(t.headlines):
            sl = next(s for s in t.sliders if s.param == hl.param)
            op = "<=" if hl.side == "max" else ">="
            moved = _moved(t, base, hl.param, sl)
            row: dict[str, Limit] = {}
            for j, r in sp["rules"].items():
                unit = sp["units"][hl.param]
                direct = [b for b in r["bounds"] if b["p"] == hl.param and b["op"] == op]
                if direct:
                    b = (min if op == "<=" else max)(direct, key=lambda b: b["v"])
                    row[j] = Limit(b["v"], unit, r["verified"], b["card"])
                    continue
                related = [b for b in r["bounds"] if b["p"] in moved]
                if not related:
                    continue
                segs = lanes(t, {**sp, "rules": {j: {**r, "bounds": related}}}, sl, base)[j]
                if not segs:
                    continue
                x = segs[-1][1] if hl.side == "max" else segs[0][0]
                if not math.isclose(x, sl.hi if hl.side == "max" else sl.lo):
                    row[j] = Limit(x, unit, r["verified"], related[0]["card"])
            out[(t.id, i)] = row
    _LIMITS[0], _LIMITS[1] = snap, out
    return out


def _moved(t: Topic, base: Mapping[str, float], param: str, sl: Slider) -> set[str]:
    a = derive(t, {**base, param: sl.lo + (sl.hi - sl.lo) * 0.3})
    b = derive(t, {**base, param: sl.lo + (sl.hi - sl.lo) * 0.7})
    return {k for k in a if not math.isclose(a[k], b[k], rel_tol=1e-12, abs_tol=1e-15)}


def unverified_note(snap, topic_id: str, j: str) -> bool:
    return any(not is_verified(c) for c in snap.cards.values()
               if c["jurisdiction"] == j and topic_id in (c.get("archetypes") or []))


assert set(COUNTRIES) == set(TIER1_CODES)

__all__ = ["COUNTRIES", "GROUPS", "KINDS", "ORDER", "TOPICS", "Headline", "Limit", "Slider", "Topic", "derive",
           "evaluate", "headline_limits", "lane_label", "lanes", "num", "plain", "reason", "spec", "unit_of"]
