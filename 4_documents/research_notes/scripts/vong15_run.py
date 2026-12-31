"""Round 15. Method frozen since round 12 (fitness: 2_models_code/models/uf_fitness.npz).
On every base with 0, 5, 15 and 30 irrelevant columns: GA, RS, HC, each with (+) and without (-) the 16
known recipes, answers after 100 and 300 evaluations; baselines with K given: GMMD (diagonal Gaussian
mixture, standardised, 10 starts), SPKM (sparse k-means), KMZ (k-means, standardised, 10 starts).
Usage: DIR OUT WORKERS SEEDS A:B"""
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture

import vong11_ga as g11
import vong12_ga as g
from vong11_base import sparse_kmeans
from vong13_run import FOREST, answers, fitness, load_forest

LEVELS, BUDGETS = (0, 5, 15, 30), (100, 300)


def job(a):
    warnings.filterwarnings("ignore"); i, path, m, seeds = a; z = np.load(path); q, k, y = int(z["q"]), int(z["k"]), z["y"]; X = np.ascontiguousarray(z["X"][:, :q+m])
    out = {"dataset": path.stem.replace("_", "/"), "m": m, "n": len(X), "q": q, "k_": k, "ari": {}, "fit": {}}
    try:
        for inf in (True, False):
            for kind in ("GA", "RS", "HC"):
                v = [answers(g.search(g.Problem(X, k, inf), fitness, kind, np.random.default_rng([15600, i, s]), BUDGETS[-1]), y, BUDGETS) for s in range(seeds)]
                for B, x in zip(BUDGETS, np.mean(v, 0)):
                    c = f"{kind}{'+' if inf else '-'}@{B}"; out["ari"][c], out["fit"][c] = map(float, x)
        Z = (X-X.mean(0))/np.maximum(X.std(0), 1e-12); A = lambda L: float(g11.ari(y-1, np.asarray(L)))
        out["ari"]["GMMD"] = A(GaussianMixture(k, covariance_type="diag", n_init=10, random_state=0, reg_covar=1e-3).fit_predict(Z))
        out["ari"]["KMZ"] = A(KMeans(k, n_init=10, random_state=0).fit_predict(Z)); s = sparse_kmeans(X, k); out["ari"]["SPKM"] = A(s[0] if isinstance(s, tuple) else s)
    except Exception as e:
        out = {"dataset": out["dataset"], "m": m, "error": f"{type(e).__name__}: {e}"[:300]}
    return out


if __name__ == "__main__":
    F = sorted(Path(sys.argv[1]).glob("*.npz")); path = Path(sys.argv[2]); lo, hi = map(int, sys.argv[5].split(":")); load_forest(FOREST)
    done = {(r["dataset"], r["m"]) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
    T = [(i, p, m, int(sys.argv[4])) for i, p in list(enumerate(F))[lo:hi] for m in LEVELS if (p.stem.replace("_", "/"), m) not in done]
    with Pool(int(sys.argv[3])) as P, path.open("a") as h:
        for r in P.imap_unordered(job, T, chunksize=1):
            h.write(json.dumps(r)+"\n"); h.flush()
