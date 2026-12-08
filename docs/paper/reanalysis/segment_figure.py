#!/usr/bin/env python3
"""Figure 5 (straight end section): every LTX 13B and 2B path, exit-aligned, one panel per straight length L.
Reads results-6dec/per_clip_segment.csv (6 seeds) and results-5dec/stimuli_meta/. Labels after the scene check.
  python segment_figure.py [out_stem]   (default: ../figures/fig5_segment)"""
import csv, json, math, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..", "..", "..", "experiments", "runpod-bigrun", "results-5dec")       # stimulus meta
R6 = os.path.join(HERE, "..", "..", "..", "experiments", "runpod-bigrun", "results-6dec")      # pooled clips (6 seeds)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "figures", "fig5_segment")
META = {f[:-5]: json.load(open(os.path.join(R, "stimuli_meta", f))) for f in os.listdir(os.path.join(R, "stimuli_meta"))}


def frame(m):
    """Exit point, exit heading and the side the arc turned to (as analyze_v2.exit_frame for 3D items)."""
    xy = np.array(m["full_ball_xy_px"], float); k = m["critical_frame"]; ex = xy[k]
    tan = xy[min(k + 3, len(xy) - 1)] - ex; ang = math.atan2(tan[1], tan[0])
    d = np.array(m["anomalous_impetus_ball_xy_px"], float)[min(k + 10, len(xy) - 1)] - ex
    return ex, ang, float(np.sign(math.cos(ang) * d[1] - math.sin(ang) * d[0]) or 1.0)


def aligned(pts, m):
    ex, ang, side = frame(m); c, s = math.cos(-ang), math.sin(-ang)
    q = (pts - ex) @ np.array([[c, s], [-s, c]]); q[:, 1] *= side
    return q


rows = [dict(r, model=r["model"] + "_segment") for r in csv.DictReader(open(os.path.join(R6, "per_clip_segment.csv")))]
Ls = [0, 28, 56, 112, 168]; col = {"impetus": "#d6427a", "no_bias": "#2a78d6", "centrifugal": "#eb6834"}
fig, axs = plt.subplots(2, 5, figsize=(11, 4.6), sharex=True, sharey=True)
for i, (mdl, name) in enumerate([("ltx13b_segment", "LTX-Video 13B"), ("ltx2b_segment", "LTX-Video 2B")]):
    for j, L in enumerate(Ls):
        ax = axs[i, j]; g = [r for r in rows if r["model"] == mdl and r["shape"] == f"c270L{L}"]
        m0 = META[f"A1_tube_c270L{L}_v120_s1"]
        f = aligned(np.array(m0["anomalous_impetus_ball_xy_px"], float)[m0["critical_frame"]:], m0)
        ax.plot(f[:, 0], f[:, 1], color="#888", lw=1, ls="--")
        for r in g:
            if not r["path"]: continue
            p = np.array([q if q is not None else [np.nan, np.nan] for q in json.loads(r["path"])], float)
            q = aligned(p, META[r["item_id"]]); q = q[np.isfinite(q[:, 0]) & (q[:, 0] >= -5)]
            if len(q) < 2: continue
            v = not r["label_strict"].startswith("invalid")
            ax.plot(q[:, 0], q[:, 1], color=col.get(r["label_strict"], "#999") if v else "#bbb", lw=.8 if v else .5,
                    ls="-" if v else ":", alpha=.7)
        ax.axhline(0, color="#1a7f37", lw=1.2); ax.set_xlim(-10, 260); ax.set_ylim(-100, 200)
        val = [r for r in g if not r["label_strict"].startswith("invalid")]
        ax.text(.97, .04, f"{sum(r['label_strict'] == 'impetus' for r in val)}/{len(val)} toward", transform=ax.transAxes,
                ha="right", fontsize=8)
        if i == 0: ax.set_title(f"straight run {L} px" if L else "no straight run", fontsize=9)
        if j == 0: ax.set_ylabel(name + "\n+ toward the arc's bend (px)", fontsize=8)
        if i == 1: ax.set_xlabel("along exit tangent (px)", fontsize=8)
        ax.tick_params(labelsize=7)
h = [Line2D([], [], color=c, lw=1.5) for c in col.values()] + [Line2D([], [], color="#bbb", ls=":"),
                                                                Line2D([], [], color="#888", ls="--"), Line2D([], [], color="#1a7f37", lw=1.5)]
fig.legend(h, ["toward the bend", "straight", "opposite side", "excluded", "curved reference path", "true path"], loc="lower center",
           ncol=6, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, .06, 1, 1)); fig.savefig(OUT + ".pdf")
