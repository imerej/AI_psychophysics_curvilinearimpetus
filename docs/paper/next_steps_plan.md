# Next steps to make the impetus project stronger

Written 24 Nov 2026, after the overnight run and the 8-page paper. Part A is done (no RunPod, no new model runs). Part B needs your approval because it spends RunPod credit. Parts C–E are free or cheap work in priority order.

---

## A. Done today without RunPod

| What | Why it matters | Result | Where |
|---|---|---|---|
| Item-clustered bootstrap and permutation tests | Code review: the seed-pooled Fisher test overstates the evidence | The LTX effect holds with items as the unit: 2B difference .63 [.48, .78], 13B .64 [.18, .93], permutation p < .001 for both | `paper/reanalysis/tables.md` R1; paper Appendix A |
| Exclusion sensitivity (no scene check; worst case) | Up to 43% of clips were excluded | The lenient rule changes rates by ≤4 points. In the **worst case, LTX 13B is no longer significant (p = .19)**, while 2B holds (p = .024). This is the main reason to add LTX 13B seeds (B1) | R2 |
| Threshold sensitivity (2.5° to 30°) | The 5° rule is arbitrary | The curved vs straight gap holds at every threshold | R3, Fig. S2 |
| Raw turn-angle plot | Shows the effect without any threshold | LTX 13B clusters near +70° on 270° and spiral; Wan sits around 0° | Fig. S1 |
| Seed consistency, cross-scale agreement | Is the bias tied to particular items? | Agreement beyond chance is modest (κ = .32 and .20), and the two LTX models' item rates are uncorrelated (ρ = −.14): a general tendency, not an item effect | R4 |
| V-JEPA paired Wilcoxon tests; ball-only calibration | Rests the "no preference" claim on a test | ViT-L 512-px and whole-frame views prefer the true exit (p ≈ 2×10⁻⁶). The views that fail the straight control show no significant gap. ViT-g fails the ball-token freeze check almost everywhere | R5 |
| VLM scoring fixed | Code review: a straight-tube bend counted as impetus | Scoring fixed in `runpod-proposals/pod/stage_vlm.py` (label `bend`), and the corrected rate reported. A new bias-free index for the small VLMs shows their *errors* lean outward, not towards impetus (49–61% vs 67% chance, all p < .005) | R6 |
| Paper updated | | Related-work section (4 new references), a robustness paragraph, updated limitations, and a 2-page appendix with 3 tables and 2 figures. Main text is still 8 pages | `paper/impetus_paper.pdf` |
| RunPod runs prepared, not launched | | 6 new stages, dry-run tested, with an orchestrator, budget caps and cost table | `runpod-proposals/README.md` |

---

## B. Needs your approval: RunPod, held under $10 in total

A guard in `orchestrate.py` keeps **all follow-up runs together under $10**. It refuses any run that does not fit in what is left, rents only community A100s, and terminates the pod at the cap. Details are in `experiments/runpod-bigrun/FOLLOWUPS.md`.

| # | Run | Cost | What it buys | Priority |
|---|---|---|---|---|
| B1 | **run3**: LTX 13B +3 seeds, LTX 13B from the still with Wan's prompt, Qwen 72B on the 4-choice diagrams | ~$6, 4.3 h | Makes the headline result robust to exclusions; tests whether LTX vs Wan is about the model or the input; closes the VLM gap | **1** |
| B2 | **run4**: Cosmos-Predict2 2B, 1 seed | ~$2.4, 1.7 h | A third generator family. **You must first accept the terms on [nvidia/Cosmos-1.0-Guardrail](https://huggingface.co/nvidia/Cosmos-1.0-Guardrail)** | 2 (fits together with run3) |
| B3 | **run5**: Wan with LTX's prompt | ~$5.9, 4.2 h | The converse prompt control | 3 (does not fit together with run3 under $10) |
| — | 2 more Wan seeds | ~$11 | Fills Wan's small cells | Needs a higher cap |


Status 25 Nov: run4 (Cosmos) approved and launched under the $10 guard. run3 and run5 are not approved.

---

## C. Free or cheap, no RunPod

1. **Collect human data on our own stimuli (most valuable).** `combined-paper/slide21-test/human/experiment.html` is a ready, offline McCloskey & Kohl replication with our spiral; `experiment_draw_judge.html` runs draw + "looks natural" on all 30 items. 36 people per condition, as in the original, is achievable with classmates; Prolific costs under £1 per person for a 5-minute task. This removes the largest limitation (human data from other formats and other spirals).
2. **Generator likelihood readout (Kaggle, free).** Score the true exit and the curving foil under LTX 2B's own denoising loss. This gives a "judge" readout from the same model that generates, so generation and judgement can be compared within one model. About a day of code; runs on a free T4.
3. **New stimulus families (Kaggle, free).** The generator already has ball-on-string (A2), pendulum cut (A3) and drop from a moving carrier (B1), with human baselines in `combined-paper/human-baselines.md`. Render them in 3D and run LTX 2B on Kaggle. A second error family turns one result into a pattern.
4. **Closed-model API pilot.** Veo 3.1 Lite, Kling 3.0 or Seedance on the spiral and straight tubes only: ~$25–60 for 48 clips per tube. The two by-hand Veo clips re-entered the tube, so the prompt needs a pilot first. Needs your budget approval.
5. **V-JEPA readout fix (Kaggle, free).** Pre-register one view (512-px crop, ball tokens) and add a frozen-ball check on the same token set. ViT-L passes this check on 21/30 items there.

## D. Analysis and writing

1. Pre-register the scoring rules and primary test (item-level Fisher plus item bootstrap) before B1/B3, on OSF (free).
2. Upgrade to a mixed-effects logistic model (items and seeds as random effects) once B1 doubles the LTX sample.
3. Report every model and run in one public results table, failures included.
4. Fill the author line and acknowledgements, and decide the AI-assistance statement for the venue.

## E. Suggested order and venue
- This week: approve B1 (and B2 after accepting the Cosmos terms); start C1 with classmates.
- Next 2–3 weeks: C2 and C3 on Kaggle; re-run `reanalyze.py`; update the paper.
- Target: a CogSci 2027 full paper (usually due in early February) or a workshop on world models / physical reasoning. The CCN extended abstract from November can be updated with the 13B and Wan results.
