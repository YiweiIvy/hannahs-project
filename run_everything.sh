#!/bin/sh
# Reproduces every result file and rebuilds the report. About 1 hour on 9 cores.
# Run from this folder. Uses python3 unless PY is set:  PY=/path/to/python ./run_everything.sh
# The same runs on the Riemann atlas network (about 15 minutes):  P2M_GRAPH=rh ./run_everything.sh
# and with equal audit times:                                     P2M_GRAPH=rh/unit ./run_everything.sh
PY=${PY:-python3}
set -e
R=${P2M_GRAPH:+$P2M_GRAPH/}results
mkdir -p $R
$PY run_all.py $R/large_independent.npz --scen independent --grid main --nmin 13 --nmax 60
$PY run_all.py $R/small_independent_map.npz --scen independent --grid map --nmin 2 --nmax 12
for s in favor_hubs avoid_hubs goal_first; do
  $PY run_all.py $R/small_$s.npz --scen $s --grid main --nmin 2 --nmax 12
done
for s in favor_hubs avoid_hubs goal_first; do
  $PY run_all.py $R/large_$s.npz --scen $s --grid one --nmin 13 --nmax 60
done
$PY run_lists.py $R/lists_independent.npz
$PY run_plan.py $R/plan_independent.npz
$PY aggregate.py
if [ -z "$P2M_GRAPH" ]; then $PY report/build.py; fi
