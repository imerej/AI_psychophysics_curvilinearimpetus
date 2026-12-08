#!/usr/bin/env python3
"""Analyses A-F on the v3 rescoring (every saved LTX clip; prompt A and B; all scene sets incl. the straight end section).
A  degenerate (invalid) outputs vs valid ones: does exclusion depend on condition, and on the item's deviation rate?
B  image-direction ('gravity') numbers
C  categories of degenerate outputs (every flag combination)
D  speed: forward motion in the first frames after release, and curvature of the path
E  speed conservation over time (figure)
F  colour degradation, and every degradation measure against the varied parameters
Writes analyses_af.md and ../../docs/paper/figures/figS6_speed.{pdf,png}"""
import glob, json, math, os
import numpy as np, pandas as pd
from scipy.stats import fisher_exact, spearmanr, chi2_contingency, mannwhitneyu
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
FIG = os.path.join(REPO, "docs", "paper", "figures")
F = ["f_lost", "f_degraded", "f_scene", "f_stop", "f_reverse"]
d = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(HERE, "scored", "*.csv"))], ignore_index=True)
d["model"] = d.model.replace({"ltx2b_oct": "ltx2b"})
d["run"] = np.where(d.job.isin(["ltx2b_oct", "ltx13b_a"]), "main", "follow-up")
d["set"] = d.job.map(lambda j: "segment" if "seg" in j else "matched" if "matched" in j else "mirror" if "mirror" in j
                     else "rotated" if "layouts" in j else "original")
mirror_ids = d.item_id.str.extract(r"_s(\d+)$")[0].astype(int)
d.loc[(d.set == "original") & (mirror_ids >= 21) & (mirror_ids <= 23), "set"] = "mirror"   # straight seeds 9-14 folders hold both
d["curved"] = d["shape"] != "straight"
d["sh"] = d["shape"].str.replace(r"L\d+", "", regex=True)
d["valid"] = d.valid.astype(bool)
d["dev"] = (d.label_dir == "impetus") | (~d.curved & (d.label_dir == "centrifugal"))
for f in F: d[f] = d[f].astype(bool)
# the main 2B October run and the 30 Nov A100 rerun share items and seeds 0-2 but are different clips: keep both
L = []
def P(*a): L.append(" ".join(str(x) for x in a))
pc = lambda a, b: f"{a}/{b} ({100 * a / b:.0f}%)" if b else f"{a}/0"

# ---------------- A ----------------
P("## A. Degenerate outputs against valid ones\n")
P("Invalid = at least one exclusion flag. All saved LTX clips (n = %d)." % len(d))
for m in ["ltx2b", "ltx13b"]:
    x = d[d.model == m]
    for run in ["main", "follow-up"]:
        y = x[x.run == run]
        c, s = y[y.curved], y[~y.curved]
        p = fisher_exact([[(~c.valid).sum(), c.valid.sum()], [(~s.valid).sum(), s.valid.sum()]]).pvalue
        P(f"- {m} {run}: invalid curved {pc((~c.valid).sum(), len(c))}, straight {pc((~s.valid).sum(), len(s))}; two-sided Fisher p = {p:.2g}")
    # item-level: does an item's invalid share predict its deviation rate among valid outputs? (curved items, pooled sets, prompt A)
    y = x[(x.curved) & (x.prompt == "A") & (x.set != "segment")]
    it = y.groupby(["set", "item_id"]).agg(inv=("valid", lambda v: 1 - v.mean()), dev=("dev", lambda v: np.nan), n=("valid", "size")).reset_index()
    dv = y[y.valid].groupby(["set", "item_id"]).dev.mean()
    it["dev"] = [dv.get((a, b), np.nan) for a, b in zip(it.set, it.item_id)]
    it = it.dropna()
    rho, p = spearmanr(it.inv, it.dev)
    lo, hi = it[it.inv <= it.inv.median()], it[it.inv > it.inv.median()]
    P(f"    curved items (pooled sets): Spearman(invalid share, deviation rate) rho = {rho:.2f}, p = {p:.2g}, n = {len(it)} items; "
      f"deviation rate in items with few exclusions {lo.dev.mean():.2f}, in items with many {hi.dev.mean():.2f}")
    # direction of the invalid clips that still have a direction score
    z = y[~y.valid & (y.label_dir != "none")]
    P(f"    invalid curved clips with a direction score: toward {(z.label_dir == 'impetus').sum()}, tangent {(z.label_dir == 'no_bias').sum()}, opposite {(z.label_dir == 'centrifugal').sum()} "
      f"(valid: toward {(y[y.valid].label_dir == 'impetus').sum()}, tangent {(y[y.valid].label_dir == 'no_bias').sum()}, opposite {(y[y.valid].label_dir == 'centrifugal').sum()})")

# ---------------- B ----------------
P("\n## B. Image direction ('gravity')\n")
def bend_dir(r):
    j = int(r.item_id.split("_s")[-1])
    if r.set == "original": return {1: "down", 3: "down", 2: "up"}[j]
    if r.set == "mirror": return {21: "up", 23: "up", 22: "down"}[j]
    if r.set == "matched": return "down" if j % 2 else "up"
    if r.set == "rotated": return "down" if j in (32, 33, 35) else "up"
    return None
pooled = d[(d.prompt == "A") & (d.set != "segment") & ~((d.model == "ltx2b") & (d.job == "ltx2b_oct"))].copy()
pooled["bend"] = [bend_dir(r) for r in pooled.itertuples()]
for m in ["ltx2b", "ltx13b"]:
    v = pooled[(pooled.model == m) & pooled.valid & pooled.curved]
    dn, up = v[v.bend == "down"], v[v.bend == "up"]
    a, b = dn.dev.mean(), up.dev.mean()
    P(f"- {m}: follows bends down the image {pc(dn.dev.sum(), len(dn))}, up {pc(up.dev.sum(), len(up))}; ratio {a / b:.2f}, difference {100 * (a - b):+.0f} points")
    # where do curved deviations go in the image? toward bend + bend down, or opposite + bend up = down the image
    devs = v[v.label_dir.isin(["impetus", "centrifugal"])]
    down = ((devs.label_dir == "impetus") & (devs.bend == "down")) | ((devs.label_dir == "centrifugal") & (devs.bend == "up"))
    P(f"    curved-tube deviations going down / up the image: {int(down.sum())} / {int((~down).sum())}")
    s = pooled[(pooled.model == m) & pooled.valid & ~pooled.curved]
    sd = s[s.label_dir.isin(["impetus", "centrifugal"])]
    sdown = ((sd.label_dir == "impetus") & (sd.bend == "down")) | ((sd.label_dir == "centrifugal") & (sd.bend == "up"))
    P(f"    straight-tube deviations going down / up the image: {int(sdown.sum())} / {int((~sdown).sum())} of {len(s)} valid")
    # does the asymmetry scale with speed (faster ball = less time for a 'gravity' pull)?
    for sp in [120, 200]:
        w = v[v.speed == sp]
        P(f"    {sp} px/s: down {pc(w[w.bend == 'down'].dev.sum(), (w.bend == 'down').sum())}, up {pc(w[w.bend == 'up'].dev.sum(), (w.bend == 'up').sum())}")

# ---------------- C ----------------
P("\n## C. Categories of degenerate outputs (all saved LTX clips; a clip can carry several flags)\n")
P("| Model | Attempts | Invalid | Lost | Degraded | Scene | Stop | Reverse | Stop only | Reverse only | Scene only | Degraded only | Two or more |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in ["ltx2b", "ltx13b"]:
    x = d[d.model == m]; inv = x[~x.valid]; k = inv[F].sum(axis=1)
    only = lambda f: int(((inv[f]) & (k == 1)).sum())
    P(f"| {m} | {len(x)} | {len(inv)} | " + " | ".join(str(int(inv[f].sum())) for f in F) +
      f" | {only('f_stop')} | {only('f_reverse')} | {only('f_scene')} | {only('f_degraded')} | {int((k > 1).sum())} |")
combo = d[~d.valid].groupby(["model", "flags"]).size().unstack(0).fillna(0).astype(int).sort_values("ltx13b", ascending=False)
P("\nEvery flag combination:\n"); P(combo.to_string())

# ---------------- D ----------------
P("\n## D. Speed: forward motion just after release, and path curvature\n")
early = []
for r in d.itertuples():
    sp = [x for x in json.loads(r.speeds)[1:7] if x is not None]
    early.append(np.mean(sp) / r.step if sp else np.nan)
d["early_ratio"] = early
for m in ["ltx2b", "ltx13b"]:
    x = d[d.model == m]
    for sp in [120, 200]:
        y = x[x.speed == sp]
        P(f"- {m} {sp} px/s: speed in the first 6 output frames / input speed, median {y.early_ratio.median():.2f} "
          f"(IQR {y.early_ratio.quantile(.25):.2f}-{y.early_ratio.quantile(.75):.2f}); whole clip {y.speed_ratio.median():.2f}; stop flag {pc(y.f_stop.sum(), len(y))}")
    a, b = x[x.speed == 120].early_ratio.dropna(), x[x.speed == 200].early_ratio.dropna()
    P(f"    early speed ratio 120 vs 200: Mann-Whitney p = {mannwhitneyu(a, b).pvalue:.2g}")
# curvature: total turning of valid curved paths (from turns.json of the loop analysis, which uses the same paths)
T = pd.DataFrame(json.load(open(os.path.join(REPO, "docs", "paper", "reanalysis", "review", "turns.json"))))
T = T[T.model.isin(["ltx13b", "ltx2b"]) & ~T.label.str.startswith("invalid") & (T["shape"] != "straight") & (T.set != "segment")]
T["speed"] = T["item"].str.extract(r"_v(\d+)_")[0].astype(int)
for m in ["ltx2b", "ltx13b"]:
    x = T[T.model == m]
    a, b = x[x.speed == 120].turn, x[x.speed == 200].turn
    P(f"- {m}: median turning after release (deg, + toward the bend) {a.median():.0f} at 120 px/s vs {b.median():.0f} at 200 px/s "
      f"(Mann-Whitney p = {mannwhitneyu(a, b).pvalue:.2g}); turning > 330 deg: {(a >= 330).sum()}/{len(a)} vs {(b >= 330).sum()}/{len(b)}")
    for sh in ["c90", "c180", "c270", "spiral"]:
        y = x[x["shape"] == sh]
        P(f"    {sh}: {y[y.speed == 120].turn.median():.0f} vs {y[y.speed == 200].turn.median():.0f}")

# ---------------- E ----------------
P("\n## E. Speed conservation (figure figS6_speed)\n")
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
cols = {120: "#2a78d6", 200: "#eb6834"}
for ax, m, nm in zip(axs, ["ltx2b", "ltx13b"], ["LTX-Video 2B", "LTX-Video 13B"]):
    for sp in [120, 200]:
        for cur, ls in [(True, "-"), (False, "--")]:
            y = d[(d.model == m) & (d.speed == sp) & (d.curved == cur) & ~d.f_degraded & ~d.f_lost & ~d.f_scene]
            M = np.full((len(y), 48), np.nan)
            for i, (s_, st) in enumerate(zip(y.speeds, y.step)):
                v = [np.nan if x is None else x / st for x in json.loads(s_)][:48]; M[i, :len(v)] = v
            med = np.nanmedian(M, 0); q1, q3 = np.nanpercentile(M, 25, 0), np.nanpercentile(M, 75, 0)
            t = np.arange(48) / 24
            ax.plot(t[1:47], med[1:47], ls, color=cols[sp], lw=1.4, label=f"{sp} px/s, {'curved' if cur else 'straight'} tubes")
            if cur: ax.fill_between(t[1:47], q1[1:47], q3[1:47], color=cols[sp], alpha=.15, lw=0)
            P(f"- {m} {sp} px/s {'curved' if cur else 'straight'}: median speed ratio at 0.25 s {np.nanmedian(M[:, 6]):.2f}, 1 s {np.nanmedian(M[:, 24]):.2f}, 1.9 s {np.nanmedian(M[:, 46]):.2f} (n = {len(y)})")
    ax.axhline(1, color="#1a7f37", lw=1); ax.set_title(nm, fontsize=9); ax.set_xlabel("time after the last input frame (s)")
    ax.set_ylim(0, 1.6)
axs[0].set_ylabel("ball speed / input speed"); axs[1].legend(fontsize=6.5, frameon=False, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "figS6_speed.pdf")); fig.savefig(os.path.join(FIG, "figS6_speed.png"), dpi=200); plt.close(fig)
P("Green line: speed conserved (the true ball). Clips flagged degraded, lost or scene are left out; stop and reverse are kept.")

# ---------------- F ----------------
P("\n## F. Colour degradation and the varied parameters\n")
d["yellow_change"] = d.yellow_share_end - d.yellow_share_in
for m in ["ltx2b", "ltx13b"]:
    x = d[d.model == m]
    P(f"- {m}: yellow (stripe) share of the ball pixels, input frame median {x.yellow_share_in.median():.2f}, last frame {x.yellow_share_end.median():.2f}; "
      f"stripe lost (share < 0.03 at the end) in {pc((x.yellow_share_end < 0.03).sum(), len(x))}; ball size at release median {x.area_frac.median():.2f} of the input")
P("\nFlag rates (%) by parameter (all saved LTX clips):\n")
P("| Parameter | Level | n | " + " | ".join(f[2:] for f in F) + " | stripe lost | any |"); P("|---|---|---|" + "---|" * (len(F) + 2))
d["stripe_lost"] = d.yellow_share_end < 0.03
d["param_shape"] = np.where(d.set == "segment", "270° + straight end", d.sh)
for par, col in [("model", "model"), ("tube shape", "param_shape"), ("speed (px/s)", "speed"), ("scene set", "set"), ("prompt", "prompt")]:
    for lev, g in d.groupby(col):
        P(f"| {par} | {lev} | {len(g)} | " + " | ".join(f"{100 * g[f].mean():.0f}" for f in F) + f" | {100 * g.stripe_lost.mean():.0f} | {100 * (~g.valid).mean():.0f} |")
    for f in F + ["stripe_lost"]:
        t = pd.crosstab(d[col], d[f])
        if t.shape[1] == 2 and t.shape[0] > 1:
            p = chi2_contingency(t.values)[1]
            if p < .01: P(f"|  | {f.replace('f_', '')} differs by {par}: chi2 p = {p:.1g} | | | | | | | | |")
open(os.path.join(HERE, "analyses_af.md"), "w").write("# Analyses A-F (rescoring v3)\n\n" + "\n".join(L) + "\n")
print("\n".join(L))
