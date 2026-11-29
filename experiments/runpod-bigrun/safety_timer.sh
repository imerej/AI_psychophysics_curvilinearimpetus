#!/bin/bash
# 20-minute no-approval auto-shutdown, run in the background right after `orchestrate.py launch RUN`
# (`launch-all` starts one per pod by itself)
# (each new pod's proxy host must be approved before `start` can reach it). Usage: bash safety_timer.sh RUN
cd "$(dirname "$0")"; RUN=$1
sleep 1200
if ! python3 -c "import json,sys;sys.exit(0 if json.load(open('state.json'))['runs']['$RUN'].get('started') else 1)"; then
  python3 orchestrate.py terminate "$RUN"; echo "SAFETY TERMINATED"
else echo "run started, left alone"; fi
