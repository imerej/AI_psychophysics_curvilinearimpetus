import csv, json, math, numpy as np, collections, sys
sys.argv=['x']; exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'loops.py')).read().split("out=[]")[0])
res=collections.Counter(); rows=[]
for s in ["orig","mirror","matched","layouts","segment"]:
    M={}
    for r in csv.DictReader(open(f"{B}/results-6dec/per_clip_{s}.csv")):
        if not r["path"]: continue
        it=r["item_id"]
        if it not in M: M[it]=metaf(s,it)
        raw=json.loads(r["path"])
        p=np.array([x if x is not None else [np.nan,np.nan] for x in raw],float)
        q=aligned(p,M[it]); t=turning(q)
        if not (t==t and t>=330): continue
        fin=np.isfinite(q[:,0]); idx=np.where(fin)[0]; qq=q[fin]
        # continuity: largest jump between consecutive detected points, and longest run of missing frames
        jumps=np.hypot(*np.diff(qq,axis=0).T); maxjump=jumps.max()
        gaps=np.diff(idx)-1; maxgap=gaps.max() if len(gaps) else 0
        # closure: after cumulative turning >=270, min distance to first tracked point
        pts=[qq[0]]; ii=[0]
        for j,x in enumerate(qq[1:],1):
            if np.hypot(*(x-pts[-1]))>=10: pts.append(x); ii.append(j)
        pts=np.array(pts); d=np.diff(pts,axis=0); a=np.arctan2(d[:,1],d[:,0]); dd=(np.diff(a)+np.pi)%(2*np.pi)-np.pi
        dd[np.abs(dd)>math.radians(60)]=0; c=np.abs(np.concatenate([[0,0],np.cumsum(dd)]))
        after=pts[c>=math.radians(270)]
        mind=np.min(np.hypot(*(after-pts[0]).T)) if len(after) else np.inf
        diam=max(np.ptp(pts[:,0]),np.ptp(pts[:,1]))
        rows.append(dict(set=s,model=r["model"],shape=r["shape"],item=it,turn=t,mind=mind,diam=diam,maxjump=maxjump,maxgap=int(maxgap),label=r["label_strict"]))
import pandas as pd
d=pd.DataFrame(rows); d["main"]=d.set!="segment"
print(d.groupby(["main","model"]).size())
for thr in [24,40,60]:
    d[f"c{thr}"]=d.mind<=thr
print(d.describe()[["mind","diam","maxjump","maxgap"]])
d["cont"]=(d.maxjump<=40)&(d.maxgap<=3)
print(d.groupby(["main","model"])[["c24","c40","c60","cont"]].sum())
d["ok"]=d.c40&d.cont
print(d.groupby(["main","model","shape"])["ok"].agg(["sum","count"]))
print(d[d.set=="segment"].assign(L=lambda x:x["item"].str.extract(r"L(\d+)")[0]).groupby(["model","L"])["ok"].agg(["sum","count"]))
d.to_csv("closure.csv",index=False)
