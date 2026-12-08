# Rescoring v3

## Main runs (old = v2 labels, new = v3)

- ltx2b: attempts 180; valid old 144, new 132
    old: curved 81/120 (68%), straight 1/24 (4%); items 17/24 vs 0/6, p=0.0029
    new: curved 75/112 (67%), straight 0/20 (0%); items 17/24 vs 0/6, p=0.0029
- ltx13b: attempts 90; valid old 73, new 71
    old: curved 54/63 (86%), straight 5/10 (50%); items 20/24 vs 3/5, p=0.27
    new: curved 56/63 (89%), straight 5/8 (62%); items 20/24 vs 3/5, p=0.27
- wan22: attempts 30; valid old 17, new 6
    old: curved 2/15 (13%), straight 0/2 (0%); items 2/15 vs 0/2, p=0.77
    new: curved 1/4 (25%), straight 0/2 (0%); items 1/4 vs 0/2, p=0.67
- cosmos2b: attempts 30; valid old 6, new 0
    old: curved 3/6 (50%), straight 0/0 (nan%); items 3/6 vs 0/0, p=1
    new: curved 0/0 (nan%), straight 0/0 (nan%); items 0/0 vs 0/0, p=1

## Exclusion flags, main runs (a clip can carry several flags)

| Model | Tubes | Attempts | valid | lost | degraded | scene | stop | reverse | >1 flag |
|---|---|---|---|---|---|---|---|---|---|
| ltx2b | curved | 144 | 112 | 1 | 4 | 13 | 9 | 8 | 3 |
| ltx2b | straight | 36 | 20 | 0 | 4 | 7 | 6 | 1 | 2 |
| ltx13b | curved | 72 | 63 | 0 | 1 | 2 | 3 | 3 | 0 |
| ltx13b | straight | 18 | 8 | 0 | 1 | 1 | 4 | 6 | 2 |
| wan22 | curved | 24 | 4 | 0 | 0 | 9 | 1 | 19 | 8 |
| wan22 | straight | 6 | 2 | 4 | 0 | 0 | 0 | 4 | 4 |
| cosmos2b | curved | 24 | 0 | 0 | 6 | 13 | 13 | 23 | 20 |
| cosmos2b | straight | 6 | 0 | 0 | 0 | 3 | 3 | 6 | 4 |

## Old exclusive category -> new flags (LTX main runs)

label_strict      invalid_degraded  invalid_degraded+scene  invalid_degraded+stop  invalid_lost+reverse  invalid_reverse  invalid_scene  invalid_stop  invalid_stop+reverse  valid
label_strict_v2                                                                                                                                                                   
invalid_degraded                 6                       3                      0                     0                0              0             0                     0      0
invalid_lost                     0                       0                      0                     1                0              0             0                     0      0
invalid_scene                    0                       0                      0                     0                0             19             0                     0      5
invalid_stopped                  0                       0                      1                     0                4              1             3                     2      8
valid                            0                       0                      0                     0               11              0            16                     0    190

## Pooled follow-up sets (original, mirrored, height-matched, rotated; prompt A)

- ltx13b: attempts 774, valid old 649 new 590
    old: curved 451/508 (89%), straight 65/141 (46%); items 106/119 vs 7/24, p=4.4e-09
    new: curved 449/494 (91%), straight 43/96 (45%); items 107/119 vs 9/24, p=1.3e-07
    flags: lost 3, degraded 22, scene 33, stop 61, reverse 98
- ltx2b: attempts 756, valid old 637 new 578
    old: curved 290/501 (58%), straight 11/136 (8%); items 68/120 vs 2/24, p=7e-06
    new: curved 256/448 (57%), straight 6/130 (5%); items 68/119 vs 0/24, p=2.3e-08
    flags: lost 0, degraded 31, scene 59, stop 51, reverse 69

## Straight end section (toward the arc's bend, by L)

- ltx13b label_strict_v2: L=0: 42/44, L=28: 32/32, L=56: 13/14, L=112: 17/32, L=168: 10/34
- ltx13b label_strict: L=0: 41/43, L=28: 48/48, L=56: 36/37, L=112: 12/20, L=168: 6/26
- ltx2b label_strict_v2: L=0: 28/43, L=28: 23/32, L=56: 27/38, L=112: 15/33, L=168: 3/35
- ltx2b label_strict: L=0: 20/31, L=28: 22/30, L=56: 25/30, L=112: 9/25, L=168: 2/31
