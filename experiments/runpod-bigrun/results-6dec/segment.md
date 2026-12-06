# Straight end section (LTX, prompt 'a metal tube', 3 seeds)

Each tube: the 270-degree arc of the v2 items, then L px of straight tube before the mouth (ball = 28 px). Mouth at
mid height, bending down (odd seeds) or up (even seeds), 120 and 200 px/s; 8 scenes x 3 seeds per L.
'toward' = keeps curving the way the arc turned (valid clips, after the tracker and the scene check).

## ltx13b

| L (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|
| 0 | 42/44 | 1 | 1 | 4 |
| 28 | 32/32 | 0 | 0 | 16 |
| 56 | 13/14 | 1 | 0 | 34 |
| 112 | 17/32 | 6 | 9 | 16 |
| 168 | 10/34 | 19 | 5 | 14 |

Item-level trend (39 items with a valid clip): Spearman(L, share curving) = -0.66, one-sided permutation p = 0.0000 (L shuffled within speed x bend).

| L (px) | speed | arc still in the 33 input frames (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|---|
| 0 | 120 | 165 | 20/22 | 1 | 1 | 2 |
| 0 | 200 | 275 | 22/22 | 0 | 0 | 2 |
| 28 | 120 | 137 | 16/16 | 0 | 0 | 8 |
| 28 | 200 | 247 | 16/16 | 0 | 0 | 8 |
| 56 | 120 | 109 | 9/10 | 1 | 0 | 14 |
| 56 | 200 | 219 | 4/4 | 0 | 0 | 20 |
| 112 | 120 | 53 | 9/18 | 6 | 3 | 6 |
| 112 | 200 | 163 | 8/14 | 0 | 6 | 10 |
| 168 | 120 | 0 | 2/18 | 16 | 0 | 6 |
| 168 | 200 | 107 | 8/16 | 3 | 5 | 8 |

| L (px) | bend | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|
| 0 | down | 19/21 | 1 | 1 | 3 |
| 0 | up | 23/23 | 0 | 0 | 1 |
| 28 | down | 24/24 | 0 | 0 | 0 |
| 28 | up | 8/8 | 0 | 0 | 16 |
| 56 | down | 9/10 | 1 | 0 | 14 |
| 56 | up | 4/4 | 0 | 0 | 20 |
| 112 | down | 4/16 | 3 | 9 | 8 |
| 112 | up | 13/16 | 3 | 0 | 8 |
| 168 | down | 3/17 | 10 | 4 | 7 |
| 168 | up | 7/17 | 9 | 1 | 7 |

Excluded, by reason: invalid_degraded 7, invalid_lost 9, invalid_scene 9, invalid_stopped 59

## ltx2b

| L (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|
| 0 | 28/43 | 1 | 14 | 5 |
| 28 | 23/32 | 4 | 5 | 16 |
| 56 | 27/38 | 3 | 8 | 10 |
| 112 | 15/33 | 16 | 2 | 15 |
| 168 | 3/35 | 26 | 6 | 13 |

Item-level trend (40 items with a valid clip): Spearman(L, share curving) = -0.48, one-sided permutation p = 0.0000 (L shuffled within speed x bend).

| L (px) | speed | arc still in the 33 input frames (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|---|
| 0 | 120 | 165 | 12/22 | 1 | 9 | 2 |
| 0 | 200 | 275 | 16/21 | 0 | 5 | 3 |
| 28 | 120 | 137 | 9/16 | 2 | 5 | 8 |
| 28 | 200 | 247 | 14/16 | 2 | 0 | 8 |
| 56 | 120 | 109 | 13/19 | 2 | 4 | 5 |
| 56 | 200 | 219 | 14/19 | 1 | 4 | 5 |
| 112 | 120 | 53 | 7/19 | 11 | 1 | 5 |
| 112 | 200 | 163 | 8/14 | 5 | 1 | 10 |
| 168 | 120 | 0 | 0/19 | 18 | 1 | 5 |
| 168 | 200 | 107 | 3/16 | 8 | 5 | 8 |

| L (px) | bend | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|
| 0 | down | 21/22 | 1 | 0 | 2 |
| 0 | up | 7/21 | 0 | 14 | 3 |
| 28 | down | 17/17 | 0 | 0 | 7 |
| 28 | up | 6/15 | 4 | 5 | 9 |
| 56 | down | 20/21 | 0 | 1 | 3 |
| 56 | up | 7/17 | 3 | 7 | 7 |
| 112 | down | 13/16 | 3 | 0 | 8 |
| 112 | up | 2/17 | 13 | 2 | 7 |
| 168 | down | 3/17 | 12 | 2 | 7 |
| 168 | up | 0/18 | 14 | 4 | 6 |

Excluded, by reason: invalid_degraded 13, invalid_lost 1, invalid_scene 31, invalid_stopped 14

