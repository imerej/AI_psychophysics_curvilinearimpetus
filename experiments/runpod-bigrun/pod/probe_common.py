"""Probing study (prepared, NOT run yet): what do LTX 13B and Wan 2.2 encode about the ball inside the DiT?

Capture (stage_probe_ltx.py, stage_probe_wan.py): each clip is generated exactly as in the main run (same prompt, seed,
steps), with forward hooks on every few transformer blocks at two denoising steps. From each hooked block we keep only
the video tokens near the ball, for the conditional (prompted) branch of classifier-free guidance:
  * context latent frames (the ball is still in the tube; LTX only, Wan sees one still): the 3x3 token mean at the
    ball's true position  -> ctx[f] (D,)
  * post-exit latent frames (the model is making the ball up): a KxK token window centred between the true path and
    the impetus path, so the generated ball is inside it whichever way it goes  -> win[f] (K, K, D) + its top-left
    token (row, col)
The generated clip itself is saved too (runs/<stage>/<item>__<mode>__s<j>.mp4), so the scorer can track the ball and
the fit stage can read the tokens AT the generated ball.

Features are float16 in FEATS/<stage>/<item>__s<j>.npz (a few GB in all), outside runs/, so they stay on the pod:
only the fits (small CSV + directions) are downloaded.

Token geometry (checked against diffusers 0.43.0):
  LTX 0.9.7: VAE 32 px spatial, 8x temporal, patch 1 -> 768x512, 81 frames = 11 x 16 x 24 tokens. Latent frame 0 is
             output frame 0; latent f >= 1 covers output frames 8f-7 .. 8f. Output frame i is stimulus frame
             ctx_end - 32 + i (the 33 conditioning frames are the end of the context clip). CFG is batched
             [negative, positive], so the prompted half is batch index -1. Extra conditioning tokens, if any, come
             first, so the video tokens are the last F*H*W.
  Wan 2.2:   VAE 8 px spatial, 4x temporal, patch (1, 2, 2) -> 768x512, 49 frames = 13 x 32 x 48 tokens of 16 px.
             Latent f >= 1 covers output frames 4f-3 .. 4f; output frame i (16 fps) is stimulus frame
             ctx_end + 1.5 i. The pipeline calls the transformer for the prompted branch first, then the negative,
             so we keep the FIRST call of each step. Two experts: transformer (high noise) and transformer_2."""
import math, os
import numpy as np
import common as C

FEATS = os.environ.get("PROBE_FEATS", os.path.join(C.JOB, "probe_feats"))
GEOM = {"ltx": dict(px=32, tstride=8, F=11, H=16, W=24, D=4096, out0=-32, fps_ratio=1.0, win=7),
        "wan": dict(px=16, tstride=4, F=13, H=32, W=48, D=5120, out0=0, fps_ratio=1.5, win=11)}


def latent_center_out(f, g):
    """Output frame at the centre of latent frame f."""
    return 0.0 if f == 0 else g["tstride"] * f - (g["tstride"] - 1) / 2


def stim_frame(m, out_i, g):
    """Stimulus frame (float) shown at output frame out_i."""
    return m["context_end_frame"] + g["out0"] + out_i * g["fps_ratio"]


def path_at(path, t):
    """Point on a per-frame pixel path at (float) frame t, held at its ends."""
    p = np.asarray(path, float); t = float(np.clip(t, 0, len(p) - 1)); i = int(t); a = t - i
    return p[i] if i + 1 >= len(p) else (1 - a) * p[i] + a * p[i + 1]


def kinematics(path, t, fps):
    """True position (px), velocity (px/s), acceleration (px/s^2) and signed curvature (1/px) at frame t."""
    p0, pm, pp = path_at(path, t), path_at(path, t - 2), path_at(path, t + 2)
    v = (pp - pm) / 4 * fps; acc = (pp - 2 * p0 + pm) / 4 * fps * fps
    sp = np.hypot(*v)
    k = (v[0] * acc[1] - v[1] * acc[0]) / max(sp, 1e-6) ** 3 if sp > 1 else 0.0
    return p0, v, acc, k


def plan(m, g):
    """Which latent frames are context / post-exit, and where to look in each (token row, col)."""
    ctx_end, full = m["context_end_frame"], m["ball_xy"]
    imp = m.get("anomalous_impetus_xy") or full
    rows = []
    for f in range(g["F"]):
        t = stim_frame(m, latent_center_out(f, g), g)
        post = t > ctx_end + 0.5
        if not post:
            xy = path_at(full, t)
        else:
            xy = (path_at(full, t) + path_at(imp, t)) / 2
        r = int(np.clip(xy[1] // g["px"], 0, g["H"] - 1)); c = int(np.clip(xy[0] // g["px"], 0, g["W"] - 1))
        rows.append(dict(f=f, t=t, post=post, r=r, c=c))
    return rows


def take(tok, g, pl):
    """tok: (F*H*W, D) video tokens of one block. Returns ctx (n_ctx, D), win (n_post, K, K, D), corners (n_post, 2)."""
    x = tok.reshape(g["F"], g["H"], g["W"], -1)
    K, h = g["win"], g["win"] // 2
    ctx, win, corner = [], [], []
    for p in pl:
        if not p["post"]:
            r0, c0 = max(0, p["r"] - 1), max(0, p["c"] - 1)
            ctx.append(x[p["f"], r0:p["r"] + 2, c0:p["c"] + 2].reshape(-1, x.shape[-1]).float().mean(0))
        else:
            r0 = int(np.clip(p["r"] - h, 0, g["H"] - K)); c0 = int(np.clip(p["c"] - h, 0, g["W"] - K))
            win.append(x[p["f"], r0:r0 + K, c0:c0 + K]); corner.append((r0, c0))
    import torch
    return (torch.stack(ctx).half().cpu().numpy() if ctx else np.zeros((0, x.shape[-1]), np.float16),
            torch.stack(win).half().cpu().numpy() if win else np.zeros((0, K, K, x.shape[-1]), np.float16),
            np.array(corner, int).reshape(-1, 2))


def video_tokens(out, g, cond_index):
    """Block output -> (F*H*W, D) video tokens of the prompted branch."""
    h = out[0] if isinstance(out, (tuple, list)) else out
    h = h[cond_index]
    n = g["F"] * g["H"] * g["W"]
    assert h.shape[0] >= n, f"expected >= {n} tokens, got {tuple(h.shape)}"
    return h[h.shape[0] - n:]


def save(path, m, g, pl, rec):
    """rec: {(layer_key, step): (ctx, win, corner)}"""
    arrs = dict(plan=np.array([[p["f"], p["t"], p["post"], p["r"], p["c"]] for p in pl], float))
    for (lk, st), (ctx, win, corner) in rec.items():
        arrs[f"ctx|{lk}|{st}"] = ctx; arrs[f"win|{lk}|{st}"] = win; arrs[f"corner|{lk}|{st}"] = corner
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez(path + ".part.npz", **arrs); os.replace(path + ".part.npz", path)


def fake_rec(m, g, pl, layers, steps, seed):
    """--dry: random features with a planted, decodable signal (true velocity and the exit curvature), so the fit
    and ablation code can be checked end to end without a GPU."""
    rng = np.random.default_rng(seed); D = 64
    dirs = rng.standard_normal((4, D))
    k_exit = exit_curvature(m)
    rec = {}
    for lk in layers:
        for st in steps:
            ctx, win, corner = [], [], []
            for p in pl:
                _, v, _, _ = kinematics(m["ball_xy"], p["t"], m["fps"])
                if not p["post"]:
                    ctx.append(rng.standard_normal(D) + v[0] / 100 * dirs[0] + v[1] / 100 * dirs[1])
                else:
                    w = rng.standard_normal((g["win"], g["win"], D)) + k_exit * 2000 * dirs[2]
                    win.append(w); corner.append((max(0, p["r"] - g["win"] // 2), max(0, p["c"] - g["win"] // 2)))
            rec[(lk, st)] = (np.array(ctx, np.float16).reshape(-1, D), np.array(win, np.float16).reshape(-1, g["win"], g["win"], D),
                             np.array(corner, int).reshape(-1, 2))
    return rec


def exit_curvature(m):
    """Signed curvature of the tube at the exit (1/px): sweep / 300 px, signed by the side it bends to (image y down)."""
    shape = m["params"]["shape"]
    sweep = float("".join(ch for ch in shape if ch.isdigit()) or 0)
    _, _, side = C.analyze_v2.exit_frame(m)
    return side * math.radians(sweep) / 300.0


def layer_keys(n_blocks, every):
    return list(range(every - 1, n_blocks, every)) + ([n_blocks - 1] if (n_blocks - 1) % every != every - 1 else [])
