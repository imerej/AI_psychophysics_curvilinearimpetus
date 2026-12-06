import csv, json, math, os, numpy as np, collections
B="/home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun"
def metaf(s,item):
    c={"orig":f"{B}/stim3d/A1/{item}/meta3d.json","mirror":f"{B}/results-6dec/stimuli_meta/mirror/{item}.json",
       "layouts":f"{B}/results-6dec/stimuli_meta/layouts/{item}.json","matched":f"{B}/results-30nov/stimuli_meta/matched/{item}.json",
       "segment":f"{B}/results-5dec/stimuli_meta/{item}.json"}[s]
    return json.load(open(c))
def frame(m):
    xy=np.array(m["full_ball_xy_px"],float); k=m["critical_frame"]; ex=xy[k]
    tan=xy[min(k+3,len(xy)-1)]-ex; ang=math.atan2(tan[1],tan[0])
    d=np.array(m["anomalous_impetus_ball_xy_px"],float)[min(k+10,len(xy)-1)]-ex
    return ex,ang,float(np.sign(math.cos(ang)*d[1]-math.sin(ang)*d[0]) or 1.0)
def aligned(p,m):
    ex,ang,side=frame(m); c,s=math.cos(-ang),math.sin(-ang)
    q=(p-ex)@np.array([[c,s],[-s,c]]); q[:,1]*=side; return q
def turning(q,step=10):
    q=q[np.isfinite(q[:,0])]
    if len(q)<3: return np.nan
    pts=[q[0]]
    for x in q[1:]:
        if np.hypot(*(x-pts[-1]))>=step: pts.append(x)
    pts=np.array(pts)
    if len(pts)<3: return 0.0
    d=np.diff(pts,axis=0); a=np.arctan2(d[:,1],d[:,0]); dd=(np.diff(a)+np.pi)%(2*np.pi)-np.pi
    dd[np.abs(dd)>math.radians(60)]=0
    c=np.concatenate([[0],np.cumsum(dd)]); k=np.argmax(np.abs(c)); ext=min(np.ptp(pts[:,0]),np.ptp(pts[:,1]))
    return math.degrees(c[k]) if ext>=60 else math.degrees(c[k])*0.0
out=[]
for s in ["orig","mirror","matched","layouts","segment"]:
    M={}
    for r in csv.DictReader(open(f"{B}/results-6dec/per_clip_{s}.csv")):
        if not r["path"]: continue
        it=r["item_id"]
        if it not in M: M[it]=metaf(s,it)
        p=np.array([x if x is not None else [np.nan,np.nan] for x in json.loads(r["path"])],float)
        t=turning(aligned(p,M[it]))
        out.append(dict(set=s,model=r["model"],shape=r["shape"],item=it,sample=r["sample"],label=r["label_strict"],turn=t))
json.dump(out,open("turns.json","w"))
print(len(out))
