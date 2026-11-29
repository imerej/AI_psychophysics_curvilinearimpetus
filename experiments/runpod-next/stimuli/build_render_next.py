#!/usr/bin/env python3
"""Kaggle notebook that renders the batch's new stimuli with Blender on Kaggle's free GPUs (same renderer, camera,
materials and 16 samples as the 30 items of the 24 Nov run, so old and new items look the same).
Only what the models are shown is rendered (--context-only: context.mp4 + still.png); meta3d.json still holds every
version's ball path (true, curving, straight-down), which is all the scorer needs.

  python build_render_next.py --set sweep --out render_next_sweep.ipynb
  python build_render_next.py --set naive --out render_next_naive.ipynb
  push:  kaggle kernels push -p <folder with the notebook + kernel-metadata.json>   (see README.md)
  fetch: kaggle kernels output <user>/<slug> -p out --file-pattern 'stim_next_.*zip'"""
import argparse, base64, io, json, os, tarfile
HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
ap = argparse.ArgumentParser()
ap.add_argument("--set", choices=["sweep", "naive"], required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=16)
a = ap.parse_args()
FAM = {"sweep": "A1", "naive": "B1,A3"}[a.set]
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as tf:
    tf.add(os.path.join(HERE, "make_next.py"), arcname="src/make_next.py")
    for f in ("make_v2.py", "render3d.py", "make3d.py"):
        tf.add(os.path.join(V2, f), arcname="src/" + f)
    tf.add(os.path.join(HERE, "..", "..", "..", "stimgen", "stimgen.py"), arcname="src/stimgen.py")
blob = base64.b64encode(buf.getvalue()).decode()
cells = []
md = lambda s: cells.append(dict(cell_type="markdown", metadata={}, source=s))
code = lambda s: cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s))
md(f"# Render the batch's new stimuli ({a.set}: families {FAM}), Blender Cycles on the GPU, context clips only")
code('''%%bash
set -e
apt-get -qq update >/dev/null 2>&1 || true
apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 >/dev/null 2>&1 || true
cd /kaggle/working
for url in https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz \\
           https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz; do
  if wget -q -O blender.tar.xz "$url"; then echo "got $url"; break; fi
done
mkdir -p blender && tar -xf blender.tar.xz -C blender --strip-components=1 && rm blender.tar.xz
./blender/blender --version | head -1
pip install -q imageio imageio-ffmpeg''')
code(f'''import base64, io, tarfile, os, subprocess, sys, time, glob, json, threading
BLOB = "{blob}"
tarfile.open(fileobj=io.BytesIO(base64.b64decode(BLOB)), mode="r:gz").extractall("/kaggle/working")
del BLOB
os.chdir("/kaggle/working/src")
r = subprocess.run([sys.executable, "make_next.py", "--set", "{a.set}", "--out", "/kaggle/working/stim2d"], capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-3000:])''')
code(f'''import torch
NG = max(1, torch.cuda.device_count())
metas = sorted(glob.glob("/kaggle/working/stim2d/*/*/meta.json"))
# balance the GPUs by context length (frames to render)
jobs = sorted(((json.load(open(p))["context_end_frame"] + 1, os.path.basename(os.path.dirname(p))) for p in metas), reverse=True)
parts = [[] for _ in range(NG)]; load = [0] * NG
for n, iid in jobs:
    g = load.index(min(load)); parts[g].append(iid); load[g] += n
print(len(jobs), "items,", sum(load), "frames over", NG, "GPU(s):", load)
t0 = time.time(); procs = []
for g in range(NG):
    cmd = ["/kaggle/working/blender/blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python",
           os.path.abspath("render3d.py"), "--", "--in", "/kaggle/working/stim2d", "--out", "/kaggle/working/stim_next",
           "--families", "{FAM}", "--items", ",".join(parts[g]), "--samples", "{a.samples}", "--engine", "cycles",
           "--context-only"]
    procs.append(subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True))
def pump(p, g):
    tail = []
    for line in p.stdout:
        tail = (tail + [line.rstrip()])[-20:]
        if line.startswith("render3d"): print(f"[gpu{{g}}]", line.rstrip(), f"{{time.time()-t0:.0f}}s", flush=True)
    rc = p.wait(); print(f"[gpu{{g}}] blender exit {{rc}}; last lines:", *tail, sep="\\n", flush=True)
th = [threading.Thread(target=pump, args=(p, g)) for g, p in enumerate(procs)]
[x.start() for x in th]; [x.join() for x in th]
r = subprocess.run([sys.executable, "make3d.py", "--out", "/kaggle/working/stim_next", "--assemble-only"], capture_output=True, text=True)
print(r.stdout[-2000:], r.stderr[-2000:])
print(f"{{time.time()-t0:.0f}} s")''')
code(f'''import imageio.v2 as imageio, numpy as np
from PIL import Image
dirs = sorted(glob.glob("/kaggle/working/stim_next/*/*"))
bad = [d for d in dirs if not os.path.exists(d + "/context.mp4")]
print(len(dirs), "items;", len(bad), "without context.mp4", bad[:5])
for d in dirs[::max(1, len(dirs) // 6)]:
    m = json.load(open(d + "/meta3d.json"))
    print(os.path.basename(d), "context frames", len(imageio.mimread(d + "/context.mp4", memtest=False)), "versions", m["versions"])
sheet = [np.asarray(Image.open(d + "/still.png").convert("RGB").resize((256, 171))) for d in dirs[:48]]
rows = [np.concatenate(sheet[i:i + 8] + [np.zeros_like(sheet[0])] * (8 - len(sheet[i:i + 8])), 1) for i in range(0, len(sheet), 8)]
Image.fromarray(np.concatenate(rows, 0)).save("/kaggle/working/stills_{a.set}.png")
!cd /kaggle/working && rm -rf src stim2d blender && zip -qr stim_next_{a.set}.zip stim_next && ls -la stim_next_{a.set}.zip''')
nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3")), nbformat=4, nbformat_minor=5)
json.dump(nb, open(a.out, "w"), indent=1)
print("written", a.out, len(blob) // 1024, "KB")
