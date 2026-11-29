"""Probing study, Wan 2.2 I2V A14B (prepared, NOT run yet): the same clips as stage_wan22.py (still, prompt, seed
1000 + j, 40 steps, guidance 3.5), generated again with hooks on every 8th block of both experts at steps 12 and 24.
Wan only sees the still, so there are no context frames to probe: only latent frame 0 (the still) and the 12 made-up
frames. See probe_common.py.
  -> probe_feats/probe_wan/<item>__s<j>.npz and runs/probe_wan/<item>__still__s<j>.mp4
   python stage_probe_wan.py [--seeds 1] [--items all] [--every 8] [--steps-at 12,24] [--dry]"""
import argparse, os, time
import numpy as np
import common as C, probe_common as P

ap = argparse.ArgumentParser()
ap.add_argument("--seeds", type=int, default=1)
ap.add_argument("--items", default="all")
ap.add_argument("--steps", type=int, default=40)
ap.add_argument("--every", type=int, default=8)
ap.add_argument("--steps-at", default="12,24")
ap.add_argument("--frames", type=int, default=49)
ap.add_argument("--repo", default="Wan-AI/Wan2.2-I2V-A14B-Diffusers")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
G = P.GEOM["wan"]; STAGE = "probe_wan"
out = C.outdir(STAGE); ITEMS = C.items(a.items); STEPS_AT = [int(s) for s in a.steps_at.split(",")]
state = dict(step=0, calls=0, rec=None, plan=None)

if not a.dry:
    import torch
    from diffusers import WanImageToVideoPipeline
    pipe = WanImageToVideoPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16)
    pipe.enable_model_cpu_offload()
    experts = [("hi", pipe.transformer), ("lo", pipe.transformer_2)]
    LAYERS = []

    def pre(mod, args, kwargs):
        state["calls"] += 1                                # 1 = prompted branch, 2 = negative branch

    def capture_hook(lk):
        def hook(mod, inp, outp):
            if state["rec"] is None or state["step"] not in STEPS_AT or state["calls"] != 1:
                return None
            state["rec"][(lk, state["step"])] = P.take(P.video_tokens(outp, G, 0), G, state["plan"])
            return None
        return hook

    for name, tr in experts:
        tr.register_forward_pre_hook(pre, with_kwargs=True)
        for b in P.layer_keys(len(tr.blocks), a.every):
            lk = f"{name}{b}"; LAYERS.append(lk); tr.blocks[b].register_forward_hook(capture_hook(lk))

    def step_cb(pipe_, i, t, kw):
        state["step"] = i + 1; state["calls"] = 0
        return {}
else:
    LAYERS = [f"{e}{b}" for e in ("hi", "lo") for b in P.layer_keys(40, a.every)]

todo = [(iid, j) for iid in ITEMS for j in range(a.seeds)]
for n, (iid, j) in enumerate(todo):
    clip, feat = f"{out}/{iid}__still__s{j}.mp4", f"{P.FEATS}/{STAGE}/{iid}__s{j}.npz"
    if os.path.exists(clip) and os.path.exists(feat):
        continue
    m = ITEMS[iid]; t0 = time.time(); pl = P.plan(m, G)
    img = C.still(m, 768, 512)
    if a.dry:
        v = np.repeat(np.asarray(img)[None], a.frames, 0)
        rec = P.fake_rec(m, G, pl, [lk for lk in LAYERS if lk.startswith("hi")][:2] + [lk for lk in LAYERS if lk.startswith("lo")][:2],
                         STEPS_AT, 1000 + j + sum(map(ord, iid)))
    else:
        state.update(step=0, calls=0, rec={}, plan=pl)
        fr = pipe(image=img, prompt=C.PROMPT_STILL, negative_prompt=C.NEG, height=512, width=768,
                  num_frames=a.frames, num_inference_steps=a.steps, guidance_scale=3.5, callback_on_step_end=step_cb,
                  generator=torch.Generator("cpu").manual_seed(1000 + j)).frames[0]
        v = (np.clip(np.asarray(fr), 0, 1) * 255).astype(np.uint8); rec = state["rec"]; state["rec"] = None
    P.save(feat, m, G, pl, rec)
    C.save_video(clip, v, 16)
    C.log(STAGE, f"{n + 1}/{len(todo)} {iid} s{j}: {len(rec)} block-steps {time.time() - t0:.0f}s")
C.done(STAGE, dict(clips=len(todo), layers=LAYERS, steps_at=STEPS_AT, every=a.every, repo=a.repo, dry=a.dry))
