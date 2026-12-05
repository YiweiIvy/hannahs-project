"""How long should the list be?  Top-k PageRank lists, k = 0..12, on every queue with 2..60 candidates.

For each length: audited PageRank, whether the list's most valuable theorem gets audited, how many recommended
theorems get audited, and whether the session ends below the no-recommendation baseline.
Usage: python run_lists.py results/lists_independent.npz [--scen independent]
"""
import argparse, json, time, warnings
from multiprocessing import Pool
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E, run_all as R

DELTAS = [0.25, 0.5, 1.0, 2.0, 4.0]
MET = ["W", "top1", "n_rec_audited", "audits", "worse", "displaced", "new"]


def work(args):
    q, shock, scen = args
    rho, gam = R.SCEN[scen]
    u, c, n = q["u"], q["c"], len(q["u"])
    Q = R.QueueBits(u, c) if n <= 12 else R.QueueDP(u, c)
    cols = np.array(Q.topk)                       # lists of length 0..min(n, 12)
    S = Q.S[cols]
    V = E.priorities(shock, u, q["goal"], rho, gam)
    top1 = int(Q.order[0])
    out = np.zeros((len(DELTAS), len(R.CGRID), 2, R.LMAX + 1, len(MET)))
    cnt = np.zeros((len(DELTAS), len(R.CGRID), 2))
    for di, delta in enumerate(DELTAS):
        resp = Q.respond_all(V, delta, R.CGRID, cols=cols)
        for ci_, C in enumerate(R.CGRID):
            W, mask = resp[C]
            A = R.unpack(mask, n)                 # expert x list x item
            A0 = A[:, 0, :]
            full = (~A0 & (V > 0)).any(1)
            m = np.stack([W, A[:, :, top1], (A & S[None]).sum(2), A.sum(2), W < W[:, :1] - 1e-10,
                          ((A0[:, None, :] & ~A) * u).sum(2), ((A & ~A0[:, None, :]) * u).sum(2)], axis=2).astype(float)
            for si_, st in enumerate((np.ones(len(V), bool), full)):
                s = m[st].sum(0)                  # list x metric
                out[di, ci_, si_, : len(s)] = s
                out[di, ci_, si_, len(s):] = s[-1]
                cnt[di, ci_, si_] = st.sum()
    return [q["mi"], n], out, cnt


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--scen", default="independent")
    ap.add_argument("--procs", type=int, default=3)
    a = ap.parse_args()
    queues = E.load(); shocks = E.test_shocks(queues)
    jobs = [(q, shocks[q["mi"]], a.scen) for q in queues if 2 <= len(q["u"]) <= 60]
    t0 = time.time()
    with Pool(a.procs) as pool:
        res = pool.map(work, jobs, chunksize=8)
    np.savez_compressed(a.out, meta=np.array([r[0] for r in res]), out=np.array([r[1] for r in res]),
                        cnt=np.array([r[2] for r in res]),
                        info=json.dumps({"deltas": DELTAS, "C": R.CGRID, "MET": MET, "scenario": a.scen}))
    o = np.array([r[1] for r in res]); n = np.array([r[0][1] for r in res]); c = np.array([r[2] for r in res])
    print("done lists %s: %d queues %.0fs" % (a.scen, len(res), time.time() - t0))
    big = n >= 6
    for di, d in enumerate(DELTAS):
        for ci_ in (0, 2, 5):
            W = o[big, di, ci_, 0, :, 0].sum(0); t1 = o[big, di, ci_, 0, :, 1].sum(0) / c[big, di, ci_, 0].sum()
            print("d=%g C=%d  gain%% by k: " % (d, R.CGRID[ci_]) + " ".join("%5.1f" % (100 * (w / W[0] - 1)) for w in W[:9])
                  + " | top1 audited: " + " ".join("%.2f" % x for x in t1[:7]))
