#!/usr/bin/env python3
"""Build counts.csv (all agents) and the tables for slides 3 and 5.

Inputs: counts_base.csv (humans, LTX-Video, Gemini, human 6-choice), vlm_responses.csv (Kaggle).
Outputs: counts.csv, vlm_summary.csv (model x setting x shape), vlm_runs.csv (per-run spread),
         vlm_letters.csv (letter choice rates), data_table.csv (slide 3).
"""
import numpy as np
import pandas as pd

BEND = {"straight": 0, "c90": 90, "c180": 180, "c270": 270, "spiral": 405}
NAMES = {"Qwen/Qwen2.5-VL-3B-Instruct": "Qwen2.5-VL 3B",
         "Qwen/Qwen2.5-VL-7B-Instruct": "Qwen2.5-VL 7B",
         "HuggingFaceTB/SmolVLM2-2.2B-Instruct": "SmolVLM2 2.2B"}

base = pd.read_csv("counts_base.csv")
r = pd.read_csv("vlm_responses.csv")
r["name"] = r.model.map(NAMES)
r["curv"] = r.category.eq("curvilinear")

# per model x setting x shape
g = r.groupby(["name", "setting", "shape"])
summ = g.agg(n_total=("trial", "size"), n_valid=("valid", "sum"), n_curving=("curv", "sum"),
             n_straight=("category", lambda c: (c == "straight").sum()),
             n_other=("category", lambda c: (c == "other").sum())).reset_index()
summ.to_csv("vlm_summary.csv", index=False)

# pooled over the three decoding settings -> one psychometric fit per model
rows = []
for (name, shape), d in r.groupby(["name", "shape"]):
    rows.append(dict(agent=name, task="choose 1 of 4 (still)", shape=shape, bend=BEND[shape],
                     n_curving=int(d.curv.sum()), n_valid=int(d.valid.sum()), n_total=len(d)))
counts = pd.concat([base, pd.DataFrame(rows)], ignore_index=True)
counts.to_csv("counts.csv", index=False)

# run-to-run spread: each (setting, letter shuffle) is one run over the 30 items
cur = r[(r["shape"] != "straight") & (r.valid == 1)]
runs = cur.groupby(["name", "setting", "rep"]).curv.mean().reset_index()
spread = runs.groupby(["name", "setting"]).curv.agg(["mean", "std", "min", "max", "count"]).reset_index()
spread.to_csv("vlm_runs.csv", index=False)

# letter choice (position bias): chance is 25% each
let = r[r.valid == 1].groupby("name").letter.value_counts(normalize=True).unstack(fill_value=0)
let.to_csv("vlm_letters.csv")

# slide 3 table
tab = []
for a, d in counts.groupby("agent", sort=False):
    tab.append(dict(agent=a, task=d.task.iloc[0],
                    per_shape=", ".join(f"{s} {int(n)}" for s, n in zip(d["shape"], d.n_total)),
                    n_total=int(d.n_total.sum()), n_valid=int(d.n_valid.sum()),
                    pct_invalid=round(100 * (1 - d.n_valid.sum() / d.n_total.sum()), 1)))
pd.DataFrame(tab).to_csv("data_table.csv", index=False)
print(pd.DataFrame(tab).to_string())
print(summ.groupby(["name", "setting"])[["n_total", "n_valid", "n_curving"]].sum())
print(spread.round(3).to_string())
print(let.round(3))
print(r[r.valid == 0].groupby("name").raw.apply(lambda s: list(s.head(5))).to_string())
