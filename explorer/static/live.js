/* Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

   Live bench: sliders, to-scale picture, country verdicts and pass lanes. It holds no limit of its own: every bound
   arrives in the page's data-spec attribute, written from the clause cards. `evaluate`, `lanes`, `reason` and
   `derive` repeat explorer/topics.py, and tests/dashboard/test_live_parity.py runs both on the same inputs.
   Pages work without this file: the server draws the verdicts and lanes for the starting design. */
(function () {
  "use strict";
  var M_N = 14.007, M_O = 15.999, NO3 = M_N + 3 * M_O, NO2 = M_N + 2 * M_O;
  var LOG2 = Math.log(2);
  var DERIVED = {
    residential_private_stair: function (p) {
      p.two_r_plus_g = 2 * p.riser + p.going;
      p.pitch = Math.atan2(p.riser, p.going) * 180 / Math.PI;
    },
    access_ramp: function (p) {
      p.run_per_rise = p.going * 1000 / p.rise;
      p.adk_run_ratio = p.run_per_rise / (10 + Math.max(p.going, 2));
    },
    drinking_water_nitrate: function (p) {
      p.nitrate_as_n = p.nitrate * M_N / NO3;
      p.nitrite_as_n = p.nitrite * M_N / NO2;
      p.nitrate_plus_nitrite_as_n = p.nitrate_as_n + p.nitrite_as_n;
      p.ratio_sum_50_3 = p.nitrate / 50 + p.nitrite / 3;
    },
    workplace_noise: function (p) {
      p.lex_8h_3db = p.level + 10 * Math.log10(p.duration / 8);
      p.twa_8h_5db = p.level + 5 * Math.log(p.duration / 8) / LOG2;
    },
    lv_supply_voltage: function (p) {
      p.voltage_at_230v = p.voltage_pu * 230;
      p.voltage_at_100v = p.voltage_pu * 100;
      p.voltage_at_120v = p.voltage_pu * 120;
    }
  };

  function derive(id, values) {
    var p = Object.assign({}, values);
    if (DERIVED[id]) DERIVED[id](p);
    return p;
  }
  function num(x, digits) {
    if (x === 0) return "0";
    if (!isFinite(x)) return "—";
    x = parseFloat(x.toPrecision(digits || 4));
    return Math.abs(x) < 1000 ? x.toFixed(10).replace(/0+$/, "").replace(/\.$/, "") : x.toFixed(0);
  }
  function ok(v, op, lim) {
    if (v === lim || Math.abs(v - lim) <= 1e-9 * Math.max(Math.abs(v), Math.abs(lim))) return true;
    return op === "<=" ? v < lim : v > lim;
  }
  function reason(sp, b, gap, passes) {
    var unit = sp.units[b.p], name = sp.names[b.p];
    if (unit && unit !== "°") unit = " " + unit;
    if (sp.say[b.p]) return name + ": " + sp.say[b.p][passes ? 1 : 0];
    var limit = "the " + num(b.v) + unit + (b.op === "<=" ? " maximum" : " minimum");
    if (passes && gap <= 1e-9 * (Math.abs(b.v) || 1)) return name + ": exactly at " + limit;
    var side = b.op === "<=" ? (passes ? "below" : "over") : (passes ? "above" : "under");
    return name + ": " + num(gap, 3) + unit.replace("dBA", "dB") + " " + side + " " + limit;
  }
  function evaluate(sp, params) {
    var out = {};
    Object.keys(sp.rules).forEach(function (j) {
      var worst = null, best = null, all = true;
      sp.rules[j].bounds.forEach(function (b) {
        var v = params[b.p], gap = Math.abs(v - b.v), rel = gap / (Math.abs(b.v) || 1);
        if (!ok(v, b.op, b.v)) {
          all = false;
          if (!worst || rel > worst[0]) worst = [rel, gap, b];
        } else if (!best || rel < best[0]) best = [rel, gap, b];
      });
      var w = worst || best;
      out[j] = { ok: all, why: reason(sp, w[2], w[1], all), p: w[2].p };
    });
    return out;
  }
  function lanes(sp, sl, values) {
    function passes(j, x) {
      var v = Object.assign({}, values);
      v[sl.p] = x;
      var p = derive(sp.id, v);
      return sp.rules[j].bounds.every(function (b) { return ok(p[b.p], b.op, b.v); });
    }
    function edge(j, good, bad) {
      for (var i = 0; i < 40; i++) {
        var mid = (good + bad) / 2;
        if (passes(j, mid)) good = mid; else bad = mid;
      }
      return parseFloat(good.toPrecision(8));
    }
    var n = Math.round((sl.hi - sl.lo) / sl.step), out = {};
    Object.keys(sp.rules).forEach(function (j) {
      var segs = [], start = null, prev = sl.lo;
      for (var k = 0; k <= n; k++) {
        var x = sl.lo + (sl.hi - sl.lo) * k / n, f = passes(j, x);
        if (f && start === null) start = k === 0 ? x : edge(j, x, prev);
        if (start !== null && (!f || k === n)) {
          segs.push([start, f ? x : edge(j, prev, x)]);
          start = null;
        }
        prev = x;
      }
      out[j] = segs;
    });
    return out;
  }

  /* ---------------------------------------------------------------- pictures (viewBox 0 0 520 300, floor at 262) */
  var FLOOR = 262;
  function r1(x) { return Math.round(x * 10) / 10; }
  function rect(x, y, w, h, c, rx) {
    return '<rect class="' + c + '" x="' + r1(x) + '" y="' + r1(y) + '" width="' + r1(Math.max(w, 0)) + '" height="' +
      r1(Math.max(h, 0)) + '"' + (rx ? ' rx="' + rx + '"' : "") + "/>";
  }
  function line(a, b, c, d, k) {
    return '<line class="' + k + '" x1="' + r1(a) + '" y1="' + r1(b) + '" x2="' + r1(c) + '" y2="' + r1(d) + '"/>';
  }
  function circ(x, y, r, c) { return '<circle class="' + c + '" cx="' + r1(x) + '" cy="' + r1(y) + '" r="' + r1(r) + '"/>'; }
  function path(d, c) { return '<path class="' + c + '" d="' + d + '"/>'; }
  function text(x, y, s, c, a) {
    return '<text class="' + (c || "s-lab") + '" x="' + r1(x) + '" y="' + r1(y) + '" text-anchor="' + (a || "middle") + '">' + s + "</text>";
  }
  function hdim(x1, x2, y, s) {
    return line(x1, y, x2, y, "s-dim") + line(x1, y - 5, x1, y + 5, "s-dim") + line(x2, y - 5, x2, y + 5, "s-dim") +
      text((x1 + x2) / 2, y + 17, s, "s-num");
  }
  function vdim(x, y1, y2, s, left) {
    return line(x, y1, x, y2, "s-dim") + line(x - 5, y1, x + 5, y1, "s-dim") + line(x - 5, y2, x + 5, y2, "s-dim") +
      text(x + (left ? -9 : 9), (y1 + y2) / 2 + 4, s, "s-num", left ? "end" : "start");
  }
  function person(x, y, h) {
    var r = h * 0.07, w = h * 0.21;
    return circ(x, y - h + r, r, "s-person") + rect(x - w / 2, y - h * 0.84, w, h * 0.4, "s-person", r1(w * 0.35)) +
      rect(x - w * 0.42, y - h * 0.5, w * 0.36, h * 0.5, "s-person", r1(w * 0.15)) +
      rect(x + w * 0.06, y - h * 0.5, w * 0.36, h * 0.5, "s-person", r1(w * 0.15));
  }
  function wheelchair(x, y, s) { // side view, s = px per mm; seated height about 1300 mm
    var R = 300 * s, c = 90 * s;
    return circ(x, y - R, R, "s-wheel") + circ(x + 480 * s, y - c, c, "s-wheel") +
      circ(x + 60 * s, y - 1190 * s, 110 * s, "s-person") +
      path("M" + r1(x - 40 * s) + " " + r1(y - 1050 * s) + "L" + r1(x + 160 * s) + " " + r1(y - 1050 * s) + "L" + r1(x + 160 * s) + " " +
        r1(y - 660 * s) + "L" + r1(x + 480 * s) + " " + r1(y - 660 * s) + "L" + r1(x + 560 * s) + " " + r1(y - 120 * s) + "L" +
        r1(x + 440 * s) + " " + r1(y - 120 * s) + "L" + r1(x + 370 * s) + " " + r1(y - 500 * s) + "L" + r1(x - 40 * s) + " " +
        r1(y - 500 * s) + "Z", "s-person");
  }
  var SCENES = {
    stair: function (p) {
      var s = 0.34, n = Math.min(3, Math.round(p.risers_per_flight)), g = p.going * s, r = p.riser * s;
      var x0 = 250 - g * n / 2, d = "M" + r1(x0) + " " + FLOOR, x = x0, y = FLOOR;
      for (var i = 0; i < n; i++) { y -= r; d += "V" + r1(y); x += g; d += "H" + r1(x); }
      d += "V" + FLOOR + "Z";
      var fx = x0 + (n - 2 >= 0 ? (n - 2) * g : 0), fy = FLOOR - r * Math.max(n - 1, 1), shoe = 285 * s;
      var end = fx + g - 2, sx = end - shoe;
      return rect(0, FLOOR, 520, 38, "s-ground") + path(d, "s-solid") +
        path("M" + r1(sx) + " " + r1(fy - 3) + "h" + r1(shoe) + "q2 -13 -16 -16l-34 -10v-24h-34v24q-14 6 -13 26z", "s-person") +
        vdim(x0 - 14, FLOOR - r, FLOOR, num(p.riser) + " mm", true) +
        hdim(x0 + (n - 1) * g, x0 + n * g, y - 30, num(p.going) + " mm") +
        text(508, 288, num(p.risers_per_flight) + " steps in the flight · shoe drawn 285 mm long", "s-lab", "end");
    },
    ramp: function (p) {
      var s = 0.034, L = p.going * 1000 * s, H = p.rise * s, x1 = 438, x0 = x1 - L, a = Math.atan2(H, L), t = 0.5;
      var wx = x0 + L * t, wy = FLOOR - H * t;
      return rect(0, FLOOR, 520, 38, "s-ground") + rect(x1, FLOOR - H, 82, H, "s-solid") +
        rect(x1 + 14, FLOOR - H - 150, 68, 150, "s-wall") + rect(x1 + 30, FLOOR - H - 71, 32, 71, "s-open") +
        path("M" + r1(x0) + " " + FLOOR + "L" + x1 + " " + r1(FLOOR - H) + "V" + FLOOR + "Z", "s-solid") +
        '<g transform="rotate(' + r1(-a * 180 / Math.PI) + " " + r1(wx) + " " + r1(wy) + ')">' + wheelchair(wx - 8, wy, s * 1.15) + "</g>" +
        hdim(x0, x1, FLOOR + 10, num(p.going) + " m") + vdim(x0 - 10 < 70 ? 12 : x0 - 10, FLOOR - H, FLOOR, "", true) +
        text(260, 60, "1 in " + num(p.run_per_rise, 3), "s-big") + text(260, 82, "climbs " + num(p.rise) + " mm", "s-lab");
    },
    door: function (p) {
      var s = 0.2, w = p.clear_width * s, c = 260, wy = 118, cw = 700 * s;
      return rect(0, wy, c - w / 2, 22, "s-wall") + rect(c + w / 2, wy, 520, 22, "s-wall") +
        rect(c + w / 2, wy - w - 4 < 8 ? 8 : wy - w - 4, 7, Math.min(w, wy - 8) + 4, "s-solid") +
        rect(c - cw / 2, 160, 10, 110, "s-wheelf", 4) + rect(c + cw / 2 - 10, 160, 10, 110, "s-wheelf", 4) +
        rect(c - cw / 2 + 16, 172, cw - 32, 84, "s-seat", 10) + rect(c - 46, 196, 92, 36, "s-person", 18) + circ(c, 212, 19, "s-head") +
        hdim(c - w / 2, c + w / 2, 64, num(p.clear_width) + " mm") +
        text(508, 290, "seen from above · wheelchair drawn 700 mm wide", "s-lab", "end");
    },
    guard: function (p) {
      var s = 0.125, h = p.guard_height * s, y = 236, out = rect(0, y, 372, 20, "s-solid"), x;
      for (x = 214; x < 366; x += 13) out += line(x, y, x, y - h, "s-bar");
      return rect(0, 0, 60, y, "s-wall") + out + rect(208, y - h - 5, 162, 7, "s-solid", 3) + person(150, y, 1700 * s) +
        person(282, y, 1100 * s) + vdim(388, y - h - 5, y, num(p.guard_height) + " mm") +
        text(508, 288, "adult 1700 mm, child 1100 mm", "s-lab", "end");
    },
    ceiling: function (p) {
      var s = 0.081, h = p.ceiling_height * s, y = FLOOR - h;
      return rect(0, FLOOR, 520, 38, "s-ground") + rect(70, y - 12, 350, 12, "s-solid") + rect(70, y, 10, h, "s-wall") + rect(410, y, 10, h, "s-wall") +
        rect(222, FLOOR - 40, 162, 26, "s-seat", 6) + rect(222, FLOOR - 70, 8, 70, "s-wall") + rect(376, FLOOR - 16, 7, 16, "s-wall") +
        rect(234, FLOOR - 52, 36, 13, "s-head", 6) + person(140, FLOOR, 1700 * s) + vdim(434, y, FLOOR, num(p.ceiling_height) + " mm") +
        text(245, 288, "person 1700 mm", "s-lab");
    },
    glass: function (p, sp, st) {
      var sl = sp.sliders[0], v = p[sl.p], out = "", n = Math.min(120, Math.round(90 * v / sl.hi)), i, seed = 7;
      function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
      out += path("M60 40L78 262H222L240 40", "s-glass") + path("M65 92L78 262H222L235 92Z", "s-water");
      for (i = 0; i < n; i++) { var yy = 104 + rnd() * 148, half = 82 - (yy - 92) * 0.072; out += circ(150 + (rnd() * 2 - 1) * (half - 8), yy, 3.1, "s-dot"); }
      out += text(150, 26, num(v) + " " + sp.units[sl.p], "s-big");
      var gx = 330, top = 40, bot = 262, y = function (q) { return bot - (bot - top) * Math.min(q, sl.hi) / sl.hi; };
      out += rect(gx - 5, top, 10, bot - top, "s-gauge", 5) + rect(gx - 5, y(v), 10, bot - y(v), "s-dotfill", 5);
      var by = {};
      Object.keys(st.lanes[0]).forEach(function (j) {
        var seg = st.lanes[0][j], q = seg.length ? seg[seg.length - 1][1] : 0;
        if (q < sl.hi) (by[num(q)] = by[num(q)] || []).push(j);
      });
      var keys = Object.keys(by).sort(function (a, b) { return parseFloat(b) - parseFloat(a); }), last = -99;
      keys.forEach(function (k) {
        var ty = y(parseFloat(k)), ly = Math.max(ty, last + 17);
        last = ly;
        out += line(gx - 9, ty, gx + 9, ty, "s-dim") + line(gx + 9, ty, gx + 20, ly, "s-thin") + text(gx + 25, ly + 4, k + "  " + by[k].join(" "), "s-num", "start");
      });
      return out + text(150, 288, sl.label.toLowerCase() + ", dots drawn in proportion", "s-lab") + text(gx, 288, "limits", "s-lab");
    },
    noise: function (p) {
      var out = rect(0, FLOOR, 520, 38, "s-ground") + rect(28, 176, 92, 86, "s-solid", 6) + circ(74, 210, 20, "s-open") + circ(74, 210, 7, "s-solid"), i;
      var n = Math.round((p.level - 70) / 5);
      for (i = 1; i <= n; i++) { var r = 20 + i * 12; out += path("M" + r1(122 + r * 0.5) + " " + r1(210 - r * 0.72) + "A" + r + " " + r + " 0 0 1 " + r1(122 + r * 0.5) + " " + r1(210 + r * 0.6), "s-wave"); }
      out += person(262, FLOOR, 128) + text(74, 164, num(p.level) + " dBA", "s-big");
      var cx = 262, cy = 72, R = 38, a = Math.min(p.duration / 12, 0.9999) * 2 * Math.PI;
      out += circ(cx, cy, R, "s-clock") + path("M" + cx + " " + cy + "V" + (cy - R) + "A" + R + " " + R + " 0 " + (a > Math.PI ? 1 : 0) + " 1 " + r1(cx + R * Math.sin(a)) + " " + r1(cy - R * Math.cos(a)) + "Z", "s-dotfill") + text(cx + 46, cy + 5, num(p.duration) + " h", "s-num", "start");
      function bar(x, v, t1, t2) {
        var h = Math.max(0, Math.min((v - 70) * 3.6, 170));
        return rect(x, FLOOR - h, 46, h, "s-dotfill", 3) + text(x + 23, FLOOR - h - 8, num(v, 3), "s-num") + text(x + 23, 278, t1, "s-lab") + text(x + 23, 292, t2, "s-lab");
      }
      return out + bar(366, p.twa_8h_5db, "8 h average", "US rule") + bar(450, p.lex_8h_3db, "8 h average", "others");
    },
    truck: function (p) {
      var y = 214, out = rect(0, y + 22, 520, 64, "s-ground"), x;
      var h = 84 * Math.min(Math.max(p.gross_weight - 14, 0) / 46, 1);
      out += rect(150, 88, 340, 96, "s-open", 4) + rect(154, 180 - h, 332, h, "s-load", 2) + rect(150, 184, 340, 8, "s-solid") +
        path("M36 206V142q0 -10 9 -12l18 -34q3 -6 10 -6h44q8 0 8 8v108z", "s-solid") + path("M58 138l14 -30h24v30z", "s-open") + rect(36, 196, 126, 10, "s-solid", 3);
      [62, 142, 400, 435, 470].forEach(function (q, i) { out += circ(q, y + 4, 17, i === 1 ? "s-hot" : "s-wheelf") + circ(q, y + 4, 6, "s-open"); });
      x = 6 + p.drive_axle * 1.6;
      out += path("M142 " + (y + 24) + "l" + r1(x) + " " + r1(x) + "h" + r1(-2 * x) + "z", "s-dotfill");
      return out + text(320, 74, num(p.gross_weight) + " t in total", "s-big") + text(172, y + 48, num(p.drive_axle) + " t on the drive axle", "s-num", "start") +
        text(508, 292, "load drawn in proportion to its weight", "s-lab", "end");
    },
    socket: function (p) {
      function wave(amp, f) {
        var d = "", i;
        for (i = 0; i <= 300; i++) d += (i ? "L" : "M") + r1(60 + i * 1.4) + " " + r1(150 - amp * Math.sin(2 * Math.PI * f * i / 3000));
        return d;
      }
      return line(60, 150, 480, 150, "s-thin") + line(60, 60, 480, 60, "s-thin") + line(60, 240, 480, 240, "s-thin") +
        path(wave(90, p.system_frequency), "s-ghost") + path(wave(90 * (1 + (p.voltage_pu - 1) * 2.5), p.system_frequency), "s-signal") +
        text(54, 64, "nominal", "s-lab", "end") + text(270, 30, num(p.voltage_pu, 4) + " × nominal, " + num(p.system_frequency) + " Hz", "s-big") +
        text(270, 288, "one tenth of a second · dotted: nominal voltage · difference drawn 2.5 times larger", "s-lab");
    }
  };
  function scene(sp, params, laneSets) {
    return '<svg viewBox="0 0 520 300" role="img" aria-label="' + sp.names[sp.sliders[0].p] + ' drawn to the values set">' +
      SCENES[sp.scene](params, sp, { lanes: laneSets }) + "</svg>";
  }
  function laneLabel(x, unit) { return unit === "h" && x < 1 ? (x * 60).toFixed(0) + " min" : num(x); }
  function laneSvg(sp, sl, segs, value) {
    var js = Object.keys(sp.rules), H = 19, pct = function (x) { return r1((x - sl.lo) / (sl.hi - sl.lo) * 1000) / 10; };
    var vx = pct(Math.min(Math.max(value, sl.lo), sl.hi)), unit = sp.units[sl.p], out = "";
    var labels = '<line class="l-now" x1="' + vx + '%" x2="' + vx + '%" y1="0" y2="' + js.length * H + '"/>';
    js.forEach(function (j, i) {
      var y = i * H, unv = sp.rules[j].verified ? "" : " unv", on = segs[j].some(function (s) { return value >= s[0] - 1e-6 && value <= s[1] + 1e-6; });
      out += '<text class="l-code" x="-8" y="' + (y + 13) + '" text-anchor="end">' + j + (unv ? "?" : "") + "</text>" +
        '<rect class="l-track" x="0" y="' + (y + 3) + '" width="100%" height="12" rx="3"/>';
      segs[j].forEach(function (s) {
        var a = pct(s[0]), b = pct(s[1]), w = Math.max(b - a, 1.2);
        out += '<rect class="l-pass' + unv + (on ? " on" : "") + '" x="' + Math.min(a, 98.8) + '%" y="' + (y + 3) + '" width="' + r1(w * 10) / 10 + '%" height="12" rx="3"/>';
        if (s[0] > sl.lo && a > 12) labels += '<text class="l-lim" x="' + a + '%" dx="-4" y="' + (y + 13) + '" text-anchor="end">' + laneLabel(s[0], unit) + "</text>";
        if (s[1] < sl.hi && b < 88) labels += '<text class="l-lim" x="' + Math.max(b, a + 1.2) + '%" dx="4" y="' + (y + 13) + '">' + laneLabel(s[1], unit) + "</text>";
      });
      if (!segs[j].length) labels += '<text class="l-none" x="6" y="' + (y + 13) + '">ruled out by another setting</text>';
    });
    return out + labels;
  }
  function summary(sp, verdicts) {
    var js = Object.keys(verdicts).filter(function (j) { return sp.rules[j].verified; });
    var n = js.filter(function (j) { return verdicts[j].ok; }).length;
    return "Allowed in " + n + " of " + js.length;
  }

  var api = { derive: derive, evaluate: evaluate, lanes: lanes, num: num, summary: summary, scene: scene, laneSvg: laneSvg };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  /* ------------------------------------------------------------------------------------------------ page wiring */
  document.documentElement.classList.add("js");
  function values0(sp) { return Object.assign({}, sp.values); }
  function bench(el) {
    var sp = JSON.parse(el.getAttribute("data-spec")), vals = values0(sp), moved = false;
    var q = function (s) { return el.querySelector(s); };
    function draw() {
      var p = derive(sp.id, vals), v = evaluate(sp, p), L = sp.sliders.map(function (s) { return lanes(sp, s, vals); });
      q(".scene").innerHTML = scene(sp, p, L);
      q(".count").textContent = summary(sp, v);
      Object.keys(v).forEach(function (j) {
        var c = q('.chip[data-j="' + j + '"]');
        c.classList.toggle("pass", v[j].ok);
        c.classList.toggle("fail", !v[j].ok);
        c.querySelector(".mark").textContent = v[j].ok ? "✓" : "✗";
        c.querySelector(".verdict").textContent = v[j].ok ? "allowed" : "not allowed";
        c.querySelector(".why").textContent = v[j].why;
      });
      sp.sliders.forEach(function (s, i) {
        var box = q('.knob[data-p="' + s.p + '"]'), unit = sp.units[s.p];
        box.querySelector("output").textContent = num(vals[s.p]) + (unit ? " " + unit : "");
        box.querySelector(".lanes").innerHTML = laneSvg(sp, s, L[i], vals[s.p]);
        var field = document.querySelector('.inputs input[name="p_' + s.p + '"]');
        if (field && moved && el.hasAttribute("data-main")) field.value = num(vals[s.p], 6) + (unit ? " " + unit : "");
      });
      if (!el.hasAttribute("data-main")) return;
      document.querySelectorAll("[data-issue]").forEach(function (a) {
        var i = (sp.issues || []).filter(function (x) { return x.id === a.getAttribute("data-issue"); })[0];
        var on = !!i && i.w.every(function (j) { return !v[j] || v[j].ok; }) && i.f.every(function (j) { return !v[j] || !v[j].ok; });
        a.classList.toggle("now", on);
      });
      document.querySelectorAll(".stale-note").forEach(function (n) { n.hidden = !moved; });
    }
    el.addEventListener("input", function (e) {
      var k = e.target.closest(".knob");
      if (!k) return;
      vals[k.getAttribute("data-p")] = parseFloat(e.target.value);
      moved = true;
      draw();
    });
    el.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-set]");
      if (!b) return;
      Object.assign(vals, values0(sp), JSON.parse(b.getAttribute("data-set")));
      moved = true;
      sp.sliders.forEach(function (s) { q('.knob[data-p="' + s.p + '"] input').value = vals[s.p]; });
      draw();
    });
    sp.sliders.forEach(function (s) { q('.knob[data-p="' + s.p + '"] input').value = vals[s.p]; });
    draw();
  }
  document.querySelectorAll(".bench[data-spec]").forEach(bench);
  document.querySelectorAll(".thumb[data-spec]").forEach(function (el) {
    var sp = JSON.parse(el.getAttribute("data-spec"));
    el.innerHTML = scene(sp, derive(sp.id, sp.values), sp.sliders.slice(0, 1).map(function (s) { return lanes(sp, s, sp.values); }));
  });
})();
