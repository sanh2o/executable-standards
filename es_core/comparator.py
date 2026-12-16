"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

"Works in X, Fails in Y" comparator.

An ``Archetype`` is one physical design (e.g. a stair with a 178 mm riser and a 254 mm going) given as pint
Quantities, plus derived quantities (e.g. 2R+G). A ``RuleSet`` is one jurisdiction's bounds for that archetype,
each bound tied to a clause card. ``compare`` evaluates every rule set on identical physical inputs and lists the
(works_in, fails_in) pairs.

The comparator never assigns a GOOD/BAD/UGLY/POLICY_CHOICE bucket by itself. Buckets come only from reviewed
issue records (``issues/ES-ISSUE-NNNN.yaml``); any divergence without one is reported as ``UNCLASSIFIED``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Mapping

import pint

from es_core._units import DIMENSIONS, check_dim, is_quantity

Op = Literal["<=", ">=", "<", ">"]
UNCLASSIFIED = "UNCLASSIFIED"
_REL_TOL = 1e-9  # unit conversion (e.g. 7.75 in -> 196.85 mm) must not flip a boundary case


@dataclass(frozen=True)
class Bound:
    param: str
    op: Op
    limit: pint.Quantity
    card_id: str
    label: str = ""

    def __post_init__(self) -> None:
        if self.op not in ("<=", ">=", "<", ">"):
            raise ValueError(f"unsupported operator {self.op!r}")
        if not is_quantity(self.limit):
            raise TypeError(f"bound on {self.param}: limit must be a pint.Quantity (got {self.limit!r})")


@dataclass(frozen=True)
class CheckResult:
    bound: Bound
    value: pint.Quantity
    passes: bool
    margin: pint.Quantity  # >= 0 means inside the bound, in the limit's units

    def as_dict(self) -> dict[str, Any]:
        return {
            "param": self.bound.param,
            "op": self.bound.op,
            "limit": f"{self.bound.limit:~P}",
            "value": f"{self.value.to(self.bound.limit.units):~P}",
            "margin": f"{self.margin:~P}",
            "passes": self.passes,
            "card_id": self.bound.card_id,
            "label": self.bound.label,
        }


def evaluate_bound(bound: Bound, value: pint.Quantity) -> CheckResult:
    check_dim(value, bound.limit.dimensionality, bound.param)
    v = value.to(bound.limit.units).magnitude
    lim = bound.limit.magnitude
    equal = math.isclose(v, lim, rel_tol=_REL_TOL, abs_tol=0.0)
    if bound.op == "<=":
        ok, margin = (equal or v < lim), lim - v
    elif bound.op == ">=":
        ok, margin = (equal or v > lim), v - lim
    elif bound.op == "<":
        ok, margin = (v < lim and not equal), lim - v
    else:
        ok, margin = (v > lim and not equal), v - lim
    if equal:
        margin = 0.0
    return CheckResult(bound, value, ok, margin * bound.limit.units)


@dataclass(frozen=True)
class Archetype:
    id: str
    discipline: str
    title: str
    parameters: Mapping[str, pint.Quantity]
    dims: Mapping[str, str]
    derived: Mapping[str, Callable[[Mapping[str, pint.Quantity]], pint.Quantity]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name, q in self.parameters.items():
            if name not in self.dims:
                raise KeyError(f"archetype {self.id}: no dimension declared for '{name}'")
            check_dim(q, DIMENSIONS[self.dims[name]], name)

    def resolve(self, overrides: Mapping[str, pint.Quantity] | None = None) -> dict[str, pint.Quantity]:
        params = dict(self.parameters)
        for name, q in (overrides or {}).items():
            if name not in self.dims:
                raise KeyError(f"archetype {self.id}: unknown parameter '{name}'")
            params[name] = check_dim(q, DIMENSIONS[self.dims[name]], name)
        for name, fn in self.derived.items():
            q = fn(params)
            if not is_quantity(q):
                raise TypeError(f"derived '{name}' must return a pint.Quantity")
            params[name] = q
        return params


@dataclass(frozen=True)
class RuleSet:
    jurisdiction: str
    archetype_id: str
    bounds: tuple[Bound, ...]
    applicability: str = ""
    verified: bool = True  # False if any card behind it was not read in the primary text


@dataclass(frozen=True)
class Verdict:
    jurisdiction: str
    passes: bool
    checks: tuple[CheckResult, ...]
    missing: tuple[str, ...] = ()  # parameters a rule needs that the archetype does not provide
    verified: bool = True

    @property
    def failing(self) -> tuple[CheckResult, ...]:
        return tuple(c for c in self.checks if not c.passes)


def evaluate(ruleset: RuleSet, params: Mapping[str, pint.Quantity]) -> Verdict:
    checks: list[CheckResult] = []
    missing: list[str] = []
    for b in ruleset.bounds:
        if b.param not in params:
            missing.append(b.param)
            continue
        checks.append(evaluate_bound(b, params[b.param]))
    ok = not missing and all(c.passes for c in checks)
    return Verdict(ruleset.jurisdiction, ok, tuple(checks), tuple(missing), ruleset.verified)


@dataclass(frozen=True)
class Divergence:
    archetype_id: str
    works_in: str
    fails_in: str
    failing: tuple[CheckResult, ...]
    bucket: str = UNCLASSIFIED
    issue_id: str | None = None
    alternatives: tuple[str, ...] = ()  # other issue records whose pattern also holds


@dataclass(frozen=True)
class Comparison:
    archetype: Archetype
    params: Mapping[str, pint.Quantity]
    verdicts: Mapping[str, Verdict]

    def _pattern_holds(self, works: list[str], fails: list[str]) -> bool:
        for jur in works:
            if jur in self.verdicts and not self.verdicts[jur].passes:
                return False
        for jur in fails:
            if jur in self.verdicts and self.verdicts[jur].passes:
                return False
        return True

    def divergences(self, issues: Iterable[Mapping[str, Any]] = (), *, include_unverified: bool = False,
                    prefer: Iterable[str] = ()) -> list[Divergence]:
        """Every ordered (passes, fails) pair; bucket taken from a matching issue record, if any.

        An issue record applies only if its whole pattern holds for these inputs: every ``works_in`` jurisdiction
        passes and every ``fails_in`` jurisdiction fails (jurisdictions without a verdict are ignored). If several
        records apply, the first in ``prefer`` wins, else the lowest id; the others are kept in ``alternatives``.
        Pairs involving a rule set built from unverified cards are left out unless ``include_unverified``.
        """
        prefer = list(prefer)
        index: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
        for iss in issues:
            if iss.get("archetype") != self.archetype.id:
                continue
            j = iss.get("jurisdictions") or {}
            if not isinstance(j, Mapping):
                continue
            works, fails = _as_list(j.get("works_in")), _as_list(j.get("fails_in"))
            if not self._pattern_holds(works, fails):
                continue
            for w in works:
                for f in fails:
                    index.setdefault((w, f), []).append(iss)
        out: list[Divergence] = []
        for x, vx in sorted(self.verdicts.items()):
            for y, vy in sorted(self.verdicts.items()):
                if not include_unverified and not (vx.verified and vy.verified):
                    continue
                if vx.passes and not vy.passes:
                    cands = sorted(index.get((x, y), []),
                                   key=lambda i: (prefer.index(i["id"]) if i.get("id") in prefer else len(prefer),
                                                  str(i.get("id"))))
                    iss = cands[0] if cands else None
                    out.append(Divergence(self.archetype.id, x, y, vy.failing,
                                          bucket=iss["bucket"] if iss else UNCLASSIFIED,
                                          issue_id=iss.get("id") if iss else None,
                                          alternatives=tuple(str(i.get("id")) for i in cands[1:])))
        return out


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple)) else [v]


def compare(archetype: Archetype, rulesets: Iterable[RuleSet],
            overrides: Mapping[str, pint.Quantity] | None = None) -> Comparison:
    params = archetype.resolve(overrides)
    verdicts: dict[str, Verdict] = {}
    for rs in rulesets:
        if rs.archetype_id != archetype.id:
            raise ValueError(f"rule set {rs.jurisdiction} is for {rs.archetype_id}, not {archetype.id}")
        if rs.jurisdiction in verdicts:
            raise ValueError(f"duplicate rule set for {rs.jurisdiction}")
        verdicts[rs.jurisdiction] = evaluate(rs, params)
    return Comparison(archetype, params, verdicts)


__all__ = ["Archetype", "Bound", "Comparison", "Divergence", "RuleSet", "Verdict", "UNCLASSIFIED",
           "compare", "evaluate", "evaluate_bound"]
