"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Owner-only dashboard (G2): every view renders, carries the disclaimer, loads only the self-hosted script,
sets a strict CSP,
works under the FrontDoor prefix, and reaches the primary-text source within three clicks of the ledger.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from disciplines.registry import PILOTS
from es_core import DISCLAIMER
from es_core._units import Q_
from es_core.cards import load_cards, load_issues
from explorer import charts, data, views
from explorer import topics as T
from explorer.app import app, base_href, parse_input
from explorer.server import is_loopback

client = TestClient(app)
SCRIPT = '<script src="static/live.js" defer></script>'
ISSUES = sorted(i["id"] for i in load_issues())
CARDS = load_cards()
HREF = re.compile(r'href="([^"#]+)')


def get(path: str, status: int = 200):
    r = client.get(path)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r


PAGES = ["/", "/ops", "/compare", "/issues", "/jurisdictions", "/ideas"] + [f"/countries/{j}" for j in T.ORDER] + [f"/compare?a={a}" for a in PILOTS] + \
        [f"/compare?a={a}&s={s.key}" for a, p in PILOTS.items() for s in p.scenarios] + \
        [f"/issues/{i}" for i in ISSUES]


@pytest.mark.parametrize("path", PAGES)
def test_page_renders_with_disclaimer_one_script_and_csp(path):
    r = get(path)
    assert DISCLAIMER in r.text
    assert r.text.count(SCRIPT) == 1 and "<script" not in r.text.replace(SCRIPT, "").lower()
    assert not re.search(r"\son[a-z]+=", r.text)  # no inline event handler
    assert " style=" not in r.text and "<style" not in r.text  # CSP has no 'unsafe-inline'
    csp = r.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src 'self';" in csp and "unsafe" not in csp
    assert r.headers["x-content-type-options"] == "nosniff"


def test_every_card_and_cited_source_page_renders():
    sources = {c["source"]["source_id"] for c in CARDS.values()}
    for cid in CARDS:
        assert DISCLAIMER in get(f"/cards/{cid}").text
    for sid in sources:
        assert DISCLAIMER in get(f"/sources/{sid}").text


def test_unknown_ids_are_404():
    get("/issues/ES-ISSUE-9999", 404)
    get("/cards/XX-NOPE-1", 404)
    get("/sources/XX-NOPE", 404)
    get("/issues/..%2f..%2fetc", 404)


def test_get_only():
    assert client.post("/compare").status_code == 405
    assert client.post("/issues").status_code == 405


def test_base_href_for_prefix_and_depth():
    assert base_href("/") == "./"
    assert base_href("/compare") == "./"
    assert base_href("/issues/ES-ISSUE-0001") == "../"
    assert base_href("/cards/UK-ADK-2013-T1.1") == "../"


def test_links_are_relative():
    """No absolute-path link: behind FrontDoor the app lives under /exec-standards/."""
    for path in ["/", "/ops", "/compare", "/issues", "/jurisdictions", "/ideas", "/countries/IN", f"/issues/{ISSUES[0]}"]:
        for href in HREF.findall(get(path).text):
            assert not href.startswith("/"), (path, href)


def test_executive_summary_and_ops_and_india_pack():
    home = get("/").text
    assert "Same design, seven rulebooks" in home
    for t in T.TOPICS.values():
        assert t.question in home and t.short in home
    assert "Every limit side by side" in home and "Designs that pass everywhere" in home
    assert "CPHEEO 2024 Water Supply" in home
    assert 'href="ops"' in home

    ops = get("/ops").text
    assert "Progress &amp; ops" in ops
    assert "How this began" in ops
    assert "Coverage of Tier-1 jurisdictions" in ops

    jur = get("/jurisdictions").text
    assert "India deep-dive: CPHEEO 2024 Water Supply pack" in jur
    assert "CPHEEO-WS-2024-A-2.8.2.5.i" in jur
    assert "EXC-ISSUE-0001" in jur and "EXC-ISSUE-0002" in jur


def _resolve(current: str, href: str) -> str:
    base = "/" + "/".join(current.strip("/").split("/")[:-1]) if current.count("/") > 1 else "/"
    return (base.rstrip("/") + "/" + href.lstrip("./")) if base != "/" else "/" + href.lstrip("./")


def test_three_clicks_from_ledger_to_source():
    """L0 ledger -> L1 issue -> L2 card -> L3 source, following links on the rendered pages."""
    for iid in ISSUES:
        ledger = get("/issues").text
        assert f'href="issues/{iid}"' in ledger
        issue = get(f"/issues/{iid}").text
        card_links = re.findall(r'href="(cards/[^"?]+)\?from=' + re.escape(iid), issue)
        assert card_links, iid
        card = get("/" + card_links[0]).text
        src = re.findall(r'href="(sources/[^"]+)"', card)
        assert src, card_links[0]
        assert "SHA-256" in get("/" + src[0]).text


def test_issue_page_links_scenario_and_scenario_reproduces_it():
    """The comparator scenario linked from an issue shows that issue's pair as a divergence."""
    for iid in ISSUES:
        text = get(f"/issues/{iid}").text
        m = re.search(r'href="(compare\?[^"]+)"', text)
        if not m:
            continue
        cmp = get("/" + m.group(1).replace("&amp;", "&")).text
        assert f'href="issues/{iid}"' in cmp, iid


def test_comparator_form_inputs_and_errors():
    r = get("/compare?a=residential_private_stair&p_riser=7.75+in&p_going=10+in")
    assert "196.8 mm" in r.text  # 7.75 in converted to the archetype unit
    r = get("/compare?a=residential_private_stair&p_riser=178")
    assert "needs a unit" in r.text
    r = get("/compare?a=residential_private_stair&p_riser=10**10**10+mm")
    assert "write a number and a unit" in r.text
    r = get("/compare?a=residential_private_stair&p_riser=178+Hz")
    assert "fix the marked fields" in r.text.lower()
    r = get("/compare?a=lv_supply_voltage&p_voltage_pu=1.08")
    assert 'href="issues/ES-ISSUE-0023"' in r.text


def test_unverified_divergences_hidden_by_default():
    default = get("/compare?a=lv_supply_voltage").text
    incl = get("/compare?a=lv_supply_voltage&uv=1").text
    assert "CA →" not in default and "→ CA" not in default
    assert "→ CA" in incl or "CA →" in incl


def test_parse_input():
    assert parse_input("10 in", "length").to("mm").magnitude == pytest.approx(254.0)
    assert parse_input("1.08", "dimensionless").magnitude == 1.08
    with pytest.raises(ValueError):
        parse_input("1" * 50, "length")
    with pytest.raises(ValueError):
        parse_input("2**8 mm", "length")


def test_band_chart_marks_value_and_rows():
    comp = PILOTS["residential_private_stair"].module.run(cards=CARDS)
    svg = charts.band_chart(comp, "going")
    assert svg.startswith("<svg") and "value 254 mm" in svg
    assert svg.count('class="row') >= 5
    assert "class=\"row fail" in svg  # CA min run 255 mm


def test_health_and_status_api():
    h = get("/api/health").json()
    assert h["ok"] is True and DISCLAIMER == h["disclaimer"]
    s = get("/api/status").json()
    assert s["funnel"]["issues"] == len(ISSUES)
    import yaml
    from es_core.cards import ROOT
    assert s["gates"] == yaml.safe_load((ROOT / "config" / "gate_approvals.yaml").read_text())


def test_server_refuses_non_loopback():
    assert is_loopback("127.0.0.1") and is_loopback("::1") and is_loopback("localhost")
    assert not is_loopback("0.0.0.0") and not is_loopback(".".join(["100", "64", "0", "1"]))
    from explorer.server import main
    assert main(["--host", "0.0.0.0"]) == 2


def test_default_stair_pairs_link_the_right_record():
    """At 178/254 mm, JP -> CA is ES-ISSUE-0002 (0003's pattern, AU failing, does not hold there)."""
    text = get("/compare?a=residential_private_stair").text
    row = re.search(r"JP → CA</td>.*?</tr>", text, re.S).group(0)
    assert "ES-ISSUE-0002" in row and "ES-ISSUE-0003" not in row
    text = get("/compare?a=residential_private_stair&s=jp-steep").text
    row = re.search(r"JP → CA</td>.*?</tr>", text, re.S).group(0)
    assert "ES-ISSUE-0003" in row


def test_every_archetype_has_a_topic_and_a_named_reason_for_each_gap():
    assert set(T.TOPICS) == set(PILOTS)
    for t in T.TOPICS.values():
        comp = PILOTS[t.id].module.run(cards=CARDS)
        assert {s.param for s in t.sliders} == set(comp.archetype.dims)
        assert set(t.gaps) == set(T.ORDER) - set(comp.verdicts), t.id
        assert all(n in t.names or n in comp.archetype.dims for n in charts.bounded_params(comp)), t.id


def test_plain_number_verdicts_match_the_comparator():
    snap = data.load()
    for a, p in PILOTS.items():
        for s in p.scenarios:
            comp = p.module.run(s.overrides, cards=snap.cards)
            sp = T.spec(T.TOPICS[a], comp, snap.issues)
            got = T.evaluate(sp, T.derive(T.TOPICS[a], sp["values"]))
            assert {j: v["ok"] for j, v in got.items()} == {j: v.passes for j, v in comp.verdicts.items()}, (a, s.key)


def test_designs_listed_as_passing_everywhere_do():
    for t in T.TOPICS.values():
        if t.everywhere is None:
            continue
        comp = PILOTS[t.id].module.run(t.everywhere, cards=CARDS)
        assert all(v.passes for v in comp.verdicts.values()), t.id
    lv = PILOTS["lv_supply_voltage"].module
    for hz in (50, 60):
        v = lv.run({"voltage_pu": Q_(1.0, ""), "system_frequency": Q_(hz, "Hz")}, cards=CARDS).verdicts
        assert not all(x.passes for x in v.values() if x.verified)


def test_headline_limits_sit_on_the_comparator_boundary():
    """Just inside the figure shown the headline bound holds; just outside it does not."""
    snap = data.load()
    lim = T.headline_limits(snap)
    assert T.num(lim[("drinking_water_nitrate", 0)]["US"].value) == "44.27"
    assert T.num(lim[("access_ramp", 0)]["UK"].value) == "10"
    for (tid, i), row in lim.items():
        t = T.TOPICS[tid]
        hl = t.headlines[i]
        arch = PILOTS[tid].archetype
        for j, x in row.items():
            for factor, inside in ((1 - 1e-5, hl.side == "max"), (1 + 1e-5, hl.side == "min")):
                q = Q_(x.value * factor, arch.parameters[hl.param].units)
                v = PILOTS[tid].module.run({**t.ref, hl.param: q}, cards=snap.cards).verdicts[j]
                bad = [c for c in v.failing if c.bound.card_id == x.card_id
                       and (c.bound.op == "<=") == (hl.side == "max" and tid != "access_ramp")]
                assert (not bad) is inside, (tid, hl.param, j, factor)


def test_ideas_are_well_formed_and_cite_registered_sources():
    snap = data.load()
    ideas = views.load_ideas()
    built = {t.question for t in T.TOPICS.values()}
    assert len({i["question"] for i in ideas}) == len(ideas) >= 40
    for i in ideas:
        assert i["status"] in views.IDEA_STATUS and i["question"] not in built
        srcs = i.get("sources") or []
        assert set(srcs) <= set(snap.sources), i["question"]
        assert i["status"] != "ready" or len(srcs) >= 3, i["question"]


def test_country_pages_and_static_allowlist():
    assert "strictest" in get("/countries/IN").text
    get("/countries/XX", 404)
    get("/static/../app.py", 404)
    get("/static/fonts/..%2f..%2fapp.py", 404)
    assert get("/static/live.js").headers["content-type"].startswith("text/javascript")
