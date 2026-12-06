"""Copy every clip of a run's stage off the pod the moment it is written (round 8), so nothing is lost if the pod is
stopped when the Runpod balance reaches $0.  python pull_clips.py RUN STAGE DEST [first_seed last_seed]
Clip names are known in advance (seed-major over the straight items), so it simply asks for the next one."""
import os, sys, time
import orchestrate as O
run, stage, dest = sys.argv[1:4]
first, last = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (3, 40)
os.makedirs(dest, exist_ok=True)
items = sorted(os.listdir(os.path.join(O.STIM, "A1")))
names = [f"{iid}__clip__s{j}.mp4" for j in range(first, last + 1) for iid in items]
fails = 0
while True:
    todo = [n for n in names if not os.path.exists(os.path.join(dest, n))]
    if not todo:
        break
    got = 0
    for n in todo[:3]:               # the next clip (and two after it, in case one was skipped)
        try:
            r = O.call(run, "GET", f"/file?name=runs/{stage}/{n}", timeout=120)
        except Exception as e:
            fails += 1; print(time.strftime("%T"), "poll failed", str(e)[:120], flush=True); break
        if r.status_code == 200 and len(r.content) > 1000:
            tmp = os.path.join(dest, n + ".part"); open(tmp, "wb").write(r.content); os.replace(tmp, os.path.join(dest, n))
            got += 1; fails = 0
            print(time.strftime("%T"), "saved", n, len(r.content) // 1024, "KB", flush=True)
    try:
        st = O.call(run, "GET", f"/file?name=runs/{stage}/progress.log", timeout=30)
        if st.status_code == 200: open(os.path.join(dest, "progress.log"), "wb").write(st.content)
    except Exception:
        pass
    if O.load()["runs"][run].get("terminated") and fails >= 3:
        print(time.strftime("%T"), "pod gone; stopping", flush=True); break
    if not got:
        time.sleep(20)
