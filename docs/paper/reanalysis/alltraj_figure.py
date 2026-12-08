#!/usr/bin/env python3
"""Figure 2: every LTX 13B and 2B path on the 30 original scenes (all seeds pooled in results-6dec), exit-aligned,
one panel per tube shape. Labels after the tracker and the scene check.
  python alltraj_figure.py [out_stem]   (default: ../figures/fig2_alltraj)"""
import csv, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(HERE, "..", "..", "..", "experiments", "runpod-bigrun")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "figures", "fig2_alltraj")
import importlib.util
spec = importlib.util.spec_from_file_location("seg", os.path.join(HERE, "segment_figure.py"))
src = open(os.path.join(HERE, "segment_figure.py")).read().split("rows = [")[0]
ns = {"__file__": os.path.join(HERE, "segment_figure.py")}; exec(src, ns); aligned = ns["aligned"]
META = {}
def meta(i):
    if i not in META: META[i] = json.load(open(os.path.join(EXP, "stim3d", "A1", i, "meta3d.json")))
    return META[i]
rows = list(csv.DictReader(open(os.path.join(EXP, "results-6dec", "per_clip_orig.csv"))))
SH = [("straight", "straight (control)"), ("c90", "90° arc"), ("c180", "180° arc"), ("c270", "270° arc"), ("spiral", "spiral")]
col = {"impetus": "#d6427a", "no_bias": "#2a78d6", "centrifugal": "#eb6834"}
fig, axs = plt.subplots(2, 5, figsize=(12, 5.2), sharex=True, sharey=True)
for i, (mdl, name) in enumerate([("ltx13b", "LTX-Video 13B"), ("ltx2b", "LTX-Video 2B")]):
    for j, (sh, title) in enumerate(SH):
        ax = axs[i, j]; g = [r for r in rows if r["model"] == mdl and r["shape"] == sh]
        m0 = meta(f"A1_tube_{sh}_v120_s1")
        f = aligned(np.array(m0["anomalous_impetus_ball_xy_px"], float)[m0["critical_frame"]:], m0)
        ax.plot(f[:, 0], f[:, 1], color="#888", lw=1, ls="--")
        for r in g:
            if not r["path"]: continue
            p = np.array([q if q is not None else [np.nan, np.nan] for q in json.loads(r["path"])], float)
            q = aligned(p, meta(r["item_id"])); q = q[np.isfinite(q[:, 0]) & (q[:, 0] >= -5)]
            if len(q) < 2: continue
            v = not r["label_strict"].startswith("invalid")
            if v: ax.plot(q[:, 0], q[:, 1], color=col.get(r["label_strict"], "#999"), lw=.8, alpha=.6)
        ax.axhline(0, color="#1a7f37", lw=1.4); ax.set_xlim(-10, 300); ax.set_ylim(-120, 220)
        val = [r for r in g if not r["label_strict"].startswith("invalid")]
        dev = ("impetus", "centrifugal") if sh == "straight" else ("impetus",)   # straight: deviating either way
        k = sum(r["label_strict"] in dev for r in val)
        ax.text(.97, .04, f"{k}/{len(val)} {'deviating' if sh == 'straight' else 'toward'} ({k / max(len(val), 1):.0%})", transform=ax.transAxes, ha="right", fontsize=8)
        if i == 0: ax.set_title(title, fontsize=10)
        if j == 0: ax.set_ylabel(name + "\n+ toward the bend (px)", fontsize=9)
        if i == 1: ax.set_xlabel("along exit tangent (px)", fontsize=8)
        ax.tick_params(labelsize=7)
h = [Line2D([], [], color=c, lw=1.5) for c in col.values()] + [Line2D([], [], color="#888", ls="--"), Line2D([], [], color="#1a7f37", lw=1.5)]
fig.legend(h, ["toward the bend", "tangent-aligned", "opposite side", "curved reference path", "true (tangent) path"], loc="lower center", ncol=5, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, .06, 1, 1)); fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=130)
print("ok")
