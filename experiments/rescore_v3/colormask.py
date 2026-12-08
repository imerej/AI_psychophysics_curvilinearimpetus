import numpy as np
def ball_mask(frames, old=False):
    """Pixels of the striped ball: saturated red, orange or yellow (hue 335-65 deg, saturation > 0.45, value > 0.4)."""
    f = frames.astype(np.float32) / 255.0
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    if old:
        fi = frames.astype(np.int16); return (fi[...,0] > 140) & (fi[...,0] - np.maximum(fi[...,1], fi[...,2]) > 70)
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b)
    s = (mx - mn) / np.maximum(mx, 1e-6)
    # hue for r-max pixels: 60*(g-b)/(mx-mn) in [-60, 60]; for g-max pixels hue 60..180
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, 60.0 * (g - b) / d, np.where(mx == g, 120.0 + 60.0 * (b - r) / d, 240.0 + 60.0 * (r - g) / d))
    h = np.mod(h, 360.0)
    return ((h <= 65) | (h >= 335)) & (s > 0.45) & (mx > 0.4)
