# Follow-up RunPod runs (prepared 25 Nov 2026, NOT launched)

Nothing here has been run. Each run needs explicit approval. Stage scripts live in `pod/` and run definitions in `orchestrate.py` (`run3`, `run4`, `run5`). Every new stage was dry-run without a GPU (`--dry`) to check file names, resume and seed ranges, and each writes to its own folder, so the 24 Nov results are never overwritten.

## $10 spending guard (all follow-ups together)
`orchestrate.py` holds **all follow-up runs combined under $10**:
- **Before launch:** the guard computes what has been spent on follow-ups. It takes the larger of two numbers: the drop of the RunPod balance below $131.09 (the balance after 24 Nov), and the spending recorded in `state.json`. A run whose estimate (at $1.40/h) does not fit in what is left of $9.50 is refused, and nothing is rented. ($9.50 is the $10 cap minus a $0.50 margin for billing that settles late.)
- **Rental:** follow-ups rent only community A100 80 GB GPUs, with no dearer fallbacks. A pod priced above $1.40/h is terminated at once.
- **While running:** each run's own cap is cut to what is left of the $9.50. The watcher terminates the pod when the run's cap is reached or when follow-up spending reaches $9.50.
- **Backstop:** the pod's own self-destruct timer is set to the same reduced cap, so it terminates itself even if the watcher dies.

Because the guard reads the account balance, *any* RunPod spending since 24 Nov counts against the $10, which errs on the safe side. The guard logic was tested with a mocked RunPod API: run3 then run4 launch, and run5 is then refused.

## The runs

| Run | Stages | Question | Est. | Fits under $10 with |
|---|---|---|---|---|
| **run3** (recommended) | `vlm4`, `ltx13b_still`, `ltx13b_more` | Does Qwen 72B pass the 4-choice diagram the small VLMs failed? Does LTX still keep curving given exactly Wan's input (still + direction-free prompt)? 3 more LTX 13B seeds, so the result survives the worst-case exclusion check (now p = .19) | ~4.3 h, ~$6.0 | run4 |
| **run4** | `cosmos2b`, 1 seed | A third generator family. First accept the terms at https://huggingface.co/nvidia/Cosmos-1.0-Guardrail | ~1.7 h, ~$2.4 | run3 |
| **run5** | `wan22_dir` | Does Wan start to curve with LTX's prompt? (the converse control) | ~4.2 h, ~$5.9 | run4 only (not with run3) |
| not scheduled | `wan22_more` | 2 more Wan seeds | ~7.8 h, ~$11 | does not fit under $10 |

Estimates use the speeds measured on 24 Nov: LTX 13B took 54 s per clip, Wan 2.2 took 7.5 min per clip, and setup took about 0.4 h.

## Also fixed
`pod/stage_vlm.py`: after a straight tube, a bend is now labelled `bend`, not `impetus`, because a straight tube has no impetus side (code-review finding). The 24 Nov answers were all "straight", so no published number changes.

## To launch (only after approval)
```
export RUNPOD_API_KEY=... HF_TOKEN=...
bash get_stimuli.sh                         # the v2 stimuli into stim3d/
python orchestrate.py plan                  # estimates; contacts nothing
python orchestrate.py launch run3 && python orchestrate.py start run3 && python orchestrate.py watch run3
```
