import pandas as pd, numpy as np, json, math
from scipy.stats import binomtest, spearmanr
B="/home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun"
rng=np.random.default_rng(1)
fr=[]
for s in ["orig","mirror","matched","layouts"]:
    d=pd.read_csv(f"{B}/results-6dec/per_clip_{s}.csv"); d["set"]=s; fr.append(d)
d=pd.concat(fr,ignore_index=True); d=d[d.model.isin(["ltx13b","ltx2b"])]
d["valid"]=~d.label_strict.str.startswith("invalid"); d["imp"]=((d.label_strict=="impetus")|((d["shape"]=="straight")&(d.label_strict=="centrifugal"))).astype(int)  # straight: either side
d["speed"]=d.item_id.str.extract(r"_v(\d+)_")[0]; d["scene"]=d.set+":"+d.item_id
v=d[d.valid].copy()
def cboot(a,b,n=10000):
    """cluster (scene) bootstrap of rate(a)-rate(b); a,b dataframes of valid outputs"""
    ga=[g.imp.values for _,g in a.groupby("scene")]; gb=[g.imp.values for _,g in b.groupby("scene")]
    da=[];
    sa=np.array([x.sum() for x in ga]); na=np.array([len(x) for x in ga]); sb=np.array([x.sum() for x in gb]); nb=np.array([len(x) for x in gb])
    ia=rng.integers(0,len(ga),(n,len(ga))); ib=rng.integers(0,len(gb),(n,len(gb)))
    diff=sa[ia].sum(1)/na[ia].sum(1)-sb[ib].sum(1)/nb[ib].sum(1)
    obs=sa.sum()/na.sum()-sb.sum()/nb.sum()
    lo,hi=np.percentile(diff,[2.5,97.5]); p=2*min((diff<=0).mean(),(diff>=0).mean())
    return f"{obs*100:+.0f} pts [{lo*100:+.0f}, {hi*100:+.0f}], p≈{max(p,1/n):.3g} ({len(ga)} vs {len(gb)} scenes)"
def itemrate(x): return x.groupby("scene").imp.mean().mean()
c=v[v["shape"]!="straight"]
out={}
for m in ["ltx13b","ltx2b"]:
    x=c[c.model==m]; s=v[(v.model==m)&(v["shape"]=="straight")]
    print("==",m)
    print(" speed 200-120:",cboot(x[x.speed=="200"],x[x.speed=="120"]))
    for fam in ["orig","mirror","layouts"]:
        print(" curved-straight",fam,cboot(x[x.set==fam],s[s.set==fam]))
    print(" pooled curved-straight",cboot(x,s))
    print(" scene-mean rates: curved %.2f straight %.2f"%(itemrate(x),itemrate(s)))
    for a,b in [("c90","c180"),("c180","c270"),("c270","spiral"),("c180","spiral")]:
        print(f"  {b}-{a}",cboot(x[x["shape"]==b],x[x["shape"]==a]))
    # restricted to sets with all four shapes
    y=x[x.set.isin(["orig","mirror","layouts"])]
    print("  4-shape sets rates",{sh:f"{y[y['shape']==sh].imp.sum()}/{(y['shape']==sh).sum()}" for sh in ["c90","c180","c270","spiral"]})
    for a,b in [("c90","c180"),("c180","c270"),("c270","spiral")]:
        print(f"   4set {b}-{a}",cboot(y[y["shape"]==b],y[y["shape"]==a]))
    # item-level spearman with exit curvature, permutation within set x layout x speed blocks
    CURV={"c90":30.0,"c180":60.0,"c270":90.0,"spiral":81.4}
    for lab,z in [("all sets",x),("4-shape sets",y)]:
        it=z.groupby(["scene","set","shape","speed"]).imp.mean().reset_index()
        it["layout"]=it.scene.str.split("_").str[-1]; it["block"]=it.set+it.layout+it.speed; it["k"]=it["shape"].map(CURV)
        rho=spearmanr(it.k,it.imp).statistic
        null=[]
        for _ in range(5000):
            kk=it.groupby("block").k.transform(lambda s: rng.permutation(s.values)); null.append(spearmanr(kk,it.imp).statistic)
        print(f"   spearman {lab}: rho={rho:.2f}, perm p={np.mean(np.array(null)>=rho):.4f}, items={len(it)}")
# image-direction asymmetry and against-bias comparison (clustered)
def bend(s,item):
    j=item[-1]
    if s=="orig": return {"1":"down","3":"down","2":"up"}[j]
    if s=="mirror": return {"1":"up","3":"up","2":"down"}[j]
    if s=="matched": return "down" if int(j)%2 else "up"
    if s=="layouts": return "down" if j in "352" else "up"
v["bend"]=[bend(s,i) for s,i in zip(v.set,v.item_id)]
for m,ag in [("ltx2b","up"),("ltx13b","down")]:
    x=v[(v.model==m)&(v["shape"]!="straight")]
    print("==",m,"down-up asymmetry (down minus up):",cboot(x[x.bend=="down"],x[x.bend=="up"]))
    st=v[(v.model==m)&(v["shape"]=="straight")].copy()
    # straight deviation in the against-bias image direction: impetus toward foil side=bend dir; centrifugal opposite
    st["imp"]=(((st.label_strict=="impetus")&(st.bend==ag))|((st.label_strict=="centrifugal")&(st.bend!=ag))).astype(int)
    cur=x[x.bend==ag]
    print(f"  against-bias: curved {ag} followed {cur.imp.sum()}/{len(cur)}; straight drifting {ag} {st.imp.sum()}/{len(st)};",cboot(cur,st))
# exit height (matched) 2B down vs up
mm=v[(v.set=="matched")]
for m in ["ltx2b","ltx13b"]:
    x=mm[mm.model==m]; print(" matched",m,"down-up",cboot(x[x.bend=="down"],x[x.bend=="up"]))
# paired prompt test
P=pd.read_csv(f"{B}/results-30nov/per_clip_models.csv"); Q=pd.read_csv(f"{B}/results-5dec/per_clip_ltx2b_neutral.csv")
def lab(df): return df.set_index(["item_id","sample"]).label_strict
pairs={"ltx13b":(lab(P[P.model=="ltx13b"]),lab(P[P.model=="ltx13b_neutral"])),"ltx2b":(lab(P[P.model=="ltx2b"]),lab(Q))}
for m,(a,b) in pairs.items():
    j=pd.concat([a.rename("A"),b.rename("B")],axis=1).dropna()
    both=j[~j.A.str.startswith("invalid")&~j.B.str.startswith("invalid")]
    cur=both[~both.index.get_level_values(0).str.contains("straight")]
    agree=(cur.A==cur.B).mean(); n10=((cur.A=="impetus")&(cur.B!="impetus")).sum(); n01=((cur.A!="impetus")&(cur.B=="impetus")).sum()
    p=binomtest(n10,n10+n01).pvalue if n10+n01 else 1.0
    print(f"prompt {m}: {len(j)} paired attempts, {len(both)} valid under both; curved pairs {len(cur)}: same label {agree:.0%}; event only with A {n10}, only with B {n01}; exact McNemar p={p:.3g}")
    stt=both[both.index.get_level_values(0).str.contains("straight")]
    dev=lambda x: x.isin(["impetus","centrifugal"]).sum()
    print("   straight pairs",len(stt),"A deviating",dev(stt.A),"B deviating",dev(stt.B))
    for nm,ser in [("A",a),("B",b)]:
        st_=ser[ser.index.get_level_values(0).str.contains("straight")]; vv=st_[~st_.str.startswith("invalid")]
        cu=ser[~ser.index.get_level_values(0).str.contains("straight")]; vc=cu[~cu.str.startswith("invalid")]
        print(f"   prompt {nm}: curved {(vc=='impetus').sum()}/{len(vc)}; straight deviating either way {dev(vv)}/{len(vv)} (toward {(vv=='impetus').sum()})")
