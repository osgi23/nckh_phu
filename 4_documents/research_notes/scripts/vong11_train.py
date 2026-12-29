"""Training of the round-11 fitness, on vong11_sim tables 0..N-1 only.
 gen0 OUT WORKERS A:B     samples per table: 20 random chromosomes + 40 visited by a GA
                        that sees the true ARI (so good partitions are represented)
 gen1|gen2 OUT WORKERS A:B M   40 samples visited by the GA that uses model M (on policy:
                        partitions that fool the current fitness get their true ARI)
 fit MODEL OUT0 [OUT1..]"""
import pickle
import sys
from multiprocessing import Pool

import numpy as np

import vong11_ga as g
from vong11_sim import sim

M = None


def predict(P, Z, F):
    return 2-M.predict(P.rows(Z, F))


def job(a):
    i, stage = a
    X, y, k = sim(i); keep = y > 0; r = np.random.default_rng([11200+stage, i])
    true = lambda P, Z, F: np.array([1-g.ari(y[keep]-1, z[keep]) for z in Z])
    S = g.search(g.Problem(X, k), true if stage == 0 else predict, "GA", r, 200 if stage == 0 else 300)
    base = np.mean([g.ari(y[keep]-1, z[keep]) for z in S.Z0])
    n = len(S.log); pick = r.choice(np.arange(g.REF, n), 40, replace=False)
    if stage == 0:
        pick = np.r_[r.choice(g.REF, 20, replace=False), pick]
    else:
        pick = np.r_[pick[:20], np.argsort([l[0] for l in S.log], kind="stable")[:20]]
    Z = [S.log[j][2] for j in pick]
    return S.P.rows(Z, np.array([S.log[j][3] for j in pick])), np.array([g.ari(y[keep]-1, z[keep])-base for z in Z], np.float32), np.full(len(pick), i)


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        from sklearn.ensemble import ExtraTreesRegressor
        D = [np.load(f) for f in sys.argv[3:]]
        F, T = np.vstack([d["F"] for d in D]), np.concatenate([d["T"] for d in D])
        m = ExtraTreesRegressor(200, min_samples_leaf=5, max_features=.33, random_state=0, n_jobs=4).fit(F, T); m.n_jobs = 1
        pickle.dump(m, open(sys.argv[2], "wb")); print("rows", len(T))
    else:
        stage = int(sys.argv[1][-1])
        if stage:
            M = pickle.load(open(sys.argv[5], "rb"))
        with Pool(int(sys.argv[3])) as p:
            R = p.map(job, [(i, stage) for i in range(*map(int, sys.argv[4].split(':')))], chunksize=4)
        F, T, S = (np.concatenate([r[j] for r in R]) for j in range(3))
        np.savez_compressed(sys.argv[2], F=F, T=T, S=S); print(F.shape)
