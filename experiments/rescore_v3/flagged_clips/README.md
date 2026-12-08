# Flagged LTX clips (rescoring v3)

Every saved LTX clip that triggered at least one exclusion flag, copied into one folder per flag.
A clip with several flags appears in each of its folders. Built by `../make_flag_folders.py` from `../scored/*.csv`.

| Folder | Flag | Clips |
|---|---|---|
| `lost/` | fewer than four tracked points after the tube mouth | 15 |
| `degraded/` | ball area outside 40–250% of the input ball, or more than a quarter of frames missing | 92 |
| `scene/` | tube changed, or a second ball in at least five frames | 166 |
| `stop/` | smoothed speed below 0.2 of the input speed for six consecutive frames | 173 |
| `reverse/` | turn-around or sharp turn (> 75° between successive two-frame displacements) | 293 |

622 distinct clips in all (LTX 13B 283, LTX 2B 339). File names: `<model>__<run>__<item>__<sample>.mp4`
(`ltx2b_oct` = the October 2B main run). `index.csv` lists every clip with all its flags, its direction label and its source.

`straight_tube_examples/` holds three straight-tube clips flagged only `scene` and three flagged only `reverse`.

Wan 2.2 and Cosmos clips were never saved, so they are not included.
