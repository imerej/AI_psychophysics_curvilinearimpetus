#!/usr/bin/env python3
"""Slide 21, AI data: open vision-language models on the 4-choice curved-tube problem.

Each trial is one picture: the tube seen from above, the ball at the tube mouth, and four
dashed paths labelled A-D (correct straight, two curvilinear-impetus, one bending outward),
with a new random letter assignment per repetition. The text is McCloskey's problem text,
lightly adapted (the picture shows the ball at the mouth instead of an entry arrow).

Runs: every model x 300 pictures (30 items x 10 letter shuffles) x 3 decoding settings
(greedy T=0, and sampling at T=0.7 and T=1.0 with a seed per trial), in a shuffled trial order.
Output: vlm_responses.csv (one row per generation, raw text + parsed letter + category).
Runs on Kaggle, 2 x T4, internet on.
"""
import csv, glob, os, random, re, subprocess, sys, time, traceback

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "transformers>=4.51,<5", "accelerate", "num2words", "qwen-vl-utils"], check=False)

import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText

MODELS = [m for m in os.environ.get("VLM_MODELS", "").split(",") if m] or [
    "Qwen/Qwen2.5-VL-3B-Instruct",
    "Qwen/Qwen2.5-VL-7B-Instruct",
    "HuggingFaceTB/SmolVLM2-2.2B-Instruct",
]
SETTINGS = [("greedy", 0.0), ("T0.7", 0.7), ("T1.0", 1.0)]
LIMIT = int(os.environ.get("VLM_LIMIT", "0"))  # >0: only this many trials (smoke test)

PROMPT = (
    "The diagram shows a thin metal tube. In the diagram, you are looking down on the tube. "
    "In other words, the tube is lying flat. A metal ball was put into one end of the tube and "
    "shot out of the other end at high speed; the red dot shows the ball just as it comes out "
    "of the tube. What path will the ball follow after it comes out of the tube? Ignore air "
    "resistance and any spin the ball might have. The four dashed lines labelled A, B, C and D "
    "are the possible paths. Answer with the letter of the correct path only."
)
PROBE = ("Do you know the 'curved tube' problem from McCloskey, Caramazza and Green (1980) about "
         "naive physics? If so, what is the correct answer, in one sentence?")

def find(name):
    hits = glob.glob(f"/kaggle/input/**/{name}", recursive=True)
    if not hits:
        raise FileNotFoundError(name)
    return hits[0]

TRIALS_CSV = find("trials.csv")
IMG_DIR = os.path.dirname(find("A1_tube_straight_v120_s1_r0.png"))
OUT = "/kaggle/working/vlm_responses.csv"
PROBE_OUT = "/kaggle/working/vlm_probe.csv"

def parse(text):
    t = text.strip()
    t = re.sub(r"^(answer|the answer is|path|option)\s*[:\-]?\s*", "", t, flags=re.I)
    letters = set(re.findall(r"(?<![A-Za-z])([ABCD])(?![A-Za-z])", t))
    if len(letters) == 1:
        return letters.pop()
    return ""

def load(model_id):
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(
        model_id, torch_dtype=torch.float16, device_map="auto")
    model.eval()
    return proc, model

def ask(proc, model, image, text, temperature, seed, max_new=24):
    msgs = [{"role": "user", "content": ([{"type": "image"}] if image is not None else [])
             + [{"type": "text", "text": text}]}]
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
    if image is not None:
        imgs = [[image]] if "Idefics" in type(proc).__name__ or "SmolVLM" in type(proc).__name__ else [image]
        inputs = proc(text=[prompt], images=imgs, return_tensors="pt")
    else:
        inputs = proc(text=[prompt], return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    if "pixel_values" in inputs:
        inputs["pixel_values"] = inputs["pixel_values"].to(torch.float16)
    torch.manual_seed(seed)
    kw = dict(max_new_tokens=max_new)
    kw.update(do_sample=True, temperature=temperature, top_p=1.0, top_k=0) if temperature > 0 else kw.update(do_sample=False)
    with torch.no_grad():
        out = model.generate(**inputs, **kw)
    new = out[0, inputs["input_ids"].shape[1]:]
    return proc.batch_decode([new], skip_special_tokens=True)[0]

def main():
    trials = list(csv.DictReader(open(TRIALS_CSV)))
    if LIMIT:
        trials = trials[::max(1, len(trials) // LIMIT)][:LIMIT]
    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT)):
            done.add((r["model"], r["setting"], r["trial"]))
    fields = ["model", "setting", "temperature", "seed", "order", "trial", "item", "shape", "speed",
              "rep", "raw", "letter", "category", "valid", "seconds"]
    new_file = not os.path.exists(OUT)
    f = open(OUT, "a", newline="")
    w = csv.DictWriter(f, fieldnames=fields)
    if new_file:
        w.writeheader()
    pf = open(PROBE_OUT, "a", newline="")
    pw = csv.writer(pf)
    for mi, model_id in enumerate(MODELS):
        print(f"=== {model_id}", flush=True)
        try:
            proc, model = load(model_id)
        except Exception:
            traceback.print_exc()
            continue
        try:
            pw.writerow([model_id, ask(proc, model, None, PROBE, 0.0, 0, max_new=80).replace("\n", " ")])
            pf.flush()
        except Exception:
            traceback.print_exc()
        for setting, temp in SETTINGS:
            order = trials[:]
            random.Random(1000 * mi + int(temp * 10)).shuffle(order)
            t0 = time.time()
            n_bad = 0
            for k, tr in enumerate(order):
                if (model_id, setting, tr["trial"]) in done:
                    continue
                seed = 1000 * mi + k
                s0 = time.time()
                try:
                    raw = ask(proc, model, Image.open(os.path.join(IMG_DIR, tr["image"])).convert("RGB"),
                              PROMPT, temp, seed)
                except Exception as e:
                    raw = f"<<error: {type(e).__name__}: {e}>>"
                    n_bad += 1
                    if n_bad > 20:
                        print("too many errors, skipping model"); break
                letter = parse(raw)
                cat = tr[f"opt_{letter}"] if letter else ""
                w.writerow(dict(model=model_id, setting=setting, temperature=temp, seed=seed, order=k,
                                trial=tr["trial"], item=tr["item"], shape=tr["shape"], speed=tr["speed"],
                                rep=tr["rep"], raw=raw.replace("\n", " ")[:200], letter=letter,
                                category=cat, valid=int(bool(letter)), seconds=round(time.time() - s0, 2)))
                if k % 25 == 0:
                    f.flush()
                    print(f"{setting} {k}/{len(order)} {time.time() - t0:.0f}s last={raw[:40]!r} -> {letter}", flush=True)
            f.flush()
        del model
        torch.cuda.empty_cache()
    f.close(); pf.close()
    print("done")

if __name__ == "__main__":
    main()
