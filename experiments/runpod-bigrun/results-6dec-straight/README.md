# More LTX 13B straight-tube clips (6 Dec 2026)

Same model, prompt and settings as the 24 Nov run (LTX-Video 0.9.7-dev, clip mode, last 33 frames of the v2 768x512 24 fps
context, 81 frames, 40 steps, guidance 3, same seed formula), only new seeds 3-11 on the 6 straight items (seed-major order).
Stopped on request after 53 clips; A100 SXM at $1.39/h, $1.38 spent, $1.13 left on Runpod, pod terminated.
Each clip was copied off the pod as soon as it was written. Scored with score_bigrun.py, scene check included.

| | clips | valid (strict) | keeps curving | straight | bends outward |
|---|---|---|---|---|---|
| 24 Nov (seeds 0-2) | 18 | 10* | 2 (20%) | 5 | 3 |
| 6 Dec (seeds 3-11) | 53 | 37 | 6 (16%) | 26 | 5 |
| **all** | 71 | **47** | **8 (17%)** | 31 | 8 |

\* 9 in the 24 Nov summary, plus v120_s3 s1, which the scene check dropped for 7 two-ball frames but which was checked
by eye and is fine (counted as straight, as asked).

Curved tubes (24 Nov, 54/63 = 86%) vs straight (8/47 = 17%): Fisher one-sided p = 1.9e-13 pooled over clips;
per-item majority (safer, seeds not independent): 20/24 curved items vs 0/6 straight (v120_s2 is a 4-4 tie, counted
as not curving; counted as curving p = 0.0046), p = 0.00035.

Drops among the new clips: 7 stopped, 3 degraded, 1 lost, 5 scene check. All 5 scene-check drops were for scene change
(0.64-1.17 ball areas), none for two balls; 4 of the 5 were straight, 1 curving.

Files: 53 mp4s here; scored/per_clip_new.csv (new clips only, raw scorer output), scored/per_clip_straight_all.csv
(all 71 straight clips, with the override column).
