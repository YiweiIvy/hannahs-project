# Facts and judgments of the second-graph report. Executed by build.py, which provides DS (the three result
# files), NUM (the first report's numbers, computed per graph), GI and ORI (the two graph inputs) and the
# formatters. Fills F (placeholders), T (prose that may use placeholders) and GRAPH (data for the figures).
# Every judgment in T is guarded by an assert on the numbers it rests on.
import os
import numpy as np

# ---------------------------------------------------------------- the two graphs
items = [GI["items"][str(i)] for i in range(len(GI["items"]))]
deps = GI["deps"]; n_decl = len(items); n_refs = sum(map(len, deps))
is_thm = np.array([it["kind"] == "theorem" for it in items])
U = np.array([it["U"] for it in items]); indeg = np.array([it["referenced_by"] for it in items]); lines = np.array([it["lines"] for it in items])
refs_to = np.array([sum(1 for j in dl if not is_thm[j]) for dl in deps]).sum()
order = np.argsort(-U, kind="stable")
kinds = {}
for it in items:
    kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
share = lambda mask: {"decl": 100 * mask.mean(), "refs": 100 * indeg[mask].sum() / indeg.sum(), "pr": 100 * U[mask].sum() / U.sum()}
GRAPH.update(by_kind=[share(is_thm), share(~is_thm)],
             top=[{"id": items[i]["id"], "kind": items[i]["kind"], "lines": int(lines[i]), "indeg": int(indeg[i]), "U": float(U[i])} for i in order[:8]],
             flat={g: DS[g]["graph"]["top_over_median"] for g in ("or", "rh")}, tiers={g: DS[g]["tiers"] for g in ("or", "rh")})
roots = GI["summary"]["roots"]
assert all(abs(U[r] - U.min()) < 1e-9 for r in roots) and not is_thm[order[:8]].any()
og, rg = DS["or"]["graph"], DS["rh"]["graph"]
F.update(or_nodes=num(og["graph_nodes_total"]), or_edges=num(og["edges_total"]), or_candidates=num(og["distinct_eligible_in_pools"]),
         decl=num(n_decl), refs=num(n_refs), theorems=num(is_thm.sum()), definitions=num((~is_thm).sum()),
         thm_used_once=num((indeg[is_thm] <= 1).sum()), refs_to_defs=pct(100 * refs_to / n_refs),
         share_theorems=pct(100 * is_thm.mean()), pr_theorems=pct(100 * U[is_thm].sum() / U.sum()),
         top_over=WORDS[int((lines[order[:8]] > DS["rh"]["C"][0]).sum())], rh_C0=str(DS["rh"]["C"][0]),
         top_lines_lo=WORDS[int(lines[order[:8]].min())], top_lines_hi=WORDS[int(lines[order[:8]].max())], headline_U="%.2f" % U[roots[0]],
         or_queues=num(og["queues_used"]), queues=num(rg["queues_used"]), or_median_n="%g" % og["median_n"], median_n="%g" % rg["median_n"],
         or_gt60=str(og["queues_gt60"]), cone_gt60=str(rg["queues_gt60"]), or_median_lines="%g" % og["median_lines"], median_lines="%g" % rg["median_lines"],
         one_line=pct(100 * (lines == 1).mean()), commit=GI["summary"]["pr_head"][:7], corpus_decl=num(GI["summary"]["corpus_declarations"]),
         kinds=", ".join("%s %s" % (num(v), k + ("s" if v != 1 else "")) for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])),
         reps=str(DS["rh"]["sessions_per_queue"]), sessions=num(rg["sessions"]), or_sessions=num(og["sessions"]),
         or_budgets=", ".join(map(str, DS["or"]["C"])), rh_budgets=", ".join(map(str, DS["rh"]["C"])), eq_budgets=", ".join(map(str, DS["eq"]["C"])),
         scen_scope=DS["rh"]["scen_scope"])
for g in ("or", "rh"):
    tm = DS[g]["graph"]["top_over_median"]
    F.update({g + "_flat_small": "%.1f" % tm["2-5"], g + "_flat_mid": "%.1f" % tm["6-12"], g + "_flat_large": "%.1f" % tm["13-60"]})
conc = lambda u: 100 * np.sort(u)[::-1][: max(1, round(0.05 * len(u)))].sum() / u.sum()
F.update(rh_top5=pct(conc(U)), or_top5=pct(conc(np.array([r["U"] for r in ORI["items"].values()]))))
fulls = [(NUM["or"]["full_%d" % i], NUM["rh"]["full_%d" % i]) for i in range(NUM["or"]["nC"])]
assert max(abs(a - b) for a, b in fulls) < 4, fulls
F["full_or"] = ", ".join("%.0f" % a for a, _ in fulls); F["full_rh"] = ", ".join("%.0f" % b for _, b in fulls)
F["full_gap"] = "%.0f" % np.ceil(max(abs(a - b) for a, b in fulls))


# ---------------------------------------------------------------- the first report's numbers, per graph
def put(p):
    """Every number of numbers(g) as text, under the key <graph>_<name>."""
    N = NUM[p]
    for k, v in N.items():
        key = p + "_" + k
        if isinstance(v, tuple):                                           # paired difference: (mean, standard error)
            F[key] = pm(v); F[key + "_s"] = ("−" if v[0] < 0 else "+") + pm(v)
        elif k.startswith(("worse_", "plan_worse_")):
            F[key] = pct(v, 1)
        elif k.startswith("plan_closes_"):
            F[key] = pct(v) if v >= 0.5 else "none"
        elif k.startswith(("top1_", "keep_", "sh_", "deliver_", "eff_", "prot_", "swap_", "plan_uses_", "full_")) and not k.startswith("full_sessions"):
            F[key] = pct(v)
        elif k.startswith(("g_", "g1_", "g6_", "gpk_", "fgain_", "plan_")) or (k[0] == "t" and k[2] == "_" and k[3:] in ("nv", "kp", "pr", "or")):
            F[key] = sgn(v)
        elif k.startswith(("nrec_", "single_net", "single_U")) or k.endswith("_flat"):
            F[key] = "%.2f" % v
        elif k.startswith(("len_", "aud_")):
            F[key] = "%.1f" % v
        elif k.startswith(("mapd_", "pr_best2_", "kp_nv_", "prior_min", "or_pr_max")):
            F[key] = pts(v)
        elif k in ("q6", "single_n", "full_sessions_0", "full_sessions_2"):
            F[key] = num(v)
        else:
            F[key] = str(v)


for g in DS:
    put(g)


# ---------------------------------------------------------------- list length by queue size (from the raw list runs)
SIZES = [(2, 5), (6, 12), (13, 24), (25, 60)]


def by_size(g, delta=1.0, ci=0):
    path = {"or": root / "results", "rh": rh / "results", "eq": rh / "unit" / "results"}[g] / "lists_independent.npz"
    z = np.load(path); info = json.loads(str(z["info"])); o, c, nn = z["out"], z["cnt"], z["meta"][:, 1]
    di = info["deltas"].index(delta); out = []
    for lo, hi in SIZES:
        m = (nn >= lo) & (nn <= hi)
        W = o[m, di, ci, 0, :, 0].sum(0); gp = 100 * (W / W[0] - 1)
        take = o[m, di, ci, 0, :, info["MET"].index("top1")].sum(0) / c[m, di, ci, 0].sum()
        fit = o[m, di, ci, 0, 0, info["MET"].index("audits")].sum() / c[m, di, ci, 0].sum()        # audits completed with no recommendation
        out.append({"lo": lo, "hi": hi, "queues": int(m.sum()), "gain": gp[:9].round(3).tolist(), "peak": int(np.argmax(gp)), "fit": float(fit),
                    "take1": float(100 * take[1]), "g1": float(gp[1]), "g3": float(gp[3]), "gbest": float(gp.max())})
    return out


GRAPH["by_size"] = {g: by_size(g) for g in DS}
for g in DS:
    for j, r in enumerate(GRAPH["by_size"][g]):
        F.update({"%s_sz%d_fit" % (g, j): "%.1f" % r["fit"], "%s_sz%d_peak" % (g, j): str(r["peak"]), "%s_sz%d_take" % (g, j): pct(r["take1"]), "%s_sz%d_g1" % (g, j): sgn(r["g1"]),
                  "%s_sz%d_g3" % (g, j): sgn(r["g3"]), "%s_sz%d_gbest" % (g, j): sgn(r["gbest"]), "%s_sz%d_q" % (g, j): str(r["queues"])})


# ---------------------------------------------------------------- judgments
# Each sentence below that is not a bare number is guarded by a claim on the results. A failed claim stops the build.
O, A, E = NUM["or"], NUM["rh"], NUM["eq"]
SZ = GRAPH["by_size"]
CLAIMS = []


def claim(ok, what):
    CLAIMS.append((bool(ok), what))


F.update(or_kp_deliver=F["or_deliver_kp_2"], or_swap_up=F["or_swap_up_0"], or_swap_down=F["or_swap_down_0"],
         rh_C0=str(DS["rh"]["C"][0]), rh_C2=str(DS["rh"]["C"][2]), rh_C7=str(DS["rh"]["C"][7]), rh_C8=str(DS["rh"]["C"][8]), or_C8=str(DS["or"]["C"][8]),
         full_pairs="The calendar is full in %s%% of OR sessions and in %s%% of atlas sessions" % (F["full_or"], F["full_rh"]))
for g in DS:
    F[g + "_peaks"] = ", ".join(str(NUM[g]["peak_d" + d]) for d in ("05", "1", "2")) + " and " + str(NUM[g]["peak_d4"])
ratio = [A["g_%s_%d" % (p, i)] / O["g_%s_%d" % (p, i)] for p in ("nv", "kp", "pr") for i in range(O["nC"])]
F["gain_ratio_lo"], F["gain_ratio_hi"] = "%.1f" % min(ratio), "%.1f" % max(ratio)
claim(min(ratio) > 1.1 and max(ratio) > 1.8, "every simple or same-information list gains more on the atlas than on the OR graph, at every budget")

# ---- the two graphs
T["graphs_title"] = "The first graph is flat inside a queue. The second is steep."
T["graphs_conclusion"] = ("The atlas network differs from the OR graph in the one way the first study could not test. In an OR queue the best candidate "
    "is worth little more than a typical one, so a recommender can do little beyond getting the expert to audit something. In an atlas queue the best "
    "candidate is worth {{rh_flat_small}} to {{rh_flat_large}} times a typical one, and it is usually a short definition. Which audit happens now "
    "matters. If the first study's small differences among the recommenders came from flat value, they should be larger here. And a finding that repeats on both "
    "graphs does not depend on value being flat.")
claim(DS["rh"]["graph"]["top_over_median"]["2-5"] > 1.3 * DS["or"]["graph"]["top_over_median"]["2-5"] and DS["rh"]["graph"]["top_over_median"]["13-60"] > 3 * DS["or"]["graph"]["top_over_median"]["13-60"],
      "value is steeper inside atlas queues in every size class")

# ---- step 1
T["naive_title"] = "Step 1 repeats: a longer list dilutes its own best entry"
T["top1_title"] = ("Recommended alone, the top candidate is audited in {{or_top1_k1}} of sessions on the OR graph and {{rh_top1_k1}} on the atlas. "
                   "As one of six, in {{or_top1_k6}} and {{rh_top1_k6}}.")
claim(all(NUM[g]["top1_k6"] < 0.6 * NUM[g]["top1_k1"] for g in DS), "the top entry is audited much less often in a list of six, in all three runs")
T["len_title"] = ("On the OR graph the gain peaks at {{or_peaks}} recommendations, weakest nudge to strongest. On the atlas with line counts it peaks at {{rh_peaks}}.")
claim(O["peak_d05"] >= O["peak_d4"] and O["peak_d4"] <= 2 and E["peak_d05"] >= E["peak_d4"] and E["peak_d4"] <= 2,
      "OR graph and atlas with equal times: best length is short and shrinks as the nudge strengthens")
claim(min(A["peak_d05"], A["peak_d1"], A["peak_d2"], A["peak_d4"]) >= 4 and A["aud_0"] > 1.5 * O["aud_0"],
      "atlas with line counts: best length is 4 or more at every strength, and about twice as many audits fit the tightest budget")
claim((lines[order[:8]] > DS["rh"]["C"][0]).sum() >= 1 and 1.7 < A["aud_0"] / O["aud_0"] < 2.5,
      "some of the eight highest-PageRank declarations exceed the tightest line budget; about twice as many audits fit")
T["len_caption"] = ("Each panel has its own vertical scale. At the tightest budget an unguided expert completes {{or_aud_0}} audits per session on the OR graph and {{rh_aud_0}} on the atlas, "
    "about twice as many. Atlas declarations are short and uneven: the median is {{median_lines}} lines, and {{top_over}} of the eight with the highest PageRank are longer than the "
    "tightest budget of {{rh_C0}} lines, so a list has to reach past them. "
    "With equal audit times and time for one declaration, the best atlas lengths are {{eq_peaks}} (see the section on equal audit times).")
T["naive_text"] = ("<p>The dilution is the same on both graphs. Every added recommendation competes with the ones already on the list for the same time, so the best entry is audited "
    "less often. What a longer list costs depends on how many audits fit. Where one fits, as on the OR graph, the best list is short and gets shorter as the nudge gets stronger. "
    "On the atlas with line counts more than one fits, some of the highest-PageRank declarations are too long for the tightest budget, and the best list has four or five entries.</p>")
T["naive_conclusion"] = ("Confirmed, with one qualification. Under a time budget the entries of a list compete with each other, on a library graph and on a proof graph alike: "
    "the top entry is audited half as often in a list of six as alone, or less. How long the best list is depends on how many audits fit the budget, and that differs "
    "between the two graphs when time is counted in lines.")
F.update(sc_naive_cls="ok", sc_naive_v="Confirmed")

# ---- step 2
T["knap_title"] = "Step 2 repeats in part: neither simple list delivers what it promises, but with line counts the atlas knapsack list never falls behind"
T["cross_title"] = ("On the OR graph the knapsack list fell behind the naive list under a weak nudge. On the atlas, with line counts, it is ahead at every strength.")
claim(O["sh_kp_025"] < O["sh_nv_025"] and O["sh_kp_4"] > O["sh_nv_4"] + 10, "OR graph: knapsack and naive cross as the nudge strengthens")
claim(all(A["sh_kp_" + d] > A["sh_nv_" + d] for d in ("025", "05", "1", "2", "4", "ord")) and A["kp_lt_nv"] == 0,
      "atlas, line counts: the knapsack list is never behind the naive list by more than half a point, at any strength or budget")
claim(A["len_kp_1"] > 1.5 * O["len_kp_1"], "atlas, line counts: the knapsack list is much longer than the OR one at the tightest budget")
T["cross_caption"] = ("Knapsack minus naive, in points of gain, at <var>δ</var> = 0.25 and at <var>δ</var> = 4: {{or_mapd_kp_nv_025}} and {{or_mapd_kp_nv_4}} on "
    "the OR graph, {{rh_mapd_kp_nv_025}} and {{rh_mapd_kp_nv_4}} on the atlas. At these budgets the knapsack list has {{or_len_kp_1}} entries on the OR graph and "
    "{{rh_len_kp_1}} on the atlas. The dashed line is the Stackelberg list with the knapsack's information. Each panel has its own vertical scale.")
T["promise_title"] = ("Under a full calendar the naive list delivers {{or_deliver_nv_2}} of the value it promises on the OR graph and {{rh_deliver_nv_2}} on the "
                      "atlas. The knapsack list delivers {{or_deliver_kp_2}} and {{rh_deliver_kp_2}}.")
claim(all(NUM[g]["deliver_nv_2"] < 40 and NUM[g]["deliver_kp_2"] < 45 and NUM[g]["deliver_or_2"] > NUM[g]["deliver_kp_2"] + 15 for g in ("or", "rh")),
      "simple lists deliver well under half of their promise under a full calendar; the Stackelberg list much more")
T["promise_caption"] = ("{{or_full_sessions_2}} full-calendar sessions on the OR graph (24-line budget) and {{rh_full_sessions_2}} on the atlas ({{rh_C2}}-line budget). "
                        "The Stackelberg list delivers {{or_deliver_or_2}} and {{rh_deliver_or_2}} of what it promises.")
T["knap_text"] = ("<p>The second blind spot repeats. The knapsack plans on a blank calendar, so under a full one most of what it promises is not taken up, would have been audited "
    "anyway, or is cancelled by the audits the expert drops to make room. That is as true on the atlas as on the OR graph.</p>"
    "<p>The first blind spot does not repeat with line counts. On the OR graph a statement is {{or_median_lines}} lines at the median, a tight budget holds one, and the knapsack "
    "list has about one entry against the naive list's three. A single recommendation is a poor bet when the nudge is weak, so the knapsack list fell behind. An atlas declaration is "
    "{{median_lines}} lines at the median. More than one fits even the tightest budget, the knapsack list is nearly as long as the naive list, and what is left of the difference favors the "
    "knapsack: it does not recommend declarations too long to fit. The blind spot was about the length of the list. The sections on equal audit times and on list length "
    "return to it.</p>")
T["knap_conclusion"] = ("Half confirmed. The gap between promise and delivery is a property of the model and appears on both graphs. The knapsack list's weakness under a weak "
    "nudge is not a property of the knapsack as such. It appears when the budget makes its list much shorter than the naive list, as on the OR graph, and not when "
    "most of the naive list fits anyway, as on the atlas with line counts.")
F.update(sc_knap_cls="part", sc_knap_v="Partly")

# ---- step 3
T["stack_title"] = "Step 3 repeats: under a full calendar a recommendation is a swap, and only the Stackelberg list aims it"
T["single_title"] = ("At the tightest budget {{or_swap_share_0}} of the recommendations that change anything are swaps on the OR graph and {{rh_swap_share_0}} on the "
                     "atlas. Swaps lower audited value about as often as they raise it.")
claim(all(NUM[g]["swap_share_0"] > 70 and abs(NUM[g]["swap_up_0"] - NUM[g]["swap_down_0"]) < 6 for g in ("or", "rh")), "most effective recommendations are swaps when tight; up and down are balanced")
T["single_caption"] = ("Swaps that raise, leave unchanged and lower audited value at the tightest budget: {{or_swap_up_0}}, {{or_swap_flat_0}} and {{or_swap_down_0}} on the "
    "OR graph; {{rh_swap_up_0}}, {{rh_swap_flat_0}} and {{rh_swap_down_0}} on the atlas. Every candidate of every queue is recommended alone, once per session: "
    "{{or_single_n}} recommendations on the OR graph and {{rh_single_n}} on the atlas at each budget.")
T["single_text"] = ("<p>On the OR graph the even split could be put down to flat values: {{or_swap_flat_0}} of swaps traded one theorem for another of the same PageRank. "
    "On the atlas {{rh_swap_flat_0}} do, and the split is still even. A recommendation made without regard to the expert's plan is as likely to push out a better "
    "audit as a worse one, however unequal the values are.</p>")
claim(A["swap_flat_0"] < O["swap_flat_0"] - 10, "far fewer value-neutral swaps on the atlas")
T["recs_title"] = ("Under a full calendar the Stackelberg list makes fewer recommendations and most of them land: {{or_eff_or_2}} bring in a new audit on the OR graph and "
                   "{{rh_eff_or_2}} on the atlas, against {{or_eff_nv_2}} and {{rh_eff_nv_2}} for the naive list.")
claim(all(NUM[g]["nrec_or_2"] < 0.75 * NUM[g]["nrec_nv_2"] and NUM[g]["eff_or_2"] > 2 * NUM[g]["eff_nv_2"] and NUM[g]["prot_2"] > 3 for g in ("or", "rh")),
      "the Stackelberg list is shorter, more of it lands, and part of it protects planned audits")
T["recs_caption"] = ("Recommendations per session: {{or_nrec_or_2}} for the Stackelberg list and {{or_nrec_nv_2}} for the naive list on the OR graph; {{rh_nrec_or_2}} and "
    "{{rh_nrec_nv_2}} on the atlas, where more audits fit a matched budget (an unguided expert completes {{rh_aud_2}} audits per session against {{or_aud_2}}). "
    "{{or_prot_2}} and {{rh_prot_2}} of the Stackelberg list's recommendations protect an audit the expert had planned.")
T["map_title"] = "On both graphs the Stackelberg list with the same information is never behind the better simple list. Knowing the expert adds the most."
claim(all(NUM[g]["prior_ge"] == NUM[g]["cells"] for g in ("or", "rh", "eq")), "same-information Stackelberg within half a point of the better simple list in every cell, every graph")
T["map_caption"] = ("The Stackelberg list with the same information is ahead of the better simple list, or within half a point of it, in {{or_prior_ge}} of {{or_cells}} cells on "
    "the OR graph and {{rh_prior_ge}} of {{rh_cells}} on the atlas. The knapsack list is behind the naive list by more than half a point in {{or_kp_lt_nv}} and "
    "{{rh_kp_lt_nv}} cells. Columns are each graph's own nine budgets, from tight to slack.")
T["ladder_title"] = ("Seeing the expert's plan recovers {{or_plan_closes_7}} of the missing gain on the OR graph and {{rh_plan_closes_7}} on the atlas when time is slack, "
                     "and little or none when time is tight.")
claim(all(NUM[g]["plan_closes_7"] > 40 and NUM[g]["plan_closes_2"] < 15 for g in ("or", "rh")), "the plan helps when slack, not when tight")
T["ladder_caption"] = ("The plan-aware list sees what the expert intends to audit, not their priorities. Share of the gap between the same-information and the full-information "
    "Stackelberg lists that it closes: {{or_plan_closes_2}} when tight and {{or_plan_closes_7}} when slack on the OR graph; {{rh_plan_closes_2}} and {{rh_plan_closes_7}} on the atlas.")
T["stack_text"] = ("<p>The pattern of the first study is intact. With the same information as the knapsack, the Stackelberg list is a safe choice and a small improvement. "
    "The large step is information about the individual expert, and the cheap part of that information, the plan, pays only when the expert has time to spare. "
    "When time is tight every recommendation evicts something, and the plan does not say which planned audit is held most loosely.</p>")
T["stack_conclusion"] = ("Confirmed. A recommendation under a full calendar is a swap on any graph, and an unaimed swap is a coin flip even where values are far from "
    "equal. The Stackelberg list makes fewer recommendations, more of them land, and some of them protect an audit the expert had already planned. "
    "Most of its advantage is still information that no platform has.")
F.update(sc_stack_cls="ok", sc_stack_v="Confirmed")

# ---- equal audit times
T["equal_title"] = "With equal audit times the knapsack list is the naive list cut short, and when time is tight it falls behind"
T["eq_overall_title"] = ("With time for one declaration the knapsack list gains {{eq_g_kp_0}} and the naive list {{eq_g_nv_0}}. From three declarations on they are the same list. "
                         "The Stackelberg list with the same information is ahead of both.")
claim(E["d_kp_nv_0"][0] < -3 * E["d_kp_nv_0"][1] and E["d_pr_nv_0"][0] > 3 * E["d_pr_nv_0"][1] and E["d_pr_kp_0"][0] > 3 * E["d_pr_kp_0"][1],
      "equal times, tightest budget: knapsack below naive, same-information Stackelberg above both, all beyond three standard errors")
claim(all(abs(E["g_kp_%d" % i] - E["g_nv_%d" % i]) < 1e-6 for i in range(2, E["nC"])), "equal times: knapsack and naive coincide once three declarations fit")
T["eq_overall_caption"] = ("Paired differences with time for one declaration, in points of gain: knapsack minus naive {{eq_d_kp_nv_0_s}}; same-information Stackelberg minus naive "
    "{{eq_d_pr_nv_0_s}}, and minus knapsack {{eq_d_pr_kp_0_s}}. The right panel covers queues of 2 to 12 candidates, the ones small enough to solve the full-information problem "
    "by enumeration over the whole grid. In those the two simple lists cross where they did before. The left panel includes the long queues, and there a single recommendation is too short a list.")
claim(E["sh_kp_025"] < E["sh_nv_025"] and E["sh_kp_1"] > E["sh_nv_1"], "equal times, small queues: the crossover in the strength of the nudge is still there")
T["eq_len_title"] = ("The dilution does not depend on the measure of time: the top declaration is audited in {{eq_top1_k1}} of sessions when recommended alone and in {{eq_top1_k6}} as one of six.")
claim(E["top1_k6"] < 0.6 * E["top1_k1"], "equal times: dilution")
T["eq_len_caption"] = ("Best lengths at <var>δ</var> = 0.5, 1, 2 and 4: {{eq_peaks}} recommendations. With equal audit times a PageRank list cannot lower audited value "
                       "(proved in the first study), and none did here.")
claim(E["worse_nv_max"] == 0 and E["worse_kp_max"] == 0, "equal times: no session made worse by a PageRank list")
T["equal_text"] = ("<p>Most of the study is here again under equal audit times: the dilution of the top entry, the even split of swaps ({{eq_swap_up_0}} raise value and "
    "{{eq_swap_down_0}} lower it), the gap between promise and delivery (the simple lists deliver {{eq_deliver_nv_2}} of what they promise under a full calendar) and a plan "
    "that pays only when time is slack ({{eq_plan_closes_8}} of the missing gain at the slackest budget, {{eq_plan_closes_0}} at the tightest). With time for one declaration the "
    "best list is short again, as it was on the OR graph, and it gets shorter as the nudge gets stronger.</p>"
    "<p>What changes is the comparison of the two simple lists. With line counts the knapsack can pick short declarations that the naive list would pass over. With equal times it "
    "has nothing to pick: its list is the top of the PageRank order, cut to what fits. With time for one declaration it recommends one where the naive list recommends three, and "
    "the naive list is ahead by {{eq_d_kp_nv_0}} points.</p>")
claim(abs(E["swap_up_0"] - E["swap_down_0"]) < 6 and E["deliver_nv_2"] < 40 and E["plan_closes_8"] > 40 and E["plan_closes_0"] < 15, "equal times: the measure-free findings")
T["equal_conclusion"] = ("The first study ranked the knapsack list above the naive list. On the atlas that ranking depends on the measure of audit time. With equal times it reverses "
    "when time is tight, by {{eq_d_kp_nv_0}} points with time for one declaration. One comparison does not depend on the measure: the Stackelberg list with the same information "
    "is ahead of the better simple list, here by {{eq_pr_ahead}} points.")
F["eq_pr_ahead"] = "%.1f" % E["pr_best2_0"]
claim(E["pr_best2_0"] > 5, "equal times: same-information Stackelberg clearly ahead of the better simple list when tight")

# ---- list length and queue size
RUNS = {"or": "the OR graph", "rh": "the atlas with line counts", "eq": "the atlas with equal times"}
for g in DS:
    claim(SZ[g][3]["take1"] < 0.6 * SZ[g][0]["take1"], g + ": a lone recommendation is audited much less often in the longest queues than in the shortest")
    claim(all(SZ[g][j]["peak"] <= SZ[g][j + 1]["peak"] for j in range(3)) and SZ[g][3]["peak"] >= SZ[g][0]["peak"] + 3, g + ": best list length grows with queue size")
    claim(all(NUM[g]["t%s_pr" % t] >= max(NUM[g]["t%s_nv" % t], NUM[g]["t%s_kp" % t]) - 0.5 for t in "sml"), g + ": same-information Stackelberg at or ahead of both simple lists in every size class")
    claim(SZ[g][3]["peak"] > 3 and SZ[g][3]["gbest"] > SZ[g][3]["g3"] + 3, g + ": in the longest queues the best length is above the cap of three")
    F[g + "_best"] = ", ".join(str(r["peak"]) for r in SZ[g][:3]) + " and " + str(SZ[g][3]["peak"])
    F[g + "_cap_loss"] = pct(100 * (1 - SZ[g][3]["g3"] / SZ[g][3]["gbest"]))
claim(all(SZ[g][j]["take1"] > SZ[g][j + 1]["take1"] for g in ("or", "eq") for j in range(3)), "OR and atlas with equal times: take-up of a lone recommendation falls at every step in queue size")
claim(all(SZ["eq"][j]["peak"] <= SZ["or"][j]["peak"] <= SZ["rh"][j]["peak"] for j in range(4)) and SZ["eq"][0]["fit"] < 1.01 and SZ["rh"][3]["fit"] > 2,
      "best lengths are ordered as the number of audits that fit: atlas equal times, OR, atlas line counts")
T["length_title"] = "How many to recommend is the main choice, and the right number grows with the queue"
T["length_intro"] = ("<p>The findings that did not repeat cleanly are all about one thing: the length of the list. The best PageRank list was short on the OR graph and longer on the atlas with "
    "line counts. The knapsack list fell behind the naive list under a weak nudge on the OR graph, never with line counts on the atlas, and badly with equal times. "
    "The two simple lists differ mostly in length. The naive list always uses all three recommendations. The knapsack list recommends what fits. So we looked at "
    "length directly, in all three runs, and split the queues by size.</p>")
T["take_title"] = "In all three runs the best list gets longer as the queue gets longer, and a lone recommendation is audited less often."
T["take_caption"] = ("Lists are the top of the PageRank order, at the tightest budget of each run. Best lengths, shortest queues to longest: {{or_best}} on the OR graph, {{rh_best}} on the "
    "atlas with line counts, {{eq_best}} with equal times. The three runs are ordered by how many audits fit: an unguided expert in the longest queues completes {{eq_sz3_fit}} audits "
    "with equal times, {{or_sz3_fit}} on the OR graph and {{rh_sz3_fit}} on the atlas with line counts.")
ent = lambda n: "one recommendation" if n == 1 else WORDS[n] + " recommendations"
F.update(rh_sz0_ent=ent(SZ["rh"][0]["peak"]), eq_sz0_ent=ent(SZ["eq"][0]["peak"]))
T["size_title"] = ("In the shortest atlas queues the gain is highest at {{rh_sz0_ent}} with line counts and at {{eq_sz0_ent}} with equal times. "
                   "In the longest it is still rising at the cap of three.")
claim(all(SZ[g][3]["gain"][4] > SZ[g][3]["gain"][3] > SZ[g][3]["gain"][2] for g in ("rh", "eq")), "longest atlas queues: the gain is still rising at three recommendations")
T["size_caption"] = ("The cap of three recommendations used throughout both studies leaves {{rh_cap_loss}} of the best PageRank list's gain unused in atlas queues of 25 to 60 with line "
    "counts, {{eq_cap_loss}} with equal times, and {{or_cap_loss}} in OR queues of that size.")
T["size_table_caption"] = ("Gain is the change in mean audited PageRank against no recommendation, at the tightest budget of each run, <var>δ</var> = 1. A list longer than the queue "
    "recommends the whole queue. With equal audit times and time for one declaration, a list of 1 is the knapsack list and a list of 3 is the naive list.")
claim(abs(SZ["eq"][0]["g1"] - E["ts_kp"]) < 1e-6 and abs(SZ["eq"][0]["g3"] - E["ts_nv"]) < 1e-6, "equal times, tightest budget: list of 1 = knapsack, list of 3 = naive")
T["length_text"] = ("<p>The left panel gives the reason. A recommendation is a nudge on one candidate among many. In a queue of 2 to 5 that is often enough: with equal times the "
    "recommended declaration is audited in {{eq_sz0_take}} of sessions. In a queue of 25 to 60 the expert has dozens of other candidates, and some of them they prefer by more than "
    "the nudge is worth, so the lone recommendation is audited in {{eq_sz3_take}}. There the platform does better to spread the nudge over several good candidates. In a short queue "
    "spreading is the mistake: a list of three covers most of the queue, and a recommendation on everything steers nothing.</p>"
    "<p>This is the comparison of the two simple lists seen from the other side. With equal audit times and time for one declaration, the knapsack list has one entry and the naive "
    "list has three. In queues of 2 to 5 the knapsack list is ahead by {{eq_ts_d_kp_nv}} points. In queues of 13 to 60 the naive list is ahead by {{eq_tl_d_kp_nv}}. "
    "On the OR graph the same two differences were {{or_ts_d_kp_nv_s}} and {{or_tl_d_kp_nv_s}}: the same signs, and too small to read. With line counts on the atlas the two lists "
    "are nearly the same length, and the knapsack list is ahead in every size class by a few points.</p>"
    "<p>For equal audit times and experts whose priorities are unrelated to PageRank, the first study proved that length is the only choice left: the best list of any length "
    "is the top of the PageRank order. That result was a remark there. Here it is the comparison.</p>")
claim(E["ts_d_kp_nv"][0] > 3 * E["ts_d_kp_nv"][1] and E["tl_d_kp_nv"][0] < -3 * E["tl_d_kp_nv"][1] and O["ts_d_kp_nv"][0] > 0 > O["tl_d_kp_nv"][0]
      and abs(O["tl_d_kp_nv"][0]) < 2 * O["tl_d_kp_nv"][1], "knapsack minus naive changes sign with queue size: clearly on the atlas (equal times), within noise for long OR queues")
claim(all(A["t%s_d_kp_nv" % t][0] > 0 for t in "sml"), "atlas, line counts: knapsack ahead of naive in every size class at the tightest budget")
T["length_conclusion"] = ("How long a list should be is not a constant. It grows with the number of audits that fit and with the length of the queue, and it shrinks as the nudge gets "
    "stronger. A fixed number of recommendations is too many for a short queue, where it covers most of the candidates and steers nothing, and too few for a long one, where a lone "
    "recommendation is lost. The naive rule ignores all three quantities. The knapsack rule sees only the first. The Stackelberg list with the same information chooses the length, and "
    "it is at or ahead of both in every size class in all three runs. The first study contained this result and could not show it: on a flat graph the wrong length costs a few points.")

# ---- method
# check_dp.py output on 5 Dec 2026, run once with P2M_GRAPH=rh and once with P2M_GRAPH=rh/unit (the same count both times).
F["check_dp_n"] = "127,476"
T["check_dp"] = ("The dynamic-programming solver used for queues of 13 to 60 was compared with enumeration on 40 atlas queues of 5 to 10 declarations: "
                 "{{check_dp_n}} of {{check_dp_n}} expert responses identical, with line counts and with equal times.")
T["check_theory"] = ("The numerical checks of Propositions 1 to 3 and of the two list results run on 3,000 random instances and do not involve either graph. They pass, as before.")

# ---- overall effect (atlas with line counts)
for g in DS:
    c0 = ov(g, 0)
    N = NUM[g]
    span = max(N["g_nv_0"], N["g_kp_0"], N["g_pr_0"]) - min(N["g_nv_0"], N["g_kp_0"], N["g_pr_0"])
    N["span_0"], N["span_rel"] = span, 100 * span / N["g_nv_0"]
    F[g + "_span_0"], F[g + "_span_rel"] = "%.0f" % span, pct(100 * span / N["g_nv_0"])
    F[g + "_nrec_kp_all_0"], F[g + "_nrec_nv_all_0"] = "%.1f" % c0["knapsack"]["nrec"], "%.1f" % c0["naive"]["nrec"]
    N["nrec_kp_all_0"], N["nrec_nv_all_0"] = c0["knapsack"]["nrec"], c0["naive"]["nrec"]
    N["same_from"] = next(i for i in range(N["nC"]) if all(max(N["g_nv_%d" % j], N["g_kp_%d" % j], N["g_pr_%d" % j]) - min(N["g_nv_%d" % j], N["g_kp_%d" % j], N["g_pr_%d" % j]) < 1 for j in range(i, N["nC"])))
order_ok = lambda N, i: N["g_kp_%d" % i] >= N["g_nv_%d" % i] - 0.5 and N["g_pr_%d" % i] >= N["g_kp_%d" % i] - 0.5 and N["g_or_%d" % i] > N["g_pr_%d" % i]
claim(all(order_ok(NUM[g], i) for g in ("or", "rh") for i in range(O["nC"])), "line counts: naive <= knapsack <= same-information Stackelberg < Stackelberg at every budget, both graphs (half-point tolerance)")
claim(all(NUM[g]["d_kp_nv_0"][0] > 2 * NUM[g]["d_kp_nv_0"][1] and NUM[g]["d_pr_kp_0"][0] > 3 * NUM[g]["d_pr_kp_0"][1] for g in ("or", "rh")), "tightest budget: both steps of the ranking are reliable on both graphs")
claim(A["span_0"] > O["span_0"] and A["span_rel"] < O["span_rel"], "the three no-expert-knowledge lists are further apart in points on the atlas and closer relative to the gain")
claim(A["nrec_kp_all_0"] > 1.5 * O["nrec_kp_all_0"], "the atlas knapsack list is much longer at the tightest budget")
claim(O["same_from"] <= 5 and A["same_from"] <= 5, "the three lists that do not know the expert coincide within a point from the sixth budget on at the latest")
claim(all(NUM[g]["d_or_pr_0"][0] > NUM[g]["d_pr_nv_0"][0] for g in ("or", "rh")), "knowing the expert adds more than both modeling steps together, on both graphs")
F["or_same_from"], F["rh_same_from"] = str(DS["or"]["C"][O["same_from"]]), str(DS["rh"]["C"][A["same_from"]])
T["effect_title"] = "With line counts the ranking repeats: naive, knapsack, Stackelberg. The gains are larger, and the gaps between the lists are still a few points"
T["overall_title"] = "On the atlas, as on the OR graph, the lists separate only when time is tight, and the full-information optimum stays ahead throughout."
T["overall_caption"] = ("Paired differences at the tightest budget of each graph, in points of gain: knapsack minus naive {{or_d_kp_nv_0_s}} on the OR graph and {{rh_d_kp_nv_0_s}} on "
    "the atlas; same-information Stackelberg minus knapsack {{or_d_pr_kp_0_s}} and {{rh_d_pr_kp_0_s}}; full-information minus same-information {{or_d_or_pr_0_s}} and "
    "{{rh_d_or_pr_0_s}}. Standard errors treat queues as independent. The three lists that do not know the expert are within a point of each other from {{or_same_from}} lines on "
    "(OR graph) and from {{rh_same_from}} lines on (atlas).")
claim(all(A["t%s_kp" % t] >= A["t%s_nv" % t] - 0.5 and A["t%s_pr" % t] >= A["t%s_kp" % t] - 0.5 and A["t%s_or" % t] > A["t%s_pr" % t] for t in "sml"),
      "atlas, line counts: the ranking holds in each size class at the tightest budget")
SC = DS["rh"]["scen"]
scen_rows = {sc: [SC["%s|%d" % (sc, DS["rh"]["C"][i])] for i in (0, 2, 5) if "%s|%d" % (sc, DS["rh"]["C"][i]) in SC] for sc in ("independent", "favor_hubs", "avoid_hubs", "goal_first")}
n_sc = sum(len(v) for v in scen_rows.values())
ok_sc = sum(c["knapsack"]["gain_pct"] >= c["naive"]["gain_pct"] - 0.5 and c["prior"]["gain_pct"] >= c["knapsack"]["gain_pct"] - 0.5 and c["oracle"]["gain_pct"] > c["prior"]["gain_pct"]
            for v in scen_rows.values() for c in v)
F["scen_n"], F["scen_ok"] = str(n_sc), str(ok_sc)
T["scen_all"] = "all {{scen_n}}" if ok_sc == n_sc else "{{scen_ok}} of the {{scen_n}}"
T["effect_text"] = ("<p>The order of the first study holds on the atlas at every budget and in each size class: {{rh_g_nv_0}} (naive), {{rh_g_kp_0}} (knapsack), {{rh_g_pr_0}} "
    "(Stackelberg, same information) and {{rh_g_or_0}} (Stackelberg) at the tightest budget, against {{or_g_nv_0}}, {{or_g_kp_0}}, {{or_g_pr_0}} and {{or_g_or_0}} on the OR graph. "
    "It holds in {{scen_all}} rows of the table above, under four assumptions about what experts prefer.</p>"
    "<p>We expected a steeper graph to pull the models apart. In points it does: the three lists that do not know the expert span {{rh_span_0}} points at the tightest budget, "
    "against {{or_span_0}} on the OR graph. Relative to the gain it does not: {{rh_span_rel}} of the naive gain, against {{or_span_rel}}. The gains are {{gain_ratio_lo}} to "
    "{{gain_ratio_hi}} times the OR gains because any sensible list points at a few very valuable definitions. The lists stay close to each other because atlas declarations are short: "
    "most of the naive list fits even a tight budget, so the knapsack list is nearly the naive list, with {{rh_nrec_kp_all_0}} recommendations per session against "
    "{{rh_nrec_nv_all_0}}. On the OR graph it was {{or_nrec_kp_all_0}} against {{or_nrec_nv_all_0}}.</p>"
    "<p>Knowing the individual expert is again the largest step: {{rh_d_or_pr_0}} points at the tightest budget, more than the two modeling steps together ({{rh_d_pr_nv_0}}).</p>")
T["effect_conclusion"] = ("Confirmed for line counts. With audit time measured as in the first study, its ranking repeats at every budget and in every size class: naive, knapsack, "
    "Stackelberg with the same information, Stackelberg. The gains are larger because value is steep. The gaps between the lists are not larger relative to the gain, because short "
    "declarations leave the two simple lists nearly the same. Most of the Stackelberg advantage is still information. The next section shows that the middle of this ranking, "
    "knapsack above naive, depends on the measure of time.")
F.update(sc_effect_cls="ok", sc_effect_v="Confirmed for line counts")

# ---- scorecard
claim(all(abs(NUM[g]["g_nv_8"] - NUM[g]["g_pr_8"]) < 0.5 and NUM[g]["sh_kp_ord"] > 99.5 for g in ("or", "rh")), "both corner cases are visible in the results of both graphs")
T["sc1_or"] = ("Proved for any graph. With slack time the naive list equals the same-information optimum ({{or_g_nv_8}} and {{or_g_pr_8}} at {{or_C8}} lines). "
               "Under an order, at the tightest budget, the knapsack list takes {{or_sh_kp_ord}} of the best gain.")
T["sc1_rh"] = "The same, as it must be: {{rh_g_nv_8}} and {{rh_g_pr_8}} at {{rh_C8}} lines; {{rh_sh_kp_ord}} under an order."
F.update(sc1_cls="ok", sc1_v="Confirmed")
T["sc2_or"] = ("Naive: the top theorem is audited in {{or_top1_k1}} of sessions alone and {{or_top1_k6}} as one of six. Knapsack: behind the naive list under the weakest nudge "
               "({{or_sh_kp_025}} of the best gain against {{or_sh_nv_025}}).")
T["sc2_rh"] = ("Naive: {{rh_top1_k1}} alone and {{rh_top1_k6}} as one of six. Knapsack: ahead of the naive list under the weakest nudge with line counts ({{rh_sh_kp_025}} against "
               "{{rh_sh_nv_025}}), behind with equal times ({{eq_sh_kp_025}} against {{eq_sh_nv_025}}).")
F.update(sc2_cls="part", sc2_v="Partly")
T["sc3_or"] = "Under a full calendar the naive list delivers {{or_deliver_nv_2}} of the value it promises and the knapsack list {{or_deliver_kp_2}}."
T["sc3_rh"] = "{{rh_deliver_nv_2}} and {{rh_deliver_kp_2}}. With equal times, {{eq_deliver_nv_2}} and {{eq_deliver_kp_2}}."
claim(E["deliver_kp_2"] < 45, "equal times: the knapsack list delivers under half of its promise")
F.update(sc3_cls="ok", sc3_v="Confirmed")
T["sc4_or"] = ("Under a full calendar it makes {{or_nrec_or_2}} recommendations per session against the naive list's {{or_nrec_nv_2}}. {{or_eff_or_2}} bring in a new audit, "
               "against {{or_eff_nv_2}}. {{or_prot_2}} protect a planned audit.")
T["sc4_rh"] = ("{{rh_nrec_or_2}} against {{rh_nrec_nv_2}}. {{rh_eff_or_2}} bring in a new audit, against {{rh_eff_nv_2}}. {{rh_prot_2}} protect a planned audit. "
               "The atlas list is longer because more fits: at this budget an unguided expert completes {{rh_aud_2}} audits per session, against {{or_aud_2}}.")
F.update(sc4_cls="ok", sc4_v="Confirmed")
T["sc5_or"] = ("{{or_g_nv_0}}, {{or_g_kp_0}}, {{or_g_pr_0}} (Stackelberg, same information) and {{or_g_or_0}} (Stackelberg) at the tightest budget. "
               "Knapsack ahead of naive by {{or_d_kp_nv_0}} points.")
T["sc5_rh"] = ("With line counts: {{rh_g_nv_0}}, {{rh_g_kp_0}}, {{rh_g_pr_0}} and {{rh_g_or_0}}; knapsack ahead by {{rh_d_kp_nv_0}}. "
               "With equal times: {{eq_g_nv_0}}, {{eq_g_kp_0}}, {{eq_g_pr_0}} and {{eq_g_or_0}}; knapsack behind by {{eq_d_kp_nv_0}}.")
F.update(sc5_cls="part", sc5_v="Partly")

# ---- short answer
T["answer"] = ("<p><b>It mostly double-confirms.</b> Run with the first study's measure of audit time, line counts, the atlas network repeats its results: the same ranking of the three "
    "models at every budget, the same gap between what a list promises and what it delivers, the same coin-flip swaps, and the same conclusion that most of the Stackelberg "
    "advantage is information. Every list gains {{gain_ratio_lo}} to {{gain_ratio_hi}} times as much as on the OR graph, because value inside an atlas queue is steep where an OR "
    "queue is flat.</p>"
    "<p><b>Two results do not repeat as stated</b>, and both concern the knapsack list against the naive list. With line counts the atlas knapsack list does not fall behind under a "
    "weak nudge. With equal audit times it falls behind at the tightest budget, by {{eq_d_kp_nv_0}} points.</p>"
    "<p><b>The clearer insight</b> explains both. The two simple lists differ mostly in length, and the right length is not a constant. In all three runs it grows with the queue: "
    "{{eq_best}} recommendations from the shortest queues to the longest, with equal times. A list of three is too long for a short queue and a list of one is too short for a long "
    "one. The same pattern is in the OR results, where it was worth a few points and went unreported.</p>")

# ---- verdict
for g in DS:
    NUM[g]["worse_d1"] = max(100 * ov(g, i)["naive"]["worse"] for i in range(NUM[g]["nC"]))
    F[g + "_worse_d1"] = pct(NUM[g]["worse_d1"], 1)
claim(O["worse_d1"] < 1 and A["worse_d1"] < 1 and E["worse_d1"] == 0, "the naive list lowers audited value in under 1% of sessions at any budget; never with equal times")
big_roots = [len(GI["missions"][r]["items"]) for r in GI["summary"]["roots"]]
claim(min(big_roots) > 60, "the queues of the headline theorems are larger than 60 and are left out")
F["n_examples"] = "three"          # find_example.py, 5 Dec 2026: 3 qualifying sessions with P2M_GRAPH=rh, none with P2M_GRAPH=rh/unit
T["verdict_title"] = "The second graph confirms the framework and narrows one claim"
T["verdict_confirmed"] = (
    "<li><b>The list competes with itself.</b> The top entry is audited in {{or_top1_k1}} of sessions alone and {{or_top1_k6}} as one of six on the OR graph; {{rh_top1_k1}} and "
    "{{rh_top1_k6}} on the atlas; {{eq_top1_k1}} and {{eq_top1_k6}} with equal times.</li>"
    "<li><b>Promise and delivery.</b> Under a full calendar the simple lists deliver {{or_deliver_nv_2}} and {{or_deliver_kp_2}} of the value they promise on the OR graph, "
    "{{rh_deliver_nv_2}} and {{rh_deliver_kp_2}} on the atlas.</li>"
    "<li><b>An unaimed swap is a coin flip</b>, also where values are far from equal.</li>"
    "<li><b>The Stackelberg list with the same information is never behind.</b> It is ahead of the better simple list, or within half a point, in {{or_prior_ge}} of {{or_cells}} "
    "cells on the OR graph, {{rh_prior_ge}} of {{rh_cells}} on the atlas, and {{eq_prior_ge}} of {{eq_cells}} with equal times.</li>"
    "<li><b>Most of the advantage is information.</b> Knowing the expert adds {{or_d_or_pr_0}} points on the OR graph and {{rh_d_or_pr_0}} on the atlas at the tightest budget. "
    "The expert's plan recovers {{or_plan_closes_7}} and {{rh_plan_closes_7}} of that when time is slack, and little when it is tight.</li>"
    "<li><b>Lists rarely make a session worse:</b> the naive list lowers audited value in at most {{or_worse_d1}} of sessions on the OR graph and {{rh_worse_d1}} on the atlas "
    "(<var>δ</var> = 1, any budget), and in none with equal times, as proved.</li>")
T["verdict_clearer"] = (
    "<li><b>Length is the lever.</b> Best length by queue size, short to long: {{or_best}} on the OR graph, {{rh_best}} on the atlas with line counts, {{eq_best}} with equal times. "
    "The cap of three leaves {{rh_cap_loss}} of the best list's gain unused in the longest atlas queues with line counts and {{eq_cap_loss}} with equal times.</li>"
    "<li><b>Naive against knapsack is a comparison of lengths.</b> With equal times the knapsack list is ahead by {{eq_ts_d_kp_nv}} points in queues of 2 to 5 and behind by "
    "{{eq_tl_d_kp_nv}} in queues of 13 to 60. On the OR graph the same differences were {{or_ts_d_kp_nv_s}} and {{or_tl_d_kp_nv_s}}.</li>"
    "<li><b>The coin flip did not come from flat values.</b> {{or_swap_flat_0}} of OR swaps were value-neutral. On the atlas {{rh_swap_flat_0}} are, and swaps that raise and "
    "lower value are still balanced.</li>"
    "<li><b>Gains are large where value is steep.</b> {{gain_ratio_lo}} to {{gain_ratio_hi}} times the OR gains for every list. The first study's “about a third” was a property "
    "of the OR graph.</li>")
T["verdict_changed"] = (
    "<li><b>“Knapsack beats naive” is not a general ranking.</b> It holds with line counts on both graphs. With equal times and a tight budget it reverses: {{eq_g_kp_0}} "
    "against {{eq_g_nv_0}}.</li>"
    "<li><b>The knapsack's shortfall under a weak nudge</b> appears on the OR graph and with equal times. It does not appear with line counts on the atlas, where its list is nearly as "
    "long as the naive list.</li>"
    "<li><b>The best list is not always short.</b> With line counts it has {{rh_peaks}} entries on the atlas (weakest nudge to strongest), because more than one audit fits the "
    "tightest budget: {{rh_aud_0}} for an unguided expert, against {{or_aud_0}} on the OR graph.</li>"
    "<li><b>A steeper graph did not pull the models further apart</b> relative to the gain: the three lists that do not know the expert span {{rh_span_rel}} of the naive gain, "
    "against {{or_span_rel}} on the OR graph.</li>"
    "<li><b>The worked example has almost no counterpart.</b> The first study showed a session in which both simple lists lowered audited value. The same search finds "
    "{{n_examples}} such sessions on the atlas with line counts and none with equal times.</li>")
T["verdict_weak"] = (
    "<li><b>Expert behavior is simulated on both graphs.</b> A second graph tests whether the results depend on the graph. It does not test the model of the expert.</li>"
    "<li><b>The length result belongs to the model.</b> A simulated expert weighs every candidate in the queue, so a long queue dilutes a lone recommendation. A real expert facing "
    "sixty candidates may look only at the recommended ones, which would make a lone recommendation stronger there, not weaker.</li>"
    "<li><b>Neither measure of audit time is right.</b> A declaration's line count includes its proof, which Lean has already checked. Equal times ignores length altogether. "
    "The comparison of the two simple lists changes sign between the two.</li>"
    "<li><b>The queues are constructed, and they overlap.</b> The atlas has no missions. A queue is a declaration and everything under it, so queues share declarations, and the "
    "{{cone_gt60}} largest, the headline theorems' among them, are left out. Standard errors treat the {{queues}} queues as independent and are too small.</li>"
    "<li><b>PageRank is a doubtful measure of value on a proof graph.</b> It sends auditors to shared definitions and gives the headline theorems the lowest value in the network. "
    "Both studies take PageRank as given.</li>")
T["verdict_todo"] = (
    "<li><b>For Tuesday:</b> present this as a replication. One slide, the scorecard. One sentence: the framework held on a second graph of a different kind, and one claim had to be "
    "narrowed.</li>"
    "<li><b>Change one sentence of the first report.</b> “The ranking is naive, knapsack, Stackelberg” should read: which simple list is better depends on the queue and on how time "
    "is measured, and the Stackelberg list with the same information is never behind either.</li>"
    "<li><b>Let the number of recommendations depend on the queue.</b> Both studies capped the list at three. A cap that grows with the queue is the cheapest change these results "
    "suggest, and it needs no model of the individual expert.</li>"
    "<li><b>Add list length to the planned experiment.</b> One, three and five recommendations on short and long queues would test the length result directly, and would show whether "
    "a long queue dilutes a real expert's attention or concentrates it on the list.</li>")

# ---- the threshold sweep against the exact optimum (../sweep/)
import sys
sys.path.insert(0, str(root))
from sweep.section import section as sweep_section
F.update(sweep_section(["or", "rh", "eq"]))

# ---- reading guide: what the numbers mean, figure by figure
for g in ("or", "rh"):
    d = DS[g]; sg = d["single"]["1|%d|all" % d["C"][0]]; sw = sg["swap_up"] + sg["swap_down"] + sg["swap_flat"]
    F[g + "_rd_ignored"] = pct(100 * sg["ignored"] / sg["n"]); F[g + "_rd_anyway"] = pct(100 * sg["anyway"] / sg["n"])
    F[g + "_rd_changes"] = pct(100 * (sg["add"] + sw) / sg["n"]); F[g + "_rd_add"] = pct(100 * sg["add"] / (sg["add"] + sw))
    c = d["overall"]["1|all|3|%d|full" % d["C"][2]]; nv, orc = c["naive"], c["oracle"]
    F[g + "_rd_promised"] = "%.2f" % nv["promised"]; F[g + "_rd_net"] = "%.2f" % nv["net"]
    F[g + "_rd_p_ignored"] = pct(100 * nv["ignored_u"] / nv["promised"]); F[g + "_rd_p_anyway"] = pct(100 * nv["anyway"] / nv["promised"])
    F[g + "_rd_p_cancel"] = pct(100 * max(0, nv["displaced"] - nv["new_unrec"]) / nv["promised"])
    for tag, x in (("nv", nv), ("or", orc)):
        F["%s_rd_new_%s" % (g, tag)] = "%.2f" % x["n_rec_new"]; F["%s_rd_any_%s" % (g, tag)] = "%.2f" % x["n_rec_anyway"]; F["%s_rd_ign_%s" % (g, tag)] = "%.2f" % x["n_rec_ignored"]
    F[g + "_rd_C0"] = str(d["C"][0]); F[g + "_rd_C2"] = str(d["C"][2])
sg = DS["or"]["single"]["1|%d|all" % DS["or"]["C"][0]]
claim(sg["ignored"] / sg["n"] > 0.5 and abs(sg["add"] + sg["swap_up"] + sg["swap_down"] + sg["swap_flat"] + sg["ignored"] + sg["anyway"] - sg["n"]) <= sg.get("multi", 0) + 1,
      "reading guide: most lone recommendations are not taken up at the tightest budget, and the outcomes add up")
claim(O["g_nv_0"] < O["g_kp_0"] < O["g_pr_0"] < O["g_or_0"], "reading guide: the OR ladder at the tightest budget is increasing")

T["read_model"] = (
    "<p>The expert has a queue of candidates, a time budget, and their own priorities. They choose a <b>set</b> of audits, as many as fit their time, not a single one. "
    "At the tightest budget an unguided expert completes {{or_aud_0}} audits per session on the OR graph and {{rh_aud_0}} on the atlas; at the slackest, nearly everything they want.</p>"
    "<p>A recommendation adds a bonus <var>δ</var> to how much the expert wants one candidate. The expert then chooses their set again. For a recommended candidate one of three things happens:</p>"
    "<ul><li><b>It is added.</b> The expert had time left, so it goes in on top of what they planned.</li>"
    "<li><b>It is swapped in.</b> The calendar was full, so it goes in and one or more planned audits come out. The value of the recommendation is what came in minus what went out.</li>"
    "<li><b>Nothing changes.</b> The expert does not take it up, or was going to audit it anyway.</li></ul>"
    "<p>The platform is scored on the total PageRank of the audits completed. PageRank measures how much of the graph rests on a statement.</p>")
T["read_extremes"] = (
    "<p><b>Naive is exactly right when time is free.</b> If the expert has time for everything, nothing is ever pushed out. Every recommendation can only add, so the best list is "
    "simply the most valuable candidates. That is the naive list.</p>"
    "<p><b>Knapsack is exactly right when a recommendation is an order.</b> “An order” is the limit of a very large bonus: the expert audits every recommended candidate that fits, "
    "before anything of their own. The platform is then filling the expert's calendar itself, so the best list is the most valuable set that fits the time. That is the knapsack list "
    "(provided that set has no more entries than the list may have).</p>"
    "<p>Real sessions are in between: time is limited, and a recommendation is a nudge the expert can decline. The Stackelberg list is the one computed for that middle case.</p>")
T["read_terms"] = (
    "<dl class=\"terms\">"
    "<dt>Gain</dt><dd>The percent increase in audited PageRank compared with showing no list. At the tightest budget on the OR graph the four lists gain {{or_g_nv_0}}, {{or_g_kp_0}}, "
    "{{or_g_pr_0}} and {{or_g_or_0}}. Higher is better. Zero means the list changed nothing.</dd>"
    "<dt>Points</dt><dd>A difference between two gains. Knapsack {{or_g_kp_0}} against naive {{or_g_nv_0}} is a difference of {{or_d_kp_nv_0}} points. Compare it with the gain itself: "
    "a few points on a gain of thirty is small.</dd>"
    "<dt>±</dt><dd>The standard error of a difference, from giving the same simulated experts both lists. A difference several times its standard error is real "
    "({{or_d_pr_kp_0}} is). One about as large as its standard error is noise (−1.3 ± 1.8 is).</dd>"
    "<dt>Tight and slack budgets</dt><dd>Nine time budgets per graph. At the tightest the expert's calendar is full in {{or_full_0}} of sessions; at the slackest in {{or_full_8}}. "
    "“Full” means the expert wants to audit more than they have time for, so any new audit pushes one out.</dd>"
    "<dt>Strength <var>δ</var></dt><dd>How much a recommendation adds to the expert's own priority for a candidate. 0.25 is a weak nudge, 4 a strong one, and “order” is the limit "
    "where the expert always complies.</dd>"
    "<dt>Promise and delivery</dt><dd>The promise is the PageRank of what a list recommends. The delivery is how much audited PageRank actually rises. Delivery as a share of the "
    "promise would be 100% if every recommendation were a new audit that pushed nothing out.</dd>"
    "<dt>Same information, and knowing the expert</dt><dd>“Stackelberg, same information” knows what the knapsack knows: the queue, the time budget, and how experts respond on average. "
    "“Stackelberg” with no qualifier knows this expert's priorities. Nobody has that in practice; it is the ceiling.</dd>"
    "</dl>")
T["rd_top1"] = ("Follow one line from left to right. At 1 the queue's most valuable candidate is the only recommendation; further right it shares the list with more entries. "
    "A line that falls means the other entries are taking the expert's time away from the best one. On the OR graph it falls from {{or_top1_k1}} to {{or_top1_k6}}. "
    "A flat line (the slack budgets) means there is time for all of them, so nothing competes.")
T["rd_cross"] = ("100% is the gain of the best possible list for each expert. A line near 100% leaves nothing on the table. Left is a weak nudge, right is an order. "
    "The knapsack line reaches 100% at the right end: that is the proved extreme. Where the orange line is above the purple one, the naive list is doing better than the knapsack list.")
T["rd_promise"] = ("Each bar is everything a list recommended, as PageRank, split by what became of it. Only the blue part is gain. On the OR graph the naive list recommends "
    "{{or_rd_promised}} PageRank per session: {{or_rd_p_ignored}} is not audited, {{or_rd_p_anyway}} would have been audited without the list, {{or_rd_p_cancel}} is cancelled by "
    "the audits the expert dropped to make room, and {{or_deliver_nv_2}} is real gain (+{{or_rd_net}}). A short blue part means the list looks far better on paper than it is.")
T["rd_single"] = ("Here every candidate of every queue is recommended alone, once, and we record what the expert does. In the top row (tightest budget) on the OR graph "
    "{{or_rd_ignored}} of recommendations are not taken up and {{or_rd_anyway}} land on an audit that was already planned. The remaining {{or_rd_changes}} change something, "
    "and only {{or_rd_add}} of those add an audit in free time; the rest are swaps. Compare the light blue and the red segment: swaps that raise value and swaps that lower it are "
    "about the same size. These are all candidates, not only the high-PageRank ones a real list would choose, which is what “unaimed” means. Going down the rows time gets slacker, "
    "and the dark blue segment (pure additions) takes over.")
T["rd_recs"] = ("Each bar is the recommendations one list makes in a session, counted, not weighted. On the OR graph the naive list makes {{or_nrec_nv_2}}: {{or_rd_new_nv}} bring in "
    "a new audit, {{or_rd_any_nv}} land on an audit already planned, {{or_rd_ign_nv}} are not taken up. The Stackelberg list makes {{or_nrec_or_2}}, and {{or_rd_new_or}} of them "
    "bring in a new audit. A short bar that is nearly all blue is a list that recommends little and wastes almost nothing.")
T["rd_maps"] = ("Each cell is a difference between two lists in points of gain, for one strength of the nudge (row) and one time budget (column, tight on the left). "
    "A darker cell is a larger difference; 0 means the two lists do equally well. In the first panel the bottom-left corner (an order, tight time) is where the knapsack list is "
    "furthest ahead of the naive list, and the right-hand columns (slack time) are 0 because both lists equal the best one there. A negative cell at the top left of the OR panel "
    "is the knapsack list behind the naive list under a weak nudge. The third panel is darkest: knowing the expert adds more than either model.")
T["rd_ladder"] = ("Read each group from top to bottom as a ladder: each bar adds one thing the platform knows. The step from the knapsack to “same information” is what "
    "modeling the expert's response adds. The step to “sees the plan” is what the cheapest piece of information adds. The last step is the rest of what there is to know. "
    "When time is tight the plan bar is no longer than the one above it; when time is slack it covers most of the remaining distance.")
T["rd_overall"] = ("Left is the tightest budget, right the slackest. The vertical distance between two lines is their difference in points. The three lists that do not know "
    "the expert are bunched together and merge as time gets slack, because with free time they all recommend the same thing. The green line stays well above them at every budget: "
    "that distance is what knowing the individual expert is worth.")
T["rd_size"] = ("Read one row at a time and compare the three gain columns. With equal audit times in queues of 2 to 5, a list of 1 gains {{eq_sz0_g1}} and a list of 3 only "
    "{{eq_sz0_g3}}: three recommendations cover most of a short queue, so they steer little. In queues of 25 to 60 it is the other way round: {{eq_sz3_g1}} for a list of 1, "
    "{{eq_sz3_g3}} for a list of 3, and {{eq_sz3_gbest}} at the best length of {{eq_sz3_peak}}, because a lone recommendation is audited in only {{eq_sz3_take}} of sessions there. "
    "With time for one audit the knapsack list is the list of 1 and the naive list is the list of 3, so these rows are also the comparison of the two simple lists.")
claim(SZ["eq"][0]["g1"] > SZ["eq"][0]["g3"] and SZ["eq"][3]["g3"] > SZ["eq"][3]["g1"] and SZ["eq"][3]["gbest"] >= SZ["eq"][3]["g3"], "reading guide: list of 1 wins in short queues and loses in long ones (equal times)")

# ---- every judgment above must hold
failed = [what for ok, what in CLAIMS if not ok]
print("%d of %d claims hold" % (len(CLAIMS) - len(failed), len(CLAIMS)))
for what in failed:
    print("FAILED CLAIM:", what)
if failed and not os.environ.get("P2M_DRAFT"):
    raise AssertionError("the text makes claims the results do not support")
