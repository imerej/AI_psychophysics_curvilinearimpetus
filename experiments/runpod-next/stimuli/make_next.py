#!/usr/bin/env python3
"""2D source items (meta.json) for the Nov 2026 $130 batch, in the v2 conventions of ../../pilot/v2/make_v2.py
(24 fps, ball radius 14 scene px, tube half width 19, 2 s after the critical moment; render3d.py turns them into
768x512 Blender clips with the same look as the 30 items of the 24 Nov run).

  sweep : the curvature x speed grid for the psychometric curve (family A1)
          tube sweep 0 (straight), 45, 90, ..., 315 deg over the same 300 px length, so exit curvature
          = sweep / 300 px (0 to 1/55 px^-1), x speeds 80, 120, 160, 200 px/s, x seeds 1-3 = 96 items.
          The 24 with sweep 0/90/180/270 and speed 120/200 already exist (stim3d/, 24 Nov run): only the
          72 others are made here. (240 px/s is left out: its context would be shorter than LTX's 33 frames.)
  naive : two other classic naive-physics errors
          B1 trolley drop (straight-down belief, McCloskey, Washburn & Felch 1983): a ball released from a
             trolley moving at 0 / 80 / 160 / 240 px/s x seeds 1-6 = 24 items; error = falls straight down.
          A3 pendulum cut (Caramazza, McCloskey & Green 1981): string cut at the turning point / descending /
             bottom / ascending x seeds 1-6 = 24 items; errors = falls straight down, keeps swinging on the arc.
          Context is at least 40 frames (B1 had 24 in stimgen) so LTX gets its 33 conditioning frames.

  python make_next.py --set sweep --out stim2d_next      # 72 items
  python make_next.py --set naive --out stim2d_next      # 48 items
  python make_next.py --set all   --out stim2d_next [--videos]   (--videos also writes the 2D clips, for checking)"""
import argparse, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "..", "pilot", "v2")
sys.path.insert(0, V2); sys.path.insert(0, os.path.join(V2, "..", "..", "..", "stimgen"))
import make_v2                    # noqa: E402  (patches stimgen: 24 fps, bigger ball, wider tube)
import stimgen as sg              # noqa: E402

SWEEPS = [0, 45, 90, 135, 180, 225, 270, 315]
SPEEDS = [80, 120, 160, 200]
OLD = {(s, v) for s in (0, 90, 180, 270) for v in (120, 200)}      # rendered for the 24 Nov run
POST = int(make_v2.POST_S * sg.FPS)
A3_LEN = {1: 150.0, 2: 140.0, 3: 160.0, 4: 145.0, 5: 155.0, 6: 135.0}   # stimgen has 1-3; 4-6 new, so no repeats


def shape_name(sweep):
    return "straight" if sweep == 0 else f"c{sweep}"


def sweep_items():
    return [(shape_name(s), v, k) for s in SWEEPS for v in SPEEDS for k in (1, 2, 3) if (s, v) not in OLD]


def extend(item, n_post):
    """Re-splice every version so it runs n_post frames past the critical frame (the ball rests on the floor)."""
    n = item.k + n_post
    if len(item.pos) < n:
        pad = np.full((n - len(item.pos), 2), np.nan)
        item.pos = np.concatenate([item.pos, pad])
        for name in item.anomalies:
            item.anomalies[name] = np.concatenate([item.anomalies[name], pad])
    return n


class Trolley(sg.TrolleyDrop):
    K = 40                       # frames before the release (>= 33 for LTX)

    def __init__(self, speed, seed):
        sg.Item.__init__(self, f"B1_drop_u{speed}_s{seed}", dict(speed=speed, seed=seed))
        rng = np.random.default_rng(300 + seed)
        self.u = float(speed)
        rx = self.RELEASE_X + rng.uniform(-15, 15)
        self.k = self.K
        n = self.k + POST
        t = np.arange(n) / sg.FPS
        self.cart_x = rx + self.u * (t - self.k / sg.FPS)
        ball_y = self.RAIL_Y + 18 + self.ball_r + 6          # hangs under the clamp (bigger v2 ball)
        self.pos = np.stack([self.cart_x, np.full(n, ball_y)], axis=1)
        floor_y = self.GROUND - self.ball_r
        p0 = self.pos[self.k].copy()
        self.post_state = dict(p0=p0, v0=(self.u, 0.0), g=(0, sg.G), floor_y=floor_y)
        td, xy = self.post(T=POST / sg.FPS + 0.5)
        self.pos = self.splice(td, xy)
        if self.u > 0:
            td, xy = self.post(v0=(0.0, 0.0), T=POST / sg.FPS + 0.5)
            self.anomalies["anomalous_straight_down"] = self.splice(td, xy)
        self.params.update(release_x=round(rx, 1), drop_height=round(floor_y - ball_y, 1))
        self.occluder = None
        self.options = None

    def scene_meta(self):
        m = super().scene_meta()
        m["ball_hang_y"] = float(self.pos[0, 1])
        return m


def _cut_with_length(phase, seed, L):
    """stimgen.PendulumCut with the string length L (stimgen fixes L for seeds 1-3 only), POST frames after the cut,
    and a 'falls straight down' version next to the 'keeps swinging on the arc' (impetus) one."""
    it = sg.PendulumCut.__new__(sg.PendulumCut)
    sg.Item.__init__(it, f"A3_cut_{phase}_s{seed}", dict(phase=phase, seed=seed))
    P = sg.PendulumCut
    side = 1 if seed % 2 else -1
    Tp = sg.pendulum_period(L, P.THETA0)
    dt = 1.0 / (sg.FPS * 40)
    td, ys = sg.rk4(sg.pendulum_rhs(sg.G, L), [side * P.THETA0, 0.0], 2.5 * Tp, dt)
    th = ys[:, 0] * side
    idx = np.where(td >= Tp - 1e-9)[0]
    if phase == "turning":
        t_cut = Tp
    else:
        target = {"descending": P.THETA0 / 2, "bottom": 0.0, "ascending": -P.THETA0 / 2}[phase]
        t_cut = td[idx[np.argmax(th[idx] <= target)]]
    it.k = int(round(t_cut * sg.FPS))
    n = it.k + POST
    t = np.arange(n) / sg.FPS
    theta = np.interp(t, td, ys[:, 0]); omega = np.interp(t, td, ys[:, 1])
    it.pos = P.PIVOT + L * np.stack([np.sin(theta), np.cos(theta)], axis=1)
    tk, wk = theta[it.k], omega[it.k]
    p0 = it.pos[it.k].copy()
    v0 = L * wk * np.array([math.cos(tk), -math.sin(tk)])
    floor_y = P.FLOOR - it.ball_r
    sign = float(np.sign(sg.cross(v0, P.PIVOT - p0))) if np.hypot(*v0) > 1 else 0.0
    it.post_state = dict(p0=p0, v0=v0, g=(0, sg.G), kappa0=1 / L, sign=sign, floor_y=floor_y)
    T = POST / sg.FPS + 0.5
    it.pos = it.splice(*it.post(T=T))
    it.params.update(start_side=side, length=L, cut_angle_deg=round(math.degrees(tk), 2),
                     cut_speed=round(float(np.hypot(*v0)), 1))
    if np.hypot(*v0) > 20:
        it.anomalies["anomalous_straight_down"] = it.splice(*it.post(v0=(0.0, 0.0), T=T))
        it.anomalies["anomalous_impetus"] = it.splice(*it.post("impetus", T=T))
    it.occluder = None
    it.options = None
    return it


def naive_items():
    out = [("B1", u, s) for u in (0, 80, 160, 240) for s in range(1, 7)]
    out += [("A3", ph, s) for ph in sg.PendulumCut.PHASES for s in range(1, 7)]
    return out


def build(spec):
    if spec[0] == "B1":
        return Trolley(spec[1], spec[2])
    if spec[0] == "A3":
        return _cut_with_length(spec[1], spec[2], A3_LEN[spec[2]])
    return make_v2.make(*spec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["sweep", "naive", "all"], default="all")
    ap.add_argument("--out", default="stim2d_next")
    ap.add_argument("--videos", action="store_true", help="also write the 2D clips (to check by eye)")
    a = ap.parse_args()
    specs = (sweep_items() if a.set in ("sweep", "all") else []) + (naive_items() if a.set in ("naive", "all") else [])
    for spec in specs:
        item = build(spec)
        m = sg.process(item, a.out, videos=a.videos)
        print(item.id, "frames", m["n_frames"], "critical", m["critical_frame"], "context ends", m["context_end_frame"],
              "versions", ",".join(k for k in m if k.startswith("anomalous")), flush=True)
    print(len(specs), "items in", a.out)


if __name__ == "__main__":
    main()
