#!/usr/bin/env python3
"""Mirrored layouts (5 Dec 2026): every one of the 30 v2 items reflected top-to-bottom on the table.

In the v2 items, layouts s1 and s3 bend DOWN the image and exit high; s2 bends UP and exits low. Here each item is
the same tube, path and foil with y -> H - y (scene coordinates, before the 3D render), so s1/s3 become tubes that
bend UP and exit low, and s2 one that bends DOWN and exits high. With the originals this gives every layout in both
handedness, and exit height mirrored with it.
Ids: A1_tube_<shape>_v<speed>_s2<seed>, i.e. s21, s22, s23 mirror s1, s2, s3.

  python make_mirror.py --out stim2d_mirror
then render with ../../pilot/v2/render3d.py --context-only --context-last 33 and make3d.py --assemble-only."""
import argparse, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
sys.path.insert(0, V2); sys.path.insert(0, os.path.join(V2, "..", "..", "..", "stimgen"))
import make_v2                    # noqa: E402  (patches stimgen: 24 fps, bigger ball, wider tube)
import stimgen as sg              # noqa: E402

SHAPES, SPEEDS, SEEDS = ["straight", "c90", "c180", "c270", "spiral"], [120, 200], [1, 2, 3]


def flip(a):
    a = np.array(a, float).copy(); a[..., 1] = sg.H - a[..., 1]; return a


def make(shape, v, seed):
    item = make_v2.make(shape, v, seed)
    item.c = flip(item.c); item.exit = item.c[-1]; item.pos = flip(item.pos)
    for k in item.anomalies:
        item.anomalies[k] = flip(item.anomalies[k])
    item.id = f"A1_tube_{shape}_v{v}_s2{seed}"
    item.params.update(layout="mirror", mirror_of=f"A1_tube_{shape}_v{v}_s{seed}", turn=-item.params["turn"],
                       bend="up" if seed in (1, 3) else "down")
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="stim2d_mirror")
    a = ap.parse_args()
    for shape in SHAPES:
        for v in SPEEDS:
            for seed in SEEDS:
                item = make(shape, v, seed)
                m = sg.process(item, a.out, videos=False)
                print(item.id, item.params["bend"], "exit", [round(float(x), 1) for x in item.exit],
                      "context ends", m["context_end_frame"])


if __name__ == "__main__":
    main()
