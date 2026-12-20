"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Owner-only dashboard (G2): every view renders, carries the disclaimer, has no script, sets a strict CSP,
works under the FrontDoor prefix, and reaches the primary-text source within three clicks of the ledger.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from disciplines.registry import PILOTS
from es_core import DISCLAIMER
from es_core.cards import load_cards, load_issues
from explorer import charts
from explorer.app import app, base_href, parse_input
from explorer.server import is_loopback

client = TestClient(app)
ISSUES = sorted(i["id"] for i in load_issues())
CARDS = load_cards()
HREF = re.compile(r'href="([^"#]+)')


def get(path: str, status: int = 200):
    r = client.get(path)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r


PAGES = ["/", "/ops", "/compare", "/issues", "/jurisdictions"] + [f"/compare?a={a}" for a in PILOTS] + \
        [f"/compare?a={a}&s={s.key}" for a, p in PILOTS.items() for s in p.scenarios] + \
        [f"/issues/{i}" for i in ISSUES]


@pytest.mark.parametrize("path", PAGES)
def test_page_renders_with_disclaimer_no_script_and_csp(path):
    r = get(path)
    assert DISCLAIMER in r.text
    assert "<script" not in r.text.lower()
    assert " style=" not in r.text and "<style" not in r.text  # CSP has no 'unsafe-inline'
    csp = r.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src" not in csp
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
    for path in ["/", "/ops", "/compare", "/issues", "/jurisdictions", f"/issues/{ISSUES[0]}"]:
        for href in HREF.findall(get(path).text):
            assert not href.startswith("/"), (path, href)


def test_executive_summary_and_ops_and_india_pack():
    home = get("/").text
    assert "Official engineering standards from 7 jurisdictions" in home
    assert "PASSES in" in home and "FAILS in" in home
    assert "Test this scenario in Comparator" in home
    assert "Read primary clause" in home
    assert "At-a-glance standards × jurisdictions matrix" in home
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
