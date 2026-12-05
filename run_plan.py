"""A Stackelberg list for a platform that can see the expert's plan but not their priorities.

Lists built from the plan ("push and protect"): the j most valuable theorems outside the plan (pushes) plus the
p most valuable theorems inside it (protections), j + p <= K; and two "merge" lists that protect only the planned
theorems worth more than the cheapest push. Two variants are scored:
  built   the best plan-built list
  menu    the best of the plan-built lists, the naive lists (top 1, 2, 3) and the knapsack list
The choice is tuned per queue, budget and bonus on separate simulated experts (256 for queues up to 12 theorems,
64 above), each with their own plan, and then applied to the 16 test experts.
This is a lower bound on what knowing the plan is worth: the rule never uses a priority.

Usage: python run_plan.py results/plan_independent.npz [--scen independent]
"""
import argparse, json, time, warnings
from multiprocessing import Pool
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E, run_all as R

K = 3
DELTAS = [1.0, 2.0]
COMBOS = [(j, p) for j in range(K + 1) for p in range(K + 1 - j)]
MET = ["W", "worse", "nrec", "new", "displaced", "n_push", "n_protect", "changed", "W0"]
LABELS = ["push%d_protect%d" % jp for jp in COMBOS] + ["merge1", "merge2", "naive1", "naive2", "naive3", "knapsack"]
NBUILT = len(COMBOS) + 2
VARIANTS = ["built", "menu"]


def lists_for(plan, order):
    """Item tuples for every (j, p): top-j outside the plan and top-p inside it, by PageRank."""
    out_ = [int(i) for i in order if not plan[i]]
    in_ = [int(i) for i in order if plan[i]]
    L = [tuple(sorted(out_[:j] + in_[:p])) for j, p in COMBOS]
    rank = {int(i): r for r, i in enumerate(order)}
    for j in (1, 2):                                   # protect only what is worth more than the cheapest push
        push = out_[:j]
        prot = [i for i in in_ if push and rank[i] < rank[push[-1]]][:K - j]
        L.append(tuple(sorted(push + prot)))
    return L


def work(args):
    q, shock, scen = args
    rho, gam = R.SCEN[scen]
    u, c, n = q["u"], q["c"], len(q["u"])
    small = n <= 12
    Q = R.QueueBits(u, c) if small else R.QueueDP(u, c)
    key = (lambda s: Q.pos[int(sum(1 << i for i in s))]) if small else (lambda s: Q.pos[frozenset(s)])
    Vte = E.priorities(shock, u, q["goal"], rho, gam)
    Vtr = E.priorities(E.train_shocks(q["mi"], n, reps=256)[:256 if small else 64], u, q["goal"], rho, gam)
    V = np.vstack([Vtr, Vte]); ntr = len(Vtr)
    res = np.zeros((len(DELTAS), len(R.CGRID), 2, 2, len(MET))); cnt = np.zeros((len(DELTAS), len(R.CGRID), 2))
    choice = np.zeros((len(DELTAS), len(R.CGRID), 2), int)
    fixed = {C: [Q.naive(1), Q.naive(2), Q.naive(3), Q.knapsack(C, K)] for C in R.CGRID}
    for di, delta in enumerate(DELTAS):
        if small:
            full = Q.respond_all(V, delta, R.CGRID)                       # every list, every expert
            W0 = {C: full[C][0][:, 0] for C in R.CGRID}; A0 = {C: R.unpack(full[C][1][:, 0], n) for C in R.CGRID}
        else:
            base = Q.respond_all(V, delta, R.CGRID, cols=np.array([0]))
            W0 = {C: base[C][0][:, 0] for C in R.CGRID}; A0 = {C: R.unpack(base[C][1][:, 0], n) for C in R.CGRID}
        # lists each expert would be shown, per budget and (j, p)
        pos = {C: np.array([[key(s) for s in lists_for(A0[C][r], Q.order)] + fixed[C] for r in range(len(V))]) for C in R.CGRID}
        Wc, Ac = {}, {}
        if small:
            for C in R.CGRID:
                rr = np.arange(len(V))[:, None]
                Wc[C] = full[C][0][rr, pos[C]]; Ac[C] = R.unpack(full[C][1][rr, pos[C]], n)
        else:
            for C in R.CGRID:
                Wc[C] = np.zeros(pos[C].shape); Ac[C] = np.zeros(pos[C].shape + (n,), bool)
            for r in range(len(V)):
                cols = np.unique(np.concatenate([pos[C][r] for C in R.CGRID]))
                rr = Q.respond_all(V[r:r + 1], delta, R.CGRID, cols=cols)
                look = {int(s): k for k, s in enumerate(cols)}
                for C in R.CGRID:
                    idx = [look[int(s)] for s in pos[C][r]]
                    Wc[C][r] = rr[C][0][0, idx]; Ac[C][r] = R.unpack(rr[C][1][0, idx], n)
        for ci_, C in enumerate(R.CGRID):
            mean = np.round(Wc[C][:ntr].mean(0), 9)                        # ties go to the earlier (shorter) list
            a0 = A0[C][ntr:]; w0 = W0[C][ntr:]
            fullcal = (~a0 & (Vte > 0)).any(1)
            cnt[di, ci_] = [len(Vte), fullcal.sum()]
            for vi, best in enumerate((int(np.argmax(mean[:NBUILT])), int(np.argmax(mean)))):
                choice[di, ci_, vi] = best
                W = Wc[C][ntr:, best]; A = Ac[C][ntr:, best]
                S = Q.S[pos[C][ntr:, best]]
                new, disp = A & ~a0, a0 & ~A
                m = np.stack([W, W < w0 - 1e-10, S.sum(1), (new * u).sum(1), (disp * u).sum(1), (S & ~a0).sum(1),
                              (S & a0).sum(1), new.any(1) | disp.any(1), w0], axis=1).astype(float)
                for si_, st in enumerate((np.ones(len(Vte), bool), fullcal)):
                    res[di, ci_, vi, si_] = m[st].sum(0)
    return [q["mi"], n], res, cnt, choice


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--scen", default="independent")
    ap.add_argument("--procs", type=int, default=3)
    a = ap.parse_args()
    queues = E.load(); shocks = E.test_shocks(queues)
    jobs = [(q, shocks[q["mi"]], a.scen) for q in queues if 2 <= len(q["u"]) <= 60]
    jobs.sort(key=lambda j: -len(j[0]["u"]))
    t0 = time.time()
    with Pool(a.procs) as pool:
        out = pool.map(work, jobs, chunksize=2)
    res = np.array([o[1] for o in out]); cnt = np.array([o[2] for o in out]); meta = np.array([o[0] for o in out])
    np.savez_compressed(a.out, meta=meta, res=res, cnt=cnt, choice=np.array([o[3] for o in out]),
                        info=json.dumps({"deltas": DELTAS, "C": R.CGRID, "MET": MET, "scenario": a.scen, "K": K, "labels": LABELS, "variants": VARIANTS}))
    print("done plan %s: %d queues %.0fs" % (a.scen, len(out), time.time() - t0))
    for di, d in enumerate(DELTAS):
        for ci_, C in enumerate(R.CGRID):
            for tn, msk in (("2-12", meta[:, 1] <= 12), ("13-60", meta[:, 1] >= 13)):
                N = cnt[msk, di, ci_, 0].sum()
                x = res[msk, di, ci_, :, 0].sum(0) / N
                ch = np.array([o[3] for o in out]); kinds = np.bincount(ch[msk, di, ci_, 1] >= NBUILT, minlength=2) / msk.sum()
                print("d=%g C=%3d n %-5s none %.3f | built %+5.1f%% (worse %.1f%%, push %.2f protect %.2f) | menu %+5.1f%% (worse %.1f%%) plan-built chosen in %.0f%% of queues" % (
                    d, C, tn, x[0, 8], 100 * (x[0, 0] / x[0, 8] - 1), 100 * x[0, 1], x[0, 5], x[0, 6],
                    100 * (x[1, 0] / x[1, 8] - 1), 100 * x[1, 1], 100 * kinds[0]))
