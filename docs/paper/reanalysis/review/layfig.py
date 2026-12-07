import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
B="/home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun/stim3d/A1"
plt.rcParams["font.family"]="serif"
fig,axs=plt.subplots(1,3,figsize=(6.8,1.75))
lab={1:"Layout 1: bends down, exit high",2:"Layout 2: bends up, exit low",3:"Layout 3: bends down, exit high"}
for ax,j in zip(axs,[1,2,3]):
    d=f"{B}/A1_tube_c270_v120_s{j}"; m=json.load(open(d+"/meta3d.json")); im=Image.open(d+"/still.png")
    xy=np.array(m["full_ball_xy_px"]); ce=m["context_end_frame"]; cf=m["critical_frame"]
    ax.imshow(im); ax.plot(xy[:ce+1:3,0],xy[:ce+1:3,1],".",color="white",ms=2.5)
    tan=xy[min(cf+3,len(xy)-1)]-xy[cf]; tan=tan/np.linalg.norm(tan)
    e=xy[cf]; ax.plot([e[0],e[0]+tan[0]*220],[e[1],e[1]+tan[1]*220],"-",color="#2ca25f",lw=1.4)
    ax.set_title(lab[j],fontsize=7.5); ax.axis("off")
fig.tight_layout(pad=0.6); fig.savefig("layouts_fig.png",dpi=200)
print(Image.open("layouts_fig.png").size)
