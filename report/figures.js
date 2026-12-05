/* Figures of the report, drawn from DATA (report_data.json, inlined at build time). */
const css = n => "var(" + n + ")";
const COL = { naive: css("--c-naive"), knapsack: css("--c-knap"), stack: css("--c-stack"), none: css("--c-none") };
const pct0 = v => Math.round(v) + "%", pct1 = v => v.toFixed(1) + "%", sgn1 = v => (v >= 0 ? "+" : "") + v.toFixed(1) + "%";
const OV = (d, tier, K, C, st) => DATA.overall[[d, tier, K, C, st].join("|")];
const CS = DATA.C;

/* ---------- worked example: calendar strips on one real queue */
(function example() {
  const ex = DATA.example, root = $("#fig-example");
  const letter = {}; ex.items.forEach((it, k) => letter[it.i] = "ABCDEFGHIJ"[k]);
  const lines = {}; ex.items.forEach(it => lines[it.i] = it.lines);
  const rows = [
    ["none", "No recommendation", "the expert's own plan", COL.none],
    ["naive", "Naive", "the 3 highest PageRank", COL.naive],
    ["knapsack", "Knapsack", "most valuable 3 that fit 36 lines", COL.knapsack],
    ["stackelberg", "Stackelberg", "best response to this expert", COL.stack]];
  const scale = h("div", { class: "ex-scale" }, root);
  h("div", {}, scale, ""); const sc = h("div", {}, scale); h("span", {}, sc, "0 lines"); h("span", {}, sc, "time budget: " + ex.C + " lines"); h("div", {}, scale, "");
  const box = h("div", { class: "ex-rows" }, root), base = ex.rows.none.W;
  rows.forEach(([key, name, sub, color]) => {
    const r = ex.rows[key], row = h("div", { class: "ex-row" }, box);
    row.style.setProperty("--m", color);
    const nm = h("div", { class: "ex-name" }, row); const b = h("b", {}, nm); const sw = h("i", {}, b); sw.style.background = color; b.appendChild(document.createTextNode(name));
    h("span", {}, nm, key === "none" ? sub : "recommends " + r.rec.map(i => letter[i]).sort().join(", "));
    const strip = h("div", { class: "ex-strip", role: "img", "aria-label": name + ": audits " + r.audits.map(i => letter[i]).join(", ") }, row);
    r.audits.slice().sort((a, c) => letter[a] < letter[c] ? -1 : 1).forEach(i => {
      const blk = h("div", { class: "ex-b" + (r.rec.includes(i) ? " rec" : "") }, strip, letter[i]);
      blk.style.flex = lines[i] + " 0 0"; h("small", {}, blk, lines[i] + " lines");
    });
    const idle = ex.C - r.time; if (idle > 0) { const e = h("div", { class: "ex-idle" }, strip); e.style.flex = idle + " 0 0"; }
    const val = h("div", { class: "ex-val" }, row); h("b", {}, val, r.W.toFixed(2));
    const d = 100 * (r.W / base - 1);
    h("span", { class: key === "none" ? "" : (d < 0 ? "dn" : "up") }, val, key === "none" ? "audited PageRank" : (d >= 0 ? "+" : "−") + Math.abs(d).toFixed(0) + "% vs no list");
    if (key !== "none") {
      const out = h("div", { class: "ex-out" }, row);
      const miss = r.rec.filter(i => !r.audits.includes(i));
      if (r.dropped.length) { h("span", {}, out, "dropped from the plan:"); r.dropped.forEach(i => h("span", { class: "tag drop" }, out, letter[i])); }
      if (miss.length) { h("span", {}, out, "recommended, not taken up:"); miss.forEach(i => h("span", { class: "tag miss" }, out, letter[i])); }
      if (key === "stackelberg") h("span", {}, out, "· every recommendation acted on");
    }
  });
  const tb = $("#ex-table tbody");
  ex.items.forEach(it => {
    const tr = h("tr", {}, tb);
    h("th", { scope: "row" }, tr, letter[it.i]);
    h("td", { class: "l" }, tr, it.title.replace(/\s+/g, " ").slice(0, 96) + (it.goal ? "  (mission goal)" : ""));
    h("td", {}, tr, it.U.toFixed(2)); h("td", {}, tr, String(it.lines)); h("td", {}, tr, (it.v >= 0 ? "+" : "−") + Math.abs(it.v).toFixed(2));
  });
})();

/* ---------- step 1: the list competes with itself */
(function top1() {
  const L = (d, C) => DATA.lists.cells["n>=6|" + d + "|" + C + "|all"], ks = [0, 1, 2, 3, 4, 5, 6, 7, 8];
  lineChart({
    el: "#fig-top1", xs: ks, xTitle: "number of theorems recommended (top of the PageRank order)", xHead: "List length",
    yTitle: "sessions in which the top theorem is audited", yFmt: pct0, yMin: 0, yMax: 100, rightPad: 150,
    xTip: k => k === 0 ? "No recommendation" : "List of " + k,
    aria: "Share of sessions in which the most valuable theorem is audited, by list length, for three time budgets",
    series: [[12, "--seq-1", "12 lines\n(about 1 statement)"], [24, "--seq-2", "24 lines\n(about 2)"], [60, "--seq-4", "60 lines\n(about 5)"]].map(([C, c, lab]) =>
      ({ name: "budget " + C + " lines", label: lab, color: css(c), values: ks.map(k => 100 * L(2, C).top1[k]) }))
  });
})();
(function listLen() {
  const L = d => DATA.lists.cells["n>=6|" + d + "|12|all"], ks = [0, 1, 2, 3, 4, 5, 6, 7, 8];
  lineChart({
    el: "#fig-len", xs: ks, xTitle: "number of theorems recommended (top of the PageRank order)", xHead: "List length",
    yTitle: "gain in audited PageRank over no recommendation", yFmt: pct0, tipFmt: sgn1, peaks: true, rightPad: 128,
    xTip: k => k === 0 ? "No recommendation" : "List of " + k,
    aria: "Gain in audited value by list length for four recommendation strengths; stronger recommendations peak at shorter lists",
    series: [[0.5, "--seq-1"], [1, "--seq-2"], [2, "--seq-3"], [4, "--seq-4"]].map(([d, c]) =>
      ({ name: "bonus δ = " + d, label: "δ = " + d, color: css(c), values: ks.map(k => L(d).gain_pct[k]) }))
  });
})();

/* ---------- step 2: the knapsack trusts the nudge too much */
(function cross() {
  const ds = DATA.map.deltas, M = (d, p) => DATA.map.cells[d + "|12"][p].share;
  lineChart({
    el: "#fig-cross", xs: ds.map(d => d >= 50 ? "order" : String(d)), xTitle: "strength of a recommendation, δ (in standard deviations of the expert's priorities)", xHead: "Bonus δ",
    yTitle: "share of the best achievable gain", yFmt: pct0, yMin: 60, yMax: 100, rightPad: 150,
    xTip: d => d === "order" ? "Recommendation is an order" : "Bonus δ = " + d,
    aria: "Share of the full-information gain captured by the naive list, the knapsack list and the Stackelberg list, by recommendation strength",
    series: [
      { name: "Naive (3 highest PageRank)", label: "Naive", color: COL.naive, values: ds.map(d => M(d, "naive")) },
      { name: "Knapsack (best set that fits)", label: "Knapsack", color: COL.knapsack, values: ds.map(d => M(d, "knapsack")) },
      { name: "Stackelberg with the same information", label: "Stackelberg,\nsame information", color: COL.stack, dash: true, values: ds.map(d => M(d, "prior")) }]
  });
})();
(function promise() {
  const c = OV(1, "all", 3, 24, "full");
  const row = (key, label, sub) => {
    const p = c[key], cancelled = Math.max(0, p.displaced - p.new_unrec);
    return { label, sub, values: { ignored: p.ignored_u, anyway: p.anyway, cancelled, net: Math.max(0, p.net) },
      note: "promises " + p.promised.toFixed(2) + " PageRank per session, delivers " + (p.net >= 0 ? "+" : "") + p.net.toFixed(2) + " (" + Math.round(100 * p.net / p.promised) + "% of the promise)" };
  };
  segBars({
    el: "#fig-promise", scale: "abs", fmt: v => v.toFixed(2), rowHead: "List",
    parts: [
      { key: "net", name: "real gain", color: css("--gain"), ink: "#fff" },
      { key: "cancelled", name: "cancelled by audits the expert dropped", color: css("--loss"), ink: "#fff" },
      { key: "anyway", name: "would have been audited anyway", color: css("--mute-2"), ink: css("--ink") },
      { key: "ignored", name: "recommended, not audited", color: css("--mute-1"), ink: css("--ink") }],
    rows: [row("naive", "Naive", "3 highest PageRank"), row("knapsack", "Knapsack", "best set that fits"), row("oracle", "Stackelberg", "best response to the expert")]
  });
})();

/* ---------- step 3: cannibalization */
(function single() {
  const rows = [12, 24, 36, 60, 120, 240].map(C => {
    const x = DATA.single["1|" + C + "|all"];
    return { label: C + " lines", sub: "calendar full in " + Math.round(OV(1, "all", 3, C, "all").full_share) + "% of sessions",
      values: { add: x.add, up: x.swap_up, flat: x.swap_flat, down: x.swap_down, anyway: x.anyway, ignored: x.ignored } };
  });
  segBars({
    el: "#fig-single", scale: "share", fmt: v => Math.round(v).toLocaleString("en-US"), rowHead: "Time budget",
    parts: [
      { key: "add", name: "adds an audit in free time", color: css("--gain"), ink: "#fff" },
      { key: "up", name: "swap that raises value", color: css("--gain-2"), ink: css("--ink") },
      { key: "flat", name: "swap, value unchanged", color: css("--mute-2"), ink: css("--ink") },
      { key: "down", name: "swap that lowers value", color: css("--loss"), ink: "#fff" },
      { key: "anyway", name: "already planned", color: css("--mute-1"), ink: css("--ink") },
      { key: "ignored", name: "not taken up", color: css("--wash"), ink: css("--ink-2") }], rows
  });
})();
(function recs() {
  const c = OV(1, "all", 3, 24, "full");
  const row = (key, label, sub) => {
    const p = c[key];
    return { label, sub, values: { neu: p.n_rec_new, any: p.n_rec_anyway, ign: p.n_rec_ignored },
      note: p.nrec.toFixed(2) + " recommendations per session; " + p.n_disp.toFixed(2) + " planned audits dropped, worth " + p.displaced.toFixed(2) +
        " PageRank, for " + p.new.toFixed(2) + " gained" + (key === "oracle" ? "; " + Math.round(100 * p.protect / p.nrec) + "% of its recommendations protect a planned audit" : "") };
  };
  segBars({
    el: "#fig-recs", scale: "abs", max: 3, fmt: v => v.toFixed(2), rowHead: "List",
    parts: [
      { key: "neu", name: "brings in a new audit", color: css("--gain"), ink: "#fff" },
      { key: "any", name: "on an audit already planned", color: css("--mute-2"), ink: css("--ink") },
      { key: "ign", name: "not taken up", color: css("--mute-1"), ink: css("--ink") }],
    rows: [row("naive", "Naive", "3 highest PageRank"), row("knapsack", "Knapsack", "best set that fits"),
      row("prior", "Stackelberg, same information", "best list on average"), row("oracle", "Stackelberg", "best response to the expert")]
  });
})();
function drawMaps() {
  const ds = DATA.map.deltas, G = (d, C, p) => DATA.map.cells[d + "|" + C][p].gain_pct;
  const pts = v => Math.abs(v) < 0.05 ? "0" : (v >= 0 ? "+" : "−") + (Math.abs(v) >= 9.95 ? Math.abs(v).toFixed(0) : Math.abs(v).toFixed(1));
  const tint = v => Math.abs(v) < 0.25 ? 0 : 0.1 + 0.9 * Math.min(1, Math.abs(v) / 20);     // one scale for all three panels
  const panels = [
    ["a", "Knapsack minus naive", "what respecting the budget adds", (d, C) => G(d, C, "knapsack") - G(d, C, "naive"), v => ({ token: v >= 0 ? "--c-knap" : "--c-naive", f: tint(v) })],
    ["b", "Stackelberg, same information, minus the better of the two", "what modeling the response adds", (d, C) => G(d, C, "prior") - Math.max(G(d, C, "knapsack"), G(d, C, "naive")), v => ({ token: "--c-stack", f: v > 0 ? tint(v) : 0 })],
    ["c", "Stackelberg minus Stackelberg, same information", "what knowing this expert adds", (d, C) => G(d, C, "oracle") - G(d, C, "prior"), v => ({ token: "--gain", f: tint(v) })]];
  panels.forEach(([id, name, sub, fn, color]) => {
    heat({
      el: "#fig-map-" + id, rows: ds.map(d => d >= 50 ? "order" : "δ " + d), cols: CS.map(String), corner: "lines",
      values: ds.map(d => CS.map(C => fn(d, C))), color, fmt: pts,
      tipFmt: v => pts(v) + " points of gain", rowTitle: "bonus", colTitle: "budget", metric: name
    });
    const t = h("div", { class: "heat-title" }); h("b", {}, t, name); h("span", {}, t, sub);
    $("#fig-map-" + id).prepend(t);
  });
}
drawMaps();
new MutationObserver(drawMaps).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawMaps);

/* ---------- model versus information */
const PL = (d, tier, C, st) => DATA.plan.cells[[d, tier, C, st || "all"].join("|")];
(function ladder() {
  const grp = (C, title) => {
    const c = OV(1, "all", 3, C, "all"), pl = PL(1, "all", C);
    return { title, rows: [
      { label: "Naive", sub: "nothing about the expert", value: c.naive.gain_pct, color: COL.naive },
      { label: "Knapsack", sub: "the time budget", value: c.knapsack.gain_pct, color: COL.knapsack },
      { label: "Stackelberg, same information", sub: "plus the average response", value: c.prior.gain_pct, color: COL.stack, hollow: true },
      { label: "Stackelberg, sees the plan", sub: "plus this expert's plan", value: pl.menu.gain_pct, color: COL.stack, hollow: true },
      { label: "Stackelberg", sub: "plus this expert's priorities", value: c.oracle.gain_pct, color: COL.stack }] };
  };
  hbars({ el: "#fig-ladder", fmt: sgn1, tipName: "gain in audited PageRank", rowHead: "List",
    groups: [grp(24, "Tight: 24 lines, about 2 statements"), grp(120, "Slack: 120 lines, about 10 statements")] });
})();

/* ---------- overall effect */
(function overall() {
  const g = (p) => CS.map(C => OV(1, "all", 3, C, "all")[p].gain_pct);
  lineChart({
    el: "#fig-overall", xs: CS, xTitle: "expert's time budget, in Lean lines (the median statement is " + DATA.median_lines + " lines)", xHead: "Budget (lines)",
    yTitle: "gain in audited PageRank over no recommendation", yFmt: pct0, tipFmt: sgn1, rightPad: 158, height: 380,
    xTip: C => "Budget " + C + " lines",
    aria: "Gain in audited PageRank by time budget for the naive, knapsack and Stackelberg lists",
    series: [
      { name: "Stackelberg (knows this expert's priorities)", label: "Stackelberg", color: COL.stack, values: g("oracle") },
      { name: "Stackelberg that sees only the expert's plan", label: "Stackelberg,\nsees the plan", color: COL.stack, dash: true, values: CS.map(C => PL(1, "all", C).menu.gain_pct) },
      { name: "Knapsack", label: "Knapsack", color: COL.knapsack, values: g("knapsack") },
      { name: "Naive", label: "Naive", color: COL.naive, values: g("naive") }]
  });
})();
(function tierTable() {
  const tb = $("#tier-table tbody");
  [["2-5", "2 to 5 candidates"], ["6-12", "6 to 12"], ["13-60", "13 to 60"], ["all", "All queues"]].forEach(([t, name]) => {
    [12, 24, 60].forEach((C, j) => {
      const c = OV(1, t, 3, C, "all"), tr = h("tr", { class: t === "all" ? "em" : "" }, tb);
      h("th", { scope: "row" }, tr, j === 0 ? name + " (" + c.queues.toLocaleString("en-US") + ")" : "");
      h("td", {}, tr, String(C)); h("td", {}, tr, Math.round(c.full_share) + "%");
      ["naive", "knapsack", "prior"].forEach(p => h("td", {}, tr, sgn1(c[p].gain_pct)));
      h("td", {}, tr, sgn1(PL(1, t, C).menu.gain_pct)); h("td", {}, tr, sgn1(c.oracle.gain_pct));
      h("td", {}, tr, (100 * c.naive.worse).toFixed(1) + " / " + (100 * c.knapsack.worse).toFixed(1) + " / " + (100 * PL(1, t, C).menu.worse).toFixed(1));
    });
  });
})();
(function scenTable() {
  const tb = $("#scen-table tbody");
  const names = { independent: "Unrelated to PageRank (base case)", favor_hubs: "Favors high-PageRank theorems", avoid_hubs: "Avoids high-PageRank theorems", goal_first: "Came for the mission goal" };
  Object.keys(names).forEach(sc => {
    [12, 24, 60].forEach((C, j) => {
      const c = DATA.scen[sc + "|" + C]; if (!c) return;
      const tr = h("tr", {}, tb);
      h("th", { scope: "row" }, tr, j === 0 ? names[sc] : ""); h("td", {}, tr, String(C));
      ["naive", "knapsack", "prior", "oracle"].forEach(p => h("td", {}, tr, sgn1(c[p].gain_pct)));
      h("td", {}, tr, Math.round(c.naive.share) + " / " + Math.round(c.knapsack.share) + " / " + Math.round(c.prior.share));
    });
  });
})();
