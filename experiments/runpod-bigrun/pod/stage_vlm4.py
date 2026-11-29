"""PROPOSAL (not run): Qwen2.5-VL 72B on the SAME 4-choice McCloskey diagrams the small VLMs answered on Kaggle
(300 trials = 30 items x 10 letter shuffles; prompt identical to slide21-test/vlm/run_vlm.py), greedy, 1 pass.
Makes the 72B directly comparable with Qwen 3B/7B and SmolVLM2, and gives a straight-tube check on the diagram task.
Needs TRIALS_DIR with trials.csv and the 300 PNGs (copy of slide21-test/vlm/trials*).
Output: runs/vlm4/answers.csv
   python stage_vlm4.py [--model Qwen/Qwen2.5-VL-72B-Instruct-AWQ] [--dry]"""
import argparse, base64, csv, os, re
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen2.5-VL-72B-Instruct-AWQ")
ap.add_argument("--trials", default=os.environ.get("TRIALS_DIR", os.path.join(C.JOB, "vlm_trials")))
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
STAGE = "vlm4"; out = C.outdir(STAGE); CSV = os.path.join(out, "answers.csv")
PROMPT = ("The diagram shows a thin metal tube. In the diagram, you are looking down on the tube. "
          "In other words, the tube is lying flat. A metal ball was put into one end of the tube and "
          "shot out of the other end at high speed; the red dot shows the ball just as it comes out "
          "of the tube. What path will the ball follow after it comes out of the tube? Ignore air "
          "resistance and any spin the ball might have. The four dashed lines labelled A, B, C and D "
          "are the possible paths. Answer with the letter of the correct path only.")
rows = list(csv.DictReader(open(os.path.join(a.trials, "trials.csv"))))
have = {r["trial"] for r in csv.DictReader(open(CSV))} if os.path.exists(CSV) else set()
jobs = []
for r in rows:
    if r["trial"] in have: continue
    b64 = base64.b64encode(open(os.path.join(a.trials, "trials", r["image"]), "rb").read()).decode()
    msg = [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}},
                                        {"type": "text", "text": PROMPT}]}]
    jobs.append((r, msg))
C.log(STAGE, f"{len(jobs)} trials to ask ({len(have)} done)")
if jobs:
    if a.dry:
        texts = ["A"] * len(jobs)
    else:
        from vllm import LLM, SamplingParams
        llm = LLM(model=a.model, max_model_len=8192, limit_mm_per_prompt={"image": 1}, gpu_memory_utilization=0.92, trust_remote_code=True)
        texts = [o.outputs[0].text for o in llm.chat([j[1] for j in jobs], SamplingParams(temperature=0, max_tokens=8))]
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["model", "trial", "item", "shape", "speed", "letter", "category", "raw"])
        if new: w.writeheader()
        for (r, _), t in zip(jobs, texts):
            mt = re.search(r"\b([ABCD])\b", t.strip().upper()); L = mt.group(1) if mt else ""
            w.writerow(dict(model=a.model, trial=r["trial"], item=r["item"], shape=r["shape"], speed=r["speed"], letter=L,
                            category=r[f"opt_{L}"] if L else "invalid", raw=t.strip()[:80]))
C.done(STAGE, dict(model=a.model, dry=a.dry))
