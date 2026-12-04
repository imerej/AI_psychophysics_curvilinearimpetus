# The $130 batch: six pods in parallel (prepared 29 Nov 2026, NOT launched)

Nothing here has been rented. Launching needs the go-ahead.

The five steps from the project chat run as **six pods side by side**. The whole batch takes about **9 h of wall-clock
time**, compared with about 49 h with one pod after another. Estimated spend is about **$69** (at $1.40/h). The pods' caps add up
to **$87**, and a shared guard stops everything at **$114** in total, so at least ~$15 of the ~$130 credit always stays in reserve.

| Pod | Step | What runs | Est. hours | Est. cost | Cap |
|---|---|---|---|---|---|
| **p1** | 1 firm up | Wan 2.2 I2V A14B, seeds 1-2 on the 30 tube stills (seed 0 ran on 24 Nov) → 3 seeds | 8.1 | $11.3 | $14 |
| **p2** | 1 firm up | Cosmos-Predict2 2B, finish seed 0 + seed 1 (clips run4 already made are skipped) | ≤ 8.8 | ≤ $12.3 | $15 |
| **p3** | 2 more models | HunyuanVideo 1.5 I2V (8.3B) ×3 seeds, Kandinsky 5.0 I2V Lite (2B) ×3 seeds | 7.3 | $10.2 | $14 |
| **p4** | 2 more models | CogVideoX-5B I2V ×3 seeds; LTX 13B from the still with Wan's prompt (input-matched control) | 6.5 | $9.1 | $12 |
| **p5** | 3 curve | Curvature × speed grid: LTX 13B on 72 new tube items ×6 seeds, 3 more seeds on the 30 old ones, Qwen 72B on all 102 | 9.1 | $12.7 | $16 |
| **p6** | 4 other errors | Trolley drop + pendulum cut (48 new items): LTX 13B ×3 seeds, Qwen 72B, Wan 2.2 ×1 seed | 9.2 | $12.9 | $16 |
| p7 | probing, LTX 13B | capture ball tokens (8 blocks × 2 steps, 90 clips), probes, ablation (120 clips) | 4.6 | $6.4 | $9 |
| p8 | probing, Wan 2.2 | capture ball tokens (10 blocks × 2 steps, 30 clips), probes | 4.7 | $6.6 | $9 |
| | | **total** | **58 pod-h, ~9 h wall clock** | **~$82** | **$105** |

`python orchestrate.py plan-batch` prints this table from the code, stage by stage, with each stage's time limit.

## How sure are the hours?
- **Measured on our A100s:** LTX 13B 54 s/clip and Wan 2.2 7.5 min/clip (24 Nov), Cosmos 8.5 min/clip (29 Nov, run4).
  So p1, p2, p5 and the LTX/Wan parts of p4 and p6 are solid.
- **Not run here yet:** HunyuanVideo 1.5 (assumed ~3 min/clip), CogVideoX-5B (~3 min/clip) and Kandinsky 5 Lite
  (~1.5 min/clip). Each of those stages has a time limit, so a slow model makes fewer seeds. It never makes the
  pod cost more than its cap.
- Each stage's finished clips are kept and downloaded as soon as that stage ends. A stage that hits its limit resumes
  where it stopped if the same pod is run again.

## Model choices (step 2)
- **HunyuanVideo 1.5** (Tencent, Nov 2025) instead of the original HunyuanVideo I2V: it is newer, smaller (8.3B),
  and its 768×512 bucket matches our stills exactly, so nothing is cropped.
- **CogVideoX-5B I2V** (Zhipu): native 720×480 (the same 3:2 shape as our stills), 49 frames at 8 fps. The scorer reads it at 8 fps.
- **Mochi 1 is replaced by Kandinsky 5.0 I2V Lite.** Mochi is text-to-video only, so it cannot be shown our scene
  and cannot answer the question. Kandinsky 5 Lite is a third, independent family that takes the still.
- All three get the same still and the same direction-free prompt as Wan 2.2 and Cosmos (`pod/common.py`), so the
  only thing that changes across these models is the model.

## New stimuli (steps 3 and 4)
Made by `../runpod-next/stimuli/make_next.py` (2D physics, the v2 conventions) and rendered in Blender with the same
camera, materials and 16 samples as the 30 old items, on Kaggle's free GPUs (`build_render_next.py`). Only what
the models see is rendered: the context clip and the still. `meta3d.json` stores every version's ball path, which is
all the scorer needs.
- **Sweep (72 new items):** sweep 0, 45, 90, …, 315° over the same 300 px tube, so exit curvature runs from 0 to
  1/55 px⁻¹, × speeds 80 / 120 / 160 / 200 px/s × 3 seeds. With the 24 old items that sit on the grid, that makes 96 items =
  8 curvatures × 4 speeds. 240 px/s is left out, because its context would be shorter than LTX's 33 frames.
  Curvature and arc length both grow with the sweep (fixed tube length); say so in the paper.
- **Trolley drop B1 (24 items):** a ball held under a trolley moving at 0 / 80 / 160 / 240 px/s is released.
  The classic error is the straight-down belief (McCloskey, Washburn & Felch 1983). u0 is the control.
- **Pendulum cut A3 (24 items):** the string is cut at the turning point, while descending, at the bottom or while ascending.
  The errors are "falls straight down" and "keeps going round the arc" (Caramazza, McCloskey & Green 1981).
  At the turning point, straight down is correct.
- The prompts say what happens (the clamp opens, the string is cut) but never where the ball goes
  (`pod/common_naive.py`).

## Budget guard (all pods together)
1. **Before each launch:** the batch reserves each live pod's full cap. A pod is only launched if its cap fits in
   what is left of $114, and if the balance covers all live caps. So even if every watcher died, the pods' own
   self-destruct timers would keep the total at or under the sum of the caps.
2. **Rental:** community cloud only. The cheapest A100 80GB comes first, then an RTX PRO 6000 or an H100 PCIe if no
   A100 is free. A pod above $1.80/h is terminated at once. Caps are in dollars, so a dearer GPU just gets fewer hours.
3. **While running:** one `watch-all` process polls every pod each minute. It terminates a pod at its own cap, and it
   terminates **every** batch pod when the batch's spend reaches $114. The batch's spend is the larger of the
   uptime × price total and the drop in the RunPod balance since the batch started. Any other spending in that time,
   such as another thread's pod, counts too, which errs on the safe side.
4. **On each pod:** `selfdestruct.sh` terminates the pod at its cap even if nobody is watching. It also terminates it
   90 min after its stages end.
5. **20-minute safety timer** (`safety_timer.sh`, started by `launch-all`): a pod whose run was never started (for
   example because its address was not approved) is terminated after 20 min.
6. Fixes from the run4 attempts are included: a run can't be started twice, setup runs one copy at a time, logs
   are saved before a pod is terminated, and the cosmos_guardrail 0.3.2 compatibility fix keeps the checker on.

## The one manual step: approving pod addresses
Each pod is reached at its own `<pod-id>-8000.proxy.runpod.net`. This environment allows hosts by exact name only, so
**each of the six pods needs one approval within 20 minutes** of `launch-all`. All six addresses are printed together,
so it is one sitting of six approvals. A pod that is not approved in time is terminated by its safety timer
(cost about $0.45 each).
Adding `*.proxy.runpod.net` under Allowed domains (Project settings → Cloud environment) would avoid this, if the
setting accepts a wildcard. The other thread found it takes exact names only.

## Launch (only after approval)
```
export RUNPOD_API_KEY=... HF_TOKEN=...
bash get_stimuli.sh                                  # the 30 old items -> stim3d/
# the new items -> stim_next/ (rendered on Kaggle, see ../runpod-next/stimuli/README.md)
python orchestrate.py plan-batch                     # the table above; contacts nothing
python demo_mock_batch.py                            # optional rehearsal: guard + all six pods --dry, nothing spent
python orchestrate.py launch-all                     # rents p1-p6; prints the six hosts to approve
python orchestrate.py start-all                      # uploads each bundle, sets up, starts the stages
python orchestrate.py watch-all                      # downloads results as stages end; enforces every cap
python score_next.py all                             # results_next/scored/: models.md, sweep.md, naive.md
```
Pods can also be launched one by one (`launch p3`, `start p3`). p1 to p4 only need the old stimuli, so they can start before
the new renders are ready.

## Probing study (p7, p8; prepared 29 Nov, NOT launched)
Question: where does LTX 13B's impetus bias live? We re-generate clips exactly as in the main runs (same prompts, seeds
and steps), with hooks on the DiT, and look at the video tokens around the ball.
- **What is kept** (`pod/probe_common.py`): every 6th of LTX's 48 blocks (8 blocks) and every 8th block of both Wan
  experts, at denoising steps 12 and 24 of 40, prompted branch of CFG only. Context latent frames: the 3×3 token mean
  at the ball's true position. Post-exit latent frames: a 7×7 (LTX, 32 px tokens) or 11×11 (Wan, 16 px tokens) window
  centred between the true and the impetus path. About 3.5 GB (LTX) and 4.5 GB (Wan); it stays on the pod.
- **Probes** (`pod/stage_probe_fit.py`, on the pod): ridge regression, nested cross-validation with whole items held out.
  In the tube: position, velocity, acceleration and curvature of the true path (LTX only; Wan sees one still).
  After the exit, at the generated ball: the tube's signed exit curvature, speed, the made-up ball's velocity and the
  clip's bend; the same exit curvature at the true path; a shuffled-items control; and whether the decoded curvature
  goes with how much each clip bends (`r_pred_bend`).
- **Ablation** (`pod/stage_probe_ablate.py`, LTX only): the exit-curvature direction of the 3 best blocks is set to its
  mean in all post-exit tokens at every step; a random direction is the control. 30 items × 2 seeds × 2 conditions.
  If the bend drops with the real direction and not with the random one, that direction carries the bias.
  This is a simple one-direction projection, not a full concept-erasure method; say so in the paper.
- **Expected result:** curvature decodable from the post-exit tokens in both models; in LTX it should go with the clip's
  bend and its removal should straighten the path. In Wan, decodable but unused would point to the decoder side.
- Hours: LTX ~60 s/clip with hooks (measured 54 s without), Wan ~7.6 min/clip; the probes run on the CPU in minutes.
- Rehearsed with `--dry` (planted signals are recovered: exit curvature r² 0.75, velocity r² 0.5-0.6, shuffled < 0).
- Launch, after the go-ahead: `python orchestrate.py launch p7` (and `p8`), approve the address, `start`, `watch`.

## Round 2 (30 Nov, $40 approved): q1 LTX controls, q2 HunyuanVideo completion, q3 Kandinsky
Round 1 (p1-p9) spent $59.73 (balance $128.36 -> $68.63, including ~$5 of the other thread's run4). The p9
neutral-prompt clips and p3's Kandinsky clips were lost: both pods finished and removed themselves 90 min later while
this session was down. Round 2 has its own guard (state key `batch_r2`, $40, stop at $39); round 1 does not count.

| Pod | Stages (in order) | Est. | Cap |
|---|---|---|---|
| q1 | 13B 'a metal tube' (prompt confound) → 2B on the 30 items (same pod) → 13B and 2B on 24 matched-height items → 13B with no 'curved' and no direction | ~5.6 h | $10 |
| q2 | HunyuanVideo 1.5: the 58 clips p3 did not reach (10 min/clip), straight controls first (`--first straight,c90,spiral`) | ~10.3 h | $15.50 |
| q3 | Kandinsky 5 Lite, 90 clips; speed unknown, the cap bounds it | ~4.4 h | $9 |

- **Matched-height items** (`../runpod-next/stimuli/make_matched.py`): in the 30 items, seeds 1 and 3 exit high in
  the image and bend down, seed 2 exits low and bends up, so both bend towards the middle of the image. The 24 new
  items put every exit at mid height (like the straight tubes) and make each c270 / spiral layout twice, bending down
  (odd seeds 11-15) or up (even seeds 12-16), at 120 and 200 px/s. "Falls down the image" predicts bending only for
  down, "drifts to the middle" predicts none, keeping the tube's curve predicts both. Only c270 and spiral fit in the
  frame both ways at that height. Rendered here (context only, 16 samples) and sent to q1 while it runs
  (`stim_matched.zip`; its matched stages wait for it).
- **Results are held until each pod's cap** (`hold="cap"`, selfdestruct.sh's 2nd argument) instead of 90 min, and a
  timer on the pod removes it 30 min after boot if no run was started (`DOCKER_ARGS`), so neither a dead watcher nor an
  unapproved address can lose results or leave a pod idling for long. The caps add up to $34.50 < $39.
- Rehearsed with `demo_mock_r2.py` (guard, three pods in --dry mode, the late stim_matched.zip upload, q2's skip list).
- Scoring: `score_next.py models` (pools p3+q2 Hunyuan, q3 Kandinsky, the q1 controls), then `controls` (prompt
  table, by layout) and `matched` (down vs up at matched height).
