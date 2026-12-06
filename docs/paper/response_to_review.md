# Response to the review of 29 November 2026 (paper v4)

This version merges the edited manuscript (`impetus_paper_revised.pdf`) with our source and answers each point of the review (`impetus_revision_review.pdf`). All new numbers come from the saved outputs in this repository and are rebuilt by `reanalysis/reanalyze2.py`. No model was run and no human data were collected for this revision. The previous source is kept as `paper_v3.tex`.

## Changes taken from the edited manuscript

- **Title and abstract.** The title is now a finding about LTX-Video, not a claim about world models or VLMs. The abstract separates the primary LTX result from the exploratory comparisons.
- **Claims.** These claims were removed: "learned from video alone", "exaggerates the human error", a scale effect, "world models and VLMs do not". These were removed as well: the psychometric threshold comparison, the human-versus-model significance tests and the approximate human straight-control rate.
- **Introduction and related work.** The introduction adds perceptual extrapolation and representational momentum (Freyd & Jones 1994; Hubbard 1996). It no longer treats conceptual and experiential accounts as rival explanations. Li et al. (2026) is now engaged directly.
- **Terms.** "Keeps curving" became "deviates toward the bend", because the score measures direction. A separate term, "turns toward the bend", names the new geometric measure.
- **Methods.** Inputs, durations, frame rates and response formats are listed per model. The text says why cross-model differences cannot be attributed to architecture. Validity is kept separate from the directional category.
- **Results and figures.**
  - Exclusions by condition are now in the main text.
  - A new two-panel Figure 3 shows the event rate among valid outputs next to the invalid share among all attempts. It is built from per-output data, with intervals from resampling whole items.
  - Human points were removed from all figures.
  - Figure captions state provenance and limits.
- **Discussion.** It is reorganised around what the directional error reveals, what the other readouts can and cannot establish, how to compare with people, and the next tests.
- **References.** Four were added: Freyd & Jones (1994), Hubbard (1996), the official Wan 2.2 documentation and the SmolVLM2 model card. DOIs were added where available.

## Point-by-point response to the review

| Review point | What we did | Where |
|---|---|---|
| §2 The late-heading score cannot tell a curving path from a straight path at a wrong angle | **Done.** We added three geometric measures with unwrapped angles: release heading, accumulated turning, and turning in the first versus second half of the path. Both scores were validated on synthetic tracks of known geometry, with noise: tangent, misaimed straight paths, inward and outward arcs, decaying curvature, a loop, a stop, camera drift and heavy noise. The chord score labels a straight path aimed 10° toward the bend as an event, and it labels a loop invalid. The geometric measures separate both cases. **On real outputs, 76/81 (2B) and 50/54 (13B) scored events are genuine turning after release.** With turning as the event, the item tests give p = .0004 (2B) and .013 (13B). | §4.5, §5.2; App. B, Tables 7–8, Fig. 7 |
| §2 Independent blinded human annotation of generated clips | **Not done.** This needs raters and a protocol. It is now the first item under "Limits and next tests". | §6.4 |
| §3 Document the tie rule, minimum valid samples and the omitted 13B straight item | **Done.** Ties count as non-events; this happened for one curved item in each LTX model. An item needs at least one valid output. The omitted item is `straight_v200_s2`, whose three samples were all invalid. | §4.6 |
| §3 The higher 13B rate is not a clean scale effect | **Done.** The text states that both curved-minus-straight differences are 63 points, that the straight-control rate also rose, and that checkpoint, size and sample count changed together. | §5.1 |
| §3.1 Exclusions depend on condition; flow table; separate technical from generated failures | **Done.** A mutually exclusive outcome table covers every attempt. Generated-scene failures (scene changed, stopped) are separated from tracking and quality failures (degraded, lost). | Table 4, Fig. 3B |
| §3.1 The worst-case p = .024 and .19 pool clips | **Done, with an honest result.** The adverse bound was recomputed with the item as the unit. **The item-level contrast is not robust to it: 2B p = .16, 13B p = .52.** The abstract, results and limits say so. | §5.3, Table 5 |
| §3.2 Define the estimand and respect the layout-by-speed blocks | **Done.** The primary estimand is the item-level event-item contrast. We added an equal-weight within-block contrast with an exact test that enumerates all 5^6 relabellings within blocks; exchangeability is justified under the null. Result: 2B +0.66, p = .0001; 13B +0.64, p = .002. We also state that six blocks do not support generalisation to new layouts. | §4.6, §5.1 |
| §3.2 Wilson intervals treat seeds as independent; Wan's [0,0] interval | **Done.** Figures 3 and 4 now use intervals from resampling items. The bootstrap table explains why Wan's [0,0] interval is degenerate. No interval is built from human counts. | Figs. 3–4, Table 6 |
| §3.2 No ordinary binomial tests on repeated VLM answers | **Done.** The binomial tests against 2/3 were replaced by an item-resampling comparison against each model's own letter-only rule. | §5.6, Table 10 |
| §4.1 V-JEPA calibration must match the scored readout; report freeze, vanish and reverse | **Done.** Calibration is reported at both token sets for all three checks. **New finding: a vanishing ball has lower error than the tangent on most items in every view.** The readout therefore favours futures with less to predict. Figure 4B now uses ball-token calibration. | §5.5, Tables 3 and 9 |
| §4.1 Pre-register one score, view and mask; equivalence test | **Not done.** This needs new runs. The text makes no negative claim about V-JEPA. | §5.5, §6.2 |
| §4.2 Qwen 72B: perfect answers on a task where "straight" is always right | **Done in the text.** It now states that a fixed rule would pass. Text-only, mirrored and curved-answer controls need new runs. | §5.6, §6.2 |
| §4.2 Small VLMs: analyse letter and geometry jointly | **Done.** The letter-only rule matches their straight-control rate (25%, 24% and 27% predicted; 17%, 22% and 31% observed). Their errors continue the bend *less* often than the rule predicts, by 6 to 18 points, with intervals excluding zero. | §5.6, Table 10, Fig. 4A |
| §4.3 Generation protocols are not matched | **Done in the text.** Durations (2.0 s vs 3.0 s), frame rates and prompts are stated, and no architecture claim is made. Matched-mode runs (LTX from the still; Wan with LTX's prompt) are prepared in `experiments/runpod-bigrun` but not run. | §4.2, §6.4 |
| §5.4 Explicit baseline predictors | **Done.** Three predictors use only the pre-exit motion: tangent, constant curvature, and decaying curvature with its half-life fixed in advance. Nothing is fitted to the outputs. For 13B, constant curvature is closest for 42/63 paths (16/16 on the 270° arc). For 2B, the closest predictor is split (59/35/26). For Wan, the tangent is closest for all 15. | §5.2, Fig. 8 |
| §5.1–5.3, 5.5–5.7 New experiments (matched humans, straight terminal segment, constraint removal, within-checkpoint judging, training manipulation, new tasks) | **Not done; these need new data.** The main ones are proposed in §6.4 with their predicted outcomes. The pendulum caveat (no tangential velocity at the turning point) is respected by not proposing that test. | §6.4 |
| §6 Records for an auditable release | **Done as a status table.** It lists what exists in the repository (per-frame tracks for every attempt, option mappings, per-candidate V-JEPA scores) and what does not (checkpoint hashes, per-token losses, a dated record that the rules preceded inspection). Nothing was reconstructed after the fact. Three commands rebuild every table and figure. | App. D, Table 11; Data availability |
| §6 Confirm checkpoint names, the 81-frame setting and the layout definitions | **Done.** The checkpoints are `LTX-Video-0.9.5` and `LTX-Video-0.9.7-dev`. The 81 frames include the 33 conditioning frames, so 48 frames are new. Layouts are the three generator seeds; layout and speed are crossed with shape. | §4.1–4.2 |
| §6 Claim that scoring rules preceded output inspection | **Removed.** The text now says that the rules come from the pilot code, were applied unchanged, and have no dated record. | §4.5 |
| §7 Reference checks | **Done.** The LTX paper is cited for text and image training, the Wan 2.2 documentation and the SmolVLM2 card were added, and Li et al. is engaged directly. The historical human percentages are kept only as context. | §1–3 |

## Still open (needs new data or people)

1. Blinded human annotation of generated paths, including excluded ones.
2. More layouts and more straight-control samples, which are the main fix for exclusion sensitivity.
3. A matched human experiment on the same rendered scenes.
4. Mechanistic scenes: a straight terminal segment, a visible versus continuing wall, and mirrored layouts.
5. A pre-registered V-JEPA readout with an equivalence test, and VLM grounding controls.
6. The author line, affiliations, a repository URL and commit, and an archived release with a DOI.

## Added after the review response: Cosmos-Predict2 2B

The Cosmos-Predict2 2B Video2World run finished after v4. It used Wan's conditioning: the final frame and the same prompt, one sample per item. Only 6 of 30 outputs were valid, and none on the straight control, so no comparison is possible. Inspection shows the ball often returning into the tube, stopping, vanishing or jumping. The paper reports this as a failure to continue motion from a still (§4.2, §5.4, Tables 2 and 4, abstract). Per-clip scores are in `reanalysis/cosmos2b_per_clip.csv`, from `experiments/runpod-bigrun/score_bigrun.py`.

## Second round: factual slips and two new analyses

A project review on 29 November found these errors in v4. They are now fixed:

- **Input cutoff.** Inputs end on the last frame with the whole ball inside the tube. That is three frames before the mouth at 120 px/s and two at 200 px/s, not one (§4.2).
- **Figure 1.** The v4 figure was already drawn from the v2 stills. But `make_figures.py` would silently fall back to the older `stimuli/A1_3d` render when the v2 inputs were missing. It now stops with an error instead.
- **Table 1.** The McCloskey & Kohl 26% pools trials with and without a prior animation (19/72). The label now says so.
- **Prompt.** Every LTX prompt calls the tube "curved", including on the straight control. This is now disclosed in §4.3 and the discussion. A rerun of the straight control with neutral wording is listed as a next test.
- **Data availability.** It now says where the v2 inputs come from (`get_stimuli.sh`), that `stimuli/A1_3d` is an older render, that `STIM_DIR` is needed, and that the videos and a hashed archive are not yet available.
- **Smaller slips.**
  - The 2B and 13B runs also differed in precision and hardware (float16 on T4s vs bfloat16 on an A100).
  - The ViT-g whole-frame 6 fps view is now described and is in Table 4.
  - The vanish caption is corrected.
  - The records table now states the handedness imbalance.

Two analyses were added. Both are exploratory because they were chosen after seeing the outputs (`reanalyze2.py`, R15 and R16):

- **Layout handedness** (§5.1, Table 3). Layouts 1 and 3 bend down the image, and layout 2 is their mirror. The LTX 2B effect is confined to the layouts that bend down: 16/16 vs 1/8 curved event items, two-sided p = 2 × 10⁻⁵. LTX 13B follows the bend in both. The abstract, limits and conclusions are qualified to match.
- **Stopped outputs** (§5.3, Table 5 caption). The "stopped" label includes loops and sideways veers. These outputs were rescored by the side the ball moves to, counting only moves of at least 30 px. The 13B item test becomes 21/24 vs 2/6 (p = .016). The 2B test is unchanged.

## Third round: follow-up generations (§5.4)

Three sets of new LTX generations, all with the same protocol as the main runs (33 input frames, 3 seeds, tracker and scene check). They are reported as added after the main analysis.

- **Prompt without "curved".** With the same seeds, "a metal tube" left the rates unchanged. LTX 13B: 54/63 curved vs 1/9 straight (original 54/63 vs 2/9). LTX 2B: 38/63 vs 0/11 (original 41/64 vs 0/11). Paired outputs differ by a median of about 1 px, against 55 px between seeds.
- **Exit height.** 24 items with every exit at mid height, bending down or up. LTX 13B follows the bend both ways (27/31, 30/31). LTX 2B follows it mostly when it bends down (27/29 vs 12/33, p = 4 × 10⁻⁶). So the 2B asymmetry follows the bend direction, not the exit position.
- **Straight end section** (Table 4, Figure 4). The 270° arc, then 0–6 ball widths of straight tube before the mouth. Curving falls with the length of the straight run in both models: 13B from 21/21 to 5/14, 2B from 13/21 to 3/17. The item-level trend gives p = .0001 and .0007. With no arc motion left in the 33 input frames, 1/8 (13B) and 0/9 (2B) outputs curve. The models extend the ball's recent curvature, not the tube's shape.

The data and videos are in `experiments/runpod-bigrun/results-30nov` and `results-5dec`. Figure 4 is drawn by `reanalysis/segment_figure.py`.

## Fourth round: mirrored and rotated layouts, more samples (§5.4, Table 5)

- **Mirror.** All 30 scenes were flipped top-to-bottom. LTX 2B's asymmetry follows the image, not the layout. It follows downward bends in 63/83 (original) and 33/40 (mirrored) valid outputs, and upward bends in 14/46 and 31/87. LTX 13B has the opposite bias: upward bends 43/44 and 89/91, downward bends 63/81 and 35/44. In addition, 43 of its 50 deviating straight-control outputs go up the image.
- **Neither bias explains the effect.** Against its bias, 2B follows upward bends in 96/261, while only 2/105 of its straight-control outputs deviate upward. 13B follows downward bends in 152/187, against 7/98 deviating downward after a straight tube.
- **More samples.** Three new seeds were added on every original, mirrored, matched-height and segment scene, and six on each straight control. That gives 48–55 valid straight-control outputs per checkpoint and family. The curved vs straight contrast holds everywhere (output-level p < 10⁻⁵). The straight-end-section trend is stronger with six seeds (ρ = −0.66 and −0.48, both p < .0001).
- **Rotated scenes** (LTX 2B only). In 60 new scenes the ball leaves heading left or at ±15°. The result is 75/124 vs 4/31, with the same down-the-image bias (46/59 vs 29/65). The 13B outputs for these scenes were lost when the pod reached its cost cap before the stage was saved.

The pooled per-clip scores and the new videos are in `experiments/runpod-bigrun/results-6dec`.
