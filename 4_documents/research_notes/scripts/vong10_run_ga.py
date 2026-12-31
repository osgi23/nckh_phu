"""LF-GA-PFCM against its controls, one table at a time.
  GA      this project's genetic_algorithm (purple_main_model/dp_ga_pfcm.py:
          roulette, arithmetic crossover, Eq.(16) mutation, elitism) on the
          chromosomes of vong10_ga with the learned fitness, pop 20 x 9 gens
  RS      200 random chromosomes, same fitness, same number of evaluations
  FCM     same GA, same space, but the classical fitness: fuzzy c-means
          objective of the partition on X (what DP-GA-PFCM optimises)
  GA+, RS+  best predicted among the search result and the fixed pool
  SELECT  best predicted in the fixed pool (no search)
Labels only score the answers.
Usage: vong10_run_ga.py train MODEL | dev|fresh10 MODEL OUT.jsonl WORKERS [SHARD/N]"""
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

import vong8_select as s
import vong10_ga as g10
from purple_main_model.dp_ga_pfcm import genetic_algorithm
from vong10_select import group, read

CFG = {"generations": 9, "selection": "linear", "crossover_rate": .8, "mutation_rate": .5,
       "mutation_range": 1.0, "mutation_precision": 5, "elite_count": 2}
POP = 20
MODEL = None


def train(path):
    sim = {r["dataset"]: r for r in read("vong10_pool_sim")}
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
    pickle.dump(m, open(path, "wb")); print("rows", n0, len(T)-n0)


class Search:
    low, high = np.zeros(g10.NG), np.ones(g10.NG)

    def __init__(self, P, fcm=False):
        self.P, self.fcm, self.evaluations, self.best = P, fcm, 0, (np.inf, None)
        self.ref = [P.feats[c] for c in P.pool]; self.seen = {}

    def loss(self, zs):
        if self.fcm:
            out = []
            for z in zs:
                C = np.array([self.P.X[z == j].mean(0) for j in range(z.max()+1)])
                d = ((self.P.X[:, None]-C[None])**2).sum(2)+1e-12
                out.append(float((1/(1/d).sum(1)).sum())+1e3*(self.P.k-len(C)))    # FCM objective, w = 2
            return np.array(out)
        return 2-MODEL.predict(g10.rows(self.ref, [self.P.describe(z) for z in zs], self.P.ds).astype(np.float32))

    def evaluate(self, G):
        G = np.clip(G, 0, 1); L = np.empty(len(G)); self.evaluations += len(G)
        Z = [self.P.decode(x) for x in G]; new = {}
        for z in Z:
            b = z.astype(np.int16).tobytes()
            if b not in self.seen:
                new[b] = z
        if new:
            for b, v in zip(new, self.loss(list(new.values()))):
                self.seen[b] = v
        for i, z in enumerate(Z):
            L[i] = self.seen[z.astype(np.int16).tobytes()]
            if L[i] < self.best[0]:
                self.best = (L[i], z)
        return G, L


def job(rec):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    P, y = g10.open_set(rec); keep = y > 0
    seed = int.from_bytes(rec["dataset"].encode()[-6:], "big") % 2**31
    out = {"suite": rec["suite"], "dataset": rec["dataset"], "n": rec["n"]}
    pool = dict(zip(P.pool, MODEL.predict(g10.rows([P.feats[c] for c in P.pool], [P.feats[c] for c in P.pool], P.ds).astype(np.float32))))
    sel = max(pool, key=pool.get)
    ans = {"SELECT": P.pool[sel]}; out["pick"], pred = sel, {"SELECT": float(pool[sel])}
    for name in ("GA", "RS", "FCM"):
        r = np.random.default_rng(np.random.SeedSequence([2026, 10700, seed])); t = time.time()
        S = Search(P, name == "FCM"); g0 = r.random((POP, g10.NG))
        if name == "RS":
            S.evaluate(np.vstack([g0, r.random((POP*CFG["generations"], g10.NG))]))
        else:
            genetic_algorithm(S, g0, r, CFG)
        ans[name] = S.best[1]; out[name+"_s"] = time.time()-t; out[name+"_evals"] = S.evaluations
        if name != "FCM":
            pred[name] = float(2-S.best[0])
            ans[name+"+"] = S.best[1] if pred[name] > pred["SELECT"] else ans["SELECT"]
    out["pred"] = pred
    out["ari"] = {a: float(adjusted_rand_score(y[keep], z[keep])) for a, z in ans.items()}
    out["ami"] = {a: float(adjusted_mutual_info_score(y[keep], z[keep])) for a, z in ans.items()}
    return out


if __name__ == "__main__":
    if sys.argv[1] == "train":
        train(sys.argv[2]); sys.exit()
    MODEL = pickle.load(open(sys.argv[2], "rb"))
    R = read("vong10_pool_old" if sys.argv[1] == "dev" else "vong10_pool_fresh10")
    if sys.argv[1] == "dev":        # all repliclust, real and paper sets up to n = 1000, 60 geometric ones
        R = [r for r in R if r["n"] <= 1000]
        geo = [r for r in R if group(r).startswith("254")]
        pick = np.random.default_rng(0).permutation(len(geo))[:60]
        R = [r for r in R if group(r) in ("repli", "thực", "bài báo")]+[geo[i] for i in pick]
    out = Path(sys.argv[3]); done = {(r["suite"], r["dataset"]) for r in s.read(out)} if out.exists() else set()
    R = [r for r in R if (r["suite"], r["dataset"]) not in done]
    print(len(R), "tasks", file=sys.stderr, flush=True)
    with Pool(int(sys.argv[4])) as p, out.open("a") as fh:
        for r in p.imap_unordered(job, R, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
