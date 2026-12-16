"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Server-drawn SVG for the dashboard (no JavaScript). ``band_chart`` draws one "tolerance horizon" per quantity:
each jurisdiction's permitted interval as a band, the evaluated value as one vertical line across all bands.
Only presentation attributes and CSS classes are used, so the page's strict CSP (no inline style) holds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from html import escape as h

import pint

from es_core.comparator import Comparison

W, LEFT, RIGHT, ROW, TOP, BOTTOM = 760, 96, 24, 30, 34, 30


def unit_label(q: pint.Quantity, param: str = "") -> str:
    u = f"{q.units:~P}"
    if u == "deg":
        return "°"
    if not u and param.endswith("_pu"):
        return "pu"
    return u


def fmt(x: float) -> str:
    return f"{x:.4g}"


@dataclass
class Row:
    jurisdiction: str
    lo: float | None
    hi: float | None
    passes: bool
    verified: bool
    card_id: str
    text: str


def _rows(comp: Comparison, param: str) -> list[Row]:
    units = comp.params[param].units
    out = []
    for j, v in sorted(comp.verdicts.items()):
        checks = [c for c in v.checks if c.bound.param == param]
        if not checks:
            continue
        lo = hi = None
        parts = []
        for c in checks:
            lim = c.bound.limit.to(units).magnitude
            if c.bound.op in (">=", ">"):
                lo = lim if lo is None else max(lo, lim)
            else:
                hi = lim if hi is None else min(hi, lim)
            parts.append(f"{c.bound.op} {fmt(c.bound.limit.magnitude)} {unit_label(c.bound.limit, param)}"
                         f" ({c.bound.label}; {c.bound.card_id})")
        ok = all(c.passes for c in checks)
        text = f"{j}: {'pass' if ok else 'fail'}{'' if v.verified else ' (unverified card)'} — " + "; ".join(parts)
        out.append(Row(j, lo, hi, ok, v.verified, checks[0].bound.card_id, text))
    return out


def _ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    span = hi - lo
    if span <= 0:
        return [lo]
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    first = math.ceil(lo / step) * step
    return [first + i * step for i in range(int((hi - first) / step) + 1)]


def band_chart(comp: Comparison, param: str, idx: int = 0, link_prefix: str = "cards/") -> str:
    rows = _rows(comp, param)
    if not rows:
        return ""
    q = comp.params[param]
    value = float(q.magnitude)
    ul = unit_label(q, param)
    finite = [x for r in rows for x in (r.lo, r.hi) if x is not None] + [value]
    dmin, dmax = min(finite), max(finite)
    span = (dmax - dmin) or abs(value) or 1.0
    dmin, dmax = dmin - 0.14 * span, dmax + 0.14 * span
    plot_w = W - LEFT - RIGHT

    def x(v: float) -> float:
        return LEFT + (v - dmin) / (dmax - dmin) * plot_w

    height = TOP + ROW * len(rows) + BOTTOM
    title_id = f"bc{idx}-t"
    out = [f'<svg class="band-chart" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" '
           f'aria-labelledby="{title_id}" xmlns="http://www.w3.org/2000/svg">',
           f'<title id="{title_id}">{h(param)}: permitted range by jurisdiction; value {fmt(value)} {h(ul)}</title>']
    base_y = TOP + ROW * len(rows)
    for t in _ticks(dmin, dmax):
        tx = x(t)
        out.append(f'<line class="grid" x1="{tx:.1f}" y1="{TOP - 6}" x2="{tx:.1f}" y2="{base_y}"/>')
        out.append(f'<text class="tick" x="{tx:.1f}" y="{base_y + 16}" text-anchor="middle">{fmt(t)}</text>')
    out.append(f'<text class="axis-unit" x="{W - RIGHT}" y="{base_y + 16}" text-anchor="end">{h(ul)}</text>')
    for i, r in enumerate(rows):
        y = TOP + i * ROW
        cls = ("pass" if r.passes else "fail") + ("" if r.verified else " unverified")
        out.append(f'<a href="{h(link_prefix + r.card_id)}"><g class="row {cls}"><title>{h(r.text)}</title>')
        out.append(f'<text class="jur" x="{LEFT - 12}" y="{y + 19}" text-anchor="end">{h(r.jurisdiction)}'
                   f'{"" if r.verified else " ?"}</text>')
        if r.lo is not None and r.hi is not None and math.isclose(r.lo, r.hi, rel_tol=1e-9):
            cx, cy = x(r.lo), y + 14
            out.append(f'<polygon class="band" points="{cx:.1f},{cy - 9} {cx + 9:.1f},{cy} {cx:.1f},{cy + 9} '
                       f'{cx - 9:.1f},{cy}"/>')
            out.append(f'<text class="lim" x="{cx + 14:.1f}" y="{cy + 4}">= {fmt(r.lo)}</text>')
        else:
            x0 = x(r.lo) if r.lo is not None else LEFT
            x1 = x(r.hi) if r.hi is not None else W - RIGHT
            out.append(f'<rect class="band" x="{x0:.1f}" y="{y + 5}" width="{max(x1 - x0, 1):.1f}" height="18" rx="3"/>')
            if r.lo is None:
                out.append(f'<text class="open" x="{x0 + 4:.1f}" y="{y + 18}">‹ no lower limit</text>')
            else:
                out.append(f'<text class="lim" x="{x0 - 4:.1f}" y="{y + 18}" text-anchor="end">{fmt(r.lo)}</text>')
            if r.hi is None:
                out.append(f'<text class="open" x="{x1 - 4:.1f}" y="{y + 18}" text-anchor="end">no upper limit ›</text>')
            else:
                out.append(f'<text class="lim" x="{x1 + 4:.1f}" y="{y + 18}">{fmt(r.hi)}</text>')
        out.append("</g></a>")
    vx = x(value)
    out.append(f'<line class="value" x1="{vx:.1f}" y1="{TOP - 10}" x2="{vx:.1f}" y2="{base_y + 2}"/>')
    anchor = "end" if vx > LEFT + plot_w * 0.7 else "start"
    dx = -6 if anchor == "end" else 6
    out.append(f'<text class="value-label" x="{vx + dx:.1f}" y="{TOP - 14}" text-anchor="{anchor}">'
               f'value {fmt(value)} {h(ul)}</text>')
    out.append("</svg>")
    return "".join(out)


def bounded_params(comp: Comparison) -> list[str]:
    seen = {c.bound.param for v in comp.verdicts.values() for c in v.checks}
    return [p for p in comp.params if p in seen]


__all__ = ["band_chart", "bounded_params", "unit_label", "fmt"]
