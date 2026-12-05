# The threshold sweep, checked against the exact answer

The two reports find the best recommendation list by trying every list of at most 3 entries and solving the expert's
response exactly. That is exact and slow. The threshold sweep is a fast alternative: guess the expert's cutoff on value
per unit of time, solve one knapsack per guess, and look at no more than 2n + 1 lists. This folder measures how close
the sweep comes to the exact answer on the same queues and the same simulated experts as the two reports.

- `run_sweep.py` runs the sweep and the exact optimum on one graph (chosen by `P2M_GRAPH`, as in the parent folder).
- `summarize.py` writes `results/summary.txt` from the three result files.
- `results/or.npz`, `rh.npz`, `eq.npz`: one row per simulated session (OR graph, atlas with line counts, atlas with
  equal audit times); `results/run.log` is the log of the run.

```sh
python3 sweep/run_sweep.py sweep/results/or.npz
P2M_GRAPH=rh python3 sweep/run_sweep.py sweep/results/rh.npz
P2M_GRAPH=rh/unit python3 sweep/run_sweep.py sweep/results/eq.npz
python3 sweep/summarize.py > sweep/results/summary.txt
```

Two versions are scored. `sweep` takes the list with the largest guaranteed value. `sweep+` gives every candidate list
to the exact expert and keeps the best. Both know the individual expert's priorities, like the exact optimum they are
compared with, so they are not comparable with the naive and knapsack lists, which know nothing about the expert.

The graphs, PageRank, audit times and queues are real. Expert priorities, the bonus and the budgets are simulated.
