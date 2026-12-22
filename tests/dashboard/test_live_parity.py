"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

The browser bench (explorer/static/live.js) and the Python engine give the same verdicts, reasons and pass lanes.
Both are run on every named scenario and on random slider positions of every topic.
"""

from __future__ import annotations

import json
import random
import shutil
import subprocess

import pytest

from disciplines.registry import PILOTS
from es_core._units import Q_
from es_core.cards import ROOT
from explorer import data, views
from explorer import topics as T

NODE = shutil.which("node")
DRIVER = """
const l = require(process.argv[1]); const jobs = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(jobs.map(({sp, values}) => {
  const p = l.derive(sp.id, values), v = l.evaluate(sp, p), L = sp.sliders.map(s => l.lanes(sp, s, values));
  return {p, v, L, svg: sp.sliders.map((s, i) => l.laneSvg(sp, s, L[i], values[s.p])), n: l.summary(sp, v),
           scene: l.scene(sp, p, L).includes("NaN")};
})));
"""


def _jobs():
    snap, rng = data.load(), random.Random(20261222)
    for tid, t in T.TOPICS.items():
        arch = PILOTS[tid].archetype
        cases = [s.overrides for s in PILOTS[tid].scenarios]
        for _ in range(6):
            cases.append({s.param: Q_(s.lo + s.step * rng.randint(0, round((s.hi - s.lo) / s.step)),
                                      arch.parameters[s.param].units) for s in t.sliders})
        for o in cases:
            comp = PILOTS[tid].module.run(o, cards=snap.cards)
            sp = T.spec(t, comp, snap.issues)
            yield t, sp, comp


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_browser_and_python_agree():
    jobs = list(_jobs())
    res = subprocess.run([NODE, "-e", DRIVER, str(ROOT / "explorer" / "static" / "live.js")], text=True, check=True,
                         capture_output=True, input=json.dumps([{"sp": sp, "values": sp["values"]} for _, sp, _ in jobs]))
    out = json.loads(res.stdout)
    assert len(out) == len(jobs) > 80
    for (t, sp, comp), js in zip(jobs, out):
        where = (t.id, sp["values"])
        params = T.derive(t, sp["values"])
        assert js["p"] == pytest.approx(params, rel=1e-9, abs=1e-12), where
        py = T.evaluate(sp, params)
        assert js["v"] == py, where
        assert {j: v["ok"] for j, v in js["v"].items()} == {j: v.passes for j, v in comp.verdicts.items()}, where
        assert js["n"] == views.count_text(sp, py) and js["scene"] is False, where
        for s, lane, svg in zip(t.sliders, js["L"], js["svg"]):
            segs = T.lanes(t, sp, s, sp["values"])
            for j in segs:
                flat = [x for seg in segs[j] for x in seg]
                assert [x for seg in lane[j] for x in seg] == pytest.approx(flat, rel=1e-6, abs=1e-6), (where, s.param, j)
            shape = views.lane_svg(sp, s, segs, sp["values"][s.param])
            assert svg.count("<rect") == shape.count("<rect") and svg.count("<text") == shape.count("<text"), where
