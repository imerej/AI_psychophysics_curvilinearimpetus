#!/usr/bin/env python3
"""Rehearsal of round 2 (30 Nov, $40): no GPU, no Runpod, nothing spent.
1. Guard: q1-q3 launch (caps $34.50 of the $39 stop); a 4th pod that would pass it is refused; round 1's pods
   (all terminated) do not count against round 2.
2. Dry run: three fake pods get their REAL bundles (q2 with p3's Hunyuan clips as its skip list), q1 gets
   stim_matched.zip uploaded while its stages run (as it will be for real), every stage runs in --dry mode, ONE watch-all
   downloads everything and "terminates" the pods.
   STIM_MATCHED_ZIP=<zip of matched items> python demo_mock_r2.py"""
import os, shutil, subprocess, sys, tempfile, time, zipfile, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import orchestrate as O

tmp = tempfile.mkdtemp(prefix="mock_r2_")
O.STATE = os.path.join(tmp, "state.json"); O.RESULTS_NEXT = os.path.join(tmp, "results_next")
# round 1 on the books: terminated pods with their spending (must not count against round 2's cap)
O.save({"runs": {"p1": dict(pod="old1", price=1.39, launched=0, spent=10.0, cap=14, terminated=1, fetched=[])},
        "batch": {"balance0": 128.36}})
BAL = {"b": 68.63}
O.balance = lambda: BAL["b"]
PORT = {r: 8201 + i for i, r in enumerate(sorted(O.BATCH_RUNS))}
O.api = lambda run: (f"http://127.0.0.1:{PORT[run.split('#')[0]]}", {"X-Job-Token": "demo"})
terminated = []


def fake_gq(q, v=None):
    if "podFindAndDeployOnDemand" in q:
        run = v["i"]["name"].split("-")[-1]
        assert "STARTED" in v["i"]["dockerArgs"], "pod-side no-start timer missing"
        return {"podFindAndDeployOnDemand": {"id": f"mock{run}", "costPerHr": 1.39, "machine": {"gpuDisplayName": v["i"]["gpuTypeId"]}}}
    if "podTerminate" in q:
        terminated.append(v["i"]["podId"]); return {"podTerminate": None}
    raise RuntimeError("unexpected query")


O.gq = fake_gq
print("=== 1. round-2 guard ===")
for run in sorted(O.BATCH_RUNS):
    O.launch(run)
s = O.load()
print(f"-> round 2: reserved ${O.batch_reserved(s):.2f}, free ${O.batch_left(s):.2f} (round 1's $10 not counted)")
O.RUNS["q9"] = dict(O.RUNS["q3"], cap=6.0); O.BATCH_RUNS.add("q9")
try:
    O.launch("q9"); print("ERROR: q9 should have been refused")
except SystemExit as e:
    print("q9 refused as expected:", e)
O.BATCH_RUNS.discard("q9"); del O.RUNS["q9"]
print("hold for q1:", O.hold_s("q1", 25000), "s (cap) ; for p1:", O.hold_s("p1", 25000), "s")

print("\n=== 2. three pods in parallel, stages --dry ===")
procs = []
try:
    for run in sorted(O.BATCH_RUNS):
        job = os.path.join(tmp, f"job_{run}")
        procs.append(subprocess.Popen([sys.executable, "-c", f"import sys; sys.argv=['s']; exec(open({os.path.join(HERE, 'pod', 'server.py')!r}).read().replace('8000', '{PORT[run]}'))"],
                                      env=dict(os.environ, JOB_TOKEN="demo", JOB_DIR=job)))
    time.sleep(1.5)
    for run in sorted(O.BATCH_RUNS):
        job = os.path.join(tmp, f"job_{run}")
        data = O.bundle(run)
        print(run, "upload", O.call(run, "POST", "/upload?name=bundle.zip", data=data, timeout=600).text, len(data) // 1024, "KB")
        stages = " ".join(f"{st}:{O.limit(run, st)}" for st in O.RUNS[run]["stages"])
        cmd = (f"cd {job} && python3 -m zipfile -e bundle.zip . && touch STARTED && STAGE_ARGS=--dry PY_GEN={sys.executable} "
               f"PY_VLM={sys.executable} bash run_stages.sh '{stages}'")
        O.call(run, "POST", "/run?name=main", data=cmd.encode())
        with O.locked():
            st_ = O.load(); st_["runs"][run]["started"] = time.time(); O.save(st_)
    time.sleep(20)                                   # q1's matched stages are waiting now: deliver the items
    z = os.environ.get("STIM_MATCHED_ZIP")
    print("q1 upload stim_matched.zip", O.call("q1", "POST", "/upload?name=stim_matched.zip", data=open(z, "rb").read()).text)
    O.watch_all(sorted(O.BATCH_RUNS), every=5)
    print("\nterminate calls:", terminated)
    for run in sorted(O.BATCH_RUNS):
        d = os.path.join(O.RESULTS_NEXT, run)
        for st in O.RUNS[run]["stages"]:
            f = os.path.join(d, st)
            n = len([x for x in os.listdir(f) if x.endswith(".mp4")]) if os.path.isdir(f) else -1
            done = json.load(open(os.path.join(f, "DONE"))) if os.path.exists(os.path.join(f, "DONE")) else None
            print(f"  {run}/{st}: {n} clips DONE={done is not None} {'' if not done else {k: done[k] for k in done if k in ('prompt', 'stim', 'repo')}}")
    sk = os.path.join(tmp, "job_q2", "stage_args", "hunyuan15.skip")
    print("q2 skip list:", len(open(sk).read().split()) if os.path.exists(sk) else "MISSING", "clips; args:",
          open(os.path.join(tmp, "job_q2", "stage_args", "hunyuan15.txt")).read())
finally:
    for p in procs: p.terminate()
print("\nrehearsal folder:", tmp)
