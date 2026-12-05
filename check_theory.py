"""Numerical checks of the four statements the report calls 'proved' (random instances, exact enumeration).

P1  Free time (C >= total audit time): the gain of a list is the sum of U_i over recommended theorems with
    -delta < v_i <= 0, so the K most valuable persuadable theorems are optimal (the naive rule is exact).
P2  Recommendation as an order (delta larger than all priorities): if the best bundle that fits has at most K
    theorems, the knapsack list is optimal.
P3  Equal audit times: a top-k PageRank list never lowers audited value, for any k, priorities and bonus.
    With unequal times it can.
P4  Equal audit times, exchangeable priorities: among lists of a given length, the top-k PageRank list has the
    highest expected value, so only the length is left to choose.
"""
import itertools, warnings
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E

rng = np.random.default_rng(11)
n1 = n2 = n2_applicable = n3 = n3_unequal_harm = n3_unequal = n4 = 0
for trial in range(3000):
    n = int(rng.integers(3, 9)); K = int(rng.integers(1, 4)); delta = float(rng.uniform(0.2, 3))
    u = rng.lognormal(0, 1, n); c = rng.integers(3, 30, n).astype(float); v = rng.normal(size=n)
    Q = E.Queue(u, c, n)                                  # every list of every length
    M = Q.M > 0
    okK = np.flatnonzero(Q.spop <= K)
    # ---- P1
    b = Q.respond(v[None, :], delta, c.sum())[0]
    W = Q.Uval[b]
    pred = W[0] + (M[Q.slates] * (u * ((v > -delta) & (v <= 0)))[None, :]).sum(1)
    assert np.allclose(W, pred), "P1 additivity"
    pers = np.flatnonzero((v > -delta) & (v <= 0)); best = pers[np.argsort(-u[pers])[:K]]
    assert np.isclose(W[Q.pos[int(sum(1 << int(i) for i in best))]], W[okK].max()), "P1 optimality"
    n1 += 1
    # ---- P2
    C = float(rng.uniform(c.min(), c.sum()))
    bo = Q.respond(v[None, :], 1e4, C)[0]
    Wo = Q.Uval[bo]
    feas = Q.cost <= C + 1e-9
    kp_inf = Q.Uval[feas].max(); jk = Q.knapsack(C, K)
    n2 += 1
    if np.isclose(Q.Uval[Q.slates[jk]], kp_inf):
        n2_applicable += 1
        assert Wo[jk] >= Wo[okK].max() - 1e-9, "P2"
    # ---- P3 (equal times) and the unequal-time contrast
    q = int(rng.integers(1, n))
    Qe = E.Queue(u, np.ones(n), n)
    We = Qe.Uval[Qe.respond(v[None, :], delta, q)[0]]
    assert (We[Qe.topk_pos] >= We[0] - 1e-9).all(), "P3"
    n3 += 1
    Wu = Q.Uval[Q.respond(v[None, :], delta, C)[0]]
    n3_unequal += n; n3_unequal_harm += int((Wu[Q.topk_pos[1:]] < Wu[0] - 1e-9).sum())
# ---- P4: expectation over all orderings of a fixed priority vector (an exchangeable law), exact
for trial in range(60):
    n = int(rng.integers(3, 7)); delta = float(rng.uniform(0.2, 3)); q = int(rng.integers(1, n))
    u = rng.lognormal(0, 1, n); v = rng.normal(size=n)
    Qe = E.Queue(u, np.ones(n), n)
    V = np.array([v[list(p)] for p in itertools.permutations(range(n))])
    EW = Qe.Uval[Qe.respond(V, delta, q)].mean(0)
    for k in range(n + 1):
        same = np.flatnonzero(Qe.spop == k)
        assert EW[Qe.topk_pos[k]] >= EW[same].max() - 1e-9, "P4"
    n4 += 1
print("P1 free time, naive rule exact:            %d instances, no violation" % n1)
print("P2 order, knapsack list exact:             %d instances (%d where the best bundle has at most K items), no violation" % (n2, n2_applicable))
print("P3 equal times, top-k list never hurts:    %d instances, no violation" % n3)
print("   unequal times, top-k lists that hurt:   %d of %d lists (%.1f%%)" % (n3_unequal_harm, n3_unequal, 100 * n3_unequal_harm / n3_unequal))
print("P4 exchangeable priorities, top-k is best: %d instances (all orderings enumerated), no violation" % n4)
