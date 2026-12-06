# More LTX 13B straight-tube clips (6 Dec 2026)

Same model, prompt and settings as the 24 Nov run (LTX-Video 0.9.7-dev, clip mode, last 33 frames of the v2 768x512 24 fps
context, 81 frames, 40 steps, guidance 3, same seed formula), on the 6 straight items, seeds j = 3-11 (seed-major order).
Stopped on request after 53 clips; A100 SXM at $1.39/h, $1.38 spent, $1.13 left on Runpod, pod terminated.
Each clip was copied off the pod as soon as it was written. Scored with score_bigrun.py, scene check included.

## Correction: only seeds 3-5 are new
The 5 Dec runs (round 5, `round5/per_clip_orig.csv`) had already made seeds j = 6-14 on the straight items with the same
seed formula. The 35 clips here with j = 6-11 are repeats: all 35 have identical labels and bend angles. So only
**18 clips (j = 3-5) are new data**. The 8/47 figure first reported here double-counted nothing from the paper's tables,
but it ignored those 5 Dec clips; use the pooled numbers below.

## Pooled straight control, LTX 13B original prompt (j = 0-14, 15 samples per item, 90 clips)
- New j = 3-5: 13 valid of 18; 1 keeps curving, 10 straight, 2 bend outward.
- All 90: **62 valid, 10 keep curving (16%)**, 37 straight, 15 bend outward. (v120_s3 s1, dropped by the two-ball
  flag, is counted as valid and straight after a check by eye; without it 10/61, as in the paper v15.)
- Per-item majority: curved 20/24 (24 Nov) vs straight 1/6 (v120_s2 keeps curving in 6 of 11 valid clips).
  The paper thread's pooled curved count is 21/24, giving p = .002.

Files: 53 mp4s here (j = 6-11 are duplicates of the 5 Dec clips); scored/per_clip_new.csv (raw scorer output for the
53); scored/per_clip_straight_all.csv (24 Nov + these 53, with an override column; does not include the 5 Dec clips).
