# Reanalysis of existing outputs

Made by `reanalyze.py` from saved outputs only.

## R1. Item-clustered statistics (seeds are not independent)

| Model | curved rate [item-bootstrap 95% CI] | straight rate [CI] | difference [CI] | item permutation p (one-sided) | item majority Fisher p |
|---|---|---|---|---|---|
| LTX-Video 2B | 0.67 [0.53, 0.81] | 0.00 [0.00, 0.00] | 0.67 [0.53, 0.81] | 0.0000 | 17/24 vs 0/6, p = 0.003 |
| LTX-Video 13B | 0.89 [0.79, 0.97] | 0.62 [0.14, 1.00] | 0.26 [-0.14, 0.73] | 0.0391 | 20/24 vs 3/5, p = 0.269 |
| Wan 2.2 | 0.25 [0.00, 0.75] | 0.00 [0.00, 0.00] | 0.25 [0.00, 0.75] | 0.6675 | 1/4 vs 0/2, p = 0.667 |

## R2. Sensitivity to exclusions

| Model | strict (paper) curved / straight | lenient: no scene check | worst case: excluded curved = not curving, excluded straight = curving | worst-case Fisher p (clip level) |
|---|---|---|---|---|
| LTX-Video 2B | 75/112 (67%) / 0/20 (0%) | 84/124 (68%) / 1/25 (4%) | 75/144 (52%) / 16/36 (44%) | 0.26 |
| LTX-Video 13B | 56/63 (89%) / 5/8 (62%) | 58/65 (89%) / 5/9 (56%) | 56/72 (78%) / 15/18 (83%) | 0.8 |
| Wan 2.2 | 1/4 (25%) / 0/2 (0%) | 2/5 (40%) / 0/2 (0%) | 1/24 (4%) / 4/6 (67%) | 1 |

## R3. Sensitivity to the 5° threshold (strictly valid clips, keeps curving = bend > threshold)

| Model | 2.5°: curved / straight | 5°: curved / straight | 10°: curved / straight | 15°: curved / straight | 20°: curved / straight | 30°: curved / straight |
|---|---|---|---|---|---|---|
| LTX-Video 2B | 72% / 0% | 67% / 0% | 57% / 0% | 50% / 0% | 39% / 0% | 29% / 0% |
| LTX-Video 13B | 89% / 62% | 89% / 62% | 79% / 62% | 76% / 62% | 71% / 62% | 63% / 62% |
| Wan 2.2 | 25% / 0% | 25% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% |

## R4. Consistency across seeds and across model size

- LTX-Video 2B: 11/24 curved items have all valid samples agreeing; within-item agreement 0.73 vs chance 0.56 (Fleiss-type kappa 0.38).
- LTX-Video 13B: 19/24 curved items have all valid samples agreeing; within-item agreement 0.83 vs chance 0.80 (Fleiss-type kappa 0.16).
- Item rates of LTX 2B and 13B on the same curved items: Spearman rho = -0.26 (n = 24, p = 0.22).
- LTX-Video 2B by speed (curved tubes): 120 px/s 36/60 (60%), 200 px/s 39/52 (75%)
- LTX-Video 13B by speed (curved tubes): 120 px/s 28/32 (88%), 200 px/s 28/31 (90%)

## R5. V-JEPA 2: paired item-level tests per view

Gap = surprise(curving foil) − surprise(true exit), ball tokens, % of true. Positive = true exit expected. Wilcoxon signed-rank on the 24 curved items (two-sided); calibration with all tokens (as in the paper) and with ball tokens only.

| Model, view | calibration all / ball | median gap, curved items | Wilcoxon p | items preferring curving (curved / straight) |
|---|---|---|---|---|
| ViT-L, crop12 | 30/30 / 21/30 | +2.16% | 2.26e-06 | 2/24 / 1/6 |
| ViT-L, crop24 | 30/30 / 30/30 | +0.03% | 0.546 | 11/24 / 6/6 |
| ViT-L, whole | 30/30 / 12/30 | +2.40% | 1.67e-06 | 2/24 / 1/6 |
| ViT-g, crop12 | 21/30 / 2/30 | +0.86% | 0.000108 | 4/24 / 3/6 |
| ViT-g, crop24 | 30/30 / 2/30 | +0.12% | 0.264 | 10/24 / 6/6 |
| ViT-g, whole | 11/30 / 0/30 | +0.51% | 0.015 | 8/24 / 3/6 |
| ViT-g, whole6 | 9/30 / 0/30 | +0.90% | 0.00958 | 6/24 / 3/6 |

## R6. VLM scoring, corrected

- Qwen2.5-VL 72B: any bend on the straight tube 0% → corrected (one side only) 0%; curved tubes 0% keeps curving. Chance under the corrected rule is 33% for both.
- Small VLMs, bias-free index: among answers that are *not* straight, the share that keep curving. Two of the three wrong options keep curving, so a guesser scores 67%; above 67% = impetus preference, below = outward preference.

| Model | straight | 90° | 180° | 270° | spiral | curved tubes, binomial test vs 2/3 |
|---|---|---|---|---|---|---|
| Qwen2.5-VL 3B | 55% | 61% | 57% | 69% | 50% | 266/449 = 59%, p = 0.0011 |
| Qwen2.5-VL 7B | 60% | 62% | 54% | 39% | 43% | 159/326 = 49%, p = 2.9e-11 |
| SmolVLM2 2.2B | 69% | 65% | 62% | 60% | 55% | 309/510 = 61%, p = 0.0041 |
