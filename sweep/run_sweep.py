"""The threshold sweep, scored against the exact Stackelberg optimum on the same simulated sessions.

The sweep (from the note the algorithm came from): guess the expert's cutoff t on value per unit of time.
  H_t = items already above the cutoff without a recommendation      (v_i / c_i > t)
  M_t = items a recommendation lifts above it                        (v_i / c_i <= t < (v_i + delta) / c_i)
For each t solve one knapsack: the most valuable list inside M_t with at most K entries that fits the time
H_t leaves over. L(t) = U(H_t) + U(list) is what the sweep expects that list to secure. The cutoff only matters
where it crosses one of the 2n scores, so there are at most 2n + 1 lists to look at. An expert never audits an
item they value at zero or less, so only cutoffs t >= 0 are used.

Two versions are scored:
  sweep     the list with the largest L(t)
  sweep+    every candidate list is given to the exact expert, and the best one is kept ("simulate once more")

The exact answer is the first study's: every list of at most K entries, the expert's knapsack solved exactly
(enumeration up to 12 candidates, dynamic programming up to 60). The expert here solves their knapsack exactly;
the sweep assumes they pick by value per unit of time. With equal audit times the two are the same.

Real: the graph, PageRank, audit times, queues. Simulated: expert priorities, the bonus, the budgets.

Usage (from the project folder):   P2M_GRAPH=rh python3 sweep/run_sweep.py sweep/results/rh.npz
"""
import argparse, json, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import engine as E
import run_all as R

K = 3
DELTAS = [1.0, 2.0]
CIDX = [0, 2, 5]                 # tightest, third and sixth budget of the graph's own grid
COLS = ["mi", "n", "delta", "C", "none", "naive", "knapsack", "exact", "sweep", "sweep_plus", "L", "n_lists", "full"]


def sweep_lists(v, c, u, delta, C, S, Sf, spop, Us, cs):
    """Candidate list (index into S) for every cutoff, and its guaranteed value L(t)."""
    d0, d1 = v / c, (v + delta) / c
    cuts = np.unique(np.concatenate([[0.0], d0[d0 > 0], d1[d1 > 0]]))
    H = d0[None, :] > cuts[:, None]                                # cutoff x item
    M = (~H) & (d1[None, :] > cuts[:, None])
    room = C - H @ c
    outside = Sf @ (~M).T.astype(np.float32)                       # list x cutoff: entries of the list outside M_t
    ok = (outside < 0.5) & (spop[:, None] <= K) & (cs[:, None] <= room[None, :] + 1e-9)
    val = np.where(ok, Us[:, None], -1.0)
    best = val.argmax(0)                                           # first maximum: the shortest such list
    feas = room >= -1e-9
    L = np.where(feas, H @ u + val[best, np.arange(len(cuts))], -np.inf)
    return best[feas], L[feas]


def work(args):
    q, shock = args
    u, c, n = q["u"], q["c"], len(q["u"])
    small = n <= 12
    Q = R.QueueBits(u, c) if small else R.QueueDP(u, c)
    S = Q.S
    spop = Q.pop[Q.slates] if small else Q.spop
    Us, cs = Q.Us, Q.cs
    Sf = S.astype(np.float32)
    allowed = np.flatnonzero(spop <= K)
    V = E.priorities(shock, u, q["goal"])
    Cs = [E.CGRID[i] for i in CIDX]
    j_nv = Q.naive(K)
    rows = []
    for delta in DELTAS:
        resp = Q.respond_all(V, delta, Cs)
        for C in Cs:
            W = resp[C][0]                                         # expert x list: audited PageRank
            j_kp = Q.knapsack(C, K)
            for r, v in enumerate(V):
                cand, L = sweep_lists(v, c, u, delta, C, S, Sf, spop, Us, cs)
                j_sw = cand[int(np.argmax(L))]
                want = c[v > 0].sum()                              # time the expert would like to spend, unguided
                rows.append([q["mi"], n, delta, C, W[r, 0], W[r, j_nv], W[r, j_kp], W[r, allowed].max(), W[r, j_sw],
                             W[r, cand].max(), L.max(), len(np.unique(cand)), float(want > C + 1e-9)])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--procs", type=int, default=9); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nmax", type=int, default=60)
    a = ap.parse_args()
    queues = E.load(); shocks = E.test_shocks(queues)
    jobs = [(q, shocks[q["mi"]]) for q in queues if 2 <= len(q["u"]) <= a.nmax]
    jobs.sort(key=lambda j: -len(j[0]["u"]))
    if a.limit:
        jobs = jobs[:: max(1, len(jobs) // a.limit)]
    t0 = time.time()
    with Pool(a.procs) as pool:
        out = pool.map(work, jobs, chunksize=1)
    X = np.array([row for o in out for row in o])
    np.savez_compressed(a.out, X=X, info=json.dumps({"cols": COLS, "graph": E.GRAPH or "or", "C": [E.CGRID[i] for i in CIDX], "deltas": DELTAS,
                                                      "K": K, "reps": E.REPS_TEST, "queues": len(jobs)}))
    print("done %s: %d queues, %d sessions, %.0fs" % (E.GRAPH or "or", len(jobs), len(X), time.time() - t0))


if __name__ == "__main__":
    main()
