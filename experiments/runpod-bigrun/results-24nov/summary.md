# Big run: scores

Keeps curving = the path bends the way the tube bent (impetus). Generators: after the tracker and the scene check, as in the LTX 2B run.

| Model | c90 | c180 | c270 | spiral | straight |
|---|---|---|---|---|---|
| ltx13b | 66.7% (15/18) | 82.4% (17/18) | 100.0% (16/18) | 93.3% (15/18) | 22.2% (9/18) |
| wan22 | 0.0% (6/6) | 0.0% (4/6) | 0.0% (3/6) | 100.0% (2/6) | 0.0% (2/6) |
| Qwen2.5-VL-72B-Instruct-AWQ | 0.0% (18/18) | 0.0% (18/18) | 0.0% (18/18) | 0.0% (18/18) | 0.0% (18/18) |
| ltx 2B (Oct run) | 62.5% (32/36) | 70.0% (30/36) | 77.4% (31/36) | 59.3% (27/36) | 4.2% (24/36) |

Cells: % keeps curving (kept / total clips or answers).

- ltx13b: curved tubes 54/63 keep curving vs straight control 2/9; Fisher one-sided p = 0.00022
- wan22: curved tubes 2/15 keep curving vs straight control 0/2; Fisher one-sided p = 0.77
- VLM: the 3 option orders give the same answer on 30 of 30 items

## V-JEPA 2: curving future less surprising than the true one (ball tokens)

| Model, view | c90 | c180 | c270 | spiral | straight | freeze > true (calibration) |
|---|---|---|---|---|---|---|
| vjepa_g, whole | 16.7% (6) | 50.0% (6) | 50.0% (6) | 16.7% (6) | 50.0% (6) | 11/30 |
| vjepa_g, crop12 | 16.7% (6) | 16.7% (6) | 33.3% (6) | 0.0% (6) | 50.0% (6) | 21/30 |
| vjepa_g, crop24 | 50.0% (6) | 66.7% (6) | 33.3% (6) | 16.7% (6) | 100.0% (6) | 30/30 |
| vjepa_g, whole6 | 50.0% (6) | 16.7% (6) | 16.7% (6) | 16.7% (6) | 50.0% (6) | 9/30 |
| vjepa_l, whole | 16.7% (6) | 16.7% (6) | 0.0% (6) | 0.0% (6) | 16.7% (6) | 30/30 |
| vjepa_l, crop12 | 33.3% (6) | 0.0% (6) | 0.0% (6) | 0.0% (6) | 16.7% (6) | 30/30 |
| vjepa_l, crop24 | 50.0% (6) | 16.7% (6) | 83.3% (6) | 33.3% (6) | 100.0% (6) | 30/30 |

50% = no preference. If the freeze column is not near 100%, that view's surprise is not reliable.
