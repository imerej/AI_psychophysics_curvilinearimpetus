import pandas as pd, numpy as np, json, math, sys, re
from scipy.stats import spearmanr
R="/home/user/ai_psychophysics_curvilinearimpetus/docs/paper/reanalysis"
src=open(f"{R}/review/loops.py").read().split("out=[]")[0]; exec(src)
def geom(q, n_seg=20):
    q = q[np.all(np.isfinite(q), axis=1)]
    if len(q) < 4: return None
    seg = np.hypot(*np.diff(q, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] < 1e-6: return None
    t = np.linspace(0, s[-1], n_seg + 1)
    r = np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)
    h = np.unwrap(np.arctan2(np.diff(r[:, 1]), np.diff(r[:, 0]))); k = 4
    return math.degrees(h[-k:].mean()-h[:k].mean())
res={}
for s in ["orig","mirror","matched","layouts"]:
    d=pd.read_csv(f"{B}/results-6dec/per_clip_{s}.csv")
    d=d[(d.model=="ltx2b")&d["shape"].isin(["c270","spiral"])&d.item_id.str.contains("_v120_")&~d.label_strict.str.startswith("invalid")]
    for _,r in d.iterrows():
        p=np.array([x if x is not None else [np.nan,np.nan] for x in json.loads(r["path"])],float)
        q=aligned(p,metaf(s,r.item_id)); q=q[np.isfinite(q[:,0])&(q[:,0]>=0)]
        g=geom(q)
        if g is not None: res.setdefault(r["shape"],[]).append(g)
for k,v in res.items(): print("2B 120 early-late",k,np.median(v),len(v))
# segment spearman perm
d=pd.read_csv(f"{B}/results-6dec/per_clip_segment.csv"); d=d[~d.label_strict.str.startswith("invalid")]
d["imp"]=d.label_strict=="impetus"; d["L"]=d.item_id.str.extract(r"L(\d+)")[0].astype(float)
d["speed"]=d.item_id.str.extract(r"_v(\d+)_")[0]
rng=np.random.default_rng(1)
for m in ["ltx13b","ltx2b"]:
    it=d[d.model==m].groupby("item_id").agg(imp=("imp","mean"),L=("L","first"),speed=("speed","first")).reset_index()
    it["bend"]=it.item_id.str[-1]
    it["block"]=it.speed+it.bend
    rho=spearmanr(it.L,it.imp).statistic
    null=[spearmanr(it.groupby("block").L.transform(lambda s: rng.permutation(s.values)),it.imp).statistic for _ in range(10000)]
    print(m,"seg rho %.2f p %.5f n %d"%(rho,np.mean(np.array(null)<=rho),len(it)), it.block.unique()[:6])
