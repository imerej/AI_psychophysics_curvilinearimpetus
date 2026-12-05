# Round 2 (30 Nov 2026): per-clip results

Second RunPod round (30 Nov 2026, pods q1-q3): the LTX prompt controls, the matched-height items, and
HunyuanVideo 1.5 / Kandinsky 5 again. Every generated video is in `clips/<model>/<item>__<mode>__s<j>.mp4` (768x512); the tables
below hold every clip's tracked path.

- `clips/ltx13b`: LTX 13B, original prompt ("a curved metal tube"), from the 24 Nov run (`../results-24nov`).
- `clips/ltx13b_neutral`: LTX 13B, "a metal tube", same items and seeds as `ltx13b`. Each video belongs to one prompt
  only; paired files share the seed and the 33 input frames, which is why their paths are so close.
- `clips/ltx2b`: LTX 2B, original prompt. `clips/ltx13b_matched`, `clips/ltx2b_matched`: the 24 matched-height items.
- `clips/hunyuan15`, `clips/kandinsky5`: image-to-video from the still.

- `per_clip_models.csv`: the 30 v2 items x 3 seeds for each model. `ltx13b` = LTX 13B with the original prompt
  ("a curved metal tube"), `ltx13b_neutral` = the same seeds with "a metal tube"; `ltx2b` = LTX 2B, original prompt.
- `per_clip_matched.csv`: the 24 matched-height items x 3 seeds (`ltx13b_matched`, `ltx2b_matched`).
- `controls.md`, `matched.md`, `models_summary.md`, `models_scores.md`: the summary tables (with the scene check).

## per_clip_models.csv, per_clip_matched.csv
One row per clip: the tracker's output before any pooling or percentages.
- `label`: the class the tracker assigned.
  - `impetus` = the ball keeps curving the tube's way.
  - `no_bias` = it goes straight.
  - `centrifugal` = it curves the other way.
  - `invalid_*` = the clip can't be scored.
- `bend_deg`: the heading change after the exit, in degrees.
- `path`: the generated ball's tracked position (x, y in pixels, image y pointing down), one point per output frame after the conditioning frames. `null` means the ball wasn't found in that frame.
  - LTX (`clip` mode): point k is output frame 33 + k, which is stimulus frame context_end_frame + 1 + k at 24 fps.
  - Still models (`still` mode): point k is output frame 1 + k.

per_clip_models.csv holds the original-prompt `ltx13b` rows next to `ltx13b_neutral`, so the two can be plotted from one file. The scene check is not in these CSVs: it only filters the summary tables.

## stimuli_meta/
`meta3d.json` for each item, giving the true path for drawing the tube and the reference curves.
- `full_ball_xy_px`: the true ball path, one point per stimulus frame.
- `anomalous_impetus_ball_xy_px`: the curving path.
- `context_end_frame`: the last frame the model saw.

`original/` holds the 30 original items and `matched/` the 24 matched-height items.
