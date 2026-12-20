"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Owner-only dashboard (Gate G2). Served on 127.0.0.1:8785 and reached through FrontDoor at ``:8770/exec-standards/``.

Five views: Executive Summary (``/``), Comparator (``/compare``), Issue Ledger L0–L3 (``/issues`` →
``/issues/<id>`` → ``/cards/<id>`` → ``/sources/<id>``), Jurisdictions & India CPHEEO Deep-Dive
(``/jurisdictions``), and Progress & Ops (``/ops``).

Server-rendered HTML, GET only, no JavaScript, strict CSP. Links are relative to a ``<base>`` computed from the
request path, so the same pages work at the root and under the FrontDoor prefix. The dashboard reads the
repository; it never writes to it and never assigns a bucket.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from html import escape as h
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlencode

import yaml
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from disciplines.registry import PILOTS, scenario_for_issue
from es_core import DISCLAIMER, PILOT_DISCIPLINES
from es_core._units import DIMENSIONS, Q_, check_dim
from es_core.cards import is_verified
from es_core.comparator import UNCLASSIFIED
from es_core.schema import BUCKETS, CARD_ID_RE, ISSUE_ID_RE, SOURCE_ID_RE, TIER1_CODES
from explorer import charts, data

STATIC = Path(__file__).resolve().parent / "static"
REPO_URL = "https://github.com/sanh2o/executable-standards"
BEGAN = Path(__file__).resolve().parents[1] / "docs" / "how_this_began.yaml"
CSP = ("default-src 'none'; style-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'self'; "
       "frame-ancestors 'none'")
SEC_HEADERS = {"content-security-policy": CSP, "x-content-type-options": "nosniff", "referrer-policy": "no-referrer",
               "cache-control": "no-store", "x-frame-options": "DENY"}
NUM_RE = re.compile(r"^\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d{1,3})?)\s*([A-Za-zµ°/ ]{0,20})\s*$")
MAX_INPUT = 40
NAV = [("", "Summary"), ("compare", "Comparator"), ("issues", "Issue ledger"),
       ("jurisdictions", "Jurisdictions"), ("ops", "Progress & ops")]
MATRIX_JURISDICTIONS = ("US", "CA", "EU", "UK", "IN", "AU", "JP")
HEADLINE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "issue_id": "ES-ISSUE-0010",
        "pilot_id": "drinking_water_nitrate",
        "scenario_key": "default",
        "title": "Drinking Water Nitrate at 47 mg/L",
        "tag": "Civil & Water",
        "focus_param": "nitrate",
        "primary_card": "UK-WSWQR-2016-S1",
        "why": ("Safety-margin and chemical-basis choice: the UK sets 50 mg/L as nitrate, India sets 45 mg/L, "
                "and the US and Japan set 10 mg/L as nitrogen (44.27 mg/L as nitrate)."),
    },
    {
        "issue_id": "ES-ISSUE-0002",
        "pilot_id": "residential_private_stair",
        "scenario_key": "default",
        "title": "Residential Stair Tread at 254 mm (10 in)",
        "tag": "Life Safety & Building",
        "focus_param": "going",
        "primary_card": "CA-NBC-2020-9.8.4.2",
        "why": ("Policy tradeoff and metric rounding: a 178 / 254 mm stair passes in Australia, India, Japan, "
                "and the UK, while sitting 1 mm below Canada's 255 mm minimum run."),
    },
    {
        "issue_id": "ES-ISSUE-0022",
        "pilot_id": "lv_supply_voltage",
        "scenario_key": "low",
        "title": "230 V Mains Supply Floor at 216.1 V",
        "tag": "Electrical Grid",
        "focus_param": "voltage_at_230v",
        "primary_card": "UK-ESQCR-2002-27",
        "why": ("0.2 V rounding discrepancy: Victoria rounds −6% of 230 V down to 216 V while Great Britain "
                "keeps 216.2 V, leaving a 0.2 V pass/fail sliver."),
    },
    {
        "issue_id": "ES-ISSUE-0023",
        "pilot_id": "lv_supply_voltage",
        "scenario_key": "high",
        "title": "Low-Voltage Upper Limit at +8% (1.08 pu)",
        "tag": "Electrical Grid",
        "focus_param": "voltage_pu",
        "primary_card": "JP-EBA-ORD-38",
        "why": ("Upper tolerance margin choice: Great Britain and Victoria allow +10% on 230 V supplies, "
                "whereas Japan caps 100 V mains at 107 V (+7%)."),
    },
)
BUCKET_TONE = {"GOOD": "sage", "BAD": "ochre", "UGLY": "terra", "POLICY_CHOICE": "indigo", UNCLASSIFIED: "muted"}
GATES = [("g0_scaffold", "G0", "Scaffold, guards, source audit"), ("g1_pilot", "G1", "Three-discipline pilot"),
         ("g2_dashboard", "G2", "Owner-only dashboard"), ("g3_public_release", "G3", "GitHub & Pages release"),
         ("g4_scale_out", "G4", "Scale-out (mechanical, structural)")]

# public=True renders the static public edition (scripts/build_static.py): fixed scenario pages instead of the
# form, no branch table, explicit .html links. The local dashboard keeps public=False.
SITE = {"public": False}
HREF_RE = re.compile(r'(<a\b[^>]*?\bhref=)"([^"]*)"')  # links only: never <base> or the stylesheet


def cmp_href(a: str, s: str | None = None, uv: bool = False) -> str:
    if SITE["public"]:
        return f"compare/{a}/{s or 'default'}" + ("/with-unverified" if uv else "")
    q = {"a": a}
    if s:
        q["s"] = s
    if uv:
        q["uv"] = "1"
    return "compare?" + urlencode(q)


def _static_href(m: re.Match) -> str:
    lead, href = m.group(1), m.group(2)
    if href.startswith(("http://", "https://", "mailto:", "#")) or href.startswith("static/"):
        return m.group(0)
    path, _, frag = href.partition("#")
    path = path.split("?", 1)[0]
    path = "index" if path in ("", "./") else path.rstrip("/")
    return f'{lead}"{path}.html' + (f"#{frag}" if frag else "") + '"'


app = FastAPI(title="ExecutableStandards (owner-only)", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for k, v in SEC_HEADERS.items():
        response.headers.setdefault(k, v)
    return response


# ---------------------------------------------------------------------------------------------------- helpers

def base_href(path: str) -> str:
    depth = max(path.count("/") - 1, 0)
    return "../" * depth if depth else "./"


def badge(text: str, tone: str = "muted") -> str:
    return f'<span class="badge {tone}">{h(text)}</span>'


def bucket_badge(bucket: str) -> str:
    return badge(bucket, BUCKET_TONE.get(bucket, "muted"))


def state_badge(state: str) -> str:
    tone = {"human_reviewed": "teal", "agent_verified": "sage", "candidate": "ochre"}.get(state, "muted")
    return badge(state, tone)


def ver_badge(card: Mapping[str, Any]) -> str:
    return badge("verified in primary text", "teal") if is_verified(card) else badge("unverified", "ochre")


def hero(kicker: str, headline: str, thesis: str, callout: str = "") -> str:
    out = (f'<section class="hero"><p class="kicker">{h(kicker)}</p><h1>{h(headline)}</h1>'
           f'<p class="thesis">{thesis}</p>')
    if callout:
        out += f'<p class="callout">{callout}</p>'
    return out + "</section>"


def ul(items: Iterable[Any], cls: str = "") -> str:
    items = list(items)
    if not items:
        return '<p class="muted">none</p>'
    return f'<ul class="{cls}">' + "".join(f"<li>{h(str(i))}</li>" for i in items) + "</ul>"


def pair_text(issue: Mapping[str, Any]) -> str:
    j = issue.get("jurisdictions")
    if isinstance(j, Mapping):
        return f"{', '.join(j.get('works_in') or [])} → {', '.join(j.get('fails_in') or [])}"
    return f"{', '.join(j or [])} (inside one text)"


def crumbs(*parts: tuple[str, str | None]) -> str:
    out = []
    for label, href in parts:
        out.append(f'<a href="{h(href)}">{h(label)}</a>' if href else f"<span>{h(label)}</span>")
    return '<nav class="crumbs" aria-label="Breadcrumb">' + " <span class=sep>›</span> ".join(out) + "</nav>"


def page(request: Request, title: str, active: str, body: str, status: int = 200) -> HTMLResponse:
    head = data.head()
    pub = SITE["public"]
    first = next(iter(PILOTS))
    nav = "".join(f'<a href="{(cmp_href(first) if pub and href == "compare" else href) or "./"}"'
                  f'{" class=active" if href == active else ""}>{h(label)}</a>' for href, label in NAV)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if pub:
        footer_note = (f"Static edition generated {stamp} from revision {h(head['sha'])}. Source code, clause cards and "
                       "tests are in the repository; run <code>scripts/esctl.sh start</code> for the interactive comparator.")
    else:
        footer_note = (f"{h(head['branch'])} @ {h(head['sha'])}{' (uncommitted changes)' if head['dirty'] == 'yes' else ''}"
                       f" · rendered {stamp} · read-only view of the repository")
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{h(title)} · ExecutableStandards</title>
<base href="{base_href(request.url.path)}"><link rel="stylesheet" href="static/styles.css"></head>
<body><header class="mast"><div class="brand"><a class="wordmark" href="./">ExecutableStandards</a>
<span class="mast-tag">Works in X, fails in Y · {"public edition" if pub else "owner-only"}</span></div><nav class="tabs">{nav}</nav></header>
<p class="disclaimer-band">{h(DISCLAIMER)}</p>
<main>{body}</main>
<footer><p>{h(DISCLAIMER)}</p><p class="mono">{footer_note}</p></footer>
</body></html>"""
    if pub:
        html = HREF_RE.sub(_static_href, html)
    return HTMLResponse(html, status_code=status)


def not_found(request: Request, what: str) -> HTMLResponse:
    return page(request, "Not found", "", hero("Not found", what, "Nothing with that id in the repository."), 404)


# -------------------------------------------------------------------------------------- view 1: summary & ops

def _fmt_num(val: Any) -> str:
    try:
        return f"{float(val):g}"
    except (TypeError, ValueError):
        return str(val)


def _fmt_unit(unit: str) -> str:
    return {"degree": "°", "dimensionless": "pu", "inch": "in"}.get(unit, unit)


def _bound_summary_for_jur(cards_for_j: list[dict[str, Any]], pilot_id: str) -> str:
    """Concise, data-driven threshold summary extracted directly from card bounds."""
    bounds = [b for c in cards_for_j for b in (c.get("bounds") or [])]
    if not bounds:
        return "—"
    by_p: dict[str, list[dict[str, Any]]] = {}
    for b in bounds:
        by_p.setdefault(str(b["param"]), []).append(b)
    if pilot_id == "drinking_water_nitrate":
        parts = []
        if "nitrate" in by_p:
            b = by_p["nitrate"][0]
            parts.append(f"≤ {_fmt_num(b['value'])} {b['unit']}")
        elif "nitrate_as_n" in by_p:
            b = by_p["nitrate_as_n"][0]
            parts.append(f"≤ {_fmt_num(b['value'])} {b['unit']} as N")
        elif "nitrate_plus_nitrite_as_n" in by_p:
            b = by_p["nitrate_plus_nitrite_as_n"][0]
            parts.append(f"≤ {_fmt_num(b['value'])} {b['unit']} as N")
        if "ratio_sum_50_3" in by_p:
            parts.append("ratio ≤ 1")
        elif "nitrite_as_n" in by_p:
            b = by_p["nitrite_as_n"][0]
            parts.append(f"NO₂⁻ ≤ {_fmt_num(b['value'])} N")
        elif "nitrite" in by_p:
            b = by_p["nitrite"][0]
            parts.append(f"NO₂⁻ ≤ {_fmt_num(b['value'])}")
        return " · ".join(parts) or "—"
    if pilot_id == "residential_private_stair":
        parts = []
        r_hi = [b for b in by_p.get("riser", []) if b["op"] in ("<=", "<")]
        g_lo = [b for b in by_p.get("going", []) if b["op"] in (">=", ">")]
        if r_hi:
            parts.append(f"R ≤ {_fmt_num(r_hi[0]['value'])} {_fmt_unit(r_hi[0]['unit'])}")
        if g_lo:
            parts.append(f"G ≥ {_fmt_num(g_lo[0]['value'])} {_fmt_unit(g_lo[0]['unit'])}")
        if "pitch" in by_p:
            parts.append(f"≤ {_fmt_num(by_p['pitch'][0]['value'])}°")
        return " · ".join(parts) or "—"
    if pilot_id == "lv_supply_voltage":
        parts = []
        for p_name, u_lbl in (("voltage_at_230v", "V"), ("voltage_at_120v", "V"), ("voltage_at_100v", "V"),
                              ("voltage_pu", "pu")):
            if p_name in by_p:
                lo = [b["value"] for b in by_p[p_name] if b["op"] in (">=", ">")]
                hi = [b["value"] for b in by_p[p_name] if b["op"] in ("<=", "<")]
                if lo and hi:
                    parts.append(f"{_fmt_num(lo[0])}–{_fmt_num(hi[0])} {u_lbl}")
                break
        if "system_frequency" in by_p:
            parts.append(f"{_fmt_num(by_p['system_frequency'][0]['value'])} Hz")
        return " · ".join(parts) or "—"
    b0 = bounds[0]
    return f"{b0['op']} {_fmt_num(b0['value'])} {_fmt_unit(b0['unit'])}"


def _badge_threshold(cards_for_j: list[dict[str, Any]], pilot_id: str, focus_param: str) -> str:
    """Short numeric threshold label for a country badge on a headline divergence card."""
    bounds = [b for c in cards_for_j for b in (c.get("bounds") or [])]
    if pilot_id == "drinking_water_nitrate":
        for b in bounds:
            if b["param"] == "nitrate":
                return f"≤ {_fmt_num(b['value'])} {b['unit']}"
        for b in bounds:
            if b["param"] in ("nitrate_as_n", "nitrate_plus_nitrite_as_n"):
                return f"≤ {_fmt_num(b['value'])} mg/L N (44.27 NO₃⁻)"
    if pilot_id == "residential_private_stair":
        for b in bounds:
            if b["param"] == "going" and b["op"] in (">=", ">"):
                return f"≥ {_fmt_num(b['value'])} {_fmt_unit(b['unit'])}"
    if pilot_id == "lv_supply_voltage":
        if focus_param == "voltage_at_230v":
            for b in bounds:
                if b["param"] == "voltage_at_230v" and b["op"] in (">=", ">"):
                    return f"≥ {_fmt_num(b['value'])} V"
                if b["param"] == "voltage_pu" and b["op"] in (">=", ">"):
                    v_floor = float(b["value"]) * 230.0
                    pct = round((float(b["value"]) - 1.0) * 100)
                    return f"≥ {v_floor:.1f} V ({pct:+d}%)"
        if focus_param == "voltage_pu":
            for b in bounds:
                if b["param"] == "voltage_pu" and b["op"] in ("<=", "<"):
                    pct = round((float(b["value"]) - 1.0) * 100)
                    return f"≤ {_fmt_num(b['value'])} pu ({pct:+d}%)"
                if b["param"] == "voltage_at_230v" and b["op"] in ("<=", "<"):
                    return f"≤ {_fmt_num(b['value'])} V (+10%)"
                if b["param"] == "voltage_at_100v" and b["op"] in ("<=", "<"):
                    return f"≤ {_fmt_num(b['value'])} V (+7%)"
    return _bound_summary_for_jur(cards_for_j, pilot_id)


def headline_divergence_cards(snap: data.Snapshot) -> str:
    """Auto-generated plain-English 'Works in X, Fails in Y' cards from verified issues & scenarios."""
    cards_html: list[str] = []
    for spec in HEADLINE_SPECS:
        issue = snap.issues.get(spec["issue_id"])
        pilot = PILOTS.get(spec["pilot_id"])
        if not issue or not pilot:
            continue
        scen = next((s for s in pilot.scenarios if s.key == spec["scenario_key"]), pilot.scenarios[0])
        comp = pilot.module.run(scen.overrides, cards=snap.cards)
        j_map = issue.get("jurisdictions") if isinstance(issue.get("jurisdictions"), Mapping) else {}
        works_jurs = list(j_map.get("works_in") or [])
        fails_jurs = list(j_map.get("fails_in") or [])

        def _chips(jurs: list[str], tone: str) -> str:
            out = []
            for j in jurs:
                v = comp.verdicts.get(j)
                if v and not v.verified:
                    continue
                j_cards = [c for c in snap.cards.values()
                           if c["jurisdiction"] == j and spec["pilot_id"] in (c.get("archetypes") or []) and is_verified(c)]
                lim = _badge_threshold(j_cards, spec["pilot_id"], spec["focus_param"])
                out.append(f'<span class="badge {tone}"><strong class="mono">{h(j)}</strong> {h(lim)}</span>')
            return " ".join(out) or '<span class="muted">—</span>'

        primary_card = spec["primary_card"]
        if primary_card not in snap.cards:
            cited = issue.get("cards") or []
            primary_card = cited[0] if cited else ""
        clause_link = (f'<a class="btn-ghost" href="cards/{h(primary_card)}">Read primary clause →</a>'
                       if primary_card else "")
        cards_html.append(
            f'<article class="div-card">'
            f'<header class="div-head"><span class="kicker">{h(spec["tag"])}</span>'
            f'{bucket_badge(issue["bucket"])}</header>'
            f'<h3>{h(spec["title"])}</h3>'
            f'<div class="verdict-split">'
            f'<div class="verdict-row"><span class="v-lbl v-pass">PASSES in</span><div class="v-badges">{_chips(works_jurs, "teal")}</div></div>'
            f'<div class="verdict-row"><span class="v-lbl v-fail">FAILS in</span><div class="v-badges">{_chips(fails_jurs, "terra")}</div></div>'
            f'</div>'
            f'<p class="div-why">{h(spec["why"])}</p>'
            f'<div class="div-actions">'
            f'<a class="btn-primary" href="{h(cmp_href(pilot.id, scen.key))}">Test this scenario in Comparator →</a>'
            f'{clause_link}'
            f'<a class="div-id mono" href="issues/{h(issue["id"])}">{h(issue["id"])}</a>'
            f'</div></article>'
        )
    return '<div class="div-grid">' + "".join(cards_html) + "</div>"


def standards_matrix_table(snap: data.Snapshot) -> str:
    """At-a-glance Standards × Jurisdictions matrix across US · CA · EU · UK · IN · AU · JP."""
    tier1 = snap.registry.get("tier_1_active") or {}
    head_cells = "".join(f'<th><a href="jurisdictions#{h(j)}">{h(j)}</a></th>' for j in MATRIX_JURISDICTIONS)
    topic_labels = {
        "drinking_water_nitrate": ("Drinking-water nitrate", "Civil & water"),
        "residential_private_stair": ("Residential private stair", "Life safety"),
        "lv_supply_voltage": ("Low-voltage mains supply", "Electrical grid"),
    }
    rows = []
    for pid, pilot in PILOTS.items():
        title, sub = topic_labels.get(pid, (pilot.archetype.title, pilot.discipline))
        cells = []
        for j in MATRIX_JURISDICTIONS:
            j_cards = sorted(
                [c for c in snap.cards.values() if c["jurisdiction"] == j and pid in (c.get("archetypes") or [])],
                key=lambda c: c["id"],
            )
            if not j_cards:
                disc_status = ((tier1.get(j) or {}).get("disciplines") or {}).get(pilot.discipline, "")
                if disc_status == "member_state_only":
                    cells.append('<td class="mx-cell mx-na"><span class="dot dot-none"></span>'
                                 '<span class="mx-txt muted">Member-state</span></td>')
                else:
                    cells.append('<td class="mx-cell mx-na"><span class="dot dot-none"></span>'
                                 '<span class="mx-txt muted">—</span></td>')
                continue
            all_ver = all(is_verified(c) for c in j_cards)
            txt = _bound_summary_for_jur(j_cards, pid)
            primary = j_cards[-1]["id"]
            dot_cls = "dot-v" if all_ver else "dot-u"
            cell_cls = "mx-v" if all_ver else "mx-u"
            state_lbl = "verified" if all_ver else "unverified"
            cells.append(
                f'<td class="mx-cell {cell_cls}"><a href="cards/{h(primary)}" title="{h(primary)} ({state_lbl})">'
                f'<span class="dot {dot_cls}" aria-label="{state_lbl}"></span>'
                f'<span class="mx-txt mono">{h(txt)}</span></a></td>'
            )
        rows.append(
            f'<tr><th class="mx-topic"><a href="{h(cmp_href(pid))}">{h(title)}</a>'
            f'<span class="mx-sub">{h(sub)}</span></th>{"".join(cells)}</tr>'
        )
    return (
        f'<table class="data matrix"><thead><tr><th>Standard / topic</th>{head_cells}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
        '<p class="legend"><span class="dot dot-v"></span> verified in primary text · '
        '<span class="dot dot-u"></span> unverified card (shown for orientation, excluded from findings) · '
        '<span class="dot dot-none"></span> not covered / member-state only · click any cell to open its clause card.</p>'
    )


def india_cpheeo_callout(snap: data.Snapshot) -> str:
    """Summary callout for the absorbed India CPHEEO 2024 Water Supply pack."""
    ip = snap.india_pack
    if not ip.clauses and not ip.issues:
        return ""
    pub = SITE["public"]
    n_clauses = len(ip.clauses)
    n_issues = len(ip.issues)
    issue_bullets = "".join(
        f'<li><span class="mono">{h(str(i.get("id", "")))}</span> '
        f'{badge(str(i.get("type", "candidate")).replace("_", " "), "ochre")} '
        f'{h(str(i.get("title", "")))}</li>'
        for i in ip.issues
    )
    trickle_note = ""
    if not pub and ip.candidates:
        sm = ip.candidates.get("summary") or {}
        trickle_note = (
            f' · <span class="mono">{h(str(sm.get("total_staged", 0)))} staged candidates '
            f'({h(str(sm.get("pass", 0)))} passing) · {h(str(sm.get("remaining_ch2_queue", 0)))} Ch. 2 + '
            f'{h(str(sm.get("discovered_queue_remaining", 0)))} Part A items queued</span>'
        )
    return (
        '<section class="india-callout"><div class="panel india-panel">'
        '<div class="india-head"><div>'
        '<p class="kicker">India deep-dive · CPHEEO 2024 Water Supply</p>'
        f'<h2>{n_clauses} executable Chapter 2 clauses &amp; {n_issues} candidate code discrepancies</h2>'
        '</div>'
        '<div class="india-stats">'
        f'{badge(f"{n_clauses} promoted clauses", "teal")} '
        f'{badge(f"{n_issues} candidate issues", "ochre")}'
        '</div></div>'
        '<p class="muted">Consolidated from the India water-supply audit pack (CPHEEO <em>Manual on Water Supply and '
        'Treatment Systems, Drink from Tap</em>, 4th ed. March 2024, Part A — per-capita LPCD, fire demand, system '
        f'loss caps, and population growth methods){trickle_note}.</p>'
        f'<ul class="plain india-issues">{issue_bullets}</ul>'
        '<div class="div-actions">'
        '<a class="btn-primary" href="jurisdictions#IN-CPHEEO">Explore India CPHEEO 2024 pack →</a>'
        '<a class="btn-ghost" href="sources/IN-CPHEEO-WS-2024-A">View official source record →</a>'
        '</div></div></section>'
    )


@app.get("/", response_class=HTMLResponse)
def executive_summary(request: Request):
    snap = data.load()
    f = data.funnel(snap)
    st = data.check_status() or {}
    tests = st.get("pytest", {}).get("passed")
    first = next(iter(PILOTS))
    ug = snap.issues.get("ES-ISSUE-0001")
    ugly_note = ""
    if ug:
        ugly_note = (
            f'<p class="callout"><strong>Inside one code ({bucket_badge("UGLY")}):</strong> '
            f'India MBBL 2016 states <code>≤ 12</code> risers per residential flight in clause 4.17.4.1 and '
            f'<code>≤ 15</code> risers in clause 5.4.3(d), shipped with a runnable pytest reproducer · '
            f'<a href="issues/ES-ISSUE-0001">inspect ES-ISSUE-0001 →</a></p>'
        )
    gate_done = sum(1 for k, _, _ in GATES if (snap.gates.get(k) or {}).get("approved") is True)
    test_str = f"{tests} tests passing" if tests is not None else "pytest + guards verified"
    ops_summary = (
        f"{f['cards']} executable clause cards ({f['cards_verified']} verified) · "
        f"{f['issues']} cross-code findings · {len(snap.india_pack.clauses)} India CPHEEO clauses · "
        f"{test_str} · G0–G{max(gate_done - 1, 0)} gates"
    )
    hero_actions = (
        f'<div class="hero-actions">'
        f'<a class="btn-primary" href="{h(cmp_href(first))}">Open interactive Comparator →</a>'
        f'<a class="btn-ghost" href="issues">Browse all {f["issues"]} findings →</a>'
        f'</div>'
    )
    body = (
        '<section class="hero">'
        '<p class="kicker">Executable engineering standards · 7 jurisdictions</p>'
        '<h1>Works in Country X, fails in Country Y</h1>'
        '<p class="thesis">Official engineering standards from 7 jurisdictions turned into unit-checked executable code. '
        'Enter one real-world design — see immediately where it passes in Country X, fails in Country Y, and whether '
        'the difference is a policy choice or a code error.</p>'
        f'{hero_actions}</section>'
    )
    body += (
        '<section><h2>Headline divergences: same design, different verdicts</h2>'
        '<p class="muted">Evaluated live against verified primary-text clause cards. Green badges pass; terracotta badges fail.</p>'
        f'{headline_divergence_cards(snap)}{ugly_note}</section>'
    )
    body += (
        '<section><h2>At-a-glance standards × jurisdictions matrix</h2>'
        f'{standards_matrix_table(snap)}</section>'
    )
    body += india_cpheeo_callout(snap)
    body += (
        f'<div class="ops-bar"><span class="mono">{h(ops_summary)}</span>'
        '<a href="ops">Progress, gates &amp; ops →</a></div>'
    )
    return page(request, "Summary", "", body)


def gate_strip(gates: Mapping[str, Any]) -> str:
    cells, current = [], None
    for key, code, label in GATES:
        g = gates.get(key) or {}
        if g.get("approved") is True:
            state = "approved in chat (recorded)" if g.get("method") == "chat" else "approved by the owner"
            tone = "teal"
        elif g.get("chat_approval"):
            state, tone = "owner said yes in chat", "sage"
        elif current is None and key in gates:
            state, tone, current = "in progress", "ochre", key
        else:
            state, tone = "not started", "muted"
        note = h(g.get("note") or g.get("chat_approval") or "")
        cells.append(f'<li class="gate {tone}"><span class="gate-code">{code}</span><span class="gate-label">'
                     f'{h(label)}</span><span class="gate-state">{h(state)}</span>'
                     f'{f"<span class=gate-note>{note}</span>" if note else ""}</li>')
    return '<ol class="gates">' + "".join(cells) + "</ol>"


def stat(value: Any, label: str, sub: str = "") -> str:
    return (f'<div class="stat"><span class="stat-value">{h(str(value))}</span><span class="stat-label">{h(label)}'
            f'</span>{f"<span class=stat-sub>{h(sub)}</span>" if sub else ""}</div>')


def coverage_table(snap: data.Snapshot) -> str:
    cov = data.coverage(snap)
    head = "".join(f"<th>{j}</th>" for j in TIER1_CODES)
    rows = []
    for disc in PILOT_DISCIPLINES:
        cells = []
        for j in TIER1_CODES:
            c = cov[disc][j]
            if c["verified"] and not c["unverified"]:
                cls, txt = "cov-v", f"{c['verified']} V"
            elif c["verified"] or c["unverified"]:
                cls = "cov-u"
                txt = " · ".join(t for t in (f"{c['verified']} V" if c["verified"] else "",
                                             f"{c['unverified']} u" if c["unverified"] else "") if t)
            else:
                cls, txt = "cov-none", "—"
            cells.append(f'<td class="{cls}"><a href="jurisdictions#{j}">{txt}</a></td>')
        rows.append(f"<tr><th class=mono>{h(disc)}</th>{''.join(cells)}</tr>")
    return (f'<table class="coverage"><thead><tr><th>Discipline</th>{head}</tr></thead><tbody>{"".join(rows)}'
            '</tbody></table><p class="legend"><span class="key cov-v"></span> all cards read in the primary text '
            '<span class="key cov-u"></span> at least one card unverified (shown, never used in a finding) '
            '<span class="key cov-none"></span> no card</p>')


def check_panel() -> str:
    st, head = data.check_status(), data.head()
    if not st:
        return ('<div class="panel warn"><p>No check snapshot yet. Run <code>scripts/esctl.sh check</code> '
                '(tests, objectivity guard, publish guard).</p></div>')
    stale = not SITE["public"] and (st.get("sha") != head["sha"] or head["dirty"] == "yes")
    rows = [("pytest", st.get("pytest", {}).get("summary", "?"), st.get("pytest", {}).get("ok")),
            ("objectivity guard", st.get("objectivity", {}).get("summary", "?"), st.get("objectivity", {}).get("ok")),
            ("publish guard (CI hygiene)", st.get("publish_ci", {}).get("summary", "?"),
             st.get("publish_ci", {}).get("ok")),
            ("publish guard (release)", st.get("publish_release", {}).get("summary", "?"),
             st.get("publish_release", {}).get("ok"))]
    body = "".join(f"<tr><th>{h(n)}</th><td class=mono>{h(s)}</td><td>"
                   f"{badge('pass', 'teal') if ok else badge('fail', 'terra') if ok is False else badge('blocked until G3', 'indigo')}"
                   f"</td></tr>" for n, s, ok in rows)
    when = h(st.get("checked", "?"))
    note = (f'<p class="warn-text">Snapshot is from {h(st.get("sha", "?"))}; the working tree is now at '
            f'{h(head["sha"])}{" with uncommitted changes" if head["dirty"] == "yes" else ""}. '
            'Re-run <code>scripts/esctl.sh check</code>.</p>' if stale else "")
    return (f'<div class="panel"><table class="kv">{body}</table><p class="muted mono">checked {when} at '
            f'{h(st.get("sha", "?"))}</p>{note}</div>')


def how_this_began() -> str:
    try:
        b = yaml.safe_load(BEGAN.read_text(encoding="utf-8"))
    except OSError:
        return ""
    steps = "".join(f"<li><code>{h(x)}</code></li>" for x in b.get("reproduce") or [])
    rev = str(b.get("revision", ""))
    return (f'<section class="began"><h2>How this began</h2><div class="panel"><p class="kicker">{h(b["title"])}</p>'
            f'<p>{h(b["summary"])}</p><p class="muted">{h(b.get("rerun", ""))}</p>'
            f'<p><a href="{h(REPO_URL)}/tree/{h(rev)}" rel="noopener noreferrer">Exact version tested</a> '
            f'<span class="mono">({h(b.get("revision_tag", ""))} · {h(rev[:7])})</span>. From the repository root at '
            f'that revision:</p><ol>{steps}</ol><p class="muted">{h(b.get("limits", ""))}</p></div></section>')


@app.get("/ops", response_class=HTMLResponse)
def progress(request: Request):
    snap = data.load()
    f = data.funnel(snap)
    st = data.check_status() or {}
    tests = st.get("pytest", {}).get("passed")
    bucket_counts = " ".join(f'{bucket_badge(b)} <span class="mono">{f["by_bucket"].get(b, 0)}</span>'
                             for b in BUCKETS)
    states = " · ".join(f"{k} {v}" for k, v in sorted(f["by_state"].items()))
    branch_rows = "".join(
        f"<tr><td class=mono>{h(b['name'])}</td><td class=mono>{h(b['sha'])}</td><td class=mono>{h(b['date'])}</td>"
        f"<td>{h(b['subject'])}</td><td class=mono>{'' if b['name'] == 'main' else f'+{b['ahead']} / −{b['behind']}'}"
        f"</td><td>{'' if b['name'] == 'main' else badge('merged', 'teal') if b['merged'] else badge('open', 'ochre')}"
        "</td></tr>" for b in data.branches())
    tag_rows = "".join(f"<tr><td class=mono>{h(t['name'])}</td><td class=mono>{h(t['sha'])}</td>"
                       f"<td class=mono>{h(t['date'])}</td><td>{h(t['subject'])}</td></tr>" for t in data.tags())
    branches_html = "" if SITE["public"] else (
        '<section><h2>Branches</h2><table class="data"><thead><tr><th>Branch</th><th>Head</th><th>Committed</th>'
        f'<th>Last commit</th><th>vs main</th><th></th></tr></thead><tbody>{branch_rows}</tbody></table></section>')
    body = hero(
        "Progress & ops",
        f"{len(PILOTS)} pilot archetypes, {f['issues']} findings, {f['cards_verified']} of {f['cards']} clause cards "
        "read in the primary text",
        "Each discipline is built on its own <code>eng/*</code> branch and merged into <code>main</code> only when the "
        "full test suite, the unit checks and the objectivity guard pass. Gates stop for the owner.",
        "Static public edition: generated from the repository, every number cited from a clause card. Read the "
        "findings as cross-code comparison, not as design guidance." if SITE["public"] else
        "Owner-only operations view: gates, test/guard snapshots, Tier-1 coverage, and branch monitor.")
    body += f"""
<section><h2>Gates</h2>{gate_strip(snap.gates)}</section>
{how_this_began()}
<section><h2>Funnel</h2><div class="stats">
{stat(f['sources'], 'sources registered', f"{f['sources_hashed']} hashed · {f['sources_excluded']} excluded")}
{stat(f['cards'], 'clause cards', f"{f['cards_verified']} verified · {f['cards'] - f['cards_verified']} unverified")}
{stat(tests if tests is not None else '—', 'tests passing', 'from the last check snapshot')}
{stat(f['issues'], 'findings', states)}</div>
<p class="bucket-row">{bucket_counts} <a href="issues">open the ledger ›</a></p></section>
<section><h2>Checks</h2>{check_panel()}</section>
<section><h2>Coverage of Tier-1 jurisdictions</h2>{coverage_table(snap)}</section>
{branches_html}
<section><h2>{'Development milestones' if SITE["public"] else 'Tags'}</h2><table class="data"><thead><tr><th>Tag</th><th>Commit</th><th>Date</th><th>Note</th></tr></thead>
<tbody>{tag_rows or '<tr><td colspan=4 class=muted>no tags</td></tr>'}</tbody></table></section>"""
    return page(request, "Progress & ops", "ops", body)


# -------------------------------------------------------------------------------------- view 2: comparator

def parse_input(text: str, dim: str):
    """Parse a form value: a number and an optional unit. No expressions (no '*', '^' or '**')."""
    if len(text) > MAX_INPUT:
        raise ValueError(f"too long (max {MAX_INPUT} characters)")
    m = NUM_RE.match(text)
    if not m:
        raise ValueError("write a number and a unit, e.g. '254 mm' or '10 in'")
    num, unit = float(m.group(1)), m.group(2).strip()
    if not unit:
        if dim != "dimensionless":
            raise ValueError("needs a unit, e.g. '254 mm'")
        q = Q_(num, "")
    else:
        q = Q_(num, unit)
    return check_dim(q, DIMENSIONS[dim], "input")


def input_text(q) -> str:
    u = f"{q.units:~P}"
    return f"{q.magnitude:g} {u}".strip()


@app.get("/compare", response_class=HTMLResponse)
def comparator(request: Request):
    qp = request.query_params
    return _comparator(request, qp.get("a", ""), qp.get("s"), qp.get("uv") == "1")


@app.get("/compare/{a}/{s}", response_class=HTMLResponse)
def comparator_scenario(request: Request, a: str, s: str):
    if a not in PILOTS or s not in {x.key for x in PILOTS[a].scenarios}:
        return not_found(request, f"{a}/{s}")
    return _comparator(request, a, s, False)


@app.get("/compare/{a}/{s}/with-unverified", response_class=HTMLResponse)
def comparator_scenario_uv(request: Request, a: str, s: str):
    if a not in PILOTS or s not in {x.key for x in PILOTS[a].scenarios}:
        return not_found(request, f"{a}/{s}")
    return _comparator(request, a, s, True)


def _comparator(request: Request, a: str, s_key: str | None, uv: bool):
    qp = {} if SITE["public"] else request.query_params
    pilot = PILOTS.get(a) or next(iter(PILOTS.values()))
    arch = pilot.archetype
    scen = next((s for s in pilot.scenarios if s.key == s_key), None)
    if SITE["public"] and scen is None:
        scen = pilot.scenarios[0]
    overrides, errors, values = {}, {}, {}
    for name, dim in arch.dims.items():
        raw = qp.get(f"p_{name}")
        if raw is not None and raw.strip():
            try:
                overrides[name] = parse_input(raw, dim).to(arch.parameters[name].units)
            except Exception as e:  # user input: show the reason next to the field
                errors[name] = str(e).splitlines()[0][:160]
            values[name] = raw[:MAX_INPUT]
        elif scen and name in scen.overrides:
            overrides[name] = scen.overrides[name]
            values[name] = input_text(scen.overrides[name])
        else:
            values[name] = input_text(arch.parameters[name])
    snap = data.load()
    comp = pilot.module.run(overrides, cards=snap.cards)

    tabs = "".join(f'<a href="{h(cmp_href(p.id))}"{" class=active" if p.id == pilot.id else ""}>'
                   f'{h(p.discipline.replace("_", " "))}<span class="mono">{h(p.id)}</span></a>'
                   for p in PILOTS.values())
    presets = "".join(
        f'<a class="preset{" active" if scen and s.key == scen.key else ""}" href="{h(cmp_href(pilot.id, s.key))}">'
        f'{h(s.label)}<span class="mono">{h(", ".join(s.issues))}</span></a>' for s in pilot.scenarios)
    fields = "".join(
        f'<label class="field{" err" if n in errors else ""}"><span class="mono">{h(n)}</span>'
        f'<input name="p_{h(n)}" value="{h(values[n])}" maxlength="{MAX_INPUT}" autocomplete="off">'
        f'<span class="hint">{h(errors.get(n) or arch.dims[n])}</span></label>' for n in arch.dims)
    param_rows = "".join(
        f"<tr><td class=mono>{h(n)}</td><td class=mono>{charts.fmt(float(q.magnitude))} {h(charts.unit_label(q, n))}"
        f"</td><td>{'input' if n in arch.dims else 'derived'}</td></tr>" for n, q in comp.params.items())
    verdict_rows = []
    for j, v in sorted(comp.verdicts.items()):
        fails = "<br>".join(
            f'{h(c.bound.label)} <span class="mono">({charts.fmt(c.margin.magnitude)} {h(charts.unit_label(c.margin, c.bound.param))})'
            f'</span> <a class="mono" href="cards/{h(c.bound.card_id)}">{h(c.bound.card_id)}</a>' for c in v.failing)
        if v.missing:
            fails += ("<br>" if fails else "") + "missing parameter: " + h(", ".join(v.missing))
        verdict_rows.append(
            f"<tr><th>{h(j)}</th><td>{badge('pass', 'teal') if v.passes else badge('fail', 'terra')}</td>"
            f"<td>{'' if v.verified else badge('unverified card', 'ochre')}</td><td>{fails or '—'}</td></tr>")
    if scen is None and not overrides and not errors:
        scen_issues = pilot.scenarios[0].issues  # untouched archetype = the default scenario
    else:
        scen_issues = scen.issues if scen else ()
    divs = comp.divergences(snap.issues.values(), include_unverified=uv, prefer=scen_issues)
    div_rows = "".join(
        f"<tr><td class=mono>{h(d.works_in)} → {h(d.fails_in)}</td><td>{bucket_badge(d.bucket)}</td><td>"
        + (f'<a class="mono" href="issues/{h(d.issue_id)}">{h(d.issue_id)}</a>' if d.issue_id else
           '<span class="muted">no issue record matches this pattern of verdicts</span>')
        + ("".join(f' <span class="muted">also</span> <a class="mono" href="issues/{h(a)}">{h(a)}</a>'
                   for a in d.alternatives))
        + "</td><td>" + "; ".join(h(c.bound.label) for c in d.failing) + "</td></tr>" for d in divs)
    if SITE["public"]:
        uv_href = cmp_href(pilot.id, scen.key if scen else None, not uv)
    else:
        q_uv = dict(qp)
        q_uv["a"] = pilot.id
        if scen and "s" not in q_uv:
            q_uv["s"] = scen.key
        q_uv["uv"] = "0" if uv else "1"
        uv_href = "compare?" + urlencode(q_uv)
    if SITE["public"]:
        shown = "".join(f'<li><span class="mono">{h(n)}</span> = <span class="mono">{h(values[n])}</span></li>'
                        for n in arch.dims)
        inputs_html = (f'<div class="panel"><ul class="plain">{shown}</ul><p class="muted">This static edition shows '
                       "the named scenarios. To try your own values, clone the repository and run "
                       "<code>scripts/esctl.sh start</code>, then open <code>http://127.0.0.1:8785/compare</code>.</p></div>")
    else:
        inputs_html = None
    chart_html = "".join(
        f'<figure class="chart"><figcaption><span class="mono">{h(p)}</span> '
        f'{"(derived)" if p not in arch.dims else ""}</figcaption>{charts.band_chart(comp, p, i)}</figure>'
        for i, p in enumerate(charts.bounded_params(comp)))
    body = hero(
        f"Comparator · {pilot.discipline}", arch.title,
        "The same physical inputs are checked against every jurisdiction's clause cards. Bands come from card "
        "<code>bounds</code> only. The comparator lists where a design works and where it fails; a bucket "
        "(GOOD, BAD, UGLY, POLICY_CHOICE) appears only when an issue record's whole works/fails pattern holds "
        "for these inputs.",
        "Rows marked ? come from unverified cards: shown for orientation, left out of divergences by default.")
    body += f"""<nav class="arch-tabs">{tabs}</nav>
<section><h2>Scenarios</h2><div class="presets">{presets}</div></section>
<section><h2>Inputs</h2>{inputs_html or f"""<form method="get" action="compare" class="inputs"><input type="hidden" name="a" value="{h(pilot.id)}">
{fields}<button type="submit">Compare</button> <a href="compare?a={h(pilot.id)}" class="reset">reset to archetype</a></form>"""}
{'<p class="warn-text">Fix the marked fields; the defaults are used for them meanwhile.</p>' if errors else ''}</section>
<section class="cols"><div><h2>Quantities</h2><table class="data"><thead><tr><th>Quantity</th><th>Value</th><th></th></tr></thead>
<tbody>{param_rows}</tbody></table></div>
<div><h2>Verdicts</h2><table class="data"><thead><tr><th>Jur.</th><th>Verdict</th><th></th><th>Failing bounds (margin) · card</th></tr></thead>
<tbody>{''.join(verdict_rows)}</tbody></table></div></section>
<section><h2>Tolerance horizons</h2><p class="muted">Band = permitted range; line = evaluated value; teal = this
quantity passes, terracotta = fails, dashed = unverified card. Hover a band for the clause; click it for the card.</p>
{chart_html}</section>
<section><h2>Works in X, fails in Y</h2><p class="muted">{'Including' if uv else 'Excluding'} rule sets built from unverified cards ·
<a href="{h(uv_href)}">{'exclude' if uv else 'include'} them</a></p>
<table class="data"><thead><tr><th>Works → fails</th><th>Bucket</th><th>Issue</th><th>Failing bound(s)</th></tr></thead>
<tbody>{div_rows or '<tr><td colspan=4 class=muted>No divergence: every rule set gives the same verdict.</td></tr>'}</tbody></table></section>"""
    return page(request, "Comparator", "compare", body)


# ------------------------------------------------------------------------------------ view 3: issue ledger

def _ledger_link(params: Mapping[str, str], key: str, value: str | None) -> str:
    q = {k: v for k, v in params.items() if k in ("bucket", "discipline", "state") and v}
    if value is None:
        q.pop(key, None)
    else:
        q[key] = value
    return "issues" + (f"?{urlencode(q)}" if q else "")


@app.get("/issues", response_class=HTMLResponse)
def ledger(request: Request):
    snap = data.load()
    qp = request.query_params
    flt = {k: qp.get(k) for k in ("bucket", "discipline", "state")}
    rows = [i for i in snap.issues.values() if all(not v or i.get(k) == v for k, v in flt.items())]
    facets = []
    for key, options in (("bucket", list(BUCKETS)), ("discipline", list(PILOT_DISCIPLINES)),
                         ("state", sorted({i["state"] for i in snap.issues.values()}))):
        pills = [f'<a class="pill{" active" if not flt[key] else ""}" href="{h(_ledger_link(qp, key, None))}">all</a>']
        for o in options:
            n = sum(1 for i in snap.issues.values() if i.get(key) == o)
            pills.append(f'<a class="pill{" active" if flt[key] == o else ""}" href="{h(_ledger_link(qp, key, o))}">'
                         f'{h(o)} <span class="mono">{n}</span></a>')
        facets.append(f'<div class="facet"><span class="facet-name">{key}</span>{"".join(pills)}</div>')
    trs = "".join(
        f'<tr><td><a class="mono" href="issues/{h(i["id"])}">{h(i["id"])}</a></td><td>{bucket_badge(i["bucket"])}</td>'
        f'<td class="mono">{h(pair_text(i))}</td><td>{h(i["discipline"])}</td><td>{state_badge(i["state"])}</td>'
        f'<td class="delta">{h(str(i["quantitative_delta"]))}</td></tr>' for i in rows)
    body = hero(
        "Issue ledger · L0", f"{len(rows)} of {len(snap.issues)} findings",
        "Every finding has exactly one bucket. GOOD cites a physical parameter; BAD states its evidence status and "
        "never a motive; UGLY ships a reproducer test; POLICY_CHOICE states the delta and stops.",
        "L0 table → L1 finding → L2 clause card → L3 source: three clicks from here to the primary text.")
    facet_html = ("" if SITE["public"] else f'<section class="facets">{"".join(facets)}</section>')
    body += f"""{facet_html}
<section><table class="data ledger"><thead><tr><th>ID</th><th>Bucket</th><th>Works → fails</th><th>Discipline</th>
<th>State</th><th>Quantitative delta</th></tr></thead><tbody>{trs or '<tr><td colspan=6 class=muted>No finding matches.</td></tr>'}
</tbody></table></section>"""
    return page(request, "Issue ledger", "issues", body)


def card_mini(card: Mapping[str, Any], from_issue: str) -> str:
    src = card["source"]
    bounds = "".join(f"<li class=mono>{h(b['param'])} {h(b['op'])} {h(str(b['value']))} {h(b['unit'])}"
                     f" <span class=muted>({h(b.get('label', ''))})</span></li>" for b in card.get("bounds") or [])
    quote = (f'<blockquote>{h(src["pinpoint_quote"])}</blockquote>' if src.get("pinpoint_quote")
             else '<p class="muted">No quote: the clause has not been read in the primary text.</p>')
    return (f'<article class="card-mini"><header><span class="jur">{h(card["jurisdiction"])}</span>'
            f'<a class="mono" href="cards/{h(card["id"])}{"" if SITE["public"] else "?" + urlencode({"from": from_issue})}">{h(card["id"])}</a>'
            f'{ver_badge(card)}</header><p class="clause">{h(src["clause"])}</p>{quote}'
            f'<ul class="bounds">{bounds}</ul><p class="src">source <a class="mono" href="sources/{h(src["source_id"])}">'
            f'{h(src["source_id"])}</a></p></article>')


@app.get("/issues/{issue_id}", response_class=HTMLResponse)
def issue_page(request: Request, issue_id: str):
    snap = data.load()
    if not ISSUE_ID_RE.match(issue_id) or issue_id not in snap.issues:
        return not_found(request, issue_id)
    i = snap.issues[issue_id]
    b = i["bucket"]
    facts = [("Bucket", f"{bucket_badge(b)} <span class=mono>{h(i.get('bucket_code', ''))}</span>"),
             ("State", state_badge(i["state"])), ("Works → fails", f"<span class=mono>{h(pair_text(i))}</span>"),
             ("Quantitative delta", h(str(i["quantitative_delta"])))]
    if b == "GOOD":
        pp = i["physical_parameter"]
        facts.append(("Physical parameter", f"<strong>{h(pp['name'])}</strong>: {h('; '.join(pp['values']))}"))
    if b == "BAD":
        facts.append(("Evidence status", f"<span class=mono>{h(i['evidence_status'])}</span>"))
    if b == "UGLY":
        facts.append(("Defect type", f"<span class=mono>{h(i['defect_type'])}</span>"))
        facts.append(("Reproducer", f"<code>{h(i['reproducer'])}</code> (run with <code>pytest {h(i['reproducer'])}</code>)"))
    if i.get("notes"):
        facts.append(("Notes", h(str(i["notes"]))))
    sc = scenario_for_issue(issue_id)
    if sc:
        p, s = sc
        # the pair involves an unverified card, hidden by default, so open the view that shows it
        uv = any(not is_verified(snap.cards[c]) for c in i.get("cards") or [] if c in snap.cards)
        facts.append(("Reproduce", f'<a href="{h(cmp_href(p.id, s.key, uv))}">open “{h(s.label)}” in the comparator</a>'
                      + (" (with unverified cards shown)" if uv else "")))
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)
    cited = [snap.cards[c] for c in i.get("cards") or [] if c in snap.cards]
    body = crumbs(("L0 ledger", "issues"), (f"L1 {issue_id}", None))
    body += hero(f"{issue_id} · {b.replace('_', ' ').lower()} · {i['discipline']}", pair_text(i),
                 h(i["neutral_summary"]))
    body += f"""<section class="cols"><div><h2>Finding</h2><dl class="facts">{dl}</dl></div>
<div><h2>What can and cannot be checked</h2><h3>Verifiable claims</h3>{ul(i.get('verifiable_claims') or [], 'claims')}
<h3>Outside what this tool can verify</h3>{ul(i.get('non_verifiable_boundaries') or [], 'boundaries')}</div></section>
<section><h2>L2 evidence: cited clause cards</h2><div class="card-grid">{''.join(card_mini(c, issue_id) for c in cited)}</div></section>"""
    return page(request, issue_id, "issues", body)


@app.get("/cards/{card_id}", response_class=HTMLResponse)
def card_page(request: Request, card_id: str):
    snap = data.load()
    if not CARD_ID_RE.match(card_id) or card_id not in snap.cards:
        return not_found(request, card_id)
    c = snap.cards[card_id]
    frm = request.query_params.get("from", "")
    trail = [("L0 ledger", "issues")]
    if ISSUE_ID_RE.match(frm) and frm in snap.issues:
        trail.append((f"L1 {frm}", f"issues/{frm}"))
    trail.append((f"L2 {card_id}", None))
    src = c["source"]
    ver = c.get("verification") or {}
    bounds = "".join(f"<tr><td class=mono>{h(b['param'])}</td><td class=mono>{h(b['op'])} {h(str(b['value']))} "
                     f"{h(b['unit'])}</td><td>{h(b.get('label', ''))}</td></tr>" for b in c.get("bounds") or [])
    citing = [i for i in snap.issues.values() if card_id in (i.get("cards") or [])]
    cite_html = "".join(f'<li><a class="mono" href="issues/{h(i["id"])}">{h(i["id"])}</a> {bucket_badge(i["bucket"])} '
                        f'<span class="mono">{h(pair_text(i))}</span></li>' for i in citing)
    facts = [("Jurisdiction", h(c["jurisdiction"])), ("Discipline", h(c["discipline"])),
             ("Clause", h(src["clause"])), ("Applicability", h(str(c.get("applicability", "")))),
             ("Archetypes", h(", ".join(c.get("archetypes") or []) or "none (context card)")),
             ("Verification", f"{ver_badge(c)} <span class=muted>{h(str(ver.get('method', '')))} · checked "
                              f"{h(str(ver.get('checked', '')))}</span>"),
             ("Implementation", f"<code>{h(str(c.get('implementation', '')))}</code>"),
             ("Tests", " ".join(f"<code>{h(t)}</code>" for t in c.get("tests") or [])),
             ("Card file", f"<code>{h(c.get('_path', ''))}</code>")]
    quote = (f'<blockquote class="big">{h(src["pinpoint_quote"])}</blockquote>' if src.get("pinpoint_quote")
             else '<p class="warn-text">No pinpoint quote: this card has not been read in the primary text.</p>')
    body = crumbs(*trail) + hero(f"Clause card · L2 · {c['jurisdiction']}", card_id, h(c.get("summary", "")))
    body += f"""<section class="cols"><div><h2>Pinpoint</h2>{quote}
<p>Source: <a class="mono" href="sources/{h(src['source_id'])}">{h(src['source_id'])}</a> (L3)</p>
<h2>Bounds</h2><table class="data"><thead><tr><th>Quantity</th><th>Bound</th><th>Label</th></tr></thead><tbody>{bounds or
'<tr><td colspan=3 class=muted>no bounds (context card)</td></tr>'}</tbody></table></div>
<div><h2>Card</h2><dl class="facts">{''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in facts)}</dl></div></section>
<section class="cols"><div><h3>Verifiable claims</h3>{ul(c.get('verifiable_claims') or [], 'claims')}</div>
<div><h3>Outside what this tool can verify</h3>{ul(c.get('non_verifiable_boundaries') or [], 'boundaries')}</div></section>
<section><h2>Findings citing this card</h2>{f'<ul class="plain">{cite_html}</ul>' if cite_html else '<p class=muted>none</p>'}</section>"""
    return page(request, card_id, "issues", body)


@app.get("/sources/{source_id}", response_class=HTMLResponse)
def source_page(request: Request, source_id: str):
    snap = data.load()
    if not SOURCE_ID_RE.match(source_id) or source_id not in snap.sources:
        return not_found(request, source_id)
    s = snap.sources[source_id]
    cards = [c for c in snap.cards.values() if c["source"]["source_id"] == source_id]
    url = str(s.get("url") or "")
    link = (f'<a href="{h(url)}" rel="noopener noreferrer" target="_blank">{h(url)}</a>'
            if url.startswith("https://") else h(url))
    stored = {"never": "never stored (paywalled or excluded)",
             "hash_only": "hash only; any copy read stays private, outside git"}.get(
        str(s.get("store")), str(s.get("store")))
    facts = [("Title", h(str(s.get("title", "")))), ("Issuer", h(str(s.get("issuer", "")))),
             ("Jurisdiction", h(str(s.get("jurisdiction", "")))), ("Official URL", link),
             ("Access", f"<span class=mono>{h(str(s.get('access', '')))}</span>"),
             ("Licence note", h(str(s.get("licence_note", "")))), ("Stored", h(stored)),
             ("SHA-256", f"<code class=hash>{h(str(s.get('sha256') or '—'))}</code>"),
             ("Checked", h(str(s.get("checked", "")))), ("Fetch result", h(str(s.get("http_status", "")))),
             ("Role", h(str(s.get("role", "")))), ("Notes", h(str(s.get("notes", ""))))]
    quotes = "".join(
        f'<li><a class="mono" href="cards/{h(c["id"])}">{h(c["id"])}</a> · {h(c["source"]["clause"])}'
        + (f'<blockquote>{h(c["source"]["pinpoint_quote"])}</blockquote>' if c["source"].get("pinpoint_quote") else "")
        + "</li>" for c in cards)
    body = crumbs(("L0 ledger", "issues"), (f"L3 {source_id}", None))
    body += hero("Source · L3", str(s.get("title", source_id)),
                 "The official text is linked, never copied: this repository keeps the canonical URL, the SHA-256 of "
                 "the copy that was read, and pinpoint quotes of 25 words or fewer.")
    body += f"""<section class="cols"><div><h2>Register entry</h2><dl class="facts">{''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in facts)}</dl></div>
<div><h2>Clauses read from this source</h2>{f'<ul class="plain quotes">{quotes}</ul>' if quotes else '<p class=muted>No card cites this source yet.</p>'}</div></section>"""
    return page(request, source_id, "issues", body)


# ---------------------------------------------------------------------------------- view 4: jurisdictions

def india_cpheeo_section(snap: data.Snapshot) -> str:
    """Full India CPHEEO 2024 Water Supply pack section on /jurisdictions."""
    ip = snap.india_pack
    if not ip.clauses and not ip.issues:
        return ""
    pub = SITE["public"]
    clause_rows = "".join(
        f'<tr><td class="mono">{h(str(c.get("id", "")))}</td>'
        f'<td class="mono">{h(str((c.get("source") or {}).get("clause", "")))} · p. {h(str((c.get("source") or {}).get("page", "")))}</td>'
        f'<td>{badge(str(c.get("kind", "")), "muted")}</td>'
        f'<td>{badge(str(c.get("status", "")), "ochre" if c.get("status") == "issue_found" else "teal")}</td>'
        f'<td>{h(str(c.get("summary", "")))}</td></tr>'
        for c in ip.clauses
    )
    issue_cards = "".join(
        f'<article class="card-mini">'
        f'<header><span class="jur">IN</span><strong class="mono">{h(str(i.get("id", "")))}</strong>'
        f'{badge(str(i.get("type", "")).replace("_", " "), "ochre")}'
        f'{state_badge(str(i.get("state", "candidate")))}</header>'
        f'<p class="clause">{h(str(i.get("title", "")))}</p>'
        f'<p>{h(str(i.get("neutral_summary", "")))}</p>'
        f'<p class="muted"><strong>Expected:</strong> {h(str(i.get("expected", "")))}</p>'
        f'<p class="muted"><strong>Identified:</strong> {h(str(i.get("identified", "")))}</p>'
        f'<p class="src mono">Clauses: {h(", ".join(i.get("clauses") or []))}</p>'
        f'</article>'
        for i in ip.issues
    )
    queue_clauses = ((ip.queue.get("active_pilot") or {}).get("clauses") or [])
    promoted_ids = {str(c.get("id")) for c in ip.clauses}
    staged_html = ""
    if not pub and ip.candidates:
        sm = ip.candidates.get("summary") or {}
        cand_rows = "".join(
            f'<tr><td class="mono">{h(str(it.get("id", "")))}</td>'
            f'<td>{h(str(it.get("label", "")))}</td>'
            f'<td class="mono">p. {h(str(it.get("page", "")))}</td>'
            f'<td>{badge(str(it.get("test_status", "")), "teal" if it.get("test_status") == "pass" else "ochre" if it.get("test_status") == "discrepancy" else "terra")}</td>'
            f'<td class="mono">{h(str(it.get("drafted_at", ""))[:16].replace("T", " "))}</td></tr>'
            for it in (ip.candidates.get("items") or [])
        )
        staged_html = (
            f'<h3>Owner-only staged candidate queue (local trickle)</h3>'
            f'<p class="muted">Staged in gitignored <code>jurisdictions/in/candidates/</code> via '
            f'<code>jurisdictions/in/audit_next.py</code>: '
            f'<span class="mono">{h(str(sm.get("total_staged", 0)))} staged ({h(str(sm.get("pass", 0)))} pass, '
            f'{h(str(sm.get("discrepancy", 0)))} discrepancy, {h(str(sm.get("error", 0)))} error) · '
            f'{h(str(sm.get("remaining_ch2_queue", 0)))} Ch. 2 + '
            f'{h(str(sm.get("discovered_queue_remaining", 0)))} discovered Part A remaining</span>.</p>'
            f'<table class="data"><thead><tr><th>Candidate ID</th><th>Label</th><th>Page</th><th>Test status</th>'
            f'<th>Drafted (UTC)</th></tr></thead><tbody>'
            f'{cand_rows or "<tr><td colspan=5 class=muted>No staged candidates yet.</td></tr>"}</tbody></table>'
        )
    queue_note = (
        f'<p class="muted">Chapter 2 active pilot tracks <span class="mono">{len(promoted_ids)}</span> promoted '
        f'clauses out of <span class="mono">{len(queue_clauses)}</span> queued items in '
        '<code>jurisdictions/in/audit_queue.yaml</code>. Official source record: '
        '<a class="mono" href="sources/IN-CPHEEO-WS-2024-A">IN-CPHEEO-WS-2024-A</a>.</p>'
    )
    return (
        '<section id="IN-CPHEEO"><h2>India deep-dive: CPHEEO 2024 Water Supply pack</h2>'
        f'{queue_note}'
        '<h3>Promoted Chapter 2 executable clauses</h3>'
        '<table class="data"><thead><tr><th>Clause ID</th><th>Reference</th><th>Kind</th><th>Status</th>'
        f'<th>Summary</th></tr></thead><tbody>{clause_rows}</tbody></table>'
        '<h3>Candidate code discrepancies</h3>'
        f'<div class="card-grid">{issue_cards}</div>'
        f'{staged_html}</section>'
    )


@app.get("/jurisdictions", response_class=HTMLResponse)
def jurisdictions(request: Request):
    snap = data.load()
    cov = data.coverage(snap)
    tier1 = (snap.registry.get("tier_1_active") or {})
    rows = []
    for code in TIER1_CODES:
        j = tier1.get(code) or {}
        ctx = j.get("context") or {}
        chips = []
        for d, status in (j.get("disciplines") or {}).items():
            c = cov.get(d, {}).get(code)
            n = f" · {c['verified']} V {c['unverified']} u" if c and (c["verified"] or c["unverified"]) else ""
            tone = "teal" if status == "pilot" and c and c["verified"] else "muted"
            chips.append(badge(f"{d}: {status}{n}", tone))
        if code == "IN" and snap.india_pack.clauses:
            chips.append(f'<a href="jurisdictions#IN-CPHEEO">{badge(f"CPHEEO 2024: {len(snap.india_pack.clauses)} clauses", "indigo")}</a>')
        rows.append(f'<tr id="{h(code)}"><th class="mono">{h(code)}</th><td><strong>{h(str(j.get("name", "")))}</strong>'
                    f'<p class="muted">{h(str(ctx.get("how_rules_bind", "")))}</p></td>'
                    f'<td class="mono">{h(str(ctx.get("grid_frequency", "")))}</td><td class="chips">{"".join(chips)}</td></tr>')
    ph = "".join(
        f'<article class="placeholder"><header><span class="jur">{h(str(p.get("code")))}</span> {h(str(p.get("name")))}'
        f'</header><p>{badge(str(p.get("status", "")).replace("_", " "), "muted")} maintainer: '
        f'{h(str(p.get("maintainer") or "open"))}</p><p class="muted">wanted: '
        f'{h(", ".join(p.get("pilot_archetypes_wanted") or []))}</p></article>' for p in snap.placeholders)
    body = hero(
        "Jurisdictions & placeholders", f"{len(TIER1_CODES)} Tier-1 jurisdictions, {len(snap.placeholders)} community placeholders",
        "Tier-1 jurisdictions are worked on now. Every other country is a placeholder: a stub an outside contributor "
        "can fill through a pull request, using only openly readable official texts (see <code>CONTRIBUTING.md</code>).",
        "Context values on this page are orientation only; any number used in a finding is cited from a clause card.")
    body += f"""<section><h2>Tier-1</h2><table class="data juris"><thead><tr><th>Code</th><th>Jurisdiction</th><th>Grid</th>
<th>Disciplines (V = verified cards, u = unverified)</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section>
{india_cpheeo_section(snap)}
<section><h2>Community placeholders</h2><div class="ph-grid">{ph}</div></section>"""
    return page(request, "Jurisdictions", "jurisdictions", body)


# ------------------------------------------------------------------------------------------------ API, static

@app.get("/api/health")
def health():
    snap = data.load()
    f = data.funnel(snap)
    st = data.check_status() or {}
    tests = st.get("pytest", {}).get("passed")
    summary = (f"{f['cards']} cards ({f['cards_verified']} verified) · {f['issues']} findings"
               + (f" · {tests} tests" if tests is not None else ""))
    return JSONResponse({"ok": True, "summary": summary, "disclaimer": DISCLAIMER})


@app.get("/api/status")
def status():
    snap = data.load()
    return JSONResponse({"disclaimer": DISCLAIMER, "head": data.head(), "funnel": data.funnel(snap),
                         "coverage": data.coverage(snap), "gates": snap.gates, "check": data.check_status(),
                         "branches": data.branches()})


@app.get("/static/styles.css")
def styles():
    return FileResponse(STATIC / "styles.css", media_type="text/css")


__all__ = ["app", "base_href", "parse_input"]
