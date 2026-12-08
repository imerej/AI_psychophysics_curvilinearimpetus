# Reanalysis of existing outputs

Made by `reanalyze.py` from saved outputs only.

## R1. Item-clustered statistics (seeds are not independent)

| Model | curved rate [item-bootstrap 95% CI] | straight rate [CI] | difference [CI] | item permutation p (one-sided) | item majority Fisher p |
|---|---|---|---|---|---|
| LTX-Video 2B | 0.68 [0.54, 0.80] | 0.04 [0.00, 0.13] | 0.63 [0.48, 0.78] | 0.0001 | 17/24 vs 0/6, p = 0.003 |
| LTX-Video 13B | 0.86 [0.75, 0.95] | 0.50 [0.11, 0.89] | 0.36 [-0.03, 0.75] | 0.0183 | 20/24 vs 3/5, p = 0.269 |
| Wan 2.2 | 0.13 [0.00, 0.33] | 0.00 [0.00, 0.00] | 0.13 [0.00, 0.33] | 0.7688 | 2/15 vs 0/2, p = 0.772 |

## R2. Sensitivity to exclusions

| Model | strict (paper) curved / straight | lenient: no scene check | worst case: excluded curved = not curving, excluded straight = curving | worst-case Fisher p (clip level) |
|---|---|---|---|---|
| LTX-Video 2B | 81/120 (68%) / 1/24 (4%) | 91/133 (68%) / 2/30 (7%) | 81/144 (56%) / 13/36 (36%) | 0.024 |
| LTX-Video 13B | 54/63 (86%) / 5/10 (50%) | 58/67 (87%) / 5/11 (45%) | 54/72 (75%) / 13/18 (72%) | 0.51 |
| Wan 2.2 | 2/15 (13%) / 0/2 (0%) | 4/24 (17%) / 0/2 (0%) | 2/24 (8%) / 4/6 (67%) | 1 |

## R3. Sensitivity to the 5° threshold (strictly valid clips, keeps curving = bend > threshold)

| Model | 2.5°: curved / straight | 5°: curved / straight | 10°: curved / straight | 15°: curved / straight | 20°: curved / straight | 30°: curved / straight |
|---|---|---|---|---|---|---|
| LTX-Video 2B | 72% / 4% | 68% / 4% | 56% / 4% | 49% / 0% | 38% / 0% | 28% / 0% |
| LTX-Video 13B | 86% / 60% | 86% / 50% | 75% / 50% | 71% / 50% | 68% / 50% | 60% / 40% |
| Wan 2.2 | 13% / 0% | 13% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% |

## R4. Consistency across seeds and across model size

- LTX-Video 2B: 10/24 curved items have all valid samples agreeing; within-item agreement 0.70 vs chance 0.56 (Fleiss-type kappa 0.32).
- LTX-Video 13B: 16/22 curved items have all valid samples agreeing; within-item agreement 0.80 vs chance 0.76 (Fleiss-type kappa 0.20).
- Item rates of LTX 2B and 13B on the same curved items: Spearman rho = -0.14 (n = 24, p = 0.51).
- LTX-Video 2B by speed (curved tubes): 120 px/s 42/66 (64%), 200 px/s 39/54 (72%)
- LTX-Video 13B by speed (curved tubes): 120 px/s 27/32 (84%), 200 px/s 27/31 (87%)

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
