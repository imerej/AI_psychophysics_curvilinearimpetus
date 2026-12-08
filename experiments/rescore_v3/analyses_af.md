# Analyses A-F (rescoring v3)

## A. Degenerate outputs against valid ones

Invalid = at least one exclusion flag. All saved LTX clips (n = 2442).
- ltx2b main: invalid curved 32/144 (22%), straight 16/36 (44%); two-sided Fisher p = 0.011
- ltx2b follow-up: invalid curved 234/888 (26%), straight 57/198 (29%); two-sided Fisher p = 0.48
    curved items (pooled sets): Spearman(invalid share, deviation rate) rho = 0.17, p = 0.073, n = 119 items; deviation rate in items with few exclusions 0.54, in items with many 0.65
    invalid curved clips with a direction score: toward 107, tangent 22, opposite 30 (valid: toward 331, tangent 120, opposite 109)
- ltx13b main: invalid curved 9/72 (12%), straight 10/18 (56%); two-sided Fisher p = 0.00029
- ltx13b follow-up: invalid curved 161/888 (18%), straight 103/198 (52%); two-sided Fisher p = 2.9e-21
    curved items (pooled sets): Spearman(invalid share, deviation rate) rho = -0.27, p = 0.0026, n = 119 items; deviation rate in items with few exclusions 0.93, in items with many 0.82
    invalid curved clips with a direction score: toward 60, tangent 6, opposite 16 (valid: toward 449, tangent 21, opposite 24)

## B. Image direction ('gravity')

- ltx2b: follows bends down the image 172/211 (82%), up 84/237 (35%); ratio 2.30, difference +46 points
    curved-tube deviations going down / up the image: 252 / 99
    straight-tube deviations going down / up the image: 4 / 2 of 130 valid
    120 px/s: down 87/113 (77%), up 25/131 (19%)
    200 px/s: down 85/98 (87%), up 59/106 (56%)
- ltx13b: follows bends down the image 199/236 (84%), up 250/258 (97%); ratio 0.87, difference -13 points
    curved-tube deviations going down / up the image: 201 / 272
    straight-tube deviations going down / up the image: 3 / 40 of 96 valid
    120 px/s: down 107/124 (86%), up 138/139 (99%)
    200 px/s: down 92/112 (82%), up 112/119 (94%)

## C. Categories of degenerate outputs (all saved LTX clips; a clip can carry several flags)

| Model | Attempts | Invalid | Lost | Degraded | Scene | Stop | Reverse | Stop only | Reverse only | Scene only | Degraded only | Two or more |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ltx2b | 1266 | 339 | 3 | 56 | 119 | 91 | 135 | 64 | 95 | 86 | 35 | 59 |
| ltx13b | 1176 | 283 | 12 | 36 | 47 | 82 | 158 | 53 | 110 | 37 | 29 | 51 |

Every flag combination:

model                   ltx13b  ltx2b
flags                                
reverse                    110     95
stop                        53     64
scene                       37     86
degraded                    29     35
stop+reverse                27     16
scene+reverse                8     11
lost+reverse                 7      2
degraded+reverse             5      5
lost                         3      0
degraded+scene               1     11
lost+stop                    1      0
scene+stop+reverse           1      3
lost+degraded                1      0
lost+degraded+reverse        0      1
degraded+stop                0      2
degraded+scene+reverse       0      2
scene+stop                   0      6

## D. Speed: forward motion just after release, and path curvature

- ltx2b 120 px/s: speed in the first 6 output frames / input speed, median 1.02 (IQR 0.94-1.13); whole clip 1.00; stop flag 42/633 (7%)
- ltx2b 200 px/s: speed in the first 6 output frames / input speed, median 0.97 (IQR 0.89-1.08); whole clip 0.92; stop flag 49/633 (8%)
    early speed ratio 120 vs 200: Mann-Whitney p = 1.3e-12
- ltx13b 120 px/s: speed in the first 6 output frames / input speed, median 1.04 (IQR 0.96-1.13); whole clip 0.94; stop flag 35/588 (6%)
- ltx13b 200 px/s: speed in the first 6 output frames / input speed, median 0.96 (IQR 0.87-1.07); whole clip 0.88; stop flag 47/588 (8%)
    early speed ratio 120 vs 200: Mann-Whitney p = 9.8e-17
- ltx2b: median turning after release (deg, + toward the bend) 10 at 120 px/s vs 74 at 200 px/s (Mann-Whitney p = 4.9e-19); turning > 330 deg: 0/244 vs 41/204
    c90: 0 vs 26
    c180: 0 vs 40
    c270: 17 vs 221
    spiral: 22 vs 262
- ltx13b: median turning after release (deg, + toward the bend) 179 at 120 px/s vs 275 at 200 px/s (Mann-Whitney p = 7.6e-14); turning > 330 deg: 0/263 vs 91/231
    c90: 47 vs 74
    c180: 80 vs 177
    c270: 195 vs 338
    spiral: 193 vs 368

## E. Speed conservation (figure figS6_speed)

- ltx2b 120 px/s curved: median speed ratio at 0.25 s 1.07, 1 s 1.03, 1.9 s 1.00 (n = 471)
- ltx2b 120 px/s straight: median speed ratio at 0.25 s 0.99, 1 s 0.83, 1.9 s 0.59 (n = 106)
- ltx2b 200 px/s curved: median speed ratio at 0.25 s 0.94, 1 s 0.87, 1.9 s 0.85 (n = 437)
- ltx2b 200 px/s straight: median speed ratio at 0.25 s 0.95, 1 s 0.36, 1.9 s 0.14 (n = 88)
- ltx13b 120 px/s curved: median speed ratio at 0.25 s 1.03, 1 s 0.85, 1.9 s 1.03 (n = 460)
- ltx13b 120 px/s straight: median speed ratio at 0.25 s 0.99, 1 s 0.79, 1.9 s 0.56 (n = 97)
- ltx13b 200 px/s curved: median speed ratio at 0.25 s 0.88, 1 s 0.88, 1.9 s 0.95 (n = 437)
- ltx13b 200 px/s straight: median speed ratio at 0.25 s 0.90, 1 s 0.40, 1.9 s 0.46 (n = 89)
Green line: speed conserved (the true ball). Clips flagged degraded, lost or scene are left out; stop and reverse are kept.

## F. Colour degradation and the varied parameters

- ltx2b: yellow (stripe) share of the ball pixels, input frame median 0.22, last frame 0.32; stripe lost (share < 0.03 at the end) in 0/1266 (0%); ball size at release median 0.99 of the input
- ltx13b: yellow (stripe) share of the ball pixels, input frame median 0.22, last frame 0.30; stripe lost (share < 0.03 at the end) in 0/1176 (0%); ball size at release median 0.95 of the input

Flag rates (%) by parameter (all saved LTX clips):

| Parameter | Level | n | lost | degraded | scene | stop | reverse | stripe lost | any |
|---|---|---|---|---|---|---|---|---|---|
| model | ltx13b | 1176 | 1 | 3 | 4 | 7 | 13 | 0 | 24 |
| model | ltx2b | 1266 | 0 | 4 | 9 | 7 | 11 | 0 | 27 |
|  | scene differs by model: chi2 p = 2e-07 | | | | | | | | |
| tube shape | 270° + straight end | 480 | 2 | 4 | 9 | 6 | 20 | 0 | 33 |
| tube shape | c180 | 288 | 0 | 3 | 6 | 3 | 8 | 0 | 16 |
| tube shape | c270 | 468 | 0 | 2 | 5 | 3 | 7 | 0 | 16 |
| tube shape | c90 | 288 | 0 | 1 | 7 | 9 | 6 | 0 | 19 |
| tube shape | spiral | 468 | 0 | 4 | 4 | 6 | 11 | 0 | 22 |
| tube shape | straight | 450 | 1 | 7 | 10 | 15 | 17 | 0 | 41 |
|  | lost differs by tube shape: chi2 p = 2e-05 | | | | | | | | |
|  | degraded differs by tube shape: chi2 p = 0.0002 | | | | | | | | |
|  | stop differs by tube shape: chi2 p = 2e-11 | | | | | | | | |
|  | reverse differs by tube shape: chi2 p = 4e-13 | | | | | | | | |
| speed (px/s) | 120 | 1221 | 0 | 1 | 6 | 6 | 9 | 0 | 19 |
| speed (px/s) | 200 | 1221 | 1 | 6 | 8 | 8 | 15 | 0 | 32 |
|  | degraded differs by speed (px/s): chi2 p = 1e-09 | | | | | | | | |
|  | reverse differs by speed (px/s): chi2 p = 1e-06 | | | | | | | | |
| scene set | matched | 360 | 0 | 3 | 6 | 6 | 8 | 0 | 19 |
| scene set | mirror | 432 | 0 | 5 | 6 | 7 | 12 | 0 | 25 |
| scene set | original | 810 | 0 | 4 | 7 | 8 | 10 | 0 | 25 |
| scene set | rotated | 360 | 0 | 2 | 6 | 8 | 12 | 0 | 24 |
| scene set | segment | 480 | 2 | 4 | 9 | 6 | 20 | 0 | 33 |
|  | lost differs by scene set: chi2 p = 1e-05 | | | | | | | | |
|  | reverse differs by scene set: chi2 p = 3e-08 | | | | | | | | |
| prompt | A | 1710 | 0 | 4 | 7 | 7 | 10 | 0 | 24 |
| prompt | B | 732 | 2 | 4 | 7 | 6 | 16 | 0 | 29 |
|  | lost differs by prompt: chi2 p = 0.0007 | | | | | | | | |
|  | reverse differs by prompt: chi2 p = 0.0001 | | | | | | | | |
