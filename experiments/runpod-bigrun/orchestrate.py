#!/usr/bin/env python3
"""Runs the slide 21 big run on Runpod from this workspace, with a budget guard.
Follow-up runs 3-5 (25 Nov, not launched) are held under $10 IN TOTAL by the follow-up guard (FOLLOWUP_CAP).

  python orchestrate.py plan                 # what would run, estimated hours and cost (no spending)
  python orchestrate.py bundle               # write bundle.zip, exactly what `start` uploads (no spending)
  python orchestrate.py launch run1          # rent the pod (prints the pod's web address to allow)
  python orchestrate.py start run1           # upload code + stimuli, install, start the stages on the pod
  python orchestrate.py watch run1           # poll; fetch results as stages finish; enforce the budget; terminate at the end
  python orchestrate.py terminate            # stop all billing for this run's pod now
  python orchestrate.py status

Budget guard (all three apply):
  1. before launch: refuse if the Runpod balance is below the run's estimate, or if the run's cap would push total
     spend past TOTAL_CAP;
  2. while running: every minute, spend = balance at launch - balance now (and uptime x hourly price, whichever is
     higher); at the run's cap the pod is terminated straight away;
  3. on the pod: each stage has a time limit (run_stages.sh), after which the next stage starts;
  4. backstop on the pod (selfdestruct.sh), if this watcher dies: the pod terminates itself at the run's cap
     (cap / hourly price after launch) or 90 min after its stages end.
The pod is terminated (not just stopped) after each run, so nothing bills between runs. Results are downloaded
as each stage ends, so a terminated pod never loses finished work; a stopped stage resumes where it left off."""
import base64, contextlib, fcntl, glob, io, json, os, re, secrets, shutil, subprocess, sys, time, zipfile
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")
RESULTS = os.path.join(HERE, "results")
EXP = os.path.dirname(HERE)                                          # experiments/
STIM = os.environ.get("STIM_DIR", os.path.join(HERE, "stim3d"))     # v2 renders (768x512, 24 fps): get_stimuli.sh
# the repo's own scoring code, copied into the bundle at the same relative paths (pod/common.py imports it)
SRC = {"src/analyze.py": "analyze.py", "src/pilot/analyze_v2.py": "pilot/analyze_v2.py",
       "src/pilot/v2/vjepa2/vjepa_probe.py": "pilot/v2/vjepa2/vjepa_probe.py"}
TOTAL_CAP = 28.0                       # USD over both runs; leaves $2 of the $30 untouched
GPUS = ["NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB",     # community cloud, cheapest first
        "NVIDIA RTX PRO 6000 Blackwell Server Edition",        # 96 GB, $1.69/h: fallback when no A100 is free
        "NVIDIA H100 PCIe", "NVIDIA H100 80GB HBM3"]
SECURE_GPUS = ["NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB"]    # secure cloud ($2.09/h) when community has none
IMAGE = "runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04"   # only its system Python is used; venvs bring torch
# the venvs get torch 2.14/2.15 (vLLM 0.34 pins 2.14), whose wheels are built for CUDA 13: only hosts whose driver
# supports CUDA 13 can run them, so the pod is only rented on such a host (else torch silently falls back to the CPU)
CUDA_OK = ["13.0", "13.1", "13.2"]

# stage: (what, units, est. hours on one A100 80GB incl. weight download, time limit on the pod, extra args)
STAGES = {
    "vjepa_g":  ("V-JEPA 2 ViT-g (1B): surprise, real vs curving future", "30 items x 5 futures x 4 views", 0.5, 1.0),
    "ltx13b":   ("LTX-Video 13B: continue the 33-frame clip", "30 clips x 3 seeds = 90 videos", 3.0, 4.5),
    "vlm":      ("Qwen2.5-VL 72B (AWQ 4-bit): pick straight / left / right", "30 items x 3 option orders = 90 answers", 0.7, 1.5),
    "cosmos2b": ("Cosmos-Predict2 2B: continue from the still", "30 stills x 2 seeds = 60 videos", 2.5, 3.5),
    "wan22":    ("Wan 2.2 I2V A14B, 480p: continue from the still", "30 stills x 1 seed = 30 videos", 4.0, 6.0),
    # follow-ups proposed 25 Nov (NOT run; need approval). Hours from the 24 Nov run: LTX 13B 54 s/clip, Wan 7.5 min/clip
    "vlm4":         ("Qwen2.5-VL 72B (AWQ): the 300 four-choice diagrams the small VLMs answered", "300 answers", 0.7, 1.5),
    "ltx13b_still": ("LTX-Video 13B from the STILL with Wan's prompt (input-matched control)", "30 stills x 3 seeds = 90 videos", 1.6, 2.5),
    "ltx13b_more":  ("LTX-Video 13B: seeds 3-5", "30 clips x 3 seeds = 90 videos", 1.6, 2.5),
    "wan22_dir":    ("Wan 2.2 with LTX's direction prompt (prompt-matched control)", "30 stills x 1 seed = 30 videos", 3.9, 5.0),
    "wan22_more":   ("Wan 2.2: seeds 1-2", "30 stills x 2 seeds = 60 videos", 7.8, 9.0),
}
# caps raised 23 Nov (run1 14 -> 16, run2 12 -> 11, total still <= 28): community had no A100 at launch time, so
# run1 may run on secure cloud at $2.09/h (~7.1 h ~ $14.8)
RUNS = {"run1": dict(stages=["vjepa_g", "vlm", "ltx13b", "cosmos2b"], setup_h=0.4, cap=16.0, disk=220),
        "run2": dict(stages=["wan22"], setup_h=0.3, cap=11.0, disk=150),
        # both runs on one pod: one proxy host to allow instead of two, one setup instead of two
        "all": dict(stages=["vjepa_g", "vlm", "ltx13b", "cosmos2b", "wan22"], setup_h=0.4, cap=26.5, disk=280),
        # follow-ups proposed 25 Nov (see FOLLOWUPS.md); none launched. ALL of them together are held under
        # FOLLOWUP_CAP ($10) by the follow-up guard below; each run's own cap is cut to what is left of it.
        "run3": dict(stages=["vlm4", "ltx13b_still", "ltx13b_more"], setup_h=0.4, cap=7.0, disk=220),
        "run4": dict(stages=["cosmos2b"], setup_h=0.4, cap=3.0, disk=150, args="--seeds 1", hours={"cosmos2b": 1.3}),
        "run5": dict(stages=["wan22_dir"], setup_h=0.3, cap=7.0, disk=150)}
# (wan22_more, 2 more Wan seeds, ~$11, is not in any run: it cannot fit under the $10 follow-up cap.)

# ---------------- follow-up spending guard: $10 over ALL follow-up runs together (asked for on 25 Nov) ----------------
FOLLOWUP_RUNS = {"run3", "run4", "run5"}
FOLLOWUP_CAP = 10.0                    # USD, hard ceiling over every follow-up run combined
FOLLOWUP_MARGIN = 0.5                  # stop at $9.50: billing settles a few cents late, the watcher polls each minute
FOLLOWUP_BALANCE0 = 131.09             # Runpod balance after the 24 Nov run; any drop below it counts as follow-up spend
FOLLOWUP_MAX_PRICE = 1.40              # USD/h: follow-ups rent only community A100s; a dearer pod is terminated at once
FOLLOWUP_GPUS = ["NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB"]
PRICE = 1.19                            # USD/h, A100 80GB PCIe community (catalog, 23 Nov 2026); SXM is 1.39

# ---------------- Nov 2026 batch: six pods IN PARALLEL on the ~$130 credit (see BATCH130.md; nothing launched) ----------------
# Stage speeds measured on A100 80GB: LTX 13B 54 s/clip and Wan 2.2 7.5 min/clip (24 Nov), Cosmos-Predict2 2B 8.5 min/clip
# (29 Nov, run4). HunyuanVideo 1.5, CogVideoX and Kandinsky 5 have not run here yet: their hours are estimates, and each
# stage's time limit and each pod's money cap bound them whatever their real speed.
STAGES.update({
    "hunyuan15":    ("HunyuanVideo 1.5 I2V (8.3B), 61 frames from the still", "30 stills x 3 seeds = 90 videos", 4.5, 5.5),
    "kandinsky5":   ("Kandinsky 5.0 I2V Lite (2B), 61 frames from the still", "30 stills x 3 seeds = 90 videos", 2.3, 3.0),
    "cogvideox":    ("CogVideoX-5B I2V, 49 frames at 8 fps from the still", "30 stills x 3 seeds = 90 videos", 4.5, 5.5),
    "ltx13b_naive": ("LTX-Video 13B on trolley drop + pendulum cut (33 context frames)", "48 items x 3 seeds = 144 videos", 2.2, 3.0),
    "wan22_naive":  ("Wan 2.2 I2V on trolley drop + pendulum cut (still)", "48 stills x 1 seed = 48 videos", 6.0, 7.0),
    "vlm_naive":    ("Qwen2.5-VL 72B on trolley drop + pendulum cut", "48 items x 3 orders = 144 answers", 0.6, 1.2),
})
# probing study (asked for 29 Nov; prepared, NOT launched): what LTX 13B (bends) and Wan 2.2 (doesn't) encode about the
# ball inside the DiT. See BATCH130.md and pod/probe_common.py. LTX capture ~60 s/clip, Wan ~7.6 min/clip (hooks add ~1%).
STAGES.update({
    "probe_ltx":     ("LTX 13B again with hooks: ball tokens at 8 blocks x 2 steps", "30 clips x 3 seeds = 90 videos + tokens", 1.8, 2.5),
    "probe_fit_ltx": ("linear probes on LTX's tokens (position, velocity, curvature, exit curvature, bend)", "16 block-steps", 0.4, 1.0),
    "probe_ablate":  ("LTX 13B with the exit-curvature direction projected out (vs a random direction)", "30 items x 2 seeds x 2 = 120 videos", 2.0, 2.8),
    "probe_wan":     ("Wan 2.2 again with hooks: ball tokens at 10 blocks (2 experts) x 2 steps", "30 stills x 1 seed = 30 videos + tokens", 4.1, 5.0),
    "probe_fit_wan": ("linear probes on Wan's tokens", "10 block-steps", 0.3, 0.8),
})
# prompt-confound control (asked for 29 Nov): every LTX prompt said "a curved metal tube", the straight tube included
STAGES["ltx13b_neutral"] = ("LTX-Video 13B, same as ltx13b but the prompt says 'a metal tube' (no 'curved')",
                            "30 clips x 3 seeds = 90 videos", 1.6, 2.5)
BATCH_RUNS = {"p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9"}
BATCH_CAP = 115.0                      # USD over ALL batch pods together; ~$15 of the ~$130 credit stays as reserve
BATCH_MARGIN = 1.0                     # stop at $114: billing settles late and 6 pods bill at once
BATCH_MAX_PRICE = 1.80                 # USD/h; a dearer pod is terminated at once. Caps are in dollars, so a dearer GPU
BATCH_EST_PRICE = 1.40                 #   just gets fewer hours. Estimates use $1.40/h (A100 SXM community was $1.39)
BATCH_GPUS = ["NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB",         # community cloud only, cheapest first;
              "NVIDIA RTX PRO 6000 Blackwell Server Edition",           # 6 pods at once may not find 6 free A100s
              "NVIDIA H100 PCIe"]
STIM_NEXT = os.environ.get("STIM_NEXT_DIR", os.path.join(HERE, "stim_next"))   # new items: ../runpod-next/stimuli
STIM_2D = os.environ.get("STIM_2D_DIR", os.path.join(HERE, "stim2d"))
STIM_SEG = os.environ.get("STIM_SEG_DIR", os.path.join(HERE, "stim_segment"))   # ../runpod-next/stimuli/make_segment.py
STIM_MIR = os.environ.get("STIM_MIR_DIR", os.path.join(HERE, "stim_mirror"))     # ../runpod-next/stimuli/make_mirror.py
STIM_MATCHED_ = os.environ.get("STIM_MATCHED_DIR", os.path.join(HERE, "stim_matched"))          # ../../stimgen/stimgen.py --families A1,A2,A3,B1
RESULTS_NEXT = os.path.join(HERE, "results_next")                               # results_next/<run>/<stage>/...
COSMOS_DONE = os.environ.get("COSMOS_DONE_DIR", "/mnt/project-files/bigrun-results/cosmos2b")  # run4's clips, skipped
# stage_args: extra arguments per stage; "@old" / "@next:A1" / "@next:B1,A3" expand to the item ids in STIM / STIM_NEXT.
# stim: which stimulus folders go into the pod's bundle. skip_from: clips already made elsewhere are not made again.
RUNS.update({
    # step 1: firm up the weak results
    "p1": dict(stages=["wan22_more"], setup_h=0.3, cap=14.0, disk=150, stim=["old"]),
    "p2": dict(stages=["cosmos2b"], setup_h=0.3, cap=15.0, disk=150, stim=["old"], hours={"cosmos2b": 8.5},
               limits={"cosmos2b": 9.5}, stage_args={"cosmos2b": "--seeds 2"}, skip_from={"cosmos2b": COSMOS_DONE},
               units={"cosmos2b": "30 stills x 2 seeds = 60 videos, minus run4's"}),
    # step 2: more video model families, all from the same still + prompt as Wan and Cosmos
    "p3": dict(stages=["hunyuan15", "kandinsky5"], setup_h=0.5, cap=14.0, disk=200, stim=["old"]),
    "p4": dict(stages=["cogvideox", "ltx13b_still"], setup_h=0.4, cap=12.0, disk=200, stim=["old"]),
    # step 3: curvature x speed sweep (72 new tube items + the 24 old ones = 96 grid cells x 6 LTX seeds)
    "p5": dict(stages=["ltx13b", "ltx13b_more", "vlm"], setup_h=0.4, cap=16.0, disk=220, stim=["old", "next:A1"],
               hours={"ltx13b": 6.5, "ltx13b_more": 1.35, "vlm": 0.8}, limits={"ltx13b": 8.0, "vlm": 1.5},
               stage_args={"ltx13b": "--seeds 6 --items @next:A1", "ltx13b_more": "--items @old:A1"},
               units={"ltx13b": "72 new grid items x 6 seeds = 432 videos", "ltx13b_more": "30 old items x seeds 3-5 = 90 videos",
                      "vlm": "102 tube items x 3 orders = 306 answers"}),
    # step 4: other naive-physics errors (trolley drop: straight-down belief; pendulum cut)
    "p6": dict(stages=["ltx13b_naive", "vlm_naive", "wan22_naive"], setup_h=0.4, cap=16.0, disk=220,
               stim=["next:B1,A3"]),
    # probing study: NOT launched; needs its own go-ahead
    "p7": dict(stages=["probe_ltx", "probe_fit_ltx", "probe_ablate"], setup_h=0.4, cap=9.0, disk=200, stim=["old"]),
    "p8": dict(stages=["probe_wan", "probe_fit_wan"], setup_h=0.3, cap=9.0, disk=200, stim=["old"]),
    "p9": dict(stages=["ltx13b_neutral"], setup_h=0.4, cap=5.0, disk=150, stim=["old"]),
})

# ---------------- round 2 (30 Nov 2026, $40 approved): the batch guard now covers ONLY q1-q3 ----------------
# p1-p9 are all terminated. Their books stay in state.json under "batch"; round 2 has its own start balance
# (state key "batch_r2") and its own $40 cap. Pods now keep their results until their cap (not 90 min) and stop
# themselves 30 min after launch if never started (see launch()).
STAGES.update({
    "ltx2b":          ("LTX-Video 2B (0.9.5, fp16) on the 30 items, the Oct 2B protocol, same pod as the 13B controls",
                       "30 clips x 3 seeds = 90 videos", 0.5, 1.2),
    "ltx13b_matched": ("LTX-Video 13B on the 24 matched-height items (exit at mid height, bends up or down)",
                       "24 items x 3 seeds = 72 videos", 1.2, 2.0),
    "ltx2b_matched":  ("LTX-Video 2B on the 24 matched-height items", "24 items x 3 seeds = 72 videos", 0.4, 1.0),
    "ltx13b_nodir":   ("LTX-Video 13B, prompt with no 'curved' and no direction", "30 clips x 3 seeds = 90 videos", 1.5, 2.0),
})
ROUND1_RUNS = BATCH_RUNS
RUNS.update({
    # LTX controls: prompt confound first, then the layout test (2B baseline + matched-height items), then no direction
    "q1": dict(stages=["ltx13b_neutral", "ltx2b", "ltx13b_matched", "ltx2b_matched", "ltx13b_nodir"], setup_h=0.4,
               cap=10.0, disk=220, stim=["old"], hold="cap"),
    # HunyuanVideo 1.5: the 58 clips p3 did not reach (10 min/clip on p3), straight controls first
    "q2": dict(stages=["hunyuan15"], setup_h=0.4, cap=15.5, disk=150, stim=["old"], hold="cap",
               hours={"hunyuan15": 9.9}, limits={"hunyuan15": 10.6}, stage_args={"hunyuan15": "--first straight,c90,spiral"},
               skip_from={"hunyuan15": os.path.join(RESULTS_NEXT, "p3", "hunyuan15")},
               units={"hunyuan15": "58 stills x seeds missing after p3 (straight first)"}),
    # Kandinsky 5 Lite again (p3's clips were lost); speed unknown, the cap bounds it
    "q3": dict(stages=["kandinsky5"], setup_h=0.4, cap=9.0, disk=150, stim=["old"], hold="cap",
               hours={"kandinsky5": 4.0}, limits={"kandinsky5": 5.6}),
})
BATCH_RUNS = {"q1", "q2", "q3"}
BATCH_CAP = 40.0                       # approved 30 Nov: "budget is 40$"; stop at $39
BATCH_KEY = "batch_r2"

# ---------------- round 3 (5 Dec 2026): straight end section, ONE pod; needs its own approval before launch --------
# q1-q3 are terminated; their books are in the round-2 state. r1's guard has its own start balance (state "batch_r3").
STAGES.update({
    "ltx13b_segment": ("LTX-Video 13B, prompt 'a metal tube', on the 40 straight-end-section items (c270 + L px straight)",
                       "40 items x 3 seeds = 120 videos", 1.9, 2.6),     # 54 s/clip on an A100 (24 Nov, 30 Nov)
    "ltx2b_segment":  ("LTX-Video 2B, prompt 'a metal tube', on the same 40 items", "40 items x 3 seeds = 120 videos", 0.7, 1.2),
    "ltx2b_neutral":  ("LTX-Video 2B, prompt 'a metal tube', on the 30 v2 items (pairs with ltx13b_neutral)",
                       "30 items x 3 seeds = 90 videos", 0.5, 1.0),
})
RUNS.update({
    # the bundle holds the 40 segment items AND the 30 v2 items (both under stim3d/A1); stage_args pick each stage's
    "r1": dict(stages=["ltx13b_segment", "ltx2b_segment", "ltx2b_neutral"], setup_h=0.4, cap=6.2, disk=150,   # cap: $7 approved - $0.71 lost on r1#1
               stim=["seg", "old"], hold="cap",
               stage_args={"ltx13b_segment": "--items c270L", "ltx2b_segment": "--items c270L", "ltx2b_neutral": "--items @old"}),
})
BATCH_RUNS = {"r1"}
BATCH_CAP = 8.0                        # approved 5 Dec ("13B and 2B, cap $7"); stop at $7
BATCH_KEY = "batch_r3"

# ---------------- round 4 (5 Dec 2026): mirrored layouts + matched-height 13B with the neutral prompt, ONE pod -------
STAGES.update({
    "ltx13b_matched_neutral": ("LTX-Video 13B, 'a metal tube', on the 24 matched-height items", "24 items x 3 seeds = 72 videos", 1.1, 1.6),
    "ltx13b_mirror": ("LTX-Video 13B, original prompt, on the 30 v2 items mirrored top-to-bottom", "30 items x 3 seeds = 90 videos", 1.35, 2.0),
    "ltx2b_mirror":  ("LTX-Video 2B, original prompt, on the 30 mirrored items", "30 items x 3 seeds = 90 videos", 0.4, 0.8),
})
RUNS.update({
    "r2": dict(stages=["ltx13b_matched_neutral", "ltx2b_mirror", "ltx13b_mirror"], setup_h=0.4, cap=6.0, disk=150,
               stim=["matched", "mirror"], hold="cap",
               stage_args={"ltx13b_matched_neutral": "--items _s11,_s12,_s13,_s14,_s15,_s16",
                           "ltx2b_mirror": "--items _s21,_s22,_s23", "ltx13b_mirror": "--items _s21,_s22,_s23"}),
})
BATCH_RUNS = {"r2"}
BATCH_CAP = 7.0                        # approved 5 Dec (matched rerun + mirror, "cap $6 total"); stop at $6
BATCH_KEY = "batch_r4"

# ---------------- round 5 (5 Dec 2026, approved: '+3 seeds everywhere, ~$12.50', caps $15): consolidation, NEW seeds on existing scenes only -------
# Seeds j = 6-8 on every scene (no earlier run used j >= 6), plus j = 9-14 on the 12 straight controls (original + mirror).
# Each set keeps the prompt it was run with, so the clips pool with the earlier ones. Two pods in parallel.
_n = lambda clips, s_per_clip: round(clips * s_per_clip / 3600, 2)
STAGES.update({
    "c13_orig":     ("13B, original prompt, 30 v2 items, seeds 6-8", "90 videos", _n(90, 53), 2.0),
    "c13_mirror":   ("13B, original prompt, 30 mirrored items, seeds 6-8", "90 videos", _n(90, 53), 2.0),
    "c13_straight": ("13B, original prompt, 12 straight controls (v2 + mirror), seeds 9-14", "72 videos", _n(72, 53), 1.6),
    "c13_matched":  ("13B, original prompt, 24 matched-height items, seeds 6-8", "72 videos", _n(72, 53), 1.6),
    "c13_segment":  ("13B, 'a metal tube', 40 straight-end-section items, seeds 6-8", "120 videos", _n(120, 53), 2.5),
    "c2_orig":      ("2B, original prompt, 30 v2 items, seeds 6-8", "90 videos", _n(90, 17), 0.8),
    "c2_mirror":    ("2B, original prompt, 30 mirrored items, seeds 6-8", "90 videos", _n(90, 17), 0.8),
    "c2_straight":  ("2B, original prompt, 12 straight controls, seeds 9-14", "72 videos", _n(72, 17), 0.7),
    "c2_matched":   ("2B, original prompt, 24 matched-height items, seeds 6-8", "72 videos", _n(72, 17), 0.7),
    "c2_segment":   ("2B, 'a metal tube', 40 straight-end-section items, seeds 6-8", "120 videos", _n(120, 17), 1.0),
})
S68, S914 = "--seed-start 6 --seeds 3", "--seed-start 9 --seeds 6"
RUNS.update({
    "c1": dict(stages=["c13_straight", "c2_straight", "c13_orig", "c13_mirror", "c2_mirror"], setup_h=0.4,
               cap=7.5, disk=220, stim=["old", "mirror"], hold="cap",
               stage_args={"c13_straight": f"--items straight {S914}", "c2_straight": f"--items straight {S914}",
                           "c13_orig": f"--items @old {S68}",
                           "c13_mirror": f"--items _s21,_s22,_s23 {S68}", "c2_mirror": f"--items _s21,_s22,_s23 {S68}"}),
    "c2": dict(stages=["c13_matched", "c2_matched", "c2_orig", "c13_segment", "c2_segment"], setup_h=0.4,
               cap=7.5, disk=220, stim=["matched", "seg", "old"], hold="cap",
               stage_args={"c13_matched": f"--items _s11,_s12,_s13,_s14,_s15,_s16 {S68}", "c2_matched": f"--items _s11,_s12,_s13,_s14,_s15,_s16 {S68}",
                           "c2_orig": f"--items @old {S68}",
                           "c13_segment": f"--items c270L {S68}", "c2_segment": f"--items c270L {S68}"}),
})
BATCH_RUNS = {"c1", "c2"}
BATCH_CAP = 16.0                       # stop at $15 (the two caps)
BATCH_KEY = "batch_r5"
LATE_RUNS = {"r1", "r2", "c1", "c2", "l1"}   # results always under results_next/<run>, whichever round is the batch now

# ---------------- round 6 (5 Dec 2026, approved "do it too, leave 3$ on the balance"): new layouts, ONE pod ----------
# Cap: balance at 16:20 ($29.74) - caps of r2, c1, c2 ($21) - $3 floor = $5.74. run_layouts.sh re-checks it at launch.
STIM_LAY = os.environ.get("STIM_LAY_DIR", os.path.join(HERE, "stim_layouts"))
STAGES.update({
    "l2":  ("LTX-Video 2B, original prompt, 60 new layouts (exit left / +15 / -15 deg, both bends)", "180 videos", 0.85, 1.3),
    "l13": ("LTX-Video 13B, original prompt, 60 new layouts", "180 videos", 2.65, 3.3),
})
RUNS.update({"l1": dict(stages=["l2", "l13"], setup_h=0.4, cap=5.7, disk=220, stim=["lay"], hold="cap")})
if os.environ.get("ROUND") == "6":
    BATCH_RUNS = {"l1"}; BATCH_CAP = 6.7; BATCH_KEY = "batch_r6"

# ---------------- round 7 (6 Dec 2026, approved "run the missing data for rotated for 13B", "no need to keep 3$"):
# l1's 13B clips were lost (cap hit before the stage was zipped). Rerun l13 alone, same seeds 0-2. The stage limit
# (2.9 h) + setup ends well inside the cap even at the $1.80/h price ceiling, so the zip always lands before the cap.
RUNS.update({"l3": dict(stages=["l13"], setup_h=0.4, cap=6.0, disk=150, stim=["lay"], hold="cap", limits={"l13": 2.9})})
LATE_RUNS.add("l3")
if os.environ.get("ROUND") == "7":
    BATCH_RUNS = {"l3"}; BATCH_CAP = 7.3; BATCH_KEY = "batch_r7"


# ---------------- round 8 (6 Dec 2026, approved "generate more using the last money, make sure to save generated clips
# even if the tokens reach 0"): LTX 13B, new seeds on the 6 straight items only. Balance $2.51. The cap keeps a few cents
# on the balance; pull_clips.py copies each clip off the pod the moment it is written, so a stop at $0 loses nothing.
STAGES.update({"ltx13b_straight": ("LTX-Video 13B, seeds 3+ on the 6 straight items (seed-major)", "6 x as many seeds as fit", 1.2, 3.0)})
RUNS.update({"st1": dict(stages=["ltx13b_straight"], setup_h=0.4, cap=float(os.environ.get("ST1_CAP", "2.40")), disk=80,
                         stim=["old:A1"], hold="cap")})
LATE_RUNS.add("st1")
if os.environ.get("ROUND") == "8":
    TOTAL_CAP = 2.50

def key():
    """RUNPOD_API_KEY from the environment (set in the cloud environment's settings), else ~/.runpod/config.toml."""
    if os.environ.get("RUNPOD_API_KEY"):
        return os.environ["RUNPOD_API_KEY"]
    return re.search(r'api_key\s*=\s*"([^"]+)"', open(os.path.expanduser("~/.runpod/config.toml")).read()).group(1)


def gq(q, v=None):
    r = requests.post("https://api.runpod.io/graphql", json={"query": q, "variables": v or {}},
                      headers={"Authorization": f"Bearer {key()}"}, timeout=60)
    d = r.json()
    if d.get("errors"):
        raise RuntimeError(d["errors"])
    return d["data"]


def balance():
    return float(gq("{ myself { clientBalance } }")["myself"]["clientBalance"])


@contextlib.contextmanager
def locked():
    """One writer at a time on state.json: `watch-all`, a `safety_timer.sh` and a manual `terminate` may overlap."""
    with open(STATE + ".lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def load():
    return json.load(open(STATE)) if os.path.exists(STATE) else {"runs": {}}


def save(s):
    tmp = STATE + ".tmp"; json.dump(s, open(tmp, "w"), indent=1); os.replace(tmp, STATE)


def hours(run, st):
    return RUNS[run].get("hours", {}).get(st, STAGES[st][2])


def limit(run, st):
    return RUNS[run].get("limits", {}).get(st, STAGES[st][3])


def est(run):
    R = RUNS[run]; h = R["setup_h"] + sum(hours(run, s) for s in R["stages"])
    p = BATCH_EST_PRICE if run in BATCH_RUNS else FOLLOWUP_MAX_PRICE if run in FOLLOWUP_RUNS else PRICE
    return h, h * p


def followup_spent(s, b=None):
    """Money spent on follow-ups so far: the larger of (a) what this machine's state records for follow-up runs and
    (b) the drop of the Runpod balance below FOLLOWUP_BALANCE0. (b) works even on a fresh machine with no state.json,
    and it counts ANY Runpod spending since 24 Nov against the cap, which errs on the safe side."""
    rec = sum(r.get("spent", 0) for n, r in s["runs"].items() if n in FOLLOWUP_RUNS)
    if b is None:
        b = balance()
    return round(max(rec, FOLLOWUP_BALANCE0 - b), 2)


def followup_left(s, b=None):
    return round(FOLLOWUP_CAP - FOLLOWUP_MARGIN - followup_spent(s, b), 2)


# ---------------- batch guard: BATCH_CAP over all batch pods together, however many run at once ----------------
def is_batch(name):
    return name.split("#")[0] in BATCH_RUNS        # "p3#1" = an earlier, terminated pod of p3 (kept for the books)


def batch_spent(s, b=None):
    """Money spent by the batch: the larger of (a) the spend recorded for batch pods and (b) the drop of the Runpod
    balance since the batch's first launch (s["batch"]["balance0"]). (b) also counts any other Runpod spending in that
    time (e.g. another thread's pod), which errs on the safe side."""
    rec = sum(r.get("spent", 0) for n, r in s["runs"].items() if is_batch(n))
    b0 = s.get(BATCH_KEY, {}).get("balance0")
    if b0 is None:
        return round(rec, 2)
    if b is None:
        b = balance()
    return round(max(rec, b0 - b), 2)


def batch_reserved(s):
    """Money the batch may still spend in the worst case: every live pod runs to its cap, finished pods count what they
    spent. A launch is refused if its cap does not fit next to this, so the caps together never pass BATCH_CAP, even if
    no watcher is running (each pod's own self-destruct timer enforces its cap)."""
    return round(sum(r.get("spent", 0) if r.get("terminated") else max(r.get("cap", 0), r.get("spent", 0))
                     for n, r in s["runs"].items() if is_batch(n)), 2)


def batch_left(s, b=None):
    return round(BATCH_CAP - BATCH_MARGIN - max(batch_spent(s, b), batch_reserved(s)), 2)


def plan():
    tot_h = tot_c = 0
    for run, R in RUNS.items():
        if run in BATCH_RUNS:
            continue
        h, c = est(run)
        if run != "all": tot_h += h; tot_c += c
        print(f"\n{run}  (cap ${R['cap']:.0f}, pod disk {R['disk']} GB)  setup + downloads ~{R['setup_h']} h")
        for s in R["stages"]:
            what, units, eh, lim = STAGES[s]; eh = R.get("hours", {}).get(s, eh)
            if R.get("args"): units = f"{units} [{R['args']}]"
            print(f"  {s:9s} {what:58s} {units:38s} ~{eh:.1f} h  ~${eh * PRICE:.2f}  (limit {lim} h)")
        print(f"  total ~{h:.1f} h  ~${c:.2f}")
    print(f"\nall runs ~{tot_h:.1f} h ~${tot_c:.2f}; hard cap over runs 1-2 ${TOTAL_CAP}")
    fu = [(r, est(r)[1]) for r in RUNS if r in FOLLOWUP_RUNS]
    print(f"follow-ups ({', '.join(f'{r} ~${c:.2f}' for r, c in fu)}) are held under ${FOLLOWUP_CAP:.0f} IN TOTAL "
          f"(stop at ${FOLLOWUP_CAP - FOLLOWUP_MARGIN:.2f}); a run that does not fit in what is left is refused")
    plan_batch()


def plan_batch():
    print(f"\n=== Nov 2026 batch: {len(BATCH_RUNS)} pods in parallel, estimates at ${BATCH_EST_PRICE}/h ===")
    th = tc = tcap = longest = 0
    for run in sorted(BATCH_RUNS):
        R = RUNS[run]; h, c = est(run); th += h; tc += c; tcap += R["cap"]; longest = max(longest, h)
        print(f"\n{run}  ~{h:.1f} h  ~${c:.2f}   cap ${R['cap']:.0f} (= {R['cap'] / BATCH_EST_PRICE:.1f} h at ${BATCH_EST_PRICE}/h)"
              f"   setup ~{R['setup_h']} h   stimuli {'+'.join(R['stim'])}")
        for s in R["stages"]:
            what, units = STAGES[s][:2]; units = R.get("units", {}).get(s, units); a = R.get("stage_args", {}).get(s, "")
            a = re.sub(r"@(\S+)", lambda m: f"<{len(expand_ids(m.group(1)))} ids>", a)
            print(f"  {s:13s} {what:66s} {units:36s} ~{hours(run, s):.1f} h (limit {limit(run, s)} h) {a}")
    print(f"\nbatch: ~{th:.1f} pod-hours ~${tc:.2f}; caps add up to ${tcap:.0f} (hard cap ${BATCH_CAP:.0f}, stop at "
          f"${BATCH_CAP - BATCH_MARGIN:.0f}); wall clock ~{longest:.1f} h with all pods in parallel, vs ~{th:.1f} h one after another")
    if tcap > BATCH_CAP - BATCH_MARGIN:
        print("WARNING: the caps add up to more than the batch cap: the last launches will be refused")


def spent_total(s):
    return sum(r.get("spent", 0) for r in s["runs"].values())


# the pod's start command: the job server, plus a timer ON THE POD that removes the pod 30 min after boot unless a run
# was started (start() writes /workspace/job/STARTED first). So a pod nobody starts (address never approved, or this
# machine gone) costs at most ~30 min, even with no watcher and no safety_timer.sh running here.
DOCKER_ARGS = ("bash -c 'echo $SRV_B64 | base64 -d > /server.py && mkdir -p /workspace/job && "
               "(sleep 1800; [ -f /workspace/job/STARTED ] || runpodctl remove pod $RUNPOD_POD_ID || "
               "curl -s https://api.runpod.io/graphql -H \"Authorization: Bearer $RUNPOD_API_KEY\" "
               "-H \"Content-Type: application/json\" -d \"{\\\"query\\\": \\\"mutation { podTerminate(input: "
               "{podId: \\\\\\\"$RUNPOD_POD_ID\\\\\\\"}) }\\\"}\") > /workspace/notstarted.log 2>&1 & "
               "JOB_DIR=/workspace/job python3 /server.py'")


def launch(run):
    with locked():
        s = load(); h, c = est(run); b = balance(); batch = run in BATCH_RUNS
        if run in s["runs"] and not s["runs"][run].get("terminated"):
            sys.exit(f"STOP: {run} already has a live pod ({s['runs'][run]['pod']}); terminate it first")
        if run in s["runs"]:                       # relaunch: keep the old pod's record (its spending still counts)
            n = 1
            while f"{run}#{n}" in s["runs"]: n += 1
            s["runs"][f"{run}#{n}"] = s["runs"].pop(run)
        print(f"balance ${b:.2f}; {run} estimate ~{h:.1f} h ~${c:.2f}; cap ${RUNS[run]['cap']}; spent so far ${spent_total(s):.2f}")
        cap_eff = RUNS[run]["cap"]
        if batch:
            s.setdefault(BATCH_KEY, {}).setdefault("balance0", b)
            left = batch_left(s, b)
            live = sum(max(r.get("cap", 0) - r.get("spent", 0), 0) for n, r in s["runs"].items()
                       if n in BATCH_RUNS and not r.get("terminated"))
            print(f"batch guard: spent ${batch_spent(s, b):.2f}, reserved ${batch_reserved(s):.2f} of ${BATCH_CAP:.0f}; "
                  f"${left:.2f} free for new pods")
            if cap_eff > left:
                sys.exit(f"STOP: {run}'s cap ${cap_eff:.2f} does not fit in the ${left:.2f} left of the batch cap; nothing launched")
            if b < live + cap_eff + 1.0:
                sys.exit(f"STOP: balance ${b:.2f} cannot cover the live pods' remaining caps (${live:.2f}) + {run}'s cap; nothing launched")
        elif b < c * 1.2:
            sys.exit("STOP: balance is below the estimate + 20%; nothing launched")
        elif run in FOLLOWUP_RUNS:
            left = followup_left(s, b)
            print(f"follow-up guard: spent ${followup_spent(s, b):.2f} of ${FOLLOWUP_CAP:.0f}; ${left:.2f} left before the ${FOLLOWUP_MARGIN} margin")
            if c > left:
                sys.exit(f"STOP: {run} is estimated at ~${c:.2f} (at ${FOLLOWUP_MAX_PRICE}/h) but only ${left:.2f} of the "
                         f"${FOLLOWUP_CAP:.0f} follow-up budget is left; nothing launched")
            cap_eff = min(cap_eff, left)
        elif spent_total(s) + RUNS[run]["cap"] > TOTAL_CAP:
            sys.exit(f"STOP: this run's cap would pass the total cap ${TOTAL_CAP}; nothing launched")
        token = secrets.token_urlsafe(24)
        srv = base64.b64encode(open(os.path.join(HERE, "pod", "server.py"), "rb").read()).decode()
        q = """mutation($i: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $i) { id costPerHr machine { gpuDisplayName } } }"""
        last = None; p = None
        choices = ([("COMMUNITY", g) for g in BATCH_GPUS] if batch
                   else [("COMMUNITY", g) for g in FOLLOWUP_GPUS] if run in FOLLOWUP_RUNS      # no dearer fallbacks for follow-ups
                   else [("COMMUNITY", g) for g in GPUS] + [("SECURE", g) for g in SECURE_GPUS])
        for cloud, gpu in choices:
            i = dict(cloudType=cloud, gpuCount=1, gpuTypeId=gpu, name=f"slide21-{run}", volumeInGb=RUNS[run]["disk"],
                     containerDiskInGb=30, minVcpuCount=8, allowedCudaVersions=CUDA_OK, minMemoryInGb=100, volumeMountPath="/workspace", ports="8000/http",
                     imageName=IMAGE,
                     dockerArgs=DOCKER_ARGS,
                     env=[dict(key="SRV_B64", value=srv), dict(key="JOB_TOKEN", value=token)]
                         + ([dict(key="HF_TOKEN", value=os.environ["HF_TOKEN"])] if os.environ.get("HF_TOKEN") else []))
            try:
                p = gq(q, {"i": i})["podFindAndDeployOnDemand"]
                if p: break
            except RuntimeError as e:
                last = e; print("  no", cloud, gpu, "->", str(e)[:120])
        if not p:
            sys.exit(f"no GPU available right now for {run} ({last}); nothing launched")
        s["runs"][run] = dict(pod=p["id"], token=token, price=p["costPerHr"], gpu=p["machine"]["gpuDisplayName"],
                              launched=time.time(), balance0=b, spent=0.0, fetched=[], cap=cap_eff)
        save(s)
    limit_price = BATCH_MAX_PRICE if batch else FOLLOWUP_MAX_PRICE if run in FOLLOWUP_RUNS else None
    if limit_price and float(p["costPerHr"]) > limit_price:
        terminate(run)
        sys.exit(f"STOP: the pod costs ${p['costPerHr']}/h, above ${limit_price}/h; terminated straight away")
    print(f"run cap for {run}: ${cap_eff:.2f} (= {cap_eff / float(p['costPerHr']):.1f} h on this pod)")
    print(f"launched {p['id']} ({p['machine']['gpuDisplayName']}, ${p['costPerHr']}/h)")
    print(f"ALLOW HOST: {p['id']}-8000.proxy.runpod.net")
    return p["id"]


def api(run):
    r = load()["runs"][run]
    return f"https://{r['pod']}-8000.proxy.runpod.net", {"X-Job-Token": r["token"]}


def call(run, method, path, **kw):
    base, h = api(run)
    return requests.request(method, base + path, headers=h, timeout=kw.pop("timeout", 120), **kw)


def results_dir(run):
    return os.path.join(RESULTS_NEXT, run) if run in BATCH_RUNS or run in globals().get("LATE_RUNS", ()) else RESULTS


def stim_ids(root, fams=None):
    """Item ids under root/<family>/<item>/ (only folders that hold a meta3d.json)."""
    out = []
    for fam in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if fams and fam not in fams: continue
        for iid in sorted(os.listdir(os.path.join(root, fam))):
            if any(os.path.exists(os.path.join(root, fam, iid, f)) for f in ("meta3d.json", "meta.json")): out.append(iid)
    return out


def stim_spec(spec):
    """'seg' -> (STIM_SEG, None); 'old' -> (STIM, None); 'next:A1' -> (STIM_NEXT, ['A1']); 'old:A1' -> (STIM, ['A1']); '2d:A2' -> (STIM_2D, ['A2'])."""
    where, _, fams = spec.partition(":")
    return {"old": STIM, "next": STIM_NEXT, "2d": STIM_2D, "seg": STIM_SEG, "mirror": STIM_MIR, "matched": STIM_MATCHED_, "lay": globals().get("STIM_LAY")}[where], (fams.split(",") if fams else None)


def expand_ids(spec):
    return stim_ids(*stim_spec(spec))


def bundle(run=None):
    """What the pod receives: pod/ (stage scripts), src/ (the repo's scoring code), stim3d/ (the run's items) and, for
    batch runs, stage_args/<stage>.txt (extra arguments) and stage_args/<stage>.skip (clips already made elsewhere)."""
    R = RUNS.get(run, {})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(os.path.join(HERE, "pod")):
            for f in files:
                if "__pycache__" in root or root.endswith("stage_args"): continue
                p = os.path.join(root, f); z.write(p, os.path.relpath(p, os.path.join(HERE, "pod")))
        for arc, rel in SRC.items():
            z.write(os.path.join(EXP, rel), arc)
        for spec in R.get("stim", ["old"]):
            root, fams = stim_spec(spec)
            if not stim_ids(root, fams):
                sys.exit(f"{run}: no stimuli for '{spec}' in {root} (run get_stimuli.sh / runpod-next/stimuli first)")
            for fam in (fams or sorted(os.listdir(root))):
                for dp, _, files in os.walk(os.path.join(root, fam)):
                    for f in files:
                        p = os.path.join(dp, f)
                        z.write(p, os.path.join("stim2d" if spec.startswith("2d") else "stim3d", os.path.relpath(p, root)))
        for st, a in R.get("stage_args", {}).items():
            z.writestr(f"stage_args/{st}.txt", re.sub(r"@(\S+)", lambda m: ",".join(expand_ids(m.group(1))), a))
        for st, d in R.get("skip_from", {}).items():
            done = sorted(f for f in os.listdir(d) if f.endswith(".mp4")) if os.path.isdir(d) else []
            print(f"{run}/{st}: {len(done)} clips already made in {d} are skipped")
            z.writestr(f"stage_args/{st}.skip", "\n".join(done))
    return buf.getvalue()


def hold_s(run, left):
    """How long a finished pod keeps its results for the watcher: 90 min, or until its cap for hold="cap" runs."""
    return left + 60 if RUNS[run].get("hold") == "cap" else 5400


def start(run):
    for spec in RUNS[run].get("stim", ["old"]):
        if not stim_ids(*stim_spec(spec)):
            sys.exit(f"no stimuli for '{spec}' in {stim_spec(spec)[0]}: run get_stimuli.sh / runpod-next/stimuli first")
    for _ in range(60):                                  # wait for the pod's server
        try:
            if call(run, "GET", "/", timeout=20).status_code == 200: break
        except requests.RequestException:
            pass
        time.sleep(15)
    else:
        sys.exit("pod server did not come up in 15 min; run `terminate` if it stays down")
    if load()["runs"][run].get("started"):
        sys.exit(f"{run} was already started on this pod; not starting it twice")
    data = bundle(run)
    print("upload", call(run, "POST", "/upload?name=bundle.zip", data=data, timeout=600).text, len(data) // 1024, "KB")
    stages = " ".join(f"{s}:{limit(run, s)}" for s in RUNS[run]["stages"])
    need_vlm = "1" if any(x.startswith("vlm") for x in RUNS[run]["stages"]) else "0"
    r = load()["runs"][run]
    left = int(r.get("cap", RUNS[run]["cap"]) / r["price"] * 3600 - (time.time() - r["launched"]))  # seconds until the cap
    if left <= 0:
        terminate(run); sys.exit("STOP: no money left under the cap; pod terminated")
    cmd = (f"cd /workspace/job && python3 -m zipfile -e bundle.zip . && chmod +x *.sh && "
           f"touch STARTED && (nohup bash selfdestruct.sh {left} {hold_s(run, left)} > /dev/null 2>&1 &) && "
           f"{{ NEED_VLM={need_vlm} bash setup.sh > setup.log 2>&1 || "
           f"{{ echo \"$(date +%T) SETUP FAILED (see setup.log)\" >> status.txt; exit 1; }}; }} && "
           f"HF_RESULTS_REPO='{os.environ.get('HF_RESULTS_REPO', '')}' RUN_NAME='{run}' "
           f"STAGE_ARGS='{RUNS[run].get('args', '')}' bash run_stages.sh '{stages}'")
    with locked():
        s = load(); s["runs"][run]["started"] = time.time(); save(s)      # recorded first, so a retry can't start a 2nd copy
    print("start", call(run, "POST", "/run?name=main", data=cmd.encode()).text)


def terminate(run=None):
    with locked():
        s = load()
        for name, r in s["runs"].items():
            if (run is None or name == run) and not r.get("terminated"):
                try:
                    gq("mutation($i: PodTerminateInput!) { podTerminate(input: $i) }", {"i": {"podId": r["pod"]}})
                    print("terminated", name, r["pod"])
                except Exception as e:                        # network error too: say so loudly, retry next poll
                    print("TERMINATE FAILED", name, r["pod"], e, flush=True)
                    continue
                r["terminated"] = time.time(); save(s)


def fetch(run, names):
    """Download results_<stage>.zip files not yet fetched. Never raises: a failure is printed and retried next poll."""
    out = results_dir(run); os.makedirs(out, exist_ok=True)
    for n in names:
        if n in load()["runs"][run]["fetched"]: continue
        try:
            resp = call(run, "GET", f"/file?name={n}", timeout=900)
            if resp.status_code != 200:
                print("not ready", n, resp.status_code, flush=True); continue
            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:            # raises if truncated
                z.extractall(out)
            open(os.path.join(out, n), "wb").write(resp.content)
            with locked():
                s = load(); s["runs"][run]["fetched"].append(n); save(s)
            print(run, "fetched", n, len(resp.content) // 1024, "KB", flush=True)
        except Exception as e:
            print(run, "fetch failed", n, str(e)[:200], flush=True)


def save_logs(run):
    """Keep the pod's logs locally before the pod (and its disk) is terminated."""
    d = os.path.join(results_dir(run), "logs"); os.makedirs(d, exist_ok=True)
    for name in ["status.txt", "setup.log"] + [f"runs_{x}.log" for x in RUNS[run]["stages"]]:
        try:
            r = call(run, "GET", f"/file?name={name}", timeout=60)
            if r.status_code == 200:
                open(os.path.join(d, f"{run}_{name}"), "wb").write(r.content)
        except requests.RequestException:
            pass


def finish(run, why):
    fetch(run, [f"results_{x}.zip" for x in RUNS[run]["stages"]])
    save_logs(run)
    terminate(run); print(f"{run}: {why}, pod terminated", flush=True)


def fetch_hf(run):
    """Results a pod pushed to the private HF dataset (HF_RESULTS_REPO) -> results_next/<run>/, unzipped."""
    from huggingface_hub import snapshot_download
    repo = os.environ["HF_RESULTS_REPO"]; d = results_dir(run)
    snapshot_download(repo, repo_type="dataset", allow_patterns=[f"{run}/*"], local_dir=os.path.join(d, "_hf"))
    for z in glob.glob(os.path.join(d, "_hf", run, "results_*.zip")):
        shutil.copy(z, d); zipfile.ZipFile(z).extractall(d); print("from HF:", os.path.basename(z))


def watch_once(run):
    """One poll of one run. Returns True when the run is over (pod terminated or gone)."""
    s = load(); r = s["runs"][run]
    if r.get("terminated"):
        return True
    up_h = (time.time() - r["launched"]) / 3600
    b = None
    try:
        b = balance()
        with locked():
            s = load(); r = s["runs"][run]
            r["spent"] = round(max(r["balance0"] - b, up_h * float(r["price"])), 2) if run not in BATCH_RUNS else \
                round(up_h * float(r["price"]), 2)        # parallel pods: the balance drop is shared, uptime x price is not
            save(s)
    except Exception as e:
        print("balance check failed:", e, flush=True)
        r["spent"] = max(r.get("spent", 0), round(up_h * float(r["price"]), 2))
    cap = r.get("cap", RUNS[run]["cap"])
    over = False
    if run in FOLLOWUP_RUNS:
        try:
            over = followup_left(s) <= 0
        except Exception as e:
            print("follow-up balance check failed:", e, flush=True)
    if run in BATCH_RUNS and b is not None:
        over = batch_spent(s, b) >= BATCH_CAP - BATCH_MARGIN
    if r["spent"] >= cap or over or (run not in FOLLOWUP_RUNS | BATCH_RUNS and spent_total(s) >= TOTAL_CAP):
        print(f"BUDGET GUARD {run}: spent ${r['spent']:.2f} (run cap ${cap}"
              + (f", batch ${batch_spent(s, b):.2f}/{BATCH_CAP}" if run in BATCH_RUNS and b is not None else "") + ") -> terminating", flush=True)
        if over and run in BATCH_RUNS:              # the batch as a whole is at its cap: stop EVERY batch pod
            for other in sorted(BATCH_RUNS):
                if other in s["runs"] and not s["runs"][other].get("terminated"):
                    finish(other, "batch cap reached")
            return True
        finish(run, "run cap reached"); return True
    try:
        st = call(run, "GET", "/file?name=status.txt", timeout=30)
        status = st.text if st.status_code == 200 else ""
    except requests.RequestException:
        status = ""
    done = [l.split()[1] for l in status.splitlines() if " end, exit " in l]
    fetch(run, [f"results_{x}.zip" for x in done])
    last = status.strip().splitlines()[-1] if status.strip() else "(setting up)"
    print(f"{time.strftime('%H:%M')} {run} up {up_h:.2f} h, spent ~${r['spent']:.2f} / cap ${cap}: {last}", flush=True)
    if "SETUP FAILED" in status:
        save_logs(run)
        try: print(call(run, "GET", "/file?name=setup.log", timeout=60).text[-3000:], flush=True)
        except requests.RequestException: pass
        terminate(run); print(f"{run}: setup failed, pod terminated", flush=True); return True
    if "ALL FINISHED" in status:
        finish(run, "run finished"); return True
    if "SELF-TERMINATE" in status:
        print(f"{run}: the pod terminated itself (backstop)", flush=True)
        with locked():
            s = load(); s["runs"][run]["terminated"] = time.time(); save(s)
        return True
    return False


def watch(run, every=60):
    while not watch_once(run):
        time.sleep(every)


def watch_all(runs, every=60):
    """Watch several pods from ONE process (no races on state.json); also enforces the batch cap across them."""
    live = [r for r in runs if r in load()["runs"]]
    while live:
        live = [r for r in live if not watch_once(r)]
        if live: time.sleep(every)
    s = load()
    print("all watched runs are over; batch spent", f"${batch_spent(s):.2f}" if s.get(BATCH_KEY) else "-", flush=True)


def launch_all(runs):
    """Launch several pods one after the other (each launch re-checks the batch guard), then start a 20-minute
    no-approval safety timer per pod: a pod whose run has not been started by then is terminated."""
    hosts = []
    for run in runs:
        try:
            pid = launch(run)
            hosts.append(f"{pid}-8000.proxy.runpod.net")
            subprocess.Popen(["nohup", "bash", os.path.join(HERE, "safety_timer.sh"), run], cwd=HERE,
                             stdout=open(os.path.join(HERE, f"safety_{run}.log"), "a"), stderr=subprocess.STDOUT,
                             start_new_session=True)
        except SystemExit as e:
            print(f"{run}: not launched ({e})", flush=True)
    print("\nALLOW THESE HOSTS (one approval each, within 20 min):", *hosts, sep="\n  ")


if __name__ == "__main__":
    c = sys.argv[1]; rest = sys.argv[2:]
    if c == "plan": plan()
    elif c == "plan-batch": plan_batch()
    elif c == "launch": launch(rest[0])
    elif c == "launch-all": launch_all(rest or sorted(BATCH_RUNS))
    elif c == "bundle": open(os.path.join(HERE, "bundle.zip"), "wb").write(bundle(rest[0] if rest else None)); print("wrote bundle.zip")
    elif c == "start": start(rest[0])
    elif c == "start-all":
        for run in (rest or sorted(BATCH_RUNS)):
            try: start(run)
            except SystemExit as e: print(f"{run}: not started ({e})")
    elif c == "watch": watch(rest[0])
    elif c == "fetch-hf": fetch_hf(rest[0])
    elif c == "watch-all": watch_all(rest or sorted(BATCH_RUNS))
    elif c == "terminate": terminate(rest[0] if rest else None)
    elif c == "status":
        s = load()
        print(json.dumps({k: {x: v[x] for x in v if x != "token"} for k, v in s["runs"].items()}, indent=1))
        b = balance(); print("balance", b)
        if s.get(BATCH_KEY): print(f"batch: spent ${batch_spent(s, b):.2f}, reserved ${batch_reserved(s):.2f}, free ${batch_left(s, b):.2f} of ${BATCH_CAP:.0f}")
