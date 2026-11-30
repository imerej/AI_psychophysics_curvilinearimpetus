#!/usr/bin/env python3
"""Scores the Nov 2026 batch (pods p1-p6, BATCH130.md). Three parts, each usable on its own as soon as its pods are back:

  python score_next.py models   # steps 1-2: every generator on the 30 tube items, pooled over pods and the 24 Nov run
  python score_next.py sweep    # step 3: LTX 13B "keeps curving" rate over the curvature x speed grid, logistic fit
  python score_next.py naive    # step 4: trolley drop + pendulum cut, LTX / Wan / Qwen
  python score_next.py all

Inputs: results_next/<pod>/<stage>/ (orchestrate.py), the 24 Nov results (--old, default the project's
bigrun-results folder), stim3d/ (the 30 old items) and stim_next/ (the new ones). Output: results_next/scored/.

models: each model's clips from every pod are linked into one folder (e.g. wan22 = 24 Nov seed 0 + p1 seeds 1-2;
  ltx13b = 24 Nov seeds 0-2 + p5 seeds 3-5 on the 30 old items), then score_bigrun.py scores them with exactly the
  24 Nov rules (tracker, scene check, Fisher test curved vs straight).
sweep: analyze_v2's tracker and labels, as for the tubes; per grid cell the share of valid clips that keep curving,
  then a logistic regression of "keeps curving" on exit curvature (1/px) and speed, clips nested in items (the per-item
  majority is reported too, since the seeds of one item are not independent).
naive: the tracked ball after the release is compared with the true path and the error paths of meta3d.json
  (straight down; for the pendulum also "keeps going round the arc") over the first 0.5 s: label = the nearest path
  if it is within 2 ball radii on average and clearly nearer (< 0.7x) than the others, else 'other'. A continuous
  measure is kept too: forward_ratio = the ball's horizontal travel 0.4 s after the release / the true travel
  (1 = correct, 0 = straight down)."""
import argparse, csv, glob, json, math, os, subprocess, sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(EXP, "pilot")); sys.path.insert(0, EXP)
import analyze_v2  # noqa: E402
import imageio.v2 as imageio  # noqa: E402

NEXT = os.path.join(HERE, "results_next")
OLD = os.environ.get("BIGRUN_RESULTS", "/mnt/project-files/bigrun-results")
STIM = os.path.join(HERE, "stim3d")
STIM_NEXT = os.path.join(HERE, "stim_next")
TUBE_LEN = 300.0                          # scene px; every tube has this length, so exit curvature = sweep / length
# model -> folders whose clips are pooled (relative to --old or results_next/<pod>)
POOL = {"ltx13b": ["old:ltx13b", "p5:ltx13b_more"], "wan22": ["old:wan22", "p1:wan22_more"],
        "cosmos2b": ["old:cosmos2b", "p2:cosmos2b"], "hunyuan15": ["p3:hunyuan15", "q2:hunyuan15"], "kandinsky5": ["p3:kandinsky5", "q3:kandinsky5"],
        "cogvideox": ["p4:cogvideox"], "ltx13b_still": ["p4:ltx13b_still"], "ltx13b_neutral": ["p9:ltx13b_neutral", "q1:ltx13b_neutral"],
        "ltx13b_nodir": ["q1:ltx13b_nodir"], "ltx2b": ["q1:ltx2b"]}
# the matched-height items (q1) are scored on their own stimulus folder: score_next.py matched
MATCHED = {"ltx13b_matched": ["q1:ltx13b_matched"], "ltx2b_matched": ["q1:ltx2b_matched"]}
NAIVE = {"ltx13b_naive": ("clip", 33, 24), "wan22_naive": ("still", 1, 16)}


def link_tree(dst, sources, pattern="*.mp4"):
    os.makedirs(dst, exist_ok=True)
    n = 0
    for src in sources:
        for p in sorted(glob.glob(os.path.join(src, pattern))):
            q = os.path.join(dst, os.path.basename(p))
            if not os.path.lexists(q):
                os.symlink(os.path.abspath(p), q); n += 1
    return n


def folder(spec, old):
    where, sub = spec.split(":")
    return os.path.join(old, sub) if where == "old" else os.path.join(NEXT, where, sub)


def merged_stim(out, dirs, fams):
    """One stimulus tree (symlinks) over several folders, e.g. the 30 old + the 72 new tube items."""
    for d in dirs:
        for fam in fams:
            for p in sorted(glob.glob(os.path.join(d, fam, "*"))):
                q = os.path.join(out, fam, os.path.basename(p))
                if os.path.isdir(p) and not os.path.lexists(q):
                    os.makedirs(os.path.dirname(q), exist_ok=True); os.symlink(os.path.abspath(p), q)
    return out


# ------------------------------------------------------------------ steps 1-2: models on the 30 tube items
def models(a):
    base = os.path.join(a.out, "models_pooled"); n = 0
    for model, specs in POOL.items():
        n += link_tree(os.path.join(base, model), [folder(s, a.old) for s in specs])
    print(f"pooled {n} clips into {base}")
    cmd = [sys.executable, os.path.join(HERE, "score_bigrun.py"), "--results", base, "--stim", a.stim,
           "--out", os.path.join(a.out, "models")] + (["--no-scene"] if a.no_scene else [])
    subprocess.run(cmd, check=True)


# ------------------------------------------------------------------ step 3: curvature x speed sweep
def sweep_of(shape):
    return 0 if shape == "straight" else int(shape[1:]) if shape.startswith("c") else None


def logistic(X, y, iters=50):
    """Plain Newton-Raphson logistic regression (intercept added); returns coefficients and standard errors."""
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(len(b))
        step = np.linalg.solve(H, X.T @ (y - p)); b += step
        if np.abs(step).max() < 1e-8: break
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return b, se


def sweep(a):
    stim = merged_stim(os.path.join(a.out, "stim_sweep"), [a.stim, a.stim_next], ["A1"])
    items = analyze_v2.load_items(stim)
    gen = os.path.join(a.out, "sweep_pooled")
    link_tree(gen, [os.path.join(a.old, "ltx13b"), os.path.join(NEXT, "p5", "ltx13b"), os.path.join(NEXT, "p5", "ltx13b_more")])
    rows = analyze_v2.score_model(items, gen, "ltx13b", {"ltx13b_clip": 33})
    if not a.no_scene:
        out = subprocess.run([sys.executable, os.path.join(EXP, "pilot", "v2", "scene_check.py"), "--inputs", stim,
                              "--gen", gen, "--mode", "clip", "--cond", "33"], capture_output=True, text=True, check=True)
        sc = {(r["item_id"], r["sample"]): r for r in csv.DictReader(out.stdout.splitlines()) if r["kind"] == "gen"}
        for r in rows:
            s = sc.get((r["item_id"], r["sample"]))
            bad = s and (float(s["changed"]) > 0.5 or int(s["two_ball_frames"]) >= 5)
            r["label"] = "invalid_scene" if bad and not r["label"].startswith("invalid") else r["label"]
    rows = [r for r in rows if sweep_of(r["shape"]) is not None]           # the spiral is not on the grid
    for r in rows:
        r["sweep_deg"] = sweep_of(r["shape"]); r["curvature"] = math.radians(r["sweep_deg"]) / TUBE_LEN
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "sweep_per_clip.csv"), "w", newline="") as fh:
        cols = [c for c in rows[0] if c != "path"] if rows else []
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    cells = defaultdict(list)
    for r in rows:
        cells[(r["sweep_deg"], int(r["speed"]))].append(r["label"])
    sweeps = sorted({k[0] for k in cells}); speeds = sorted({k[1] for k in cells})
    L = ["# Curvature x speed sweep, LTX-Video 13B (clip mode)", "",
         "Cells: % of valid clips that keep curving (valid / total). Exit curvature = sweep / 300 px.", "",
         "| sweep (curvature 1/px) | " + " | ".join(f"{v} px/s" for v in speeds) + " | all |", "|---" * (len(speeds) + 2) + "|"]
    summ = []
    for s in sweeps:
        line, allv = [], []
        for v in speeds:
            labs = cells.get((s, v), []); val = [l for l in labs if not l.startswith("invalid")]; allv += val
            k = sum(l == "impetus" for l in val)
            line.append(f"{100 * k / len(val):.0f}% ({len(val)}/{len(labs)})" if val else "–")
            summ.append(dict(sweep_deg=s, curvature=round(math.radians(s) / TUBE_LEN, 5), speed=v, n_total=len(labs),
                             n_valid=len(val), n_curving=k, pct_curving=round(100 * k / len(val), 1) if val else ""))
        k = sum(l == "impetus" for l in allv)
        L.append(f"| {s} deg ({math.radians(s) / TUBE_LEN:.4f}) | " + " | ".join(line) + f" | {100 * k / max(len(allv), 1):.0f}% ({len(allv)}) |")
    with open(os.path.join(a.out, "sweep_summary.csv"), "w", newline="") as fh:
        if summ: w = csv.DictWriter(fh, fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
    val = [r for r in rows if not r["label"].startswith("invalid")]
    if len(val) > 10:
        X = np.array([[r["curvature"] * 100, (int(r["speed"]) - 140) / 100] for r in val])     # per 0.01/px, per 100 px/s
        y = np.array([r["label"] == "impetus" for r in val], float)
        b, se = logistic(X, y)
        L += ["", f"Logistic fit on {len(val)} valid clips: logit P(keeps curving) = {b[0]:.2f} "
                  f"+ {b[1]:.2f} (SE {se[1]:.2f}) x curvature[per 0.01/px] + {b[2]:.2f} (SE {se[2]:.2f}) x speed[per 100 px/s]."]
        maj = defaultdict(list)
        for r in val: maj[r["item_id"]].append(r)
        Xi = np.array([[v[0]["curvature"] * 100, (int(v[0]["speed"]) - 140) / 100] for v in maj.values()])
        yi = np.array([sum(r["label"] == "impetus" for r in v) > len(v) / 2 for v in maj.values()], float)
        if len(set(yi)) > 1:
            bi, sei = logistic(Xi, yi)
            L.append(f"Per-item majority ({len(yi)} items; the safer test, seeds of one item are not independent): "
                     f"curvature slope {bi[1]:.2f} (SE {sei[1]:.2f}), speed slope {bi[2]:.2f} (SE {sei[2]:.2f}).")
    open(os.path.join(a.out, "sweep.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


# ------------------------------------------------------------------ step 4: trolley drop + pendulum cut
def naive_items(stim):
    sys.path.insert(0, os.path.join(HERE, "pod")); os.environ["STIM_DIR"] = stim
    import importlib, common, common_naive
    importlib.reload(common); importlib.reload(common_naive)
    return common_naive


def classify_naive(xy_gen, fps, m, sx, r):
    """xy_gen: tracked centres after the release, frame i at t = (i + 1) / fps. Returns label, distances, forward_ratio."""
    k = m["critical_frame"]; paths = {"correct": m["full_ball_xy_px"]}
    for v in m.get("versions", []):
        if v.startswith("anomalous"):
            paths[v.replace("anomalous_", "")] = m[v + "_ball_xy_px"]
    t = (np.arange(len(xy_gen)) + 1) / fps
    use = t <= 0.5
    d = {}
    for name, p in paths.items():
        p = np.array(p, float) * sx
        idx = np.clip(np.round(k + t[use] * m["fps"]).astype(int), 0, len(p) - 1)
        diff = np.hypot(*(xy_gen[use] - p[idx]).T)
        ok = np.isfinite(diff)
        d[name] = float(diff[ok].mean() / r) if ok.sum() >= 3 else float("nan")
    fr = float("nan")
    true = np.array(m["full_ball_xy_px"], float) * sx
    j = int(round(0.4 * fps)) - 1
    if 0 <= j < len(xy_gen) and np.isfinite(xy_gen[j, 0]):
        dx_true = true[min(k + int(round(0.4 * m["fps"])), len(true) - 1), 0] - true[k, 0]
        start = true[k, 0]
        if abs(dx_true) > r:
            fr = float((xy_gen[j, 0] - start) / dx_true)
    fin = {n: v for n, v in d.items() if math.isfinite(v)}
    if not fin:
        return "invalid_lost", d, fr
    best = min(fin, key=fin.get); others = [v for n, v in fin.items() if n != best]
    if fin[best] <= 2.0 and all(fin[best] < 0.7 * v for v in others):
        return best, d, fr
    return "other", d, fr


def naive(a):
    N = naive_items(a.stim_next)
    items = N.items()
    rows = []
    for model, (mode, cond, fps) in NAIVE.items():
        for path in sorted(glob.glob(os.path.join(NEXT, "p6", model, "*.mp4"))):
            iid, md, samp = os.path.basename(path)[:-4].split("__")
            m = items.get(iid)
            if m is None: continue
            fr = np.stack(imageio.mimread(path, memtest=False))[..., :3]
            sx = fr.shape[2] / m["size"][0]; r = m["ball_radius"] * sx
            xy0 = np.array(m["full_ball_xy_px"][m["context_end_frame"]]) * sx
            step = max(4.0, float(np.nanmedian(np.hypot(*np.diff(np.array(m["full_ball_xy_px"], float), axis=0).T))) * sx * 24 / fps)
            xy, area = analyze_v2.track_from(fr[cond - 1:], xy0, r, step)
            xy = xy[1:]
            label, d, fwd = classify_naive(xy, fps, m, sx, r)
            rows.append(dict(model=model, item_id=iid, family=m["family"], condition=m["params"]["condition"], sample=samp,
                             label=label, forward_ratio=round(fwd, 2) if math.isfinite(fwd) else "",
                             **{f"dist_{n}": round(v, 2) for n, v in d.items()}))
    vlm = os.path.join(NEXT, "p6", "vlm_naive", "answers.csv")
    if os.path.exists(vlm):
        for r in csv.DictReader(open(vlm)):
            lab = {"ahead": "correct", "parabola": "correct", "below": "straight_down", "straight_down": "straight_down",
                   "arc": "impetus", "behind": "other"}.get(r["choice"], "invalid")
            if r["family"] == "B1" and r["condition"] == "u0":
                lab = {"below": "correct", "ahead": "other", "behind": "other"}.get(r["choice"], "invalid")
            if r["family"] == "A3" and r["condition"] == "turning":
                lab = {"straight_down": "correct", "parabola": "other", "arc": "impetus"}.get(r["choice"], "invalid")
            rows.append(dict(model="qwen72b_vlm", item_id=r["item_id"], family=r["family"], condition=r["condition"],
                             sample=r["order"], label=lab, forward_ratio=""))
    os.makedirs(a.out, exist_ok=True)
    cols = sorted({c for r in rows for c in r}, key=lambda c: (c.startswith("dist_"), c))
    with open(os.path.join(a.out, "naive_per_clip.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
    by = defaultdict(list)
    for r in rows: by[(r["model"], r["family"], r["condition"])].append(r)
    L = ["# Other naive-physics errors: trolley drop (B1) and pendulum cut (A3)", "",
         "Label = nearest path over the first 0.5 s after the release (see score_next.py). 'straight_down' is the human "
         "error in both families; 'impetus' (pendulum) = keeps going round the arc. At u0 and at the turning point the "
         "correct answer IS straight down.", "",
         "| model | family | condition | n valid | correct | straight down | impetus (arc) | other | median forward ratio |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (model, fam, cond), rs in sorted(by.items()):
        v = [r for r in rs if not r["label"].startswith("invalid")]; c = Counter(r["label"] for r in v)
        f = [float(r["forward_ratio"]) for r in v if r.get("forward_ratio") not in ("", None)]
        pc = lambda k: f"{100 * c[k] / len(v):.0f}%" if v else "–"
        L.append(f"| {model} | {fam} | {cond} | {len(v)}/{len(rs)} | {pc('correct')} | {pc('straight_down')} | "
                 f"{pc('impetus')} | {pc('other')} | {np.median(f):.2f} |" if f else
                 f"| {model} | {fam} | {cond} | {len(v)}/{len(rs)} | {pc('correct')} | {pc('straight_down')} | {pc('impetus')} | {pc('other')} | – |")
    open(os.path.join(a.out, "naive.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


# ------------------------------------------------------------------ round 2 (30 Nov): prompt and layout controls
STIM_MATCHED = os.environ.get("STIM_MATCHED_DIR", os.path.join(HERE, "stim_matched"))


def fisher(a1, n1, a2, n2, alt="two-sided"):
    from scipy.stats import fisher_exact
    if not n1 or not n2:
        return float("nan")
    return fisher_exact([[a1, n1 - a1], [a2, n2 - a2]], alternative=alt)[1]


def tally(rows, key="label_strict"):
    v = [r for r in rows if not r[key].startswith("invalid")]
    return sum(r[key] == "impetus" for r in v), len(v), len(rows)


def fmt(k, n, t):
    return f"{100 * k / n:.0f}% ({k}/{n}, {t - n} invalid)" if n else f"– (0/{t} valid)"


def bend_of(r):
    """Bend direction in the image at the exit: odd seeds bend DOWN, even seeds UP (stimgen: turn = +1 for odd)."""
    return "down" if int(r["item_id"].rsplit("_s", 1)[1]) % 2 else "up"


def controls(a):
    """LTX prompt controls (q1): original 13B vs 'a metal tube' vs no direction, and 2B on the same pod, from the
    per-clip scores that `models` wrote (same tracker, same scene check)."""
    pc = os.path.join(a.out, "models", "per_clip.csv")
    rows = list(csv.DictReader(open(pc)))
    L = ["# LTX prompt controls (round 2)", "",
         "Keeps curving = share of valid clips (tracker + scene check) whose path bends the way the tube bent.",
         "Curved = c90, c180, c270, spiral; straight = the straight-tube control. Fisher one-sided, curved > straight.", "",
         "| Model / prompt | curved tubes | straight control | p |", "|---|---|---|---|"]
    by = defaultdict(list)
    for r in rows:
        by[r["model"]].append(r)
    names = {"ltx13b": "13B, original prompt ('a curved metal tube' + direction)",
             "ltx13b_neutral": "13B, 'a metal tube' + direction", "ltx13b_nodir": "13B, 'a metal tube', no direction",
             "ltx2b": "2B (this pod), original prompt"}
    cur = {}
    for mdl, nm in names.items():
        rs = by.get(mdl, [])
        if not rs:
            continue
        c = tally([r for r in rs if r["shape"] != "straight"]); st = tally([r for r in rs if r["shape"] == "straight"])
        cur[mdl] = c
        L.append(f"| {nm} | {fmt(*c)} | {fmt(*st)} | {fisher(c[0], c[1], st[0], st[1], 'greater'):.2g} |")
    if "ltx13b" in cur:
        L += ["", "Original vs each control on the curved tubes (Fisher two-sided):"]
        for mdl in ("ltx13b_neutral", "ltx13b_nodir"):
            if mdl in cur:
                L.append(f"- {names[mdl]}: p = {fisher(cur['ltx13b'][0], cur['ltx13b'][1], cur[mdl][0], cur[mdl][1]):.2g}")
    L += ["", "By layout (curved tubes): seeds 1 and 3 exit HIGH in the image and bend DOWN; seed 2 exits LOW and bends UP.", "",
          "| Model / prompt | bend down, exit high | bend up, exit low |", "|---|---|---|"]
    for mdl, nm in names.items():
        rs = [r for r in by.get(mdl, []) if r["shape"] != "straight"]
        if rs:
            L.append(f"| {nm} | {fmt(*tally([r for r in rs if bend_of(r) == 'down']))} | {fmt(*tally([r for r in rs if bend_of(r) == 'up']))} |")
    open(os.path.join(a.out, "controls.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


def matched(a):
    """Matched-height items (q1): every exit at mid height; odd seeds bend down, even seeds up. Scored with the same
    rules (score_bigrun.py, scene check included) against their own stimulus folder."""
    base = os.path.join(a.out, "matched_pooled"); n = 0
    for model, specs in MATCHED.items():
        n += link_tree(os.path.join(base, model), [folder(s, a.old) for s in specs])
    print(f"pooled {n} clips into {base}")
    out = os.path.join(a.out, "matched")
    subprocess.run([sys.executable, os.path.join(HERE, "score_bigrun.py"), "--results", base, "--stim", a.stim_matched,
                    "--out", out] + (["--no-scene"] if a.no_scene else []), check=True)
    rows = list(csv.DictReader(open(os.path.join(out, "per_clip.csv"))))
    L = ["# Matched-height layout test (round 2)", "",
         "24 new items: c270 and spiral tubes whose exit is always at mid height of the image (like the straight tubes),",
         "each layout made twice, bending DOWN (odd seeds) or UP (even seeds), at speeds 120 and 200 px/s. If the bending",
         "of the original items came from 'falls down the image' it would show only for down; if it came from drifting",
         "to the middle it would not show at all (the exit is already in the middle); keeping the tube's curve predicts both.", "",
         "| Model | bend down | bend up | p (down vs up, two-sided) |", "|---|---|---|---|"]
    by = defaultdict(list)
    for r in rows:
        by[r["model"]].append(r)
    for mdl in sorted(by):
        d = tally([r for r in by[mdl] if bend_of(r) == "down"]); u = tally([r for r in by[mdl] if bend_of(r) == "up"])
        L.append(f"| {mdl} | {fmt(*d)} | {fmt(*u)} | {fisher(d[0], d[1], u[0], u[1]):.2g} |")
    L += ["", "By shape and speed (keeps curving, valid clips):", "", "| Model | shape | speed | down | up |", "|---|---|---|---|---|"]
    for mdl in sorted(by):
        for shp in ("c270", "spiral"):
            for spd in ("120", "200"):
                rs = [r for r in by[mdl] if r["shape"] == shp and str(r["speed"]) == spd]
                L.append(f"| {mdl} | {shp} | {spd} | {fmt(*tally([r for r in rs if bend_of(r) == 'down']))} | "
                         f"{fmt(*tally([r for r in rs if bend_of(r) == 'up']))} |")
    open(os.path.join(a.out, "matched.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["models", "sweep", "naive", "controls", "matched", "all"])
    ap.add_argument("--stim-matched", default=STIM_MATCHED)
    ap.add_argument("--old", default=OLD, help="24 Nov results (folders ltx13b/, wan22/, cosmos2b/ ...)")
    ap.add_argument("--stim", default=STIM); ap.add_argument("--stim-next", default=STIM_NEXT)
    ap.add_argument("--out", default=os.path.join(NEXT, "scored"))
    ap.add_argument("--no-scene", action="store_true")
    a = ap.parse_args()
    for w in (["models", "sweep", "naive"] if a.what == "all" else [a.what]):
        print(f"\n===== {w} ====="); globals()[w](a)


if __name__ == "__main__":
    main()
