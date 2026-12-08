#!/usr/bin/env python3
"""Write the rescored labels (score_v3.py) into every per-clip table used by the paper, keeping the old ones.

For each row: label_v2 / label_strict_v2 keep the previous labels; label_strict, label, bend_deg, path, ... are
replaced by the rescored values; f_lost, f_degraded, f_scene, f_stop, f_reverse store every flag that triggered.
  label_strict = direction label (impetus / no_bias / centrifugal) when no flag is set, else 'invalid_<flag+flag>'
  label        = the same without the scene flag (tracker-only check, the 'no scene check' row of Table 9)
Wan 2.2 and Cosmos-Predict2 clips were not kept, so their rows are rescored from the stored path, size and scene
statistics (red-only tracker): degraded and scene use the stored numbers, stop and reverse the stored path.
  python apply_v3.py
"""
import glob, json, math, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); REPO = os.path.dirname(EXP)
sys.path.insert(0, HERE); sys.path.insert(0, EXP)
import score_v3 as S  # noqa: E402
import analyze as A  # noqa: E402

FLAGS = ["f_lost", "f_degraded", "f_scene", "f_stop", "f_reverse"]
NEW = {}
for f in glob.glob(os.path.join(HERE, "scored", "*.csv")):
    d = pd.read_csv(f)
    for r in d.to_dict("records"):
        base = "ltx2b" if r["model"] == "ltx2b_oct" else r["model"]
        k = (r["job"] == "ltx2b_oct", base, r["prompt"], r["item_id"], r["sample"])
        assert k not in NEW, k
        NEW[k] = r


def label_from(flags, label_dir, drop_scene=False):
    w = [k[2:] for k in FLAGS if flags[k] and not (drop_scene and k == "f_scene")]
    return label_dir if not w else "invalid_" + "+".join(w)


def from_new(row, oct2b, base, prompt):
    r = NEW[(oct2b, base, prompt, row["item_id"], row["sample"])]
    out = {k: r[k] for k in FLAGS}
    out.update(label_dir=r["label_dir"], label_strict=r["label_strict"], label=label_from(r, r["label_dir"], True),
               bend_deg=r["bend_deg"], n_points=r["n_points"], area_frac=r["area_frac"], missing=r["missing"],
               two_ball_frames=r["two_ball_frames"], max_turn_deg=r["max_turn_deg"], stop_frame=r["stop_frame"],
               speed_ratio=r["speed_ratio"], fwd_px=r["fwd_px"], yellow_share_in=r["yellow_share_in"],
               yellow_share_end=r["yellow_share_end"], speeds=r["speeds"], path=r["path"], rescored="clip")
    out["changed" if "changed" in row else "scene_changed"] = r["changed"]
    return out


def from_path(row, fps_model=16):
    """Wan / Cosmos (still-conditioned, 16 fps): flags from the stored values and path."""
    m = S.ITEMS[row["item_id"]]
    xy = np.array([p if p is not None else [np.nan, np.nan] for p in json.loads(row["path"])], float)
    bxy = np.array(m["full_ball_xy_px"], float); step = float(np.nanmedian(np.hypot(*np.diff(bxy, axis=0).T))) * m["fps"] / fps_model
    c = m["critical_frame"]; v_in = bxy[c] - bxy[c - 2]
    start = bxy[c]
    ex, ang, side = S.exit_frame(m, 1.0)
    A.MIN_TRAVEL, old = -1e9, A.MIN_TRAVEL
    try:
        lab, bend, n = A.classify(S.rotate(xy, ex, ang), ex, side)
    finally:
        A.MIN_TRAVEL = old
    stop, rev, rev_deg, stop_at, ratio, sp = S.motion_flags(xy, start, v_in, step, len(xy))
    ch = float(row.get("changed", 0) or 0); two = int(row.get("two_ball_frames", 0) or 0)
    flags = dict(f_lost=lab == "invalid_lost", f_degraded=bool(row["area_frac"] < S.MIN_AREA_FRAC or row["area_frac"] > S.MAX_AREA_FRAC or row["missing"] > S.MAX_MISSING),
                 f_scene=bool(ch > S.MAX_CHANGED or two >= S.MAX_TWO), f_stop=bool(stop), f_reverse=bool(rev))
    ld = lab if lab != "invalid_lost" else "none"
    return dict(**flags, label_dir=ld, label_strict=label_from(flags, ld), label=label_from(flags, ld, True),
                bend_deg=round(bend, 2) if np.isfinite(bend) else np.nan, max_turn_deg=rev_deg, stop_frame=stop_at if stop_at is not None else "",
                speed_ratio=round(ratio, 3), rescored="path")


# target csv -> {row model: (oct2b, base, prompt) or 'path'}
B = os.path.join(EXP, "runpod-bigrun")
TARGETS = {
    os.path.join(EXP, "pilot", "v2", "results_all", "per_clip_strict.csv"): {"ltx": (True, "ltx2b", "A")},
    os.path.join(B, "results-24nov", "per_clip.csv"): {"ltx13b": (False, "ltx13b", "A"), "wan22": "path"},
    os.path.join(B, "results-30nov", "per_clip_models.csv"): {"ltx13b": (False, "ltx13b", "A"), "ltx13b_neutral": (False, "ltx13b", "B"),
                                                             "ltx2b": (False, "ltx2b", "A"), "wan22": "path"},
    os.path.join(B, "results-30nov", "per_clip_matched.csv"): {"ltx13b_matched": (False, "ltx13b", "A"), "ltx2b_matched": (False, "ltx2b", "A")},
    os.path.join(B, "results-5dec", "per_clip_ltx2b_neutral.csv"): {"ltx2b_neutral": (False, "ltx2b", "B")},
    os.path.join(B, "results-5dec", "per_clip_segment.csv"): {"ltx13b_segment": (False, "ltx13b", "B"), "ltx2b_segment": (False, "ltx2b", "B")},
    os.path.join(B, "results-6dec", "per_clip_orig.csv"): {"ltx13b": (False, "ltx13b", "A"), "ltx2b": (False, "ltx2b", "A")},
    os.path.join(B, "results-6dec", "per_clip_mirror.csv"): {"ltx13b": (False, "ltx13b", "A"), "ltx2b": (False, "ltx2b", "A")},
    os.path.join(B, "results-6dec", "per_clip_matched.csv"): {"ltx13b": (False, "ltx13b", "A"), "ltx2b": (False, "ltx2b", "A"),
                                                             "ltx13b_neutral": (False, "ltx13b", "B")},
    os.path.join(B, "results-6dec", "per_clip_layouts.csv"): {"ltx13b": (False, "ltx13b", "A"), "ltx2b": (False, "ltx2b", "A")},
    os.path.join(B, "results-6dec", "per_clip_segment.csv"): {"ltx13b": (False, "ltx13b", "B"), "ltx2b": (False, "ltx2b", "B")},
    os.path.join(REPO, "docs", "paper", "reanalysis", "cosmos2b_per_clip.csv"): {"cosmos2b": "path"},
}

if __name__ == "__main__":
    for f, spec in TARGETS.items():
        d = pd.read_csv(f)
        if "label_v2" not in d:
            d["label_v2"] = d["label"]; d["label_strict_v2"] = d["label_strict"]
        rows = []
        for r in d.to_dict("records"):
            how = spec.get(r["model"])
            if how is None:
                rows.append(r); continue
            r2 = dict(r)
            r2.update(from_path(r) if how == "path" else from_new(r, *how))
            rows.append(r2)
        out = pd.DataFrame(rows)
        cols = [c for c in out.columns if c not in ("path", "speeds")] + [c for c in ("speeds", "path") if c in out]
        out[cols].to_csv(f, index=False)
        cnt = out[out.model.isin(spec)].label_strict.map(lambda s: "valid" if not s.startswith("invalid") else "invalid").value_counts().to_dict()
        print(os.path.relpath(f, REPO), cnt)
