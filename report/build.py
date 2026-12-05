"""Assemble report/index.html from the template, the stylesheet, the chart code and report_data.json.

Every number in the prose is a {{placeholder}} filled here from the data, so the text cannot drift from the results.
Usage (from the project folder): python report/build.py
"""
import json, re, sys, pathlib

here = pathlib.Path(__file__).parent
D = json.load(open(here.parent / "report_data.json"))
OV = lambda d, tier, K, C, st: D["overall"]["%g|%s|%d|%d|%s" % (d, tier, K, C, st)]
pct = lambda x, n=0: ("%." + str(n) + "f%%") % x
sgn = lambda x, n=0: ("%+." + str(n) + "f%%") % x
num = lambda x: format(int(round(x)), ",")

F = {}
g = D["graph"]
F.update(nodes=num(g["graph_nodes_total"]), edges=num(g["edges_total"]), queues_used=num(g["queues_used"]),
         sessions=num(g["sessions"]), missions=num(g["eligible_missions"]), choice=num(g["at_least_two"]),
         queues_gt60=str(g["queues_gt60"]), median_lines=str(int(g["median_lines"])),
         lines_p10=str(int(g["lines_p10_p90"][0])), lines_p90=str(int(g["lines_p10_p90"][1])),
         n_large=str(D["tiers"]["13-60"]), q_small=num(D["tiers"]["2-5"] + D["tiers"]["6-12"]))

# worked example
ex = D["example"]["rows"]; b = ex["none"]["W"]
F.update(ex_naive=pct(100 * (1 - ex["naive"]["W"] / b)), ex_kp=pct(100 * (1 - ex["knapsack"]["W"] / b)),
         ex_st=pct(100 * (ex["stackelberg"]["W"] / b - 1)))

# step 1
L = lambda d, C: D["lists"]["cells"]["n>=6|%g|%d|all" % (d, C)]
F.update(top1_k0=pct(100 * L(2, 12)["top1"][0]), top1_k1=pct(100 * L(2, 12)["top1"][1]), top1_k3=pct(100 * L(2, 12)["top1"][3]),
         top1_k6=pct(100 * L(2, 12)["top1"][6]), q6=num(L(2, 12)["queues"]),
         len_keep_d4=pct(100 * L(4, 12)["gain_pct"][6] / L(4, 12)["gain_pct"][1]),
         len_peak_d05=str(max(range(9), key=lambda k: L(0.5, 12)["gain_pct"][k])),
         naive_worse_12=pct(100 * OV(1, "all", 3, 12, "all")["naive"]["worse"], 1))

# step 2
c = OV(1, "all", 3, 24, "full")
F.update(naive_deliver=pct(100 * c["naive"]["net"] / c["naive"]["promised"]), kp_deliver=pct(100 * c["knapsack"]["net"] / c["knapsack"]["promised"]),
         st_deliver=pct(100 * c["oracle"]["net"] / c["oracle"]["promised"]), full24_sessions=num(c["sessions"]))
kl = [(C, OV(1, "all", 3, C, "all")) for C in (12, 24, 60)]
F["kpL_sentence"] = "at budgets of 12, 24 and 60 lines its gain was %s, %s and %s against %s, %s and %s for the plain knapsack, and it lowered value in %s of sessions against %s." % (
    *[sgn(x["kp_L"]["gain_pct"], 1) for _, x in kl], *[sgn(x["knapsack"]["gain_pct"], 1) for _, x in kl],
    pct(100 * kl[0][1]["kp_L"]["worse"], 1), pct(100 * kl[0][1]["knapsack"]["worse"], 1))

# step 3
F.update(st_nrec="%.1f" % c["oracle"]["nrec"], nv_nrec="%.1f" % c["naive"]["nrec"],
         st_eff=pct(100 * c["oracle"]["n_rec_new"] / c["oracle"]["nrec"]), nv_eff=pct(100 * c["naive"]["n_rec_new"] / c["naive"]["nrec"]),
         kp_eff=pct(100 * c["knapsack"]["n_rec_new"] / c["knapsack"]["nrec"]),
         st_prot=pct(100 * c["oracle"]["protect"] / c["oracle"]["nrec"]))
s12 = D["single"]["1|12|all"]; sw = s12["swap_up"] + s12["swap_down"] + s12["swap_flat"]
F.update(swap_share_12=pct(100 * sw / (sw + s12["add"])), swap_down_12=pct(100 * s12["swap_down"] / sw), single_n=num(s12["n"]))
a12, a24, a60 = (OV(1, "all", 3, C, "all") for C in (12, 24, 60))
F.update(prior_minus_kp_12="%.1f" % (a12["prior"]["gain_pct"] - a12["knapsack"]["gain_pct"]),
         prior_minus_kp_60="%.1f" % (a60["prior"]["gain_pct"] - a60["knapsack"]["gain_pct"]),
         or_minus_prior_12="%.1f" % (a12["oracle"]["gain_pct"] - a12["prior"]["gain_pct"]),
         or_minus_prior_60="%.1f" % (a60["oracle"]["gain_pct"] - a60["prior"]["gain_pct"]))

# overall
F.update(g24_naive=sgn(a24["naive"]["gain_pct"]), g24_kp=sgn(a24["knapsack"]["gain_pct"]), g24_or=sgn(a24["oracle"]["gain_pct"]),
         g24_prior=sgn(a24["prior"]["gain_pct"]))
ses = [100 * OV(1, "all", 3, C, "all")["se"][k][1] / OV(1, "all", 3, C, "all")["W0"] for C in D["C"] for k in ("naive-none", "knapsack-none", "prior-none", "oracle-none")]
F["se_max"] = "%.1f" % (max(ses) + 0.05)
cells = D["map"]["cells"]
ge = sum(1 for k, v in cells.items() if v["prior"]["gain_pct"] >= max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) - 0.5)
F.update(prior_ge_cells=str(ge), prior_cells=str(len(cells)),
         kp_gap_strong=pct(100 - min(cells["%g|%d" % (d, C)]["knapsack"]["share"] for d in (4.0, 50.0) for C in (12, 18, 24)), 0))

# extra facts
import numpy as np
zs = np.load(here.parent / "results" / "small_independent_map.npz"); zi = json.loads(str(zs["info"]))
size = lambda d, C, col: zs["picks"][:, zi["deltas"].index(d), zi["C"].index(C), 2, col].mean()
F.update(kp_len_12="%.1f" % size(1.0, 12, 1), prior_len_weak="%.1f" % size(0.25, 12, 3), prior_len_1="%.1f" % size(1.0, 12, 3),
         prior_len_order="%.1f" % size(50.0, 12, 3))
worse = [(D["overall"]["%s|%s|3|%d|all" % (d, t, C)]["naive"]["worse"], d, t, C) for d in ("1", "2") for t in ("2-5", "6-12", "13-60") for C in D["C"]]
F["naive_worse_max"] = pct(100 * max(worse)[0], 1)
F["swap_up_12"] = pct(100 * s12["swap_up"] / sw)
F["prior_gt_cells"] = str(sum(1 for v in cells.values() if v["prior"]["gain_pct"] > max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) + 1e-9))
assert min(v["prior"]["gain_pct"] - max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) for v in cells.values()) > -0.5
F["kp_share_strong"] = pct(min(cells["%g|%d" % (d, C)]["knapsack"]["share"] for d in (4.0, 50.0) for C in (12, 18, 24)), 0)
se24 = a24["se"]
F["d_kp_naive"] = "%.1f ± %.1f" % tuple(100 * x / a24["W0"] for x in se24["knapsack-naive"])
F["d_prior_kp"] = "%.1f ± %.1f" % tuple(100 * x / a24["W0"] for x in se24["prior-knapsack"])
F["scen_scope"] = D["scen_scope"].replace("1318", "1,318").replace("1193", "1,193")
if "plan" in D:
    P = lambda d, tier, C, st="all": D["plan"]["cells"]["%g|%s|%d|%s" % (d, tier, C, st)]
    for C in D["C"]:
        c = OV(1, "all", 3, C, "all"); pl = P(1, "all", C)
        print("  plan C=%3d  naive %+5.1f  knap %+5.1f  prior %+5.1f | built %+5.1f (worse %.1f%%) | menu %+5.1f (worse %.1f%%, uses plan in %2.0f%% of queues, share %3.0f) | oracle %+5.1f  [prior share %3.0f]" % (
            C, c["naive"]["gain_pct"], c["knapsack"]["gain_pct"], c["prior"]["gain_pct"], pl["built"]["gain_pct"], 100 * pl["built"]["worse"],
            pl["menu"]["gain_pct"], 100 * pl["menu"]["worse"], pl["uses_plan"], pl["menu"]["share"], c["oracle"]["gain_pct"], c["prior"]["share"]))
    for t in ("2-5", "6-12", "13-60"):
        print("  plan tier", t, [(C, round(P(1, t, C)["menu"]["gain_pct"], 1), round(OV(1, t, 3, C, "all")["prior"]["gain_pct"], 1), round(OV(1, t, 3, C, "all")["oracle"]["gain_pct"], 1)) for C in (12, 24, 60, 120)])
    for C in (24, 120):
        c = OV(1, "all", 3, C, "all"); pl = P(1, "all", C)
        F["plan%d" % C] = sgn(pl["menu"]["gain_pct"]); F["prior%d" % C] = sgn(c["prior"]["gain_pct"]); F["or%d" % C] = sgn(c["oracle"]["gain_pct"])
        F["kp%d" % C] = sgn(c["knapsack"]["gain_pct"]); F["naive%d" % C] = sgn(c["naive"]["gain_pct"])
        F["plan_closes%d" % C] = pct(100 * (pl["menu"]["gain_pct"] - c["prior"]["gain_pct"]) / (c["oracle"]["gain_pct"] - c["prior"]["gain_pct"]))
        F["plan_worse%d" % C] = pct(100 * pl["menu"]["worse"], 1); F["plan_uses%d" % C] = pct(pl["uses_plan"])
        F["full%d" % C] = pct(c["full_share"])
F["plan_fallback24"] = pct(100 - D["plan"]["cells"]["1|all|24|all"]["uses_plan"])
F["or_minus_prior_24"] = "%.1f" % (a24["oracle"]["gain_pct"] - a24["prior"]["gain_pct"])
import math
F["kp_share_strong"] = pct(math.floor(min(cells["%g|%d" % (d, C)]["knapsack"]["share"] for d in (4.0, 50.0) for C in (12, 18, 24))), 0)
f24 = OV(1, "all", 3, 24, "full")
F.update(f24_naive=sgn(f24["naive"]["gain_pct"]), f24_kp=sgn(f24["knapsack"]["gain_pct"]), f24_or=sgn(f24["oracle"]["gain_pct"]), f24_prior=sgn(f24["prior"]["gain_pct"]))
tm = D["graph"]["top_over_median"]
F.update(flat_small="%.2f" % tm["2-5"], flat_mid="%.2f" % tm["6-12"], flat_large="%.1f" % tm["13-60"], median_n=str(int(D["graph"]["median_n"])))
l12 = OV(1, "13-60", 3, 12, "all"); l24 = OV(1, "13-60", 3, 24, "all")
F.update(L12_naive=sgn(l12["naive"]["gain_pct"]), L12_kp=sgn(l12["knapsack"]["gain_pct"]), L12_prior=sgn(l12["prior"]["gain_pct"]), L12_or=sgn(l12["oracle"]["gain_pct"]),
         L24_naive=sgn(l24["naive"]["gain_pct"]), L24_kp=sgn(l24["knapsack"]["gain_pct"]), L24_prior=sgn(l24["prior"]["gain_pct"]), L24_or=sgn(l24["oracle"]["gain_pct"]))

# ---- the threshold sweep against the exact optimum (sweep/)
import sys
sys.path.insert(0, str(here.parent))
from sweep.section import section as sweep_section
F.update(sweep_section(["or"]))

# ---- reading guide: what the numbers mean, figure by figure
C0, C2, C8 = D["C"][0], D["C"][2], D["C"][-1]
t0, t8 = OV(1, "all", 3, C0, "all"), OV(1, "all", 3, C8, "all")
F.update(rd_C0=str(C0), rd_C2=str(C2), rd_aud_0="%.1f" % t0["none"]["audits"], rd_full_0=pct(t0["full_share"]), rd_full_8=pct(t8["full_share"]),
         rd_g_nv=sgn(t0["naive"]["gain_pct"]), rd_g_kp=sgn(t0["knapsack"]["gain_pct"]), rd_g_pr=sgn(t0["prior"]["gain_pct"]), rd_g_or=sgn(t0["oracle"]["gain_pct"]))
se = lambda c, k: "%.1f ± %.1f" % (abs(100 * c["se"][k][0] / c["W0"]), 100 * c["se"][k][1] / c["W0"])
big = OV(1, "13-60", 3, C0, "all"); x = big["se"]["knapsack-naive"]
F.update(rd_d_kp_nv=se(t0, "knapsack-naive"), rd_d_pr_kp=se(t0, "prior-knapsack"), rd_d_noise=("−" if x[0] < 0 else "+") + se(big, "knapsack-naive"))
assert abs(x[0]) < 2 * x[1] and abs(t0["se"]["prior-knapsack"][0]) > 4 * t0["se"]["prior-knapsack"][1], "reading guide: the examples of noise and of a real difference"
assert t0["naive"]["gain_pct"] < t0["knapsack"]["gain_pct"] < t0["prior"]["gain_pct"] < t0["oracle"]["gain_pct"], "reading guide: the ladder is increasing"
sg = D["single"]["1|%d|all" % C0]; sw_ = sg["swap_up"] + sg["swap_down"] + sg["swap_flat"]
F.update(rd_ignored=pct(100 * sg["ignored"] / sg["n"]), rd_anyway=pct(100 * sg["anyway"] / sg["n"]), rd_changes=pct(100 * (sg["add"] + sw_) / sg["n"]),
         rd_add=pct(100 * sg["add"] / (sg["add"] + sw_)), rd_swap_up=pct(100 * sg["swap_up"] / sw_), rd_swap_down=pct(100 * sg["swap_down"] / sw_))
fc = OV(1, "all", 3, C2, "full"); nv_, or_ = fc["naive"], fc["oracle"]
F.update(rd_promised="%.2f" % nv_["promised"], rd_net="%.2f" % nv_["net"], rd_deliver=pct(100 * nv_["net"] / nv_["promised"]),
         rd_p_ignored=pct(100 * nv_["ignored_u"] / nv_["promised"]), rd_p_anyway=pct(100 * nv_["anyway"] / nv_["promised"]),
         rd_p_cancel=pct(100 * max(0, nv_["displaced"] - nv_["new_unrec"]) / nv_["promised"]),
         rd_nrec_nv="%.2f" % nv_["nrec"], rd_new_nv="%.2f" % nv_["n_rec_new"], rd_any_nv="%.2f" % nv_["n_rec_anyway"], rd_ign_nv="%.2f" % nv_["n_rec_ignored"],
         rd_nrec_or="%.2f" % or_["nrec"], rd_new_or="%.2f" % or_["n_rec_new"])
Lc = D["lists"]["cells"]["n>=6|2|%d|all" % C0]["top1"]
F.update(rd_top1_k1=pct(100 * Lc[1]), rd_top1_k6=pct(100 * Lc[6]))

def fill(t):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: F.get(m.group(1), "[" + m.group(1) + "]"), t)
TEXT = {k: fill(v) for k, v in json.load(open(here / "text.json")).items()} if (here / "text.json").exists() else {}
F.update(TEXT)

tpl = (here / "template.html").read_text()
missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", tpl)) - set(F))
for k in missing:
    F[k] = "[" + k + "]"
html = re.sub(r"\{\{(\w+)\}\}", lambda m: F[m.group(1)], tpl)
html = html.replace("/*CSS*/", (here / "style.css").read_text())
# only what the figures read goes into the page, rounded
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
S = {"C": D["C"], "median_lines": int(D["graph"]["median_lines"]), "example": D["example"], "map": D["map"], "scen": D["scen"], "plan": D.get("plan"),
     "single": {k: v for k, v in D["single"].items() if k.startswith("1|") and k.endswith("|all")},
     "lists": {"cells": {k: {"top1": v["top1"], "gain_pct": v["gain_pct"]} for k, v in D["lists"]["cells"].items()
                         if k.startswith("n>=6|") and k.endswith("|all")}},
     "overall": {k: {a: ({m: b[m] for m in KEEP if m in b} if isinstance(b, dict) and "gain_pct" in b else b)
                     for a, b in v.items() if a not in ("se", "none", "kp_L")}
                 for k, v in D["overall"].items() if k.split("|")[2] == "3" and k.split("|")[0] in ("1", "2")}}
html = html.replace("/*DATA*/null", json.dumps(rnd(S), separators=(",", ":")))
html = html.replace("/*CHARTS*/", (here / "charts.js").read_text()).replace("/*FIGURES*/", (here / "figures.js").read_text())
(here / "index.html").write_text(html)
print("wrote report/index.html (%.0f KB)" % (len(html) / 1024))
for k in sorted(F):
    if k not in TEXT:
        print("  %-22s %s" % (k, F[k]))
if missing:
    print("MISSING TEXT:", missing)
