"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

HTML building blocks for the picture-first pages: the live bench (picture, sliders, country verdicts, pass lanes),
the topic gallery, the limits table, country profiles and the idea board. The server draws every verdict and lane
for the starting design, so the pages read correctly with scripting off; ``static/live.js`` only makes them move.
"""

from __future__ import annotations

import json
from html import escape as h
from pathlib import Path
from typing import Any, Callable, Mapping

import yaml

from disciplines.registry import PILOTS
from es_core.comparator import Comparison
from explorer import topics as T

IDEAS = Path(__file__).resolve().parents[1] / "docs" / "ideas.yaml"
IDEA_STATUS = {"built": ("Built", "teal"), "ready": ("Sources in hand", "sage"), "look": ("Texts to find", "indigo"),
               "blocked": ("Some texts closed", "ochre")}
Href = Callable[..., str]


def _attr(obj: Any) -> str:
    return h(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), quote=True)


def with_unit(x: float, unit: str) -> str:
    return f"{T.num(x)} {unit}".strip()


def lane_svg(sp: Mapping[str, Any], sl: T.Slider, segs: Mapping[str, list[tuple[float, float]]], value: float) -> str:
    """Same drawing as ``laneSvg`` in live.js: one row per jurisdiction, filled where this slider passes."""
    span = sl.hi - sl.lo

    def pct(x: float) -> float:
        return round((x - sl.lo) / span * 100, 1)

    vx = pct(min(max(value, sl.lo), sl.hi))
    unit = sp["units"][sl.param]
    out, labels = [], [f'<line class="l-now" x1="{vx}%" x2="{vx}%" y1="0" y2="{len(sp["rules"]) * 19}"/>']
    for i, (j, rule) in enumerate(sp["rules"].items()):
        y = i * 19
        unv = "" if rule["verified"] else " unv"
        on = " on" if any(a - 1e-6 <= value <= b + 1e-6 for a, b in segs[j]) else ""
        out.append(f'<text class="l-code" x="-8" y="{y + 13}" text-anchor="end">{j}{"?" if unv else ""}</text>'
                   f'<rect class="l-track" x="0" y="{y + 3}" width="100%" height="12" rx="3"/>')
        for s0, s1 in segs[j]:
            a, b = pct(s0), pct(s1)
            out.append(f'<rect class="l-pass{unv}{on}" x="{min(a, 98.8)}%" y="{y + 3}" width="{max(b - a, 1.2):.1f}%" '
                       'height="12" rx="3"/>')
            if s0 > sl.lo and a > 12:
                labels.append(f'<text class="l-lim" x="{a}%" dx="-4" y="{y + 13}" text-anchor="end">{T.lane_label(s0, unit)}</text>')
            if s1 < sl.hi and b < 88:
                labels.append(f'<text class="l-lim" x="{max(b, a + 1.2):.1f}%" dx="4" y="{y + 13}">{T.lane_label(s1, unit)}</text>')
        if not segs[j]:
            labels.append(f'<text class="l-none" x="6" y="{y + 13}">ruled out by another setting</text>')
    return "".join(out + labels)


def count_text(sp: Mapping[str, Any], verdicts: Mapping[str, Any]) -> str:
    js = [j for j in verdicts if sp["rules"][j]["verified"]]
    return f"Allowed in {sum(verdicts[j]['ok'] for j in js)} of {len(js)}"


def bench(topic: T.Topic, comp: Comparison, issues: Mapping[str, Any], *, main: bool) -> str:
    sp = T.spec(topic, comp, issues)
    params = {k: float(q.magnitude) for k, q in comp.params.items()}
    verdicts = T.evaluate(sp, params)
    chips = []
    for j in T.ORDER:
        name = T.COUNTRIES[j]
        if j not in verdicts:
            chips.append(f'<li class="chip gap"><span class="mark" aria-hidden="true">–</span><strong>{h(name)}</strong>'
                         f'<span class="verdict">no verdict</span><span class="why">{h(topic.gaps.get(j, "Not read yet."))}'
                         '</span></li>')
            continue
        v, ver = verdicts[j], sp["rules"][j]["verified"]
        tag = "" if ver else '<span class="unv-tag">clause not read yet</span>'
        chips.append(f'<li class="chip {"pass" if v["ok"] else "fail"}{"" if ver else " unv"}" data-j="{j}">'
                     f'<span class="mark" aria-hidden="true">{"✓" if v["ok"] else "✗"}</span><strong>{h(name)}</strong>'
                     f'<span class="verdict">{"allowed" if v["ok"] else "not allowed"}</span>'
                     f'<span class="why">{h(v["why"])}</span>{tag}</li>')
    knobs = []
    for s in topic.sliders:
        val, unit = sp["values"][s.param], sp["units"][s.param]
        segs = T.lanes(topic, sp, s, sp["values"])
        knobs.append(
            f'<div class="knob" data-p="{h(s.param)}"><div class="knob-head"><label for="k-{h(s.param)}">{h(s.label)}</label>'
            f'<output>{h(with_unit(val, unit))}</output></div>'
            f'<input class="needs-js" id="k-{h(s.param)}" type="range" min="{s.lo:g}" max="{s.hi:g}" step="{s.step:g}" '
            f'value="{val:g}"><svg class="lanes" height="{len(sp["rules"]) * 19}" role="img" '
            f'aria-label="Values of {h(s.label.lower())} each country allows">{lane_svg(sp, s, segs, val)}</svg></div>')
    presets = []
    arch = comp.archetype
    for s in PILOTS[topic.id].scenarios:
        vals = {k: float(q.to(arch.parameters[k].units).magnitude) for k, q in {**arch.parameters, **s.overrides}.items()}
        presets.append(f'<button type="button" data-set="{_attr(vals)}">{h(s.label)}</button>')
    if topic.everywhere:
        vals = {k: float(q.to(arch.parameters[k].units).magnitude) for k, q in {**arch.parameters, **topic.everywhere}.items()}
        presets.append(f'<button type="button" class="every" data-set="{_attr(vals)}">Works everywhere: '
                       f'{h(topic.everywhere_text)}</button>')
    return (f'<div class="bench"{" data-main" if main else ""} data-spec="{_attr(sp)}"><div class="bench-top">'
            f'<div class="stage"><p class="count" aria-live="polite">{h(count_text(sp, verdicts))}</p><div class="scene"></div></div>'
            f'<div class="knobs"><p class="lane-key"><span class="swatch"></span> allowed '
            '<span class="swatch off"></span> not allowed <span class="swatch now"></span> your design</p>'
            f'{"".join(knobs)}</div></div>'
            f'<div class="sets needs-js"><span>Try</span>{"".join(presets)}</div>'
            f'<ul class="chips-row">{"".join(chips)}</ul></div>')


def spread(limits: Mapping[str, T.Limit]) -> str:
    vals = sorted({x.value for x in limits.values() if x.verified})
    if not vals:
        return "no verified limit"
    unit = next(iter(limits.values())).unit
    if T.num(vals[0]) == T.num(vals[-1]):
        return f"{with_unit(vals[0], unit)} everywhere it is stated"
    return f"{T.num(vals[0])} to {with_unit(vals[-1], unit)}"


def gallery(snap, cmp_href: Href) -> str:
    lim = T.headline_limits(snap)
    cards = []
    for g in T.GROUPS:
        for t in (x for x in T.TOPICS.values() if x.group == g):
            comp = PILOTS[t.id].module.run(cards=snap.cards)
            sp = T.spec(t, comp, snap.issues, light=True)
            dots = []
            for j in T.ORDER:
                v = comp.verdicts.get(j)
                cls, mark, word = (("gap", "–", "no verdict") if v is None else ("unv", "?", "clause not read yet") if not v.verified
                                   else ("pass", "✓", "allowed") if v.passes else ("fail", "✗", "not allowed"))
                dots.append(f'<span class="jdot {cls}" title="{h(T.COUNTRIES[j])}: {word}">{j}<i>{mark}</i></span>')
            hl = t.headlines[0]
            cards.append(
                f'<a class="tile" href="{h(cmp_href(t.id))}"><span class="thumb" data-spec="{_attr(sp)}" aria-hidden="true"></span>'
                f'<span class="tile-body"><span class="tile-group">{h(g)}</span><strong>{h(t.question)}</strong><span class="tile-ex">{h(PILOTS[t.id].scenarios[0].label)}'
                f'</span><span class="dots">{"".join(dots)}</span><span class="tile-range">{h(hl.label)}: '
                f'{h(spread(lim[(t.id, 0)]))}</span></span></a>')
    return f'<div class="tiles">{"".join(cards)}</div>'


def limits_table(snap, cmp_href: Href) -> str:
    """One comparable limit per topic and country; shade = how strict it is within its own row."""
    lim = T.headline_limits(snap)
    rows = []
    for t in T.TOPICS.values():
        for i, hl in enumerate(t.headlines):
            row = lim[(t.id, i)]
            vals = [x.value for x in row.values()]
            lo, hi = (min(vals), max(vals)) if vals else (0, 0)
            cells = []
            for j in T.ORDER:
                x = row.get(j)
                if x is None:
                    why = t.gaps.get(j) or "The texts read state no such limit."
                    cells.append(f'<td class="none" title="{h(why)}">–</td>')
                    continue
                pos = 0.0 if hi == lo or T.num(lo) == T.num(hi) else (hi - x.value) / (hi - lo)
                strict = pos if hl.side == "max" else (1 - pos if hi != lo else 0.0)
                cells.append(f'<td class="s{round(strict * 4)}{"" if x.verified else " unv"}"><a href="cards/{h(x.card_id)}" '
                             f'title="{h(T.COUNTRIES[j])}, clause {h(x.card_id)}">{h(T.num(x.value))}{"" if x.verified else "?"}</a></td>')
            unit = next(iter(row.values())).unit if row else ""
            rows.append(f'<tr><th scope="row"><a href="{h(cmp_href(t.id))}">{h(hl.label)}</a>'
                        f'<span class="mono">{h(unit or "× nominal")}</span></th>{"".join(cells)}</tr>')
    heads = "".join(f'<th scope="col"><a href="countries/{j}" title="{h(T.COUNTRIES[j])}">{j}</a></th>' for j in T.ORDER)
    return ('<p class="heat-key">Least strict in its row <span class="s0"></span><span class="s1"></span><span class="s2"></span>'
            '<span class="s3"></span><span class="s4"></span> strictest · ? clause not read yet · – no figure</p>'
            f'<div class="scroll"><table class="heat"><thead><tr><th scope="col">Limit</th>{heads}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def everywhere_table(cmp_href: Href) -> str:
    items = "".join(f'<li><a href="{h(cmp_href(t.id))}">{h(t.short)}</a><span>{h(t.everywhere_text)}</span></li>'
                    for t in T.TOPICS.values())
    return f'<ul class="every-list">{items}</ul>'


def kind_badge(bucket: str) -> str:
    name, tone, _ = T.KINDS[bucket]
    return f'<span class="badge {tone}">{h(name)}</span>'


def topic_name(archetype: str) -> str:
    t = T.TOPICS.get(archetype)
    return t.short if t else archetype


def names(codes: list[str]) -> str:
    return ", ".join(T.COUNTRIES.get(c, c) for c in codes)


def finding_card(i: Mapping[str, Any], *, live: bool = False) -> str:
    j = i.get("jurisdictions")
    pair = (f'<span class="pair"><b class="ok">✓ {h(", ".join(j["works_in"]))}</b><b class="no">✗ {h(", ".join(j["fails_in"]))}</b></span>'
            if isinstance(j, Mapping) else f'<span class="pair"><b>{h(", ".join(j or []))}, inside one text</b></span>')
    data = f' data-issue="{h(i["id"])}"' if live and isinstance(j, Mapping) else ""
    return (f'<article class="finding"{data}><header>{kind_badge(i["bucket"])}<span class="topic">{h(topic_name(i["archetype"]))}</span>'
            f'<span class="now-tag">matches your design</span></header>{pair}<p>{h(i["neutral_summary"])}</p>'
            f'<a class="mono" href="issues/{h(i["id"])}">{h(i["id"])}</a></article>')


def kinds_strip(snap) -> str:
    out = []
    for k in ("POLICY_CHOICE", "BAD", "UGLY", "GOOD"):
        name, tone, text = T.KINDS[k]
        n = sum(1 for i in snap.issues.values() if i["bucket"] == k)
        out.append(f'<li><span class="n">{n}</span><span>{kind_badge(k)}<br>{h(text)}</span></li>')
    return f'<ul class="kinds">{"".join(out)}</ul>'


# ------------------------------------------------------------------------------------------------ country profile

def country_strips(snap, code: str, cmp_href: Href) -> str:
    """One scale per limit: every country as a dot, this one filled and labelled."""
    lim = T.headline_limits(snap)
    out = []
    for g in T.GROUPS:
        rows = []
        for t in (x for x in T.TOPICS.values() if x.group == g):
            for i, hl in enumerate(t.headlines):
                row = lim[(t.id, i)]
                me = row.get(code)
                if me is None:
                    why = t.gaps.get(code) or "The texts read state no such limit."
                    rows.append(f'<tr class="none"><th scope="row"><a href="{h(cmp_href(t.id))}">{h(hl.label)}</a></th>'
                                f'<td colspan="3">{h(why)}</td></tr>')
                    continue
                vals = [x.value for x in row.values()]
                lo, hi = min(vals), max(vals)
                dots = []
                for j, x in row.items():
                    if j == code:
                        continue
                    pos = 50.0 if hi == lo else 4 + 92 * (x.value - lo) / (hi - lo)
                    dots.append(f'<circle class="o" cx="{pos:.1f}%" cy="13" r="5"><title>{h(T.COUNTRIES[j])}: '
                                f'{h(with_unit(x.value, x.unit))}</title></circle>')
                pos = 50.0 if hi == lo else 4 + 92 * (me.value - lo) / (hi - lo)
                dots.append(f'<circle class="me" cx="{pos:.1f}%" cy="13" r="7.5"><title>{h(T.COUNTRIES[code])}: '
                            f'{h(with_unit(me.value, me.unit))}</title></circle>')
                rows.append(f'<tr><th scope="row"><a href="{h(cmp_href(t.id))}">{h(hl.label)}</a></th>'
                            f'<td class="mono">{h(with_unit(me.value, me.unit))}{"" if me.verified else " ?"}</td>'
                            f'<td class="strip"><svg height="26" role="img" aria-label="{h(hl.label)} compared with other countries">'
                            f'<line x1="4%" x2="96%" y1="13" y2="13"/>{"".join(dots)}</svg></td><td>{h(standing(row, code, hl.side))}</td></tr>')
        out.append(f'<tr class="grp"><th colspan="4" scope="colgroup">{h(g)}</th></tr>{"".join(rows)}')
    return ('<div class="scroll"><table class="profile"><thead><tr><th scope="col">Limit</th><th scope="col">Value</th>'
            '<th scope="col">Lowest figure to highest figure</th><th scope="col">Compared with the others</th></tr></thead>'
            f'<tbody>{"".join(out)}</tbody></table></div>')


def standing(row: Mapping[str, T.Limit], code: str, side: str) -> str:
    shown = {j: float(T.num(x.value)) * (1 if side == "max" else -1) for j, x in row.items()}
    me, vals = shown[code], list(shown.values())
    if min(vals) == max(vals):
        return "same as every other"
    ties = [j for j in shown if shown[j] == me and j != code]
    tail = f", with {', '.join(ties)}" if ties else ""
    if me == min(vals):
        return "strictest" + tail
    if me == max(vals):
        return "least strict" + tail
    return f"{sum(v < me for v in vals)} stricter, {sum(v > me for v in vals)} less strict"


# ------------------------------------------------------------------------------------------------------- ideas

def load_ideas() -> list[dict[str, Any]]:
    return (yaml.safe_load(IDEAS.read_text(encoding="utf-8")) or {}).get("ideas") or []


def ideas_board(snap) -> str:
    ideas = load_ideas()
    out = []
    for g in dict.fromkeys(i["group"] for i in ideas):
        cards = []
        for i in (x for x in ideas if x["group"] == g):
            name, tone = IDEA_STATUS[i["status"]]
            srcs = " ".join(f'<a class="mono" href="sources/{h(s)}">{h(s)}</a>' for s in i.get("sources") or [] if s in snap.sources)
            cards.append(f'<li class="idea {h(i["status"])}"><strong>{h(i["question"])}</strong><p>{h(i["compare"])}</p>'
                         f'<span class="badge {tone}">{h(name)}</span>{f"<details><summary>Where to look</summary>{srcs}</details>" if srcs else ""}'
                         f'{f"<p class=muted>{h(i["note"])}</p>" if i.get("note") else ""}</li>')
        out.append(f'<section><h2>{h(g)}</h2><ul class="ideas">{"".join(cards)}</ul></section>')
    return "".join(out)


__all__ = ["bench", "count_text", "country_strips", "everywhere_table", "finding_card", "gallery", "ideas_board",
           "kind_badge", "kinds_strip", "lane_svg", "limits_table", "load_ideas", "names", "standing", "topic_name"]
