# Straight end section (LTX, prompt 'a metal tube', 3 seeds)

Each tube: the 270-degree arc of the v2 items, then L px of straight tube before the mouth (ball = 28 px). Mouth at
mid height, bending down (odd seeds) or up (even seeds), 120 and 200 px/s; 8 scenes x 3 seeds per L.
'toward' = keeps curving the way the arc turned (valid clips, after the tracker and the scene check).

## ltx13b_segment

| L (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|
| 0 | 21/21 | 0 | 0 | 3 |
| 28 | 17/17 | 0 | 0 | 7 |
| 56 | 6/7 | 1 | 0 | 17 |
| 112 | 10/15 | 2 | 3 | 9 |
| 168 | 5/14 | 8 | 1 | 10 |

Item-level trend (36 items with a valid clip): Spearman(L, share curving) = -0.64, one-sided permutation p = 0.0001 (L shuffled within speed x bend).

| L (px) | speed | arc still in the 33 input frames (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|---|
| 0 | 120 | 165 | 10/10 | 0 | 0 | 2 |
| 0 | 200 | 275 | 11/11 | 0 | 0 | 1 |
| 28 | 120 | 137 | 10/10 | 0 | 0 | 2 |
| 28 | 200 | 247 | 7/7 | 0 | 0 | 5 |
| 56 | 120 | 109 | 4/5 | 1 | 0 | 7 |
| 56 | 200 | 219 | 2/2 | 0 | 0 | 10 |
| 112 | 120 | 53 | 5/8 | 2 | 1 | 4 |
| 112 | 200 | 163 | 5/7 | 0 | 2 | 5 |
| 168 | 120 | 0 | 1/8 | 7 | 0 | 4 |
| 168 | 200 | 107 | 4/6 | 1 | 1 | 6 |

| L (px) | bend | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|
| 0 | down | 9/9 | 0 | 0 | 3 |
| 0 | up | 12/12 | 0 | 0 | 0 |
| 28 | down | 12/12 | 0 | 0 | 0 |
| 28 | up | 5/5 | 0 | 0 | 7 |
| 56 | down | 4/5 | 1 | 0 | 7 |
| 56 | up | 2/2 | 0 | 0 | 10 |
| 112 | down | 2/7 | 2 | 3 | 5 |
| 112 | up | 8/8 | 0 | 0 | 4 |
| 168 | down | 2/7 | 4 | 1 | 5 |
| 168 | up | 3/7 | 4 | 0 | 5 |

Excluded, by reason: invalid_degraded 6, invalid_lost 8, invalid_scene 5, invalid_stopped 27

## ltx2b_segment

| L (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|
| 0 | 13/21 | 0 | 8 | 3 |
| 28 | 13/17 | 3 | 1 | 7 |
| 56 | 15/20 | 1 | 4 | 4 |
| 112 | 7/15 | 7 | 1 | 9 |
| 168 | 3/17 | 11 | 3 | 7 |

Item-level trend (39 items with a valid clip): Spearman(L, share curving) = -0.40, one-sided permutation p = 0.0007 (L shuffled within speed x bend).

| L (px) | speed | arc still in the 33 input frames (px) | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|---|
| 0 | 120 | 165 | 6/11 | 0 | 5 | 1 |
| 0 | 200 | 275 | 7/10 | 0 | 3 | 2 |
| 28 | 120 | 137 | 5/8 | 2 | 1 | 4 |
| 28 | 200 | 247 | 8/9 | 1 | 0 | 3 |
| 56 | 120 | 109 | 7/10 | 1 | 2 | 2 |
| 56 | 200 | 219 | 8/10 | 0 | 2 | 2 |
| 112 | 120 | 53 | 3/8 | 5 | 0 | 4 |
| 112 | 200 | 163 | 4/7 | 2 | 1 | 5 |
| 168 | 120 | 0 | 0/9 | 8 | 1 | 3 |
| 168 | 200 | 107 | 3/8 | 3 | 2 | 4 |

| L (px) | bend | toward / valid | straight | opposite | excluded |
|---|---|---|---|---|---|
| 0 | down | 10/10 | 0 | 0 | 2 |
| 0 | up | 3/11 | 0 | 8 | 1 |
| 28 | down | 8/8 | 0 | 0 | 4 |
| 28 | up | 5/9 | 3 | 1 | 3 |
| 56 | down | 10/10 | 0 | 0 | 2 |
| 56 | up | 5/10 | 1 | 4 | 2 |
| 112 | down | 6/8 | 2 | 0 | 4 |
| 112 | up | 1/7 | 5 | 1 | 5 |
| 168 | down | 3/8 | 4 | 1 | 4 |
| 168 | up | 0/9 | 7 | 2 | 3 |

Excluded, by reason: invalid_degraded 7, invalid_scene 17, invalid_stopped 6

