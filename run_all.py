"""Three models of the expert, scored on the same simulated sessions of the real PR #5 queues.

Policies (all may recommend at most K theorems; every theorem stays available)
  none        no recommendation
  naive       capacity-blind: the K highest-PageRank theorems
  knapsack    capacity-aware, response-blind: the most valuable list that fits the time budget
  kp_L        proposal eq. (1): expected-load knapsack with take-up probabilities measured in the simulation
  prior       Stackelberg with the knapsack's information: best list on average over the expert population
  oracle      Stackelberg of Hannah.pdf: best list for this expert's own priorities

Real: PageRank U, Lean line counts c, the queues.   Simulated: priorities v, bonus delta, budget C.
Queues with 2..12 candidates are solved by enumeration of all bundles; 13..60 by dynamic programming
over the budget (costs are whole line counts). Both are exact.

Usage: python run_all.py OUT.npz --scen independent --grid main --nmin 2 --nmax 60
"""
import argparse, json, time, warnings
from itertools import combinations
from multiprocessing import Pool
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)   # macOS Accelerate raises spurious matmul warnings
import engine as E

SCEN = {"independent": (0.0, 0.0), "favor_hubs": (0.6, 0.0), "avoid_hubs": (-0.6, 0.0), "goal_first": (0.0, 1.5)}
KS = [1, 2, 3]
KMAX = 3
LMAX = 12                                             # top-k PageRank lists are scored for k = 0..LMAX
CGRID = E.CGRID                                       # OR graph: 12 to 240 lines
GRIDS = {"main": [1.0, 2.0], "map": [0.25, 0.5, 1.0, 2.0, 4.0, 50.0], "one": [1.0]}
POL = ["none", "naive", "knapsack", "kp_L", "prior", "oracle"]
MET = ["W", "worse", "better", "promised", "nrec", "credited", "anyway", "new", "new_unrec", "displaced",
       "n_new", "n_disp", "ignored_u", "n_rec_ignored", "n_rec_anyway", "n_rec_new", "changed", "swap",
       "audits", "time", "protect", "kp_opt", "naive_opt", "W0"]
SING = ["n", "ignored", "anyway", "add", "swap_up", "swap_down", "swap_flat", "multi", "sum_U_eff", "sum_net_eff",
        "sum_U_all", "sum_net_all"]
R_TRAIN_SMALL = 256
R_SCREEN, R_REFINE, N_KEEP = 24, 232, 300              # large queues: screen every list, then refine the best


class QueueBits(E.Queue):
    """n <= 12: enumerate every bundle."""

    def __init__(self, u, c):
        super().__init__(u, c, KMAX)
        n = self.n
        keep = [j for j, b in enumerate(self.slates) if self.pop[b] <= KMAX or self.pop[b] <= LMAX]
        self.S = self.M[self.slates] > 0
        self.Us, self.cs = self.Uval[self.slates], self.cost[self.slates]
        self.topk = self.topk_pos[: LMAX + 1]
        self.sub = lambda j, i: self.pos[int(self.slates[j]) & ~(1 << i)]

    def respond_all(self, V, delta, Cs, cols=None):
        out = {}
        for C in Cs:
            b = self.respond(V, delta, C)
            if cols is not None:
                b = b[:, cols]
            out[C] = (self.Uval[b], b.astype(np.int64))
        return out


class QueueDP:
    """13 <= n <= 60: the expert's knapsack by dynamic programming over the line budget, for every list at once."""

    def __init__(self, u, c):
        self.u, self.c = np.asarray(u, float), np.asarray(c, float)
        n = self.n = len(self.u)
        self.ci = self.c.astype(int)
        assert np.allclose(self.ci, self.c) and n <= 60
        self.order = np.argsort(-self.u, kind="stable")
        sl = [()] + [s for k in range(1, KMAX + 1) for s in combinations(range(n), k)]
        self.pos = {frozenset(s): j for j, s in enumerate(sl)}
        self.topk = []
        for k in range(min(n, LMAX) + 1):
            fs = frozenset(int(i) for i in self.order[:k])
            if fs not in self.pos:
                self.pos[fs] = len(sl); sl.append(tuple(sorted(fs)))
            self.topk.append(self.pos[fs])
        self.sl = sl
        S = np.zeros((len(sl), n), bool)
        for j, s in enumerate(sl):
            S[j, list(s)] = True
        self.S, self.spop = S, S.sum(1)
        self.Us, self.cs = S @ self.u, S @ self.c
        self.sub = lambda j, i: self.pos[frozenset(self.sl[j]) - {i}]

    def naive(self, K):
        return self.topk[min(K, self.n)]

    def knapsack(self, C, K):
        ok = np.flatnonzero((self.spop <= K) & (self.cs <= C + 1e-9))
        key = np.lexsort((ok, self.cs[ok], -np.round(self.Us[ok], 9)))
        return int(ok[key[0]])

    def respond_all(self, V, delta, Cs, cols=None, chunk=6000):
        S = self.S if cols is None else self.S[cols]
        ns, Cmax = len(S), int(max(Cs))
        out = {C: (np.empty((len(V), ns)), np.empty((len(V), ns), np.int64)) for C in Cs}
        for r, v in enumerate(V):
            items = [i for i in range(self.n) if v[i] + delta > 0 and self.ci[i] <= Cmax]
            for a in range(0, ns, chunk):
                Sc = S[a:a + chunk]
                val = np.zeros((len(Sc), Cmax + 1)); Ua = np.zeros_like(val); mk = np.zeros(val.shape, np.int64)
                for i in items:
                    w = self.ci[i]
                    si = v[i] + delta * Sc[:, i]
                    cand = val[:, :Cmax + 1 - w] + si[:, None]
                    better = cand > val[:, w:] + 1e-12
                    nU = Ua[:, :Cmax + 1 - w] + self.u[i]; nM = mk[:, :Cmax + 1 - w] | (1 << i)
                    val[:, w:] = np.where(better, cand, val[:, w:])
                    Ua[:, w:] = np.where(better, nU, Ua[:, w:])
                    mk[:, w:] = np.where(better, nM, mk[:, w:])
                for C in Cs:
                    out[C][0][r, a:a + chunk] = Ua[:, int(C)]; out[C][1][r, a:a + chunk] = mk[:, int(C)]
        return out


def unpack(mask, n):
    return ((mask[..., None] >> np.arange(n)) & 1).astype(bool)


def work(args):
    q, shock_test, scen, deltas = args
    rho, gam = SCEN[scen]
    u, c, n = q["u"], q["c"], len(q["u"])
    small = n <= 12
    Q = QueueBits(u, c) if small else QueueDP(u, c)
    S, spop = Q.S, (Q.spop if not small else Q.pop[Q.slates])
    nS = len(S)
    Vte = E.priorities(shock_test, u, q["goal"], rho, gam)
    T = len(Vte)
    ntr = R_TRAIN_SMALL if small else R_SCREEN + R_REFINE
    Vtr = E.priorities(E.train_shocks(q["mi"], n, reps=ntr), u, q["goal"], rho, gam)
    singles = np.flatnonzero(spop == 1)
    item_of = np.array([np.flatnonzero(S[s])[0] for s in singles])
    ar = np.arange(T)
    res = np.zeros((len(deltas), len(CGRID), len(KS), len(POL), 2, len(MET)))
    cnt = np.zeros((len(deltas), len(CGRID), 2))
    sing = np.zeros((len(deltas), len(CGRID), 2, len(SING)))
    lens = np.zeros((len(deltas), len(CGRID), 2, LMAX + 1))
    picks = np.zeros((len(deltas), len(CGRID), len(KS), 4), int)      # list sizes: naive, knapsack, kp_L, prior
    for di, delta in enumerate(deltas):
        te = Q.respond_all(Vte, delta, CGRID)
        if small:
            tr = Q.respond_all(Vtr, delta, CGRID)
        else:
            tr1 = Q.respond_all(Vtr[:R_SCREEN], delta, CGRID)
        for ci_, C in enumerate(CGRID):
            Wte, mte = te[C]
            A0 = unpack(mte[:, 0], n)
            full = (~A0 & (Vte > 0)).any(1)
            strata = [np.ones(T, bool), full]
            cnt[di, ci_] = [T, full.sum()]
            # ---- lists chosen by each rule
            if small:
                Wtr, mtr = tr[C]
                mean_tr = Wtr.mean(0)
                L = np.zeros(n); L[item_of] = unpack(mtr[:, singles], n)[:, np.arange(len(singles)), item_of].mean(0)
            else:
                W1, m1 = tr1[C]
                L = np.zeros(n); L[item_of] = unpack(m1[:, singles], n)[:, np.arange(len(singles)), item_of].mean(0)
                screen = W1.mean(0)
            for ki, K in enumerate(KS):
                okK = np.flatnonzero(spop <= K)
                jn, jk = Q.naive(K), Q.knapsack(C, K)
                prof, load = S[okK] @ (L * u), S[okK] @ (L * c)
                feas = load <= C + 1e-9
                jl = int(okK[np.lexsort((np.arange(len(okK)), load, -np.round(np.where(feas, prof, -1.0), 9)))[0]])
                if small:
                    jp = int(okK[np.argmax(np.round(mean_tr[okK], 9))])
                else:
                    top = okK[np.argsort(-screen[okK], kind="stable")[:N_KEEP]]
                    cand = np.unique(np.concatenate([top, [0, jn, jk, jl], [t for t in Q.topk if spop[t] <= K]]))
                    W2 = Q.respond_all(Vtr[R_SCREEN:], delta, [C], cols=cand)[C][0]
                    tot = (W1[:, cand].sum(0) + W2.sum(0)) / ntr
                    best = np.flatnonzero(np.round(tot, 9) >= np.round(tot, 9).max())
                    jp = int(cand[best[np.lexsort((cand[best], spop[cand[best]]))[0]]])
                jo = okK[np.argmax(np.round(Wte[:, okK], 9), axis=1)]
                pick = {"none": np.zeros(T, int), "naive": np.full(T, jn), "knapsack": np.full(T, jk),
                        "kp_L": np.full(T, jl), "prior": np.full(T, jp), "oracle": jo}
                picks[di, ci_, ki] = [spop[jn], spop[jk], spop[jl], spop[jp]]
                W0 = Wte[:, 0]
                for pi, p in enumerate(POL):
                    s = pick[p]
                    A = unpack(mte[ar, s], n); St = S[s]; W = Wte[ar, s]
                    new, disp = A & ~A0, A0 & ~A
                    m = {"W": W, "worse": W < W0 - 1e-10, "better": W > W0 + 1e-10,
                         "promised": (St * u).sum(1), "nrec": St.sum(1), "credited": ((St & A) * u).sum(1),
                         "anyway": ((St & A & A0) * u).sum(1), "new": (new * u).sum(1),
                         "new_unrec": ((new & ~St) * u).sum(1), "displaced": (disp * u).sum(1),
                         "n_new": new.sum(1), "n_disp": disp.sum(1), "ignored_u": ((St & ~A) * u).sum(1),
                         "n_rec_ignored": (St & ~A).sum(1), "n_rec_anyway": (St & A & A0).sum(1),
                         "n_rec_new": (St & new).sum(1), "changed": new.any(1) | disp.any(1), "swap": disp.any(1),
                         "audits": A.sum(1), "time": (A * c).sum(1), "W0": W0,
                         "protect": np.zeros(T), "kp_opt": np.zeros(T), "naive_opt": np.zeros(T)}
                    if p == "oracle":
                        for t in range(T):
                            for i in np.flatnonzero(St[t] & A0[t] & A[t]):
                                if not (int(mte[t, Q.sub(int(s[t]), int(i))]) >> int(i)) & 1:
                                    m["protect"][t] += 1
                        m["kp_opt"] = Wte[:, jk] >= W - 1e-10; m["naive_opt"] = Wte[:, jn] >= W - 1e-10
                    for si_, st in enumerate(strata):
                        res[di, ci_, ki, pi, si_] = [float(np.asarray(m[k], float)[st].sum()) for k in MET]
            # ---- what one recommendation does (every theorem, every test expert)
            Ws, W0c = Wte[:, singles], Wte[:, :1]
            As = unpack(mte[:, singles], n)
            rec_in = As[:, np.arange(len(singles)), item_of]
            was_in = A0[:, item_of]
            nd = (A0[:, None, :] & ~As).sum(2)
            eff = rec_in & ~was_in
            Ub = np.broadcast_to(u[item_of][None, :], Ws.shape)
            for si_, st in enumerate(strata):
                e = eff[st]; d = (Ws - W0c)[st]; ndd = nd[st]
                sing[di, ci_, si_] = [e.size, (~rec_in[st]).sum(), (rec_in & was_in)[st].sum(), (e & (ndd == 0)).sum(),
                                      (e & (ndd > 0) & (d > 1e-10)).sum(), (e & (ndd > 0) & (d < -1e-10)).sum(),
                                      (e & (ndd > 0) & (np.abs(d) <= 1e-10)).sum(), (e & (ndd >= 2)).sum(),
                                      Ub[st][e].sum(), d[e].sum(), Ub[st].sum(), d.sum()]
                lw = Wte[st][:, Q.topk].sum(0)
                lens[di, ci_, si_, : len(lw)] = lw
                lens[di, ci_, si_, len(lw):] = lw[-1] if len(lw) else 0.0     # list cannot be longer than the queue
    med = float(np.median(u))
    meta = [q["mi"], n, float(u.max() / med), float(u.std() / u.mean()), float(c.sum()), float(np.median(c))]
    return meta, res, cnt, sing, lens, picks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--scen", default="independent"); ap.add_argument("--grid", default="main")
    ap.add_argument("--nmin", type=int, default=2); ap.add_argument("--nmax", type=int, default=60)
    ap.add_argument("--procs", type=int, default=9); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    queues = E.load(); shocks = E.test_shocks(queues)
    deltas = GRIDS[a.grid]
    jobs = [(q, shocks[q["mi"]], a.scen, deltas) for q in queues if a.nmin <= len(q["u"]) <= a.nmax]
    jobs.sort(key=lambda j: -len(j[0]["u"]))
    if a.limit:
        jobs = jobs[:: max(1, len(jobs) // a.limit)]
    t0 = time.time()
    with Pool(a.procs) as pool:
        out = pool.map(work, jobs, chunksize=1)
    meta = np.array([o[0] for o in out])
    np.savez_compressed(a.out, meta=meta, res=np.array([o[1] for o in out]), cnt=np.array([o[2] for o in out]),
                        sing=np.array([o[3] for o in out]), lens=np.array([o[4] for o in out]),
                        picks=np.array([o[5] for o in out]),
                        info=json.dumps({"scenario": a.scen, "deltas": deltas, "C": CGRID, "KS": KS, "POL": POL, "MET": MET,
                                         "SING": SING, "LMAX": LMAX, "reps_test": E.REPS_TEST}))
    res, cnt = np.array([o[1] for o in out]), np.array([o[2] for o in out])
    print("done %s/%s: %d queues, %.0fs" % (a.scen, a.grid, len(out), time.time() - t0))
    iW = MET.index("W"); iw = MET.index("worse")
    for di, d in enumerate(deltas):
        for ci_, C in enumerate(CGRID):
            for si_, nm in enumerate(("all ", "full")):
                N = cnt[:, di, ci_, si_].sum()
                W = res[:, di, ci_, 2, :, si_, iW].sum(0) / N; wr = res[:, di, ci_, 2, :, si_, iw].sum(0) / N
                print("d=%g C=%3d %s (%4.0f%%) none %.3f | " % (d, C, nm, 100 * N / cnt[:, di, ci_, 0].sum(), W[0]) + " | ".join(
                    "%s %+5.1f%% (%.1f%%)" % (p, 100 * (W[j] / W[0] - 1), 100 * wr[j]) for j, p in enumerate(POL) if j))


if __name__ == "__main__":
    main()
