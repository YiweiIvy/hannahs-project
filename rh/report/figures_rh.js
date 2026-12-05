/* Figures of the second-graph report. The same figures as the first report, drawn once per graph.
   DATA = { or, rh, eq, graph }: the slimmed report_data.json of the OR graph, of the atlas network with
   line counts as audit time, and of the atlas network with equal audit times. Budgets are matched by
   position in each graph's budget grid, never by value. */
const css = n => "var(" + n + ")";
const COL = { naive: css("--c-naive"), knapsack: css("--c-knap"), stack: css("--c-stack"), none: css("--c-none"),
              or: css("--mute-2"), rh: css("--seq-3"), def: css("--seq-3"), thm: css("--mute-1") };
const pct0 = v => Math.round(v) + "%", pct1 = v => v.toFixed(1) + "%";
const sgn1 = v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(1) + "%";
const sgn0 = v => Math.round(v) === 0 ? "0%" : (v > 0 ? "+" : "−") + Math.abs(Math.round(v)) + "%";
const G = {
  or: { d: DATA.or, name: "Prove2Me OR graph", short: "OR graph", item: "theorem", unit: "lines", bud: C => C + " lines", lab: C => C + " lines" },
  rh: { d: DATA.rh, name: "Riemann atlas network", short: "Atlas", item: "declaration", unit: "lines", bud: C => C + " lines", lab: C => C + " lines" },
  eq: { d: DATA.eq, name: "Riemann atlas network, equal audit times", short: "Atlas, equal times", item: "declaration", unit: "declarations",
        bud: C => C + (C === 1 ? " declaration" : " declarations"), lab: C => "time for " + C }
};
const OV = (g, d, tier, K, i, st) => G[g].d.overall[[d, tier, K, G[g].d.C[i], st].join("|")];
const PLAN = (g, d, tier, i, st) => G[g].d.plan.cells[[d, tier, G[g].d.C[i], st || "all"].join("|")];
const full = (g, i) => Math.round(OV(g, 1, "all", 3, i, "all").full_share);
const pair = (id, fn, gs) => (gs || ["or", "rh"]).forEach(g => { if ($("#" + id + "-" + g)) fn(g, "#" + id + "-" + g); });
const span = arr => { const lo = Math.min(...arr), hi = Math.max(...arr); return [lo, hi]; };

/* ---------- the two graphs */
if ($("#fig-kinds")) segBars({
  el: "#fig-kinds", scale: "share", fmt: pct0, rowHead: "Share of",
  parts: [{ key: "def", name: "Definitions and structures", color: COL.def }, { key: "thm", name: "Theorems", color: COL.thm, ink: css("--ink") }],
  rows: [["Declarations", "what the network is made of", "decl"], ["References received", "who gets used", "refs"], ["PageRank", "the value the recommender sees", "pr"]]
    .map(([label, sub, k]) => ({ label, sub, values: { def: DATA.graph.by_kind[1][k], thm: DATA.graph.by_kind[0][k] } }))
});
if ($("#fig-flat")) hbars({
  el: "#fig-flat", fmt: v => v.toFixed(1) + "×", tipName: "top PageRank ÷ median PageRank in the queue", rowHead: "Queue size",
  groups: [["or", COL.or], ["rh", COL.rh]].map(([g, color]) => ({
    title: G[g].name, rows: [["2-5", "2 to 5"], ["6-12", "6 to 12"], ["13-60", "13 to 60"]].map(([t, label]) =>
      ({ label, sub: DATA.graph.tiers[g][t] + " queues", value: DATA.graph.flat[g][t], color }))
  }))
});
(function topTable() {
  const tb = $("#top-table tbody"); if (!tb) return;
  DATA.graph.top.slice(0, 8).forEach((t, i) => {
    const tr = h("tr", {}, tb);
    h("th", { scope: "row" }, tr, String(i + 1));
    h("td", { class: "l mono" }, tr, t.id.replace(/\./g, ".​"));
    h("td", { class: "l" }, tr, t.kind);
    h("td", {}, tr, String(t.lines)); h("td", {}, tr, String(t.indeg)); h("td", {}, tr, t.U.toFixed(1));
  });
})();

/* ---------- step 1: the list competes with itself */
const KS = [0, 1, 2, 3, 4, 5, 6, 7, 8];
const LISTS = (g, d, i) => G[g].d.lists.cells["n>=6|" + d + "|" + G[g].d.C[i] + "|all"];
function top1(g, el) {
  lineChart({
    el, xs: KS, xTitle: G[g].item + "s recommended, from the top of the PageRank order", xHead: "List length",
    yTitle: "sessions in which the top " + G[g].item + " is audited", yFmt: pct0, yMin: 0, yMax: 100, width: 540, rightPad: 84, height: 300,
    xTip: k => k === 0 ? "No recommendation" : "List of " + k,
    aria: G[g].name + ": share of sessions in which the most valuable " + G[g].item + " is audited, by list length",
    series: [[0, "--seq-1"], [2, "--seq-2"], [5, "--seq-4"]].map(([i, c]) =>
      ({ name: "budget " + G[g].bud(G[g].d.C[i]), label: G[g].lab(G[g].d.C[i]), color: css(c), values: KS.map(k => 100 * LISTS(g, 2, i).top1[k]) }))
  });
}
function listLen(g, el, yr) {
  lineChart({
    el, xs: KS, xTitle: G[g].item + "s recommended, from the top of the PageRank order", xHead: "List length",
    yTitle: "gain in audited PageRank", yFmt: sgn0, tipFmt: sgn1, peaks: true, width: 540, rightPad: 64, height: 300,
    yMin: yr ? yr[0] : undefined, yMax: yr ? yr[1] : undefined,
    xTip: k => k === 0 ? "No recommendation" : "List of " + k,
    aria: G[g].name + ": gain in audited value by list length for four recommendation strengths",
    series: [[0.5, "--seq-1"], [1, "--seq-2"], [2, "--seq-3"], [4, "--seq-4"]].map(([d, c]) =>
      ({ name: "bonus δ = " + d, label: "δ = " + d, color: css(c), values: KS.map(k => LISTS(g, d, 0).gain_pct[k]) }))
  });
}
pair("fig-top1", top1, ["or", "rh", "eq"]);
pair("fig-len", listLen, ["or", "rh", "eq"]);

/* ---------- list length by queue size (top-of-PageRank lists, one statement fits, δ = 1) */
const SZ = [["--seq-1", "2 to 5"], ["--seq-2", "6 to 12"], ["--seq-3", "13 to 24"], ["--seq-4", "25 to 60"]];
function bySize(g, el) {
  const rows = DATA.graph.by_size[g];
  lineChart({
    el, xs: KS, xTitle: G[g].item + "s recommended, from the top of the PageRank order", xHead: "List length",
    yTitle: "gain in audited PageRank", yFmt: sgn0, tipFmt: sgn1, peaks: true, width: 540, rightPad: 70, height: 320,
    xTip: k => k === 0 ? "No recommendation" : "List of " + k,
    aria: G[g].name + ": gain in audited value by list length, for four classes of queue size",
    series: rows.map((r, j) => ({ name: "queues with " + SZ[j][1] + " candidates", label: SZ[j][1], color: css(SZ[j][0]), values: r.gain }))
  });
}
pair("fig-size", bySize, ["or", "rh", "eq"]);
function sizeLines(el, key, cfg) {
  if (!$(el)) return;
  lineChart(Object.assign({
    el, xs: SZ.map(z => z[1]), xTitle: "candidates in the queue", xHead: "Queue size", width: 540, rightPad: 104, height: 300,
    xTip: x => "Queues with " + x + " candidates",
    series: [["or", "Prove2Me OR graph", "OR graph", css("--ink-3"), false], ["rh", "Atlas, audit time = lines", "Atlas, lines", COL.rh, false],
             ["eq", "Atlas, equal audit times", "Atlas, equal", COL.rh, true]]
      .map(([g, name, label, color, dash]) => ({ name, label, color, dash, values: DATA.graph.by_size[g].map(r => r[key]) }))
  }, cfg));
}
sizeLines("#fig-take", "take1", { yTitle: "sessions in which a lone recommendation is audited", yFmt: pct0, yMin: 0,
  aria: "Share of sessions in which a single recommendation is audited, by queue size, on the OR graph and on the atlas network" });
sizeLines("#fig-best", "peak", { yTitle: "list length with the highest gain", yFmt: v => String(Math.round(v)), yMin: 0,
  aria: "Best list length by queue size, on the OR graph and on the atlas network" });
(function sizeTable() {
  const tb = $("#size-table tbody"); if (!tb) return;
  [["or", "Prove2Me OR graph"], ["rh", "Atlas, time = lines"], ["eq", "Atlas, equal times"]].forEach(([g, name]) => {
    DATA.graph.by_size[g].forEach((r, j) => {
      const tr = h("tr", { class: j === 0 ? "first" : "" }, tb);
      h("th", { scope: "row", class: "l" }, tr, j === 0 ? name : "");
      h("td", {}, tr, SZ[j][1]); h("td", {}, tr, r.queues.toLocaleString("en-US"));
      h("td", {}, tr, Math.round(r.take1) + "%");
      h("td", {}, tr, sgn1(r.g1)); h("td", {}, tr, sgn1(r.g3));
      const b = h("td", {}, tr); h("b", {}, b, String(r.peak)); b.append(" (" + sgn1(r.gbest) + ")");
    });
  });
})();

/* ---------- step 2: the knapsack trusts the nudge too much */
function cross(g, el) {
  const d = G[g].d, ds = d.map.deltas, M = (dl, p) => d.map.cells[dl + "|" + d.C[0]][p].share;
  const all = ds.flatMap(dl => ["naive", "knapsack", "prior"].map(p => M(dl, p)));
  lineChart({
    el, xs: ds.map(x => x >= 50 ? "order" : String(x)), xTitle: "strength of a recommendation, δ", xHead: "Bonus δ",
    yTitle: "share of the best achievable gain", yFmt: pct0, yMin: Math.min(60, 10 * Math.floor(Math.min(...all) / 10)), yMax: 100, width: 540, rightPad: 96, height: 300,
    xTip: x => x === "order" ? "Recommendation is an order" : "Bonus δ = " + x,
    aria: G[g].name + ": share of the full-information gain captured by the naive, knapsack and same-information Stackelberg lists, by recommendation strength",
    series: [
      { name: "Naive (3 highest PageRank)", label: "Naive", color: COL.naive, values: ds.map(x => M(x, "naive")) },
      { name: "Knapsack (best set that fits)", label: "Knapsack", color: COL.knapsack, values: ds.map(x => M(x, "knapsack")) },
      { name: "Stackelberg with the same information", label: "Stackelberg,\nsame info", color: COL.stack, dash: true, values: ds.map(x => M(x, "prior")) }]
  });
}
pair("fig-cross", cross, ["or", "rh", "eq"]);
function promise(g, el) {
  const c = OV(g, 1, "all", 3, 2, "full");
  const row = (key, label, sub) => {
    const p = c[key], cancelled = Math.max(0, p.displaced - p.new_unrec), tot = p.promised;
    return { label, sub, total: 100, values: { net: 100 * Math.max(0, p.net) / tot, cancelled: 100 * cancelled / tot, anyway: 100 * p.anyway / tot, ignored: 100 * p.ignored_u / tot },
      note: "promises " + p.promised.toFixed(2) + " PageRank per session, delivers " + (p.net >= 0 ? "+" : "−") + Math.abs(p.net).toFixed(2) + " (" + Math.round(100 * p.net / p.promised) + "% of the promise)" };
  };
  segBars({
    el, scale: "share", fmt: v => Math.round(v) + "%", rowHead: "List",
    parts: [
      { key: "net", name: "real gain", color: css("--gain"), ink: "#fff" },
      { key: "cancelled", name: "cancelled by audits the expert dropped", color: css("--loss"), ink: "#fff" },
      { key: "anyway", name: "would have been audited anyway", color: css("--mute-2"), ink: css("--ink") },
      { key: "ignored", name: "recommended, not audited", color: css("--mute-1"), ink: css("--ink") }],
    rows: [row("naive", "Naive", "3 highest PageRank"), row("knapsack", "Knapsack", "best set that fits"), row("oracle", "Stackelberg", "best response to the expert")]
  });
}
pair("fig-promise", promise);

/* ---------- step 3: cannibalization */
function single(g, el) {
  const d = G[g].d, rows = [0, 2, 3, 5, 7, 8].map(i => {
    const x = d.single["1|" + d.C[i] + "|all"];
    return { label: G[g].bud(d.C[i]), sub: "calendar full in " + full(g, i) + "% of sessions",
      values: { add: x.add, up: x.swap_up, flat: x.swap_flat, down: x.swap_down, anyway: x.anyway, ignored: x.ignored } };
  });
  segBars({
    el, scale: "share", fmt: v => Math.round(v).toLocaleString("en-US"), rowHead: "Time budget",
    parts: [
      { key: "add", name: "adds an audit in free time", color: css("--gain"), ink: "#fff" },
      { key: "up", name: "swap that raises value", color: css("--gain-2"), ink: css("--ink") },
      { key: "flat", name: "swap, value unchanged", color: css("--mute-2"), ink: css("--ink") },
      { key: "down", name: "swap that lowers value", color: css("--loss"), ink: "#fff" },
      { key: "anyway", name: "already planned", color: css("--mute-1"), ink: css("--ink") },
      { key: "ignored", name: "not taken up", color: css("--wash"), ink: css("--ink-2") }], rows
  });
}
pair("fig-single", single);
function recs(g, el) {
  const c = OV(g, 1, "all", 3, 2, "full");
  const row = (key, label, sub) => {
    const p = c[key];
    return { label, sub, values: { neu: p.n_rec_new, any: p.n_rec_anyway, ign: p.n_rec_ignored },
      note: p.nrec.toFixed(2) + " recommendations per session; " + p.n_disp.toFixed(2) + " planned audits dropped, worth " + p.displaced.toFixed(2) +
        " PageRank, for " + p.new.toFixed(2) + " gained" + (key === "oracle" ? "; " + Math.round(100 * p.protect / p.nrec) + "% of its recommendations protect a planned audit" : "") };
  };
  segBars({
    el, scale: "abs", max: 3, fmt: v => v.toFixed(2), rowHead: "List",
    parts: [
      { key: "neu", name: "brings in a new audit", color: css("--gain"), ink: "#fff" },
      { key: "any", name: "on an audit already planned", color: css("--mute-2"), ink: css("--ink") },
      { key: "ign", name: "not taken up", color: css("--mute-1"), ink: css("--ink") }],
    rows: [row("naive", "Naive", "3 highest PageRank"), row("knapsack", "Knapsack", "best set that fits"),
      row("prior", "Stackelberg, same information", "best list on average"), row("oracle", "Stackelberg", "best response to the expert")]
  });
}
pair("fig-recs", recs);
function drawMaps() {
  ["or", "rh"].forEach(g => {
    const d = G[g].d, ds = d.map.deltas, V = (dl, C, p) => d.map.cells[dl + "|" + C][p].gain_pct;
    const pts = v => Math.abs(v) < 0.05 ? "0" : (v >= 0 ? "+" : "−") + (Math.abs(v) >= 9.95 ? Math.abs(v).toFixed(0) : Math.abs(v).toFixed(1));
    const tint = v => Math.abs(v) < 0.25 ? 0 : 0.1 + 0.9 * Math.min(1, Math.abs(v) / 20);     // one scale for every panel of both graphs
    const panels = [
      ["a", "Knapsack minus naive", "what respecting the budget adds", (dl, C) => V(dl, C, "knapsack") - V(dl, C, "naive"), v => ({ token: v >= 0 ? "--c-knap" : "--c-naive", f: tint(v) })],
      ["b", "Stackelberg, same information, minus the better of the two", "what modeling the response adds", (dl, C) => V(dl, C, "prior") - Math.max(V(dl, C, "knapsack"), V(dl, C, "naive")), v => ({ token: "--c-stack", f: v > 0 ? tint(v) : 0 })],
      ["c", "Stackelberg minus Stackelberg, same information", "what knowing this expert adds", (dl, C) => V(dl, C, "oracle") - V(dl, C, "prior"), v => ({ token: "--gain", f: tint(v) })]];
    panels.forEach(([id, name, sub, fn, color]) => {
      const el = "#fig-map-" + id + "-" + g; if (!$(el)) return;
      heat({
        el, rows: ds.map(x => x >= 50 ? "order" : "δ " + x), cols: d.C.map(String), corner: "lines",
        values: ds.map(x => d.C.map(C => fn(x, C))), color, fmt: pts,
        tipFmt: v => pts(v) + " points of gain", rowTitle: "bonus", colTitle: "budget", metric: name
      });
      const t = h("div", { class: "heat-title" }); h("b", {}, t, name); h("span", {}, t, sub);
      $(el).prepend(t);
    });
  });
}
drawMaps();
new MutationObserver(drawMaps).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawMaps);

/* ---------- model versus information */
function ladder(g, el, max) {
  const grp = (i, title) => {
    const c = OV(g, 1, "all", 3, i, "all"), pl = PLAN(g, 1, "all", i);
    return { title: title + ": " + G[g].bud(G[g].d.C[i]) + ", calendar full in " + full(g, i) + "%", rows: [
      { label: "Naive", sub: "nothing about the expert", value: c.naive.gain_pct, color: COL.naive },
      { label: "Knapsack", sub: "the time budget", value: c.knapsack.gain_pct, color: COL.knapsack },
      { label: "Stackelberg, same information", sub: "plus the average response", value: c.prior.gain_pct, color: COL.stack, hollow: true },
      { label: "Stackelberg, sees the plan", sub: "plus this expert's plan", value: pl.menu.gain_pct, color: COL.stack, hollow: true },
      { label: "Stackelberg", sub: "plus this expert's priorities", value: c.oracle.gain_pct, color: COL.stack }] };
  };
  hbars({ el, fmt: sgn1, tipName: "gain in audited PageRank", rowHead: "List", max, groups: [grp(2, "Tight"), grp(7, "Slack")] });
}
pair("fig-ladder", ladder);

/* ---------- overall effect */
function overall(g, el, yr) {
  const d = G[g].d, v = p => d.C.map((C, i) => OV(g, 1, "all", 3, i, "all")[p].gain_pct);
  lineChart({
    el, xs: d.C, xTitle: "expert's time budget, in " + G[g].unit, xHead: "Budget (" + G[g].unit + ")",
    yTitle: "gain in audited PageRank", yFmt: sgn0, tipFmt: sgn1, width: 540, rightPad: 96, height: 330,
    yMin: yr ? yr[0] : undefined, yMax: yr ? yr[1] : undefined,
    xTip: C => "Budget " + G[g].bud(C) + " · calendar full in " + full(g, d.C.indexOf(C)) + "% of sessions",
    aria: G[g].name + ": gain in audited PageRank by time budget for the naive, knapsack and Stackelberg lists",
    series: [
      { name: "Stackelberg (knows this expert's priorities)", label: "Stackelberg", color: COL.stack, values: v("oracle") },
      { name: "Stackelberg with the knapsack's information", label: "Stackelberg,\nsame info", color: COL.stack, dash: true, values: v("prior") },
      { name: "Knapsack", label: "Knapsack", color: COL.knapsack, values: v("knapsack") },
      { name: "Naive", label: "Naive", color: COL.naive, values: v("naive") }]
  });
}
pair("fig-overall", overall, ["or", "rh", "eq"]);
function tierTable(g, id) {
  const tb = $(id + " tbody"); if (!tb) return;
  [["2-5", "2 to 5"], ["6-12", "6 to 12"], ["13-60", "13 to 60"], ["all", "All queues"]].forEach(([t, name]) => {
    [0, 2, 5].forEach((i, j) => {
      const c = OV(g, 1, t, 3, i, "all"), pl = PLAN(g, 1, t, i), tr = h("tr", { class: t === "all" ? "em" : "" }, tb);
      h("th", { scope: "row" }, tr, j === 0 ? name + " (" + c.queues.toLocaleString("en-US") + ")" : "");
      h("td", {}, tr, String(G[g].d.C[i])); h("td", {}, tr, Math.round(c.full_share) + "%");
      ["naive", "knapsack", "prior"].forEach(p => h("td", {}, tr, sgn1(c[p].gain_pct)));
      h("td", {}, tr, sgn1(pl.menu.gain_pct)); h("td", {}, tr, sgn1(c.oracle.gain_pct));
      h("td", {}, tr, (100 * c.naive.worse).toFixed(1) + " / " + (100 * c.knapsack.worse).toFixed(1) + " / " + (100 * pl.menu.worse).toFixed(1));
    });
  });
}
tierTable("rh", "#tier-table-rh");
function scenTable(g, id) {
  const tb = $(id + " tbody"); if (!tb) return;
  const names = { independent: "Unrelated to PageRank (base case)", favor_hubs: "Favors high PageRank", avoid_hubs: "Avoids high PageRank", goal_first: "Came for the queue's goal" };
  Object.keys(names).forEach(sc => {
    [0, 2, 5].forEach((i, j) => {
      const c = G[g].d.scen[sc + "|" + G[g].d.C[i]]; if (!c) return;
      const tr = h("tr", {}, tb);
      h("th", { scope: "row" }, tr, j === 0 ? names[sc] : ""); h("td", {}, tr, String(G[g].d.C[i]));
      ["naive", "knapsack", "prior", "oracle"].forEach(p => h("td", {}, tr, sgn1(c[p].gain_pct)));
      h("td", {}, tr, Math.round(c.naive.share) + " / " + Math.round(c.knapsack.share) + " / " + Math.round(c.prior.share));
    });
  });
}
scenTable("rh", "#scen-table-rh"); scenTable("eq", "#scen-table-eq");
