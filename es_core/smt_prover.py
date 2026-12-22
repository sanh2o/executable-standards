"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Formal Z3 SMT contradiction & feasibility prover for ``ExecutableStandards``.

Compiles ``RuleSet`` bounds across jurisdictions into exact Z3 real-arithmetic
constraints to:
  1. Prove whether ALL jurisdictions for an archetype have a non-empty global
     intersection (if SAT, compute exact min/max feasible parameter intervals via
     ``z3.Optimize``; if UNSAT, extract an unsatisfiable core).
  2. For every ordered pair ``(works_in, fails_in)``, prove whether a physical
     design exists that passes ``works_in`` and fails ``fails_in``. Every SAT
     witness is cross-checked by ``disciplines.<mod>.run(overrides)``.
"""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Any, Callable, Mapping

import pint
import z3

from disciplines.civil_water import contaminants as _contaminants
from disciplines.civil_water import nitrate as _nitrate
from disciplines.electrical_grid import lv_supply as _lv_supply
from disciplines.life_safety_building import access_ramp as _access_ramp
from disciplines.life_safety_building import private_stair as _stair
from disciplines.life_safety_building import room_dimensions as _room_dimensions
from disciplines.mechanical_thermal import workplace_noise as _workplace_noise
from disciplines.structural_loads import truck_weight as _truck_weight
from es_core._units import Q_
from es_core.cards import load_cards, rulesets_for
from es_core.comparator import Bound, RuleSet

ARCHETYPE_SPECS: dict[str, dict[str, Any]] = {
    "residential_private_stair": {
        "runner": _stair.run,
        "inputs": {
            "riser": ("mm", 50.0, 300.0),
            "going": ("mm", 100.0, 500.0),
            "risers_per_flight": ("dimensionless", 1.0, 30.0),
        },
        "int_inputs": {"risers_per_flight"},
        "derived_units": {"two_r_plus_g": "mm", "pitch": "degree"},
    },
    "drinking_water_nitrate": {
        "runner": _nitrate.run,
        "inputs": {
            "nitrate": ("mg/L", 0.0, 200.0),
            "nitrite": ("mg/L", 0.0, 20.0),
        },
        "int_inputs": set(),
        "derived_units": {
            "nitrate_as_n": "mg/L",
            "nitrite_as_n": "mg/L",
            "nitrate_plus_nitrite_as_n": "mg/L",
            "ratio_sum_50_3": "dimensionless",
        },
    },
    "lv_supply_voltage": {
        "runner": _lv_supply.run,
        "inputs": {
            "voltage_pu": ("dimensionless", 0.5, 1.5),
            "system_frequency": ("Hz", 45.0, 65.0),
        },
        "int_inputs": set(),
        "derived_units": {
            "voltage_at_230v": "V",
            "voltage_at_100v": "V",
            "voltage_at_120v": "V",
        },
    },
    "drinking_water_lead": {
        "runner": _contaminants.LEAD.run,
        "inputs": {"lead": ("µg/L", 0.0, 50.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "drinking_water_fluoride": {
        "runner": _contaminants.FLUORIDE.run,
        "inputs": {"fluoride": ("mg/L", 0.0, 10.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "drinking_water_pfos": {
        "runner": _contaminants.PFOS.run,
        "inputs": {"pfos": ("ng/L", 0.0, 200.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "drinking_water_arsenic": {
        "runner": _contaminants.ARSENIC.run,
        "inputs": {"arsenic": ("µg/L", 0.0, 50.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "access_ramp": {
        "runner": _access_ramp.RAMP.run,
        "inputs": {
            "rise": ("mm", 50.0, 1500.0),
            "going": ("m", 0.5, 20.0),
        },
        "int_inputs": set(),
        "derived_units": {"run_per_rise": "dimensionless", "adk_run_ratio": "dimensionless"},
    },
    "accessible_door": {
        "runner": _room_dimensions.DOOR.run,
        "inputs": {"clear_width": ("mm", 400.0, 1500.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "balcony_guard": {
        "runner": _room_dimensions.GUARD.run,
        "inputs": {"guard_height": ("mm", 500.0, 1600.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "bedroom_ceiling": {
        "runner": _room_dimensions.CEILING.run,
        "inputs": {"ceiling_height": ("mm", 1500.0, 4000.0)},
        "int_inputs": set(),
        "derived_units": {},
    },
    "workplace_noise": {
        "runner": _workplace_noise.NOISE.run,
        "inputs": {
            "level": ("dBA", 60.0, 120.0),
            "duration": ("hour", 0.25, 16.0),
        },
        "int_inputs": set(),
        "derived_units": {"lex_8h_3db": "dBA", "twa_8h_5db": "dBA"},
    },
    "truck_weight": {
        "runner": _truck_weight.TRUCK.run,
        "inputs": {
            "gross_weight": ("tonne", 10.0, 60.0),
            "drive_axle": ("tonne", 2.0, 20.0),
        },
        "int_inputs": set(),
        "derived_units": {},
    },
}


def _z3_rat(val: float) -> z3.RatNumRef:
    frac = Fraction(val).limit_denominator(10**9)
    return z3.Q(frac.numerator, frac.denominator)


def _eval_rat(model: z3.ModelRef, var: z3.ArithRef) -> float:
    val = model.eval(var, model_completion=True)
    if z3.is_rational_value(val):
        return float(val.numerator_as_long()) / float(val.denominator_as_long())
    if z3.is_int_value(val):
        return float(val.as_long())
    if z3.is_algebraic_value(val):
        s = val.approx(12).as_decimal(10).rstrip("?")
        return float(s)
    return float(val.as_decimal(10).rstrip("?"))


def _build_vars(archetype_id: str) -> tuple[dict[str, z3.ArithRef], dict[str, z3.ArithRef], list[z3.BoolRef]]:
    spec = ARCHETYPE_SPECS[archetype_id]
    inp: dict[str, z3.ArithRef] = {}
    domain: list[z3.BoolRef] = []
    for name, (_unit, lo, hi) in spec["inputs"].items():
        if archetype_id == "workplace_noise" and name == "duration":
            # Parameterize duration via x = log10(duration / 8h) so both dB averaging laws are exact linear inequalities
            x = z3.Real("log10_dur_ratio")
            inp[name] = x
            domain.append(x >= _z3_rat(math.log10(lo / 8.0)))
            domain.append(x <= _z3_rat(math.log10(hi / 8.0)))
            continue
        v = z3.Int(name) if name in spec["int_inputs"] else z3.Real(name)
        inp[name] = v
        domain.append(v >= _z3_rat(lo))
        domain.append(v <= _z3_rat(hi))

    all_vars: dict[str, z3.ArithRef] = dict(inp)
    if archetype_id == "residential_private_stair":
        all_vars["two_r_plus_g"] = 2 * inp["riser"] + inp["going"]
    elif archetype_id == "drinking_water_nitrate":
        f_no3 = _z3_rat(_nitrate.M_N / _nitrate.M_NO3)
        f_no2 = _z3_rat(_nitrate.M_N / _nitrate.M_NO2)
        all_vars["nitrate_as_n"] = inp["nitrate"] * f_no3
        all_vars["nitrite_as_n"] = inp["nitrite"] * f_no2
        all_vars["nitrate_plus_nitrite_as_n"] = all_vars["nitrate_as_n"] + all_vars["nitrite_as_n"]
        all_vars["ratio_sum_50_3"] = inp["nitrate"] / _z3_rat(50.0) + inp["nitrite"] / _z3_rat(3.0)
    elif archetype_id == "lv_supply_voltage":
        all_vars["voltage_at_230v"] = inp["voltage_pu"] * _z3_rat(230.0)
        all_vars["voltage_at_100v"] = inp["voltage_pu"] * _z3_rat(100.0)
        all_vars["voltage_at_120v"] = inp["voltage_pu"] * _z3_rat(120.0)
    elif archetype_id == "access_ramp":
        all_vars["run_per_rise"] = inp["going"] * _z3_rat(1000.0) / inp["rise"]
        req_denom = z3.If(inp["going"] > _z3_rat(2.0), _z3_rat(10.0) + inp["going"], _z3_rat(12.0))
        all_vars["adk_run_ratio"] = all_vars["run_per_rise"] / req_denom
    elif archetype_id == "workplace_noise":
        x = inp["duration"]
        all_vars["lex_8h_3db"] = inp["level"] + _z3_rat(10.0) * x
        all_vars["twa_8h_5db"] = inp["level"] + _z3_rat(5.0 / math.log10(2.0)) * x
    return inp, all_vars, domain


def _canonical_unit(archetype_id: str, param: str) -> str:
    spec = ARCHETYPE_SPECS[archetype_id]
    if param in spec["inputs"]:
        return spec["inputs"][param][0]
    return spec["derived_units"][param]


def _encode_bound(
    archetype_id: str,
    bound: Bound,
    all_vars: Mapping[str, z3.ArithRef],
    *,
    margin_eps: float = 0.0,
) -> z3.BoolRef:
    unit = _canonical_unit(archetype_id, bound.param)
    lim_val = float(bound.limit.to(unit).magnitude)

    if bound.param == "pitch":
        # Linearized exact monotone relation for riser > 0, going > 0, 0 < deg < 90
        tan_val = _z3_rat(math.tan(math.radians(lim_val)))
        riser, going = all_vars["riser"], all_vars["going"]
        eps = _z3_rat(margin_eps)
        if bound.op == "<=":
            return riser <= tan_val * going - eps if margin_eps > 0 else riser <= tan_val * going
        if bound.op == "<":
            return riser < tan_val * going - eps
        if bound.op == ">=":
            return riser >= tan_val * going + eps if margin_eps > 0 else riser >= tan_val * going
        return riser > tan_val * going + eps

    v = all_vars[bound.param]
    lim = _z3_rat(lim_val)
    eps = _z3_rat(margin_eps)
    # Integer inputs ignore fractional margin_eps
    is_int = z3.is_int(v)
    if is_int:
        eps = z3.IntVal(0)
    if bound.op == "<=":
        return v <= lim if (margin_eps == 0.0 or is_int) else v <= lim - eps
    if bound.op == "<":
        return v < lim - eps if not is_int else v < lim
    if bound.op == ">=":
        return v >= lim if (margin_eps == 0.0 or is_int) else v >= lim + eps
    return v > lim + eps if not is_int else v > lim


def _equality_params(rs: RuleSet) -> set[str]:
    lows = {b.param: float(b.limit.magnitude) for b in rs.bounds if b.op == ">="}
    highs = {b.param: float(b.limit.magnitude) for b in rs.bounds if b.op == "<="}
    return {p for p in lows if p in highs and math.isclose(lows[p], highs[p], rel_tol=1e-9)}


def _encode_ruleset(
    archetype_id: str,
    rs: RuleSet,
    all_vars: Mapping[str, z3.ArithRef],
    *,
    margin_eps: float = 0.0,
) -> z3.BoolRef:
    eq_params = _equality_params(rs) if margin_eps > 0 else set()
    clauses = [
        _encode_bound(
            archetype_id,
            b,
            all_vars,
            margin_eps=0.0 if b.param in eq_params else margin_eps,
        )
        for b in rs.bounds
    ]
    return z3.And(*clauses) if clauses else z3.BoolVal(True)


def _model_to_overrides(
    archetype_id: str,
    inp_vars: Mapping[str, z3.ArithRef],
    model: z3.ModelRef,
) -> tuple[dict[str, float], dict[str, pint.Quantity]]:
    spec = ARCHETYPE_SPECS[archetype_id]
    plain: dict[str, float] = {}
    qty: dict[str, pint.Quantity] = {}
    for name, (unit, _lo, _hi) in spec["inputs"].items():
        val = _eval_rat(model, inp_vars[name])
        if archetype_id == "workplace_noise" and name == "duration":
            val = round(8.0 * (10.0 ** val), 6)
        elif name in spec["int_inputs"]:
            val = float(int(round(val)))
        else:
            val = round(val, 6)
        plain[name] = val
        qty[name] = Q_(val, unit)
    return plain, qty


def prove_global_intersection(archetype_id: str, cards=None, *, verified_only: bool = False) -> dict[str, Any]:
    cards = load_cards() if cards is None else cards
    rsets = [r for r in rulesets_for(archetype_id, cards) if (not verified_only or r.verified)]
    inp, all_vars, domain = _build_vars(archetype_id)

    s = z3.Solver()
    for d in domain:
        s.add(d)
    for rs in rsets:
        s.assert_and_track(_encode_ruleset(archetype_id, rs, all_vars), z3.Bool(f"J_{rs.jurisdiction}"))

    chk = s.check()
    if chk == z3.unsat:
        core = sorted(str(c).removeprefix("J_") for c in s.unsat_core())
        return {
            "archetype_id": archetype_id,
            "verified_only": verified_only,
            "jurisdictions": [r.jurisdiction for r in rsets],
            "status": "UNSAT",
            "unsat_core": core,
            "feasible_intervals": {},
        }

    spec = ARCHETYPE_SPECS[archetype_id]
    intervals: dict[str, dict[str, Any]] = {}
    for name, (unit, _lo, _hi) in spec["inputs"].items():
        opt_lo = z3.Optimize()
        opt_hi = z3.Optimize()
        for d in domain:
            opt_lo.add(d)
            opt_hi.add(d)
        for rs in rsets:
            con = _encode_ruleset(archetype_id, rs, all_vars)
            opt_lo.add(con)
            opt_hi.add(con)
        h_lo = opt_lo.minimize(inp[name])
        h_hi = opt_hi.maximize(inp[name])
        lo_val = _eval_rat(opt_lo.model(), inp[name]) if opt_lo.check() == z3.sat else None
        hi_val = _eval_rat(opt_hi.model(), inp[name]) if opt_hi.check() == z3.sat else None
        if archetype_id == "workplace_noise" and name == "duration":
            lo_val = 8.0 * (10.0 ** lo_val) if lo_val is not None else None
            hi_val = 8.0 * (10.0 ** hi_val) if hi_val is not None else None
        intervals[name] = {
            "unit": unit,
            "min": round(lo_val, 4) if lo_val is not None else None,
            "max": round(hi_val, 4) if hi_val is not None else None,
        }

    return {
        "archetype_id": archetype_id,
        "verified_only": verified_only,
        "jurisdictions": [r.jurisdiction for r in rsets],
        "status": "SAT",
        "unsat_core": [],
        "feasible_intervals": intervals,
    }


def prove_pairwise_matrix(archetype_id: str, cards=None) -> dict[str, Any]:
    cards = load_cards() if cards is None else cards
    rsets = rulesets_for(archetype_id, cards)
    runner = ARCHETYPE_SPECS[archetype_id]["runner"]
    inp, all_vars, domain = _build_vars(archetype_id)

    pairs: list[dict[str, Any]] = []
    verified_witnesses = 0
    strict_subsets: list[list[str]] = []

    for r_ok in rsets:
        for r_bad in rsets:
            if r_ok.jurisdiction == r_bad.jurisdiction:
                continue
            s = z3.Solver()
            for d in domain:
                s.add(d)
            s.add(_encode_ruleset(archetype_id, r_ok, all_vars))
            s.add(z3.Not(_encode_ruleset(archetype_id, r_bad, all_vars)))
            if s.check() == z3.unsat:
                strict_subsets.append([r_ok.jurisdiction, r_bad.jurisdiction])
                pairs.append({
                    "works_in": r_ok.jurisdiction,
                    "fails_in": r_bad.jurisdiction,
                    "status": "UNSAT",
                    "strict_subset_proven": True,
                    "witness": None,
                    "comparator_verified": True,
                })
                continue

            # Try strict interior witness first so 4-decimal rounding stays cleanly inside/outside
            plain: dict[str, float] | None = None
            qty: dict[str, pint.Quantity] | None = None
            for eps in (1e-2, 1e-3, 1e-4, 0.0):
                s2 = z3.Solver()
                for d in domain:
                    s2.add(d)
                s2.add(_encode_ruleset(archetype_id, r_ok, all_vars, margin_eps=eps))
                if eps > 0:
                    # Push at least one bound of fails_in strictly outside by eps
                    neg_clauses = []
                    for b in r_bad.bounds:
                        neg_clauses.append(z3.Not(_encode_bound(archetype_id, b, all_vars, margin_eps=-eps)))
                    s2.add(z3.Or(*neg_clauses))
                else:
                    s2.add(z3.Not(_encode_ruleset(archetype_id, r_bad, all_vars)))
                if s2.check() == z3.sat:
                    p_cand, q_cand = _model_to_overrides(archetype_id, inp, s2.model())
                    cmp = runner(q_cand, cards=cards)
                    if cmp.verdicts[r_ok.jurisdiction].passes and not cmp.verdicts[r_bad.jurisdiction].passes:
                        plain, qty = p_cand, q_cand
                        break

            if plain is None:
                # Fallback: unrounded exact model check
                p_cand, q_cand = _model_to_overrides(archetype_id, inp, s.model())
                cmp = runner(q_cand, cards=cards)
                comp_ok = bool(cmp.verdicts[r_ok.jurisdiction].passes and not cmp.verdicts[r_bad.jurisdiction].passes)
                plain = p_cand
            else:
                comp_ok = True

            if comp_ok:
                verified_witnesses += 1
            pairs.append({
                "works_in": r_ok.jurisdiction,
                "fails_in": r_bad.jurisdiction,
                "status": "SAT",
                "strict_subset_proven": False,
                "witness": plain,
                "comparator_verified": comp_ok,
            })

    return {
        "archetype_id": archetype_id,
        "jurisdictions": [r.jurisdiction for r in rsets],
        "total_pairs": len(pairs),
        "sat_pairs": sum(1 for p in pairs if p["status"] == "SAT"),
        "strict_subset_pairs": len(strict_subsets),
        "strict_subsets": strict_subsets,
        "verified_witnesses": verified_witnesses,
        "pairs": pairs,
    }


def run_full_smt_audit(cards=None) -> dict[str, Any]:
    cards = load_cards() if cards is None else cards
    archetypes: dict[str, Any] = {}
    for aid in ARCHETYPE_SPECS:
        archetypes[aid] = {
            "global_all": prove_global_intersection(aid, cards=cards, verified_only=False),
            "global_verified": prove_global_intersection(aid, cards=cards, verified_only=True),
            "pairwise": prove_pairwise_matrix(aid, cards=cards),
        }
    return {
        "schema_version": "1.0",
        "solver": f"Z3 {z3.get_version_string()}",
        "disclaimer": "Research, education, and cross-code comparison tool. Not for engineering design.",
        "archetypes": archetypes,
    }
