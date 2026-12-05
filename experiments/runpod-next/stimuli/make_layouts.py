#!/usr/bin/env python3
"""New layouts (5 Dec 2026): the five v2 tube shapes with the ball leaving in new directions.

In the 30 v2 items every exit heads to the right (+x); layouts differ only in the bend direction and a few px of
height. Here each v2 tube (built with seed 1, turn +1, or seed 2, turn -1) is rotated rigidly about its mouth so
the ball leaves heading LEFT (180 deg), diagonally DOWN-right (+15 deg, image y down) or diagonally UP-right
(-15 deg), and placed where the tube fits in the scene with the most room ahead of the mouth.
   5 shapes x 3 headings x 2 bend directions x 2 speeds = 60 items
Ids: A1_tube_<shape>_v<speed>_s3<n>, n = 1..6: 31/32 heading left, 33/34 down-right, 35/36 up-right;
odd n = the tube turns +1 in its own frame (bends clockwise on screen), even n = -1.
Path, foil and timing are those of the v2 item, rotated and shifted (a rigid move of the whole scene).

  python make_layouts.py --out stim2d_layouts
then render with ../../pilot/v2/render3d.py --context-only --context-last 33 and make3d.py --assemble-only."""
import argparse, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
sys.path.insert(0, V2); sys.path.insert(0, os.path.join(V2, "..", "..", "..", "stimgen"))
import make_v2                    # noqa: E402  (patches stimgen: 24 fps, bigger ball, wider tube)
import stimgen as sg              # noqa: E402

SHAPES, SPEEDS = ["straight", "c90", "c180", "c270", "spiral"], [120, 200]
HEADINGS = {1: 180.0, 3: 15.0, 5: -15.0}      # first n of each pair -> exit heading (deg, image coords, y down);
# 15 deg, not more: at 20-30 deg the 90-degree arc leaves under 170 px of table ahead of the mouth in one bend direction
MARGIN = 6.0


def move(a, R, t):
    a = np.array(a, float); ok = np.isfinite(a[:, 0]); out = a.copy()
    out[ok] = a[ok] @ R.T + t; return out


def ahead(ex, h):
    """Straight-line room (px) from the mouth along heading h before leaving the scene."""
    d = np.array([math.cos(h), math.sin(h)]); best = 1e9
    for i, lim in ((0, sg.W), (1, sg.H)):
        if abs(d[i]) > 1e-9:
            t = ((lim - MARGIN) - ex[i]) / d[i] if d[i] > 0 else (MARGIN - ex[i]) / d[i]
            best = min(best, t)
    return best


def make(shape, v, n):
    base = 1 if n % 2 else 2
    first = n if n % 2 else n - 1
    h = math.radians(HEADINGS[first])
    item = make_v2.make(shape, v, base)
    R = np.array([[math.cos(h), -math.sin(h)], [math.sin(h), math.cos(h)]])
    c0 = (item.c - item.exit) @ R.T
    w1, w2 = item._walls(); w = np.concatenate([w1, w2]) - item.exit; w = w @ R.T
    best = None
    for x in np.arange(MARGIN, sg.W - MARGIN, 4.0):
        for y in np.arange(MARGIN, sg.H - MARGIN, 4.0):
            ww = w + [x, y]
            if ww[:, 0].min() < MARGIN or ww[:, 0].max() > sg.W - MARGIN or ww[:, 1].min() < MARGIN or ww[:, 1].max() > sg.H - MARGIN:
                continue
            room = ahead(np.array([x, y]), h)
            key = (min(room, 260.0), -abs(y - sg.H / 2) - abs(x - sg.W / 2) / 4)
            if best is None or key > best[0]:
                best = (key, np.array([x, y]))
    assert best is not None, f"{shape} v{v} n{n}: no placement fits"
    t = best[1] - item.exit @ R.T
    item.c = move(item.c, R, t); item.exit = item.c[-1]; item.pos = move(item.pos, R, t)
    for k in item.anomalies:
        item.anomalies[k] = move(item.anomalies[k], R, t)
    item.id = f"A1_tube_{shape}_v{v}_s3{n}"
    item.params.update(layout="rotated", heading_deg=HEADINGS[first], base_seed=base,
                       room_ahead_px=round(float(ahead(item.exit, h)), 1), exit_xy=[round(float(z), 1) for z in item.exit])
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="stim2d_layouts")
    a = ap.parse_args()
    for shape in SHAPES:
        for v in SPEEDS:
            for n in range(1, 7):
                item = make(shape, v, n)
                m = sg.process(item, a.out, videos=False)
                print(item.id, "heading", item.params["heading_deg"], "exit", item.params["exit_xy"],
                      "room", item.params["room_ahead_px"], "ctx end", m["context_end_frame"])


if __name__ == "__main__":
    main()
