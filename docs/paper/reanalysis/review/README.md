# Analyses added for the 10-point review (Dec 2026)

- `review_stats.py`: scene-level (cluster) bootstrap intervals for speed, image direction, against-bias, exit-height, pooled curved−straight and shape comparisons; curvature trend restricted to scene sets with all four shapes; paired (McNemar) prompt test.
- `loops.py`: post-release turning per tracked path (near-full turns = at least 330°).
- `closure.py`: spatial check of near-full turns (returns within 40 px of the first tracked point after ≥270° of turning; no gap over 3 frames, no jump over 40 px). Run from this folder after `loops.py`.
- `layfig.py`: Layouts 1–3 illustration (not used in v3).
- `fig4_layout_split.py`: Figure 4 (layout split); straight-tube dashed lines count deviations in either direction.
