"""Reanalysis of existing outputs only (no model is run, no stimulus made).
Addresses the code-review caveats and adds robustness checks for the paper's supplement.
Writes results.json, tables.md and figS1/figS2 PDFs next to this script."""
import json, os, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import fisher_exact, wilcoxon, spearmanr, binomtest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
BIG = os.path.join(REPO, "experiments", "runpod-bigrun", "results-24nov")       # 24 Nov RunPod run, scored
PILOT = os.path.join(REPO, "experiments", "pilot", "v2")                         # LTX 2B and V-JEPA ViT-L runs
VLMS = os.path.join(REPO, "experiments", "vlm-small")                             # small VLMs on Kaggle
STIM = os.path.join(REPO, "stimuli", "A1_3d")                                     # preview renders + meta3d.json
HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures")
rng = np.random.default_rng(0)
SHAPES = ["straight", "c90", "c180", "c270", "spiral"]; CURVED = SHAPES[1:]
SL = {"straight": "straight", "c90": "90°", "c180": "180°", "c270": "270°", "spiral": "spiral"}
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, MUTED, GRID = "#1f1f1d", "#6b6a64", "#e1e0d9"
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c3c2b7", "xtick.color": MUTED, "ytick.color": MUTED, "pdf.fonttype": 42})
VALID = ["impetus", "no_bias", "centrifugal"]
R = {}; md = []

big = pd.read_csv(f"{BIG}/per_clip.csv")
l2 = pd.read_csv(f"{PILOT}/results_all/per_clip_strict.csv")
l2 = l2[(l2.model == "ltx") & (l2["mode"] == "clip")].copy(); l2["model"] = "ltx2b"
gen = pd.concat([l2, big], ignore_index=True)
NAMES = {"ltx2b": "LTX-Video 2B", "ltx13b": "LTX-Video 13B", "wan22": "Wan 2.2"}

def item_table(d, label_col="label_strict", thr=None):
    v = d[d[label_col].isin(VALID)].copy()
    # straight tube: no bend, so a deviation to either side counts (the foil side is arbitrary)
    st = v["shape"] == "straight"
    if thr is None:
        v["imp"] = (v[label_col] == "impetus") | (st & (v[label_col] == "centrifugal"))
    else:
        v["imp"] = (v.bend_deg > thr) | (st & (v.bend_deg.abs() > thr))
    return v

# ---------- R1: item-clustered bootstrap and item-level permutation test ----------
md.append("## R1. Item-clustered statistics (seeds are not independent)\n")
md.append("| Model | curved rate [item-bootstrap 95% CI] | straight rate [CI] | difference [CI] | item permutation p (one-sided) | item majority Fisher p |\n|---|---|---|---|---|---|")
R["R1"] = {}
for m in NAMES:
    v = item_table(gen[gen.model == m])
    it = v.groupby(["item_id", "shape"]).imp.agg(["sum", "count"]).reset_index()
    cur, st = it[it["shape"] != "straight"], it[it["shape"] == "straight"]
    def rate(x): return x["sum"].sum() / x["count"].sum()
    obs = rate(cur) - rate(st)
    boots = []
    for _ in range(5000):
        bc = cur.iloc[rng.integers(0, len(cur), len(cur))]; bs = st.iloc[rng.integers(0, len(st), len(st))]
        boots.append((rate(bc), rate(bs)))
    boots = np.array(boots); diff = boots[:, 0] - boots[:, 1]
    # permutation of the curved/straight label across items (item = unit)
    allit = pd.concat([cur, st]); n_c = len(cur); cnt = 0; P = 20000
    s, c = allit["sum"].values, allit["count"].values
    for _ in range(P):
        idx = rng.permutation(len(allit)); a, b = idx[:n_c], idx[n_c:]
        if s[a].sum() / c[a].sum() - s[b].sum() / c[b].sum() >= obs - 1e-12: cnt += 1
    perm_p = (cnt + 1) / (P + 1)
    maj_c = int((cur["sum"] / cur["count"] > .5).sum()); maj_s = int((st["sum"] / st["count"] > .5).sum())
    fp = fisher_exact([[maj_c, len(cur) - maj_c], [maj_s, len(st) - maj_s]], alternative="greater").pvalue
    q = lambda a: np.percentile(a, [2.5, 97.5]).round(3).tolist()
    R["R1"][m] = dict(curved=round(rate(cur), 3), curved_ci=q(boots[:, 0]), straight=round(rate(st), 3), straight_ci=q(boots[:, 1]),
                      diff=round(obs, 3), diff_ci=q(diff), perm_p=perm_p, n_items=(len(cur), len(st)), maj=(maj_c, maj_s), maj_fisher_p=fp)
    r = R["R1"][m]
    md.append(f"| {NAMES[m]} | {r['curved']:.2f} [{r['curved_ci'][0]:.2f}, {r['curved_ci'][1]:.2f}] | {r['straight']:.2f} [{r['straight_ci'][0]:.2f}, {r['straight_ci'][1]:.2f}] | "
              f"{r['diff']:.2f} [{r['diff_ci'][0]:.2f}, {r['diff_ci'][1]:.2f}] | {perm_p:.4f} | {maj_c}/{len(cur)} vs {maj_s}/{len(st)}, p = {fp:.3f} |")

# ---------- R2: exclusion sensitivity ----------
md.append("\n## R2. Sensitivity to exclusions\n")
md.append("| Model | strict (paper) curved / straight | lenient: no scene check | worst case: excluded curved = not curving, excluded straight = curving | worst-case Fisher p (clip level) |\n|---|---|---|---|---|")
R["R2"] = {}
for m in NAMES:
    d = gen[gen.model == m]
    s = item_table(d); l = item_table(d, "label")
    cs, ss = s[s["shape"] != "straight"], s[s["shape"] == "straight"]
    cl, sl = l[l["shape"] != "straight"], l[l["shape"] == "straight"]
    exc_c = int(((d["shape"] != "straight") & ~d.label_strict.isin(VALID)).sum()); exc_s = int(((d["shape"] == "straight") & ~d.label_strict.isin(VALID)).sum())
    wc = (int(cs.imp.sum()), len(cs) + exc_c); ws = (int(ss.imp.sum()) + exc_s, len(ss) + exc_s)
    wp = fisher_exact([[wc[0], wc[1] - wc[0]], [ws[0], ws[1] - ws[0]]], alternative="greater").pvalue
    R["R2"][m] = dict(strict=((int(cs.imp.sum()), len(cs)), (int(ss.imp.sum()), len(ss))), lenient=((int(cl.imp.sum()), len(cl)), (int(sl.imp.sum()), len(sl))),
                      worst=(wc, ws), worst_p=wp)
    f = lambda a: f"{a[0]}/{a[1]} ({100*a[0]/max(a[1],1):.0f}%)"
    md.append(f"| {NAMES[m]} | {f((int(cs.imp.sum()), len(cs)))} / {f((int(ss.imp.sum()), len(ss)))} | {f((int(cl.imp.sum()), len(cl)))} / {f((int(sl.imp.sum()), len(sl)))} | {f(wc)} / {f(ws)} | {wp:.2g} |")

# ---------- R3: threshold sensitivity ----------
md.append("\n## R3. Sensitivity to the 5° threshold (strictly valid clips, keeps curving = bend > threshold)\n")
THR = [2.5, 5, 10, 15, 20, 30]
md.append("| Model | " + " | ".join(f"{t}°: curved / straight" for t in THR) + " |\n|---|" + "---|" * len(THR))
R["R3"] = {}
for m in NAMES:
    row = []; R["R3"][m] = {}
    for t in THR:
        v = item_table(gen[gen.model == m], thr=t)
        c, s_ = v[v["shape"] != "straight"], v[v["shape"] == "straight"]
        R["R3"][m][t] = (round(c.imp.mean(), 3), round(s_.imp.mean(), 3) if len(s_) else None)
        row.append(f"{100*c.imp.mean():.0f}% / {100*s_.imp.mean():.0f}%")
    md.append(f"| {NAMES[m]} | " + " | ".join(row) + " |")

# ---------- R4: seed consistency and cross-scale item agreement ----------
md.append("\n## R4. Consistency across seeds and across model size\n")
R["R4"] = {}
for m in ["ltx2b", "ltx13b"]:
    v = item_table(gen[gen.model == m]); it = v[v["shape"] != "straight"].groupby("item_id").imp.agg(["mean", "count"])
    it = it[it["count"] >= 2]
    unanimous = int(((it["mean"] == 0) | (it["mean"] == 1)).sum())
    # agreement between two random valid samples of the same item vs. between items (chance agreement)
    p = v[v["shape"] != "straight"].imp.mean(); pair = []
    for iid, g in v[v["shape"] != "straight"].groupby("item_id"):
        x = g.imp.values.astype(int); n = len(x)
        if n >= 2: pair.append((x.sum() * (x.sum() - 1) + (n - x.sum()) * (n - x.sum() - 1)) / (n * (n - 1)))
    po = float(np.mean(pair)); pe = p * p + (1 - p) * (1 - p); kappa = (po - pe) / (1 - pe)
    R["R4"][m] = dict(items=len(it), unanimous=unanimous, agreement=round(po, 3), chance=round(pe, 3), kappa=round(kappa, 3))
    md.append(f"- {NAMES[m]}: {unanimous}/{len(it)} curved items have all valid samples agreeing; within-item agreement {po:.2f} vs chance {pe:.2f} (Fleiss-type kappa {kappa:.2f}).")
a = item_table(gen[gen.model == "ltx2b"]).groupby("item_id").imp.mean(); b = item_table(gen[gen.model == "ltx13b"]).groupby("item_id").imp.mean()
j = pd.concat([a, b], axis=1, keys=["2b", "13b"]).dropna(); j = j[~j.index.str.contains("straight")]
rho, pr = spearmanr(j["2b"], j["13b"]); R["R4"]["cross_scale"] = dict(n=len(j), rho=round(rho, 3), p=pr)
md.append(f"- Item rates of LTX 2B and 13B on the same curved items: Spearman rho = {rho:.2f} (n = {len(j)}, p = {pr:.2f}).")
for m in ["ltx2b", "ltx13b"]:
    v = item_table(gen[gen.model == m]); v = v[v["shape"] != "straight"]
    R["R4"][m]["by_speed"] = v.groupby("speed").imp.agg(["sum", "count"]).to_dict()
    sp = v.groupby("speed").imp.agg(["sum", "count"])
    md.append(f"- {NAMES[m]} by speed (curved tubes): " + ", ".join(f"{s} px/s {r['sum']}/{r['count']} ({100*r['sum']/r['count']:.0f}%)" for s, r in sp.iterrows()))

# ---------- R5: V-JEPA paired tests and ball-only calibration ----------
md.append("\n## R5. V-JEPA 2: paired item-level tests per view\n")
md.append("Gap = surprise(curving foil) − surprise(true exit), ball tokens, % of true. Positive = true exit expected. Wilcoxon signed-rank on the 24 curved items (two-sided); calibration with all tokens (as in the paper) and with ball tokens only.\n")
md.append("| Model, view | calibration all / ball | median gap, curved items | Wilcoxon p | items preferring curving (curved / straight) |\n|---|---|---|---|---|")
R["R5"] = {}
for name, path in [("ViT-L", f"{PILOT}/vjepa2/vjepa_probe.csv"), ("ViT-g", f"{BIG}/vjepa_g_probe.csv")]:
    d = pd.read_csv(path)
    pb = d.pivot_table(index=["item_id", "shape", "view"], columns="future", values="surprise_ball").reset_index()
    pa = d.pivot_table(index=["item_id", "shape", "view"], columns="future", values="surprise_all").reset_index()
    pb["gap"] = (pb.impetus - pb.correct) / pb.correct * 100
    pb["cal_all"] = (pa.freeze > pa.correct).values; pb["cal_ball"] = pb.freeze > pb.correct
    for view, g in pb.groupby("view"):
        cg = g[g["shape"] != "straight"]; sg = g[g["shape"] == "straight"]
        w = wilcoxon(cg.gap).pvalue
        R["R5"][f"{name}|{view}"] = dict(cal_all=int(g.cal_all.sum()), cal_ball=int(g.cal_ball.sum()), median_gap=round(cg.gap.median(), 2), wilcoxon_p=w,
                                          pref_curved=int((cg.gap < 0).sum()), pref_straight=int((sg.gap < 0).sum()))
        r = R["R5"][f"{name}|{view}"]
        md.append(f"| {name}, {view} | {r['cal_all']}/30 / {r['cal_ball']}/30 | {r['median_gap']:+.2f}% | {w:.3g} | {r['pref_curved']}/24 / {r['pref_straight']}/6 |")

# ---------- R6: VLM scoring fixes ----------
md.append("\n## R6. VLM scoring, corrected\n")
q = pd.read_csv(f"{BIG}/vlm_answers.csv")
# fix 1: on the straight tube, only a bend towards the side used for the straight tube's control foil counts as curving;
# since the straight tube has no defined side, report 'any bend' / 2 as the chance-comparable rate.
st = q[q["shape"] == "straight"]; anyb = (st.choice != "straight").mean()
R["R6"] = dict(q72_straight_anybend=float(anyb), q72_straight_corrected=float(anyb / 2), q72_curved=float((q[q["shape"] != "straight"].label == "impetus").mean()))
md.append(f"- Qwen2.5-VL 72B: any bend on the straight tube {100*anyb:.0f}% → corrected (one side only) {100*anyb/2:.0f}%; curved tubes {100*R['R6']['q72_curved']:.0f}% keeps curving. Chance under the corrected rule is 33% for both.")
sm = pd.read_csv(f"{VLMS}/vlm_summary.csv").groupby(["name", "shape"])[["n_curving", "n_other", "n_straight", "n_valid"]].sum()
md.append("- Small VLMs, bias-free index: among answers that are *not* straight, the share that keep curving. Two of the three wrong options keep curving, so a guesser scores 67%; above 67% = impetus preference, below = outward preference.\n")
md.append("| Model | " + " | ".join(SL[s] for s in SHAPES) + " | curved tubes, binomial test vs 2/3 |\n|---|" + "---|" * 6)
R["R6"]["small"] = {}
for nm in ["Qwen2.5-VL 3B", "Qwen2.5-VL 7B", "SmolVLM2 2.2B"]:
    row = []
    for s in SHAPES:
        r = sm.loc[(nm, s)]; row.append(f"{100*r.n_curving/(r.n_curving+r.n_other):.0f}%")
    cc = sm.loc[nm].loc[CURVED]; k, n = int(cc.n_curving.sum()), int(cc.n_curving.sum() + cc.n_other.sum())
    bt = binomtest(k, n, 2 / 3); R["R6"]["small"][nm] = dict(k=k, n=n, p=bt.pvalue)
    md.append(f"| {nm} | " + " | ".join(row) + f" | {k}/{n} = {100*k/n:.0f}%, p = {bt.pvalue:.2g} |")

# ---------- Figure S1: continuous bend distributions ----------
fig, axs = plt.subplots(1, 3, figsize=(6.3, 2.2), sharey=True)
for ax, m in zip(axs, NAMES):
    d = gen[gen.model == m]
    for i, s in enumerate(SHAPES):
        x = d[(d["shape"] == s)]
        ok = x[x.label_strict.isin(VALID)].bend_deg.dropna(); bad = x[~x.label_strict.isin(VALID)].bend_deg.dropna()
        jit = rng.uniform(-0.18, 0.18, len(ok)); ax.plot(np.full(len(ok), i) + jit, ok.clip(-60, 120), "o", ms=2.8, color=C[0], alpha=0.8, mew=0)
        jb = rng.uniform(-0.18, 0.18, len(bad)); ax.plot(np.full(len(bad), i) + jb, bad.clip(-60, 120), "o", ms=2.8, mfc="none", color="#9a998f", mew=0.6)
        if len(ok): ax.plot([i - 0.28, i + 0.28], [ok.median()] * 2, color=INK, lw=1.2)
    ax.axhspan(-5, 5, color=GRID, lw=0); ax.axhline(0, color="#c3c2b7", lw=0.6)
    ax.set_xticks(range(5)); ax.set_xticklabels([SL[s] for s in SHAPES]); ax.set_title(NAMES[m], fontsize=8, color=INK)
axs[0].set_ylabel("chord angle after exit (°)")
fig.tight_layout(pad=0.3); fig.savefig(f"{FIG}/figS1_bends.pdf"); plt.close(fig)

# ---------- Figure S2: threshold sensitivity ----------
fig, ax = plt.subplots(figsize=(3.6, 2.1))
for j, m in enumerate(NAMES):
    ys = [R["R3"][m][t][0] * 100 for t in THR]; ys2 = [R["R3"][m][t][1] * 100 if R["R3"][m][t][1] is not None else np.nan for t in THR]
    ax.plot(THR, ys, "o-", color=C[[0, 6, 1][j]], ms=3, lw=1, label=f"{NAMES[m]}, curved")
    ax.plot(THR, ys2, "o--", color=C[[0, 6, 1][j]], ms=3, lw=1, mfc="white", label=f"{NAMES[m]}, straight")
ax.axvline(5, color=MUTED, lw=0.6, ls=":"); ax.set_xlabel("threshold (°)"); ax.set_ylabel("% valid clips deviating"); ax.set_ylim(-3, 103)
ax.yaxis.grid(True, color=GRID, lw=0.5); ax.legend(fontsize=5.5, frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
fig.tight_layout(pad=0.3); fig.savefig(f"{FIG}/figS2_threshold.pdf"); plt.close(fig)

json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
open(os.path.join(HERE, "tables.md"), "w").write("# Reanalysis of existing outputs\n\nMade by `reanalyze.py` from saved outputs only.\n\n" + "\n".join(md) + "\n")
print("\n".join(md))
