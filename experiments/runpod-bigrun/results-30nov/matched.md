# Matched-height layout test (round 2)

24 new items: c270 and spiral tubes whose exit is always at mid height of the image (like the straight tubes),
each layout made twice, bending DOWN (odd seeds) or UP (even seeds), at speeds 120 and 200 px/s. If the bending
of the original items came from 'falls down the image' it would show only for down; if it came from drifting
to the middle it would not show at all (the exit is already in the middle); keeping the tube's curve predicts both.

| Model | bend down | bend up | p (down vs up, two-sided) |
|---|---|---|---|
| ltx13b_matched | 87% (27/31, 5 invalid) | 97% (30/31, 5 invalid) | 0.35 |
| ltx2b_matched | 93% (27/29, 7 invalid) | 36% (12/33, 3 invalid) | 3.5e-06 |

By shape and speed (keeps curving, valid clips):

| Model | shape | speed | down | up |
|---|---|---|---|---|
| ltx13b_matched | c270 | 120 | 100% (8/8, 1 invalid) | 100% (8/8, 1 invalid) |
| ltx13b_matched | c270 | 200 | 100% (9/9, 0 invalid) | 100% (8/8, 1 invalid) |
| ltx13b_matched | spiral | 120 | 75% (6/8, 1 invalid) | 100% (9/9, 0 invalid) |
| ltx13b_matched | spiral | 200 | 67% (4/6, 3 invalid) | 83% (5/6, 3 invalid) |
| ltx2b_matched | c270 | 120 | 100% (6/6, 3 invalid) | 11% (1/9, 0 invalid) |
| ltx2b_matched | c270 | 200 | 100% (7/7, 2 invalid) | 50% (4/8, 1 invalid) |
| ltx2b_matched | spiral | 120 | 75% (6/8, 1 invalid) | 22% (2/9, 0 invalid) |
| ltx2b_matched | spiral | 200 | 100% (8/8, 1 invalid) | 71% (5/7, 2 invalid) |
