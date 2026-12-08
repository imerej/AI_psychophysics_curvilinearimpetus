"""Second reanalysis of existing outputs (no model is run, no stimulus made), written for the review of 29 Nov 2026.

  STIM_DIR=/path/to/stim3d python reanalyze2.py        (v2 renders, 768x512, 24 fps; get_stimuli.sh downloads them)

R7   outcome flow: every attempt in one mutually exclusive category
R8   exclusion bounds that keep the item as the unit (adverse reassignment, then item majority, then Fisher)
R9   equal-weight contrast inside the six layout x speed blocks, with an exact within-block permutation test
R10  what the original score measures: release direction, accumulated turning, early vs late turning
R11  validation of both scores on synthetic tracks of known geometry, with tracker-like noise
R12  explicit baseline predictors (tangent, constant curvature, decaying curvature) compared with each path
R13  small VLMs: geometry choices against a letter-only response rule
R14  V-JEPA 2: every calibration check (freeze, vanish, reverse) at both token sets
Writes results2.json, tables2.md and figS3_geometry.pdf / figS4_baselines.pdf."""
import json, math, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import fisher_exact

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
EXP = os.path.join(REPO, "experiments")
BIG = os.path.join(EXP, "runpod-bigrun", "results-24nov")
PILOT = os.path.join(EXP, "pilot", "v2")
VLMS = os.path.join(EXP, "vlm-small")
STIM = os.environ.get("STIM_DIR", os.path.join(EXP, "runpod-bigrun", "stim3d"))
FIG = os.path.join(HERE, "..", "figures")
sys.path.insert(0, os.path.join(EXP, "pilot")); sys.path.insert(0, EXP)
import analyze as A          # noqa: E402  classify(): the original score
import analyze_v2 as A2      # noqa: E402  load_items(), exit_frame(), rotate()

rng = np.random.default_rng(1)
SHAPES = ["straight", "c90", "c180", "c270", "spiral"]
VALID = ["impetus", "no_bias", "centrifugal"]
NAMES = {"ltx2b": "LTX-Video 2B", "ltx13b": "LTX-Video 13B", "wan22": "Wan 2.2"}
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, MUTED, GRID = "#1f1f1d", "#6b6a64", "#e1e0d9"
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c3c2b7", "xtick.color": MUTED, "ytick.color": MUTED, "pdf.fonttype": 42})
R = {}; md = []
A.MIN_TRAVEL = 30.0 * 768 / 480          # the scaling analyze_v2.score_model applies for 768-px frames

big = pd.read_csv(f"{BIG}/per_clip.csv")
l2 = pd.read_csv(f"{PILOT}/results_all/per_clip_strict.csv")
l2 = l2[(l2.model == "ltx") & (l2["mode"] == "clip")].copy(); l2["model"] = "ltx2b"
gen = pd.concat([l2, big], ignore_index=True)
gen["curved"] = gen["shape"] != "straight"
gen["valid"] = gen.label_strict.isin(VALID)
gen["event"] = (gen.label_strict == "impetus") | (~gen.curved & (gen.label_strict == "centrifugal"))   # straight: either side
gen["layout"] = gen.item_id.str.split("_").str[-1]
gen["block"] = gen.speed.astype(str) + "_" + gen.layout


def fisher_greater(a, b, c, d):
    return fisher_exact([[a, b], [c, d]], alternative="greater").pvalue


# ---------- R7: outcome flow ----------
md.append("## R7. Outcome of every attempt (mutually exclusive)\n")
md.append("Valid: toward the bend (> +5°), tangent-aligned (±5°), opposite side (< −5°). Invalid: generated-scene failures "
          "(scene changed or second ball; ball stopped) and tracking/quality failures (degraded, lost).\n")
md.append("| Model | Tubes | Attempts | Toward bend | Tangent | Opposite | Scene changed | Stopped | Degraded | Lost |\n|---|---|---|---|---|---|---|---|---|---|")
R["R7"] = {}
CAT = [("impetus", "Toward bend"), ("no_bias", "Tangent"), ("centrifugal", "Opposite"), ("invalid_scene", "Scene"),
       ("invalid_stopped", "Stopped"), ("invalid_degraded", "Degraded"), ("invalid_lost", "Lost")]
for m in NAMES:
    for cond, sub in [("curved", gen[(gen.model == m) & gen.curved]), ("straight", gen[(gen.model == m) & ~gen.curved])]:
        cnt = {k: int((sub.label_strict == k).sum()) for k, _ in CAT}
        assert sum(cnt.values()) == len(sub), (m, cond, sub.label_strict.unique())
        R["R7"][f"{m}|{cond}"] = dict(n=len(sub), **cnt)
        md.append(f"| {NAMES[m]} | {cond} | {len(sub)} | " + " | ".join(str(cnt[k]) for k, _ in CAT) + " |")

# ---------- R8: item-level exclusion bounds ----------
md.append("\n## R8. Exclusion bounds with the item as the unit\n")
md.append("Item rule (as in the primary test): an item counts as an event item when more than half of its valid clips are "
          "events; ties count as non-events; an item with no valid clip is left out. Adverse bound: every invalid curved "
          "attempt becomes a non-event and every invalid straight attempt becomes an event, so every item enters.\n")
md.append("| Model | primary: curved / straight event items, p | adverse bound: curved / straight, p | items left out of the primary test |\n|---|---|---|---|")
R["R8"] = {}


def item_major(d, adverse=False):
    d = d.copy()
    if adverse:
        d.loc[~d.valid & d.curved, "event"] = False
        d.loc[~d.valid & ~d.curved, "event"] = True
        d["valid"] = True
    v = d[d.valid]
    it = v.groupby(["item_id", "curved"]).event.agg(["sum", "count"]).reset_index()
    it["maj"] = it["sum"] / it["count"] > .5
    return it


for m in NAMES:
    d = gen[gen.model == m]
    out = {}
    for key, adv in [("primary", False), ("adverse", True)]:
        it = item_major(d, adv)
        c, s = it[it.curved], it[~it.curved]
        p = fisher_greater(int(c.maj.sum()), int((~c.maj).sum()), int(s.maj.sum()), int((~s.maj).sum()))
        out[key] = dict(curved=(int(c.maj.sum()), len(c)), straight=(int(s.maj.sum()), len(s)), p=p)
    dropped = sorted(set(d.item_id) - set(item_major(d).item_id))
    out["dropped"] = dropped
    R["R8"][m] = out
    f = lambda x: f"{x['curved'][0]}/{x['curved'][1]} vs {x['straight'][0]}/{x['straight'][1]}, p = {x['p']:.3g}"
    md.append(f"| {NAMES[m]} | {f(out['primary'])} | {f(out['adverse'])} | {', '.join(x.replace('A1_tube_', '') for x in dropped) or 'none'} |")

# ---------- R9: within-block contrast ----------
md.append("\n## R9. Equal-weight contrast inside the six layout × speed blocks\n")
md.append("Each block holds the same layout and speed in all five shapes. Estimand: the mean over blocks of (mean event rate "
          "of the block's curved items − event rate of its straight item), each item weighted equally, rates among valid "
          "clips. Exact test: under the null that shape does not matter inside a block, which of the block's five items "
          "is the straight one is exchangeable; all 5^6 relabellings are enumerated (one-sided). Blocks whose straight "
          "item has no valid clip are dropped, and so are items with no valid clip.\n")
md.append("| Model | blocks used | per-block contrasts | mean contrast | exact within-block p |\n|---|---|---|---|---|")
R["R9"] = {}
import itertools
for m in NAMES:
    v = gen[(gen.model == m) & gen.valid]
    it = v.groupby(["block", "item_id", "curved"]).event.mean().reset_index()
    blocks = []
    for b, g in it.groupby("block"):
        if (~g.curved).sum() == 1 and g.curved.sum() >= 1:
            rates = g.event.values; is_s = (~g.curved).values
            blocks.append((b, rates, int(np.nonzero(is_s)[0][0])))
    def stat(choice):
        return np.mean([np.mean(np.delete(r, k)) - r[k] for (_, r, _), k in zip(blocks, choice)])
    obs = stat([k for _, _, k in blocks])
    allc = [stat(ch) for ch in itertools.product(*[range(len(r)) for _, r, _ in blocks])]
    p = float(np.mean(np.array(allc) >= obs - 1e-12))
    per = [round(float(np.mean(np.delete(r, k)) - r[k]), 2) for _, r, k in blocks]
    R["R9"][m] = dict(blocks=len(blocks), per_block=per, mean=round(float(obs), 3), p=p, n_perm=len(allc))
    md.append(f"| {NAMES[m]} | {len(blocks)} | {', '.join(f'{x:+.2f}' for x in per)} | {obs:+.3f} | {p:.4f} (of {len(allc)}) |")


# ---------- geometry of a path ----------
def geom(q, n_seg=20):
    """q: (N,2) post-mouth points in the exit frame (tangent = +x, + y = towards the bend). Returns release heading,
    late heading, accumulated (unwrapped) turning, early and late turning, all in degrees; None if too short."""
    q = q[np.all(np.isfinite(q), axis=1)]
    if len(q) < 4:
        return None
    seg = np.hypot(*np.diff(q, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] < 1e-6:
        return None
    t = np.linspace(0, s[-1], n_seg + 1)
    r = np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)
    h = np.unwrap(np.arctan2(np.diff(r[:, 1]), np.diff(r[:, 0])))
    k = max(2, n_seg // 5)
    h0, hl = h[:k].mean(), h[-k:].mean()
    mid = len(h) // 2
    return dict(release=math.degrees(h0), late=math.degrees(hl), turning=math.degrees(hl - h0),
                early_turn=math.degrees(h[mid - 1] - h[0]), late_turn=math.degrees(h[-1] - h[mid]), length=float(s[-1]))


def taxonomy(g, turn_thr=10.0, dir_thr=5.0):
    if g["turning"] >= turn_thr:
        return "curving toward bend"
    if g["turning"] <= -turn_thr:
        return "curving outward"
    if g["release"] > dir_thr:
        return "straight, aimed toward bend"
    if g["release"] < -dir_thr:
        return "straight, aimed outward"
    return "straight, tangent"


TAX = ["curving toward bend", "straight, aimed toward bend", "straight, tangent", "straight, aimed outward", "curving outward"]


def post_mouth(path_xy, m):
    exit_xy, ang, side = A2.exit_frame(m)
    rq = A2.rotate(np.asarray(path_xy, float), exit_xy, ang) - exit_xy
    rq[:, 1] *= side
    keep = np.isfinite(rq[:, 0]) & (rq[:, 0] >= 0)
    return rq[keep]


# ---------- R10: geometric decomposition of the generated paths ----------
items = A2.load_items(STIM)
rows = []
for _, r in gen[gen.valid].iterrows():
    pts = np.array([p if p is not None else [np.nan, np.nan] for p in json.loads(r.path)], float)
    q = post_mouth(pts, items[r.item_id])
    g = geom(q)
    if g is None:
        continue
    rows.append(dict(model=r.model, item_id=r.item_id, shape=r["shape"], curved=r.curved, label=r.label_strict,
                     chord=r.bend_deg, tax=taxonomy(g), **g))
G = pd.DataFrame(rows)
md.append("\n## R10. What the original score measures in the generated paths\n")
md.append("Valid clips only. Paths resampled at 20 equal arc-length steps after the tube mouth; early trajectory heading = mean "
          "heading of the first fifth, late heading = mean of the last fifth, early–late heading change = late − early "
          "(angles unwrapped); + = towards the bend. Geometry classes use 10° of turning and 5° of "
          "release error.\n")
md.append("| Model | Tubes | Original 'toward bend' clips | of which curving toward bend | straight, aimed toward bend | other | median release error | median turning | decaying (|late| < |early| turning) |\n|---|---|---|---|---|---|---|---|---|")
R["R10"] = {}
for m in NAMES:
    for cond in [True, False]:
        g = G[(G.model == m) & (G.curved == cond)]
        e = g[g.label == "impetus"]
        if not len(g):
            continue
        n_c = int((e.tax == "curving toward bend").sum()); n_a = int((e.tax == "straight, aimed toward bend").sum())
        cur = e[e.tax == "curving toward bend"]
        dec = int((cur.late_turn.abs() < cur.early_turn.abs()).sum())
        R["R10"][f"{m}|{'curved' if cond else 'straight'}"] = dict(
            valid=len(g), events=len(e), curving=n_c, aimed=n_a, other=len(e) - n_c - n_a,
            med_release=round(float(e.release.median()), 1) if len(e) else None,
            med_turning=round(float(e.turning.median()), 1) if len(e) else None, decaying=dec,
            tax_all={t: int((g.tax == t).sum()) for t in TAX})
        x = R["R10"][f"{m}|{'curved' if cond else 'straight'}"]
        md.append(f"| {NAMES[m]} | {'curved' if cond else 'straight'} | {len(e)}/{len(g)} | {n_c} | {n_a} | {x['other']} | "
                  f"{x['med_release'] if len(e) else '–'}° | {x['med_turning'] if len(e) else '–'}° | {dec}/{n_c} |")
md.append("\nAll valid clips by geometry class (curving toward / straight aimed toward / tangent / straight aimed outward / curving outward):\n")
for k, x in R["R10"].items():
    m, cond = k.split("|")
    md.append(f"- {NAMES[m]}, {cond}: " + " / ".join(str(x["tax_all"][t]) for t in TAX))
# geometry-based item-level test: event = curving toward the bend
md.append("\nThe primary item test repeated with 'curving toward the bend' (geometry) as the event:\n")
R["R10"]["item_test"] = {}
for m in NAMES:
    g = G[G.model == m].copy()
    g["ev"] = (g.tax == "curving toward bend") | (~g.curved & (g.tax == "curving outward"))   # straight: curving either way
    it = g.groupby(["item_id", "curved"]).ev.agg(["sum", "count"]).reset_index(); it["maj"] = it["sum"] / it["count"] > .5
    c, s = it[it.curved], it[~it.curved]
    p = fisher_greater(int(c.maj.sum()), int((~c.maj).sum()), int(s.maj.sum()), int((~s.maj).sum()))
    clip = (int(g[g.curved].ev.sum()), int(g.curved.sum()), int(g[~g.curved].ev.sum()), int((~g.curved).sum()))
    R["R10"]["item_test"][m] = dict(curved=(int(c.maj.sum()), len(c)), straight=(int(s.maj.sum()), len(s)), p=p, clips=clip)
    md.append(f"- {NAMES[m]}: clips {clip[0]}/{clip[1]} curved vs {clip[2]}/{clip[3]} straight; items {int(c.maj.sum())}/{len(c)} vs {int(s.maj.sum())}/{len(s)}, one-sided Fisher p = {p:.3g}")

# figure S3: release error vs accumulated turning
fig, axs = plt.subplots(1, 3, figsize=(6.8, 2.3), sharex=True, sharey=True)
for ax, m in zip(axs, NAMES):
    g = G[G.model == m]
    ax.axhspan(-10, 10, color=GRID, alpha=.6, lw=0); ax.axvline(5, color=GRID, lw=.6); ax.axvline(-5, color=GRID, lw=.6)
    for cond, col, mk in [(True, C[1], "o"), (False, C[0], "s")]:
        h = g[g.curved == cond]
        ax.scatter(h.release.clip(-60, 120), h.turning.clip(-120, 240), s=7, c=col, marker=mk, lw=0, alpha=.75,
                   label="curved tubes" if cond else "straight tube")
    ax.set_title(NAMES[m], fontsize=8, color=INK)
axs[0].set_ylabel("early–late heading change (°)"); axs[0].legend(frameon=False, fontsize=6.5, loc="upper left")
fig.supxlabel("early trajectory heading (°, + toward bend)", fontsize=8, y=0.04)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "figS3_geometry.pdf"), bbox_inches="tight"); plt.close(fig)


# ---------- R11: synthetic validation ----------
def synth(kind, n=40, step=8.0, noise=1.0, drift=0.0):
    """Points in the exit frame, one per frame, starting just after the mouth."""
    x, y, h, k = 0.0, 0.0, 0.0, 0.0
    if kind.startswith("straight"):
        h = math.radians(float(kind.split("_")[1]))
    pts = []
    for i in range(n):
        s = i * step
        if kind.startswith("arc"):           # constant curvature, radius R (+ toward bend, - outward)
            k = 1.0 / float(kind.split("_")[1])
        elif kind.startswith("decay"):       # curvature halves every lam px
            k0, lam = 1 / 150.0, float(kind.split("_")[1]); k = k0 * 0.5 ** (s / lam)
        elif kind == "loop":
            k = 1 / 45.0
        elif kind == "late_curve":           # straight for half the window, then curves
            k = 0.0 if i < n // 2 else 1 / 150.0
        elif kind == "stop":
            step_i = step if i < 4 else 0.0
        st = step if kind != "stop" else (step if i < 4 else 0.0)
        pts.append((x, y)); h += k * st; x += st * math.cos(h); y += st * math.sin(h)
    p = np.array(pts) + rng.normal(0, noise, (n, 2))
    p[:, 1] += drift * np.arange(n)
    return p


CASES = [("tangent", "straight_0", 0), ("straight +10°", "straight_10", 0), ("straight +20°", "straight_20", 0),
         ("straight −15°", "straight_-15", 0), ("arc toward, R = 300 px", "arc_300", 0), ("arc toward, R = 150 px", "arc_150", 0),
         ("arc outward, R = 200 px", "arc_-200", 0), ("decaying curvature", "decay_60", 0), ("loop (R = 45 px)", "loop", 0),
         ("straight, then curving", "late_curve", 0), ("stops after 4 frames", "stop", 0),
         ("tangent + camera drift 0.5 px/frame", "straight_0", 0.5), ("tangent, noise σ = 3 px", "straight_0", -3)]
md.append("\n## R11. Both scores on synthetic tracks of known geometry\n")
md.append("40 points 8 px apart after the mouth (about the generated step), Gaussian position noise σ = 1 px unless stated, "
          "200 draws per case. Original score: the label of `analyze.classify` (chord from the first point to the end of "
          "the far half). Geometry: the class from R10.\n")
md.append("| Track | original: share 'toward bend' / tangent / opposite / invalid | geometry: most frequent class (share) | median chord angle | median turning |\n|---|---|---|---|---|")
R["R11"] = {}
for name, kind, extra in CASES:
    labs, taxs, ch, tu = [], [], [], []
    for _ in range(200):
        noise = 3.0 if extra == -3 else 1.0; drift = extra if extra > 0 else 0.0
        p = synth(kind, noise=noise, drift=drift)
        lab, ang, _ = A.classify(p + np.array([100.0, 100.0]), np.array([100.0, 100.0]), 1.0)
        labs.append(lab); ch.append(ang)
        g = geom(p[p[:, 0] >= 0])
        taxs.append(taxonomy(g) if g else "invalid"); tu.append(g["turning"] if g else np.nan)
    labs = pd.Series(labs); taxs = pd.Series(taxs)
    sh = [float((labs == k).mean()) for k in ["impetus", "no_bias", "centrifugal"]] + [float(labs.str.startswith("invalid").mean())]
    top = taxs.value_counts(normalize=True)
    R["R11"][name] = dict(original=sh, geometry=top.round(3).to_dict(), chord=float(np.nanmedian(ch)), turning=float(np.nanmedian(tu)))
    md.append(f"| {name} | " + " / ".join(f"{x:.2f}" for x in sh) + f" | {top.index[0]} ({top.iloc[0]:.2f}) | "
              f"{np.nanmedian(ch):.1f}° | {np.nanmedian(tu):.1f}° |")


# ---------- R12: baseline predictors ----------
def baseline_paths(m, length, lam_px):
    """Three image-space predictions from the pre-exit motion, in the exit frame, up to arc length `length`.
    Curvature at the exit is estimated from the last 6 true positions before the mouth (inside the tube)."""
    xy = np.array(m["ball_xy"], float); k = m["critical_frame"]
    exit_xy, ang, side = A2.exit_frame(m)
    pre = A2.rotate(xy[k - 6:k + 1], exit_xy, ang) - exit_xy; pre[:, 1] *= side
    hh = np.unwrap(np.arctan2(np.diff(pre[:, 1]), np.diff(pre[:, 0])))
    ss = np.hypot(*np.diff(pre, axis=0).T)
    kappa = float((hh[-1] - hh[0]) / max(ss[1:].sum(), 1e-6))     # signed, + toward the bend
    out = {}
    for name, kfun in [("tangent", lambda s: 0.0), ("constant curvature", lambda s: kappa),
                       ("decaying curvature", lambda s: kappa * 0.5 ** (s / lam_px))]:
        x = y = h = 0.0; pts = [(0.0, 0.0)]; ds = 2.0; s = 0.0
        while s < length:
            h += kfun(s) * ds; x += ds * math.cos(h); y += ds * math.sin(h); s += ds; pts.append((x, y))
        out[name] = np.array(pts)
    return out, kappa


def resample(q, n=30, length=None):
    q = q[np.all(np.isfinite(q), axis=1)]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    t = np.linspace(0, length if length is not None else s[-1], n)
    return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


md.append("\n## R12. Which explicit predictor is closest to each generated path?\n")
md.append("Predictors from the pre-exit motion only (no parameter is fitted to generated outputs): tangent; constant "
          "curvature (the curvature of the last 6 positions inside the tube, continued); decaying curvature (the same "
          "curvature halving every 0.5 s of travel at the item's speed, fixed in advance). Each valid path after the mouth "
          "and each prediction are resampled at 30 equal arc-length steps over the path's own length; the distance is "
          "the mean point-to-point distance in pixels.\n")
md.append("| Model | Tubes | valid paths | closest: tangent / constant curv. / decaying curv. | median distance to tangent / const. / decaying (px) |\n|---|---|---|---|---|")
R["R12"] = {}; brow = []
for _, r in gen[gen.valid].iterrows():
    m = items[r.item_id]
    pts = np.array([p if p is not None else [np.nan, np.nan] for p in json.loads(r.path)], float)
    q = post_mouth(pts, m)
    q = q[np.all(np.isfinite(q), axis=1)]
    if len(q) < 4:
        continue
    L = float(np.hypot(*np.diff(q, axis=0).T).sum())
    if L < 20:
        continue
    step = float(np.nanmedian(np.hypot(*np.diff(np.array(m["ball_xy"], float), axis=0).T)))
    bl, kappa = baseline_paths(m, L, lam_px=step * 12)
    gq = resample(q - q[0], length=L)
    d = {k: float(np.mean(np.hypot(*(resample(v, length=L) - gq).T))) for k, v in bl.items()}
    brow.append(dict(model=r.model, curved=r.curved, shape=r["shape"], best=min(d, key=d.get), kappa=kappa, **d))
B = pd.DataFrame(brow)
BN = ["tangent", "constant curvature", "decaying curvature"]
for m in NAMES:
    for cond in [True, False]:
        b = B[(B.model == m) & (B.curved == cond)]
        if not len(b):
            continue
        cnt = [int((b.best == k).sum()) for k in BN]; med = [round(float(b[k].median()), 1) for k in BN]
        R["R12"][f"{m}|{'curved' if cond else 'straight'}"] = dict(n=len(b), best=dict(zip(BN, cnt)), median=dict(zip(BN, med)))
        md.append(f"| {NAMES[m]} | {'curved' if cond else 'straight'} | {len(b)} | {' / '.join(map(str, cnt))} | {' / '.join(map(str, med))} |")
md.append("\nBy curved shape (closest predictor, tangent / constant / decaying):\n")
for m in NAMES:
    b = B[(B.model == m) & B.curved]
    md.append(f"- {NAMES[m]}: " + "; ".join(f"{s} {'/'.join(str(int((g.best == k).sum())) for k in BN)}" for s, g in b.groupby("shape")))
R["R12"]["kappa_note"] = "straight tube: kappa ~ 0, so the three predictors coincide; straight rows are uninformative"

fig, axs = plt.subplots(1, 3, figsize=(6.8, 2.1), sharey=True)
for ax, m in zip(axs, NAMES):
    b = B[(B.model == m) & B.curved]
    shp = [s for s in SHAPES[1:] if s in set(b["shape"])]
    bottom = np.zeros(len(shp))
    for k, col in zip(BN, [C[0], C[1], C[3]]):
        val = np.array([(b[b["shape"] == s].best == k).mean() for s in shp])
        ax.bar(range(len(shp)), val, bottom=bottom, color=col, width=.7, label=k); bottom += val
    ax.set_xticks(range(len(shp))); ax.set_xticklabels([{"c90": "90°", "c180": "180°", "c270": "270°", "spiral": "spiral"}[s] for s in shp])
    ax.set_title(f"{NAMES[m]} (n = {len(b)})", fontsize=8, color=INK)
axs[0].set_ylabel("share of valid curved-tube paths"); axs[-1].legend(frameon=False, fontsize=6.5, loc="upper left", bbox_to_anchor=(1, 1))
fig.tight_layout(); fig.savefig(os.path.join(FIG, "figS4_baselines.pdf"), bbox_inches="tight"); plt.close(fig)

# ---------- R13: small VLMs against a letter-only rule ----------
md.append("\n## R13. Small VLMs: geometry choices against a letter-only response rule\n")
md.append("Letter-only rule: the model picks letters with its own observed letter frequencies (per model and setting) and "
          "ignores the picture. Because the letters were reshuffled over ten versions of each item, this rule predicts a "
          "geometry distribution for every trial. Observed minus predicted, with a 95% interval from resampling items.\n")
md.append("| Model | straight-tube trials: straight chosen, observed / letter-only | curved-tube errors toward the bend, observed / letter-only | curved-tube errors: observed − letter-only [95% CI] |\n|---|---|---|---|")
vr = pd.read_csv(f"{VLMS}/vlm_responses.csv"); tr = pd.read_csv(f"{VLMS}/trials.csv").set_index("trial")
vr = vr[vr.valid == 1].copy()
R["R13"] = {}
for mod, g in vr.groupby("model"):
    rows13 = []
    for setting, h in g.groupby("setting"):
        pl = h.letter.value_counts(normalize=True).reindex(list("ABCD")).fillna(0)
        for _, r in h.iterrows():
            t = tr.loc[r.trial]
            opts = {L: t[f"opt_{L}"] for L in "ABCD"}
            exp_cat = {c: sum(pl[L] for L in "ABCD" if opts[L] == c) for c in ["straight", "curvilinear", "other"]}
            rows13.append(dict(item=r["item"], curved=r["shape"] != "straight", obs=r.category, **{f"e_{k}": v for k, v in exp_cat.items()}))
    D = pd.DataFrame(rows13)
    s = D[~D.curved]; c = D[D.curved]
    obs_s, exp_s = float((s.obs == "straight").mean()), float(s.e_straight.mean())
    ce = c[c.obs != "straight"]
    obs_c = float((ce.obs == "curvilinear").mean())
    exp_c = float((c.e_curvilinear / (c.e_curvilinear + c.e_other)).mean())
    its = c.item.unique(); diffs = []
    for _ in range(2000):
        pick = rng.choice(its, len(its)); cc = pd.concat([c[c.item == i] for i in pick])
        ee = cc[cc.obs != "straight"]
        diffs.append((ee.obs == "curvilinear").mean() - (cc.e_curvilinear / (cc.e_curvilinear + cc.e_other)).mean())
    ci = np.percentile(diffs, [2.5, 97.5])
    short = mod.split("/")[-1]
    R["R13"][short] = dict(straight_obs=round(obs_s, 3), straight_letter_only=round(exp_s, 3), err_curving_obs=round(obs_c, 3),
                           err_curving_letter_only=round(exp_c, 3), diff_ci=[round(float(ci[0]), 3), round(float(ci[1]), 3)])
    md.append(f"| {short} | {obs_s:.2f} / {exp_s:.2f} | {obs_c:.2f} / {exp_c:.2f} | {obs_c - exp_c:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] |")

# ---------- R14: V-JEPA all calibration checks ----------
md.append("\n## R14. V-JEPA 2: every calibration check, both token sets\n")
md.append("Items (of 30) on which each manipulated future has higher prediction error than the true future.\n")
md.append("| Model, view | freeze all / ball | vanish all / ball | reverse all / ball |\n|---|---|---|---|")
R["R14"] = {}
for name, path in [("ViT-L", f"{PILOT}/vjepa2/vjepa_probe.csv"), ("ViT-g", f"{BIG}/vjepa_g_probe.csv")]:
    d = pd.read_csv(path)
    for view, g in d.groupby("view"):
        row = {}
        for tok in ["surprise_all", "surprise_ball"]:
            p = g.pivot_table(index="item_id", columns="future", values=tok)
            for f in ["freeze", "vanish", "reverse"]:
                row[f"{f}|{tok}"] = int((p[f] > p.correct).sum()) if f in p else None
        R["R14"][f"{name}|{view}"] = row
        md.append(f"| {name}, {view} | " + " | ".join(f"{row[f'{f}|surprise_all']} / {row[f'{f}|surprise_ball']}" for f in ["freeze", "vanish", "reverse"]) + " |")

# ---------- R15: layout handedness ----------
md.append("\n## R15. Results by layout handedness\n")
md.append("Handedness from the stimulus metadata: the side of the image (down = +y) to which the bending foil departs "
          "from the true path at the end of the clip. Layouts s1 and s3 bend down the image, s2 is their mirror and bends up. "
          "Event items use the primary rule.\n")
md.append("| Model | Layouts | curved event items | curved clips toward / tangent / opposite | straight event items |\n|---|---|---|---|---|")


def bend_down(m):
    t = np.array(m["full_ball_xy_px"]); a = np.array(m["anomalous_impetus_ball_xy_px"]); k = min(len(t), len(a)) - 1
    return bool(a[k, 1] > t[k, 1])


hand = {}
for iid, m in items.items():
    if "anomalous_impetus_ball_xy_px" in m:
        hand[iid] = "down" if bend_down(m) else "up"
lay_hand = {}
for iid, h in hand.items():
    if "straight" not in iid:
        lay_hand.setdefault(iid.split("_")[-1], set()).add(h)
assert all(len(v) == 1 for v in lay_hand.values()), lay_hand
lay_hand = {k: v.pop() for k, v in lay_hand.items()}
gen["hand"] = gen.layout.map(lay_hand)
R["R15"] = dict(layout_handedness=lay_hand)
for m in NAMES:
    out = {}
    for h in ["down", "up"]:
        d = gen[(gen.model == m) & (gen.hand == h)]
        it = item_major(d); c, st = it[it.curved], it[~it.curved]
        v = d[d.valid & d.curved]
        clips = [int((v.label_strict == k).sum()) for k in VALID]
        out[h] = dict(curved_items=(int(c.maj.sum()), len(c)), straight_items=(int(st.maj.sum()), len(st)), curved_clips=clips,
                      rate=round(float(v.event.mean()), 3) if len(v) else None)
        lays = "+".join(sorted(k for k, x in lay_hand.items() if x == h))
        md.append(f"| {NAMES[m]} | {lays} (bend {h}) | {out[h]['curved_items'][0]}/{out[h]['curved_items'][1]} | "
                  f"{' / '.join(map(str, clips))} | {out[h]['straight_items'][0]}/{out[h]['straight_items'][1]} |")
    a, b = out["down"]["curved_items"], out["up"]["curved_items"]
    out["p_two_sided"] = fisher_exact([[a[0], a[1] - a[0]], [b[0], b[1] - b[0]]]).pvalue
    if out["down"]["rate"] is not None and out["up"]["rate"] is not None:
        out["equal_weight_rate"] = round((out["down"]["rate"] + out["up"]["rate"]) / 2, 3)
    R["R15"][m] = out
md.append("")
for m in NAMES:
    o = R["R15"][m]
    md.append(f"- {NAMES[m]}: curved event items, bend down vs bend up, two-sided Fisher p = {o['p_two_sided']:.2g}; "
              f"valid curved-clip rate down {o['down']['rate']}, up {o['up']['rate']}, equal-weight mean {o.get('equal_weight_rate')}")

# ---------- R16: 'stopped' outputs scored by direction ----------
EXC = 30.0   # px of sideways excursion after the mouth, about one ball width in the 768-px frames
md.append("\n## R16. 'Stopped' outputs scored by the direction of their movement\n")
md.append(f"A clip labelled stopped is rescored when its ball moves at least {EXC:.0f} px sideways (about one ball width) "
          "after the tube mouth: toward the bend becomes an event, the other side "
          "opposite-side; on the straight tube either side is an event. Smaller movements stay excluded as stalls. Everything else is unchanged.\n")
md.append("| Model | stopped: toward / opposite / stall (curved) | stopped: toward / opposite / stall (straight) | items: curved vs straight, one-sided p |\n|---|---|---|---|")
R["R16"] = {}


def stopped_dir(r):
    pts = np.array([p if p is not None else [np.nan, np.nan] for p in json.loads(r.path)], float)
    q = post_mouth(pts, items[r.item_id])
    if len(q) < 2:
        return "stall"
    hi, lo = np.nanmax(q[:, 1]), np.nanmin(q[:, 1])
    if max(hi, -lo) < EXC:
        return "stall"
    return "toward" if hi >= -lo else "opposite"


g2 = gen.copy()
g2["stop_dir"] = None
sel = g2.label_strict == "invalid_stopped"
g2.loc[sel, "stop_dir"] = [stopped_dir(r) for _, r in g2[sel].iterrows()]
g2.loc[g2.stop_dir == "toward", ["valid", "event"]] = [True, True]
g2.loc[g2.stop_dir == "opposite", ["valid", "event"]] = [True, False]
g2.loc[(g2.stop_dir == "opposite") & ~g2.curved, "event"] = True   # straight tube: either side is a deviation
for m in NAMES:
    d = g2[g2.model == m]
    cnt = {c: [int(((d.stop_dir == k) & (d.curved == c)).sum()) for k in ["toward", "opposite", "stall"]] for c in [True, False]}
    it = item_major(d); c, st = it[it.curved], it[~it.curved]
    p = fisher_greater(int(c.maj.sum()), int((~c.maj).sum()), int(st.maj.sum()), int((~st.maj).sum()))
    R["R16"][m] = dict(curved=cnt[True], straight=cnt[False], items=((int(c.maj.sum()), len(c)), (int(st.maj.sum()), len(st))), p=p,
                       curved_clip_rate=round(float(d[d.valid & d.curved].event.mean()), 3))
    md.append(f"| {NAMES[m]} | {' / '.join(map(str, cnt[True]))} | {' / '.join(map(str, cnt[False]))} | "
              f"{int(c.maj.sum())}/{len(c)} vs {int(st.maj.sum())}/{len(st)}, p = {p:.3g} |")

json.dump(R, open(os.path.join(HERE, "results2.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
open(os.path.join(HERE, "tables2.md"), "w").write("# Reanalysis 2 (review of 29 Nov 2026)\n\n" + "\n".join(md) + "\n")
print("\n".join(md))
