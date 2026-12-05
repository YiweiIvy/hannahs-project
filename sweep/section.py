"""The report section on the threshold sweep: every number and sentence, built from sweep/results/*.npz.

Both reports import this.  section(["or"]) is the first report's version, section(["or", "rh", "eq"]) the second's.
Every judgment in the text is checked against the numbers before it is returned.
"""
import json, pathlib
import numpy as np

here = pathlib.Path(__file__).resolve().parent
NAME = {"or": "Prove2Me OR graph", "rh": "Atlas, time = lines", "eq": "Atlas, equal times"}
UNIT = {"or": "lines", "rh": "lines", "eq": "declarations"}
pct = lambda x, n=0: ("%." + str(n) + "f%%") % x
sgn = lambda x, n=1: (("%+." + str(n) + "f%%") % x).replace("-", "−")


def cells(key, delta=1.0):
    z = np.load(here / "results" / (key + ".npz")); X = z["X"]; info = json.loads(str(z["info"])); c = {k: i for i, k in enumerate(info["cols"])}
    g = lambda k: X[:, c[k]]
    out = {}
    for bi, C in enumerate(info["C"]):
        for lab, lo, hi in (("all", 2, 60), ("long", 13, 60)):
            m = (g("delta") == delta) & (g("C") == C) & (g("n") >= lo) & (g("n") <= hi)
            W0 = g("none")[m].mean(); gain = lambda k: 100 * (g(k)[m].mean() / W0 - 1)
            diff = 100 * (g("exact")[m] - g("sweep_plus")[m]) / W0
            n = g("n")[m]
            out[bi, lab] = dict(C=int(C), sessions=int(m.sum()), full=100 * g("full")[m].mean(), exact=gain("exact"), sweep=gain("sweep"), plus=gain("sweep_plus"),
                                knapsack=gain("knapsack"), naive=gain("naive"), kept=100 * gain("sweep") / gain("exact"), kept_plus=100 * gain("sweep_plus") / gain("exact"),
                                opt=100 * np.mean(g("sweep")[m] >= g("exact")[m] - 1e-9), opt_plus=100 * np.mean(g("sweep_plus")[m] >= g("exact")[m] - 1e-9),
                                loss=diff.mean(), loss_se=diff.std(ddof=1) / np.sqrt(m.sum()), held=100 * np.mean(g("sweep")[m] >= g("L")[m] - 1e-9),
                                tried=g("n_lists")[m].mean(), all_lists=np.mean(1 + n + n * (n - 1) / 2 + n * (n - 1) * (n - 2) / 6))
    return out, info


def section(keys):
    D = {k: cells(k) for k in keys}
    F = {}
    rows = []
    for k in keys:
        cs, info = D[k]
        for bi in range(3):
            x = cs[bi, "all"]
            rows.append("<tr>%s<td style=\"text-align:left\">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%.0f of %s</td></tr>" % (
                ('<th scope="row" class="l" rowspan="3">%s</th>' % NAME[k]) if bi == 0 else "", "%d %s" % (x["C"], UNIT[k][:-1] if x["C"] == 1 else UNIT[k]), pct(x["full"]), sgn(x["exact"]), sgn(x["sweep"]), sgn(x["plus"]),
                pct(x["kept_plus"]), pct(x["opt_plus"]), x["tried"], format(int(round(x["all_lists"])), ",")))
    F["sw_rows"] = "\n".join(rows)
    O = D["or"][0]
    t, m, s, lt = O[0, "all"], O[1, "all"], O[2, "all"], O[0, "long"]
    assert t["kept_plus"] < m["kept_plus"] < s["kept_plus"] and t["kept_plus"] < 85 and s["kept_plus"] > 90, "OR: the sweep loses most when time is tight"
    assert lt["loss"] > t["loss"] and all(O[b, "all"]["plus"] - O[b, "all"]["sweep"] < 3 for b in range(3)), "OR: long queues lose more; the re-simulation adds little"
    assert t["held"] < 99.5 and min(O[b, "long"]["held"] for b in range(3)) > 70
    F.update(sw_or_exact=sgn(t["exact"], 0), sw_or_plus=sgn(t["plus"], 1), sw_or_kp1=sgn(t["knapsack"], 1), sw_or_sweep=sgn(t["sweep"], 0), sw_or_kp=sgn(t["knapsack"], 0), sw_or_kept_lo=pct(t["kept_plus"]),
             sw_or_kept_hi=pct(s["kept_plus"]), sw_or_loss="%.1f ± %.1f" % (t["loss"], t["loss_se"]), sw_or_long_loss="%.1f ± %.1f" % (lt["loss"], lt["loss_se"]),
             sw_or_long_opt=pct(O[1, "long"]["opt_plus"]), sw_or_tried_lo="%.0f" % lt["tried"], sw_or_tried_hi="%.0f" % O[2, "long"]["tried"],
             sw_or_all=format(int(round(lt["all_lists"])), ","), sw_or_held_lo=pct(min(O[b, "long"]["held"] for b in range(3))), sw_or_held=pct(t["held"]),
             sw_or_add="%.0f to %.0f" % (min(O[b, "all"]["kept_plus"] - O[b, "all"]["kept"] for b in range(3)), max(O[b, "all"]["kept_plus"] - O[b, "all"]["kept"] for b in range(3))),
             sw_or_C0=str(t["C"]), sw_or_give_lo=pct(100 - s["kept_plus"]), sw_or_give_hi=pct(100 - t["kept_plus"]), sw_sessions=format(sum(D[k][0][b, "all"]["sessions"] for k in keys for b in range(3)), ","))
    assert t["plus"] <= t["knapsack"] + 0.5, "OR, tightest budget: the sweep with full information is no better than the knapsack list"
    explain = ("<p>Both reports find the best list by trying every list of at most three entries and solving the expert's response to each one exactly. That is exact and slow: a queue of "
               "sixty has more than thirty thousand such lists. A faster method is the <b>threshold sweep</b>. Rank the expert's candidates by how much the expert wants them per unit of "
               "time. Guess a cutoff: the candidates above it are the ones the expert will audit. Some are above the cutoff already and take up time. Some are below it and a recommendation "
               "would lift them above. Choose the most valuable of those that fit the time left over, which is an ordinary knapsack. Repeat for every cutoff that changes the picture: "
               "at most 2<var>n</var> + 1 of them for a queue of <var>n</var>. Keep the best list found.</p>"
               "<p>We ran the sweep on the same queues and the same simulated experts and compared it with the exact answer. “Sweep” takes the list the method itself rates highest. "
               "“Sweep, re-simulated” gives every candidate list to the exact expert and keeps the best.</p>")
    read = ("“Exact” is the gain of the best possible list. “Gain kept” is the sweep's gain as a share of it: 100% means nothing is lost. “Sessions at the optimum” is how often the "
            "sweep's list is exactly as good as the best one; it can be high while the gain kept is low, because in many sessions no list helps and any list ties. "
            "“Lists examined” is how many distinct lists the sweep looks at, against how many exist.")
    if "eq" in keys:
        E, A = D["eq"][0], D["rh"][0]
        assert all(E[b, q]["opt"] > 99.999 for b in range(3) for q in ("all", "long")), "equal times: the sweep is exact in every session"
        assert A[0, "all"]["kept_plus"] < A[2, "all"]["kept_plus"] and A[0, "all"]["kept_plus"] > t["kept_plus"]
        F.update(sw_rh_kept_lo=pct(A[0, "all"]["kept_plus"]), sw_rh_kept_hi=pct(A[2, "all"]["kept_plus"]), sw_rh_loss="%.1f ± %.1f" % (A[0, "all"]["loss"], A[0, "all"]["loss_se"]),
                 sw_eq_sessions=format(sum(E[b, "all"]["sessions"] for b in range(3)), ","))
        F["sw_title"] = "A fast algorithm for the best list is exact with equal audit times, and loses up to a quarter of the gain with line counts"
        F["sw_text"] = explain + (
            "<p><b>With equal audit times the sweep is exact.</b> In all {sw_eq_sessions} sessions of the three budgets it returns a list as good as the best one. That is what the method's own "
            "argument predicts, and it also checks our implementation.</p>"
            "<p><b>With line counts it is not close when time is tight.</b> At the tightest budget it keeps {sw_or_kept_lo} of the best gain on the OR graph and {sw_rh_kept_lo} on the atlas, "
            "a shortfall of {sw_or_loss} and {sw_rh_loss} points. With slack time it keeps {sw_or_kept_hi} and {sw_rh_kept_hi}. Long queues lose more: {sw_or_long_loss} points in OR queues of "
            "13 to 60 at the tightest budget. Re-simulating the candidates adds only {sw_or_add} points of gain kept on the OR graph, because the best list is often not among them.</p>")
        F["sw_conclusion"] = ("If audits take equal time, the best list can be computed fast and exactly. With line counts the same method gives up between a few percent and a quarter of the "
                              "gain, most when time is tight and queues are long. A platform that uses it there needs a better set of candidate lists.")
    else:
        F["sw_title"] = "A fast algorithm for the best list keeps {sw_or_kept_lo} to {sw_or_kept_hi} of the gain on this graph"
        F["sw_text"] = explain + (
            "<p><b>When time is tight the sweep is not close.</b> At {sw_or_C0} lines it keeps {sw_or_kept_lo} of the best gain, a shortfall of {sw_or_loss} points. With slack time it keeps "
            "{sw_or_kept_hi}. Long queues lose more: {sw_or_long_loss} points in queues of 13 to 60 at the tightest budget. Re-simulating the candidates adds only {sw_or_add} points of "
            "gain kept, because the best list is often not among them.</p>"
            "<p><b>With equal audit times the sweep is exact.</b> This graph has no such run. The companion study on a second graph has one, and there the sweep returns a best list in "
            "every session.</p>")
        F["sw_conclusion"] = ("On this graph, with line counts as audit time, the fast method gives up between {sw_or_give_lo} and {sw_or_give_hi} of the best gain, most when time is tight "
                              "and queues are long. It is exact when audits take equal time. A platform that uses it with unequal times needs a better set of candidate lists.")
    F["sw_why"] = ("<p><b>Why it falls short.</b> The sweep assumes the expert takes candidates in order of value per unit of time until time runs out. Our expert solves their own "
                   "knapsack exactly, and with unequal audit times the two differ: the expert may skip a long audit above the cutoff and fit a short one below it. So the value the sweep "
                   "expects a list to secure is not always secured: it holds in {sw_or_held} of sessions at the tightest OR budget and in as few as {sw_or_held_lo} for long queues.</p>"
                   "<p><b>Do not compare it with the naive and knapsack lists.</b> The sweep knows this expert's priorities, as the exact optimum does. The simple lists know nothing about "
                   "the expert. Even with that advantage, at the tightest OR budget the re-simulated sweep gains {sw_or_plus}, no more than the knapsack list ({sw_or_kp1}).</p>"
                   "<p><b>What it buys is speed.</b> In OR queues of 13 to 60 the exact method scores about {sw_or_all} lists per expert. The sweep examines {sw_or_tried_lo} to {sw_or_tried_hi}.</p>")
    F["sw_read"] = read
    F["sw_caption"] = "<var>δ</var> = 1, at most 3 recommendations, all queues of 2 to 60 candidates, {sw_sessions} simulated sessions in this table. Budgets are the tightest, third and sixth of each run."
    for _ in range(2):
        for k in list(F):
            for a, b in F.items():
                F[k] = F[k].replace("{" + a + "}", b)
    return F


HTML = '''<section id="sweep">
  <div class="step">Computing the list</div>
  <h2>{{sw_title}}</h2>
  {{sw_text}}
  <div class="tbl-wrap" style="margin-bottom:8px"><table class="tbl" id="sweep-table">
    <thead><tr><th class="l">Run</th><th class="l">Budget</th><th>Calendar<br>full</th><th>Exact</th><th>Sweep</th><th>Sweep,<br>re-simulated</th><th>Gain kept</th><th>Sessions at<br>the optimum</th><th>Lists examined</th></tr></thead>
    <tbody>
{{sw_rows}}
    </tbody>
    <caption>{{sw_caption}}</caption>
  </table></div>
  <div class="howto" style="margin-top:14px"><div class="lab">How to read this</div><p>{{sw_read}}</p></div>
  {{sw_why}}
  <div class="conclusion"><div class="lab">Conclusion <span class="chips"><span class="chip real">Real graph</span><span class="chip sim">Simulated experts</span></span></div>
    <p>{{sw_conclusion}}</p></div>
</section>

<!-- ================================================================== -->
'''

if __name__ == "__main__":
    for ks in (["or"], ["or", "rh", "eq"]):
        for k, v in section(ks).items():
            if k != "sw_rows":
                print(k, "=", v, "\n")
