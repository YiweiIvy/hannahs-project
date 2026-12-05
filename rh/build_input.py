"""Turn the Riemann Hypothesis Atlas dependency network into the two input files of the main study.

Input  (argument 1): lean-index.json from https://yiweiivy.github.io/riemann-hypothesis-atlas/data/
                     (dependency data: James Shore v0.2, CC0-1.0; 639 declarations, 3,129 references).
Output (argument 2): a folder that receives graph_input.json and statement_lines.json, in the format
                     engine.py reads for the Prove2Me OR graph.

Only the dependency network is used: which declaration references which, and where each declaration
sits in the source. Nothing else from the atlas enters.

Standard library only. Run it as
    python3 -I build_input.py source/lean-index.json data
    python3 -I build_input.py source/lean-index.json unit/data --equal-times
The input file is treated as data: nothing in it is executed.

Definitions (the same as in the main study wherever the data allow)
  value U      PageRank on the 639-declaration network, a declaration voting for what it references,
               damping 0.85, scaled to mean 1.
  audit time   length of the declaration in source lines (endLine - line + 1); with --equal-times, 1.
  queue        one declaration (the goal) and everything it rests on inside the network. The main
               study's mission queues are a goal and its candidate pool; this is the same object.
               The runs keep queues with 2 to 60 declarations, as the main study does.
"""
import json, os, sys

DAMP, TOL = 0.85, 1e-13


def pagerank(deps, n):
    p = [1.0 / n] * n
    for it in range(1000):
        new = [0.0] * n
        dangling = 0.0
        for i in range(n):
            if deps[i]:
                share = p[i] / len(deps[i])
                for j in deps[i]:
                    new[j] += share
            else:
                dangling += p[i]
        new = [(1 - DAMP) / n + DAMP * (x + dangling / n) for x in new]
        err = sum(abs(a - b) for a, b in zip(new, p))
        p = new
        if err < TOL:
            break
    return [x * n for x in p], it + 1


def main():
    src, dst = sys.argv[1], sys.argv[2]
    equal = "--equal-times" in sys.argv[3:]
    d = json.load(open(src, encoding="utf-8"))
    N = d["nodes"]
    ix = {nd["id"]: i for i, nd in enumerate(N)}
    n = len(N)
    deps = []
    for nd in N:
        seen, dl = set(), []
        for name in nd["deps"]:
            j = ix[name]
            if j not in seen and j != ix[nd["id"]]:
                seen.add(j); dl.append(j)
        deps.append(dl)
    U, iters = pagerank(deps, n)
    indeg = [0] * n
    for i in range(n):
        for j in deps[i]:
            indeg[j] += 1

    def cone(i):
        seen, stack = set(), [i]
        while stack:
            a = stack.pop()
            if a not in seen:
                seen.add(a); stack.extend(deps[a])
        return seen

    cones = [cone(i) for i in range(n)]
    length = [int(nd["endLine"]) - int(nd["line"]) + 1 for nd in N]
    items = {str(i): {"id": str(nd["id"]), "name": str(nd["id"]), "title": "", "kind": str(nd["kind"]),
                      "lines": length[i], "referenced_by": indeg[i], "references": len(deps[i]),
                      "rests_on": len(cones[i]) - 1, "U": U[i]}
             for i, nd in enumerate(N)}
    missions = [{"id": str(N[i]["id"]), "name": str(N[i]["id"]), "goal": i, "items": sorted(cones[i])} for i in range(n)]
    sizes = [len(m["items"]) for m in missions]
    summary = {"pr_head": str(d["meta"].get("sourceCommit", "")), "graph_nodes_total": n,
               "edges_total": sum(map(len, deps)), "eligible_missions": len(missions),
               "at_least_two": sum(s >= 2 for s in sizes), "distinct_eligible_in_pools": n,
               "pagerank_iterations": iters, "damping": DAMP, "equal_times": equal,
               "source": "https://yiweiivy.github.io/riemann-hypothesis-atlas/data/lean-index.json",
               "upstream": str(d["meta"].get("upstream", "")), "license": str(d["meta"].get("license", "")),
               "corpus_declarations": int(d["meta"].get("usedProjectDeclarations", 0)),
               "corpus_lines": int(d["meta"].get("projectSourceLines", 0)),
               "roots": [ix[r] for r in d["roots"]]}
    os.makedirs(dst, exist_ok=True)
    json.dump({"summary": summary, "items": items, "missions": missions, "deps": deps},
              open(os.path.join(dst, "graph_input.json"), "w", encoding="utf-8"))
    json.dump({str(nd["id"]): (1 if equal else length[i]) for i, nd in enumerate(N)},
              open(os.path.join(dst, "statement_lines.json"), "w", encoding="utf-8"))
    used = sorted(s for s in sizes if 2 <= s <= 60)
    print("declarations %d, references %d, PageRank iterations %d%s" % (n, summary["edges_total"], iters, ", equal audit times" if equal else ""))
    print("queues with 2 to 60 declarations: %d (2-5: %d, 6-12: %d, 13-60: %d), median size %d; larger than 60: %d" % (
        len(used), sum(s <= 5 for s in used), sum(6 <= s <= 12 for s in used), sum(s >= 13 for s in used),
        used[len(used) // 2], sum(s > 60 for s in sizes)))


if __name__ == "__main__":
    main()
