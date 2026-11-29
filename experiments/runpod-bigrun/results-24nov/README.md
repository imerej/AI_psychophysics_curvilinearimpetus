# Big run results (24 Nov 2026, overnight)

One community A100 SXM 80GB at $1.39/h, 5.9 h, **$8.23** (plus $1.39 lost the evening before while a first pod waited for network approval). Pod terminated; nothing billing.
Raw outputs (videos, model answers) are not in the repository. The scored tables are in this folder (summary.md, summary.csv, per_clip.csv), made with `score_bigrun.py` incl. the scene check.

## Headline: "keeps curving" after leaving the tube (impetus)

| Model | c90 | c180 | c270 | spiral | straight control |
|---|---|---|---|---|---|
| LTX-Video 13B (90 clips, 3 seeds) | 67% (15 kept) | 82% (17) | 100% (16) | 93% (15) | 22% (9) |
| Wan 2.2 I2V A14B (30 clips, 1 seed) | 0% (6) | 0% (4) | 0% (3) | 100% (2) | 0% (2) |
| Qwen2.5-VL 72B (90 answers) | 0% | 0% | 0% | 0% | 0% |
| LTX 2B, October (reference) | 63% | 70% | 77% | 59% | 4% |

- **LTX 13B shows a strong impetus bias**, stronger than the 2B: curved 54/63 vs straight 2/9. Per-item majority test (safer, seeds not independent): 20/24 curved items vs 1/5 straight, Fisher one-sided p = 0.013 (the pooled-clip p = 0.0002 overstates it).
- **Wan 2.2 shows none**: on the circular tubes the ball goes straight (8) or bends outward (5), never keeps curving; only the spiral gives 2/2 after the scene check (4/6 before). 9 of 30 clips dropped by the scene check, 4 straight-tube clips lost the ball.
- **Qwen 72B always answers "straight"** (90/90; all 3 option orders agree on 30/30 items): the textbook-correct answer, no impetus.
- **V-JEPA 2 ViT-g**: only the crop24 view passes calibration (freeze more surprising than true on 30/30). There, the curving future is less surprising than the true one on 50 / 67 / 33 / 17% of c90 / c180 / c270 / spiral items (6 each): no consistent impetus preference, like ViT-L. The other g views fail calibration (9-21/30) and should not be read.

## Not run
- **Cosmos-Predict2 2B**: failed at load. Its safety checker (required on by NVIDIA's licence, so left on) downloads from the gated `nvidia/Cosmos-1.0-Guardrail` repo, which the HF token's account has not been granted. Accept the terms on that page, then a Cosmos-only run is ~2.5 h, ~$3.5.

## Caveats (from the code-review thread)
- The VLM's straight-tube column counts a bend to either side as impetus, unlike the generators: not comparable across rows (moot here, all answers were "straight").
- Cell counts are small after the scene check (Wan especially); treat Wan's spiral 2/2 as anecdotal.
