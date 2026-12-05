"""Three models of the expert, scored on the same sessions of the PR #5 queues.

  none        no recommendation (baseline)
  naive       capacity-blind: recommend the K highest-PageRank theorems
  knapsack    capacity-aware, response-blind: most valuable list that fits the budget (at most K)
  kp_L        proposal eq. (1): expected-load knapsack with take-up probabilities measured in the simulation
  prior       Stackelberg with the knapsack's information: knows the distribution of priorities, not the expert's
  oracle      Stackelberg of Hannah.pdf: knows this expert's priorities

Queues with 2..12 candidates, real Lean line counts as audit times, exact enumeration.
Usage: python run_main.py out.json [--scen NAME] [--grid main|map|small]
"""
import json, sys, time, argparse
from multiprocessing import Pool
import numpy as np
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)   # macOS Accelerate raises spurious matmul warnings
import engine as E

SCEN = {"independent": (0.0, 0.0), "favor_hubs": (0.6, 0.0), "avoid_hubs": (-0.6, 0.0), "goal_first": (0.0, 1.5)}
KS = [1, 2, 3, 4]
KMAX = 4
GRIDS = {
    "main": {"C": [12, 18, 24, 36, 48, 60, 90, 120, 240], "delta": [1.0]},
    "map": {"C": [12, 18, 24, 36, 48, 60, 90, 120, 240], "delta": [0.25, 0.5, 1.0, 2.0, 4.0, 50.0]},
    "small": {"C": [24, 60], "delta": [1.0, 2.0]},
}
POL = ["none", "naive", "knapsack", "kp_L", "prior", "oracle"]
DEC = ["promised", "nrec", "credited", "anyway", "new", "new_unrec", "displaced", "n_new", "n_disp", "ignored_u",
       "n_rec_ignored", "n_rec_anyway", "n_rec_new", "changed", "swap", "audits", "time"]


def work(args):
    q, shock_test, scen, grid = args
    rho, gam = SCEN[scen]
    u, c, n = q["u"], q["c"], len(q["u"])
    Q = E.Queue(u, c, KMAX)
    Vte = E.priorities(shock_test, u, q["goal"], rho, gam)
    Vtr = E.priorities(E.train_shocks(q["mi"], n), u, q["goal"], rho, gam)
    V = np.vstack([Vtr, Vte]); ntr = len(Vtr)
    M = Q.M > 0
    S = M[Q.slates]                                       # list x item
    out = {}
    singles = np.flatnonzero(Q.spop == 1)
    for delta in grid["delta"]:
        for C in grid["C"]:
            b = Q.respond(V, delta, C)                    # experts x lists -> bundle
            W = Q.Uval[b]
            Wtr, Wte, bte = W[:ntr], W[ntr:], b[ntr:]
            b0 = bte[:, 0]
            A0 = M[b0]                                    # test experts x item: own plan
            # take-up probability of a single recommendation, measured on the training experts
            Ltake = np.array([M[b[:ntr, s], np.flatnonzero(S[s])[0]].mean() for s in singles])
            item_of = np.array([np.flatnonzero(S[s])[0] for s in singles])
            L = np.zeros(n); L[item_of] = Ltake
            res = {}
            for K in KS:
                okK = np.flatnonzero(Q.spop <= K)
                # --- choose lists
                pick = {"none": np.zeros(len(Vte), int),
                        "naive": np.full(len(Vte), Q.naive(K)),
                        "knapsack": np.full(len(Vte), Q.knapsack(C, K))}
                # proposal eq (1): max sum L_i U_i  s.t. sum L_i c_i <= C, |list| <= K
                prof = S[okK] @ (L * u); load = S[okK] @ (L * c)
                feas = load <= C + 1e-9
                key = np.lexsort((np.arange(len(okK)), load, -np.round(np.where(feas, prof, -1.0), 9)))
                pick["kp_L"] = np.full(len(Vte), okK[key[0]])
                pick["prior"] = np.full(len(Vte), okK[int(np.argmax(np.round(Wtr[:, okK].mean(0), 9)))])
                pick["oracle"] = okK[np.argmax(np.round(Wte[:, okK], 9), axis=1)]
                r = {}
                for p in POL:
                    s = pick[p]
                    A = M[bte[np.arange(len(Vte)), s]]
                    St = S[s]
                    new, disp = A & ~A0, A0 & ~A
                    d = {
                        "W": Wte[np.arange(len(Vte)), s],
                        "promised": (St * u).sum(1), "nrec": St.sum(1),
                        "credited": ((St & A) * u).sum(1), "anyway": ((St & A & A0) * u).sum(1),
                        "new": (new * u).sum(1), "new_unrec": ((new & ~St) * u).sum(1),
                        "displaced": (disp * u).sum(1), "n_new": new.sum(1), "n_disp": disp.sum(1),
                        "ignored_u": ((St & ~A) * u).sum(1),
                        "n_rec_ignored": (St & ~A).sum(1), "n_rec_anyway": (St & A & A0).sum(1),
                        "n_rec_new": (St & new).sum(1),
                        "changed": (new.any(1) | disp.any(1)), "swap": disp.any(1),
                        "audits": A.sum(1), "time": (A * c).sum(1),
                    }
                    r[p] = {k: np.asarray(v, float) for k, v in d.items()}
                # protective recommendations in the oracle list: a planned audit that would be lost without its own recommendation
                prot = np.zeros(len(Vte)); same_kp = np.zeros(len(Vte)); same_nv = np.zeros(len(Vte))
                for t in range(len(Vte)):
                    sb = int(Q.slates[pick["oracle"][t]])
                    for i in range(n):
                        if (sb >> i) & 1 and A0[t, i]:
                            rest = Q.pos[sb & ~(1 << i)]
                            if not M[bte[t, rest], i]:
                                prot[t] += 1
                    wk = Wte[t, pick["knapsack"][t]]; wn = Wte[t, pick["naive"][t]]; wo = Wte[t, pick["oracle"][t]]
                    same_kp[t] = wk >= wo - 1e-10; same_nv[t] = wn >= wo - 1e-10
                r["oracle"]["protect"] = prot; r["oracle"]["kp_optimal"] = same_kp; r["oracle"]["naive_optimal"] = same_nv
                res[K] = r
            # single recommendations: what one recommendation does (all items, test experts)
            Ws = Wte[:, singles]; W0 = Wte[:, :1]
            bs = bte[:, singles]
            rec_in = M[bs, item_of[None, :]]                # recommended item audited
            was_in = A0[:, item_of]
            nd = (A0[:, None, :] & ~M[bs]).sum(2)           # audits displaced
            eff = rec_in & ~was_in
            sg = {"n": float(Ws.size), "ignored": float((~rec_in).sum()), "anyway": float((rec_in & was_in).sum()),
                  "add": float((eff & (nd == 0)).sum()), "swap_up": float((eff & (nd > 0) & (Ws > W0 + 1e-10)).sum()),
                  "swap_down": float((eff & (nd > 0) & (Ws < W0 - 1e-10)).sum()),
                  "swap_flat": float((eff & (nd > 0) & (np.abs(Ws - W0) <= 1e-10)).sum()),
                  "multi": float((eff & (nd >= 2)).sum()),
                  "sum_U_eff": float(u[item_of][None, :].repeat(len(Vte), 0)[eff].sum()),
                  "sum_net_eff": float((Ws - W0)[eff].sum())}
            # top-k PageRank list for every length k
            lens = Wte[:, Q.topk_pos].mean(0).tolist()
            full = ((A0 * c).sum(1) + np.where(~A0 & (Vte > 0), c, np.inf).min(1) > C + 1e-9) & ((~A0 & (Vte > 0)).any(1))
            out["%g|%g" % (delta, C)] = {"res": res, "single": sg, "len": lens, "full": full.astype(float),
                                         "fits_all": float(c.sum() <= C + 1e-9)}
    return q["mi"], n, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--scen", default="independent"); ap.add_argument("--grid", default="main")
    ap.add_argument("--nmin", type=int, default=2); ap.add_argument("--nmax", type=int, default=12)
    ap.add_argument("--procs", type=int, default=9)
    a = ap.parse_args()
    queues = E.load(); shocks = E.test_shocks(queues)
    grid = GRIDS[a.grid]
    jobs = [(q, shocks[q["mi"]], a.scen, grid) for q in queues if a.nmin <= len(q["u"]) <= a.nmax]
    jobs.sort(key=lambda j: -len(j[0]["u"]))
    t0 = time.time()
    with Pool(a.procs) as pool:
        results = pool.map(work, jobs, chunksize=4)
    # ---- aggregate
    sizes = {mi: n for mi, n, _ in results}
    agg = {"scenario": a.scen, "grid": grid, "queues": len(results), "sessions": len(results) * E.REPS_TEST, "KS": KS,
           "cells": {}, "per_queue": {}}
    keys = list(results[0][2].keys())
    for key in keys:
        cell = {"K": {}, "single": {}, "full": float(np.mean([o[key]["full"].mean() for _, _, o in results])),
                "fits_all": float(np.mean([o[key]["fits_all"] for _, _, o in results]))}
        for sk in results[0][2][key]["single"]:
            cell["single"][sk] = float(sum(o[key]["single"][sk] for _, _, o in results))
        for K in KS:
            ck = {}
            W0 = np.concatenate([o[key]["res"][K]["none"]["W"] for _, _, o in results])
            for p in POL:
                W = np.concatenate([o[key]["res"][K][p]["W"] for _, _, o in results])
                d = {"W": float(W.mean()), "gain": float((W - W0).mean()), "gain_se": float((W - W0).std(ddof=1) / np.sqrt(len(W))),
                     "worse": float((W < W0 - 1e-10).mean()), "better": float((W > W0 + 1e-10).mean())}
                for dk in DEC:
                    d[dk] = float(np.concatenate([o[key]["res"][K][p][dk] for _, _, o in results]).mean())
                if p == "oracle":
                    for dk in ("protect", "kp_optimal", "naive_optimal"):
                        x = np.concatenate([o[key]["res"][K][p][dk] for _, _, o in results])
                        d[dk] = float(x.mean()); d[dk + "_sess"] = float((x > 0).mean())
                ck[p] = d
            cell["K"][K] = ck
        agg["cells"][key] = cell
    # per-queue means (for size tiers and scatter): main K=3
    for key in keys:
        pq = {}
        for mi, n, o in results:
            pq[mi] = {"n": n, **{p: float(o[key]["res"][3][p]["W"].mean()) for p in POL},
                      "len": o[key]["len"]}
        agg["per_queue"][key] = pq
    json.dump(agg, open(a.out, "w"))
    print("done %s: %d queues, %.0fs" % (a.scen, len(results), time.time() - t0))
    for key in keys:
        c3 = agg["cells"][key]["K"][3]
        b = c3["none"]["W"]
        print(key, "full %.0f%% | none %.3f | " % (100 * agg["cells"][key]["full"], b) + " | ".join(
            "%s %+.1f%% (worse %.1f%%)" % (p, 100 * c3[p]["gain"] / b, 100 * c3[p]["worse"]) for p in POL[1:]))


if __name__ == "__main__":
    main()
