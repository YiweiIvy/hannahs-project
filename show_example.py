import numpy as np, warnings, sys
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E
queues = E.load(); shocks = E.test_shocks(queues)
def show(mi, t, delta, C, K=3):
    q = queues[mi]; n = len(q["u"]); Q = E.Queue(q["u"], q["c"], K); M = Q.M > 0
    v = shocks[mi][t]; b = Q.respond(v[None, :], delta, C)[0]; W = Q.Uval[b]
    ok = np.flatnonzero(Q.spop <= K); jn, jk = Q.naive(K), Q.knapsack(C, K); jo = ok[np.argmax(np.round(W[ok], 9))]
    print("\n=== mi=%d t=%d delta=%g C=%d | %s" % (mi, t, delta, C, q["name"]))
    for i in np.argsort(-q["u"]):
        print("  [%d] U=%.2f lines=%2d v=%+.2f %s%s" % (i, q["u"][i], q["c"][i], v[i], "(goal) " if i == q["goal"] else "", q["titles"][i][:90]))
    for nm, j in (("none", 0), ("naive", jn), ("knapsack", jk), ("oracle", jo)):
        s = [i for i in range(n) if (int(Q.slates[j]) >> i) & 1]; a = np.flatnonzero(M[b[j]])
        print("  %-9s rec %-12s -> audits %-14s time %2d  W=%.2f" % (nm, s, a.tolist(), q["c"][a].sum(), W[j]))
    so = int(Q.slates[jo])
    for i in range(n):
        if (so >> i) & 1:
            j2 = Q.pos[so & ~(1 << i)]; print("     oracle without [%d]: audits %s W=%.2f" % (i, np.flatnonzero(M[b[j2]]).tolist(), W[j2]))
for a in sys.argv[1:]:
    mi, t, d, C = a.split(","); show(int(mi), int(t), float(d), int(C))
