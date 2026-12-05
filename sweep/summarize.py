"""Plain-text summary of sweep/results/*.npz.   Usage: python3 sweep/summarize.py > sweep/results/summary.txt"""
import json, pathlib
import numpy as np

here = pathlib.Path(__file__).resolve().parent
NAMES = {"or": "Prove2Me OR graph (audit time = statement lines)", "rh": "Riemann atlas network (audit time = declaration lines)",
         "eq": "Riemann atlas network (equal audit times)"}
print("""The threshold sweep against the exact Stackelberg optimum, on the same simulated sessions. At most 3 recommendations.
gain      percent increase in audited PageRank against no recommendation
sweep     the list with the largest guaranteed value L(t);   sweep+ = best of the candidate lists after giving each to the exact expert
optimal   share of sessions in which the list is exactly as good as the best possible list
kept      the list's gain as a share of the exact optimum's gain
All expert behavior is simulated.""")
for key in ("or", "rh", "eq"):
    f = here / "results" / (key + ".npz")
    if not f.exists():
        continue
    z = np.load(f); X = z["X"]; info = json.loads(str(z["info"])); c = {k: i for i, k in enumerate(info["cols"])}
    g = lambda k: X[:, c[k]]
    print("\n== %s: %d queues, %d sessions" % (NAMES[key], info["queues"], len(X)))
    for d in info["deltas"]:
        for C in info["C"]:
            for lab, lo, hi in (("all", 2, 60), ("2-12", 2, 12), ("13-60", 13, 60)):
                m = (g("delta") == d) & (g("C") == C) & (g("n") >= lo) & (g("n") <= hi)
                W0 = g("none")[m].mean(); gn = lambda k: 100 * (g(k)[m].mean() / W0 - 1)
                opt = lambda k: 100 * np.mean(g(k)[m] >= g("exact")[m] - 1e-9)
                kept = lambda k: 100 * (g(k)[m].mean() - W0) / (g("exact")[m].mean() - W0)
                diff = (g("exact")[m] - g("sweep_plus")[m]) / W0 * 100
                se = diff.std(ddof=1) / np.sqrt(m.sum())          # sessions treated as independent
                print("  delta=%g budget=%3d queues %-5s (%6d sessions, calendar full %3.0f%%) | gain: naive %+6.1f knapsack %+6.1f sweep %+6.1f sweep+ %+6.1f exact %+6.1f"
                      " | optimal: sweep %5.1f%% sweep+ %5.1f%% | kept: sweep %5.1f%% sweep+ %5.1f%% | exact minus sweep+ %.1f ± %.1f points | L held %5.1f%% | lists tried %.1f of %s" % (
                          d, C, lab, m.sum(), 100 * g("full")[m].mean(), gn("naive"), gn("knapsack"), gn("sweep"), gn("sweep_plus"), gn("exact"), opt("sweep"), opt("sweep_plus"),
                          kept("sweep"), kept("sweep_plus"), diff.mean(), se, 100 * np.mean(g("sweep")[m] >= g("L")[m] - 1e-9), g("n_lists")[m].mean(),
                          "%.0f" % np.mean([1 + n + n * (n - 1) / 2 + n * (n - 1) * (n - 2) / 6 for n in g("n")[m]])))
