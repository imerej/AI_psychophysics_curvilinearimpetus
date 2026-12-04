#!/usr/bin/env python3
"""Rehearsal of the Nov 2026 batch on this machine: no GPU, no Runpod, nothing spent.

1. Guard test: launch() with a fake Runpod API. All eight pods launch (their caps add up to $105 of the $114 stop);
   a seventh launch that would pass the cap is refused; a pod priced above $1.80/h is terminated at once;
   a relaunch keeps the old pod's spending on the books.
2. Parallel dry run: six fake pods (pod/server.py on ports 8101-8106, each with its own job folder) get the REAL
   bundle of their run (stage scripts, stage_args, skip lists, only their stimuli), run the REAL run_stages.sh with
   every stage in --dry mode, and ONE watch-all process watches them together, downloads every results zip and
   "terminates" each pod. Then the batch cap is tested: with the fake balance dropping fast, watch-all stops every pod.

   STIM_NEXT_DIR=<rendered new items> python demo_mock_batch.py      (a few minutes)"""
import os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import orchestrate as O

tmp = tempfile.mkdtemp(prefix="mockbatch_")
O.STATE = os.path.join(tmp, "state.json"); O.RESULTS_NEXT = os.path.join(tmp, "results_next")
skipdir = os.path.join(tmp, "cosmos_done"); os.makedirs(skipdir)
for iid in ("A1_tube_c90_v120_s1", "A1_tube_c180_v200_s2"):                   # pretend run4 made these two
    open(os.path.join(skipdir, f"{iid}__still__s0.mp4"), "w").close()
O.RUNS["p2"]["skip_from"] = {"cosmos2b": skipdir}
BAL = {"b": 128.0}
O.balance = lambda: BAL["b"]
PORT = {r: 8101 + i for i, r in enumerate(sorted(O.BATCH_RUNS))}
O.api = lambda run: (f"http://127.0.0.1:{PORT[run.split('#')[0]]}", {"X-Job-Token": "demo"})
terminated = []


def fake_gq(q, v=None):
    if "podFindAndDeployOnDemand" in q:
        i = v["i"]; run = i["name"].split("-")[-1]
        price = FAKE_PRICE.get(run, 1.39)
        return {"podFindAndDeployOnDemand": {"id": f"mock{run}", "costPerHr": price, "machine": {"gpuDisplayName": i["gpuTypeId"]}}}
    if "podTerminate" in q:
        terminated.append(v["i"]["podId"]); return {"podTerminate": None}
    raise RuntimeError("unexpected query")


FAKE_PRICE = {}
O.gq = fake_gq

print("=== 1. batch guard ===")
for run in sorted(O.BATCH_RUNS):
    O.launch(run)
s = O.load()
print(f"-> reserved ${O.batch_reserved(s):.2f}, free ${O.batch_left(s):.2f}")
O.RUNS["p9"] = dict(O.RUNS["p6"], cap=30.0); O.BATCH_RUNS.add("p9")
try:
    O.launch("p9"); print("ERROR: p9 should have been refused")
except SystemExit as e:
    print("p9 refused as expected:", e)
O.terminate("p6"); FAKE_PRICE["p6"] = 2.50
try:
    O.launch("p6"); print("ERROR: dear pod should have been terminated")
except SystemExit as e:
    print("dear pod terminated as expected:", e)
s = O.load(); print("records kept for p6:", sorted(k for k in s["runs"] if k.startswith("p6")))
O.BATCH_RUNS.discard("p9"); del O.RUNS["p9"]; FAKE_PRICE.clear()

print("\n=== 2. six pods in parallel, stages --dry ===")
O.save({"runs": {}})
for run in sorted(O.BATCH_RUNS):
    O.launch(run)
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
        cmd = (f"cd {job} && python3 -m zipfile -e bundle.zip . && STAGE_ARGS=--dry PY_GEN={sys.executable} "
               f"PY_VLM={sys.executable} bash run_stages.sh '{stages}'")
        O.call(run, "POST", "/run?name=main", data=cmd.encode())
    O.watch_all(sorted(O.BATCH_RUNS), every=5)
    print("\nterminate calls:", terminated)
    for run in sorted(O.BATCH_RUNS):
        d = os.path.join(O.RESULTS_NEXT, run)
        for st in O.RUNS[run]["stages"]:
            f = os.path.join(d, st)
            n = len([x for x in os.listdir(f) if x.endswith(".mp4")]) if os.path.isdir(f) else -1
            extra = open(os.path.join(f, "answers.csv")).read().count("\n") - 1 if os.path.exists(os.path.join(f, "answers.csv")) else ""
            print(f"  {run}/{st}: {n} clips {f'{extra} answers' if extra != '' else ''} DONE={os.path.exists(os.path.join(f, 'DONE'))}")

    print("\n=== 3. batch cap across pods ===")
    O.save({"runs": {}}); terminated.clear(); BAL["b"] = 128.0
    for run in ("p1", "p3"):
        O.launch(run)
    BAL["b"] = 128.0 - O.BATCH_CAP          # the balance has dropped by the whole batch cap
    O.watch_all(["p1", "p3"], every=1)
    print("terminate calls:", terminated, "(both pods stopped)" if len(terminated) == 2 else "ERROR")
finally:
    for p in procs: p.terminate()
print("\nrehearsal folder:", tmp)
