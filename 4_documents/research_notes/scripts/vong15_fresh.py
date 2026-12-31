"""Round-15 test bases, 180, new draws; every base has 30 irrelevant columns stored last,
so that its first m of them give nested noise levels (0, 5, 15, 30). At most 300 rows.
 shp  60  shapes of clusterSim / mlbench (vong12_fresh), noise U(0,1) on the scaled table
 rep  60  repliclust 0.0.3 (elongated, unequal, non-Gaussian, overlapping clusters);
          noise = independently permuted copies of its own columns (same marginals)
 hrd  60  genRandomClust as in round 13 but with overlapping clusters, its own noise columns
No outliers. Parameters from SeedSequence([2026, code, i]); nothing is dropped.
Usage: OUT CLUSTERSIM_DIR shp|hrd [A:B] [dev]    |    OUT - rep [A:B] [dev]  (needs repliclust)"""
import sys
from pathlib import Path

import numpy as np

CODE, N = {"shp": 15100, "rep": 15200, "hrd": 15300}, 60


def rep(r):
    from repliclust import Archetype, DataGenerator, set_seed
    hi = float(r.uniform(*OVER)); c = dict(dim=int(r.integers(2, 11)), n_clusters=int(r.integers(2, 9)), n_samples=300, max_overlap=round(hi, 4), min_overlap=round(hi*.8, 4),
        aspect_ref=round(float(r.uniform(1, 5)), 2), aspect_maxmin=round(float(r.uniform(1, 5)), 2), radius_maxmin=round(float(r.uniform(1, 5)), 2), imbalance_ratio=round(float(r.uniform(1, 5)), 2),
        distributions=[["normal"], ["exponential"], [("standard_t", {"df": 5})], ["normal", "exponential"]][int(r.integers(4))])
    set_seed(int(r.integers(2**31-1))); X, y, _ = DataGenerator(Archetype(**c)).synthesize(quiet=True); q = X.shape[1]
    return np.unique(y, return_inverse=True)[1]+1, np.c_[X, np.stack([r.permutation(X[:, r.integers(q)]) for _ in range(30)], 1)], q, c


OVER, SEP = (.005, .1), (-.25, .05)


def make(fam, i, out, cs, dev=0):
    r = np.random.default_rng(np.random.SeedSequence([2026, CODE[fam]+dev, i])); f = out/f"tmp_{fam}{i}.txt"
    if fam == "rep":
        y, X, q, call = rep(r)
    else:
        from vong12_fresh import R as R12, SHAPES, shape_call
        from vong13_fresh import RC, run
        seed = r.integers(2**31-1)
        if fam == "shp":
            call = shape_call(r, SHAPES[i % len(SHAPES)]); y, X = run(R12, [seed, cs, call], f); q = X.shape[1]
            X = np.c_[(X-X.min(0))/np.maximum(np.ptp(X, 0), 1e-12), r.random((len(X), 30))]
        else:
            q = int(r.integers(2, 11)); call = [int(r.integers(2, 9)), round(r.uniform(*SEP), 3), q, 30, 0, round(r.uniform(2, 20), 2), 60]; y, X = run(RC, [seed, *call], f)
    j = np.sort(r.permutation(len(X))[:300]); y, X = y[j], X[j]; X = (X-X.min(0))/np.maximum(np.ptp(X, 0), 1e-12); u, z = np.unique(y, return_inverse=True)
    np.savez(out/f"{fam}_{i:03d}.npz", X=np.ascontiguousarray(X), y=z+1, k=len(u), q=q, call=str(call))


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True); a, b = map(int, sys.argv[4].split(":")) if len(sys.argv) > 4 else (0, N)
    for i in range(a, b):
        make(sys.argv[3], i, out, sys.argv[2], 50 if "dev" in sys.argv else 0)
