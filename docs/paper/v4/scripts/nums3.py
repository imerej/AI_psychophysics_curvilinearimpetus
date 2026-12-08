import pandas as pd, numpy as np, json, collections
H="/home/user/ai_psychophysics_curvilinearimpetus"
big=pd.read_csv(f"{H}/experiments/runpod-bigrun/results-24nov/per_clip.csv")
l2=pd.read_csv(f"{H}/experiments/pilot/v2/results_all/per_clip_strict.csv"); l2=l2[(l2.model=="ltx")&(l2["mode"]=="clip")].copy(); l2["model"]="ltx2b"
g=pd.concat([l2,big[big.model=="ltx13b"]]); g["valid"]=~g.label_strict.str.startswith("invalid")
g["st"]=g["shape"]=="straight"; g["ev"]=(g.label_strict=="impetus")|(g.st&(g.label_strict=="centrifugal"))
g["lay"]=g.item_id.str[-1]; g["down"]=g.lay.isin(["1","3"])
for m in ["ltx2b","ltx13b"]:
    x=g[(g.model==m)&g.valid]
    it=x.groupby(["item_id","st"]).ev.agg(["sum","count"]).reset_index()
    ties=it[it["sum"]*2==it["count"]]; print(m,"ties",ties.values.tolist())
    print(" items present", it.groupby("st").size().to_dict())
    c=x[~x.st]; dev=c[c.label_strict.isin(["impetus","centrifugal"])]
    downimg=((dev.label_strict=="impetus")&dev.down)|((dev.label_strict=="centrifugal")&~dev.down)
    print(" curved deviations down image",downimg.sum(),"up",(~downimg).sum())
    s=x[x.st&x.ev]; upimg=((s.label_strict=="impetus")&~s.down)|((s.label_strict=="centrifugal")&s.down)
    print(" straight deviating",len(s),"up image",upimg.sum(), "toward",(s.label_strict=="impetus").sum())
    inv=g[(g.model==m)&~g.valid]
    print(" invalid by tube", inv.groupby("st").size().to_dict())
co=pd.read_csv(f"{H}/docs/paper/reanalysis/cosmos2b_per_clip.csv")
co["st"]=co["shape"]=="straight"
print(co.label_strict.value_counts().to_dict())
for st,x in co.groupby("st"):
    print("cosmos straight" if st else "cosmos curved",len(x),{f:int(x[f].sum()) for f in ["f_scene","f_stop","f_reverse","f_degraded","f_lost"]},">1",int((x[["f_scene","f_stop","f_reverse","f_degraded","f_lost"]].sum(1)>1).sum()), x.label_dir.value_counts().to_dict())
# 13B follow-up straight toward/away orig+mirror+layouts
fr=[]
for s in ["orig","mirror","layouts","matched"]:
    d=pd.read_csv(f"{H}/experiments/runpod-bigrun/results-6dec/per_clip_{s}.csv"); d["set"]=s; fr.append(d)
d=pd.concat(fr); d=d[~d.label_strict.str.startswith("invalid")]
for m in ["ltx13b","ltx2b"]:
    x=d[(d.model==m)&(d["shape"]=="straight")&d.set.isin(["orig","mirror","layouts"])]
    print(m,"straight 3 fam: toward",(x.label_strict=="impetus").sum(),"away",(x.label_strict=="centrifugal").sum(),"of",len(x))
    c=d[(d.model==m)&(d["shape"]!="straight")&d.set.isin(["orig","mirror","layouts"])]
    print("  curved 3 fam", (c.label_strict=="impetus").sum(), len(c))
T=json.load(open(f"{H}/docs/paper/reanalysis/review/turns.json"))
L=[t for t in T if t['model']=='ltx13b' and t['set'] in('orig','mirror','matched','layouts') and t['shape']=='spiral' and t['turn']==t['turn'] and t['turn']>=330]
print("13B spiral loops",len(L),collections.Counter(t['label'] for t in L))
