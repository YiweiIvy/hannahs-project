#!/bin/sh
# Reproduces every result file and rebuilds the report. About 1 hour on 9 cores.
# Run from this folder. Uses python3 unless PY is set:  PY=/path/to/python ./run_everything.sh
PY=${PY:-python3}
set -e
mkdir -p results
$PY run_all.py results/large_independent.npz --scen independent --grid main --nmin 13 --nmax 60
$PY run_all.py results/small_independent_map.npz --scen independent --grid map --nmin 2 --nmax 12
for s in favor_hubs avoid_hubs goal_first; do
  $PY run_all.py results/small_$s.npz --scen $s --grid main --nmin 2 --nmax 12
done
for s in favor_hubs avoid_hubs goal_first; do
  $PY run_all.py results/large_$s.npz --scen $s --grid one --nmin 13 --nmax 60
done
$PY run_lists.py results/lists_independent.npz
$PY run_plan.py results/plan_independent.npz
$PY aggregate.py
$PY report/build.py
