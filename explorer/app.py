"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Owner-only dashboard (Gate G2). Served on 127.0.0.1:8785 and reached through FrontDoor at ``:8770/exec-standards/``.

Views: Explore (``/``: live example, picture gallery of topics, limits table), a topic page per archetype
(``/compare``), findings L0–L3 (``/issues`` → ``/issues/<id>`` → ``/cards/<id>`` → ``/sources/<id>``), country
profiles (``/jurisdictions``, ``/countries/<code>``), the idea board (``/ideas``) and Progress & ops (``/ops``).

Server-rendered HTML, GET only, strict CSP. One self-hosted script (``static/live.js``) moves the sliders and
pictures; every page reads correctly without it. Links are relative to a ``<base>`` computed from the request
path, so the same pages work at the root and under the FrontDoor prefix. The dashboard reads the repository; it
never writes to it and never assigns a bucket.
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
from es_core import ACTIVE_DISCIPLINES, DISCLAIMER
from es_core._units import DIMENSIONS, Q_, check_dim
from es_core.cards import is_verified
from es_core.comparator import UNCLASSIFIED
from es_core.schema import BUCKETS, CARD_ID_RE, ISSUE_ID_RE, SOURCE_ID_RE, TIER1_CODES
from explorer import charts, data, views
from explorer import topics as T

STATIC = Path(__file__).resolve().parent / "static"
REPO_URL = "https://github.com/sanh2o/executable-standards"
BEGAN = Path(__file__).resolve().parents[1] / "docs" / "how_this_began.yaml"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; "
       "form-action 'self'; base-uri 'self'; frame-ancestors 'none'")
SEC_HEADERS = {"content-security-policy": CSP, "x-content-type-options": "nosniff", "referrer-policy": "no-referrer",
               "cache-control": "no-store", "x-frame-options": "DENY"}
NUM_RE = re.compile(r"^\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d{1,3})?)\s*([A-Za-zµ°/ ]{0,20})\s*$")
MAX_INPUT = 40
NAV = [("", "Explore"), ("compare", "Try a design"), ("issues", "Findings"), ("jurisdictions", "Countries"),
       ("ideas", "Ideas"), ("ops", "Progress & ops")]
STATIC_FILES = {"styles.css": "text/css", "live.js": "text/javascript", "fonts/Newsreader.woff2": "font/woff2",
                "fonts/JetBrainsMono.woff2": "font/woff2", "fonts/OFL.txt": "text/plain"}
FEATURED = "truck_weight"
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
                       "tests are in the repository.")
    else:
        footer_note = (f"{h(head['branch'])} @ {h(head['sha'])}{' (uncommitted changes)' if head['dirty'] == 'yes' else ''}"
                       f" · rendered {stamp} · read-only view of the repository")
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{h(title)} · ExecutableStandards</title>
<base href="{base_href(request.url.path)}"><link rel="stylesheet" href="static/styles.css">
<script src="static/live.js" defer></script></head>
<body><header class="mast"><div class="brand"><a class="wordmark" href="./">ExecutableStandards</a>
<span class="mast-tag">Same design, seven rulebooks · {"public edition" if pub else "owner-only"}</span></div><nav class="tabs">{nav}</nav></header>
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
def explore(request: Request):
    snap = data.load()
    f = data.funnel(snap)
    st = data.check_status() or {}
    tests = st.get("pytest", {}).get("passed")
    t = T.TOPICS[FEATURED]
    comp = PILOTS[FEATURED].module.run(cards=snap.cards)
    n_ideas = len(views.load_ideas())
    ops = (f"{f['cards']} clause cards ({f['cards_verified']} read in the official text) · {f['issues']} findings · "
           f"{len(snap.india_pack.clauses)} India CPHEEO clauses" + (f" · {tests} tests passing" if tests is not None else ""))
    body = f"""<section class="intro"><h1>Same design, seven rulebooks</h1>
<p class="thesis">Take one stair, one glass of water or one truck and check it against the official rules of seven places.
Drag a slider and watch who allows it.</p></section>
<section class="featured"><div class="sec-head"><h2>{h(t.question)}</h2><p>{h(t.note)}
<a href="{h(cmp_href(t.id))}">Open this topic</a></p></div>{views.bench(t, comp, snap.issues, main=False)}</section>
<section id="topics"><div class="sec-head"><h2>Pick a question</h2><p>{len(T.TOPICS)} topics. ✓ and ✗ show the example
written under each question.</p></div>{views.gallery(snap, cmp_href)}</section>
<section id="limits"><div class="sec-head"><h2>Every limit side by side</h2><p>Darker means stricter within that row.
Each figure links to the clause it comes from.</p></div>{views.limits_table(snap, cmp_href)}</section>
<section id="everywhere"><div class="sec-head"><h2>Designs that pass everywhere</h2><p>One design per topic that every
official text read here accepts.</p></div>{views.everywhere_table(cmp_href)}</section>
<section id="kinds"><div class="sec-head"><h2>Why rules differ</h2><p>Each of the {f['issues']} findings gets one label.
<a href="issues">Browse the findings</a></p></div>{views.kinds_strip(snap)}</section>
<section class="next"><div class="sec-head"><h2>What could come next</h2><p>{n_ideas} more questions are on the
<a href="ideas">idea board</a>.</p></div></section>"""
    body += india_cpheeo_callout(snap)
    body += (f'<div class="ops-bar"><span class="mono">{h(ops)}</span><a href="ops">Progress, gates &amp; ops</a></div>')
    return page(request, "Explore", "", body)


@app.get("/ideas", response_class=HTMLResponse)
def ideas(request: Request):
    snap = data.load()
    n = len(views.load_ideas())
    body = f"""<section class="intro"><h1>{n} questions to build next</h1>
<p class="thesis">None of these has been checked yet: each is a question, what would be compared, and where the answer
might be. A topic is built only from official texts that anyone can open.</p></section>{views.ideas_board(snap)}"""
    return page(request, "Ideas", "ideas", body)


@app.get("/countries/{code}", response_class=HTMLResponse)
def country(request: Request, code: str):
    if code not in T.COUNTRIES:
        return not_found(request, code)
    snap = data.load()
    ctx = ((snap.registry.get("tier_1_active") or {}).get(code) or {}).get("context") or {}
    tabs = "".join(f'<a href="countries/{j}"{" class=active" if j == code else ""}>{h(T.COUNTRIES[j])}</a>' for j in T.ORDER)
    found = [i for i in snap.issues.values() if code in _jurs(i)]
    cards = "".join(views.finding_card(i) for i in found)
    binds = str(ctx.get("how_rules_bind", ""))
    body = f"""<nav class="arch-tabs" aria-label="Countries">{tabs}</nav>
<section class="intro"><h1>{h(T.COUNTRIES[code])}</h1><p class="thesis">{h(binds)}</p></section>
<section><div class="sec-head"><h2>Where its limits sit</h2><p>Filled dot: {h(T.COUNTRIES[code])}. Open dots: the others.
Lower is stricter for a maximum; higher is stricter for a minimum.</p></div>{views.country_strips(snap, code, cmp_href)}</section>
<section><h2>{len(found)} findings</h2><div class="findings">{cards or '<p class="muted">none yet</p>'}</div></section>"""
    return page(request, T.COUNTRIES[code], "jurisdictions", body)


def _jurs(i: Mapping[str, Any]) -> list[str]:
    j = i.get("jurisdictions")
    return [*(j.get("works_in") or []), *(j.get("fails_in") or [])] if isinstance(j, Mapping) else list(j or [])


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
    for disc in ACTIVE_DISCIPLINES:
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

    topic = T.TOPICS[pilot.id]
    tabs = "".join(
        f'<span class="tab-group"><i>{h(g)}</i>' + "".join(
            f'<a href="{h(cmp_href(t.id))}"{" class=active" if t.id == pilot.id else ""}>{h(t.short)}</a>'
            for t in T.TOPICS.values() if t.group == g) + "</span>" for g in T.GROUPS)
    presets = "".join(
        f'<a class="preset{" active" if scen and s.key == scen.key else ""}" href="{h(cmp_href(pilot.id, s.key))}">'
        f'{h(s.label)}<span class="mono">{h(", ".join(s.issues))}</span></a>' for s in pilot.scenarios)
    fields = "".join(
        f'<label class="field{" err" if n in errors else ""}"><span>{h(T.plain(topic, n))}</span>'
        f'<input name="p_{h(n)}" value="{h(values[n])}" maxlength="{MAX_INPUT}" autocomplete="off">'
        f'<span class="hint">{h(errors.get(n) or arch.dims[n])}</span></label>' for n in arch.dims)
    param_rows = "".join(
        f"<tr><td>{h(T.plain(topic, n))}</td><td class=mono>{charts.fmt(float(q.magnitude))} {h(charts.unit_label(q, n))}"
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
        f'<figure class="chart"><figcaption>{h(T.plain(topic, p))} '
        f'{"(derived)" if p not in arch.dims else ""}</figcaption>{charts.band_chart(comp, p, i)}</figure>'
        for i, p in enumerate(charts.bounded_params(comp)))
    mine = [i for i in snap.issues.values() if i.get("archetype") == pilot.id]
    findings = "".join(views.finding_card(i, live=True) for i in mine)
    inputs = inputs_html or f"""<form method="get" action="compare" class="inputs"><input type="hidden" name="a" value="{h(pilot.id)}">
{fields}<button type="submit">Compare</button> <a href="compare?a={h(pilot.id)}" class="reset">reset</a></form>"""
    body = f"""<nav class="arch-tabs topics" aria-label="Topics">{tabs}</nav>
<section class="intro"><h1>{h(topic.question)}</h1><p class="thesis">{h(topic.note)}</p>
{'<p class="warn-text">Fix the marked fields under “Exact numbers”; the defaults are used for them meanwhile.</p>' if errors else ''}</section>
{views.bench(topic, comp, snap.issues, main=True)}
<section><div class="sec-head"><h2>What was found</h2><p>{"A finding lights up when your design shows it." if mine else ""}</p></div>
<div class="findings">{findings or '<p class="muted">No difference between the texts read.</p>'}</div></section>
<section><details class="exact"{" open" if errors or overrides else ""}><summary>Exact numbers, clauses and margins</summary>
<p class="stale-note" hidden>The tables below still show the starting design. {"" if SITE["public"] else "Press Compare to recalculate them for the sliders."}</p>
<h3>Inputs</h3>{inputs}
<h3>Named examples</h3><div class="presets">{presets}</div>
<div class="cols"><div><h3>Quantities</h3><table class="data"><thead><tr><th>Quantity</th><th>Value</th><th></th></tr></thead>
<tbody>{param_rows}</tbody></table></div>
<div><h3>Verdicts</h3><table class="data"><thead><tr><th>Country</th><th>Verdict</th><th></th><th>Failing bounds (margin) · card</th></tr></thead>
<tbody>{''.join(verdict_rows)}</tbody></table></div></div>
<h3>Permitted ranges</h3><p class="muted">Band = permitted range; line = evaluated value; dashed = clause not read yet.
Click a band for its clause.</p>{chart_html}
<h3>Allowed in one, not in the other</h3><p class="muted">{'Including' if uv else 'Excluding'} rule sets built from unverified cards ·
<a href="{h(uv_href)}">{'exclude' if uv else 'include'} them</a></p>
<table class="data"><thead><tr><th>Works → fails</th><th>Kind</th><th>Finding</th><th>Failing bound(s)</th></tr></thead>
<tbody>{div_rows or '<tr><td colspan=4 class=muted>No divergence: every rule set gives the same verdict.</td></tr>'}</tbody></table>
</details></section>"""
    return page(request, topic.short, "compare", body)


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
    for key, options in (("bucket", list(BUCKETS)), ("discipline", list(ACTIVE_DISCIPLINES)),
                         ("state", sorted({i["state"] for i in snap.issues.values()}))):
        pills = [f'<a class="pill{" active" if not flt[key] else ""}" href="{h(_ledger_link(qp, key, None))}">all</a>']
        for o in options:
            n = sum(1 for i in snap.issues.values() if i.get(key) == o)
            pills.append(f'<a class="pill{" active" if flt[key] == o else ""}" href="{h(_ledger_link(qp, key, o))}">'
                         f'{h(T.KINDS[o][0] if key == "bucket" else o.replace("_", " "))} <span class="mono">{n}</span></a>')
        facets.append(f'<div class="facet"><span class="facet-name">{key}</span>{"".join(pills)}</div>')
    groups = []
    for g in T.GROUPS:
        cards = "".join(views.finding_card(i) for i in rows if T.TOPICS[i["archetype"]].group == g)
        if cards:
            groups.append(f'<h3 class="group">{h(g)}</h3><div class="findings">{cards}</div>')
    n_txt = f"{len(rows)} findings" if len(rows) == len(snap.issues) else f"{len(rows)} of {len(snap.issues)} findings"
    body = f"""<section class="intro"><h1>{n_txt}</h1><p class="thesis">Each finding is one design that some official texts
allow and others do not, or one text that contradicts itself. Open one to see the clauses and the sources behind it.</p></section>
<section>{views.kinds_strip(snap)}</section>"""
    facet_html = "" if SITE["public"] else (
        f'<details class="exact"{" open" if any(flt.values()) else ""}><summary>Filter</summary>'
        f'<section class="facets">{"".join(facets)}</section></details>')
    body += f"""{facet_html}<section>{''.join(groups) or '<p class="muted">No finding matches.</p>'}</section>"""
    return page(request, "Findings", "issues", body)


def _issue_link(i: Mapping[str, Any], snap: data.Snapshot) -> tuple[str, str | None, bool]:
    sc = scenario_for_issue(i["id"])
    uv = any(not is_verified(snap.cards[c]) for c in i.get("cards") or [] if c in snap.cards)
    return (sc[0].id, sc[1].key, uv) if sc else (i["archetype"], None, False)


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
    facts = [("Kind", f"{views.kind_badge(b)} <span class=mono>{h(b)} · {h(i.get('bucket_code', ''))}</span>"),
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
    body = crumbs(("Findings", "issues"), (issue_id, None))
    jj = i.get("jurisdictions")
    head = (f"Allowed in {views.names(jj['works_in'])}; not in {views.names(jj['fails_in'])}" if isinstance(jj, Mapping)
            else f"{views.names(list(jj or []))}: one text, two answers")
    body += hero(f"{views.topic_name(i['archetype'])} · {T.KINDS[b][0]}", head, h(i["neutral_summary"]))
    body += (f'<p class="open-topic"><a class="btn-primary" href="{h(cmp_href(*_issue_link(i, snap)))}">See it drawn, and move '
             'the sliders</a></p>')
    body += f"""<section class="cols"><div><h2>Finding</h2><dl class="facts">{dl}</dl></div>
<div><h2>What can and cannot be checked</h2><h3>Verifiable claims</h3>{ul(i.get('verifiable_claims') or [], 'claims')}
<h3>Outside what this tool can verify</h3>{ul(i.get('non_verifiable_boundaries') or [], 'boundaries')}</div></section>
<section><h2>The clauses behind it</h2><div class="card-grid">{''.join(card_mini(c, issue_id) for c in cited)}</div></section>"""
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
    body = crumbs(("Findings", "issues"), (f"Source {source_id}", None))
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
            f'<div class="scroll"><table class="data"><thead><tr><th>Candidate ID</th><th>Label</th><th>Page</th><th>Test status</th>'
            f'<th>Drafted (UTC)</th></tr></thead><tbody>'
            f'{cand_rows or "<tr><td colspan=5 class=muted>No staged candidates yet.</td></tr>"}</tbody></table></div>'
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
        '<div class="scroll"><table class="data"><thead><tr><th>Clause ID</th><th>Reference</th><th>Kind</th><th>Status</th>'
        f'<th>Summary</th></tr></thead><tbody>{clause_rows}</tbody></table></div>'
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
            tone = "teal" if status in ("pilot", "active") and c and c["verified"] else "muted"
            chips.append(badge(f"{d.replace('_', ' ')}: {status.replace('_', ' ')}{n}", tone))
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
    links = "".join(
        f'<a class="country" href="countries/{j}"><strong>{h(T.COUNTRIES[j])}</strong><span>'
        f'{sum(1 for i in snap.issues.values() if j in _jurs(i))} findings, '
        f'{sum(1 for c in snap.cards.values() if c["jurisdiction"] == j and is_verified(c))} clauses read</span></a>' for j in T.ORDER)
    body = hero(
        "Countries", f"{len(TIER1_CODES)} places covered, {len(snap.placeholders)} waiting for a contributor",
        "Tier-1 jurisdictions are worked on now. Every other country is a placeholder: a stub an outside contributor "
        "can fill through a pull request, using only openly readable official texts (see <code>CONTRIBUTING.md</code>).",
        "Context values on this page are orientation only; any number used in a finding is cited from a clause card.")
    body += f"""<section><h2>Open a country</h2><div class="countries">{links}</div></section>
<section><h2>Coverage by discipline</h2><div class="scroll"><table class="data juris"><thead><tr><th>Code</th><th>Jurisdiction</th><th>Grid</th>
<th>Disciplines (V = verified cards, u = unverified)</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></section>
{india_cpheeo_section(snap)}
<section><h2>Community placeholders</h2><div class="ph-grid">{ph}</div></section>"""
    return page(request, "Countries", "jurisdictions", body)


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


@app.get("/static/{name:path}")
def static_file(name: str):
    if name not in STATIC_FILES:  # fixed list, so no path from the request reaches the file system
        return JSONResponse({"error": "not found"}, status_code=404)
    return FileResponse(STATIC / name, media_type=STATIC_FILES[name])


__all__ = ["app", "base_href", "parse_input"]
