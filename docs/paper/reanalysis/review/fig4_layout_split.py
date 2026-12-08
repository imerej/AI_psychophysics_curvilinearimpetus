"""Figure 4 (layout split): curved tubes = share deviating toward the bend; straight tube (dashed) = deviating either way."""
import csv, math, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import os
HERE=os.path.dirname(os.path.abspath(__file__)); O=os.path.join(HERE,"..","..","figures","fig4_layout_split")
RES=os.path.join(HERE,"..","..","..","..","experiments","runpod-bigrun","results-6dec")
ok=lambda x: not x["label_strict"].startswith("invalid")
R={s:list(csv.DictReader(open(os.path.join(RES,f"per_clip_{s}.csv")))) for s in ["orig","mirror","matched","layouts","segment"]}
def rate(rs):
    v=[x for x in rs if ok(x)]; k=sum(x["label_strict"]=="impetus" or (x["shape"]=="straight" and x["label_strict"]=="centrifugal") for x in v); n=len(v)
    if n==0: return np.nan,0,0,0,0
    p=k/n; z=1.96; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return p,c-h,c+h,k,n
def bend(s,x):
    j=x["item_id"][-1]
    if s=="orig": return {"1":"down","3":"down","2":"up"}[j]
    if s=="mirror": return {"1":"up","3":"up","2":"down"}[j]
    if s=="matched": return "down" if int(j)%2 else "up"
    if s=="layouts": return "down" if j in "352" else "up"
C={"down":"#c2185b","up":"#1e88e5","straight":"#757575","13B":"#6a1b9a","2B":"#ef6c00"}
def bar(ax,x,r,col,lab=None):
    p,lo,hi,k,n=r
    if n==0: return
    ax.bar(x,p,0.36,color=col,label=lab); ax.errorbar(x,p,[[p-lo],[hi-p]],color="k",lw=1,capsize=2)
    ax.text(x,min(hi+.03,1.02),f"{k}/{n}",ha="center",fontsize=7)
# ---- 1 mirror / rotated
fig,axs=plt.subplots(1,2,figsize=(11,4),sharey=True)
fams=[("orig","original"),("mirror","mirrored"),("matched","matched height"),("layouts","rotated")]
for ax,(m,nm) in zip(axs,[("ltx13b","LTX-Video 13B"),("ltx2b","LTX-Video 2B")]):
    for i,(s,fn) in enumerate(fams):
        rs=[x for x in R[s] if x["model"]==m and x["shape"]!="straight"]
        if not rs: ax.text(i,.5,"not run\n(lost)",ha="center",fontsize=8,color="#888"); continue
        bar(ax,i-.2,rate([x for x in rs if bend(s,x)=="down"]),C["down"],"tube bends DOWN the image" if i==0 else None)
        bar(ax,i+.2,rate([x for x in rs if bend(s,x)=="up"]),C["up"],"tube bends UP the image" if i==0 else None)
        st=[x for x in R[s] if x["model"]==m and x["shape"]=="straight"]
        if st:
            p=rate(st)[0]; ax.hlines(p,i-.42,i+.42,color=C["straight"],ls="--",lw=1.5,label="straight tube (control), deviating either way" if i==0 else None)
    ax.set_xticks(range(4)); ax.set_xticklabels([f for _,f in fams]); ax.set_title(nm); ax.set_ylim(0,1.1)
    ax.set_ylabel("share of valid clips deviating\n(curved: toward the bend; straight: either way)")
h,l=axs[0].get_legend_handles_labels(); fig.legend(h,l,fontsize=8,loc="lower center",ncol=3,frameon=False)
fig.suptitle("Mirrored and rotated scenes: both models follow the bend, with an image-direction bias (2B down, 13B up). 95% Wilson intervals; labels = deviating / valid.",fontsize=9)
fig.tight_layout(rect=[0,0.06,1,1]); fig.savefig(O+".pdf"); fig.savefig(O+".png",dpi=200)
