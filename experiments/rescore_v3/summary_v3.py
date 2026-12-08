"""Summary of the v3 rescoring: exclusions (every flag) and the main contrasts, old vs new."""
import pandas as pd, numpy as np, os
from scipy.stats import fisher_exact
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B = f"{E}/runpod-bigrun"
F = ["f_lost", "f_degraded", "f_scene", "f_stop", "f_reverse"]
l2 = pd.read_csv(f"{E}/pilot/v2/results_all/per_clip_strict.csv"); l2["model"] = "ltx2b"
big = pd.read_csv(f"{B}/results-24nov/per_clip.csv")
cos = pd.read_csv(f"{E}/../docs/paper/reanalysis/cosmos2b_per_clip.csv")
main = pd.concat([l2, big, cos], ignore_index=True)
pooled = pd.concat([pd.read_csv(f"{B}/results-6dec/per_clip_{s}.csv").assign(set=s) for s in ["orig", "mirror", "matched", "layouts"]])
pooled = pooled[pooled.model.isin(["ltx13b", "ltx2b"])]
seg = pd.read_csv(f"{B}/results-6dec/per_clip_segment.csv")
out = []
def P(*a): out.append(" ".join(str(x) for x in a))
def ev(d, col):
    lab = d[col]; st = d["shape"] == "straight"
    return (lab == "impetus") | (st & (lab == "centrifugal"))
def valid(d, col): return ~d[col].str.startswith("invalid")
def contrast(d, col):
    v = d[valid(d, col)].copy(); v["ev"] = ev(v, col)
    c, s = v[v["shape"] != "straight"], v[v["shape"] == "straight"]
    it = v.groupby(["item_id", "shape"]).ev.mean().reset_index(); it["maj"] = it.ev > .5
    ic, is_ = it[it["shape"] != "straight"], it[it["shape"] == "straight"]
    p = fisher_exact([[ic.maj.sum(), len(ic) - ic.maj.sum()], [is_.maj.sum(), len(is_) - is_.maj.sum()]], alternative="greater").pvalue
    return f"curved {c.ev.sum()}/{len(c)} ({c.ev.mean():.0%}), straight {s.ev.sum()}/{len(s)} ({s.ev.mean() if len(s) else float('nan'):.0%}); items {ic.maj.sum()}/{len(ic)} vs {is_.maj.sum()}/{len(is_)}, p={p:.2g}"
P("## Main runs (old = v2 labels, new = v3)\n")
for m in ["ltx2b", "ltx13b", "wan22", "cosmos2b"]:
    d = main[main.model == m]
    P(f"- {m}: attempts {len(d)}; valid old {valid(d,'label_strict_v2').sum()}, new {valid(d,'label_strict').sum()}")
    P(f"    old: {contrast(d,'label_strict_v2')}")
    P(f"    new: {contrast(d,'label_strict')}")
P("\n## Exclusion flags, main runs (a clip can carry several flags)\n")
P("| Model | Tubes | Attempts | valid | lost | degraded | scene | stop | reverse | >1 flag |"); P("|---|---|---|---|---|---|---|---|---|---|")
for m in ["ltx2b", "ltx13b", "wan22", "cosmos2b"]:
    for cond in ["curved", "straight"]:
        d = main[(main.model == m) & ((main["shape"] == "straight") == (cond == "straight"))]
        fl = d[F].astype(bool)
        P(f"| {m} | {cond} | {len(d)} | {valid(d,'label_strict').sum()} | " + " | ".join(str(int(fl[f].sum())) for f in F) + f" | {int((fl.sum(1) > 1).sum())} |")
P("\n## Old exclusive category -> new flags (LTX main runs)\n")
mm = main[main.model.isin(["ltx2b", "ltx13b"])]
P(pd.crosstab(mm.label_strict_v2.where(mm.label_strict_v2.str.startswith("invalid"), "valid"), mm.label_strict.where(mm.label_strict.str.startswith("invalid"), "valid")).to_string())
P("\n## Pooled follow-up sets (original, mirrored, height-matched, rotated; prompt A)\n")
for m in ["ltx13b", "ltx2b"]:
    d = pooled[pooled.model == m]
    P(f"- {m}: attempts {len(d)}, valid old {valid(d,'label_strict_v2').sum()} new {valid(d,'label_strict').sum()}")
    P(f"    old: {contrast(d,'label_strict_v2')}")
    P(f"    new: {contrast(d,'label_strict')}")
    fl = d[F].astype(bool); P("    flags: " + ", ".join(f"{f[2:]} {int(fl[f].sum())}" for f in F))
P("\n## Straight end section (toward the arc's bend, by L)\n")
for m in ["ltx13b", "ltx2b"]:
    d = seg[seg.model == m].copy(); d["L"] = d.item_id.str.extract(r"L(\d+)")[0].astype(int)
    for col in ["label_strict_v2", "label_strict"]:
        v = d[valid(d, col)]
        P(f"- {m} {col}: " + ", ".join(f"L={L}: {(g[col]=='impetus').sum()}/{len(g)}" for L, g in v.groupby("L")))
txt = "\n".join(out); print(txt); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "summary_v3.md"), "w").write("# Rescoring v3\n\n" + txt + "\n")
