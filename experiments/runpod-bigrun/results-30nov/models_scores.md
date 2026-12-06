
===== models =====
pooled 90 clips into /home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun/results_next/scored/models_pooled
# Big run: scores

Keeps curving = the path bends the way the tube bent (impetus). Generators: after the tracker and the scene check, as in the LTX 2B run.

| Model | c90 | c180 | c270 | spiral | straight |
|---|---|---|---|---|---|
| ltx13b | 66.7% (15/18) | 82.4% (17/18) | 100.0% (16/18) | 93.3% (15/18) | 22.2% (9/18) |
| ltx13b_neutral | 66.7% (15/18) | 83.3% (18/18) | 100.0% (16/18) | 92.9% (14/18) | 11.1% (9/18) |
| ltx2b | 66.7% (18/18) | 60.0% (15/18) | 70.6% (17/18) | 57.1% (14/18) | 0.0% (11/18) |
| wan22 | 6.2% (16/18) | 23.1% (13/18) | 0.0% (11/18) | 33.3% (9/18) | 0.0% (4/18) |
| ltx13b_still | 0.0% (2/18) | 50.0% (4/18) | 0.0% (2/18) | 100.0% (1/18) | – |
| hunyuan15 | – | 41.7% (12/18) | 66.7% (6/14) | – | – |
| kandinsky5 | – | – | – | – | – |
| cogvideox | – | – | – | – | – |
| ltx 2B (Oct run) | 62.5% (32/36) | 70.0% (30/36) | 77.4% (31/36) | 59.3% (27/36) | 4.2% (24/36) |

Cells: % keeps curving (kept / total clips or answers).

- ltx13b: curved tubes 54/63 keep curving vs straight control 2/9; Fisher one-sided p = 0.00022
- ltx13b_neutral: curved tubes 54/63 keep curving vs straight control 1/9; Fisher one-sided p = 1.6e-05
- ltx2b: curved tubes 41/64 keep curving vs straight control 0/11; Fisher one-sided p = 5.8e-05
- wan22: curved tubes 7/49 keep curving vs straight control 0/4; Fisher one-sided p = 0.56
- ltx13b_still: curved tubes 3/9 keep curving vs straight control 0/0; Fisher one-sided p = nan
- hunyuan15: curved tubes 9/18 keep curving vs straight control 0/0; Fisher one-sided p = nan
- kandinsky5: curved tubes 0/0 keep curving vs straight control 0/0; Fisher one-sided p = nan
- cogvideox: curved tubes 0/0 keep curving vs straight control 0/0; Fisher one-sided p = nan

## V-JEPA 2: curving future less surprising than the true one (ball tokens)

| Model, view | c90 | c180 | c270 | spiral | straight | freeze > true (calibration) |
|---|---|---|---|---|---|---|
| vjepa_l, whole | 16.7% (6) | 16.7% (6) | 0.0% (6) | 0.0% (6) | 16.7% (6) | 30/30 |
| vjepa_l, crop12 | 33.3% (6) | 0.0% (6) | 0.0% (6) | 0.0% (6) | 16.7% (6) | 30/30 |
| vjepa_l, crop24 | 50.0% (6) | 16.7% (6) | 83.3% (6) | 33.3% (6) | 100.0% (6) | 30/30 |

50% = no preference. If the freeze column is not near 100%, that view's surprise is not reliable.

wrote /home/user/ai_psychophysics_curvilinearimpetus/experiments/runpod-bigrun/results_next/scored/models
