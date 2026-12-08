"""Tracking results for every straight-tube clip flagged 'scene' (scene changed or second ball)."""
import pandas as pd, numpy as np, glob, os, json, math
R = "/home/user/ai_psychophysics_curvilinearimpetus/docs/paper/reanalysis"
exec(open(f"{R}/review/loops.py").read().split("out=[]")[0])
def geom(q, n=20):
    q = q[np.all(np.isfinite(q), 1)]
    if len(q) < 4: return np.nan, np.nan
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    if s[-1] < 1e-6: return np.nan, np.nan
    t = np.linspace(0, s[-1], n + 1); r = np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)
    h = np.unwrap(np.arctan2(np.diff(r[:, 1]), np.diff(r[:, 0])))
    return math.degrees(h[:4].mean()), math.degrees(h[-4:].mean() - h[:4].mean())
def setof(j):
    for k, v in [("mirror", "mirror"), ("matched", "matched"), ("layouts", "layouts"), ("seg", "segment")]:
        if k in j: return v
    return "orig"
d = pd.concat([pd.read_csv(f).assign(job=os.path.basename(f)[:-4]) for f in glob.glob("scored/*.csv")], ignore_index=True)
d["model"] = d.model.replace({"ltx2b_oct": "ltx2b"})
x = d[(d["shape"] == "straight") & d.f_scene.astype(bool)].copy()
rows = []
for _, r in x.iterrows():
    s = setof(r.job)
    for s2 in [s, "mirror", "layouts", "orig", "matched"]:
        try: m = metaf(s2, r.item_id); s = s2; break
        except FileNotFoundError: pass
    p = np.array([v if v is not None else [np.nan, np.nan] for v in json.loads(r["path"])], float)
    q = aligned(p, m); q = q[np.isfinite(q[:, 0]) & (q[:, 0] >= 0)]
    eh, hc = geom(q)
    other = [f for f in ["stop", "reverse", "degraded", "lost"] if bool(r[f"f_{f}"])]
    rows.append(dict(model=r.model, run=r.job, item=r.item_id, sample=r["sample"], set=s,
                     direction={"impetus": "toward ref. side", "centrifugal": "away from ref. side", "no_bias": "straight (±5°)"}.get(r.label_dir, r.label_dir),
                     chord_deg=round(r.bend_deg, 1) if pd.notna(r.bend_deg) else None, early_heading=round(eh, 1), heading_change=round(hc, 1),
                     points=int(r.n_points), changed=round(r.changed, 2), two_ball_frames=int(r.two_ball_frames), other_flags="+".join(other) or "none",
                     file=f"flagged_clips/scene/{r.model if r.job!='ltx2b_oct' else 'ltx2b_oct'}__{r.job}__{r.item_id}__{r['sample']}.mp4"))
o = pd.DataFrame(rows).sort_values(["model", "run", "item", "sample"])
o.to_csv("scene_straight_tracking.csv", index=False)
print(len(o)); print(o.groupby("model").direction.value_counts())
print(o.groupby("model").other_flags.value_counts())
print(o.groupby("model")[["chord_deg", "heading_change"]].describe().T.round(1))
print((o.two_ball_frames >= 5).groupby(o.model).sum(), (o.changed > .5).groupby(o.model).sum())
o["dev"] = o.direction.str.contains("side")
print(o.groupby("model").dev.agg(["sum", "count"]))
print(o[["model","item","sample","direction","chord_deg","heading_change","other_flags"]].to_string(index=False))
