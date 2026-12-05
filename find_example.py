"""Search the simulated sessions for one real queue where the three lists differ instructively."""
import numpy as np, warnings, json, sys
warnings.filterwarnings("ignore", category=RuntimeWarning)
import engine as E
queues = E.load(); shocks = E.test_shocks(queues)
rows = []
for q in queues:
    n = len(q["u"])
    if not (5 <= n <= 8): continue
    Q = E.Queue(q["u"], q["c"], 3); M = Q.M > 0
    V = shocks[q["mi"]]
    for delta in (1.0, 2.0):
        for C in (24, 36, 48):
            b = Q.respond(V, delta, C); W = Q.Uval[b]
            ok = np.flatnonzero(Q.spop <= 3)
            jn, jk = Q.naive(3), Q.knapsack(C, 3)
            for t in range(len(V)):
                jo = ok[np.argmax(np.round(W[t, ok], 9))]
                w0, wn, wk, wo = W[t, 0], W[t, jn], W[t, jk], W[t, jo]
                A0 = M[b[t, 0]]
                so = int(Q.slates[jo]); prot = 0
                for i in range(n):
                    if (so >> i) & 1 and A0[i] and not M[b[t, Q.pos[so & ~(1 << i)]], i]: prot += 1
                if wn < w0 - 1e-9 and wk < wo - 1e-9 and wo > w0 + 1e-9 and A0.sum() >= 2:
                    rows.append((prot, wo - max(wn, wk), q["mi"], t, delta, C, n, w0, wn, wk, wo, jn != jk))
rows.sort(key=lambda r: (-r[0], -(r[1])))
print(len(rows))
for r in rows[:40]:
    q = queues[r[2]]
    print("prot=%d gap=%.2f mi=%d t=%d d=%g C=%d n=%d | none %.2f naive %.2f kp %.2f oracle %.2f | distinct %s | %s" % (*r[:11], r[11], q["name"][:70]))
