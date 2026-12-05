"""Assemble rh/report/index.html: the first study's figures, drawn for the OR graph and for the atlas network.

Reads three result files made by the same code (aggregate.py):
    ../../report_data.json      Prove2Me OR graph (the first study)
    ../report_data.json         Riemann atlas network, audit time = declaration length in lines
    ../unit/report_data.json    Riemann atlas network, equal audit times
Every number in the prose is a {{placeholder}} filled here, so the text cannot drift from the results.
The judgments are in text.py, next to the facts they rest on; a wrong one fails an assert there.
Usage (from the rh folder): python report/build.py
"""
import json, re, pathlib

here = pathlib.Path(__file__).resolve().parent
rh, root = here.parent, here.parent.parent
shared = root / "report"
DS = {"or": json.load(open(root / "report_data.json")), "rh": json.load(open(rh / "report_data.json")),
      "eq": json.load(open(rh / "unit" / "report_data.json"))}
GI = json.load(open(rh / "data" / "graph_input.json"))
ORI = json.load(open(root / "data" / "graph_input.json"))

pct = lambda x, n=0: ("%." + str(n) + "f%%") % x
sgn = lambda x, n=0: (("%+." + str(n) + "f%%") % x).replace("-", "−") if round(x, n) != 0 else "0%"
pts = lambda x, n=1: (("%+." + str(n) + "f") % x).replace("-", "−")
num = lambda x: format(int(round(x)), ",")
pm = lambda t, n=1: (("%." + str(n) + "f ± %." + str(n) + "f") % (abs(t[0]), t[1]))
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
POLS = ("naive", "knapsack", "prior", "oracle")
TAG = {"naive": "nv", "knapsack": "kp", "prior": "pr", "oracle": "or"}


def ov(g, i, d=1, tier="all", K=3, st="all"):
    """One cell of a graph's results; budgets are addressed by position in that graph's grid."""
    D = DS[g]
    return D["overall"]["%g|%s|%d|%d|%s" % (d, tier, K, D["C"][i], st)]


def lists(g, d, i, sub="n>=6"):
    D = DS[g]
    return D["lists"]["cells"]["%s|%g|%d|all" % (sub, d, D["C"][i])]


def mp(g, d, i):
    D = DS[g]
    return D["map"]["cells"]["%g|%d" % (d, D["C"][i])]


def plan(g, i, d=1, tier="all", st="all"):
    D = DS[g]
    return D["plan"]["cells"]["%g|%s|%d|%s" % (d, tier, D["C"][i], st)]


def diff(g, i, key, **kw):
    """Paired difference between two lists in points of gain, with its standard error (queues as clusters)."""
    c = ov(g, i, **kw)
    return tuple(100 * x / c["W0"] for x in c["se"][key])


def numbers(g):
    """The numbers the first report quotes, computed the same way for one graph (raw values, not text)."""
    D = DS[g]; N = {}
    L = lambda d, i: lists(g, d, i)
    N["q6"] = L(2, 0)["queues"]
    for k in (0, 1, 3, 6):
        N["top1_k%d" % k] = 100 * L(2, 0)["top1"][k]
    for d, nm in ((0.5, "05"), (1, "1"), (2, "2"), (4, "4")):
        gp = L(d, 0)["gain_pct"]
        N["peak_d" + nm] = max(range(9), key=lambda k: gp[k])
        N["keep_d" + nm] = 100 * gp[6] / gp[1]
        N["g1_d" + nm], N["g6_d" + nm], N["gpk_d" + nm] = gp[1], gp[6], max(gp[:9])
    for d, nm in ((0.25, "025"), (0.5, "05"), (1, "1"), (2, "2"), (4, "4"), (50, "ord")):
        c = mp(g, d, 0)
        for p in ("naive", "knapsack", "prior"):
            N["sh_%s_%s" % (TAG[p], nm)] = c[p]["share"]; N["len_%s_%s" % (TAG[p], nm)] = c[p]["nrec"]
        N["mapd_kp_nv_" + nm] = c["knapsack"]["gain_pct"] - c["naive"]["gain_pct"]
    cells = D["map"]["cells"]
    best2 = lambda v: max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"])
    N["cells"] = len(cells)
    N["prior_ge"] = sum(v["prior"]["gain_pct"] >= best2(v) - 0.5 for v in cells.values())
    N["prior_gt"] = sum(v["prior"]["gain_pct"] > best2(v) + 0.5 for v in cells.values())
    N["prior_min"] = min(v["prior"]["gain_pct"] - best2(v) for v in cells.values())
    N["kp_lt_nv"] = sum(v["knapsack"]["gain_pct"] < v["naive"]["gain_pct"] - 0.5 for v in cells.values())
    N["kp_gt_nv"] = sum(v["knapsack"]["gain_pct"] > v["naive"]["gain_pct"] + 0.5 for v in cells.values())
    N["kp_nv_min"] = min(v["knapsack"]["gain_pct"] - v["naive"]["gain_pct"] for v in cells.values())
    N["kp_nv_max"] = max(v["knapsack"]["gain_pct"] - v["naive"]["gain_pct"] for v in cells.values())
    N["or_pr_max_map"] = max(v["oracle"]["gain_pct"] - v["prior"]["gain_pct"] for v in cells.values())
    for i in (0, 2):
        f = ov(g, i, st="full")
        for p in POLS:
            N["deliver_%s_%d" % (TAG[p], i)] = 100 * f[p]["net"] / f[p]["promised"]
            N["nrec_%s_%d" % (TAG[p], i)] = f[p]["nrec"]
            N["eff_%s_%d" % (TAG[p], i)] = 100 * f[p]["n_rec_new"] / f[p]["nrec"]
            N["fgain_%s_%d" % (TAG[p], i)] = f[p]["gain_pct"]
        N["prot_%d" % i] = 100 * f["oracle"]["protect"] / f["oracle"]["nrec"]
        N["full_sessions_%d" % i] = f["sessions"]
    for i in range(len(D["C"])):
        s = D["single"]["1|%d|all" % D["C"][i]]; sw = s["swap_up"] + s["swap_down"] + s["swap_flat"]
        N["swap_share_%d" % i] = 100 * sw / (sw + s["add"])
        N["swap_up_%d" % i], N["swap_down_%d" % i], N["swap_flat_%d" % i] = (100 * s[k] / sw for k in ("swap_up", "swap_down", "swap_flat"))
        N["single_net_%d" % i] = s["sum_net_eff"] / (sw + s["add"]); N["single_U_%d" % i] = s["sum_U_eff"] / (sw + s["add"])
        c = ov(g, i)
        for p in POLS:
            N["g_%s_%d" % (TAG[p], i)] = c[p]["gain_pct"]
        N["full_%d" % i] = c["full_share"]; N["aud_%d" % i] = c["none"]["audits"]
        for key, nm in (("knapsack-naive", "kp_nv"), ("prior-knapsack", "pr_kp"), ("prior-naive", "pr_nv"), ("oracle-prior", "or_pr")):
            N["d_%s_%d" % (nm, i)] = diff(g, i, key)
        pl = plan(g, i)
        gap = c["oracle"]["gain_pct"] - c["prior"]["gain_pct"]
        N["plan_%d" % i] = pl["menu"]["gain_pct"]; N["plan_closes_%d" % i] = 100 * (pl["menu"]["gain_pct"] - c["prior"]["gain_pct"]) / gap
        N["plan_uses_%d" % i] = pl["uses_plan"]; N["plan_worse_%d" % i] = 100 * pl["menu"]["worse"]
        N["pr_best2_%d" % i] = c["prior"]["gain_pct"] - max(c["naive"]["gain_pct"], c["knapsack"]["gain_pct"])
    N["single_n"] = D["single"]["1|%d|all" % D["C"][0]]["n"]
    N["worse_nv_max"] = 100 * max(D["overall"]["%s|%s|3|%d|all" % (d, t, C)]["naive"]["worse"] for d in ("1", "2") for t in ("2-5", "6-12", "13-60") for C in D["C"])
    N["worse_kp_max"] = 100 * max(D["overall"]["%s|%s|3|%d|all" % (d, t, C)]["knapsack"]["worse"] for d in ("1", "2") for t in ("2-5", "6-12", "13-60") for C in D["C"])
    for t, nm in (("2-5", "s"), ("6-12", "m"), ("13-60", "l")):
        c = ov(g, 0, tier=t)
        for p in POLS:
            N["t%s_%s" % (nm, TAG[p])] = c[p]["gain_pct"]
        N["t%s_d_kp_nv" % nm] = diff(g, 0, "knapsack-naive", tier=t); N["t%s_d_pr_kp" % nm] = diff(g, 0, "prior-knapsack", tier=t)
        N["t%s_n" % nm] = c["queues"]; N["t%s_flat" % nm] = D["graph"]["top_over_median"][t]
    sc = D["scen"]; keys = list(sc)
    N["scen_cells"] = len(keys)
    N["scen_pr_ok"] = sum(sc[k]["prior"]["gain_pct"] >= max(sc[k]["naive"]["gain_pct"], sc[k]["knapsack"]["gain_pct"]) - 0.5 for k in keys)
    N["scen_kp_ok"] = sum(sc[k]["knapsack"]["gain_pct"] >= sc[k]["naive"]["gain_pct"] - 0.5 for k in keys)
    N["scen_or_ok"] = sum(sc[k]["oracle"]["gain_pct"] >= sc[k]["prior"]["gain_pct"] for k in keys)
    d2 = [ov(g, i, d=2) for i in range(len(D["C"]))]
    N["d2_kp_ok"] = sum(c["knapsack"]["gain_pct"] >= c["naive"]["gain_pct"] - 0.5 for c in d2)
    N["nC"] = len(D["C"])
    return N


NUM = {g: numbers(g) for g in DS}
F, T = {}, {}
GRAPH = {}
exec(compile((here / "text.py").read_text(), str(here / "text.py"), "exec"))      # fills F, T and GRAPH

fill = lambda t: re.sub(r"\{\{(\w+)\}\}", lambda m: F.get(m.group(1), "[" + m.group(1) + "]"), t)
for _ in range(2):                                # text may quote other text once
    F.update({k: fill(v) for k, v in T.items()})
tpl = (here / "template.html").read_text()
missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", tpl)) - set(F))
for k in missing:
    F[k] = "[" + k + "]"
html = re.sub(r"\{\{(\w+)\}\}", lambda m: F[m.group(1)], tpl)
unfilled = sorted(set(re.findall(r"\[[a-z][a-z0-9_]+\]|\{\{\w+\}\}", html)))          # a placeholder inside a text that nothing filled
html = html.replace("/*CSS*/", (shared / "style.css").read_text() + "\n" + (here / "extra.css").read_text())

# ---- only what the figures read goes into the page, rounded
KEEP = ("gain_pct", "share", "net", "worse", "displaced", "new_unrec", "ignored_u", "anyway", "promised", "n_rec_new",
        "n_rec_anyway", "n_rec_ignored", "nrec", "n_disp", "new", "protect")


def rnd(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: rnd(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rnd(v) for v in x]
    return x


def slim(D):
    mapc = {k: {p: ({m: v[m] for m in ("gain_pct", "share")} if isinstance(v, dict) and "gain_pct" in v else None) for p, v in c.items() if p in POLS}
            for k, c in D["map"]["cells"].items()}
    planc = {k: {"menu": {m: v["menu"][m] for m in ("gain_pct", "worse")}} for k, v in D["plan"]["cells"].items() if k.startswith("1|") and k.endswith("|all")}
    return {"C": D["C"], "map": {"deltas": D["map"]["deltas"], "cells": mapc},
            "scen": {k: {p: {m: v[p][m] for m in ("gain_pct", "share")} for p in POLS} for k, v in D["scen"].items()},
            "plan": {"cells": planc},
            "single": {k: {m: v[m] for m in ("add", "swap_up", "swap_flat", "swap_down", "anyway", "ignored")} for k, v in D["single"].items()
                       if k.startswith("1|") and k.endswith("|all")},
            "lists": {"cells": {k: {"top1": v["top1"][:9], "gain_pct": v["gain_pct"][:9]} for k, v in D["lists"]["cells"].items()
                                if k.startswith("n>=6|") and k.endswith("|all") and k.split("|")[1] in ("0.5", "1", "2", "4")}},
            "overall": {k: {a: ({m: b[m] for m in KEEP if m in b} if isinstance(b, dict) and "gain_pct" in b else b)
                            for a, b in v.items() if a not in ("se", "none", "kp_L", "W0", "sessions")}
                        for k, v in D["overall"].items() if k.split("|")[2] == "3" and k.split("|")[0] == "1"}}


S = {g: slim(D) for g, D in DS.items()}
S["graph"] = GRAPH
html = html.replace("/*DATA*/null", json.dumps(rnd(S), separators=(",", ":")))
html = html.replace("/*CHARTS*/", (shared / "charts.js").read_text()).replace("/*FIGURES*/", (here / "figures_rh.js").read_text())
(here / "index.html").write_text(html)
print("wrote rh/report/index.html (%.0f KB)" % (len(html) / 1024))
for k in sorted(F):
    if k not in T:
        print("  %-22s %s" % (k, F[k]))
if missing or unfilled:
    print("MISSING:", missing, unfilled)
