"""Like `orchestrate.py watch RUN`, but when a stage stops at its on-pod time limit before writing DONE, it is
restarted on the same pod (finished clips are kept and skipped) instead of the pod being terminated. The same
budget guard applies: the run's cap in state.json and the $10 follow-up total.
   python supervise_resume.py RUN [MAX_RESUMES]"""
import sys, time
import requests
import orchestrate as o

run = sys.argv[1]; max_resumes = int(sys.argv[2]) if len(sys.argv) > 2 else 2
stages = o.RUNS[run]["stages"]; resumes = 0


def get(name):
    try:
        r = o.call(run, "GET", f"/file?name={name}", timeout=30)
        return r.text if r.status_code == 200 else ""
    except requests.RequestException:
        return None


def stop(msg):
    o.fetch(run, [f"results_{st}.zip" for st in stages]); o.save_logs(run); o.terminate(run)
    print(msg, flush=True); sys.exit(0)


while True:
    s = o.load(); r = s["runs"][run]
    up_h = (time.time() - r["launched"]) / 3600
    # Spend is metered per pod (uptime x hourly price, +2% margin), not from the account balance: other pods on the
    # same account (a separate batch) also lower the balance and must not count against this run's cap.
    r["spent"] = round(up_h * r["price"] * 1.02, 2); o.save(s)
    def pod_cost(x):
        end = x.get("terminated") or time.time()
        return (end - x["launched"]) / 3600 * x["price"] * 1.02
    total = sum(pod_cost(x) for k, x in s["runs"].items() if k.split("_")[0] in o.FOLLOWUP_RUNS)
    over = total >= o.FOLLOWUP_CAP - o.FOLLOWUP_MARGIN
    if r["spent"] >= r["cap"] or over:
        stop(f"BUDGET GUARD: spent ${r['spent']:.2f} (cap ${r['cap']}) -> terminated")
    status = get("status.txt")
    if status is None:
        time.sleep(60); continue
    last = status.strip().splitlines()[-1] if status.strip() else "(setting up)"
    print(f"{time.strftime('%H:%M')} up {up_h:.2f} h, spent ~${r['spent']:.2f} / cap ${r['cap']}; follow-ups ~${total:.2f}: {last}", flush=True)
    if "SELF-TERMINATE" in status:
        print("the pod terminated itself (backstop)", flush=True); sys.exit(0)
    if "SETUP FAILED" in status:
        stop("setup failed, pod terminated")
    if last.endswith("ALL FINISHED"):
        marks = {st: get(f"runs/{st}/DONE") for st in stages}
        if None in marks.values():                     # pod unreachable: decide on the next poll
            time.sleep(60); continue
        undone = [st for st, m in marks.items() if m == ""]
        if not undone:
            stop("run finished, pod terminated")
        if resumes >= max_resumes:
            stop(f"stages {undone} not done after {resumes} resumes -> terminated")
        resumes += 1
        spec = " ".join(f"{st}:{o.STAGES[st][3]}" for st in undone)
        cmd = (f"cd /workspace/job && sed -i '/ALL FINISHED/d' status.txt && "
               f"STAGE_ARGS='{o.RUNS[run].get('args', '')}' bash run_stages.sh '{spec}'")
        print(f"resume {resumes}: {spec}", o.call(run, "POST", f"/run?name=resume{resumes}", data=cmd.encode()).text,
              flush=True)
    time.sleep(60)
