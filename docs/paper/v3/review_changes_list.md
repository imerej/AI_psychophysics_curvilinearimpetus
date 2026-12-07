# Changes made for the 10-point review

Files:
- `Impetus_in_the_Machine_review_changes.docx` (+ preview PDF). New text is shaded blue, and deleted text is shaded blue and struck through. Paragraphs that were moved or split have a blue bar in the left margin.
- `Impetus_in_the_Machine_v2_clean.docx` (+ preview PDF). The same text with every change accepted.

The preview PDFs come from LibreOffice, which leaves Word equations blank (for example "p=.003" or "768×512"). Those values are present in the Word file.

## 1. Datasets reconciled
- **2B main run vs pooled original set.** The pooled 2B "original" set does not contain the October main-run clips. It starts from a rerun of seeds 0–2 on an A100 (the same seed numbers, but different hardware and different outputs), plus three new seeds. Both sets come from 144 attempts, which explains 81/120 vs 77/129.
  - Methods 3.1 now says this.
  - A new Appendix A section, "Generation runs", explains it again.
- **New Table 5, "Generation runs".** It lists each run with its checkpoint, precision, hardware, scenes × seeds (attempts), and the sections, tables and figures that use it.
  - Appendix tables 5–15 are renumbered 6–16, and all 38 cross-references were updated.
- **Seed wording fixed in two places.** Section 4.3 and the input-variations paragraph had said that new samples always used new seeds; both now note the 2B rerun.
- **Appendix B, LTX 13B straight:** 2/0/2/0/5 → **2/0/3/0/5** (sums to 10). Checked against `tables2.md`.
- **Table 6 (input variations), missing cell content restored:**
  - "5 shapes", "270° arc" ×2, "5 shapes".
  - Samples: 3; 6 / 6/15; 6/12 / 6/12; 6/12 / 6; 6 / 3/3; 3/3 / 6; 6.
  - The "×" signs are now plain text.
  - The 13B pooled original straight count is corrected from 12 to 15 samples.
- **2B against-bias straight count corrected:** "2 of 105" → **6 of 136**. The 105 had left out the rotated scenes, while the curved count (96/261) included them.

## 2. Geometric measures renamed
- "release heading" → **early trajectory heading**; "accumulated turning" → **early–late heading change**.
- Changed in:
  - Terms and Methods 3.2 (your replacement text; "so that loops count in full" deleted).
  - Sections 4.2 and 4.3.1, and Discussion 5.1.
  - Tables 11 and 12 headers, Table 12 caption, Figure 9 caption.
  - The Figure 7 caption.
- **Figure 9 regenerated** with the new axis labels.
- The near-full-turn count is now stated to use a separate measure.

## 3. Loop definition
- "Complete loops" → **near-full-turn trajectories (≥330° of post-release turning)**, in the 4.6 heading and text, Section 4.4, Discussion and Conclusions.
- **Spatial closure check added (new analysis).** After at least 270° of turning, a path passes if it comes within 40 px (about 1.4 ball widths) of its first tracked point, with no tracking gap over 3 frames and no jump over 40 px.
  - 13B: 95 of 106 passed. 2B: 32 of 45 passed.
  - The single 2B case at L=168 failed, as did all eight cases at L=56.
- **Removed:**
  - "closing the circle needs only another quarter turn"
  - "a bias that is not human"
  - "a full loop that people do not draw"
  - These are replaced by your two sentences on untested human trajectories.

## 4. "Reduces", not "removes"
- The heading is now "4.5 A straight end section reduces the error". The Introduction, Discussion, next-tests paragraph and Conclusions no longer say "removes" or "disappears".
- Your two sentences replace "depends mainly on the curvature of the motion the model has just seen".
- **Frame check (new analysis).**
  - At L=168 px and 120 px/s, the first 2 of the 33 input frames still show the end of the arc: about 7 px, 6° of turning, 0.06 s. The text no longer says "no motion along the arc".
  - At 200 px/s the arc motion in the input is 115 px (14 frames), not 107.
- Near-full turns now "became rare" rather than "disappeared".

## 5. One-sided vs total deviations
- The Introduction baseline sentence is replaced with your text.
- The abstract now uses the main runs only: 4% (1/24) and 20% (2/10). The dense parenthesis is gone, and one sentence says the straight-tube deviations went both ways.
- Section 4.1: "16%" → "20%", because the main-run 13B straight rate is 2/10.

## 6. Statistics
- **Methods 3.3 additions:**
  - Scene-level cluster bootstrap (10,000 resamples, 95% intervals in percentage points).
  - Exact McNemar test for the paired prompt comparison.
- **Clustered intervals now reported for:**
  - Speed: 13B −5 [−12, +2]; 2B +22 [+9, +34].
  - Image-direction bias: 2B +44 [+34, +53]; 13B −15 [−22, −9].
  - Against-bias comparisons: 2B +32 [+24, +41]; 13B +75 [+68, +81].
  - Exit height (2B): +55 [+35, +71].
  - Pooled curved − straight: 13B +67 [+56, +76]; 2B +53 [+46, +61], plus scene-weighted rates.
  - Shape pairs (Section 4.4).
- These replace the clip-level Fisher p-values.
- **Prompt test (paired):** 62/62 13B pairs gave the same label, and 59/62 for 2B. Discordant pairs: 13B 0, 2B 3 vs 0 (McNemar p=.25).
- The heading is now "4.3 Effects of speed, image direction and prompt wording". A sentence explains what a pooled rate represents.
- **Curvature sample corrected.** The height-matched set has only the 270° arc and the spiral, so the trend is now computed on the original, mirrored and rotated sets:
  - 13B: 71 / 88 / 93 / 97%, ρ=0.44.
  - 2B: 52 / 50 / 56 / 69%, ρ=0.23.
  - All sets combined: ρ=0.43 and 0.21.
  - In these sets the 13B spiral no longer differs reliably from the 270° arc (−4 [−12, +2]).
- **Local exit curvature defined in 3.1:** 300 px tubes, radii 191/95/64 px, 30/60/90° per 100 px, and a spiral exit radius of about 70 px (about 81° per 100 px).

## 7. Human interpretation
- The abstract's "sufficient cause in humans" sentence is replaced with your text.
- U-shape sentence → "Curved-path errors were more frequent in school-aged children than in preschoolers, kindergartners or college students".
- The 2B/13B developmental paragraph is cut to three sentences, ending with your checkpoint sentence.
- **Prediction vs recognition** is now distinguished in Section 2 and in the proposed experiment (5.2). That section now lists three outcomes a matched experiment could tell apart.

## 8. Literature
- Battaglia [7] has its own sentence on approximate probabilistic simulation.
- Fischer [14] is described separately (physical inference and action planning). The task-difference claim now rests on [12, 13].
- LTX is described as "from the same model family, jointly trained for text-to-video and image-to-video generation on visual and textual data". "Trained in the same way" is removed.

## 9. Discussion structure
- Geometry section (old 4.6) moved to **4.2**. Old 4.2–4.5 → 4.3–4.6.
- 5.1 is split into three paragraphs: the pattern, the evidence, and the remaining explanations.
- "remove two alternatives" → "weaken two alternative explanations".
- "silent on mechanism" → your sentence, in 5.1 and the Conclusions.
- 5.2 ("Little.") is removed; its content is now in the limitations.
- Your general-intelligence paragraph is added at the end of 5.3.
- The Conclusions are now **Section 6**.

## 10. Presentation
- Affiliation is now "Department of Psychology, Sungkyunkwan University".
- A "Funding and acknowledgements" section is restored (KRW 200,000; Professor Han Sem Sohn), with the earlier version's wording.
- "The authors designed … take" → "The author designed … takes".
- Data availability now gives the repository URL.
- "bending/curving foil" → **curved reference path** everywhere (23 places, including Appendix C and Table 13). Legends regenerated in Figures 2 and 5.
- **Figure 1** gains a bottom row showing the 270° arc in Layouts 1–3. Its caption is updated.
- "formerly Figure 3B" is removed.
- "These findings cautions" → "caution".
- **Tables:**
  - All tables now use the full text width, with columns sized so that words are not split.
  - Table 8 (outcomes) uses a 10 pt font.
  - A stray "4-6(lr)7-10" artefact is removed from the Table 8 header.

## Not filled in, needs you
- **[tool names and versions]** in "Use of AI tools".
- **[commit]** in Data availability. The earlier draft cited 27163b3, which is out of date. Use the commit you release; the figure-script changes are commit 307b6ca on branch paper-revision-2.
- **Affiliation department.** The draft said "Psychologie Departement", while the funding came from the Department of Neuroscience. Please confirm which department to name.
