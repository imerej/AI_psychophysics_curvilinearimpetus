#!/usr/bin/env python3
"""Straight end section items (5 Dec 2026): does the curving follow the ball's recent motion or the tube's shape?

Each tube is the 270-degree arc of the v2 items followed by a straight section of length L before the mouth:
   L = 0, 28, 56, 112, 168 scene px (0, 1, 2, 4 and 6 ball widths; the ball is 28 px across)
   x bend down (odd seeds 1, 3) / bend up (even seeds 2, 4), with the mouth always at the same point,
     mid height of the scene, so bend direction and exit position are not confounded (as in make_matched.py)
   x speeds 120 and 200 px/s.
The arc is identical in every item (same radius, R = 300 / (3 pi / 2) = 63.7 px), so only the straight run before the
mouth changes. At L = 168 the last 1.4 s (120 px/s) or 0.84 s (200 px/s) before the input ends are straight motion.
Predictions: if the model extrapolates the ball's recent curvature, curving should fall to the straight-tube level as
L grows; if it follows the tube's overall shape, it should stay high.
The curving foil ("anomalous_impetus") keeps the arc's curvature (1/R) after the mouth, whatever L is, so it shows
"follows the tube's shape"; the true path is the tangent, as always.
Item ids: A1_tube_c270L<L>_v<speed>_s<seed>, e.g. A1_tube_c270L112_v120_s2.

  python make_segment.py --out stim2d_segment [--videos]
then render with ../../pilot/v2/render3d.py --context-only and make3d.py --assemble-only, as for make_matched.py."""
import argparse, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
sys.path.insert(0, V2); sys.path.insert(0, os.path.join(V2, "..", "..", "..", "stimgen"))
import make_v2                    # noqa: E402  (patches stimgen: 24 fps, bigger ball, wider tube)
import stimgen as sg              # noqa: E402

LENGTHS = [0, 28, 56, 112, 168]
SPEEDS = [120, 200]
SEEDS = [1, 2, 3, 4]              # odd: bends down the image, even: up (stimgen: turn = +1 for odd seeds)
EXIT = (330.0, sg.H / 2)          # every mouth at the same scene point; 150 px of table after it
MARGIN = 4.0
SWEEP = math.radians(270)
R_ARC = sg.Tube.TUBE_LEN / SWEEP

_orig_centerline = sg.Tube._centerline
_orig_init = sg.Tube.__init__


def _centerline(self, shape):
    if "L" not in shape:
        return _orig_centerline(self, shape)
    seg = float(shape.split("L")[1])
    a = np.linspace(0, SWEEP, 400)
    arc = np.stack([R_ARC * np.sin(a), R_ARC * (1 - np.cos(a))], axis=1)
    if seg <= 0:
        return arc
    tan = np.array([math.cos(SWEEP), math.sin(SWEEP)])
    n = max(2, int(seg / 2))
    s = np.linspace(0, seg, n + 1)[1:]
    return np.concatenate([arc, arc[-1] + s[:, None] * tan[None, :]])


def _init(self, shape, speed, seed):
    _orig_init(self, shape, speed, seed)
    if "L" in shape:
        # the exit is straight, so stimgen measured kappa = 0 there; the foil keeps the ARC's curvature instead,
        # turning the way the arc turned (the side of the arc's centre seen from the mouth)
        turn = self.params["turn"]
        self.post_state.update(kappa0=1.0 / R_ARC, sign=float(turn))
        td, xy = self.post("impetus")
        self.anomalies["anomalous_impetus"] = self.splice(td, xy)
        self.params.update(segment_px=float(shape.split("L")[1]), arc_curvature=round(turn / R_ARC, 5))


sg.Tube._centerline = _centerline
sg.Tube.__init__ = _init


def make(L, v, seed):
    item = make_v2.make(f"c270L{L}", v, seed)
    d = np.array(EXIT) - item.exit
    item.c = item.c + d; item.exit = item.c[-1]
    item.pos = item.pos + d
    for k in item.anomalies:
        item.anomalies[k] = item.anomalies[k] + d
    w1, w2 = item._walls()
    lo = min(w1[:, 1].min(), w2[:, 1].min()); hi = max(w1[:, 1].max(), w2[:, 1].max())
    left = min(w1[:, 0].min(), w2[:, 0].min())
    assert lo >= MARGIN and hi <= sg.H - MARGIN and left >= MARGIN, f"{item.id}: tube leaves the scene"
    # check the side the foil goes to: the arc's turn sign in image coordinates (+y = down)
    imp = item.anomalies["anomalous_impetus"]; k = item.k
    dy = imp[min(k + 12, len(imp) - 1), 1] - item.pos[min(k + 12, len(item.pos) - 1), 1]
    item.params.update(layout="segment", bend="down" if dy > 0 else "up", exit_xy=[round(float(x), 1) for x in item.exit])
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="stim2d_segment")
    ap.add_argument("--videos", action="store_true")
    a = ap.parse_args()
    for L in LENGTHS:
        for v in SPEEDS:
            for seed in SEEDS:
                item = make(L, v, seed)
                m = sg.process(item, a.out, videos=a.videos)
                print(item.id, item.params["bend"], "exit", item.params["exit_xy"], "k", m["critical_frame"],
                      "context ends", m["context_end_frame"])


if __name__ == "__main__":
    main()
