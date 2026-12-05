#!/bin/bash
# Overnight (5 Dec): wait for the new-layout render, launch pod l1 (retrying until a GPU is free), start it, fetch its
# results and terminate it. Refuses to launch if the worst case (every live pod at its cap) would leave under $3.
cd "$(dirname "$0")"; S=$1; export ROUND=6
until grep -q RENDER_DONE $S/render_lay.log 2>/dev/null; do sleep 60; done
n=$(ls $S/lay3d/A1 | wc -l); echo "$(date +%T) render done, $n items"
[ "$n" = 60 ] || { echo "expected 60 rendered items"; exit 1; }
rm -rf stim_layouts && cp -r $S/lay3d stim_layouts
python3 -c "
import orchestrate as O, json
s=O.load(); b=O.balance()
import time
spent=lambda r: max(r.get('spent',0), (time.time()-r['launched'])/3600*r['price'])
live=sum(max(r.get('cap',0)-spent(r),0) for n,r in s['runs'].items() if n in ('r2','c1','c2') and not r.get('terminated'))
cap=min(5.7, round(b-live-3.0,2)); print('balance',b,'live caps left',round(live,2),'-> l1 cap',cap)
open('l1_cap.txt','w').write(str(cap))
"
cap=$(cat l1_cap.txt); python3 -c "import sys; sys.exit(0 if float('$cap')>=3.5 else 1)" || { echo "cap $cap too small, not launching"; exit 1; }
sed -i "s/RUNS.update({\"l1\": dict(stages=\[\"l2\", \"l13\"\], setup_h=0.4, cap=5.7,/RUNS.update({\"l1\": dict(stages=[\"l2\", \"l13\"], setup_h=0.4, cap=$cap,/" orchestrate.py
for i in $(seq 1 60); do
  python3 orchestrate.py launch-all l1 > launch_l1.log 2>&1
  grep -q "proxy.runpod.net" launch_l1.log && break
  grep -q STOP launch_l1.log && { grep STOP launch_l1.log; exit 1; }
  sleep 180
done
grep -q "proxy.runpod.net" launch_l1.log || { echo "no GPU after 3 h"; exit 1; }
grep -E "launched" launch_l1.log; sleep 60
./run_pod.sh l1
echo "$(date +%T) l1 finished"; tail -3 finish_l1.log
