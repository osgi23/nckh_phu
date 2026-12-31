"""Frozen round-10 comparison (vong10_khai_bao.md).
  LFGA     LF-GA-PFCM: the project's genetic_algorithm over PFCM pipelines
           (vong10_ga), learned label-free fitness; 100 random chromosomes,
           best 10 kept, 10 generations (200 evaluations)
  RS       200 random chromosomes, same fitness
  GA_FCM   same GA and space, fuzzy c-means objective as fitness
  SELECT10 best predicted of the 18 pool members (SP and M4 included)
  LFGA+    best predicted of LFGA and the pool
Env VONG10_LABELS must point to lab10full.
Usage: train MODEL | dev MODEL | fresh10 MODEL OUT.jsonl WORKERS"""
import json
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

import vong8_pool as v8
import vong8_select as s
import vong9_pool as v9
import vong10_ga as g10
import vong10_run_ga as rg
from vong10_select import group, read

CFG = {**rg.CFG, "generations": 10, "mutation_rate": .9, "elite_count": 3}


def train(path):
    sim = {r["dataset"]: r for r in read("vong10_full_sim")}
    F, T = [], []
    for r in sim.values():
        c = list(r["feats"]); ref = [r["feats"][a] for a in c]; m = np.mean([r["ari"][a] for a in c])
        F.append(g10.rows(ref, ref, r["ds"])); T += [r["ari"][a]-m for a in c]
    n0 = len(T)
    for q in s.read(s.DATA/"vong10_ga_train.jsonl"):
        r = sim[q["dataset"]]; ok = [x for x in q["s"] if "f" in x]
        c = list(r["feats"]); m = np.mean([r["ari"][a] for a in c])
        F.append(g10.rows([r["feats"][a] for a in c], [x["f"] for x in ok], r["ds"])); T += [x["ari"]-m for x in ok]
    m = ExtraTreesRegressor(300, min_samples_leaf=5, max_features=.33, random_state=0, n_jobs=4).fit(np.vstack(F).astype(np.float32), T)
    m.n_jobs = 1
    pickle.dump(m, open(path, "wb")); print("tables", len(sim), "rows", n0, len(T)-n0)


def choose(rec):
    ref = list(rec["feats"].values())
    p = dict(zip(rec["feats"], rg.MODEL.predict(g10.rows(ref, ref, rec["ds"]).astype(np.float32))))
    return max(p, key=p.get), p


def search(P, kind, seed):
    r = np.random.default_rng(np.random.SeedSequence([2026, 10700, seed])); S = rg.Search(P, kind == "GA_FCM")
    G = r.random((100, g10.NG)); _, L = S.evaluate(G)
    if kind == "RS":
        S.evaluate(r.random((100, g10.NG)))
    else:
        rg.genetic_algorithm(S, G[np.argsort(L, kind="stable")[:10]], r, CFG)
    return S


def job(a):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    rec, i = a
    try:
        P, y = g10.open_set(rec)
        sel, p = choose(rec); ans, pred, sec = {"SELECT10": P.pool[sel]}, {"SELECT10": float(p[sel])}, {}
        for kind in ("LFGA", "RS", "GA_FCM"):
            t = time.time(); S = search(P, kind, i); ans[kind] = S.best[1]; sec[kind] = time.time()-t
            pred[kind] = float(2-S.best[0]) if kind != "GA_FCM" else None
        ans["LFGA+"] = ans["LFGA"] if pred["LFGA"] > pred["SELECT10"] else ans["SELECT10"]
        f8, d8 = v8.features(P.X, P.k, {c: P.pool.get(c) for c in v8.CANDS})
    except Exception as e:
        return {"dataset": rec["dataset"], "error": f"{type(e).__name__}: {e}"[:300]}
    return {"suite": rec["suite"], "dataset": rec["dataset"], "n": rec["n"], "dim": rec["dim"], "k_": rec["k_"], "pick": sel, "pred": pred, "sec": sec,
            "feats8": f8, "ds8": d8, "ari": {c: float(adjusted_rand_score(y, z)) for c, z in ans.items()},
            "ami": {c: float(adjusted_mutual_info_score(y, z)) for c, z in ans.items()},
            "purity": {c: quality(y, z)["accuracy_purity"] for c, z in ans.items()}}


if __name__ == "__main__":
    if sys.argv[1] == "train":
        train(sys.argv[2]); sys.exit()
    rg.MODEL = pickle.load(open(sys.argv[2], "rb"))
    if sys.argv[1] == "dev":       # already-used sets, features of round 9 on disk
        by = {}
        for f in ("vong9_pool_dev", "vong9_pool_fresh9", "vong9_pool_fresh8", "vong9_pool_paper"):
            for r in read(f):
                p, _ = choose(r)
                by.setdefault((group(r), r["dataset"]), []).append([r["ari"][p]]+[r["ari"].get(c, 0.) for c in ("SP", "M4", "GMMF", "CONS")])
        print("SELECT10 | SP | M4 | GMMF | CONS")
        for g in sorted({q for q, _ in by}):
            v = np.array([np.mean(x, 0) for (q, _), x in by.items() if q == g]); print(g, len(v), v.mean(0).round(4))
        sys.exit()
    R, out = read("vong10_full_fresh10"), Path(sys.argv[3])
    done = {r["dataset"] for r in s.read(out)} if out.exists() else set()
    with Pool(int(sys.argv[4])) as p, out.open("a") as fh:
        for r in p.imap_unordered(job, [(r, i) for i, r in enumerate(R) if r["dataset"] not in done], chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
