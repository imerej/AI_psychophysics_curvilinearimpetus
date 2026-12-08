# 5–6 Dec 2026: mirror, matched-height rerun, consolidation seeds and new exit directions

Labels after the tracker and the scene check (`score_bigrun.py`). Each `per_clip_<set>.csv` pools every clip of that
scene set, old and new; the `sample` column is the seed index j (seed = 7919 j + sum of the id's characters).

| set | scenes | LTX 13B clips | LTX 2B clips |
|---|---|---|---|
| orig | the 30 v2 items, prompt "a curved metal tube" | j 0-2 (24 Nov) + 6-8 + 9-14 on straight | j 0-2 (30 Nov, A100) + 6-8 + 9-14 on straight |
| mirror | the 30 items flipped top-to-bottom (`make_mirror.py`, ids s21-s23) | j 0-2 + 6-8 + 9-14 on straight | same |
| matched | the 24 mid-height items | j 0-2 + 6-8 (original prompt); `ltx13b_neutral`: j 0-2 with "a metal tube" | j 0-2 + 6-8 |
| segment | the 40 straight-end-section items, "a metal tube" | j 0-2 + 6-8 | j 0-2 + 6-8 |
| layouts | 60 rotated scenes (`make_layouts.py`, ids s31-s36: exit heading left / +15 / -15 deg, both bends) | j 0-2 (rerun 6 Dec, pod l3; the first run was lost at its cap) | j 0-2 |

`clips/` holds the videos made on 5–6 Dec (the earlier ones are in `../results-30nov` and `../results-5dec`).
`summary.txt` is `summarize_round5.py`; `segment.md` is `score_segment.py` on the pooled segment clips.

## Added 6 Dec (evening): more LTX 13B straight-tube samples
`per_clip_orig.csv` now also holds LTX 13B seeds j = 3-5 on the 6 straight scenes (18 clips, `clips/c13_straight_s3-5/`),
from a run that drew seeds 3-11 with the same settings. Seeds 6-11 of that run repeat clips already here (same seed,
identical scores), so only 3-5 were added. LTX 13B original straight scenes now have 15 samples each (j = 0-14).

**Manual override (6 Dec):** `ltx13b A1_tube_straight_v120_s3 s1` was flagged `invalid_scene` by the two-ball check (7 frames), but on inspection the clip is fine. Its `label_strict` is set to its raw label `no_bias` here and in `results-24nov/per_clip.csv`. 13B straight, original scenes, 15 seeds: 10/62 toward the foil side.
