#!/bin/bash
cd /home/user/wt130/experiments/runpod-bigrun
for x in "orig /home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun/stim3d" "mirror stim_mirror" "matched stim_matched" "segment stim_segment" "layouts stim_layouts"; do set -- $x
  python3 score_bigrun.py --results results_next/pooled/$1 --stim $2 --out results_next/pooled/scored_$1 > results_next/pooled/score_$1.log 2>&1; echo "$1 $?"
done
echo ALL_SCORED
