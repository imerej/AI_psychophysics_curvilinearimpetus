#!/usr/bin/env python3
"""Render the 4-choice trials for the VLM test (McCloskey-style forced choice).

For each of the 30 A1 items, 10 versions of options.png, each with the four candidate
paths (correct straight, two curvilinear-impetus, one outward) under a new random letter
assignment. Writes trials/<item>_r<k>.png and trials.csv.
"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "stimgen"))
import stimgen as sg

N_REP = 10
CAT = {"correct": "straight", "impetus_decaying": "curvilinear",
       "impetus_full_curve": "curvilinear", "curve_opposite": "other"}
out = os.path.join(HERE, "trials"); os.makedirs(out, exist_ok=True)
rows = []
shapes = ["straight", "c90", "c180", "c270", "spiral"]
for si, shape in enumerate(shapes):
    for v in (120, 200):
        for seed in (1, 2, 3):
            it = sg.Tube(shape, v, seed)
            for r in range(N_REP):
                rng = np.random.default_rng(10_000 * si + 100 * v + 10 * seed + r)
                img, mapping, answer, _ = sg.render_options(it, rng)
                fn = f"{it.id}_r{r}.png"
                sg.write_png(os.path.join(out, fn), img)
                rows.append(dict(trial=f"{it.id}_r{r}", item=it.id, shape=shape, speed=v, seed=seed,
                                 rep=r, image=fn, **{f"opt_{L}": CAT[mapping[L]] for L in "ABCD"},
                                 **{f"name_{L}": mapping[L] for L in "ABCD"}))
with open(os.path.join(HERE, "trials.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "trials")
