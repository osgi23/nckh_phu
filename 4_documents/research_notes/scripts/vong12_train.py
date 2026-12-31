"""Training of the round-12 fitness on vong12_sim tables only (scheme of vong11_train).
 gen0 OUT WORKERS A:B     20 starting + 40 visited by a GA that sees the true ARI
 gen1 OUT WORKERS A:B M   20 random + 20 best of the GA that uses model M (on policy)
 fit MODEL OUT0 [OUT1..]"""
import pickle
import sys
from multiprocessing import Pool

import numpy as np

import vong12_ga as g
from vong11_ga import REF, ari
from vong12_sim import sim

M = None


def predict(P, Z, F):
    return 2-M.predict(P.rows(Z, F))


def job(a):
    i, stage = a
    X, y, k = sim(i); keep = y > 0; r = np.random.default_rng([12200+stage, i]); sc = lambda z: ari(y[keep]-1, z[keep])
    P = g.Problem(X, k); S = g.search(P, (lambda P, Z, F: np.array([1-sc(z) for z in Z])) if stage == 0 else predict, "GA", r, 200 if stage == 0 else 300)
    base = np.mean([sc(z) for z in S.Z0]); n = len(S.log); pick = r.choice(np.arange(REF, n), 40, replace=False)
    pick = np.r_[r.choice(REF, 20, replace=False), pick] if stage == 0 else np.r_[pick[:20], np.argsort([l[0] for l in S.log], kind="stable")[:20]]
    Z = [S.log[j][2] for j in pick]
    return S.P.rows(Z, np.array([S.log[j][3] for j in pick])), np.array([sc(z)-base for z in Z], np.float32), np.full(len(pick), i)


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        from sklearn.ensemble import ExtraTreesRegressor
        D = [np.load(f) for f in sys.argv[3:]]
        F, T = np.vstack([d["F"] for d in D]), np.concatenate([d["T"] for d in D])
        m = ExtraTreesRegressor(200, min_samples_leaf=6, max_features=.33, random_state=0, n_jobs=4).fit(F, T); m.n_jobs = 1
        pickle.dump(m, open(sys.argv[2], "wb")); print("rows", F.shape)
    else:
        stage = int(sys.argv[1][-1])
        if stage:
            M = pickle.load(open(sys.argv[5], "rb"))
        with Pool(int(sys.argv[3])) as p:
            R = p.map(job, [(i, stage) for i in range(*map(int, sys.argv[4].split(":")))], chunksize=4)
        F, T, S = (np.concatenate([r[j] for r in R]) for j in range(3))
        np.savez_compressed(sys.argv[2], F=F, T=T, S=S); print(F.shape)
