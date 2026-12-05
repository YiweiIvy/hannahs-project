# Hannah's Project

**What does a recommendation displace?** Three models of an expert's time, tested on Prove2Me's formalization graph.
Course project by Shuze Chen and Yiwei Yu.

On Prove2Me, AI agents formalize mathematics in Lean 4 and human experts audit whether each formal statement says
what the paper meant. The platform recommends which statements to audit. This project compares three ways of
choosing that list:

| Model | What it assumes a recommendation displaces |
|---|---|
| Naive | Nothing: show the K highest-PageRank theorems |
| Knapsack | Everything: show the most valuable set that fits the expert's time |
| Stackelberg | Whatever the expert chooses to drop: the expert re-plans after seeing the list |

The naive and knapsack lists are exact corner cases of the Stackelberg model (unlimited time, and a recommendation
that cannot be refused).

## Read the report

Open `report/index.html` in a browser. It is one self-contained page with the findings, figures, method and setup.

## Companion study: the same study on a second graph

`rh/` repeats every run of this study with the OR graph replaced by the dependency network of the
[Riemann Hypothesis Atlas](https://yiweiivy.github.io/riemann-hypothesis-atlas/), 639 declarations of one proposed
Lean proof. Its report, `rh/report/index.html`, says which findings the second graph confirms and which it changes;
`rh/README.md` explains the folder. It uses only the network, says nothing about whether that proof is correct, and
its expert behavior is simulated like everything here. The scripts in this folder run on either graph:
`P2M_GRAPH=rh ./run_everything.sh` selects the atlas, and without the variable they run on the OR graph.

## A fast algorithm, checked against the exact answer

`sweep/` implements the threshold sweep, a fast way to compute the Stackelberg list (at most 2n + 1 knapsacks instead
of every list), and scores it against the exact optimum on the same queues and simulated experts. With equal audit
times it is exact; with line counts it gives up part of the gain, most when time is tight. Both reports have a
section on it, and `sweep/README.md` explains the folder.

## What is real and what is simulated

- **Real:** the dependency graph of the OR Formalization Drive after the PR #5 cleanup (56,618 nodes, 110,372 links),
  PageRank on it, the mission review queues, and Lean statement line counts (used as audit time).
- **Simulated:** expert priorities, the strength of a recommendation, and time budgets. No expert behavior has been
  observed. Every percentage in the report depends on these assumptions.

## Reproduce

```sh
pip install -r requirements.txt
./run_everything.sh        # about 1 hour on 9 cores; writes results/, report_data.json and report/index.html
```

To rebuild only the report from the result files already in `results/`:

```sh
python3 aggregate.py && python3 report/build.py
```

Checks: `check_dp.py` (the two exact solvers agree), `check_theory.py` (Propositions 1 and 2 and the list results),
`check_protection.py` (Proposition 3).

## Layout

| Path | What it is |
|---|---|
| `engine.py` | The model: queues, simulated experts, exact expert response by enumeration |
| `run_all.py` | All lists on all queues (enumeration up to 12 theorems, dynamic programming up to 60) |
| `run_lists.py` | List-length study |
| `run_plan.py` | Stackelberg list that sees the expert's plan but not their priorities |
| `aggregate.py` | Turns `results/` into `report_data.json` |
| `report/` | Page template, charts, text, and `build.py`, which fills every number in the page from the data |
| `data/` | Inputs (see below) |
| `results/` | Raw result files behind the report |
| `run_main.py`, `find_example.py`, `show_example.py` | Earlier small-queue runner and the search for the worked example |

## Data

`data/graph_input.json` (PageRank, theorem titles, mission queues) and `data/statement_lines.json` (Lean statement
line counts) were derived from [prove2me/or-formalization-drive](https://github.com/prove2me/or-formalization-drive),
pull request 5 at commit `5674fa6`, which is licensed under Apache 2.0 (`data/UPSTREAM-LICENSE.txt`). The scripts
that built these two files are not in this repository.
