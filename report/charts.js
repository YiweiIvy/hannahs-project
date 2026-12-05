/* Small chart helpers: inline SVG and HTML, themed by CSS variables, with hover, keyboard focus and a table view. */
const NS = "http://www.w3.org/2000/svg";
const $ = (s, r = document) => r.querySelector(s);
function h(tag, attrs = {}, parent, text) {
  const e = document.createElement(tag);
  for (const k in attrs) { if (k === "class") e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
function s(tag, attrs = {}, parent, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
const tip = (() => {
  let el;
  function ensure() { if (!el) { el = h("div", { class: "tip", role: "status" }, document.body); } return el; }
  return {
    show(rows, title, x, y) {
      const t = ensure(); t.textContent = "";
      if (title) h("div", { class: "tip-title" }, t, title);
      rows.forEach(r => {
        const row = h("div", { class: "tip-row" }, t);
        if (r.color) { const k = h("span", { class: "tip-key" }, row); k.style.background = r.color; if (r.dash) k.classList.add("dash"); }
        h("b", {}, row, r.value); h("span", {}, row, r.name);
      });
      t.style.display = "block";
      const w = t.offsetWidth, hh = t.offsetHeight;
      let left = x + 14, top = y - hh - 10;
      if (left + w > window.innerWidth - 8) left = x - w - 14;
      if (left < 8) left = 8;
      if (top < 8) top = y + 16;
      t.style.left = left + "px"; t.style.top = top + "px";
    },
    hide() { if (el) el.style.display = "none"; }
  };
})();

function niceTicks(lo, hi, n = 5) {
  const span = hi - lo || 1, step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(m => span / m <= n + 0.5) || 10 * mag;
  const a = Math.floor(lo / step) * step, b = Math.ceil(hi / step) * step, out = [];
  for (let v = a; v <= b + step * 1e-6; v += step) out.push(Math.round(v / step) * step);
  return out;
}

function tableView(parent, head, rows, caption) {
  const d = h("details", { class: "tv" }, parent);
  h("summary", {}, d, "Show the numbers");
  const wrap = h("div", { class: "tv-wrap" }, d);
  const t = h("table", {}, wrap);
  if (caption) h("caption", {}, t, caption);
  const tr = h("tr", {}, h("thead", {}, t));
  head.forEach(c => h("th", { scope: "col" }, tr, c));
  const tb = h("tbody", {}, t);
  rows.forEach(r => { const row = h("tr", {}, tb); r.forEach((c, i) => h(i ? "td" : "th", i ? {} : { scope: "row" }, row, c)); });
}

function legend(parent, items) {
  const l = h("div", { class: "legend" }, parent);
  items.forEach(it => {
    const i = h("span", { class: "legend-item" }, l);
    const k = h("span", { class: "key " + (it.kind || "line") + (it.dash ? " dash" : "") }, i);
    k.style.setProperty("--k", it.color);
    h("span", {}, i, it.name);
  });
}

/* Line chart over ordered x positions. cfg: {el, xs, xTitle, yTitle, yFmt, series:[{name,color,dash,values,label,muted}], yMin, yMax, peaks, vline:{i,label}, caption} */
function lineChart(cfg) {
  const root = $(cfg.el); root.textContent = "";
  root.classList.add("chart");
  legend(root, cfg.series.map(x => ({ name: x.name, color: x.color, dash: x.dash })));
  const W = cfg.width || 720, H = cfg.height || 340, m = { l: 52, r: cfg.rightPad || 138, t: 34, b: 48 };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": cfg.aria || "", tabindex: "0", class: "plot" }, root);
  const all = cfg.series.flatMap(x => x.values).filter(v => v !== null && isFinite(v));
  let lo = cfg.yMin !== undefined ? cfg.yMin : Math.min(0, ...all), hi = cfg.yMax !== undefined ? cfg.yMax : Math.max(...all);
  const ticks = niceTicks(lo, hi, 5); lo = Math.min(lo, ticks[0]); hi = Math.max(hi, ticks[ticks.length - 1]);
  const n = cfg.xs.length, pw = W - m.l - m.r, ph = H - m.t - m.b;
  const X = i => m.l + (n === 1 ? pw / 2 : (i / (n - 1)) * pw), Y = v => m.t + ph - ((v - lo) / (hi - lo)) * ph;
  ticks.forEach(t => {
    s("line", { x1: m.l, x2: m.l + pw, y1: Y(t), y2: Y(t), class: t === 0 ? "axis" : "grid" }, svg);
    s("text", { x: m.l - 8, y: Y(t) + 4, class: "tick", "text-anchor": "end" }, svg, cfg.yFmt(t));
  });
  cfg.xs.forEach((x, i) => s("text", { x: X(i), y: m.t + ph + 18, class: "tick", "text-anchor": "middle" }, svg, String(x)));
  if (cfg.xTitle) s("text", { x: m.l + pw / 2, y: H - 6, class: "axis-title", "text-anchor": "middle" }, svg, cfg.xTitle);
  if (cfg.yTitle) s("text", { x: 8, y: 13, class: "axis-title", "text-anchor": "start" }, svg, cfg.yTitle);
  if (cfg.vline) {
    s("line", { x1: X(cfg.vline.i), x2: X(cfg.vline.i), y1: m.t, y2: m.t + ph, class: "ref" }, svg);
    s("text", { x: X(cfg.vline.i) + 5, y: m.t + 10, class: "note" }, svg, cfg.vline.label);
  }
  const ends = [];
  cfg.series.forEach(se => {
    const pts = se.values.map((v, i) => (v === null || !isFinite(v)) ? null : [X(i), Y(v)]);
    let d = "", pen = false;
    pts.forEach(p => { if (!p) { pen = false; return; } d += (pen ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); pen = true; });
    const path = s("path", { d, class: "line" + (se.dash ? " dash" : "") + (se.muted ? " muted" : "") }, svg);
    path.style.stroke = se.color;
    if (cfg.peaks) {
      let bi = 0; se.values.forEach((v, i) => { if (v !== null && v > se.values[bi]) bi = i; });
      const c = s("circle", { cx: X(bi), cy: Y(se.values[bi]), r: 5, class: "dot ring" }, svg); c.style.fill = se.color;
    }
    const last = pts.map((p, i) => p ? i : -1).filter(i => i >= 0).pop();
    const c = s("circle", { cx: pts[last][0], cy: pts[last][1], r: 4, class: "dot ring" }, svg); c.style.fill = se.color;
    ends.push({ y: pts[last][1], x: pts[last][0], y0: pts[last][1], text: se.label || se.name, color: se.color });
  });
  ends.sort((a, b) => a.y - b.y);
  for (let k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 15) ends[k].y = ends[k - 1].y + 15;
  for (let k = ends.length - 1; k >= 0; k--) { const cap = m.t + ph + 4 - (ends.length - 1 - k) * 15; if (ends[k].y > cap) ends[k].y = cap; }
  ends.forEach(e => {
    if (Math.abs(e.y - e.y0) > 3) s("line", { x1: e.x + 6, x2: e.x + 12, y1: e.y0, y2: e.y - 3, class: "leader" }, svg);
    const lines = String(e.text).split("\n");
    lines.forEach((ln, j) => s("text", { x: e.x + 14, y: e.y + 4 + j * 13, class: "endlabel" }, svg, ln));
  });
  const hair = s("line", { y1: m.t, y2: m.t + ph, class: "hair", visibility: "hidden" }, svg);
  const dots = cfg.series.map(se => { const c = s("circle", { r: 5, class: "dot ring", visibility: "hidden" }, svg); c.style.fill = se.color; return c; });
  let cur = -1;
  function show(i, cx, cy) {
    cur = i; hair.setAttribute("x1", X(i)); hair.setAttribute("x2", X(i)); hair.setAttribute("visibility", "visible");
    cfg.series.forEach((se, k) => {
      const v = se.values[i];
      if (v === null || !isFinite(v)) { dots[k].setAttribute("visibility", "hidden"); return; }
      dots[k].setAttribute("cx", X(i)); dots[k].setAttribute("cy", Y(v)); dots[k].setAttribute("visibility", "visible");
    });
    const rows = cfg.series.filter(se => se.values[i] !== null && isFinite(se.values[i]))
      .map(se => ({ color: se.color, dash: se.dash, value: (cfg.tipFmt || cfg.yFmt)(se.values[i]), name: se.name }))
    tip.show(rows, (cfg.xTip || (x => x))(cfg.xs[i]), cx, cy);
  }
  function hide() { cur = -1; hair.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); tip.hide(); }
  svg.addEventListener("pointermove", ev => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * (W / r.width);
    const i = Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / pw) * (n - 1))));
    show(i, ev.clientX, ev.clientY);
  });
  svg.addEventListener("pointerleave", hide);
  svg.addEventListener("keydown", ev => {
    if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
    ev.preventDefault();
    const i = Math.max(0, Math.min(n - 1, (cur < 0 ? 0 : cur + (ev.key === "ArrowRight" ? 1 : -1))));
    const r = svg.getBoundingClientRect(); show(i, r.left + X(i) * (r.width / W), r.top + 40);
  });
  svg.addEventListener("blur", hide);
  tableView(root, [cfg.xHead || cfg.xTitle || ""].concat(cfg.series.map(x => x.name)),
    cfg.xs.map((x, i) => [String(x)].concat(cfg.series.map(se => (se.values[i] === null || !isFinite(se.values[i])) ? "" : (cfg.tipFmt || cfg.yFmt)(se.values[i])))));
}

/* Rows of segmented bars. cfg: {el, parts:[{key,name,color,ink}], rows:[{label, sub, values:{key:v}, total, note}], fmt, scale:'share'|'abs', max} */
function segBars(cfg) {
  const root = $(cfg.el); root.textContent = ""; root.classList.add("chart");
  legend(root, cfg.parts.map(p => ({ name: p.name, color: p.color, kind: "box" })));
  const box = h("div", { class: "seg-rows" }, root);
  const max = cfg.max || Math.max(...cfg.rows.map(r => cfg.parts.reduce((a, p) => a + Math.max(0, r.values[p.key] || 0), 0)));
  cfg.rows.forEach(r => {
    const row = h("div", { class: "seg-row" }, box);
    const lab = h("div", { class: "seg-label" }, row); h("b", {}, lab, r.label); if (r.sub) h("span", {}, lab, r.sub);
    const total = r.total || cfg.parts.reduce((a, p) => a + Math.max(0, r.values[p.key] || 0), 0);
    const track = h("div", { class: "seg-track" }, row);
    const bar = h("div", { class: "seg-bar", role: "img" }, track);
    bar.style.width = (cfg.scale === "share" ? 100 : (100 * total / max)) + "%";
    const names = [];
    cfg.parts.forEach(p => {
      const v = Math.max(0, r.values[p.key] || 0); if (v <= 0) return;
      const seg = h("div", { class: "seg", tabindex: "0" }, bar);
      seg.style.flex = v + " 0 0"; seg.style.background = p.color; seg.style.color = p.ink || "#fff";
      const txt = cfg.scale === "share" ? Math.round(100 * v / total) + "%" : cfg.fmt(v);
      h("span", {}, seg, txt);
      names.push(p.name + " " + txt);
      const showTip = ev => { const b = seg.getBoundingClientRect(); tip.show([{ color: p.color, value: cfg.fmt(v) + (cfg.scale === "share" ? "" : "") + "  (" + Math.round(100 * v / total) + "%)", name: p.name }], r.label, ev.clientX || b.left + b.width / 2, ev.clientY || b.top); };
      seg.addEventListener("pointermove", showTip); seg.addEventListener("focus", showTip);
      seg.addEventListener("pointerleave", tip.hide); seg.addEventListener("blur", tip.hide);
    });
    bar.setAttribute("aria-label", r.label + ": " + names.join(", "));
    if (r.note) h("div", { class: "seg-note" }, row, r.note);
  });
  const fit = () => root.querySelectorAll(".seg").forEach(sg => { const sp = sg.firstChild; sp.style.visibility = "visible"; if (sp.offsetWidth + 10 > sg.clientWidth) sp.style.visibility = "hidden"; });
  fit(); new ResizeObserver(fit).observe(box);
  tableView(root, [cfg.rowHead || ""].concat(cfg.parts.map(p => p.name)), cfg.rows.map(r => [r.label + (r.sub ? " " + r.sub : "")].concat(cfg.parts.map(p => cfg.fmt(r.values[p.key] || 0)))));
}

/* Heat grid. cfg: {el, rows:[label], cols:[label], values:[[v]], fmt, lo, hi, rowTitle, colTitle, title} */
function isDark() {
  const t = document.documentElement.getAttribute("data-theme");
  return t ? t === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
}
function token(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
function mixHex(a, b, f) {                                   // f of colour a over colour b
  const p = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));
  const A = p(a), B = p(b), c = A.map((v, i) => Math.round(B[i] + (v - B[i]) * f));
  const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const L = 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  return { bg: "rgb(" + c.join(",") + ")", ink: L > 0.36 ? "#0b0b0b" : "#ffffff" };
}
/* Heat table. cfg: {el, rows, cols, values, color(v) -> {token, f}, fmt, tipFmt, rowTitle, colTitle, metric, corner} */
function heat(cfg) {
  const root = $(cfg.el); root.textContent = ""; root.classList.add("chart", "heat");
  const wrap = h("div", { class: "heat-wrap" }, root);
  const t = h("table", { class: "heat-table" }, wrap);
  const hr = h("tr", {}, h("thead", {}, t));
  h("th", { class: "corner" }, hr, cfg.corner || "");
  cfg.cols.forEach(c => h("th", { scope: "col" }, hr, c));
  const tb = h("tbody", {}, t), wash = token("--wash");
  cfg.rows.forEach((rl, i) => {
    const tr = h("tr", {}, tb); h("th", { scope: "row" }, tr, rl);
    cfg.cols.forEach((cl, j) => {
      const v = cfg.values[i][j], c = cfg.color(v), m = mixHex(token(c.token), wash, c.f);
      const td = h("td", { tabindex: "0" }, tr, cfg.fmt(v));
      td.style.background = m.bg; td.style.color = c.f < 0.02 ? "var(--ink-2)" : m.ink;
      const show = ev => { const b = td.getBoundingClientRect(); tip.show([{ value: cfg.tipFmt ? cfg.tipFmt(v, i, j) : cfg.fmt(v), name: cfg.metric || "" }], cfg.rowTitle + " " + rl + " · " + cfg.colTitle + " " + cl, ev.clientX || b.left + b.width / 2, ev.clientY || b.top); };
      td.addEventListener("pointermove", show); td.addEventListener("focus", show);
      td.addEventListener("pointerleave", tip.hide); td.addEventListener("blur", tip.hide);
    });
  });
}

/* Horizontal bars, one per row, grouped. cfg: {el, groups:[{title, rows:[{label, sub, value, color, hollow}]}], max, fmt, tipName} */
function hbars(cfg) {
  const root = $(cfg.el); root.textContent = ""; root.classList.add("chart");
  const max = cfg.max || Math.max(...cfg.groups.flatMap(g => g.rows.map(r => r.value)));
  const head = [cfg.rowHead || ""].concat(cfg.groups.map(g => g.title)), body = {};
  const grid = h("div", { class: "hb-groups" + (cfg.groups.length > 1 ? " multi" : "") }, root);
  cfg.groups.forEach((g, gi) => {
    const col = h("div", { class: "hb-group" }, grid);
    if (g.title) h("div", { class: "hb-title" }, col, g.title);
    g.rows.forEach(r => {
      const row = h("div", { class: "hb-row", tabindex: "0" }, col);
      const lab = h("div", { class: "hb-label" }, row); h("b", {}, lab, r.label); if (r.sub) h("span", {}, lab, r.sub);
      const track = h("div", { class: "hb-track" }, row);
      const bar = h("div", { class: "hb-bar" + (r.hollow ? " hollow" : "") }, track);
      bar.style.width = "calc((100% - 64px) * " + Math.max(0, r.value / max).toFixed(4) + ")"; bar.style.setProperty("--k", r.color);
      h("span", { class: "hb-val" }, track, cfg.fmt(r.value));
      (body[r.label] = body[r.label] || [])[gi] = cfg.fmt(r.value);
      const show = ev => { const b = row.getBoundingClientRect(); tip.show([{ color: r.color, value: cfg.fmt(r.value), name: cfg.tipName || "" }], r.label + (g.title ? " · " + g.title : ""), ev.clientX || b.left + 200, ev.clientY || b.top); };
      row.addEventListener("pointermove", show); row.addEventListener("focus", show);
      row.addEventListener("pointerleave", tip.hide); row.addEventListener("blur", tip.hide);
    });
  });
  tableView(root, head, Object.keys(body).map(k => [k].concat(cfg.groups.map((g, gi) => body[k][gi] || ""))));
}
