import pandas as pd, numpy as np, json, re
from scipy.stats import fisher_exact, spearmanr
B="/home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun"
def bend(s,item):
    j=item[-1]
    if s=="orig": return {"1":"down","3":"down","2":"up"}[j]
    if s=="mirror": return {"1":"up","3":"up","2":"down"}[j]
    if s=="matched": return "down" if int(j)%2 else "up"
    if s=="layouts": return "down" if j in "352" else "up"
    return None
fr=[]
for s in ["orig","mirror","matched","layouts","segment"]:
    d=pd.read_csv(f"{B}/results-6dec/per_clip_{s}.csv"); d["set"]=s; fr.append(d)
d=pd.concat(fr,ignore_index=True)
d["valid"]=~d.label_strict.str.startswith("invalid")
d["st"]=d["shape"]=="straight"
d["imp"]=((d.label_strict=="impetus")|(d.st&(d.label_strict=="centrifugal")))
d["speed"]=d.item_id.str.extract(r"_v(\d+)_")[0]
d["bend"]=[bend(s,i) for s,i in zip(d.set,d.item_id)]
print(d.model.unique(), d.groupby(["set","model"]).size())
for m in ["ltx13b","ltx2b"]:
  print("=== ",m)
  for s in ["orig","mirror","layouts","matched"]:
    x=d[(d.model==m)&(d.set==s)]
    c=x[~x.st]; t=x[x.st]; cv=c[c.valid]; tv=t[t.valid]
    dn=cv[cv.bend=="down"]; up=cv[cv.bend=="up"]
    print(f"{s}: curved {cv.imp.sum()}/{len(cv)} ({len(c)-len(cv)}) straight {tv.imp.sum()}/{len(tv)} ({len(t)-len(tv)}) down {dn.imp.sum()}/{len(dn)} up {up.imp.sum()}/{len(up)}")
    # straight deviations up/down image
    up_dev=((tv.label_strict=="impetus")&(tv.bend=="up"))|((tv.label_strict=="centrifugal")&(tv.bend=="down"))
    print("   straight deviating up image",up_dev.sum(),"of",tv.imp.sum())
  x=d[(d.model==m)&d.set.isin(["orig","mirror","layouts","matched"])&d.valid]
  t=x[x.st]
  for sp in ["120","200"]:
    tt=t[t.speed==sp]; print(" straight speed",sp,tt.imp.sum(),"/",len(tt))
  up_dev=((t.label_strict=="impetus")&(t.bend=="up"))|((t.label_strict=="centrifugal")&(t.bend=="down"))
  print(" straight all: dev",t.imp.sum(),"/",len(t)," up",up_dev.sum()," down",t.imp.sum()-up_dev.sum())
  # 120 px/s median early-late? skip
  # orig 15 samples straight
  o=d[(d.model==m)&(d.set=="orig")&d.valid]
  ot=o[o.st]; print(" orig straight",ot.imp.sum(),"/",len(ot))
  def items(z):
    g=z.groupby("item_id").imp.agg(["sum","count"]); return int((g["sum"]>g["count"]/2).sum()),len(g)
  ci=items(o[~o.st]); si=items(ot); p=fisher_exact([[ci[0],ci[1]-ci[0]],[si[0],si[1]-si[0]]],alternative="greater")[1]
  print(" orig items",ci,si,"p=%.3g"%p)
  # matched
  mm=d[(d.model==m)&(d.set=="matched")&d.valid]
  for b in ["down","up"]:
    z=mm[mm.bend==b]; print(" matched",b,z.imp.sum(),"/",len(z))
  # segment
  sg=d[(d.model==m)&(d.set=="segment")].copy()
  sg["L"]=sg.item_id.str.extract(r"L(\d+)")[0].astype(float)
  for L,g in sg.groupby("L"):
    gv=g[g.valid]; fl={f:int(g[f].sum()) for f in ["f_stop","f_reverse","f_scene","f_degraded","f_lost"]}
    print(f" seg L={L:.0f}: {gv.imp.sum()}/{len(gv)} ({len(g)-len(gv)}) flags {fl}")
  for (L,sp),g in sg[sg.L==168].groupby(["L","speed"]):
    gv=g[g.valid]; print(f"  L168 speed {sp}: {gv.imp.sum()}/{len(gv)} tangent {(gv.label_strict=='no_bias').sum()}")
  gi=sg[sg.valid].groupby(["item_id","L","speed"]).imp.mean().reset_index()
  print(" seg spearman", spearmanr(gi.L,gi.imp).statistic, "excluded", (~sg.valid).sum(),"of",len(sg))
# matched 13B neutral
for m in ["ltx13b_neutral"]:
  mm=d[(d.model==m)&(d.set=="matched")&d.valid]
  for b in ["down","up"]:
    z=mm[mm.bend==b]; print(m,"matched",b,z.imp.sum(),"/",len(z))
