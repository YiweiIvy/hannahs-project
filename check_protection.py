"""Protection bound: a list with j theorems outside the expert's plan loses at most j - 1 of the planned theorems it recommends.

In particular, with one push no recommended planned theorem is dropped. Checked on random instances, every list.
Usage: python check_protection.py
"""
import warnings
import numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E

rng = np.random.default_rng(20261204)
inst = lists = viol = single = single_drop = worst = 0
for _ in range(3000):
    n = int(rng.integers(4, 9))
    u = rng.lognormal(0, 0.8, n); c = rng.integers(1, 7, n).astype(float)
    C = float(rng.integers(3, max(4, int(c.sum()))))
    v = rng.normal(0, 1, n); delta = float(rng.uniform(0.2, 3.0))
    Q = E.Queue(u, c, n)                                   # kmax = n: every subset is a list
    b = Q.respond(v[None, :], delta, C)[0]
    M = Q.M > 0
    plan = M[b[Q.pos[0]]]
    S = M[Q.slates]                                        # list x item
    A = M[b]                                               # audits under each list
    j = (S & ~plan).sum(1)                                 # pushes
    lost = (S & plan & ~A).sum(1)                          # recommended planned theorems that were dropped
    inst += 1; lists += len(S)
    viol += int((lost > np.maximum(j - 1, 0)).sum())
    one = j == 1
    single += int(one.sum()); single_drop += int((lost[one] > 0).sum())
    worst = max(worst, int((lost - np.maximum(j - 1, 0)).max()))
print("instances %d, lists %d, violations of 'lost <= max(j-1, 0)': %d" % (inst, lists, viol))
print("lists with exactly one push: %d, of which a protected theorem was dropped: %d" % (single, single_drop))
