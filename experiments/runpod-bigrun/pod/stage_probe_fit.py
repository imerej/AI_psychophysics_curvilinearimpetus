"""Probing study: linear probes on the captured DiT tokens (prepared, NOT run yet). Runs on the pod, after the capture,
so only small files are downloaded.

For every hooked block and denoising step, ridge regression with nested, grouped cross-validation (5 outer folds, whole
items held out, so a probe never sees the item it is tested on; alpha picked by an inner 3-fold split):
  context frames (ball still in the tube; LTX only):   x, y, vx, vy, ax, ay, curvature of the TRUE path
  post-exit frames, tokens AT THE GENERATED BALL:      exit_curv (the tube's signed exit curvature, an item property),
                                                       speed, gen_vx, gen_vy (the made-up ball's velocity),
                                                       bend (the clip's heading change towards the tube side, deg)
  post-exit frames, tokens at the TRUE path:           exit_curv (same target, other place)
Controls: exit_curv with the items' values shuffled (chance level), and r_pred_bend: does the curvature decoded from a
clip's own post-exit tokens go with how much that clip bends (Pearson r, out-of-fold predictions)?

Outputs runs/probe_fit_<model>/: probe_results.csv (one row per block x step x place x target: r2, r, n),
directions.npz (unit exit-curvature direction + mean per block-step, for the ablation; "best" = blocks ranked by
post-exit r2), labels.csv (each clip's tracked label and bend).
   python stage_probe_fit.py --model ltx|wan [--dry]"""
import argparse, csv, glob, json, os, time
import numpy as np
import common as C, probe_common as P

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="ltx", choices=["ltx", "wan"])
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
G = P.GEOM[a.model]; CAP = f"probe_{a.model}"; STAGE = f"probe_fit_{a.model}"
out = C.outdir(STAGE); ITEMS = C.items("all")
MODE, COND, FPS = {"ltx": ("clip", 33, 24), "wan": ("still", 1, 16)}[a.model]
ALPHAS = [1e-3, 1e-2, 1e-1, 1.0, 10.0]          # times mean(diag(XX^T)) / n


def ridge_fit(X, y, lam):
    """Dual ridge (n << D). X centred by the caller. Returns the weight vector."""
    K = X @ X.T; s = np.trace(K) / len(X)
    return X.T @ np.linalg.solve(K + lam * s * np.eye(len(X)), y)


def folds(groups, k, rng):
    u = np.array(sorted(set(groups))); rng.shuffle(u)
    return [np.isin(groups, part) for part in np.array_split(u, min(k, len(u)))]


def cv_predict(X, y, groups, seed=0):
    """Nested grouped CV: out-of-fold predictions for every row."""
    rng = np.random.default_rng(seed); pred = np.full(len(y), np.nan)
    for test in folds(groups, 5, rng):
        tr = ~test; Xtr, ytr, gtr = X[tr], y[tr], groups[tr]
        best, best_err = ALPHAS[0], np.inf
        for lam in ALPHAS:
            err = 0.0
            for itest in folds(gtr, 3, rng):
                mu, ym = Xtr[~itest].mean(0), ytr[~itest].mean()
                w = ridge_fit(Xtr[~itest] - mu, ytr[~itest] - ym, lam)
                err += np.sum(((Xtr[itest] - mu) @ w + ym - ytr[itest]) ** 2)
            if err < best_err:
                best, best_err = lam, err
        mu, ym = Xtr.mean(0), ytr.mean()
        pred[test] = (X[test] - mu) @ ridge_fit(Xtr - mu, ytr - ym, best) + ym
    return pred


def score(y, p):
    ok = np.isfinite(y) & np.isfinite(p)
    if ok.sum() < 5 or np.std(y[ok]) == 0:
        return float("nan"), float("nan"), int(ok.sum())
    r2 = 1 - np.sum((y[ok] - p[ok]) ** 2) / np.sum((y[ok] - y[ok].mean()) ** 2)
    return float(r2), float(np.corrcoef(y[ok], p[ok])[0, 1]), int(ok.sum())


# ---- 1. what each generated clip did (same tracker and labels as the main scoring) ----
t0 = time.time()
rows = C.analyze_v2.score_model(ITEMS, os.path.join(C.RUNS, CAP), CAP, {f"{CAP}_{MODE}": COND}, None if FPS == 24 else FPS)
clips = {(r["item_id"], int(r["sample"][1:])): r for r in rows}
with open(f"{out}/labels.csv", "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=["item_id", "sample", "label", "bend_deg"]); wr.writeheader()
    for r in rows:
        wr.writerow({k: r[k] for k in ["item_id", "sample", "label", "bend_deg"]})
C.log(STAGE, f"{len(rows)} clips tracked: " + json.dumps({l: sum(r['label'] == l for r in rows) for l in {r['label'] for r in rows}}))

# ---- 2. features and targets ----
files = sorted(glob.glob(f"{P.FEATS}/{CAP}/*.npz"))
data = {}          # (lk, st, place) -> lists of feature rows, targets, groups, clip ids


def add(key, x, tg, grp, clip):
    d = data.setdefault(key, dict(X=[], T=[], g=[], c=[])); d["X"].append(x); d["T"].append(tg); d["g"].append(grp); d["c"].append(clip)


for fpath in files:
    iid, s = os.path.basename(fpath)[:-4].split("__"); j = int(s[1:]); m = ITEMS.get(iid)
    if m is None:
        continue
    z = np.load(fpath); plan = z["plan"]; r = clips.get((iid, j))
    gen = [np.array(p, float) if p is not None else np.array([np.nan, np.nan]) for p in json.loads(r["path"])] if r else []
    gen = np.array(gen).reshape(-1, 2)          # gen[k] = output frame COND + k (scorer's convention)
    bend = r["bend_deg"] if r and not str(r["label"]).startswith("invalid") else np.nan
    kexit, speed = P.exit_curvature(m), m["params"]["speed"]
    keys = sorted({k.split("|", 1)[1] for k in z.files if k.startswith("ctx|")})
    for key in keys:
        lk, st = key.rsplit("|", 1)
        ctx, win, corner = z[f"ctx|{key}"].astype(np.float32), z[f"win|{key}"].astype(np.float32), z[f"corner|{key}"]
        ci = wi = 0
        for f, t, post, rr, cc in plan:
            f = int(f)
            if not post:
                p0, v, acc, k = P.kinematics(m["ball_xy"], t, m["fps"])
                add((lk, st, "context"), ctx[ci], dict(x=p0[0], y=p0[1], vx=v[0], vy=v[1], ax=acc[0], ay=acc[1], curv=k),
                    iid, (iid, j)); ci += 1
                continue
            w, (r0, c0) = win[wi], corner[wi]; wi += 1
            K = w.shape[0]
            # the true path's token inside the window
            tp = P.path_at(m["ball_xy"], t)
            tr_, tc_ = int(tp[1] // G["px"]) - r0, int(tp[0] // G["px"]) - c0
            if 0 <= tr_ < K and 0 <= tc_ < K:
                add((lk, st, "post_true"), w[tr_, tc_], dict(exit_curv=kexit), iid, (iid, j))
            # the generated ball's token: mean tracked position over the output frames of this latent frame
            lo, hi = G["tstride"] * f - (G["tstride"] - 1), G["tstride"] * f
            ks = [o - COND for o in range(lo, hi + 1) if 0 <= o - COND < len(gen)]
            pts = gen[ks] if ks else np.zeros((0, 2))
            pts = pts[np.isfinite(pts[:, 0])] if len(pts) else pts
            if len(pts) == 0:
                continue
            gp = pts.mean(0); gr, gc = int(gp[1] // G["px"]) - r0, int(gp[0] // G["px"]) - c0
            if not (0 <= gr < K and 0 <= gc < K):
                continue
            ks2 = [k for k in range(len(gen)) if np.isfinite(gen[k, 0])]
            kk = [k for k in ks if k in ks2]
            gv = (gen[kk[-1]] - gen[kk[0]]) / max(kk[-1] - kk[0], 1) * FPS if len(kk) > 1 else np.array([np.nan, np.nan])
            add((lk, st, "post_gen"), w[gr, gc], dict(exit_curv=kexit, speed=speed, gen_vx=gv[0], gen_vy=gv[1], bend=bend),
                iid, (iid, j))
C.log(STAGE, f"features read from {len(files)} clips in {time.time() - t0:.0f}s")

# ---- 3. probes ----
res, dirs, best = [], {}, []
for (lk, st, place), d in sorted(data.items()):
    X = np.array(d["X"], np.float64); g = np.array(d["g"]); X /= (X.std() or 1.0)
    targets = list(d["T"][0])
    for tname in targets:
        y = np.array([tt[tname] for tt in d["T"]], float); ok = np.isfinite(y)
        if ok.sum() < 10:
            continue
        p = np.full(len(y), np.nan); p[ok] = cv_predict(X[ok], y[ok], g[ok])
        r2, r, n = score(y, p)
        row = dict(block=lk, step=st, place=place, target=tname, r2=round(r2, 3), r=round(r, 3), n=n, r_pred_bend="")
        if place == "post_gen" and tname == "exit_curv":
            # chance level: shuffle the items' exit curvatures
            u = sorted(set(g)); vals = {i: y[g == i][0] for i in u}; perm = np.random.default_rng(1).permutation(u)
            ys = np.array([vals[perm[u.index(i)]] for i in g]); ps = cv_predict(X, ys, g, seed=2)
            res.append(dict(row, target="exit_curv_shuffled", r2=round(score(ys, ps)[0], 3), r=round(score(ys, ps)[1], 3)))
            # does the decoded curvature go with the clip's own bend?
            clip_ids = [c for c in d["c"]]; bend = np.array([tt["bend"] for tt in d["T"]], float)
            side = np.sign(y)
            per = {}
            for c, pv, sd, b in zip(clip_ids, p, side, bend):
                per.setdefault(c, []).append((pv * sd, b))
            a1 = np.array([[np.mean([q[0] for q in v]), v[0][1]] for v in per.values()])
            a1 = a1[np.isfinite(a1).all(1) & (np.abs(a1[:, 1]) >= 0)] if len(a1) else a1
            row["r_pred_bend"] = round(float(np.corrcoef(a1[:, 0], a1[:, 1])[0, 1]), 3) if len(a1) > 4 and a1[:, 0].std() > 0 else ""
            # the direction for the ablation, fitted on everything, in the block's own (unscaled) units
            Xr = np.array(d["X"], np.float64); mu = Xr.mean(0)
            w = ridge_fit(Xr - mu, y - y.mean(), 1.0)
            dirs[f"w|{lk}|{st}"] = (w / np.linalg.norm(w)).astype(np.float32); dirs[f"mu|{lk}|{st}"] = mu.astype(np.float32)
            best.append([lk, st, r2])
        res.append(row)
        C.log(STAGE, f"{lk} step {st} {place} {tname}: r2 {r2:.3f} (n {n})")

with open(f"{out}/probe_results.csv", "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=["block", "step", "place", "target", "r2", "r", "n", "r_pred_bend"]); wr.writeheader()
    wr.writerows(res)
best.sort(key=lambda b: -(b[2] if np.isfinite(b[2]) else -9))
np.savez(f"{out}/directions.npz", best=json.dumps(best), **dirs)
C.done(STAGE, dict(clips=len(files), rows=len(res), best=best[:5], dry=a.dry))
