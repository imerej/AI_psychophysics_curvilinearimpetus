# Reanalysis 2 (review of 29 Nov 2026)

## R7. Outcome of every attempt (mutually exclusive)

Valid: toward the bend (> +5°), tangent-aligned (±5°), opposite side (< −5°). Invalid: generated-scene failures (scene changed or second ball; ball stopped) and tracking/quality failures (degraded, lost).

| Model | Tubes | Attempts | Toward bend | Tangent | Opposite | Scene changed | Stopped | Degraded | Lost |
|---|---|---|---|---|---|---|---|---|---|
| LTX-Video 2B | curved | 144 | 81 | 23 | 16 | 13 | 7 | 3 | 1 |
| LTX-Video 2B | straight | 36 | 1 | 23 | 0 | 6 | 2 | 4 | 0 |
| LTX-Video 13B | curved | 72 | 54 | 4 | 5 | 4 | 4 | 1 | 0 |
| LTX-Video 13B | straight | 18 | 2 | 5 | 3 | 1 | 6 | 1 | 0 |
| Wan 2.2 | curved | 24 | 2 | 8 | 5 | 9 | 0 | 0 | 0 |
| Wan 2.2 | straight | 6 | 0 | 2 | 0 | 0 | 0 | 0 | 4 |

## R8. Exclusion bounds with the item as the unit

Item rule (as in the primary test): an item counts as an event item when more than half of its valid clips are events; ties count as non-events; an item with no valid clip is left out. Adverse bound: every invalid curved attempt becomes a non-event and every invalid straight attempt becomes an event, so every item enters.

| Model | primary: curved / straight event items, p | adverse bound: curved / straight, p | items left out of the primary test |
|---|---|---|---|
| LTX-Video 2B | 17/24 vs 0/6, p = 0.00289 | 12/24 vs 1/6, p = 0.156 | none |
| LTX-Video 13B | 20/24 vs 1/5, p = 0.0128 | 18/24 vs 3/6, p = 0.237 | straight_v200_s2 |
| Wan 2.2 | 2/15 vs 0/2, p = 0.772 | 2/24 vs 4/6, p = 1 | c180_v120_s1, c180_v200_s1, c270_v120_s1, c270_v120_s3, c270_v200_s1, spiral_v120_s1, spiral_v120_s3, spiral_v200_s1, spiral_v200_s3, straight_v120_s2, straight_v120_s3, straight_v200_s2, straight_v200_s3 |

## R9. Equal-weight contrast inside the six layout × speed blocks

Each block holds the same layout and speed in all five shapes. Estimand: the mean over blocks of (mean event rate of the block's curved items − event rate of its straight item), each item weighted equally, rates among valid clips. Exact test: under the null that shape does not matter inside a block, which of the block's five items is the straight one is exchangeable; all 5^6 relabellings are enumerated (one-sided). Blocks whose straight item has no valid clip are dropped, and so are items with no valid clip.

| Model | blocks used | per-block contrasts | mean contrast | exact within-block p |
|---|---|---|---|---|
| LTX-Video 2B | 6 | +0.89, +0.25, +0.80, +0.65, +0.42, +0.94 | +0.657 | 0.0001 (of 15625) |
| LTX-Video 13B | 5 | +0.79, +0.00, +0.75, +0.83, +0.83 | +0.642 | 0.0016 (of 3125) |
| Wan 2.2 | 2 | +0.00, +0.00 | +0.000 | 1.0000 (of 4) |

## R10. What the original score measures in the generated paths

Valid clips only. Paths resampled at 20 equal arc-length steps after the tube mouth; release heading = mean heading of the first fifth, late heading = mean of the last fifth, accumulated turning = late − release (unwrapped, so loops count in full); + = towards the bend. Geometry classes use 10° of turning and 5° of release error.

| Model | Tubes | Original 'toward bend' clips | of which curving toward bend | straight, aimed toward bend | other | median release error | median turning | decaying (|late| < |early| turning) |
|---|---|---|---|---|---|---|---|---|
| LTX-Video 2B | curved | 81/120 | 76 | 2 | 3 | 5.1° | 39.2° | 37/76 |
| LTX-Video 2B | straight | 1/24 | 0 | 0 | 1 | -1.4° | 2.1° | 0/0 |
| LTX-Video 13B | curved | 54/63 | 50 | 0 | 4 | 12.4° | 136.2° | 32/50 |
| LTX-Video 13B | straight | 2/10 | 1 | 0 | 1 | 17.0° | -32.6° | 0/1 |
| Wan 2.2 | curved | 2/15 | 0 | 2 | 0 | 12.9° | -9.3° | 0/0 |
| Wan 2.2 | straight | 0/2 | 0 | 0 | 0 | –° | –° | 0/0 |

All valid clips by geometry class (curving toward / straight aimed toward / tangent / straight aimed outward / curving outward):

- LTX-Video 2B, curved: 93 / 3 / 8 / 14 / 2
- LTX-Video 2B, straight: 2 / 0 / 20 / 0 / 2
- LTX-Video 13B, curved: 52 / 0 / 4 / 2 / 5
- LTX-Video 13B, straight: 2 / 0 / 3 / 0 / 5
- Wan 2.2, curved: 3 / 2 / 6 / 0 / 4
- Wan 2.2, straight: 0 / 0 / 2 / 0 / 0

The primary item test repeated with 'curving toward the bend' (geometry) as the event:

- LTX-Video 2B: clips 93/120 curved vs 2/24 straight; items 20/24 vs 0/6, one-sided Fisher p = 0.000354
- LTX-Video 13B: clips 52/63 curved vs 2/10 straight; items 20/24 vs 1/5, one-sided Fisher p = 0.0128
- Wan 2.2: clips 3/15 curved vs 0/2 straight; items 3/15 vs 0/2, one-sided Fisher p = 0.669

## R11. Both scores on synthetic tracks of known geometry

40 points 8 px apart after the mouth (about the generated step), Gaussian position noise σ = 1 px unless stated, 200 draws per case. Original score: the label of `analyze.classify` (chord from the first point to the end of the far half). Geometry: the class from R10.

| Track | original: share 'toward bend' / tangent / opposite / invalid | geometry: most frequent class (share) | median chord angle | median turning |
|---|---|---|---|---|
| tangent | 0.00 / 1.00 / 0.00 / 0.00 | straight, tangent (1.00) | 0.1° | -0.0° |
| straight +10° | 1.00 / 0.00 / 0.00 / 0.00 | straight, aimed toward bend (1.00) | 10.0° | 0.1° |
| straight +20° | 1.00 / 0.00 / 0.00 / 0.00 | straight, aimed toward bend (1.00) | 20.0° | 0.1° |
| straight −15° | 0.00 / 0.00 / 1.00 / 0.00 | straight, aimed outward (1.00) | -15.0° | -0.1° |
| arc toward, R = 300 px | 1.00 / 0.00 / 0.00 / 0.00 | curving toward bend (1.00) | 30.9° | 47.1° |
| arc toward, R = 150 px | 1.00 / 0.00 / 0.00 / 0.00 | curving toward bend (1.00) | 61.7° | 93.8° |
| arc outward, R = 200 px | 0.00 / 0.00 / 1.00 / 0.00 | curving outward (1.00) | -46.4° | -70.4° |
| decaying curvature | 1.00 / 0.00 / 0.00 / 0.00 | curving toward bend (1.00) | 26.0° | 20.8° |
| loop (R = 45 px) | 0.00 / 0.00 / 0.00 / 1.00 | curving toward bend (1.00) | nan° | 289.0° |
| straight, then curving | 1.00 / 0.00 / 0.00 / 0.00 | curving toward bend (1.00) | 14.7° | 47.6° |
| stops after 4 frames | 0.00 / 0.00 / 0.00 / 1.00 | curving outward (0.52) | nan° | -37.0° |
| tangent + camera drift 0.5 px/frame | 0.00 / 1.00 / 0.00 / 0.00 | straight, tangent (0.92) | 3.5° | 0.2° |
| tangent, noise σ = 3 px | 0.00 / 1.00 / 0.00 / 0.00 | straight, tangent (0.79) | -0.0° | 0.3° |

## R12. Which explicit predictor is closest to each generated path?

Predictors from the pre-exit motion only (no parameter is fitted to generated outputs): tangent; constant curvature (the curvature of the last 6 positions inside the tube, continued); decaying curvature (the same curvature halving every 0.5 s of travel at the item's speed, fixed in advance). Each valid path after the mouth and each prediction are resampled at 30 equal arc-length steps over the path's own length; the distance is the mean point-to-point distance in pixels.

| Model | Tubes | valid paths | closest: tangent / constant curv. / decaying curv. | median distance to tangent / const. / decaying (px) |
|---|---|---|---|---|
| LTX-Video 2B | curved | 120 | 59 / 35 / 26 | 45.4 / 76.8 / 61.8 |
| LTX-Video 2B | straight | 24 | 24 / 0 / 0 | 0.8 / 0.8 / 0.8 |
| LTX-Video 13B | curved | 63 | 15 / 42 / 6 | 99.7 / 55.2 / 67.8 |
| LTX-Video 13B | straight | 10 | 10 / 0 / 0 | 55.1 / 55.1 / 55.1 |
| Wan 2.2 | curved | 15 | 15 / 0 / 0 | 10.0 / 70.5 / 56.8 |
| Wan 2.2 | straight | 2 | 2 / 0 / 0 | 1.0 / 1.0 / 1.0 |

By curved shape (closest predictor, tangent / constant / decaying):

- LTX-Video 2B: c180 17/2/11; c270 15/13/3; c90 14/8/10; spiral 13/12/2
- LTX-Video 13B: c180 6/8/3; c270 0/16/0; c90 6/6/3; spiral 3/12/0
- Wan 2.2: c180 4/0/0; c270 3/0/0; c90 6/0/0; spiral 2/0/0

## R13. Small VLMs: geometry choices against a letter-only response rule

Letter-only rule: the model picks letters with its own observed letter frequencies (per model and setting) and ignores the picture. Because the letters were reshuffled over ten versions of each item, this rule predicts a geometry distribution for every trial. Observed minus predicted, with a 95% interval from resampling items.

| Model | straight-tube trials: straight chosen, observed / letter-only | curved-tube errors toward the bend, observed / letter-only | curved-tube errors: observed − letter-only [95% CI] |
|---|---|---|---|
| SmolVLM2-2.2B-Instruct | 0.31 / 0.27 | 0.61 / 0.66 | -0.06 [-0.11, -0.01] |
| Qwen2.5-VL-3B-Instruct | 0.17 / 0.25 | 0.59 / 0.66 | -0.07 [-0.12, -0.01] |
| Qwen2.5-VL-7B-Instruct | 0.22 / 0.24 | 0.49 / 0.67 | -0.18 [-0.29, -0.08] |

## R14. V-JEPA 2: every calibration check, both token sets

Items (of 30) on which each manipulated future has higher prediction error than the true future.

| Model, view | freeze all / ball | vanish all / ball | reverse all / ball |
|---|---|---|---|
| ViT-L, crop12 | 30 / 21 | 0 / 0 | 22 / 4 |
| ViT-L, crop24 | 30 / 30 | 0 / 0 | 24 / 2 |
| ViT-L, whole | 30 / 12 | 0 / 3 | 27 / 5 |
| ViT-g, crop12 | 21 / 2 | 0 / 4 | 25 / 4 |
| ViT-g, crop24 | 30 / 2 | 0 / 0 | 29 / 0 |
| ViT-g, whole | 11 / 0 | 0 / 10 | 22 / 1 |
| ViT-g, whole6 | 9 / 0 | 0 / 16 | 23 / 1 |

## R15. Results by layout handedness

Handedness from the stimulus metadata: the side of the image (down = +y) to which the bending foil departs from the true path at the end of the clip. Layouts s1 and s3 bend down the image, s2 is their mirror and bends up. Event items use the primary rule.

| Model | Layouts | curved event items | curved clips toward / tangent / opposite | straight event items |
|---|---|---|---|---|
| LTX-Video 2B | s1+s3 (bend down) | 16/16 | 66 / 6 / 3 | 0/4 |
| LTX-Video 2B | s2 (bend up) | 1/8 | 15 / 17 / 13 | 0/2 |
| LTX-Video 13B | s1+s3 (bend down) | 12/16 | 32 / 4 / 5 | 0/4 |
| LTX-Video 13B | s2 (bend up) | 8/8 | 22 / 0 / 0 | 1/1 |
| Wan 2.2 | s1+s3 (bend down) | 0/7 | 0 / 6 / 1 | 0/2 |
| Wan 2.2 | s2 (bend up) | 2/8 | 2 / 2 / 4 | 0/0 |

- LTX-Video 2B: curved event items, bend down vs bend up, two-sided Fisher p = 2.3e-05; valid curved-clip rate down 0.88, up 0.333, equal-weight mean 0.607
- LTX-Video 13B: curved event items, bend down vs bend up, two-sided Fisher p = 0.26; valid curved-clip rate down 0.78, up 1.0, equal-weight mean 0.89
- Wan 2.2: curved event items, bend down vs bend up, two-sided Fisher p = 0.47; valid curved-clip rate down 0.0, up 0.25, equal-weight mean 0.125

## R16. 'Stopped' outputs scored by the direction of their movement

A clip labelled stopped is rescored when its ball moves at least 30 px sideways (about one ball width) after the tube mouth: toward the bend (or, for the straight tube, the foil side) becomes an event, the other side opposite-side. Smaller movements stay excluded as stalls. Everything else is unchanged.

| Model | stopped: toward / opposite / stall (curved) | stopped: toward / opposite / stall (straight) | items: curved vs straight, one-sided p |
|---|---|---|---|
| LTX-Video 2B | 4 / 2 / 1 | 0 / 0 / 2 | 17/24 vs 0/6, p = 0.00289 |
| LTX-Video 13B | 4 / 0 / 0 | 2 / 0 / 4 | 21/24 vs 2/6, p = 0.0157 |
| Wan 2.2 | 0 / 0 / 0 | 0 / 0 / 0 | 2/15 vs 0/2, p = 0.772 |
