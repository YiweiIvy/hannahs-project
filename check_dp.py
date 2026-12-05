"""Cross-check: the dynamic-programming engine against bundle enumeration on small real queues."""
import numpy as np, warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E, run_all as R
queues = E.load(); shocks = E.test_shocks(queues)
rng = np.random.default_rng(1); n_ok = n_tot = 0
small = [q for q in queues if 5 <= len(q["u"]) <= 10]
for q in [small[i] for i in rng.choice(len(small), min(40, len(small)), replace=False)]:
    V = shocks[q["mi"]][:6]
    A, B = R.QueueBits(q["u"], q["c"]), R.QueueDP(q["u"], q["c"])
    for delta in (0.5, 2.0):
        CS = [E.CGRID[i] for i in (0, 3, 6)]
        ra, rb = A.respond_all(V, delta, CS), B.respond_all(V, delta, CS)
        for C in CS:
            # map lists: compare through item sets
            for j, s in enumerate(B.sl):
                ja = A.pos[sum(1 << i for i in s)]
                n_tot += len(V); n_ok += int(np.sum((ra[C][1][:, ja] == rb[C][1][:, j]) & np.isclose(ra[C][0][:, ja], rb[C][0][:, j])))
            assert A.knapsack(C, 3) == A.pos[sum(1 << i for i in B.sl[B.knapsack(C, 3)])]
print("expert responses compared: %d, identical: %d" % (n_tot, n_ok))
