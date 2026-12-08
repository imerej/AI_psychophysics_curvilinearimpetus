"""Figures and statistics for the paper, computed only from existing results in the project folder.
No model is run and no stimulus is generated."""
import json, sys, os, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from scipy.stats import fisher_exact, mannwhitneyu

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
BIG = os.path.join(REPO, "experiments", "runpod-bigrun", "results-24nov")       # 24 Nov RunPod run, scored
PILOT = os.path.join(REPO, "experiments", "pilot", "v2")                         # LTX 2B and V-JEPA ViT-L runs
VLMS = os.path.join(REPO, "experiments", "vlm-small")                             # small VLMs on Kaggle
STIM = os.path.join(REPO, "stimuli", "A1_3d")                                     # preview renders + meta3d.json
# the v2 renders the models received (768x512, 24 fps; experiments/runpod-bigrun/get_stimuli.sh), if present
STIM2 = os.environ.get("STIM_DIR", os.path.join(REPO, "experiments", "runpod-bigrun", "stim3d"))
STIM2 = os.path.join(STIM2, "A1") if os.path.isdir(os.path.join(STIM2, "A1")) else STIM2
if not os.path.isfile(os.path.join(STIM2, "A1_tube_c90_v120_s1", "meta3d.json")):
    sys.exit(f"v2 stimuli not found in {STIM2}: run experiments/runpod-bigrun/get_stimuli.sh or set STIM_DIR "
             "(stimuli/A1_3d is the older 480x320 render and is not used for the figures)")
rng = np.random.default_rng(0)

def item_boot(v, col, n_boot=5000):
    """95% interval for a pooled rate, resampling whole items (repeated samples of an item stay together)."""
    it = v.groupby("item_id")[col].agg(["sum", "count"])
    if len(it) == 0: return (np.nan, np.nan, np.nan)
    s_, c_ = it["sum"].values, it["count"].values; idx = rng.integers(0, len(it), (n_boot, len(it)))
    b = s_[idx].sum(1) / c_[idx].sum(1)
    return s_.sum() / c_.sum(), np.percentile(b, 2.5), np.percentile(b, 97.5)
HERE_ = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE_, "figures")
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, MUTED, GRID = "#1f1f1d", "#6b6a64", "#e1e0d9"
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})
SHAPES = ["straight", "c90", "c180", "c270", "spiral"]
SL = {"straight": "straight", "c90": "90°", "c180": "180°", "c270": "270°", "spiral": "spiral"}

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h

stats = {}
# ---------- generators ----------
big = pd.read_csv(f"{BIG}/per_clip.csv")
l2 = pd.read_csv(f"{PILOT}/results_all/per_clip_strict.csv")
l2 = l2[(l2.model == "ltx") & (l2["mode"] == "clip")]
VALID = ["impetus", "no_bias", "centrifugal"]
gens = {"LTX-Video 2B": l2, "LTX-Video 13B": big[big.model == "ltx13b"], "Wan 2.2 A14B": big[big.model == "wan22"]}
rates = {}
for name, d in gens.items():
    v = d[d.label_strict.isin(VALID)].assign(imp=lambda x: (x.label_strict == "impetus") | ((x["shape"] == "straight") & (x.label_strict == "centrifugal")))   # straight: either side
    rates[name] = {s: (int(v[v["shape"] == s].imp.sum()), int((v["shape"] == s).sum())) for s in SHAPES}
    cur = v[v["shape"] != "straight"]; st = v[v["shape"] == "straight"]
    clip_p = fisher_exact([[cur.imp.sum(), len(cur) - cur.imp.sum()], [st.imp.sum(), len(st) - st.imp.sum()]], alternative="greater").pvalue
    it = v.groupby(["item_id", "shape"]).imp.mean().reset_index(); it["maj"] = it.imp > 0.5
    ic, ist = it[it["shape"] != "straight"], it[it["shape"] == "straight"]
    item_p = fisher_exact([[ic.maj.sum(), len(ic) - ic.maj.sum()], [ist.maj.sum(), len(ist) - ist.maj.sum()]], alternative="greater").pvalue
    mw = mannwhitneyu(ic.imp, ist.imp, alternative="greater").pvalue if len(ist) else np.nan
    n_all = len(d); n_valid = len(v)
    lab = d.label_strict.value_counts().to_dict()
    stats[name] = dict(n_total=n_all, n_valid=n_valid, labels=lab, curved=(int(cur.imp.sum()), len(cur)), straight=(int(st.imp.sum()), len(st)),
                       clip_fisher_p=clip_p, items_curved=(int(ic.maj.sum()), len(ic)), items_straight=(int(ist.maj.sum()), len(ist)),
                       item_fisher_p=item_p, item_mw_p=mw, rates=rates[name],
                       outward_curved=int((cur.label_strict == "centrifugal").sum()), straightpath_curved=int((cur.label_strict == "no_bias").sum()),
                       median_bend=v.groupby("shape").bend_deg.median().round(1).to_dict(),
                       by_speed=v[v["shape"] != "straight"].groupby("speed").imp.agg(["sum", "count"]).to_dict())

# ---------- VLMs ----------
q72 = pd.read_csv(f"{BIG}/vlm_answers.csv")
stats["Qwen2.5-VL 72B"] = dict(n=len(q72), choices=q72.choice.value_counts().to_dict())
small = pd.read_csv(f"{VLMS}/vlm_summary.csv")
g = small.groupby(["name", "shape"])[["n_valid", "n_curving", "n_straight", "n_other", "n_total"]].sum()
stats["small_vlm"] = {f"{a}|{b}": r.to_dict() for (a, b), r in g.iterrows()}
stats["small_vlm_total"] = (int(small.n_total.sum()), int(small.n_valid.sum()))
letters = pd.read_csv(f"{VLMS}/vlm_letters.csv")
stats["letters"] = letters.set_index("name").round(3).to_dict("index")

# ---------- V-JEPA ----------
def vj(path):
    d = pd.read_csv(path)
    p = d.pivot_table(index=["item_id", "shape", "view"], columns="future", values="surprise_ball").reset_index()
    a = d.pivot_table(index=["item_id", "shape", "view"], columns="future", values="surprise_all").reset_index()
    p["pref_curve"] = p["impetus"] < p["correct"]
    p["cal"] = (a["freeze"] > a["correct"]).values          # calibration as in score_bigrun.py (all future tokens)
    p["cal_ball"] = p["freeze"] > p["correct"]
    p["gap"] = (p["impetus"] - p["correct"]) / p["correct"] * 100
    return p
vl = vj(f"{PILOT}/vjepa2/vjepa_probe.csv"); vl["model"] = "ViT-L"
vg = vj(f"{BIG}/vjepa_g_probe.csv"); vg["model"] = "ViT-g"
vv = pd.concat([vl, vg])
tab = vv.groupby(["model", "view", "shape"]).pref_curve.mean().unstack()
cal = vv.groupby(["model", "view"]).cal.agg(["sum", "count"])
calb = vv.groupby(["model", "view"]).cal_ball.agg(["sum", "count"])
stats["vjepa_pref"] = {f"{a}|{b}": r.round(3).to_dict() for (a, b), r in tab.iterrows()}
stats["vjepa_cal_ball"] = {f"{a}|{b}": int(v) for (a, b), v in vv.groupby(["model", "view"]).cal_ball.sum().items()}
stats["vjepa_cal"] = {f"{a}|{b}": [int(r["sum"]), int(r["count"])] for (a, b), r in cal.iterrows()}
stats["vjepa_gap_median"] = {f"{a}|{b}": r.round(2).to_dict() for (a, b), r in vv.groupby(["model", "view", "shape"]).gap.median().unstack().iterrows()}

HUM_DRAW = {"c180": (16, 48), "spiral": (24, 47)}   # McCloskey et al. 1980 (33%, 51%)
HUM_CHOICE = {"spiral": (19, 72)}                  # McCloskey & Kohl 1983, Exp 2

# ---------- Figure 1: stimuli ----------
fig, axs = plt.subplots(1, 5, figsize=(6.3, 1.15))
for ax, s in zip(axs, SHAPES):
    dd = f"{STIM2}/A1_tube_{s}_v120_s1"; m = json.load(open(f"{dd}/meta3d.json"))
    ax.imshow(Image.open(f"{dd}/still.png")); c = m["critical_frame"]; W1, H1 = Image.open(f"{dd}/still.png").size
    t = np.array(m["full_ball_xy_px"]); ax.plot(t[:c + 1, 0], t[:c + 1, 1], color="white", lw=0.8, ls=":")
    ax.plot(t[c:, 0], t[c:, 1], color=C[5], lw=1.4)
    if "anomalous_impetus_ball_xy_px" in m:
        a = np.array(m["anomalous_impetus_ball_xy_px"]); ax.plot(a[c:, 0], a[c:, 1], color=C[4], lw=1.4, ls="--")
    ax.set_xlim(0, W1); ax.set_ylim(H1, 0); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(SL[s], fontsize=8, color=INK)
    for sp in ax.spines.values(): sp.set_visible(False)
fig.tight_layout(pad=0.2); fig.savefig(f"{OUT}/fig1_stimuli.pdf"); plt.close(fig)

# ---------- Figure 2: tracked paths ----------
def paths(d, item):
    r = d[(d.item_id == item)]
    return [(np.array([q for q in json.loads(p) if q and len(q) == 2]), lab) for p, lab in zip(r.path, r.label_strict) if isinstance(p, str)]
fig, axs = plt.subplots(1, 3, figsize=(6.3, 1.75))
panels = [("LTX-Video 13B", big[big.model == "ltx13b"], "A1_tube_c270_v120_s2"),
          ("LTX-Video 13B", big[big.model == "ltx13b"], "A1_tube_spiral_v200_s1"),
          ("Wan 2.2 A14B", big[big.model == "wan22"], "A1_tube_c90_v120_s1")]
col = {"impetus": C[4], "no_bias": C[0], "centrifugal": C[1]}
for ax, (nm, d, item) in zip(axs, panels):
    shape = item.split("_")[2]; v = item.split("_")[3]; sd = item.split("_")[4]
    dd = f"{STIM2}/{item}"; m = json.load(open(f"{dd}/meta3d.json")); k = 768 / m["size"][0]
    ax.imshow(Image.open(f"{dd}/still.png").resize((768, 512)), alpha=0.55); c = m["critical_frame"]
    t = np.array(m["full_ball_xy_px"]) * k; a = np.array(m["anomalous_impetus_ball_xy_px"]) * k
    ax.plot(t[c:, 0], t[c:, 1], color=C[5], lw=1.6); ax.plot(a[c:, 0], a[c:, 1], color=C[5], lw=1.2, ls="--")
    for p, lab in paths(d, item):
        ax.plot(p[:, 0], p[:, 1], color=col.get(lab, "#9a998f"), lw=1.1, ls="-" if lab in col else ":")
        ax.plot(p[0, 0], p[0, 1], "o", ms=2.5, color=INK)
    ax.set_xlim(0, 768); ax.set_ylim(512, 0); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{nm}, {SL[shape]} tube", fontsize=8, color=INK)
from matplotlib.lines import Line2D
hl = [Line2D([], [], color=C[5], lw=1.6, label="true exit"), Line2D([], [], color=C[5], ls="--", lw=1.2, label="curved reference path"),
      Line2D([], [], color=C[4], lw=1.1, label="toward the bend"), Line2D([], [], color=C[0], lw=1.1, label="tangent-aligned"),
      Line2D([], [], color=C[1], lw=1.1, label="opposite side"), Line2D([], [], color="#9a998f", ls=":", lw=1.1, label="excluded")]
fig.legend(handles=hl, loc="lower center", ncol=6, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(pad=0.2, rect=(0, 0.08, 1, 1)); fig.savefig(f"{OUT}/fig2_paths.pdf", bbox_inches="tight", pad_inches=0.03); plt.close(fig)

# ---------- Figure 3: event rate among valid clips, and invalid share among all attempts ----------
fig, ax0 = plt.subplots(figsize=(6.3, 3.3)); figB, axB = plt.subplots(figsize=(3.6, 2.4)); axs = [ax0, axB]
series = [("LTX-Video 2B", C[0], "o"), ("LTX-Video 13B", C[6], "s"), ("Wan 2.2 A14B", C[1], "D")]
x = np.arange(5); off = {"LTX-Video 2B": -0.2, "LTX-Video 13B": 0.0, "Wan 2.2 A14B": 0.2}
ax = axs[0]; stats["fig3_item_ci"] = {}
off = {"LTX-Video 2B": -0.12, "LTX-Video 13B": 0.12}
for nm, cc, mk in series[:2]:
    d = gens[nm]; v = d[d.label_strict.isin(VALID)].assign(imp=lambda q: (q.label_strict == "impetus") | ((q["shape"] == "straight") & (q.label_strict == "centrifugal")))
    for i, s_ in enumerate(SHAPES):
        vs = v[v["shape"] == s_]
        if len(vs) == 0: continue
        p, lo, hi = item_boot(vs, "imp"); n = len(vs)
        stats["fig3_item_ci"][f"{nm}|{s_}"] = [round(p, 3), round(lo, 3), round(hi, 3), n]
        ax.errorbar(x[i] + off[nm], p * 100, yerr=[[max(0, (p - lo) * 100)], [max(0, (hi - p) * 100)]], fmt=mk, color=cc,
                    ms=4.5 if n >= 5 else 3, mfc=cc if n >= 5 else "white", elinewidth=0.9, capsize=0, label=nm if i == 0 else None)
ax.set_xticks(x); ax.set_xticklabels([SL[q] for q in SHAPES]); ax.set_ylim(-5, 105); ax.set_yticks([0, 25, 50, 75, 100])
ax.set_ylabel("% valid clips deviating")
ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
ax.set_title("Deviation toward the bend among valid clips, by tube shape", fontsize=8.5, loc="left", color=INK)
ax = axs[1]; stats["fig3_invalid"] = {}
for j, (nm, cc, mk) in enumerate(series):
    d = gens[nm]
    for k_, cond in enumerate(["curved", "straight"]):
        dd_ = d[(d["shape"] != "straight") if cond == "curved" else (d["shape"] == "straight")]
        bad = int((~dd_.label_strict.isin(VALID)).sum()); n = len(dd_)
        stats["fig3_invalid"][f"{nm}|{cond}"] = [bad, n]
        xx = j + (k_ - 0.5) * 0.36
        ax.bar(xx, 100 * bad / n, width=0.34, color=cc if cond == "curved" else "white", edgecolor=cc, lw=1)
        ax.text(xx, 100 * bad / n + 2, f"{bad}/{n}", fontsize=5.5, color=INK, ha="center")
ax.set_xticks(range(3)); ax.set_xticklabels(["LTX 2B", "LTX 13B", "Wan 2.2"]); ax.set_ylim(0, 105)
ax.set_ylabel("% of attempts invalid"); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=MUTED, edgecolor=MUTED, label="curved tubes"), Patch(facecolor="white", edgecolor=MUTED, label="straight tube")],
          fontsize=6.5, frameon=False, loc="upper left")
ax.set_title("Invalid among all attempts", fontsize=8, loc="left", color=INK)
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig3_main.pdf"); plt.close(fig)
figB.tight_layout(pad=0.3); figB.savefig(f"{OUT}/figS5_invalid.pdf"); plt.close(figB)

# ---------- Figure 4: judging readouts ----------
fig, axs = plt.subplots(1, 2, figsize=(6.3, 2.9))
ax = axs[0]; names = ["Qwen2.5-VL 3B", "Qwen2.5-VL 7B", "SmolVLM2 2.2B"]
VLM_ID = {"Qwen2.5-VL 3B": "Qwen/Qwen2.5-VL-3B-Instruct", "Qwen2.5-VL 7B": "Qwen/Qwen2.5-VL-7B-Instruct", "SmolVLM2 2.2B": "HuggingFaceTB/SmolVLM2-2.2B-Instruct"}
vresp = pd.read_csv(f"{VLMS}/vlm_responses.csv"); vresp = vresp[vresp.valid == 1].copy(); vtr = pd.read_csv(f"{VLMS}/trials.csv").set_index("trial")
vresp["is_straight"] = vresp.category == "straight"
pl = vresp.groupby(["model", "setting"]).letter.value_counts(normalize=True)
vresp["e_straight"] = [sum(pl.get((r.model, r.setting, L), 0) for L in "ABCD" if vtr.loc[r.trial, f"opt_{L}"] == "straight") for r in vresp.itertuples()]
for j, nm in enumerate(names):
    ys = []; los = []; his = []
    rr = vresp[vresp.model == VLM_ID[nm]]
    for s in SHAPES:
        vs = rr[rr["shape"] == s].rename(columns={"item": "item_id"}); p, lo, hi = item_boot(vs, "is_straight")
        ys.append(p * 100); los.append((p - lo) * 100); his.append((hi - p) * 100)
    ax.errorbar(x + (j - 1) * 0.18, ys, yerr=[los, his], fmt="o-", color=C[j], ms=3.5, lw=1, elinewidth=0.8, label=nm)
    lo_only = [100 * rr[rr["shape"] == s].e_straight.mean() for s in SHAPES]
    ax.plot(x + (j - 1) * 0.18, lo_only, "_", color=C[j], ms=6, mew=1.2)
ax.axhline(25, color=MUTED, ls="--", lw=0.8); ax.text(-0.3, 21, "chance", fontsize=6, color=MUTED, ha="left")
ax.plot([], [], "_", color=MUTED, ms=6, mew=1.2, label="letter-only rule")
ax.set_xticks(x); ax.set_xticklabels([SL[s] for s in SHAPES]); ax.set_ylim(0, 100); ax.set_ylabel("% correct (straight path)")
ax.set_title("A  Small VLMs, 4-choice diagram", fontsize=8, loc="left", color=INK); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.legend(fontsize=6, frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.13))
ax = axs[1]
rows = [("ViT-L", "crop12", C[0], "ViT-L, 512-px crop"), ("ViT-L", "crop24", C[2], "ViT-L, 256-px crop"),
        ("ViT-g", "crop24", C[6], "ViT-g, 256-px crop"), ("ViT-g", "whole", "#9a998f", "ViT-g, whole frame")]
for j, (mdl, view, cc, lab) in enumerate(rows):
    ys = [tab.loc[(mdl, view)][s] * 100 for s in SHAPES]; cs, cn = calb.loc[(mdl, view)]
    ax.plot(x + (j - 1.5) * 0.12, ys, "o-" if cs / cn > 0.9 else "o:", color=cc, ms=3.5, lw=1, mfc=cc if cs / cn > 0.9 else "white",
            label=f"{lab} [{int(cs)}/{int(cn)}]")
ax.axhline(50, color=MUTED, ls="--", lw=0.8); ax.text(-0.3, 52, "no preference", fontsize=6, color=MUTED, ha="left")
ax.set_xticks(x); ax.set_xticklabels([SL[s] for s in SHAPES]); ax.set_ylim(-3, 103); ax.set_ylabel("% items preferring curving")
ax.set_title("B  V-JEPA 2, surprise on ball tokens", fontsize=8, loc="left", color=INK); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.legend(fontsize=6, frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.13))
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig4_judges.pdf"); plt.close(fig)

json.dump(stats, open(os.path.join(HERE_, "stats.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps({k: v for k, v in stats.items() if k in gens}, indent=1, default=str))
print(tab.round(2)); print(cal)
print(pd.DataFrame(stats["vjepa_gap_median"]).T)
