"""Summary of the pooled 5 Dec runs (results_next/pooled/scored_*): labels after the tracker and the scene check."""
import csv
from scipy.stats import fisher_exact
P = "results_next/pooled"
rows = lambda s: list(csv.DictReader(open(f"{P}/scored_{s}/per_clip.csv")))
ok = lambda x: not x["label_strict"].startswith("invalid")
def n(rs):
    v = [x for x in rs if ok(x)]; return sum(x["label_strict"] == "impetus" for x in v), len(v), len(rs) - len(v)
def t(rs):
    e, v, x = n(rs); return f"{e}/{v} ({x} exc)"
def fisher(a, b, alt="two-sided"):
    return fisher_exact([[a[0], a[1] - a[0]], [b[0], b[1] - b[0]]], alternative=alt)[1]
seed = lambda x: int(x["sample"][1:])
out = []
for s in ["orig", "mirror"]:
    R = rows(s); L = {"orig": {"1": "down", "3": "down", "2": "up"}, "mirror": {"1": "up", "3": "up", "2": "down"}}[s]
    for m in ["ltx13b", "ltx2b"]:
        r = [x for x in R if x["model"] == m]; c = [x for x in r if x["shape"] != "straight"]; st = [x for x in r if x["shape"] == "straight"]
        d = [x for x in c if L[x["item_id"][-1]] == "down"]; u = [x for x in c if L[x["item_id"][-1]] == "up"]
        out.append(f"{s:7s} {m:7s} curved {t(c)} straight {t(st)} p={fisher(n(c), n(st), 'greater'):.2g} | bend down {t(d)} up {t(u)} p={fisher(n(d), n(u)):.2g}"
                   f" | curved seeds0-2 {t([x for x in c if seed(x) < 3])} 6-8 {t([x for x in c if seed(x) >= 6])}")
R = rows("matched")
for m in ["ltx13b", "ltx2b", "ltx13b_neutral"]:
    r = [x for x in R if x["model"] == m]
    d = [x for x in r if int(x["item_id"][-1]) % 2]; u = [x for x in r if not int(x["item_id"][-1]) % 2]
    out.append(f"matched {m:14s} down {t(d)} up {t(u)} p={fisher(n(d), n(u)):.2g}")
R = rows("segment")
for m in ["ltx13b", "ltx2b"]:
    r = [x for x in R if x["model"] == m]
    out.append(f"segment {m:7s} " + "  ".join(f"L{L}: {t([x for x in r if x['shape'] == f'c270L{L}'])}" for L in [0, 28, 56, 112, 168]))
R = [x for x in rows("layouts") if x["model"] == "ltx2b"]
c = [x for x in R if x["shape"] != "straight"]; st = [x for x in R if x["shape"] == "straight"]
out.append(f"layouts ltx2b   curved {t(c)} straight {t(st)} p={fisher(n(c), n(st), 'greater'):.2g}")
import json
for k, nm in [("12", "left"), ("34", "+15"), ("56", "-15")]:
    g = [x for x in c if x["item_id"][-1] in k]
    out.append(f"   heading {nm:4s} {t(g)}  turn+1 {t([x for x in g if x['item_id'][-1] == k[0]])}  turn-1 {t([x for x in g if x['item_id'][-1] == k[1]])}")
print("\n".join(out)); open(f"{P}/summary_round5.txt", "w").write("\n".join(out) + "\n")
