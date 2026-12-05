"""Every headline number of the three runs side by side, as plain text: the OR graph (first study), the atlas with
line counts as audit time, and the atlas with equal audit times. Budgets are matched by position (tightest to slackest).
Reads the three report_data.json files; run it as  python3 rh/compare.py > rh/comparison.txt"""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent      # the first study's folder
paths = {"or": root / "report_data.json", "rh": root / "rh" / "report_data.json", "eq": root / "rh" / "unit" / "report_data.json"}
DS = {g: json.load(open(p)) for g, p in paths.items() if p.exists()}
gs = list(DS)
print("""Runs: or = Prove2Me OR graph (first study), rh = atlas network with line counts as audit time, eq = atlas network with equal audit times.
Lists: nv = naive, kp = knapsack, kpL = the proposal's knapsack with measured take-up probabilities, pr = Stackelberg with the knapsack's information,
or = Stackelberg that knows the expert's priorities. C = time budget (lines, or declarations for eq), d = bonus delta, K = most recommendations.
Gains are percent change in audited PageRank against no recommendation; a±b is a paired difference in points with its standard error.
full = share of sessions with a full calendar, aud = audits an unguided expert completes, nrec = recommendations per session.
All expert behavior is simulated.""")
ov = lambda g, i, d=1, tier="all", K=3, st="all": DS[g]["overall"].get("%g|%s|%d|%d|%s" % (d, tier, K, DS[g]["C"][i], st))
for g in gs:
    D = DS[g]; print("\n==========", g, "C", D["C"], "tiers", D["tiers"], "reps", D["sessions_per_queue"]); print(" graph", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in D["graph"].items() if k != "pr_head"})
    print(" overall d=1 K=3 all sessions")
    for i, C in enumerate(D["C"]):
        c = ov(g, i); f = ov(g, i, st="full")
        se = lambda k: "%+.1f±%.1f" % tuple(100 * x / c["W0"] for x in c["se"][k])
        print("  C=%3d full %4.0f%% aud %.2f | nv %+5.1f kp %+5.1f kpL %+5.1f pr %+5.1f or %+5.1f | kp-nv %s pr-kp %s pr-nv %s or-pr %s | worse nv %.1f kp %.1f | nrec nv %.2f kp %.2f pr %.2f or %.2f" % (
            C, c["full_share"], c["none"]["audits"], *[c[p]["gain_pct"] for p in ("naive", "knapsack", "kp_L", "prior", "oracle")],
            se("knapsack-naive"), se("prior-knapsack"), se("prior-naive"), se("oracle-prior"), 100 * c["naive"]["worse"], 100 * c["knapsack"]["worse"],
            *[c[p]["nrec"] for p in ("naive", "knapsack", "prior", "oracle")]))
    print(" delta=2")
    for i, C in enumerate(D["C"]):
        c = ov(g, i, d=2)
        print("  C=%3d | nv %+5.1f kp %+5.1f pr %+5.1f or %+5.1f" % (C, *[c[p]["gain_pct"] for p in ("naive", "knapsack", "prior", "oracle")]))
    print(" full-calendar sessions, promise/deliver (net/promised), n_rec_new/nrec, protect share")
    for i in (0, 2, 3, 5):
        f = ov(g, i, st="full")
        if not f: continue
        print("  C=%3d sessions %d | deliver nv %.0f%% kp %.0f%% pr %.0f%% or %.0f%% | gains nv %+5.1f kp %+5.1f pr %+5.1f or %+5.1f | nrec nv %.2f kp %.2f pr %.2f or %.2f | eff nv %.0f%% kp %.0f%% pr %.0f%% or %.0f%% | protect or %.0f%%" % (
            DS[g]["C"][i], f["sessions"], *[100 * f[p]["net"] / f[p]["promised"] for p in ("naive", "knapsack", "prior", "oracle")],
            *[f[p]["gain_pct"] for p in ("naive", "knapsack", "prior", "oracle")], *[f[p]["nrec"] for p in ("naive", "knapsack", "prior", "oracle")],
            *[100 * f[p]["n_rec_new"] / f[p]["nrec"] for p in ("naive", "knapsack", "prior", "oracle")], 100 * f["oracle"]["protect"] / f["oracle"]["nrec"]))
    print(" lists n>=6: top1 audited by k (d=2) at C idx 0,2,5 ; gain by k at C idx 0 for d=.5,1,2,4")
    L = lambda d, i: D["lists"]["cells"]["n>=6|%g|%d|all" % (d, D["C"][i])]
    for i in (0, 2, 5):
        print("  C=%3d top1: " % D["C"][i] + " ".join("%3.0f" % (100 * x) for x in L(2, i)["top1"][:9]), "| queues", L(2, i)["queues"])
    for d in (0.5, 1, 2, 4):
        gp = L(d, 0)["gain_pct"][:9]; print("  d=%-4g gain: " % d + " ".join("%5.1f" % x for x in gp), "| peak k=%d, k6/k1 %.0f%%, k3/k1 %.0f%%" % (max(range(9), key=lambda k: gp[k]), 100 * gp[6] / gp[1], 100 * gp[3] / gp[1]))
    print(" map (2-12) at C idx 0: share of best by delta: naive / knapsack / prior ; nrec kp, prior")
    for d in D["map"]["deltas"]:
        c = D["map"]["cells"]["%g|%d" % (d, D["C"][0])]
        print("  d=%-5g nv %3.0f kp %3.0f pr %3.0f | gain nv %+5.1f kp %+5.1f pr %+5.1f or %+5.1f | nrec kp %.2f pr %.2f | worse nv %.1f kp %.1f" % (
            d, c["naive"]["share"], c["knapsack"]["share"], c["prior"]["share"], *[c[p]["gain_pct"] for p in ("naive", "knapsack", "prior", "oracle")],
            c["knapsack"]["nrec"], c["prior"]["nrec"], 100 * c["naive"]["worse"], 100 * c["knapsack"]["worse"]))
    cells = D["map"]["cells"]
    kp_lt_nv = [(k, round(v["knapsack"]["gain_pct"] - v["naive"]["gain_pct"], 1)) for k, v in cells.items() if v["knapsack"]["gain_pct"] < v["naive"]["gain_pct"] - 0.5]
    print("  cells where knapsack < naive by > 0.5:", len(kp_lt_nv), "of", len(cells), kp_lt_nv[:14])
    print("  prior >= max(nv,kp) - 0.5 in", sum(v["prior"]["gain_pct"] >= max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) - 0.5 for v in cells.values()), "of", len(cells),
          "; strictly > in", sum(v["prior"]["gain_pct"] > max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) + 1e-9 for v in cells.values()),
          "; min diff %.2f" % min(v["prior"]["gain_pct"] - max(v["naive"]["gain_pct"], v["knapsack"]["gain_pct"]) for v in cells.values()))
    print(" single rec (d=1): by C: effective share swaps; swap up/flat/down %; ignored %, anyway %")
    for i, C in enumerate(D["C"]):
        s = D["single"]["1|%d|all" % C]; sw = s["swap_up"] + s["swap_down"] + s["swap_flat"]
        print("  C=%3d n %d | swaps %.0f%% of effective | up %.0f flat %.0f down %.0f | ignored %.0f%% anyway %.0f%% | mean net per effective %.3f (U %.3f)" % (
            C, s["n"], 100 * sw / max(1, sw + s["add"]), 100 * s["swap_up"] / max(1, sw), 100 * s["swap_flat"] / max(1, sw), 100 * s["swap_down"] / max(1, sw),
            100 * s["ignored"] / s["n"], 100 * s["anyway"] / s["n"], s["sum_net_eff"] / max(1, sw + s["add"]), s["sum_U_eff"] / max(1, sw + s["add"])))
    if "plan" in D:
        print(" plan: gain built/menu vs prior/oracle; closes; uses plan; worse")
        for i, C in enumerate(D["C"]):
            c = ov(g, i); pl = D["plan"]["cells"]["1|all|%d|all" % C]
            gap = c["oracle"]["gain_pct"] - c["prior"]["gain_pct"]
            print("  C=%3d prior %+5.1f menu %+5.1f built %+5.1f oracle %+5.1f | closes %.0f%% | uses plan %.0f%% | worse %.1f%%" % (
                C, c["prior"]["gain_pct"], pl["menu"]["gain_pct"], pl["built"]["gain_pct"], c["oracle"]["gain_pct"], 100 * (pl["menu"]["gain_pct"] - c["prior"]["gain_pct"]) / gap if gap else 0, pl["uses_plan"], 100 * pl["menu"]["worse"]))
    print(" tiers at idx 0,2,5: naive/kp/prior/oracle")
    for t in ("2-5", "6-12", "13-60"):
        for i in (0, 2, 5):
            c = ov(g, i, tier=t)
            print("  %-5s C=%3d full %3.0f%% | nv %+5.1f kp %+5.1f pr %+5.1f or %+5.1f | kp-nv %+.1f±%.1f pr-kp %+.1f±%.1f" % (t, D["C"][i], c["full_share"], *[c[p]["gain_pct"] for p in ("naive", "knapsack", "prior", "oracle")],
                  *[100 * x / c["W0"] for x in c["se"]["knapsack-naive"]], *[100 * x / c["W0"] for x in c["se"]["prior-knapsack"]]))
    print(" scenarios (%s) idx 0,2,5" % D["scen_scope"])
    for sc in ("independent", "favor_hubs", "avoid_hubs", "goal_first"):
        for i in (0, 2, 5):
            c = D["scen"].get("%s|%d" % (sc, D["C"][i]))
            if c: print("  %-12s C=%3d nv %+6.1f kp %+6.1f pr %+6.1f or %+6.1f | share %3.0f/%3.0f/%3.0f | worse nv %.1f kp %.1f" % (sc, D["C"][i], *[c[p]["gain_pct"] for p in ("naive", "knapsack", "prior", "oracle")],
                           c["naive"]["share"], c["knapsack"]["share"], c["prior"]["share"], 100 * c["naive"]["worse"], 100 * c["knapsack"]["worse"]))
    ex = D["example"]["rows"]; print(" example:", {k: round(v["W"], 2) for k, v in ex.items()})
