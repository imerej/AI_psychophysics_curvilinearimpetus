#!/usr/bin/env python3
"""Rescoring of every saved LTX clip (Dec 2026 revision of the tracker and the exclusion rules).

Changes from ../pilot/analyze_v2.py + ../pilot/v2/scene_check.py:
  1. Ball colour: the ball is striped, so the tracker (and the two-ball check) uses saturated red, orange and
     yellow pixels (hue 335-65 deg, saturation > 0.45, value > 0.4) instead of red only.
  2. Every exclusion flag is stored (no priority order): lost, degraded, scene, stop, reverse.
     A clip is valid when no flag is set.
  3. The old 'stopped' rule (less than 48 px of forward travel) is replaced by two flags:
     - stop: the ball's speed falls below STOP_FRAC of its input speed for STOP_RUN consecutive tracked frames
       while it is still on screen (it actually stops);
     - reverse: the path turns around or is not smooth: two successive 2-frame displacements of a moving ball
       differ by more than REV_DEG degrees. The first output displacement is compared with the ball's last
       velocity in the input clip, so a ball that comes out going backwards is flagged too.
     A smooth loop (a near-full turn) is not flagged: its heading changes by a few tens of degrees per step.
  Reference ball size: the ball area in the last conditioning frame of the clip itself (the real input frame).
  The direction score (chord angle, 5 deg) is unchanged, and is also kept for flagged clips (label_dir).

  python score_v3.py            # scores every folder in JOBS, writes scored/<job>.csv
"""
import glob, json, math, os, sys
from multiprocessing import Pool

import numpy as np
import imageio.v2 as imageio
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP); sys.path.insert(0, HERE)
import analyze as A  # noqa: E402  (classify thresholds)
from colormask import ball_mask  # noqa: E402

BIG = os.path.join(EXP, "runpod-bigrun")
KAG = os.environ.get("KAG2B", "")          # LTX 2B October clips (Kaggle kernel slide21-gen-v2-all, out/ltx)
MIN_AREA_FRAC, MAX_AREA_FRAC, MAX_MISSING = 0.4, 2.5, 0.25
MAX_CHANGED, MAX_TWO = 0.5, 5
STOP_FRAC, STOP_RUN = 0.2, 6               # speed < 20% of the input speed for 6 tracked frames (0.25 s)
REV_DEG, MOVING_FRAC = 75.0, 0.4           # heading jump > 75 deg between successive 2-frame steps of a moving ball

META = {"orig": os.path.join(BIG, "results-30nov", "stimuli_meta", "original"),
        "matched": os.path.join(BIG, "results-30nov", "stimuli_meta", "matched"),
        "mirror": os.path.join(BIG, "results-6dec", "stimuli_meta", "mirror"),
        "layouts": os.path.join(BIG, "results-6dec", "stimuli_meta", "layouts"),
        "segment": os.path.join(BIG, "results-5dec", "stimuli_meta")}
C30, C5, C6 = (os.path.join(BIG, f"results-{d}", "clips") for d in ("30nov", "5dec", "6dec"))
# job name -> (clip folder, model, prompt); prompt A = "a curved metal tube", B = "a metal tube"
JOBS = {"ltx2b_oct": (KAG, "ltx2b_oct", "A"),
        "ltx13b_a": (f"{C30}/ltx13b", "ltx13b", "A"), "ltx13b_b": (f"{C30}/ltx13b_neutral", "ltx13b", "B"),
        "ltx2b_a": (f"{C30}/ltx2b", "ltx2b", "A"), "ltx2b_b": (f"{C5}/ltx2b_neutral", "ltx2b", "B"),
        "ltx13b_matched_a": (f"{C30}/ltx13b_matched", "ltx13b", "A"), "ltx2b_matched_a": (f"{C30}/ltx2b_matched", "ltx2b", "A"),
        "ltx13b_seg": (f"{C5}/ltx13b_segment", "ltx13b", "B"), "ltx2b_seg": (f"{C5}/ltx2b_segment", "ltx2b", "B"),
        "c13_matched": (f"{C6}/c13_matched", "ltx13b", "A"), "c2_matched": (f"{C6}/c2_matched", "ltx2b", "A"),
        "c13_mirror": (f"{C6}/c13_mirror", "ltx13b", "A"), "c2_mirror": (f"{C6}/c2_mirror", "ltx2b", "A"),
        "c13_orig": (f"{C6}/c13_orig", "ltx13b", "A"), "c2_orig": (f"{C6}/c2_orig", "ltx2b", "A"),
        "c13_seg": (f"{C6}/c13_segment", "ltx13b", "B"), "c2_seg": (f"{C6}/c2_segment", "ltx2b", "B"),
        "c13_straight": (f"{C6}/c13_straight", "ltx13b", "A"), "c2_straight": (f"{C6}/c2_straight", "ltx2b", "A"),
        "c13_straight35": (f"{C6}/c13_straight_s3-5", "ltx13b", "A"),
        "l13_layouts": (f"{C6}/l13_layouts", "ltx13b", "A"), "l2_layouts": (f"{C6}/l2_layouts", "ltx2b", "A"),
        "ltx13b_matched_b": (f"{C6}/ltx13b_matched_neutral", "ltx13b", "B"),
        "ltx13b_mirror": (f"{C6}/ltx13b_mirror", "ltx13b", "A"), "ltx2b_mirror": (f"{C6}/ltx2b_mirror", "ltx2b", "A")}
COND = 33


def load_meta():
    items = {}
    for d in META.values():
        for p in glob.glob(os.path.join(d, "*.json")):
            m = json.load(open(p)); items[m["item_id"]] = m
    return items


def exit_frame(m, sx):
    xy = np.array(m["full_ball_xy_px"], float) * sx; k = m["critical_frame"]; ex = xy[k]
    tan = xy[min(k + 3, len(xy) - 1)] - ex; ang = math.atan2(tan[1], tan[0])
    imp = np.array(m["anomalous_impetus_ball_xy_px"], float) * sx
    d = imp[min(k + 10, len(imp) - 1)] - ex
    side = float(np.sign(math.cos(ang) * d[1] - math.sin(ang) * d[0]) or 1.0)
    return ex, ang, side


def rotate(xy, origin, ang):
    c, s = math.cos(-ang), math.sin(-ang); d = xy - origin
    return np.stack([c * d[:, 0] - s * d[:, 1], s * d[:, 0] + c * d[:, 1]], axis=1) + origin


def track_from(mask, start_xy, ball_r, step):
    T, H, W = mask.shape
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.full((T, 2), np.nan); area = np.zeros(T)
    last = np.asarray(start_xy, float); vel = np.zeros(2); lost = 0
    min_px = max(6, 0.1 * math.pi * ball_r ** 2)
    for t in range(T):
        pred = last + vel * (lost + 1); rad = 1.5 * ball_r + 2.5 * step * (1 + lost)
        x0, x1 = int(max(0, pred[0] - rad)), int(min(W, pred[0] + rad + 1))
        y0, y1 = int(max(0, pred[1] - rad)), int(min(H, pred[1] + rad + 1))
        if x1 <= x0 or y1 <= y0:
            lost += 1; continue
        m = mask[t, y0:y1, x0:x1]
        near = m & (((xx[y0:y1, x0:x1] - pred[0]) ** 2 + (yy[y0:y1, x0:x1] - pred[1]) ** 2) <= rad ** 2)
        n = near.sum()
        if n < min_px:
            lost += 1; continue
        c = np.array([xx[y0:y1, x0:x1][near].mean(), yy[y0:y1, x0:x1][near].mean()])
        out[t] = c; area[t] = n
        vel = (c - last) / (lost + 1) if t else vel
        last = c; lost = 0
    return out, area


def ref_area(mask0, xy, r_guess):
    lab, n = ndimage.label(mask0)
    if n == 0:
        return math.pi * r_guess ** 2
    sizes = np.bincount(lab.ravel()); best, bd = 0, 1e9
    for k in range(1, n + 1):
        if sizes[k] < 20: continue
        ys, xs = np.nonzero(lab == k); d = math.hypot(xs.mean() - xy[0], ys.mean() - xy[1])
        if d < bd: best, bd = k, d
    return float(sizes[best]) if best and bd < 3 * r_guess else math.pi * r_guess ** 2


def scene_stats(frames, mask, ref_i, ball_r):
    gray = frames.astype(np.float32).mean(-1); area = math.pi * ball_r ** 2
    ch, two = [], 0
    for t in range(ref_i + 1, len(frames)):
        near = ndimage.distance_transform_edt(~(mask[t] | mask[ref_i])) < 2.0 * ball_r
        ch.append(((np.abs(gray[t] - gray[ref_i]) > 35) & ~near).sum() / area)
        lab, n = ndimage.label(mask[t])
        if n > 1 and (np.bincount(lab.ravel())[1:] > 0.3 * area).sum() >= 2:
            two += 1
    return float(np.percentile(ch, 90)), two


def motion_flags(xy, start_xy, v_in, step, on_screen, frame=None):
    """stop and reverse flags from the tracked path (frames after the last conditioning frame).
    frame = (W, H, margin): positions within margin of the picture edge (ball partly outside) are ignored."""
    T = len(xy)
    if frame is not None:
        W, H, mg = frame; xy = xy.copy()
        edge = (xy[:, 0] < mg) | (xy[:, 0] > W - mg) | (xy[:, 1] < mg) | (xy[:, 1] > H - mg)
        xy[edge] = np.nan
    # stop: run of tracked frames with speed below STOP_FRAC * step, before the ball leaves the picture
    sp = np.full(T, np.nan)
    for t in range(1, T):
        if np.isfinite(xy[t, 0]) and np.isfinite(xy[t - 1, 0]):
            sp[t] = math.hypot(*(xy[t] - xy[t - 1]))
    sm = np.array([np.nanmean(sp[max(1, t - 1):t + 2]) if np.isfinite(sp[max(1, t - 1):t + 2]).any() else np.nan for t in range(T)])
    run, stop, stop_at = 0, False, None
    for t in range(1, on_screen):
        if np.isfinite(sm[t]) and sm[t] < STOP_FRAC * step:
            run += 1
            if run >= STOP_RUN and not stop:
                stop, stop_at = True, t - STOP_RUN + 1
        elif np.isfinite(sm[t]):
            run = 0
    # reverse: successive 2-frame displacements of a moving ball (and the input velocity first)
    vecs = [np.asarray(v_in, float)]
    P = np.vstack([start_xy, xy])                      # start = ball position in the last conditioning frame
    for t in range(0, len(P) - 2, 2):
        a, b = P[t], P[t + 2]
        if not (np.isfinite(a[0]) and np.isfinite(b[0])):
            continue
        v = b - a
        if np.hypot(*v) >= MOVING_FRAC * 2 * step:
            vecs.append(v)
    rev, rev_deg = False, 0.0
    for u, v in zip(vecs[:-1], vecs[1:]):
        c = np.dot(u, v) / (np.hypot(*u) * np.hypot(*v) + 1e-9)
        dg = math.degrees(math.acos(max(-1.0, min(1.0, c))))
        rev_deg = max(rev_deg, dg)
        if dg > REV_DEG:
            rev = True
    speed_ratio = float(np.nanmedian(sp[1:on_screen]) / step) if np.isfinite(sp[1:on_screen]).any() else float("nan")
    return stop, rev, round(rev_deg, 1), stop_at, speed_ratio, sp


def score_clip(args):
    path, model, prompt, job = args
    items = ITEMS
    item_id, mode, samp = os.path.basename(path)[:-4].split("__")
    m = items[item_id]
    frames = np.stack(imageio.mimread(path, memtest=False))[..., :3]
    H, W = frames.shape[1:3]; sx = W / m["size"][0]; sc = W / 480.0
    mask = ball_mask(frames)
    bxy = np.array(m["full_ball_xy_px"], float) * sx
    step = float(np.nanmedian(np.hypot(*np.diff(bxy, axis=0).T)))
    c_end = m["context_end_frame"]; start_xy = bxy[c_end]
    a0 = ref_area(mask[COND - 1], start_xy, 14 * sx); ball_r = math.sqrt(a0 / math.pi)
    xy, area = track_from(mask[COND - 1:], start_xy, ball_r, step)
    xy, area = xy[1:], area[1:]
    exit_xy, ang, side = exit_frame(m, sx)
    found = np.isfinite(xy[:, 0])
    last_found = int(np.max(np.nonzero(found)[0])) if found.any() else -1
    lp = xy[last_found] if last_found >= 0 else start_xy
    left = lp[0] > W - 2 * ball_r or lp[0] < 2 * ball_r or lp[1] > H - 2 * ball_r or lp[1] < 2 * ball_r
    span = (last_found + 1) if left else len(xy)
    missing = 1 - found[:span].mean() if span else 1.0
    area_frac = float(np.median(area[found]) / a0) if found.any() else 0.0
    # direction score (unchanged rule, but no minimum forward travel: stop/reverse replace it)
    old = (A.MIN_TRAVEL,); A.MIN_TRAVEL = -1e9
    try:
        lab, bend, n = A.classify(rotate(xy, exit_xy, ang), exit_xy, side)
    finally:
        A.MIN_TRAVEL = old[0]
    q = rotate(xy, exit_xy, ang) - exit_xy
    fwd = float(np.nanmax(q[:, 0])) if found.any() else float("nan")
    v_in = bxy[c_end] - bxy[c_end - 2]
    stop, rev, rev_deg, stop_at, speed_ratio, sp = motion_flags(xy, start_xy, v_in, step, span, (W, H, 1.5 * ball_r))
    changed, two = scene_stats(frames, mask, COND - 1, ball_r)
    flags = dict(f_lost=lab == "invalid_lost", f_degraded=bool(area_frac < MIN_AREA_FRAC or area_frac > MAX_AREA_FRAC or missing > MAX_MISSING),
                 f_scene=bool(changed > MAX_CHANGED or two >= MAX_TWO), f_stop=bool(stop), f_reverse=bool(rev))
    which = [k[2:] for k, v in flags.items() if v]
    label_dir = lab if lab != "invalid_lost" else "none"
    # colour degradation: mean saturation and hue spread of the ball pixels after release vs the input frame
    hs = []
    for t in (COND - 1, min(len(frames) - 1, COND + 23), len(frames) - 1):
        px = frames[t][mask[t]].astype(float)
        hs.append(float(px.mean(0)[0] - px.mean(0)[1]) if len(px) else float("nan"))   # red - green: red vs yellow balance
    yellow_share = []
    for t in (COND - 1, len(frames) - 1):
        px = frames[t][mask[t]].astype(float)
        yellow_share.append(float((px[:, 1] / np.maximum(px[:, 0], 1) > 0.55).mean()) if len(px) else float("nan"))
    return dict(job=job, model=model, prompt=prompt, item_id=item_id, shape=item_id.split("_")[2], speed=int(item_id.split("_")[3][1:]),
                mode=mode, sample=samp, label_dir=label_dir, valid=not which, flags="+".join(which) or "none",
                label_strict=label_dir if not which else "invalid_" + "+".join(which), **flags,
                bend_deg=round(bend, 2) if np.isfinite(bend) else "", n_points=n, area_frac=round(area_frac, 2), missing=round(float(missing), 2),
                changed=round(changed, 2), two_ball_frames=two, max_turn_deg=rev_deg, stop_frame=stop_at if stop_at is not None else "",
                speed_ratio=round(speed_ratio, 3), fwd_px=round(fwd, 1), ref_area=round(a0, 1), ball_r=round(ball_r, 2), step=round(step, 2),
                yellow_share_in=round(yellow_share[0], 3), yellow_share_end=round(yellow_share[1], 3),
                speeds=json.dumps([round(x, 2) if np.isfinite(x) else None for x in sp]),
                path=json.dumps([[round(a, 1), round(b, 1)] if np.isfinite(a) else None for a, b in xy]))


ITEMS = load_meta()

if __name__ == "__main__":
    import csv
    out = os.path.join(HERE, "scored"); os.makedirs(out, exist_ok=True)
    jobs = sys.argv[1:] or list(JOBS)
    for job in jobs:
        folder, model, prompt = JOBS[job]
        dst = os.path.join(out, f"{job}.csv")
        if os.path.exists(dst):
            continue
        paths = sorted(glob.glob(os.path.join(folder, "*__clip__*.mp4")))
        with Pool(4) as pool:
            rows = pool.map(score_clip, [(p, model, prompt, job) for p in paths], chunksize=2)
        with open(dst + ".tmp", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        os.replace(dst + ".tmp", dst)
        print(job, len(rows), "valid", sum(r["valid"] for r in rows), flush=True)
