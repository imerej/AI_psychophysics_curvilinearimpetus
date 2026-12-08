import os, re, sys, shutil
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "edits_common.py")).read())
SRC = os.path.join(D, "..", "texbib", "paper.tex")
OUT = os.path.join(D, "tex")
tex = open(SRC).read()
HL = lambda s: r"\hl{" + s + "}"
LOG = []

def E(old, new):
    global tex
    if " & " in old: return ROW(old, new)
    LOG.append(("E", old, new))
    n = tex.count(old)
    assert n == 1, ("count", n, old[:90])
    tex = tex.replace(old, mark(old, new, HL))

def B(old, new):
    """replace old by new, highlighting all of new (rewritten sentence or block)"""
    global tex
    LOG.append(("E", old, new))
    n = tex.count(old)
    assert n == 1, ("count", n, old[:90])
    tex = tex.replace(old, HL(new))

def ROW(o, n):
    """table row: highlight the cells that changed"""
    global tex
    LOG.append(("ROW", o, n))
    assert tex.count(o) == 1, ("row", o[:80])
    sp = lambda x: re.split(r"(\s*&\s*|\s*\\\\\s*$)", x)
    oc, nc = sp(o), sp(n)
    assert len(oc) == len(nc), (o, n)
    out = []
    for a, b in zip(oc, nc):
        if a == b or not b.strip() or "&" in b or "\\\\" in b: out.append(b)
        else: out.append(mark(a, b, HL))
    tex = tex.replace(o, "".join(out))

def INS_AFTER(anchor, block):
    global tex
    LOG.append(("INS", anchor, block))
    assert tex.count(anchor) == 1, ("anchor", anchor[:80])
    tex = tex.replace(anchor, anchor + block)

# ---------- preamble ----------
INS_AFTER(r"\usepackage{xcolor}", "\n\\usepackage[normalem]{ulem}\n"
          r"\DeclareRobustCommand\hl{\bgroup\markoverwith{\textcolor{yellow}{\rule[-.6ex]{2pt}{2.6ex}}}\ULon}% yellow: changes of this revision")

# ---------- abstract ----------
E(r"did so in 68\% and 86\% of valid curved-tube outputs, against 4\% (1/24) and 50\% (5/10) after a straight tube",
  r"did so in 67\% and 89\% of valid curved-tube outputs, against 0\% (0/20) and 62\% (5/8) after a straight tube")
E(r"(46\% of 141 straight-tube outputs for 13B", r"(45\% of 96 straight-tube outputs for 13B")

# ---------- 3.1 ----------
E(r"main-run count (81/120 valid curved-tube outputs) and the pooled count on the same 24 curved scenes (77/129) differ",
  r"main-run count (75/112 valid curved-tube outputs) and the pooled count on the same 24 curved scenes (73/119) differ")

# ---------- 3.2 ----------
E(r"A colour tracker followed the ball from its last input position",
  r"A colour tracker, which accepts red, orange and yellow pixels because the ball is striped, followed the ball from its last input position")
B(r"Automated filters exclude insufficient retained points (fewer than four; lost), insufficient forward travel (stopped), degraded tracking or appearance, or a changed scene, applied in that order, so that each attempt receives one label (Table~\ref{tab:8}). The forward threshold is \(30\frac{W}{480}\) pixels for output width \(W\): 48 pixels at width 768. Quality thresholds concern ball area (40--250\% of the rendered reference)",
  r"Automated filters flag insufficient retained points (fewer than four; lost), a stopped ball (smoothed speed below 0.2 of the input speed for six consecutive frames while the ball is on screen; stop), a turn-around or sharp turn (two successive two-frame displacements of the moving ball differ in direction by more than 75°, the first being its last velocity in the input, away from the frame edges; reverse), degraded tracking or appearance, or a changed scene. Every flag that triggers is recorded, with no order of priority, and an attempt with any flag is invalid (Table~\ref{tab:8}); a smooth loop is not flagged. Quality thresholds concern ball area (40--250\% of the ball in the last input frame)")

# ---------- 3.3 ----------
E(r"Ties were non-events (one curved item each for LTX 2B and 13B)", r"Ties were non-events (two curved items each for LTX 2B and 13B)")
E(r"compared curvature orientations (layout handedness) and re-examined stopped tracks; the last two were added after inspecting the outputs and are exploratory.",
  r"compared curvature orientations (layout handedness); this check was added after inspecting the outputs and is exploratory.")

# ---------- 4.1 ----------
E(r"LTX-Video 2B deviated toward the bend in 81/120 valid curved-tube samples (68\%) and deviated in either direction in 1/24 straight-control samples (4\%;",
  r"LTX-Video 2B deviated toward the bend in 75/112 valid curved-tube samples (67\%) and deviated in either direction in 0/20 straight-control samples (0\%;")
E(r"The other 39 valid curved-tube outputs comprised 23 tangent-aligned and 16 opposite-side samples. Event rates ranged from 59\% on the spiral to 77\% on the 270° arc, and were similar at the two speeds (64\% and 72\%).",
  r"The other 37 valid curved-tube outputs comprised 23 tangent-aligned and 14 opposite-side samples. Event rates ranged from 62\% on the 90° arc to 76\% on the 270° arc, and were 60\% at 120~px/s and 75\% at 200~px/s.")
E(r"deviated toward the bend in 54/63 valid curved-tube samples (86\%) and deviated in either direction in 5/10 straight-control samples (50\%; 2 toward the reference-path side, 3 away)",
  r"deviated toward the bend in 56/63 valid curved-tube samples (89\%) and deviated in either direction in 5/8 straight-control samples (62\%; 3 toward the reference-path side, 2 away)")
E(r"69° on the spiral, against 9--28° for the 2B model", r"68° on the spiral, against 11--28° for the 2B model")
E(r"the curved-minus-straight differences were 63 and 36 points.", r"the curved-minus-straight differences were 67 and 26 points.")
E(r"(block contrasts \(+ 0.25\) to \(+ 0.94\); mean \(+ 0.66\); exact within-block \(p = .0001\))",
  r"(block contrasts \(+ 0.17\) to \(+ 0.94\); mean \(+ 0.69\); exact within-block \(p = .0002\))")
E(r"three showed a positive contrast, one none and one a negative contrast (mean \(+ 0.31\); \(p = .053\))",
  r"two showed a positive contrast, two none and one a negative contrast (mean \(+ 0.30\); \(p = .064\))")
E(r"only ten straight outputs were valid", r"only eight straight outputs were valid")
E(r"LTX 13B deviated in 65 of 141 valid straight outputs (46\%), 31 of them toward the reference-path side and 34 away from it, while its curved-tube outputs deviated toward the bend in 334 of 382 (87\%). LTX 2B deviated in only 11 of 136 straight outputs (8\%). With 15 samples per original straight scene, 25 of 62 valid 13B straight outputs (40\%) deviated, and the item-level contrast on the original scenes was 21/24 curved against 1/6 straight event items (p = .002).",
  r"LTX 13B deviated in 43 of 96 valid straight outputs (45\%), 18 of them toward the reference-path side and 25 away from it, while its curved-tube outputs deviated toward the bend in 332 of 368 (90\%). LTX 2B deviated in only 6 of 130 straight outputs (5\%). With 15 samples per original straight scene, 18 of 44 valid 13B straight outputs (41\%) deviated, and the item-level contrast on the original scenes was 22/24 curved against 1/6 straight event items (p = .0008).")
# Table 2
E(r"LTX-Video 2B (6) & 1/24 & 20/32 & 21/30 & 24/31 & 16/27 &", r"LTX-Video 2B (6) & 0/20 & 18/29 & 19/28 & 19/25 & 19/30 &")
E(r"LTX-Video 13B (3) & 5/10 & 10/15 & 14/17 & 16/16 & 14/15 &", r"LTX-Video 13B (3) & 5/8 & 11/15 & 15/18 & 16/16 & 14/14 &")

# ---------- 4.2 speed ----------
E(r"243/267 valid curved-tube outputs at 120~px/s (91\%) and 208/241 at 200~px/s (86\%; scene-level bootstrap difference −5 points {[}−12, +2{]})",
  r"245/263 valid curved-tube outputs at 120~px/s (93\%) and 204/231 at 200~px/s (88\%; scene-level bootstrap difference −5 points {[}−11, +1{]})")
E(r"126/265 (48\%) at 120~px/s against 164/236 (69\%) at 200~px/s (+22 points {[}+9, +34{]})",
  r"112/244 (46\%) at 120~px/s against 144/204 (71\%) at 200~px/s (+25 points {[}+12, +37{]})")
E(r"(median early--late heading change about 20° on the 270° arc", r"(median early--late heading change about 10° on the 270° arc")
E(r"Straight-tube deviations in either direction were similar at the two speeds for 13B (38/75 and 27/66) and rare for 2B (3/73 and 8/63).",
  r"Straight-tube deviations in either direction were less frequent at the faster speed for 13B (29/57 and 14/39) and rare for 2B (3/73 and 3/57).")
# mirrored / rotated
E(r"giving 48--62 valid straight-control outputs", r"giving 29--55 valid straight-control outputs")
E(r"were followed in 63/83 (original) and 33/40 (mirrored) valid outputs, tubes bending up in 14/46 and 31/87. The rotated scenes showed the same pattern (bending down 46/59, bending up 29/65).",
  r"were followed in 58/75 (original) and 30/34 (mirrored) valid outputs, tubes bending up in 15/44 and 30/82. The rotated scenes showed the same pattern (bending down 42/54, bending up 21/53).")
E(r"it followed upward bends almost always (43/44, 89/91) and downward bends less often (63/81, 35/44), and 46 of its 53 deviating straight-control outputs went up the image. Its rotated scenes showed the same, weaker asymmetry (bending up 57/63, bending down 47/59), and 10 of its 12 deviating",
  r"it followed upward bends almost always (42/43, 87/89) and downward bends less often (64/78, 35/41), and 34 of its 36 deviating straight-control outputs went up the image. Its rotated scenes showed the same, weaker asymmetry (bending up 59/63, bending down 45/54), and 6 of its 7 deviating")
E(r"+44 points {[}+34, +53{]} for 2B and −15 {[}−22, −9{]} for 13B)", r"+46 points {[}+36, +56{]} for 2B and −13 {[}−18, −7{]} for 13B)")
E(r"2B followed upward bends in 96 of 261 valid outputs across all families, while only 6 of its 136 valid straight-control outputs deviated upward; 13B followed downward bends in 199 of 246, while 9 of its 141 straight-control outputs deviated downward (differences +32 points {[}+24, +41{]} and +75 {[}+68, +81{]}",
  r"2B followed upward bends in 84 of 237 valid outputs across all families, while only 2 of its 130 valid straight-control outputs deviated upward; 13B followed downward bends in 199 of 236, while 3 of its 96 straight-control outputs deviated downward (differences +34 points {[}+26, +43{]} and +81 {[}+75, +87{]}")
# Table 3
for o, n in [(r"LTX 13B & original & 106/125 (19) & 25/62 (28) & 63/81 & 43/44", r"LTX 13B & original & 106/121 (23) & 18/44 (46) & 64/78 & 42/43"),
             (r"& mirrored & 124/135 (9) & 28/50 (22) & 35/44 & 89/91", r"& mirrored & 122/130 (14) & 18/29 (43) & 35/41 & 87/89"),
             (r"& rotated & 104/122 (22) & 12/29 (7) & 47/59 & 57/63", r"& rotated & 104/117 (27) & 7/23 (13) & 45/54 & 59/63"),
             (r"LTX 2B & original & 77/129 (15) & 2/50 (22) & 63/83 & 14/46", r"LTX 2B & original & 73/119 (25) & 2/55 (17) & 58/75 & 15/44"),
             (r"& mirrored & 64/127 (17) & 2/55 (17) & 33/40 & 31/87", r"& mirrored & 60/116 (28) & 0/49 (23) & 30/34 & 30/82"),
             (r"& rotated & 75/124 (20) & 7/31 (5) & 46/59 & 29/65", r"& rotated & 63/107 (37) & 4/26 (10) & 42/54 & 21/53")]:
    ROW(o, n)
# exit height
E(r"(54/62 down, 63/64 up; with ``a metal tube'', 26/30 and 31/32 from three samples)", r"(55/63 down, 62/63 up; with ``a metal tube'', 26/29 and 29/30 from three samples)")
E(r"(52/58) but much less when it bent up (22/63; difference +55 points {[}+35, +71{]}", r"(42/48) but much less when it bent up (18/58; difference +56 points {[}+38, +72{]}")
# prompt
E(r"LTX 13B deviated in 54/63 valid curved-tube outputs and 2/9 straight-control outputs (original prompt: 54/63 and 5/10).",
  r"LTX 13B deviated in 56/63 valid curved-tube outputs and 2/7 straight-control outputs (original prompt: 56/63 and 5/8).")
E(r"the counts were 38/63 and 0/11 with the new prompt and 41/64 and 0/11 with the original.", r"the counts were 37/59 and 0/11 with the new prompt and 41/61 and 0/11 with the original.")
E(r"and in 59 of 62 such 2B pairs; no 13B pair and three 2B pairs changed between an event and a non-event, all three losing the event with the new prompt (exact McNemar test, p=.25).",
  r"and in 53 of 57 such 2B pairs; no 13B pair and four 2B pairs changed between an event and a non-event, three losing the event with the new prompt and one gaining it (exact McNemar test, p=.63).")
# pooled
E(r"the curved-tube rate of 13B was 85\% (original), 92\% (mirrored) and 85\% (rotated), and that of 2B 60\%, 50\% and 60\% (height-matched scenes, which contain only 270° arcs and spirals: 93\% and 61\%; χ² across the four sets, p = .075 for 13B and p = .26 for 2B)",
  r"the curved-tube rate of 13B was 88\% (original), 94\% (mirrored) and 89\% (rotated), and that of 2B 61\%, 52\% and 59\% (height-matched scenes, which contain only 270° arcs and spirals: 93\% and 57\%; χ² across the four sets, p = .25 for 13B and p = .49 for 2B)")
E(r"451/508 valid curved-tube outputs (89\%) against 65/141 straight-tube outputs deviating in either direction (46\%) for 13B, and 290/501 (58\%) against 11/136 (8\%) for 2B.",
  r"449/494 valid curved-tube outputs (91\%) against 43/96 straight-tube outputs deviating in either direction (45\%) for 13B, and 256/448 (57\%) against 6/130 (5\%) for 2B.")
E(r"+43 points {[}+34, +51{]} for 13B and +50 {[}+41, +58{]} for 2B; weighting scenes equally instead gave .86 against .47 and .59 against .12.",
  r"+46 points {[}+36, +58{]} for 13B and +53 {[}+45, +60{]} for 2B; weighting scenes equally instead gave .88 against .42 and .59 against .08.")

# ---------- 4.3 ----------
E(r"For 13B it was 71\% on the 90° arc (66/93), 88\% on the 180° arc (90/102), 93\% on the spiral (76/82) and 97\% on the 270° arc (102/105); for 2B it was 52\%, 50\%, 56\% and 69\% (52/100, 48/96, 49/87 and 67/97).",
  r"For 13B it was 77\% on the 90° arc (64/83), 90\% on the 180° arc (87/97), 95\% on the spiral (79/83) and 97\% on the 270° arc (102/105); for 2B it was 54\%, 49\%, 58\% and 69\% (49/91, 41/84, 49/84 and 57/83).")
E(r"was ρ=0.44 for 13B and ρ=0.23 for 2B (one-sided permutation tests within blocks, p\textless.001 and p=.002); adding the height-matched scenes, which contain only 270° arcs and spirals, gave ρ=0.43 and 0.21.",
  r"was ρ=0.41 for 13B and ρ=0.22 for 2B (one-sided permutation tests within blocks, p\textless.001 and p=.003); adding the height-matched scenes, which contain only 270° arcs and spirals, gave ρ=0.39 and 0.21.")
E(r"(+17 points {[}+4, +31{]}) and from the 180° to the 270° arc (+9 {[}+2, +16{]}). The spiral (93\%)",
  r"(+13 points {[}+0, +26{]}) and from the 180° to the 270° arc (+7 {[}+1, +15{]}). The spiral (95\%)")
E(r"in these sets (−4 {[}−12, +2{]}); with the height-matched scenes included it was lower than the 270° arc (−8 {[}−14, −2{]}). Counting as deviations the 17 spiral near-full turns that the score excluded (Section 4.5) would raise the spiral rate over all sets only from 90\% to 91\% (143/157). Within each scene set, the 90° arc had the lowest 13B rate and the 270° arc the highest or joint highest.",
  r"in these sets (−2 {[}−8, +3{]}); with the height-matched scenes included it was lower than the 270° arc (−6 {[}−12, −1{]}). Counting as deviations the 10 spiral near-full turns that the score did not count (Section 4.5) would raise the spiral rate over all sets only from 92\% to 93\% (141/151). Within each scene set, the 90° arc had the lowest 13B rate and the 270° arc or the spiral the highest.")
E(r"the 90° and 180° arcs did not differ (−2 points {[}−20, +16{]}), the 270° arc had the highest rate (against the 180° arc, +19 {[}+1, +37{]})",
  r"the 90° and 180° arcs did not differ (−5 points {[}−24, +14{]}), the 270° arc had the highest rate (against the 180° arc, +20 {[}+0, +39{]})")

# ---------- 4.4 ----------
E(r"\(\rho = - 0.66\) for 13B and \(- 0.48\) for 2B", r"\(\rho = - 0.65\) for 13B and \(- 0.42\) for 2B")
E(r"there 2 of 18 valid 13B outputs and 0 of 19 2B outputs deviated, and 16 and 18 went straight.", r"there 3 of 16 valid 13B outputs and 0 of 18 2B outputs deviated, and 13 and 18 went straight.")
E(r"and 8/16 and 3/16 deviated.", r"and 3/10 and 2/13 deviated.")
E(r"LTX 13B excluded 84 of 240 attempts here, mostly stopped balls and most often at \(L = 56\)~px (34/48)",
  r"LTX 13B excluded 66 of 240 attempts here, mostly reversals and most often at \(L = 112\)~px (28/48)")
E(r"LTX 13B & 42/44 (4) & 32/32 (16) & 13/14 (34) & 17/32 (16) & 10/34 (14) \\", r"LTX 13B & 41/43 (5) & 48/48 (0) & 36/37 (11) & 12/20 (28) & 6/26 (22) \\")
E(r"LTX 2B & 28/43 (5) & 23/32 (16) & 27/38 (10) & 15/33 (15) & 3/35 (13) \\", r"LTX 2B & 20/31 (17) & 22/30 (18) & 25/30 (18) & 9/25 (23) & 2/31 (17) \\")

# ---------- 4.5 ----------
E(r"95 of the 106 13B paths and 32 of the 45 2B paths", r"90 of the 101 13B paths and 33 of the 48 2B paths")
E(r"LTX 13B produced a near-full turn in 106 of 576 curved-tube attempts (18\%): 60 of 180 on the 270° arc,", r"LTX 13B produced a near-full turn in 101 of 576 curved-tube attempts (18\%): 55 of 180 on the 270° arc,")
E(r"LTX 2B did so in 45 of 576 (8\%; 16, 28, 1 and 0).", r"LTX 2B did so in 48 of 576 (8\%; 17, 30, 1 and 0).")
E(r"but 62 of 90 13B paths on the 270° arc and 54 of 90 on the spiral", r"but 65 of 90 13B paths on the 270° arc and 55 of 90 on the spiral")
E(r"At 200~px/s, two thirds of the 13B attempts on the 270° arc (60/90) ended", r"At 200~px/s, three fifths of the 13B attempts on the 270° arc (55/90) ended")
E(r"(13B: 14, 15, 6, 0 and 0 of 48 attempts at L = 0, 28, 56, 112 and 168~px; 2B: 7, 6, 2, 0 and 1). The single 2B case at L = 168 px failed the spatial check, as did all eight cases at L = 56 px (six 13B, two 2B). The chord score also undercounts them: 19 of the 106 13B near-full turns were excluded (16 as stopped, because such a ball travels little along the tangent) and 3 more",
  r"(13B: 14, 16, 5, 1 and 0 of 48 attempts at L = 0, 28, 56, 112 and 168~px; 2B: 7, 6, 1, 0 and 0). The single 13B case at L = 112 px failed the spatial check, as did all six cases at L = 56 px (five 13B, one 2B). The chord score also undercounts them: 10 of the 101 13B near-full turns were excluded (7 by the reverse flag) and 3 more")

# ---------- 4.6 ----------
E(r"Of the 81 LTX 2B outputs scored toward the bend, 76 turned toward the bend after release and 2 were straight paths aimed toward it; for LTX 13B the counts were 50 of 54 and 0",
  r"Of the 75 LTX 2B outputs scored toward the bend, 70 turned toward the bend after release and 2 were straight paths aimed toward it; for LTX 13B the counts were 53 of 56 and 0")
E(r"was 39° for 2B and 136° for 13B, while their median early trajectory heading was only 5° and 12° toward the bend.",
  r"was 38° for 2B and 135° for 13B, while their median early trajectory heading was only 7° and 13° toward the bend.")
E(r"the contrast was 20/24 vs.~0/6 items for 2B (\(p = .0004\))", r"the contrast was 17/24 vs.~0/6 items for 2B (\(p = .003\))")
E(r"for 37 of 76 (2B) and 32 of 50 (13B) curving outputs. By contrast, Wan's two spiral events were straight paths aimed toward the bend, not curving ones.",
  r"for 38 of 70 (2B) and 31 of 53 (13B) curving outputs. By contrast, Wan's single valid spiral event was a straight path aimed toward the bend, not a curving one.")
E(r"the constant-curvature predictor was closest for 42 of 63 curved-tube paths", r"the constant-curvature predictor was closest for 44 of 63 curved-tube paths")
E(r"(tangent 59, constant curvature 35, decaying curvature 26 of 120)", r"(tangent 54, constant curvature 34, decaying curvature 24 of 112)")

# ---------- 4.7 ----------
E(r"Both LTX runs excluded about 20\% of attempts", r"Both LTX runs excluded about a quarter of attempts (27\% and 21\%)")
E(r"LTX 2B excluded 12/36 straight-control attempts (33\%) and 24/144 curved-tube attempts (17\%); LTX 13B excluded 8/18 (44\%) and 9/72 (13\%). Most 13B straight-control failures were labelled generated-scene failures (6 stopped, 1 scene change).",
  r"LTX 2B excluded 16/36 straight-control attempts (44\%) and 32/144 curved-tube attempts (22\%); LTX 13B excluded 10/18 (56\%) and 9/72 (13\%). Most 13B straight-control failures were turn-arounds or sharp turns (6) and stops (4).")
E(r"Of the 270 LTX attempts in the main runs, 24 changed the scene", r"Of the 270 LTX attempts in the main runs, 23 changed the scene")
B(r"Another 19 were labelled stopped; besides loops and veers, these include balls that stall or roll back at the mouth with nothing to stop them, which breaks inertia.",
  r"Another 22 stopped and 18 turned back or turned sharply with nothing to stop or deflect them, which breaks inertia (an attempt can carry several flags).")
INS_AFTER(r"or made it jump between positions (Appendix~C).",
  "\n\n" + HL(r"Degenerate outputs do not explain the valid results. If the deviations toward the bend were noise left after removing failures, exclusions should be most frequent where deviations are frequent. The reverse held: exclusions were more frequent after the straight tube than after curved tubes (main runs: 2B 44\% against 22\%, two-sided Fisher \(p = .011\); 13B 56\% against 12\%, \(p < .001\); follow-up sets: 2B 29\% against 26\%, 13B 52\% against 18\%), and in the pooled 13B scenes the items with more exclusions deviated less, not more (item-level Spearman \(\rho = - 0.27\), \(p = .003\); 2B \(\rho = 0.17\), \(p = .07\)). The invalid curved-tube outputs whose direction could still be measured also went mostly toward the bend (2B: 107 toward, 22 tangent-aligned and 30 opposite; 13B: 60, 6 and 16), like the valid ones. The worst-case bounds of Appendix~A (Table~\ref{tab:9}) treat every invalid output as evidence against the effect, and Appendix~E describes the categories of invalid outputs and how they depend on speed, shape and model."))

# ---------- 4.8 ----------
E(r"produced few valid continuations (17 and 6 of 30 attempts)", r"produced few valid continuations (6 and 0 of 30 attempts)")

# ---------- Discussion: scene frequency and image direction ----------
INS_AFTER(r"The controls constrain candidate explanations without identifying the model's internal mechanism.",
  "\n\n" + HL(r"These biases could also reflect the frequency of scenes in the training data. If the training videos show kinds of motion roughly in proportion to how often they occur, a model could favour downward paths because falling and descending objects are common in video, and the curved-tube error could itself reflect such a frequency prior rather than an expectation about curved motion. The size and specificity of the image-direction effect make this unlikely as a full explanation. For a human observer the problem is posed on a horizontal surface, where gravity plays no role in the ball's path. In LTX 2B, by contrast, image direction changed the error rate by a factor of 2.3: it followed bends down the image in 172 of 211 valid curved-tube outputs (82\%) but bends up in only 84 of 237 (35\%), a difference of 46 points, and 252 of its 351 curved-tube deviations went down the image against 99 up. Yet the same model almost never drifted after a straight tube (4 down and 2 up of 130 valid outputs), and its downward preference was largest at the slower speed (77\% against 19\% at 120~px/s; 87\% against 56\% at 200~px/s). LTX 13B, from the same family, showed no downward preference (84\% down against 97\% up; 3 of its 43 straight-tube deviations went down). A frequency prior favouring downward motion should act on the straight tube as well, and in both checkpoints alike; instead, the image-direction effect appears only when the ball was turning before release and changes sign between checkpoints. It therefore modulates the curved-tube error rather than producing it."))

# ---------- Appendix A ----------
E(r"so the main-run count (81/120 valid curved-tube outputs from 144 attempts) and the pooled count (77/129 from 144) differ.",
  r"so the main-run count (75/112 valid curved-tube outputs from 144 attempts) and the pooled count (73/119 from 144) differ.")
E(r"(15, 17 and 13). Across all layouts, 79 of the 2B curved-tube deviations went down the image and 18 went up",
  r"(11, 17 and 12). Across all layouts, 76 of the 2B curved-tube deviations went down the image and 13 went up")
E(r"(\(+ 0.25\) and \(+ 0.42\)). Weighting the two handedness groups equally lowers the 2B curved-tube rate from 68\% to 61\%.",
  r"(\(+ 0.17\) and \(+ 0.39\)). Weighting the two handedness groups equally lowers the 2B curved-tube rate from 67\% to 58\%.")
E(r"its straight-control event items fall in both groups (2/4 and 1/1).", r"its straight-control event items fall in both groups (1/3 and 2/2).")
E(r"LTX 2B & 1 and 3 (bend down) & 16/16 & 66 / 6 / 3 & 0/4 \\", r"LTX 2B & 1 and 3 (bend down) & 16/16 & 64 / 6 / 2 & 0/4 \\")
E(r"& 2 (bend up) & 1/8 & 15 / 17 / 13 & 0/2 \\", r"& 2 (bend up) & 1/8 & 11 / 17 / 12 & 0/2 \\")
E(r"LTX 13B & 1 and 3 (bend down) & 12/16 & 32 / 4 / 5 & 2/4 \\", r"LTX 13B & 1 and 3 (bend down) & 12/16 & 34 / 3 / 4 & 1/3 \\")
E(r"& 2 (bend up) & 8/8 & 22 / 0 / 0 & 1/1 \\", r"& 2 (bend up) & 8/8 & 22 / 0 / 0 & 2/2 \\")
p0 = tex.index(r"The stopped label covers more than stalls"); p1 = tex.index("\n", p0)
tex = tex[:p0] + HL(r"An earlier version of this analysis used a single ``stopped'' label for balls with less than 48~px of forward travel, applied before the other filters. Because a ball that loops or veers sideways travels little forward, that label also excluded direction-bearing outputs. It is replaced here by the stop and reverse flags (Section~3.2), so that loops and veers are scored by their direction and only balls that halt, turn back or turn sharply are excluded; every flag is recorded, so an attempt that also changed the scene or degraded is counted under each of its flags.") + tex[p1:]
E(r"the pooled contrasts stayed positive but shrank: 81/144 against 13/36 for LTX 2B (a difference of 20 points) and 54/72 against 13/18 for LTX 13B (3 points).",
  r"the pooled contrast stayed positive but shrank for LTX 2B, 75/144 against 16/36 (a difference of 8 points), and reversed for LTX 13B, 56/72 against 15/18 (−5 points).")
E(r"and the contrasts were no longer significant: 12/24 vs.~1/6 items for 2B (\(p = .16\)) and 18/24 vs.~4/6 for 13B (\(p = .52\)). The LTX effect is therefore robust among valid outputs, but not to the worst case for exclusions.",
  r"and the 13B contrast was no longer significant: 12/24 vs.~0/6 items for 2B (\(p = .031\)) and 20/24 vs.~5/6 for 13B (\(p = .70\)). The LTX effect is therefore robust among valid outputs, but for 13B not to the worst case for exclusions.")
E(r"changed event rates by at most 4 percentage points", r"changed event rates by at most 6 percentage points")
E(r"(at 30°, 60\% vs.~40\% for 13B)", r"(at 30°, 63\% vs.~62\% for 13B)")
E(r"(agreement beyond chance \(\kappa = 0.32\) for 2B and \(0.20\) for 13B)", r"(agreement beyond chance \(\kappa = 0.38\) for 2B and \(0.16\) for 13B)")
E(r"(Spearman \(\rho = - 0.14\))", r"(Spearman \(\rho = - 0.26\))")
# Table 8 (rebuilt: flags are not exclusive)
t0 = tex.index(r"\begin{table}[htbp]" + "\n" + r"\centering\small" + "\n" + r"\caption{Outcome of every attempt"); t1 = tex.index(r"\end{table}", t0) + len(r"\end{table}")
rows = [("LTX 2B", "curved", 144, 75, 23, 14, 32, 13, 9, 8, 4, 1, 3), ("", "straight", 36, 0, 20, 0, 16, 7, 6, 1, 4, 0, 2),
        ("LTX 13B", "curved", 72, 56, 3, 4, 9, 2, 3, 3, 1, 0, 0), ("", "straight", 18, 3, 3, 2, 10, 1, 4, 6, 1, 0, 2),
        ("Wan 2.2", "curved", 24, 1, 3, 0, 20, 9, 1, 19, 0, 0, 8), ("", "straight", 6, 0, 2, 0, 4, 0, 0, 4, 0, 4, 4),
        ("Cosmos 2B", "curved", 24, 0, 0, 0, 24, 13, 13, 23, 6, 0, 20), ("", "straight", 6, 0, 0, 0, 6, 3, 3, 6, 0, 0, 4)]
T = [r"\begin{table}[htbp]", r"\centering\small",
     r"\caption{" + HL(r"Outcome of every attempt. Valid outputs by direction; invalid outputs by flag. Every flag that triggered is counted, so an invalid attempt can appear under several flags ($>$1: attempts with two or more). Scene: tube changed or second ball; stop: speed near zero; reverse: turn-around or sharp turn (Section~3.2); degraded and lost: tracking or quality failures.") + r"}\label{tab:8}",
     r"\begin{tabular}{@{}llrrrrrrrrrrr@{}}", r"\toprule",
     r" & & & \multicolumn{3}{c}{Valid} & & \multicolumn{6}{c}{Invalid, by flag}\\",
     r"\cmidrule(lr){4-6}\cmidrule(l){8-13}",
     r"Model & Tubes & Attempts & toward & tangent & opp. & " + HL("invalid") + " & " + HL("scene") + " & " + HL("stop") + " & " + HL("reverse") + " & degraded & lost & " + HL("$>$1") + r"\\", r"\midrule"]
for r in rows:
    T.append(" & ".join([r[0], r[1], str(r[2])] + [HL(str(x)) for x in r[3:]]) + r"\\")
T += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
tex = tex[:t0] + "\n".join(T) + tex[t1:]
# Table 9
for o, n in [(r"Valid outputs (curved; straight) & 81/120; 1/24 & 54/63; 5/10 & 2/15; 0/2 \\", r"Valid outputs (curved; straight) & 75/112; 0/20 & 56/63; 5/8 & 1/4; 0/2 \\"),
             (r"No scene check & 91/133; 2/30 & 58/67; 5/11 & 4/24; 0/2 \\", r"No scene check & 84/124; 1/25 & 58/65; 5/9 & 2/5; 0/2 \\"),
             (r"Adverse bound, pooled outputs & 81/144; 13/36 & 54/72; 13/18 & 2/24; 4/6 \\", r"Adverse bound, pooled outputs & 75/144; 16/36 & 56/72; 15/18 & 1/24; 4/6 \\"),
             (r"clip-level Fisher \(p\) (descriptive) & .024 & .51 & 1 \\", r"clip-level Fisher \(p\) (descriptive) & .26 & .80 & 1 \\"),
             (r"Adverse bound, event items & 12/24; 1/6, \(p = .16\) & 18/24; 4/6, \(p = .52\) & 2/24; 4/6, \(p = 1\) \\", r"Adverse bound, event items & 12/24; 0/6, \(p = .031\) & 20/24; 5/6, \(p = .70\) & 1/24; 4/6, \(p = 1\) \\"),
             (r"All-attempt range, curved & 56--73\% & 75--88\% & 8--46\% \\", r"All-attempt range, curved & 52--74\% & 78--90\% & 4--88\% \\"),
             (r"All-attempt range, straight & 3--36\% & 28--72\% & 0--67\% \\", r"All-attempt range, straight & 0--44\% & 28--83\% & 0--67\% \\")]:
    ROW(o, n)
# Table 10
E(r"LTX-Video 2B & .68 {[}.54, .80{]} & .04 {[}.00, .13{]} & .63 {[}.48, .78{]} & .0001 \\", r"LTX-Video 2B & .67 {[}.53, .81{]} & .00 {[}.00, .00{]} & .67 {[}.53, .81{]} & \textless.0001 \\")
E(r"LTX-Video 13B & .86 {[}.75, .95{]} & .50 {[}.11, .89{]} & .36 {[}$-$.03, .75{]} & .018 \\", r"LTX-Video 13B & .89 {[}.79, .97{]} & .62 {[}.14, 1.00{]} & .26 {[}$-$.14, .73{]} & .039 \\")
E(r"Wan 2.2 & .13 {[}.00, .33{]} & .00 {[}.00, .00{]} & .13 {[}.00, .33{]} & .77 \\", r"Wan 2.2 & .25 {[}.00, .75{]} & .00 {[}.00, .00{]} & .25 {[}.00, .75{]} & .67 \\")
# Table 12 and the line below it
E(r"LTX 2B & curved & 81/120 & 76 & 2 & 3 & 5.1° & 39.2° \\", r"LTX 2B & curved & 75/112 & 70 & 2 & 3 & 6.8° & 38.1° \\")
E(r"LTX 2B & straight & 1/24 & 0 & 0 & 1 & --- & --- \\", r"LTX 2B & straight & 0/20 & 0 & 0 & 0 & --- & --- \\")
E(r"LTX 13B & curved & 54/63 & 50 & 0 & 4 & 12.4° & 136.2° \\", r"LTX 13B & curved & 56/63 & 53 & 0 & 3 & 13.1° & 135.2° \\")
E(r"LTX 13B & straight & 2/10 & 1 & 0 & 1 & --- & --- \\", r"LTX 13B & straight & 3/8 & 3 & 0 & 0 & 19.8° & 111.2° \\")
E(r"Wan 2.2 & curved & 2/15 & 0 & 2 & 0 & 12.9° & \(- 9.3\)° \\", r"Wan 2.2 & curved & 1/4 & 0 & 1 & 0 & 12.7° & \(- 9.2\)° \\")
E(r"Decaying among curving outputs: LTX 2B 37/76, LTX 13B 32/50.", r"Decaying among curving outputs: LTX 2B 38/70, LTX 13B 31/53.")
E(r"LTX 2B curved 93/3/8/14/2, straight 2/0/20/0/2; LTX 13B curved 52/0/4/2/5, straight 2/0/3/0/5; Wan curved 3/2/6/0/4,",
  r"LTX 2B curved 85/3/6/16/2, straight 0/0/20/0/0; LTX 13B curved 54/0/3/2/4, straight 3/0/3/0/2; Wan curved 0/1/3/0/0,")

# ---------- Appendix C ----------
B(r"Wan~2.2 produced 17 valid outputs from 30 attempts. None of its 13 valid circular-arc outputs deviated toward the bend: eight were tangent-aligned and five opposite-side. Both valid spiral outputs had chord angles of about \(+ 9\)°, but they were straight paths aimed toward the bend (Section~4.6); four other spiral attempts were excluded because the tube changed. Only two straight-control outputs were valid (the ball was lost in the other four). The item comparison was 2/15 against 0/2 (\(p = .77\)), and only two blocks could be compared.",
  r"Wan~2.2 produced 6 valid outputs from 30 attempts; most of the others turned back or turned sharply (reverse flag on 23 of 30 attempts). Its three valid circular-arc outputs, all on the 90° arc, were tangent-aligned. Its single valid spiral output had a chord angle of about \(+ 9\)°, but it was a straight path aimed toward the bend (Section~4.6). Only two straight-control outputs were valid (in the other four the ball was lost and turned back). The item comparison was 1/4 against 0/2 (\(p = .67\)), and only two blocks could be compared.")
E(r"produced only 6 valid outputs from 30 attempts and none on the straight control, so no comparison is possible",
  r"produced no valid output from 30 attempts (29 carried the reverse flag), so no comparison is possible")
B(r"Of the six valid outputs, three were scored toward the bend (two on the 180° arc, one on the 270° arc) and three opposite-side (all spiral); at least one scored event comes from a ball that jumps rather than rolls.",
  r"The six outputs that passed the earlier forward-travel rule are all flagged now, consistent with a ball that jumps or turns back rather than rolls.")

# ---------- Appendix D ----------
E(r"Validity decision & label with a single reason,", r"Validity decision & every triggered flag and the resulting label,")

# ---------- new Appendix E ----------
APPX = r"""
\hypertarget{appendix-e.-invalid-outputs-speed-and-colour}{%
\section{Invalid outputs, speed and colour}\label{appendix-e.-invalid-outputs-speed-and-colour}}

""" + HL(r"All 2,442 saved LTX attempts (main and follow-up runs) were scored with the flags of Section~3.2; \texttt{experiments/rescore\_v3/analyses\_af.md} gives every table. A clip can carry several flags. LTX 2B produced 339 invalid outputs in 1,266 attempts: 135 turned back or turned sharply, 119 changed the scene, 91 stopped, 56 were degraded and 3 lost the ball; 59 carried two or more flags. LTX 13B produced 283 in 1,176: 158 turned back or turned sharply, 82 stopped, 47 changed the scene, 36 were degraded and 12 lost the ball; 51 carried two or more flags.") + r"""

""" + HL(r"The flags depended on the varied parameters (χ² tests, all \(p < .001\)). The straight tube was flagged most often (41\% of its attempts, mainly stops, 15\%, and reversals, 17\%), against 16--22\% for the circular arcs and the spiral. The faster ball was flagged more often (32\% against 19\%), mainly through degraded appearance (6\% against 1\%) and reversals (15\% against 9\%). Scene changes were twice as frequent for 2B as for 13B (9\% against 4\%). The straight-end-section scenes and the prompt without ``curved'' carried more reversals (20\% and 16\%, against 10\% with the original prompt).") + r"""

""" + HL(r"Speed had little effect on the motion just after release: over the first six generated frames the ball moved at a median 1.02 (2B) and 1.04 (13B) times its input speed at 120~px/s, and 0.97 and 0.96 times at 200~px/s. Speed had a larger effect on curvature. The median accumulated turning after release was 10° at 120~px/s against 74° at 200~px/s for 2B, and 179° against 275° for 13B (Mann--Whitney \(p < 10^{-12}\) for both), and turning beyond 330° occurred only at 200~px/s. Speed was broadly conserved after curved tubes but not after the straight tube, where the generated ball slowed markedly (Figure~\ref{fig:12}): 1.9~s after the last input frame it moved at a median 0.85--1.03 times its input speed after curved tubes, against 0.14--0.59 times after the straight tube.") + r"""

""" + HL(r"Colour degradation was mild. The ball is red with a yellow-orange stripe, so the tracker accepts red, orange and yellow pixels. The stripe's share of the ball pixels rose from 0.22 in the last input frame to about 0.31 in the last generated frame, the stripe was never lost, and the ball's area at release was a median 0.95 (13B) and 0.99 (2B) of its input area. Degraded appearance depended on speed and tube shape rather than on the model (3\% of 13B and 4\% of 2B attempts).") + r"""

\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{media/image12.png}
\caption{""" + HL(r"Speed conservation. Median ball speed after the last input frame, relative to the input speed, after curved tubes (solid; band: interquartile range) and the straight tube (dashed), at 120 and 200~px/s, over all saved LTX attempts. Green: speed conserved, as for the true ball. Clips flagged degraded, lost or scene change are left out.") + r"""}\label{fig:12}
\end{figure}
"""
k = tex.rindex(r"\end{document}"); tex = tex[:k] + APPX + "\n" + tex[k:]

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "paper.tex"), "w").write(tex)
clean = tex.replace(r"\DeclareRobustCommand\hl{\bgroup\markoverwith{\textcolor{yellow}{\rule[-.6ex]{2pt}{2.6ex}}}\ULon}% yellow: changes of this revision", r"\newcommand\hl[1]{#1}")
open(os.path.join(OUT, "paper_clean.tex"), "w").write(clean)
import json; json.dump(LOG, open(os.path.join(D, "log.json"), "w"), ensure_ascii=False, indent=0)
print("edits applied; \\hl count:", tex.count(r"\hl{"))
