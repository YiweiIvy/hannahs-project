"""Exact engine for the audit-recommendation model on small queues (n <= 12), any audit times.

Model (Hannah.pdf)
    expert:    x*(Omega) = argmax_x  sum_i (v_i + delta*1{i in Omega}) x_i   s.t.  sum_i c_i x_i <= C
    platform:  max_Omega sum_i U_i x*_i(Omega)                               s.t.  |Omega| <= K

Every bundle of audits and every recommendation list is a bitmask, so the expert's
response to every list is found by enumeration (no heuristic anywhere).

Real inputs:      U (PageRank on the PR #5 graph), c (Lean statement line counts), the queues.
Simulated inputs: v (expert priorities), delta (bonus), C (time budget).

The graph is chosen by the environment variable P2M_GRAPH. Unset, it is the Prove2Me OR graph in this folder.
P2M_GRAPH=rh runs the same code on the Riemann atlas dependency network in rh/ (rh/unit: equal audit times).
A graph folder holds data/, results/ and report_data.json; data/profile.json may set its budget grid.
"""
import json, os, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
GRAPH = os.environ.get("P2M_GRAPH", "")
HOME = ROOT / GRAPH if GRAPH else ROOT
DATA = HOME / "data"
RESULTS = str(HOME / "results") + "/"
GIN = str(DATA / "graph_input.json")          # PageRank, theorem titles and mission queues from the PR #5 graph
LINES = str(DATA / "statement_lines.json")    # Lean statement line count per theorem
PROFILE = json.load(open(DATA / "profile.json")) if (DATA / "profile.json").exists() else {}
SEED = 20261129          # same seed and draw order as the earlier replays
REPS_TEST = PROFILE.get("reps_test", 16)      # simulated experts per queue that policies are scored on
REPS_TRAIN = 64          # separate simulated experts the "prior" policy is tuned on
CGRID = PROFILE.get("budgets", [12, 18, 24, 36, 48, 60, 90, 120, 240])   # time budgets, in lines


def load():
    g = json.load(open(GIN))
    items = {int(k): r for k, r in g["items"].items()}
    lines = json.load(open(LINES))
    queues = []
    for mi, m in enumerate(g["missions"]):
        ids = m["items"]
        u = np.array([items[i]["U"] for i in ids], float)
        c = np.array([float(lines[items[i]["id"]]) for i in ids], float)
        goal = ids.index(m["goal"]) if m["goal"] in ids else -1
        queues.append({"mi": mi, "name": m["name"], "ids": ids, "u": u, "c": c, "goal": goal,
                       "titles": [items[i]["title"] or items[i]["name"] for i in ids]})
    return queues


def test_shocks(queues, reps=REPS_TEST, seed=SEED):
    """Standard-normal draws per queue, in the same order as the earlier replay scripts."""
    rng = np.random.default_rng(seed)
    out = []
    for q in queues:
        n = len(q["u"])
        out.append(rng.standard_normal((reps, n)))
        rng.standard_normal((reps, n))          # the earlier scripts drew a second array here
    return out


def train_shocks(mi, n, reps=REPS_TRAIN, seed=SEED):
    return np.random.default_rng([seed, 7, mi]).standard_normal((reps, n))


def priorities(shock, u, goal, rho=0.0, gamma=0.0):
    """v = rho * (normal score of PageRank rank within the queue) + gamma * 1{goal} + sqrt(1-rho^2) * shock."""
    from scipy.stats import norm, rankdata
    n = len(u)
    mu = np.zeros(n)
    if rho:
        mu = mu + rho * norm.ppf((rankdata(u) - 0.5) / n)
    if gamma and goal >= 0:
        mu[goal] += gamma
    return mu[None, :] + np.sqrt(1 - rho ** 2) * shock


class Queue:
    """All bundles and all recommendation lists of one queue."""

    def __init__(self, u, c, kmax):
        self.u, self.c = np.asarray(u, float), np.asarray(c, float)
        n = self.n = len(self.u)
        B = 1 << n
        self.M = ((np.arange(B)[:, None] >> np.arange(n)) & 1).astype(np.float64)   # bundle x item
        with np.errstate(all="ignore"):
            self.cost = self.M @ self.c
            self.Uval = self.M @ self.u
        self.pop = self.M.sum(1).astype(int)
        self.order = np.argsort(-self.u, kind="stable")            # PageRank order, ties by position
        # lists: every set with at most kmax items, then the longer top-k PageRank lists
        base = np.flatnonzero(self.pop <= kmax)
        base = base[np.lexsort((base, self.pop[base]))]           # shortest lists first
        topk = [int(sum(1 << int(i) for i in self.order[:k])) for k in range(n + 1)]
        extra = [b for b in topk if self.pop[b] > kmax]
        self.slates = np.concatenate([base, np.array(extra, int)]).astype(int)
        self.pos = {int(b): j for j, b in enumerate(self.slates)}
        self.spop = self.pop[self.slates]
        self.topk_pos = [self.pos[b] for b in topk]
        with np.errstate(all="ignore"):
            self.MS = self.M @ self.M[self.slates].T                # |bundle & list|
        self.kmax = kmax

    def respond(self, V, delta, C):
        """Bundle chosen by each expert (rows of V) under each list -> int array (experts x lists)."""
        rows = np.flatnonzero(self.cost <= C + 1e-9)
        Mr = self.M[rows]
        base = delta * self.MS[rows]
        out = np.empty((len(V), len(self.slates)), np.int32)
        with np.errstate(all="ignore"):
            MV = Mr @ V.T                                           # feasible bundle x expert
        for r in range(len(V)):
            out[r] = rows[np.argmax(np.round(base + MV[:, r:r + 1], 9), axis=0)]
        return out

    def knapsack(self, C, K):
        """Most valuable list that fits the budget, at most K items (ties: less time, then position)."""
        ok = np.flatnonzero((self.spop <= K) & (self.cost[self.slates] <= C + 1e-9))
        b = self.slates[ok]
        key = np.lexsort((ok, self.cost[b], -np.round(self.Uval[b], 9)))
        return int(ok[key[0]])

    def naive(self, K):
        return self.topk_pos[min(K, self.n)]
