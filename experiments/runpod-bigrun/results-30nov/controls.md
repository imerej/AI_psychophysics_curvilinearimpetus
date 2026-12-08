# LTX prompt controls (round 2)

Keeps curving = share of valid clips (tracker + scene check) whose path bends the way the tube bent.
Curved = c90, c180, c270, spiral; straight = the straight-tube control. Fisher one-sided, curved > straight.

| Model / prompt | curved tubes | straight control | p |
|---|---|---|---|
| 13B, original prompt ('a curved metal tube' + direction) | 86% (54/63, 9 invalid) | 22% (2/9, 9 invalid) | 0.00022 |
| 13B, 'a metal tube' + direction | 86% (54/63, 9 invalid) | 11% (1/9, 9 invalid) | 1.6e-05 |
| 2B (this pod), original prompt | 64% (41/64, 8 invalid) | 0% (0/11, 7 invalid) | 5.8e-05 |

Original vs each control on the curved tubes (Fisher two-sided):
- 13B, 'a metal tube' + direction: p = 1

By layout (curved tubes): seeds 1 and 3 exit HIGH in the image and bend DOWN; seed 2 exits LOW and bends UP.

| Model / prompt | bend down, exit high | bend up, exit low |
|---|---|---|
| 13B, original prompt ('a curved metal tube' + direction) | 78% (32/41, 7 invalid) | 100% (22/22, 2 invalid) |
| 13B, 'a metal tube' + direction | 78% (32/41, 7 invalid) | 100% (22/22, 2 invalid) |
| 2B (this pod), original prompt | 83% (34/41, 7 invalid) | 30% (7/23, 1 invalid) |
