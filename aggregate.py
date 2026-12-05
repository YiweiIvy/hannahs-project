"""Turn the raw result files into the numbers the report shows (report_data.json)."""
import json, warnings
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E

R = E.RESULTS
OUT = str(E.HOME / "report_data.json")
POL = ["none", "naive", "knapsack", "kp_L", "prior", "oracle"]


def load(name):
    z = np.load(R + name)
    return {k: z[k] for k in z.files if k != "info"}, json.loads(str(z["info"]))


small, si = load("small_independent_map.npz")      # n 2..12, six bonus sizes
large, li = load("large_independent.npz")          # n 13..60, bonus 1 and 2
MET, CG, KS, SING = si["MET"], si["C"], si["KS"], si["SING"]
m = {k: i for i, k in enumerate(MET)}
dS = {d: i for i, d in enumerate(si["deltas"])}
dL = {d: i for i, d in enumerate(li["deltas"])}


def stack(delta, key):
    """All queues 2..60 at one bonus size."""
    return np.concatenate([small[key][:, dS[delta]], large[key][:, dL[delta]]])


n_all = np.concatenate([small["meta"][:, 1], large["meta"][:, 1]])
TIERS = {"all": n_all >= 2, "2-5": n_all <= 5, "6-12": (n_all >= 6) & (n_all <= 12), "13-60": n_all >= 13}


def cell(res, cnt, mask, ci, ki, s):
    """res: queue x C x K x policy x stratum x metric (one bonus size)."""
    N = cnt[mask, ci, s].sum()
    if N == 0:
        return None
    x = res[mask, ci, ki, :, s, :].sum(0) / N                 # policy x metric
    W = x[:, m["W"]]
    out = {"sessions": int(N), "queues": int(mask.sum()), "W0": float(W[0])}
    for pi, p in enumerate(POL):
        d = {k: float(x[pi, m[k]]) for k in MET if k not in ("W0",)}
        d["gain_pct"] = float(100 * (W[pi] / W[0] - 1))
        d["share"] = float(100 * (W[pi] - W[0]) / (W[5] - W[0])) if W[5] > W[0] else None
        d["net"] = float(W[pi] - W[0])
        out[p] = d
    return out


def contrast(res, cnt, mask, ci, ki, a, b):
    """Mean and standard error (queues as clusters) of W_a - W_b per session, all sessions."""
    d = (res[mask, ci, ki, POL.index(a), 0, m["W"]] - res[mask, ci, ki, POL.index(b), 0, m["W"]]) / cnt[mask, ci, 0]
    return float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d)))


D = {"C": CG, "KS": KS, "policies": POL, "tiers": {k: int(v.sum()) for k, v in TIERS.items()},
     "sessions_per_queue": si["reps_test"]}

# ---------- overall effect: tier x bonus x budget x K, all sessions and full-calendar sessions
D["overall"] = {}
for delta in (1.0, 2.0):
    res, cnt = stack(delta, "res"), stack(delta, "cnt")
    for tn, mask in TIERS.items():
        for ki, K in enumerate(KS):
            for ci, C in enumerate(CG):
                for s, sn in enumerate(("all", "full")):
                    c = cell(res, cnt, mask, ci, ki, s)
                    if c is None:
                        continue
                    if s == 0 and K == 3:
                        c["se"] = {"%s-%s" % (a, b): contrast(res, cnt, mask, ci, ki, a, b)
                                   for a, b in (("naive", "none"), ("knapsack", "none"), ("prior", "none"), ("oracle", "none"),
                                                ("knapsack", "naive"), ("prior", "knapsack"), ("oracle", "prior"), ("prior", "naive"))}
                    c["full_share"] = float(100 * cnt[mask, ci, 1].sum() / cnt[mask, ci, 0].sum())
                    D["overall"]["%g|%s|%d|%d|%s" % (delta, tn, K, C, sn)] = c

# ---------- regime map (queues 2..12): bonus x budget
D["map"] = {"deltas": si["deltas"], "cells": {}}
mask = np.ones(len(small["meta"]), bool)
for d, di in dS.items():
    for ci, C in enumerate(CG):
        c = cell(small["res"][:, di], small["cnt"][:, di], mask, ci, 2, 0)
        cf = cell(small["res"][:, di], small["cnt"][:, di], mask, ci, 2, 1)
        D["map"]["cells"]["%g|%d" % (d, C)] = {
            "W0": c["W0"], **{p: {"gain_pct": c[p]["gain_pct"], "share": c[p]["share"], "worse": c[p]["worse"],
                                  "nrec": c[p]["nrec"]} for p in POL[1:]},
            "full": {p: {"gain_pct": cf[p]["gain_pct"], "share": cf[p]["share"]} for p in POL[1:]} if cf else None,
            "full_share": float(100 * small["cnt"][:, di, ci, 1].sum() / small["cnt"][:, di, ci, 0].sum())}

# ---------- what one recommendation does (all queues), by budget
D["single"] = {}
for delta in (1.0, 2.0):
    sg = stack(delta, "sing")
    for ci, C in enumerate(CG):
        for s, sn in enumerate(("all", "full")):
            x = sg[:, ci, s].sum(0)
            D["single"]["%g|%d|%s" % (delta, C, sn)] = {k: float(v) for k, v in zip(SING, x)}

# ---------- list sizes chosen
D["picks"] = {}
for delta in (1.0, 2.0):
    pk = stack(delta, "picks")
    for ci, C in enumerate(CG):
        D["picks"]["%g|%d" % (delta, C)] = dict(zip(["naive", "knapsack", "kp_L", "prior"], pk[:, ci, 2].mean(0).round(3).tolist()))

# ---------- list-length study
z = np.load(R + "lists_independent.npz"); info = json.loads(str(z["info"]))
o, c, nn = z["out"], z["cnt"], z["meta"][:, 1]
LM = {k: i for i, k in enumerate(info["MET"])}
D["lists"] = {"deltas": info["deltas"], "cells": {}}
for sub, msk in (("n>=6", nn >= 6), ("all", nn >= 2), ("n>=13", nn >= 13)):
    for di, d in enumerate(info["deltas"]):
        for ci, C in enumerate(CG):
            for s, sn in enumerate(("all", "full")):
                N = c[msk, di, ci, s].sum()
                if N == 0:
                    continue
                x = o[msk, di, ci, s].sum(0) / N                          # k x metric
                W = x[:, LM["W"]]
                D["lists"]["cells"]["%s|%g|%d|%s" % (sub, d, C, sn)] = {
                    "queues": int(msk.sum()), "gain_pct": (100 * (W / W[0] - 1)).round(3).tolist(),
                    "top1": x[:, LM["top1"]].round(4).tolist(), "n_rec_audited": x[:, LM["n_rec_audited"]].round(4).tolist(),
                    "audits": x[:, LM["audits"]].round(4).tolist(), "worse": x[:, LM["worse"]].round(5).tolist(),
                    "displaced": x[:, LM["displaced"]].round(4).tolist(), "new": x[:, LM["new"]].round(4).tolist()}

# ---------- robustness: other assumptions about priorities
import os
SCEN = ("independent", "favor_hubs", "avoid_hubs", "goal_first")
whole = all(os.path.exists(R + "large_%s.npz" % sc) for sc in SCEN[1:])      # all queues only if every large run is in
D["scen"] = {}
D["scen_scope"] = "All %d queues" % len(n_all) if whole else "The %d queues with 2 to 12 candidates" % int((n_all <= 12).sum())
for sc in SCEN:
    if sc == "independent":
        rs, cs = stack(1.0, "res"), stack(1.0, "cnt")
        if not whole:
            rs, cs = rs[n_all <= 12], cs[n_all <= 12]
    else:
        if not os.path.exists(R + "small_%s.npz" % sc):
            continue
        a, ai = load("small_%s.npz" % sc)
        rs, cs = a["res"][:, ai["deltas"].index(1.0)], a["cnt"][:, ai["deltas"].index(1.0)]
        if whole:
            b, bi = load("large_%s.npz" % sc)
            rs = np.concatenate([rs, b["res"][:, bi["deltas"].index(1.0)]]); cs = np.concatenate([cs, b["cnt"][:, bi["deltas"].index(1.0)]])
    for ci, C in enumerate(CG):
        cc = cell(rs, cs, np.ones(len(rs), bool), ci, 2, 0)
        D["scen"]["%s|%d" % (sc, C)] = {"W0": cc["W0"], "queues": cc["queues"],
                                        **{p: {"gain_pct": cc[p]["gain_pct"], "share": cc[p]["share"], "worse": cc[p]["worse"],
                                               "displaced": cc[p]["displaced"], "new": cc[p]["new"]} for p in POL[1:]}}

# ---------- Stackelberg list that sees the expert's plan but not their priorities
try:
    z = np.load(R + "plan_independent.npz"); pinfo = json.loads(str(z["info"]))
    pres, pcnt, pch, pn = z["res"], z["cnt"], z["choice"], z["meta"][:, 1]
    pm = {k: i for i, k in enumerate(pinfo["MET"])}
    nbuilt = sum(1 for l in pinfo["labels"] if l.startswith(("push", "merge")))
    D["plan"] = {"labels": pinfo["labels"], "cells": {}}
    PT = {"all": pn >= 2, "2-5": pn <= 5, "6-12": (pn >= 6) & (pn <= 12), "13-60": pn >= 13}
    for di, d in enumerate(pinfo["deltas"]):
        for tn, msk in PT.items():
            for ci, C in enumerate(CG):
                for s_, sn in enumerate(("all", "full")):
                    N = pcnt[msk, di, ci, s_].sum()
                    if N == 0:
                        continue
                    main = D["overall"]["%g|%s|3|%d|%s" % (d, tn, C, sn)]
                    out = {}
                    for vi, vn in enumerate(pinfo["variants"]):
                        x = pres[msk, di, ci, vi, s_].sum(0) / N
                        assert abs(x[pm["W0"]] - main["W0"]) < 1e-9, "plan run and main run disagree on the baseline"
                        gain = x[pm["W"]] - x[pm["W0"]]
                        out[vn] = {"gain_pct": float(100 * gain / x[pm["W0"]]), "net": float(gain),
                                   "share": float(100 * gain / main["oracle"]["net"]) if main["oracle"]["net"] > 0 else None,
                                   **{k: float(x[pm[k]]) for k in ("worse", "nrec", "n_push", "n_protect", "new", "displaced")}}
                    ch = pch[msk, di, ci, 1]
                    out["uses_plan"] = float(100 * (ch < nbuilt).mean())
                    out["picks"] = {pinfo["labels"][k]: float(100 * (ch == k).mean()) for k in np.unique(ch)}
                    D["plan"]["cells"]["%g|%s|%d|%s" % (d, tn, C, sn)] = out
except FileNotFoundError:
    pass

# ---------- graph facts
queues = E.load()
g = json.load(open(E.GIN))
ns = np.array([len(q["u"]) for q in queues])
sel = [q for q in queues if 2 <= len(q["u"]) <= 60]
D["graph"] = {**{k: g["summary"][k] for k in ("graph_nodes_total", "edges_total", "eligible_missions", "at_least_two",
                                               "distinct_eligible_in_pools", "pr_head")},
              "queues_used": len(sel), "queues_gt60": int((ns > 60).sum()), "sessions": len(sel) * E.REPS_TEST,
              "median_lines": float(np.median(np.concatenate([q["c"] for q in sel]))),
              "lines_p10_p90": np.percentile(np.concatenate([q["c"] for q in sel]), [10, 90]).tolist(),
              "median_n": float(np.median([len(q["u"]) for q in sel])),
              "top_over_median": {t: float(np.median([q["u"].max() / np.median(q["u"]) for q in sel if lo <= len(q["u"]) <= hi]))
                                  for t, lo, hi in (("2-5", 2, 5), ("6-12", 6, 12), ("13-60", 13, 60))},
              "goal_lowest": float(np.mean([q["u"][q["goal"]] <= q["u"].min() + 1e-12 for q in sel if q["goal"] >= 0])),
              "median_total_lines": float(np.median([q["c"].sum() for q in sel]))}

json.dump(D, open(OUT, "w"))
print("wrote", OUT)

# ---------- console summary
for delta in (1.0, 2.0):
    for tn in TIERS:
        print("\nbonus %g, queues %s (%d), K=3" % (delta, tn, D["tiers"][tn]))
        for C in [CG[i] for i in (0, 2, 3, 5, 7)]:
            for sn in ("all", "full"):
                c = D["overall"].get("%g|%s|3|%d|%s" % (delta, tn, C, sn))
                if not c:
                    continue
                print("  C=%3d %-4s full %3.0f%% none %.3f | " % (C, sn, c["full_share"], c["W0"]) + " | ".join(
                    "%s %+5.1f%% [%3.0f] w%.1f" % (p[:5], c[p]["gain_pct"], c[p]["share"] or 0, 100 * c[p]["worse"]) for p in POL[1:]))

# ---------- worked example: one simulated session on a real queue (appended to report_data.json)
import run_all as RA
EX = E.PROFILE.get("example", dict(mi=3602, t=3, delta=1.0, C=36, K=3))
q = queues[EX["mi"]]; shocks = E.test_shocks(queues)
v = shocks[EX["mi"]][EX["t"]]
Q = E.Queue(q["u"], q["c"], EX["K"]); Mb = Q.M > 0
b = Q.respond(v[None, :], EX["delta"], EX["C"])[0]; Wx = Q.Uval[b]
okK = np.flatnonzero(Q.spop <= EX["K"])
lists = {"none": 0, "naive": Q.naive(EX["K"]), "knapsack": Q.knapsack(EX["C"], EX["K"]),
         "stackelberg": int(okK[np.argmax(np.round(Wx[okK], 9))])}
ex = {"queue": q["name"], "mi": EX["mi"], "expert": EX["t"], "delta": EX["delta"], "C": EX["C"], "K": EX["K"],
      "items": [{"i": int(i), "title": q["titles"][i], "U": float(q["u"][i]), "lines": int(q["c"][i]), "v": float(v[i]),
                 "goal": bool(i == q["goal"])} for i in np.argsort(-q["u"], kind="stable")], "rows": {}}
A0 = Mb[b[0]]
for nm, j in lists.items():
    sl = int(Q.slates[j]); A = Mb[b[j]]
    ex["rows"][nm] = {"rec": [i for i in range(Q.n) if (sl >> i) & 1], "audits": np.flatnonzero(A).tolist(),
                      "dropped": np.flatnonzero(A0 & ~A).tolist(), "W": float(Wx[j]), "time": float(q["c"][A].sum()),
                      "promised": float(sum(q["u"][i] for i in range(Q.n) if (sl >> i) & 1))}
so = int(Q.slates[lists["stackelberg"]])
ex["without"] = {str(i): {"audits": np.flatnonzero(Mb[b[Q.pos[so & ~(1 << i)]]]).tolist(), "W": float(Wx[Q.pos[so & ~(1 << i)]])}
                 for i in range(Q.n) if (so >> i) & 1}
D["example"] = ex
json.dump(D, open(OUT, "w"))
print("\nexample:", json.dumps(ex["rows"]))
