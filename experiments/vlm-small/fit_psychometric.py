#!/usr/bin/env python3
"""Fit one psychometric function, the same way, to the published human data and to each AI model.

x = how much the tube bends before the exit (deg): straight 0, c90 90, c180 180, c270 270,
    spiral 405 (1.125 turns). The C tube of McCloskey et al. (1980) is placed at 180.
y = proportion of valid answers in which the ball keeps curving after the exit
    (drawn curved path for people, generated curving path for the video model, a
    curvilinear-impetus option chosen for the VLMs).

Model (cumulative Gaussian, 2 free parameters, no guess or lapse term):
    P(x) = Phi((x - mu) / sigma)
  mu    = bias: the bend at which half the answers keep curving (PSE). Lower = stronger impetus bias.
  slope = 1 / sigma, reported per 100 deg as the change in z-score; negative = curving gets
          rarer as the tube bends more. sigma / mu is the Weber-like fraction where mu > 0.
The same 2-parameter model is used for every agent because the human data have only 3 points,
which cannot support a guess or lapse term. Fitted by maximum likelihood on binomial counts
(probit regression); 95% CIs from 1000 parametric bootstrap samples.

Input: counts.csv with agent, task, shape, bend, n_curving, n_valid.  Output: fits.csv
"""
import sys
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm


def pfun(x, a, b):
    """P = Phi(a + b x); mu = -a/b, sigma = 1/b."""
    return norm.cdf(a + b * np.asarray(x, float))


def nll(t, x, k, n):
    p = np.clip(pfun(x, t[0], t[1] / 100), 1e-9, 1 - 1e-9)
    return -(k * np.log(p) + (n - k) * np.log(1 - p)).sum()


def fit(x, k, n):
    best = None
    for a0 in (-2, -0.5, 0.5):
        for b0 in (-0.5, 0.0, 0.5, 2.0):
            r = minimize(nll, [a0, b0], args=(x, k, n), method="Nelder-Mead",
                         options=dict(maxiter=4000, xatol=1e-6, fatol=1e-9))
            if best is None or r.fun < best.fun:
                best = r
    a, b100 = best.x
    return float(np.clip(a, -6, 6)), float(np.clip(b100, -6, 6)) / 100, best.fun


def fit_agent(df, n_boot=1000, seed=0):
    df = df.sort_values("bend")
    x = df.bend.to_numpy(float)
    k = df.n_curving.to_numpy(float)
    n = df.n_valid.to_numpy(float)
    a, b, f = fit(x, k, n)
    mu = -a / b if abs(b) > 1e-9 else np.inf
    rng = np.random.default_rng(seed)
    p_hat = pfun(x, a, b)
    bs = []
    for _ in range(n_boot):
        kb = rng.binomial(n.astype(int), p_hat)
        ab, bb, _ = fit(x, kb, n)
        bs.append((bb * 100, pfun(405, ab, bb), -ab / bb if abs(bb) > 1e-9 else np.nan))
    bs = np.array(bs)
    lo, hi = np.nanpercentile(bs, [2.5, 97.5], axis=0)
    ph = np.clip(k / np.maximum(n, 1), 1e-9, 1 - 1e-9)
    sat = -(k * np.log(ph) + (n - k) * np.log(1 - ph)).sum()
    in_range = bool(np.isfinite(mu) and 0 <= mu <= 1000)
    return dict(a=a, b=b, mu=mu if in_range else np.nan, mu_lo=lo[2] if in_range else np.nan,
                mu_hi=hi[2] if in_range else np.nan, mu_note="" if in_range else "no 50% point in 0-1000 deg",
                slope100=b * 100, slope_lo=lo[0], slope_hi=hi[0],
                p_straight=float(pfun(0, a, b)), p_spiral=float(pfun(405, a, b)),
                p_spiral_lo=lo[1], p_spiral_hi=hi[1],
                weber=(1 / b) / mu if in_range and mu > 0 and b > 0 else np.nan,
                deviance=2 * (f - sat), n_points=len(x))


def main(counts_csv="counts.csv", out_csv="fits.csv"):
    c = pd.read_csv(counts_csv)
    rows = []
    for (agent, task), d in c.groupby(["agent", "task"], sort=False):
        if len(d) < 3:
            print(agent, "skipped: fewer than 3 points")
            continue
        r = {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in fit_agent(d).items()}
        rows.append(dict(agent=agent, task=task, **r))
        print(agent, r)
    pd.DataFrame(rows).to_csv(out_csv, index=False)


if __name__ == "__main__":
    main(*sys.argv[1:3])
