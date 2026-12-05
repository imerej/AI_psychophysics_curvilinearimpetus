"""Shared LTX-Video runner for the 30 Nov controls (q1). Same protocol as stage_ltx13b.py and the Oct 2B Kaggle run:
the last 33 context frames at 768x512 -> 81 frames at 24 fps, 40 steps, guidance 3, seed 7919*j + sum(ord(item id)).
Only the model, the prompt or the items change, as each stage says.
  prompt: "orig"    = the prompt of every earlier LTX run ("a curved metal tube", + the true exit direction)
          "neutral" = "a metal tube" (+ the true exit direction)
          "nodir"   = "a metal tube", and no direction sentence
  stim:   None = the 30 v2 items (stim3d/); "matched" = the 24 matched-height items, which come as stim_matched.zip
          (uploaded while the pod runs); the stage waits for it up to --wait-min minutes."""
import argparse, glob, os, sys, time, zipfile
import numpy as np

REPOS = {"13b": "Lightricks/LTX-Video-0.9.7-dev", "2b": "Lightricks/LTX-Video-0.9.5"}
DTYPES = {"13b": "bfloat16", "2b": "float16"}          # as in the 13B run (A100, bf16) and the 2B run (T4, fp16)


def prompt(C, m, kind):
    if kind == "orig":
        return C.ltx_prompt(m)
    if kind == "neutral":
        return C.ltx_prompt(m, neutral=True)
    return ("A glossy red ball with an orange stripe rolls quickly through a metal tube lying on a wooden table, filmed "
            "from above by a static camera. It rolls out of the open end of the tube and keeps rolling across the table. "
            "Realistic, smooth continuous motion, static camera, the ball keeps its size, shape and colour.")


def main(stage, model, kind, stim=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--seed-start", type=int, default=0, help="first seed index j (file names keep the absolute j)")
    ap.add_argument("--items", default="all")
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--wait-min", type=float, default=240)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    job = os.environ.get("JOB_DIR", "/workspace/job")
    if stim == "matched":
        d = os.path.join(job, "stim_matched"); z = os.path.join(job, "stim_matched.zip"); t0 = time.time()
        while not os.path.exists(os.path.join(d, "READY")):
            if os.path.exists(z):
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(d)
                open(os.path.join(d, "READY"), "w").close(); break
            if time.time() - t0 > a.wait_min * 60:
                sys.exit(f"{stage}: stim_matched.zip never came")
            time.sleep(30)
        os.environ["STIM_DIR"] = d
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import common as C
    W, H, COND, NF = C.LTX_W, C.LTX_H, C.LTX_COND, 81
    out = C.outdir(stage); ITEMS = C.items(a.items)
    C.log(stage, f"{len(ITEMS)} items from {C.STIM}, model {REPOS[model]}, prompt {kind}")
    if not a.dry:
        import torch
        from diffusers import LTXConditionPipeline
        from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
        pipe = LTXConditionPipeline.from_pretrained(REPOS[model], torch_dtype=getattr(torch, DTYPES[model])).to("cuda")
        pipe.vae.enable_tiling()
    todo = [(iid, j) for iid in ITEMS for j in range(a.seed_start, a.seed_start + a.seeds)]
    for n, (iid, j) in enumerate(todo):
        path = f"{out}/{iid}__clip__s{j}.mp4"
        if os.path.exists(path):
            continue
        m = ITEMS[iid]; t0 = time.time()
        ctx = C.ltx_frames(m)
        if a.dry:
            arr = np.stack([np.asarray(f) for f in ctx]); v = np.concatenate([arr, np.repeat(arr[-1:], NF - COND, 0)])
        else:
            cond = LTXVideoCondition(video=ctx, frame_index=0)
            seed = 7919 * j + sum(map(ord, iid))
            v = pipe(conditions=[cond], prompt=prompt(C, m, kind), negative_prompt=C.LTX_NEG, width=W, height=H,
                     num_frames=NF, frame_rate=24, num_inference_steps=a.steps, guidance_scale=3.0,
                     generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]
            v = (np.clip(np.nan_to_num(v), 0, 1) * 255).astype(np.uint8)
        C.save_video(path, v, 24)
        C.log(stage, f"{n + 1}/{len(todo)} {os.path.basename(path)} {time.time() - t0:.0f}s")
    C.done(stage, dict(clips=len(todo), repo=REPOS[model], dtype=DTYPES[model], prompt=kind, stim=stim or "stim3d",
                       example_prompt=prompt(C, ITEMS[sorted(ITEMS)[0]], kind), dry=a.dry))
