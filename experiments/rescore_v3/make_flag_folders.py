"""Copy every flagged LTX clip into flagged_clips/<flag>/ (a clip with several flags goes in each folder).
File name: <model>__<job>__<item>__<sample>.mp4. index.csv lists every copied clip with all its flags."""
import os, glob, shutil, pandas as pd
exec(open("score_v3.py").read().split("COND = 33")[0])
OUT = os.path.join(HERE, "flagged_clips")
FL = ["lost", "degraded", "scene", "stop", "reverse"]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "scored", "*.csv"))):
    job = os.path.basename(f)[:-4]; folder = JOBS[job][0]
    d = pd.read_csv(f)
    for _, r in d.iterrows():
        fl = [x for x in FL if bool(r[f"f_{x}"])]
        if not fl: continue
        src = os.path.join(folder, f"{r.item_id}__clip__{r['sample']}.mp4")
        assert os.path.exists(src), src
        name = f"{r.model}__{job}__{r.item_id}__{r['sample']}.mp4"
        for x in fl:
            os.makedirs(os.path.join(OUT, x), exist_ok=True); shutil.copy2(src, os.path.join(OUT, x, name))
        rows.append(dict(file=name, model=r.model, job=job, prompt=r.prompt, item_id=r.item_id, shape=r["shape"], sample=r["sample"],
                         flags="+".join(fl), direction=r.label_dir, source=os.path.relpath(src, HERE) if not job.endswith("oct") else "Kaggle kernel slide21-gen-v2-all, out/ltx"))
ix = pd.DataFrame(rows); ix.to_csv(os.path.join(OUT, "index.csv"), index=False)
print(len(ix)); print(ix.groupby("model").flags.apply(lambda s: {x: int(s.str.contains(x).sum()) for x in FL}))
