#!/bin/bash
# 6 Dec: retry launching l3 (13B on the rotated layouts) until a GPU is free, wait for its host to be allowed, run it.
cd "$(dirname "$0")"; export ROUND=7
for i in $(seq 1 80); do
  python3 orchestrate.py launch-all l3 > launch_l3.log 2>&1
  grep -q "ALLOW HOST" launch_l3.log && grep -q "^launched" launch_l3.log && break
  grep -q STOP launch_l3.log && { grep STOP launch_l3.log; exit 1; }
  sleep 120
done
grep -q "^launched" launch_l3.log || { echo "no GPU after ~3 h"; exit 1; }
host=$(grep -o "[a-z0-9]*-8000.proxy.runpod.net" launch_l3.log | head -1); echo "$(date +%T) launched, host $host"
for i in $(seq 1 50); do   # up to 25 min for the host to be allowed (the pod removes itself at 30 min if never started)
  c=$(curl -s -m 15 -o /dev/null -w "%{http_code}" https://$host/ 2>/dev/null); [ "$c" != "000" ] && [ "$c" != "403" ] && break
  sleep 30
done
echo "$(date +%T) host answers ($c), starting"; sleep 30
./run_pod.sh l3
echo "$(date +%T) l3 finished"; tail -3 finish_l3.log
