"""Round 8 (6 Dec 2026): more seeds of LTX-Video 13B on the 6 straight-tube items, to firm up the straight control.
Exactly the 24 Nov ltx13b stage (clip mode, last 33 context frames, 81 frames at 24 fps, 40 steps, guidance 3, same
original prompt and seed formula), only with new seeds j = 3, 4, 5, ... (seeds 0-2 ran on 24 Nov).
Seed-major order (all 6 items for seed 3, then seed 4, ...), so wherever the money runs out the items stay balanced.
Every clip is written atomically; the local puller (pull_clips.py) copies each one off the pod as soon as it appears.
Output: runs/ltx13b_straight/<item>__clip__s<j>.mp4
   python stage_ltx13b_straight.py [--first-seed 3] [--last-seed 40] [--dry]"""
import argparse, os, time
import numpy as np
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("--first-seed", type=int, default=3)
ap.add_argument("--last-seed", type=int, default=40)
ap.add_argument("--steps", type=int, default=40)
ap.add_argument("--repo", default="Lightricks/LTX-Video-0.9.7-dev")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
STAGE, W, H, COND, NF = "ltx13b_straight", C.LTX_W, C.LTX_H, C.LTX_COND, 81
out = C.outdir(STAGE); ITEMS = C.items("straight")
assert len(ITEMS) == 6, sorted(ITEMS)

if not a.dry:
    import torch
    from diffusers import LTXConditionPipeline
    from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
    pipe = LTXConditionPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16).to("cuda")
    pipe.vae.enable_tiling()

todo = [(iid, j) for j in range(a.first_seed, a.last_seed + 1) for iid in ITEMS]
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
        seed = 7919 * j + sum(map(ord, iid))                     # same formula as the 24 Nov run
        v = pipe(conditions=[cond], prompt=C.ltx_prompt(m), negative_prompt=C.LTX_NEG, width=W, height=H, num_frames=NF,
                 frame_rate=24, num_inference_steps=a.steps, guidance_scale=3.0,
                 generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]
        v = (np.clip(np.nan_to_num(v), 0, 1) * 255).astype(np.uint8)
    C.save_video(path, v, 24)
    C.log(STAGE, f"{n + 1}/{len(todo)} {os.path.basename(path)} {time.time() - t0:.0f}s")
C.done(STAGE, dict(clips=len(todo), repo=a.repo, dry=a.dry))
