#!/usr/bin/env python3
"""Matched-height layout items (30 Nov 2026): separate the tube's bend direction from where the exit is in the image.

In the 30 v2 items the tube is centred vertically, so the exit height and the bend direction go together: seeds 1
and 3 exit high in the image and bend DOWN, seed 2 exits low and bends UP. Both bend towards the middle of the image,
so "keeps curving", "falls down the image" (for 1 and 3) and "drifts to the centre" cannot be told apart.
Here every exit is at the middle height of the scene (y = 160 of 320 scene px, like the straight tubes, +-5 px), and
each layout comes in both bend directions:
   shapes c270 and spiral (the only ones that fit in the frame both ways at that height)
   x bend down (odd seeds 11, 13, 15) / bend up (even seeds 12, 14, 16), pairs 11-12, 13-14, 15-16 share the height
   x speeds 120 and 200 px/s  = 24 items.
Everything else is as in make_v2.py (24 fps, ball radius 14, tube half width 19, 2 s after the exit).

  python make_matched.py --out stim2d_matched [--videos]
then render with ../../pilot/v2/render3d.py --context-only and make3d.py --assemble-only, as for make_next.py."""
import argparse, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
sys.path.insert(0, V2); sys.path.insert(0, os.path.join(V2, "..", "..", "..", "stimgen"))
import make_v2                    # noqa: E402  (patches stimgen: 24 fps, bigger ball, wider tube)
import stimgen as sg              # noqa: E402

SHAPES, SPEEDS = ["c270", "spiral"], [120, 200]
PAIRS = {1: 0.0, 2: -5.0, 3: 5.0}            # pair -> exit height offset (scene px)
MARGIN = 4.0                                 # tube walls stay this far inside the 320 px scene


def make(shape, v, pair, up):
    seed = 10 + 2 * pair - (0 if up else 1)  # odd seed -> turn +1 -> bends down the image; even -> up
    item = make_v2.make(shape, v, seed)
    dy = (sg.H / 2 + PAIRS[pair]) - item.exit[1]
    item.c = item.c + np.array([0.0, dy]); item.exit = item.c[-1]
    item.pos = item.pos + np.array([0.0, dy])
    for k in item.anomalies:
        item.anomalies[k] = item.anomalies[k] + np.array([0.0, dy])
    w1, w2 = item._walls()
    lo, hi = min(w1[:, 1].min(), w2[:, 1].min()), max(w1[:, 1].max(), w2[:, 1].max())
    assert lo >= MARGIN and hi <= sg.H - MARGIN, f"{item.id}: tube y {lo:.0f}..{hi:.0f} leaves the scene"
    item.params.update(layout="matched_height", bend="up" if up else "down", pair=pair, exit_y=round(float(item.exit[1]), 1))
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="stim2d_matched")
    ap.add_argument("--videos", action="store_true")
    a = ap.parse_args()
    for shape in SHAPES:
        for v in SPEEDS:
            for pair in PAIRS:
                for up in (False, True):
                    item = make(shape, v, pair, up)
                    m = sg.process(item, a.out, videos=a.videos)
                    print(item.id, item.params["bend"], "exit y", item.params["exit_y"], "context ends", m["context_end_frame"])


if __name__ == "__main__":
    main()
