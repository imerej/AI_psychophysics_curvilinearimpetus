import pandas as pd
from scipy.stats import fisher_exact, chi2_contingency
fr=[]
for s in ["orig","mirror","matched","layouts"]:
    d=pd.read_csv(f"per_clip_{s}.csv"); d["set"]=s; fr.append(d)
d=pd.concat(fr,ignore_index=True); d=d[d.model.isin(["ltx13b","ltx2b"])]
d["valid"]=~d.label_strict.str.startswith("invalid"); d["imp"]=d.label_strict=="impetus"
d["speed"]=d.item_id.str.extract(r"_v(\d+)_")[0]
v=d[d.valid]; c=v[v["shape"]!="straight"]
def rate(x): return f"{x.imp.sum()}/{len(x)} ({x.imp.mean():.0%})"
def fp(a,b,alt="two-sided"): return fisher_exact([[a.imp.sum(),len(a)-a.imp.sum()],[b.imp.sum(),len(b)-b.imp.sum()]],alternative=alt)[1]
for m in ["ltx13b","ltx2b"]:
    x=c[c.model==m]; print("==",m, "curved pooled", rate(x), "straight pooled", rate(v[(v.model==m)&(v["shape"]=="straight")]))
    print(" speed", {k:rate(x[x.speed==k]) for k in ["120","200"]}, "p=%.2g"%fp(x[x.speed=="120"],x[x.speed=="200"]))
    for sh in ["c90","c180","c270","spiral"]:
        y=x[x["shape"]==sh]; print("   ",sh,{k:rate(y[y.speed==k]) for k in ["120","200"]})
    for k in ["orig","mirror","layouts","matched"]:
        y=x[x.set==k]; print("   speed in",k,{s:rate(y[y.speed==s]) for s in ["120","200"]})
    t=pd.crosstab(x.set,x.imp); print(" family", {k:rate(x[x.set==k]) for k in ["orig","mirror","layouts","matched"]}, "chi2 p=%.2g"%chi2_contingency(t.values)[1])
    for k in ["mirror","layouts","matched"]:
        print("   orig vs",k,"p=%.2g"%fp(x[x.set=="orig"],x[x.set==k]))
    for k in ["orig","mirror","layouts"]:
        a=x[x.set==k]; b=v[(v.model==m)&(v["shape"]=="straight")&(v.set==k)]
        print("   contrast",k,rate(a),rate(b),"p=%.1g"%fp(a,b,"greater"))
    print(x.groupby(["set","shape"]).imp.mean().unstack().round(2).to_string())
    sh={k:x[x["shape"]==k] for k in ["c90","c180","c270","spiral"]}
    print(" shapes", {k:rate(sh[k]) for k in sh})
    print("  90v180 %.2g 180v270 %.2g 270vspiral %.2g 180vspiral %.2g 90v270 %.2g 90vspiral %.2g"%(fp(sh["c90"],sh["c180"]),fp(sh["c180"],sh["c270"]),fp(sh["c270"],sh["spiral"]),fp(sh["c180"],sh["spiral"]),fp(sh["c90"],sh["c270"]),fp(sh["c90"],sh["spiral"])))
