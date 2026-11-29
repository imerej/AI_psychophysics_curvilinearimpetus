"""Probing study, LTX 13B (prepared, NOT run yet). Same clips as stage_ltx13b.py (prompt, seeds, 40 steps, guidance 3),
generated again with hooks; see probe_common.py for what is kept.

  capture: hooks on every 6th of the 48 blocks at steps 12 and 24 of 40 -> probe_feats/probe_ltx/<item>__s<j>.npz
           and the clip runs/probe_ltx/<item>__clip__s<j>.mp4
  ablate:  (stage_probe_ablate.py) the exit-curvature direction found by stage_probe_fit.py is projected out of the
           post-exit tokens at the 3 best blocks, at every step; a random direction of the same size is the control.
           Clips -> runs/probe_ablate/<item>__clip__s<j>.mp4 under cond_ablate/ and cond_random/

   python stage_probe_ltx.py [--seeds 3] [--items all] [--every 6] [--steps-at 12,24] [--dry]
   python stage_probe_ablate.py [--seeds 2] [--top 3] [--dry]"""
import argparse, json, os, time
import numpy as np
import common as C, probe_common as P

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="capture", choices=["capture", "ablate"])
ap.add_argument("--seeds", type=int, default=3)
ap.add_argument("--items", default="all")
ap.add_argument("--steps", type=int, default=40)
ap.add_argument("--every", type=int, default=6)
ap.add_argument("--steps-at", default="12,24")
ap.add_argument("--top", type=int, default=3, help="ablate: how many blocks")
ap.add_argument("--fit", default=os.path.join(C.RUNS, "probe_fit_ltx", "directions.npz"))
ap.add_argument("--repo", default="Lightricks/LTX-Video-0.9.7-dev")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
G = P.GEOM["ltx"]; NF, W, H = 81, C.LTX_W, C.LTX_H
STAGE = "probe_ltx" if a.mode == "capture" else "probe_ablate"
out = C.outdir(STAGE); ITEMS = C.items(a.items); STEPS_AT = [int(s) for s in a.steps_at.split(",")]

if not a.dry:
    import torch
    from diffusers import LTXConditionPipeline
    from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
    pipe = LTXConditionPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16).to("cuda")
    pipe.vae.enable_tiling()
    blocks = pipe.transformer.transformer_blocks
    LAYERS = P.layer_keys(len(blocks), a.every)
else:
    LAYERS = P.layer_keys(48, a.every)

state = dict(step=0, rec=None, plan=None, abl=None)


def capture_hook(lk):
    def hook(mod, inp, outp):
        if state["rec"] is None or state["step"] not in STEPS_AT:
            return None
        tok = P.video_tokens(outp, G, -1)                 # prompted half of the batched CFG
        state["rec"][(lk, state["step"])] = P.take(tok, G, state["plan"])
        return None
    return hook


def ablate_hook(lk):
    def hook(mod, inp, outp):
        if state["abl"] is None or lk not in state["abl"]:
            return None
        w, mu = state["abl"][lk]                            # unit direction and mean, float32 on the GPU
        h = outp[0] if isinstance(outp, (tuple, list)) else outp
        hw = G["H"] * G["W"]; off = h.shape[1] - G["F"] * hw
        idx = torch.cat([off + f * hw + torch.arange(hw, device=h.device) for f in state["post_f"]])
        post = h[:, idx].float()                            # both CFG halves
        post = post - ((post - mu) @ w)[..., None] * w      # set the component along w to its mean
        h[:, idx] = post.to(h.dtype)
        return outp
    return hook


def step_cb(pipe_, i, t, kw):
    state["step"] = i + 1
    return {}


def generate(m, iid, j):
    seed = 7919 * j + sum(map(ord, iid))                    # same seeds as stage_ltx13b.py
    cond = LTXVideoCondition(video=C.ltx_frames(m), frame_index=0)
    state["step"] = 0
    v = pipe(conditions=[cond], prompt=C.ltx_prompt(m), negative_prompt=C.LTX_NEG, width=W, height=H, num_frames=NF,
             frame_rate=24, num_inference_steps=a.steps, guidance_scale=3.0, callback_on_step_end=step_cb,
             generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]
    return (np.clip(np.nan_to_num(v), 0, 1) * 255).astype(np.uint8)


def placeholder(m):
    arr = np.stack([np.asarray(f) for f in C.ltx_frames(m)])
    return np.concatenate([arr, np.repeat(arr[-1:], NF - C.LTX_COND, 0)])


if a.mode == "capture":
    if not a.dry:
        for lk in LAYERS:
            blocks[lk].register_forward_hook(capture_hook(lk))
    todo = [(iid, j) for iid in ITEMS for j in range(a.seeds)]
    for n, (iid, j) in enumerate(todo):
        clip, feat = f"{out}/{iid}__clip__s{j}.mp4", f"{P.FEATS}/{STAGE}/{iid}__s{j}.npz"
        if os.path.exists(clip) and os.path.exists(feat):
            continue
        m = ITEMS[iid]; t0 = time.time(); pl = P.plan(m, G)
        if a.dry:
            v, rec = placeholder(m), P.fake_rec(m, G, pl, LAYERS, STEPS_AT, 7919 * j + sum(map(ord, iid)))
        else:
            state.update(rec={}, plan=pl); v = generate(m, iid, j); rec = state["rec"]; state["rec"] = None
        P.save(feat, m, G, pl, rec)
        C.save_video(clip, v, 24)
        C.log(STAGE, f"{n + 1}/{len(todo)} {iid} s{j}: {len(rec)} block-steps {time.time() - t0:.0f}s")
    C.done(STAGE, dict(clips=len(todo), layers=LAYERS, steps_at=STEPS_AT, every=a.every, repo=a.repo, dry=a.dry))
else:
    d = np.load(a.fit, allow_pickle=True)
    best, seen = [], set()                                  # [[layer, step, r2], ...] for exit curvature, best first
    for b in json.loads(str(d["best"])):                    # the best step of each of the top blocks
        if b[0] not in seen and len(best) < a.top:
            best.append(b); seen.add(b[0])
    rng = np.random.default_rng(0)
    conds = {}
    for name in ("ablate", "random"):
        sel = {}
        for lk, st, _ in best:
            w = d[f"w|{lk}|{st}"].astype(np.float32); mu = d[f"mu|{lk}|{st}"].astype(np.float32)
            if name == "random":
                w = rng.standard_normal(w.shape).astype(np.float32)
            sel[int(lk)] = (w / np.linalg.norm(w), mu)
        conds[name] = sel
    if not a.dry:
        for lk in {int(b[0]) for b in best}:
            blocks[lk].register_forward_hook(ablate_hook(lk))
    C.log(STAGE, f"ablating at blocks/steps {best}")
    todo = [(c, iid, j) for iid in ITEMS for j in range(a.seeds) for c in conds]
    for n, (c, iid, j) in enumerate(todo):
        os.makedirs(f"{out}/cond_{c}", exist_ok=True)
        clip = f"{out}/cond_{c}/{iid}__clip__s{j}.mp4"
        if os.path.exists(clip):
            continue
        m = ITEMS[iid]; t0 = time.time()
        if a.dry:
            v = placeholder(m)
        else:
            pl = P.plan(m, G)
            state["post_f"] = [p["f"] for p in pl if p["post"]]
            state["abl"] = {lk: (torch.tensor(w, device="cuda"), torch.tensor(mu, device="cuda")) for lk, (w, mu) in conds[c].items()}
            v = generate(m, iid, j); state["abl"] = None
        C.save_video(clip, v, 24)
        C.log(STAGE, f"{n + 1}/{len(todo)} {c} {iid} s{j} {time.time() - t0:.0f}s")
    C.done(STAGE, dict(clips=len(todo), best=best, dry=a.dry))
