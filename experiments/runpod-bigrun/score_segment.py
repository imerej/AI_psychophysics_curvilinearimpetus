#!/usr/bin/env python3
"""Straight end section (5 Dec 2026, pod r1): curving vs the length L of straight tube before the mouth.
Reads score_bigrun.py's per_clip.csv for the segment items (labels after the tracker and the scene check) and writes
segment.md: counts by L, by L x speed, by L x bend, an item-level trend test, and the same counts against the arc
length the 33 input frames still show (speed x 33/24 s - L; at L = 168, 120 px/s the input is straight motion only).
  python score_segment.py [--csv results_next/r1/scored/per_clip.csv] [--out results_next/r1/scored/segment.md]"""
import argparse, csv, os
from collections import Counter, defaultdict
import numpy as np
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--csv", default=os.path.join(HERE, "results_next", "r1", "scored", "per_clip.csv"))
ap.add_argument("--out", default=os.path.join(HERE, "results_next", "r1", "scored", "segment.md"))
a = ap.parse_args()
rows = [r for r in csv.DictReader(open(a.csv)) if "L" in r["shape"]]
Lof = lambda r: int(r["shape"].split("L")[1])
bend = lambda r: "down" if int(r["item_id"][-1]) % 2 else "up"
arc_seen = lambda r: max(0, round(int(r["speed"]) * 33 / 24 - Lof(r)))
ok = lambda r: not r["label_strict"].startswith("invalid")


def cell(rs):
    v = [r for r in rs if ok(r)]; c = Counter(r["label_strict"] for r in v)
    return f"{c['impetus']}/{len(v)}", f"{c['no_bias']}", f"{c['centrifugal']}", f"{len(rs) - len(v)}"


def trend(rs, N=20000, seed=0):
    """Spearman between L and each item's share of curving clips; null: L permuted across items within
    speed x bend blocks (exact design balance). One-sided, curving falls with L."""
    items = defaultdict(list)
    for r in rs:
        if ok(r): items[r["item_id"]].append(r["label_strict"] == "impetus")
    ids = sorted(items); L = np.array([int(i.split("_")[2].split("L")[1]) for i in ids])
    f = np.array([np.mean(items[i]) for i in ids]); blk = np.array([i.split("_")[3] + i[-1] for i in ids])
    blk = np.array([b[:-1] + ("d" if int(b[-1]) % 2 else "u") for b in blk])
    obs = spearmanr(L, f).correlation; rng = np.random.default_rng(seed); n = 0
    for _ in range(N):
        Lp = L.copy()
        for b in set(blk):
            m = blk == b; Lp[m] = rng.permutation(L[m])
        n += spearmanr(Lp, f).correlation <= obs
    return len(ids), obs, (n + 1) / (N + 1)


out = ["# Straight end section (LTX, prompt 'a metal tube', 3 seeds)", "",
       "Each tube: the 270-degree arc of the v2 items, then L px of straight tube before the mouth (ball = 28 px). Mouth at",
       "mid height, bending down (odd seeds) or up (even seeds), 120 and 200 px/s; 8 scenes x 3 seeds per L.",
       "'toward' = keeps curving the way the arc turned (valid clips, after the tracker and the scene check).", ""]
for mdl in sorted({r["model"] for r in rows}):
    rs = [r for r in rows if r["model"] == mdl]
    out += [f"## {mdl}", "", "| L (px) | toward / valid | straight | opposite | excluded |", "|---|---|---|---|---|"]
    for L in sorted({Lof(r) for r in rs}):
        out.append(f"| {L} | " + " | ".join(cell([r for r in rs if Lof(r) == L])) + " |")
    n, rho, p = trend(rs)
    out += ["", f"Item-level trend ({n} items with a valid clip): Spearman(L, share curving) = {rho:.2f}, "
                f"one-sided permutation p = {p:.4f} (L shuffled within speed x bend).", "",
            "| L (px) | speed | arc still in the 33 input frames (px) | toward / valid | straight | opposite | excluded |",
            "|---|---|---|---|---|---|---|"]
    for L in sorted({Lof(r) for r in rs}):
        for v in ("120", "200"):
            g = [r for r in rs if Lof(r) == L and r["speed"] == v]
            out.append(f"| {L} | {v} | {arc_seen(g[0])} | " + " | ".join(cell(g)) + " |")
    out += ["", "| L (px) | bend | toward / valid | straight | opposite | excluded |", "|---|---|---|---|---|---|"]
    for L in sorted({Lof(r) for r in rs}):
        for b in ("down", "up"):
            out.append(f"| {L} | {b} | " + " | ".join(cell([r for r in rs if Lof(r) == L and bend(r) == b])) + " |")
    out += ["", "Excluded, by reason: " + ", ".join(f"{k} {v}" for k, v in
                                                     sorted(Counter(r['label_strict'] for r in rs if not ok(r)).items())), ""]
open(a.out, "w").write("\n".join(out) + "\n"); print("\n".join(out))
