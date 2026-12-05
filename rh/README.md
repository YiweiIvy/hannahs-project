# The same study on a second graph

The first study (`../report/index.html`) compared the naive, knapsack and Stackelberg recommenders on Prove2Me's
OR Formalization Drive. This folder repeats every run of that study with one thing changed: the graph. The OR graph
is replaced by the dependency network of the [Riemann Hypothesis Atlas](https://yiweiivy.github.io/riemann-hypothesis-atlas/),
639 declarations and 3,129 references of one proposed Lean proof.

Only the network is used: which declaration references which, and how many source lines each one spans. Nothing
else the atlas shows enters, and nothing here bears on whether the proof is correct. Expert behavior is simulated,
exactly as in the first study.

## Read the report

Open `report/index.html` in a browser. It shows the first study's figures for both graphs side by side and says,
finding by finding, what the second graph confirms, what it makes clearer, and what it does not confirm.

## Everything from this run is in this folder

Inputs, raw results, summaries, logs, the report and the scripts that are specific to the second graph are all here.
The first study's own files (`../results/`, `../report_data.json`, `../report/index.html`) were not touched by this
run. The only things outside this folder are the edits that let the first study's scripts (`../engine.py`,
`../run_all.py`, `../aggregate.py`, `../check_dp.py`, `../find_example.py`, `../run_everything.sh`) read the graph
named by `P2M_GRAPH`, and two optional settings added to `../report/charts.js`.

## What had to change

- **Queues.** The atlas has no missions. Every declaration is taken as a goal; its queue is the declaration and
  everything it rests on. As in the first study, queues of 2 to 60 candidates are kept: 298 of them.
- **Budgets.** Atlas declarations are much shorter than OR statements, so the same line budgets would mean different
  things. The nine atlas budgets are the ones at which an unguided expert's calendar is full about as often as at
  the nine OR budgets. They are in `data/profile.json`.
- **A second profile, `unit/`.** Line counts are a weak measure of audit time here (more than half of the declarations are
  one or two lines). `unit/` runs the whole pipeline again with every declaration taking one unit of time.

## Reproduce

The code is the first study's, in the parent folder. The environment variable `P2M_GRAPH` chooses the graph; without
it everything runs on the OR graph as before.

```sh
python3 -I rh/build_input.py rh/source/lean-index.json rh/data                      # graph, PageRank, queues
python3 -I rh/build_input.py rh/source/lean-index.json rh/unit/data --equal-times
P2M_GRAPH=rh ./run_everything.sh           # run from the parent folder; writes rh/results and rh/report_data.json
P2M_GRAPH=rh/unit ./run_everything.sh      # the same with equal audit times
python3 rh/report/build.py                 # writes rh/report/index.html
```

`build_input.py` does not write `profile.json`; the two profiles are part of the repository.

## Layout

| Path | What it is |
|---|---|
| `source/lean-index.json` | The atlas's dependency index, as downloaded (dependency data: James Shore, v0.2, CC0) |
| `build_input.py` | Turns the index into the input format of the first study: PageRank, line counts, queues |
| `data/` | Graph input with line counts as audit time, and the budget profile |
| `unit/` | The same with equal audit times: its own `data/`, `results/` and `report_data.json` |
| `results/`, `report_data.json` | Raw results and their summary, made by the parent folder's scripts |
| `report/` | `build.py` and `text.py` (every number and judgment in the page), template, figures, and the page |
| `results/run.log`, `results/check_dp.log` | Log of the run, and the cross-check of the two exact solvers (same two files under `unit/results/`) |
| `compare.py`, `comparison.txt` | Every headline number of the three runs side by side as plain text (OR graph, atlas with line counts, atlas with equal times) |

## What is real and what is simulated

- **Real:** the dependency network, PageRank on it, the queues, and declaration lengths.
- **Simulated:** expert priorities, the strength of a recommendation, and time budgets. The atlas has no review
  records. Every percentage in the report depends on these assumptions.
