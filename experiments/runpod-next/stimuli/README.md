# New stimuli for the $130 batch (steps 3 and 4)

These are 120 new items in the same look as the 30 tube items of the 24 Nov run: Blender, 768×512, 24 fps, the striped ball,
the same camera and 16 samples. See `../../runpod-bigrun/BATCH130.md` for how they are used.

| Set | Family | Items | Factors |
|---|---|---|---|
| sweep | A1 tube | 72 | tube sweep 0/45/…/315° (exit curvature = sweep / 300 px) × speed 80/120/160/200 px/s × 3 seeds, minus the 24 that already exist |
| naive | B1 trolley drop | 24 | trolley speed 0/80/160/240 px/s × 6 seeds |
| naive | A3 pendulum cut | 24 | cut at turning point / descending / bottom / ascending × 6 seeds (string length 135-160 px) |

Only what the models are shown is rendered (`render3d.py --context-only`): `context.mp4` and `still.png`.
`meta3d.json` stores the ball's pixel path for every version: `full` (true physics), `anomalous_impetus` (keeps
curving, or keeps going round the arc), and `anomalous_straight_down`. The scorer compares the generated ball with these paths.

## Make them
```
python make_next.py --set all --out stim2d_next --videos        # 2D items + 2D clips to check by eye (no GPU)
python build_render_next.py --set sweep --out k_sweep/slide21-render-next-sweep.ipynb
python build_render_next.py --set naive --out k_naive/slide21-render-next-naive.ipynb
kaggle kernels push -p k_sweep ; kaggle kernels push -p k_naive          # free T4 GPUs, private kernels
kaggle kernels output jrmiii/slide21-render-next-sweep -p out --file-pattern 'stim_next_.*zip'
kaggle kernels output jrmiii/slide21-render-next-naive -p out --file-pattern 'stim_next_.*zip'
unzip -o out/stim_next_sweep.zip -d ../../runpod-bigrun/ && unzip -o out/stim_next_naive.zip -d ../../runpod-bigrun/
```
This gives `runpod-bigrun/stim_next/{A1,B1,A3}/<item>/`, which is the folder `orchestrate.py` bundles for pods p5 and p6.
Without a GPU, the same render runs on a CPU with the `bpy` wheel (Python 3.11, `pip install bpy==4.2.0`):
`python ../../pilot/v2/render3d.py --in stim2d_next --out stim_next --families A1,B1,A3 --context-only`, then
`python ../../pilot/v2/make3d.py --out stim_next --assemble-only`. That takes about 4.3 s per frame on 4 cores, so about 9 h for all ~7,300 frames.
