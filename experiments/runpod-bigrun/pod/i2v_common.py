"""Shared loop for the image-to-video stages added for the Nov 2026 batch (HunyuanVideo 1.5, CogVideoX, Kandinsky 5):
each of the 30 tube stills (last frame before the exit) + the same direction-free prompt as Wan 2.2 and Cosmos
(common.PROMPT_STILL / common.NEG) -> one clip per seed. Output: runs/<stage>/<item>__still__s<j>.mp4, the naming
score_bigrun.py / analyze_v2.py already read. Resumable like every stage: existing clips are skipped, and so are
clips listed in stage_args/<stage>.skip (clips a previous pod already made, see orchestrate.py `skip_from`).
--dry writes the still repeated, so the pipeline can be rehearsed without a GPU."""
import argparse, os, time
import numpy as np
import common as C


def args(seeds=3, steps=50, frames=61, repo=""):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=seeds, help="seeds first-seed .. seeds-1")
    ap.add_argument("--first-seed", type=int, default=0)
    ap.add_argument("--items", default="all")
    ap.add_argument("--steps", type=int, default=steps)
    ap.add_argument("--frames", type=int, default=frames, help="4k+1")
    ap.add_argument("--repo", default=repo)
    ap.add_argument("--first", default="", help="comma list of id parts made first, in this order (e.g. straight,c90)")
    ap.add_argument("--dry", action="store_true")
    return ap.parse_args()


def run(stage, a, size, fps, seed_base, generate, items=None, prompt=None, neg=None, mode="still"):
    """generate(img, prompt, neg, seed) -> (T, H, W, 3) float array in [0, 1] (or uint8). size = (w, h) the model
    gets; the stills are 768x512, so a 3:2 size keeps the picture uncropped and the scorer's x-scaling exact."""
    out = C.outdir(stage); ITEMS = items if items is not None else C.items(a.items)
    skip = C.skip_list(stage)
    todo = [(iid, j) for iid in ITEMS for j in range(a.first_seed, a.seeds)]
    first = [x for x in getattr(a, "first", "").split(",") if x]
    if first:                       # e.g. the straight controls before anything else, if a pod may not finish
        rank = lambda iid: next((i for i, x in enumerate(first) if f"_{x}_" in iid), len(first))
        todo.sort(key=lambda t: (rank(t[0]), t[0], t[1]))
    w, h = size
    for n, (iid, j) in enumerate(todo):
        path = f"{out}/{iid}__{mode}__s{j}.mp4"
        if os.path.exists(path) or os.path.basename(path) in skip:
            continue
        m = ITEMS[iid]; t0 = time.time()
        img = C.still(m, w, h)
        p = prompt(m) if callable(prompt) else (prompt or C.PROMPT_STILL)
        if a.dry:
            v = np.repeat(np.asarray(img)[None], a.frames, 0)
        else:
            v = np.asarray(generate(img, p, neg or C.NEG, seed_base + j))
            if v.dtype != np.uint8:
                v = (np.clip(np.nan_to_num(v.astype(np.float32)), 0, 1) * 255).astype(np.uint8)
        C.save_video(path, v, fps)
        C.log(stage, f"{n + 1}/{len(todo)} {os.path.basename(path)} {v.shape[2]}x{v.shape[1]} {len(v)} fr {time.time() - t0:.0f}s")
    C.done(stage, dict(clips=len(todo), repo=a.repo, dry=a.dry, fps=fps, size=[w, h], frames=a.frames, steps=a.steps))
