# Round 3 (5 Dec 2026): straight end section, and LTX 2B with the neutral prompt

One A100 pod (r1), prompt "a metal tube" + the true exit direction, 3 seeds, the usual LTX clip protocol.

- `clips/ltx13b_segment`, `clips/ltx2b_segment`: the 40 straight-end-section items
  (`../../runpod-next/stimuli/make_segment.py`): the 270-degree arc, then L = 0, 28, 56, 112 or 168 px of straight tube
  before the mouth; mouth at mid height, bending down (odd seeds) or up (even seeds); 120 and 200 px/s.
- `clips/ltx2b_neutral`: LTX 2B on the 30 v2 items with "a metal tube", same seeds as `ltx2b` (round 2), so it pairs
  with `ltx13b_neutral`.
- `per_clip_segment.csv`, `per_clip_ltx2b_neutral.csv`: score_bigrun.py output, one row per clip (tracked path,
  tracker label, `label_strict` after the scene check).
- `segment.md`: score_segment.py (curving by L, by L x speed, by L x bend, item-level trend test).
- `stimuli_meta/`: meta3d.json of each segment item (true path, curving foil, context_end_frame).
