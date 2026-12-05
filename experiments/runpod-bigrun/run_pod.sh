#!/bin/bash
# start a launched run, then fetch each stage's results as it ends and terminate the pod when all are done
run=$1; cd "$(dirname "$0")"
python3 orchestrate.py start $run > start_$run.log 2>&1
python3 -u -c "
import orchestrate as O, time, sys
run=sys.argv[1]; st=''
while True:
    try: st = O.call(run,'GET','/file?name=status.txt',timeout=30).text
    except Exception as e: print('poll failed', str(e)[:100], flush=True)
    if 'ALL FINISHED' in st:
        O.finish(run, 'all stages finished'); break
    O.fetch(run, [f'results_{x}.zip' for x in O.RUNS[run]['stages'] if f'{x} end' in st])
    time.sleep(120)
print(st[-600:])
" $run > finish_$run.log 2>&1
