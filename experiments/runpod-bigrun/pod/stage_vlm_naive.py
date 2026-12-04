"""Qwen2.5-VL 72B (AWQ, vLLM) on the two new naive-physics families: 4 frames over the last second before the release
+ a 3-option question (common_naive.VLM_Q / VLM_OPTS), 3 rotated option orders, temperature 0, as stage_vlm.py.
label: correct / error (and which error, in `choice`). Output: runs/vlm_naive/answers.csv
   python stage_vlm_naive.py [--model ...] [--items all] [--dry]"""
import argparse, base64, csv, io, os, re
from PIL import Image
import common as C, common_naive as N

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen2.5-VL-72B-Instruct-AWQ")
ap.add_argument("--items", default="all")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
STAGE = "vlm_naive"; out = C.outdir(STAGE); ITEMS = N.items(a.items); CSV = os.path.join(out, "answers.csv")


def uri(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


have = {(r["item_id"], r["order"]) for r in csv.DictReader(open(CSV))} if os.path.exists(CSV) else set()
jobs = []
for iid, m in ITEMS.items():
    imgs = C.vlm_frames(m)
    for o, order in enumerate(N.vlm_orders(m)):
        if (iid, str(o)) in have:
            continue
        content = [{"type": "image_url", "image_url": {"url": uri(x)}} for x in imgs]
        content.append({"type": "text", "text": N.vlm_question(m, order, len(imgs))})
        jobs.append((iid, o, order, [{"role": "user", "content": content}]))
C.log(STAGE, f"{len(jobs)} questions to ask ({len(have)} already answered)")
if jobs:
    if a.dry:
        texts = ["A"] * len(jobs)
    else:
        from vllm import LLM, SamplingParams
        llm = LLM(model=a.model, max_model_len=16384, limit_mm_per_prompt={"image": 4}, gpu_memory_utilization=0.92,
                  trust_remote_code=True)
        texts = [r.outputs[0].text for r in llm.chat([j[3] for j in jobs], SamplingParams(temperature=0, max_tokens=8))]
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["model", "item_id", "family", "condition", "order", "letter", "choice",
                                           "correct_choice", "label", "raw"])
        if new: w.writeheader()
        for (iid, o, order, _), t in zip(jobs, texts):
            m = ITEMS[iid]; mt = re.search(r"\b([ABC])\b", t.strip().upper())
            choice = order["ABC".index(mt.group(1))] if mt else ""
            ok = N.correct_choice(m)
            w.writerow(dict(model=a.model, item_id=iid, family=m["family"], condition=m["params"]["condition"], order=o,
                            letter=mt.group(1) if mt else "", choice=choice, correct_choice=ok,
                            label=N.vlm_label(m, choice), raw=t.strip()[:80]))
C.done(STAGE, dict(model=a.model, dry=a.dry))
