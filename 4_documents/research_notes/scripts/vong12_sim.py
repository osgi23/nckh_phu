"""Round-12 TRAINING tables: half irrelevant-column tables of round 11, a quarter
round-10 tables (all families), a quarter shape/dense tables hidden among noise
columns. n <= 400. Never used for testing."""
import numpy as np

import vong10_sim as s10
import vong11_sim as s11
from compare_methods import minmax


def sim(i):
    r = np.random.default_rng(np.random.SeedSequence([2026, 12000, i])); c = i % 4
    if c < 2:
        X, y, k = s11.sim(20000+i)
    elif c == 2:
        X, y, k = s10.sim(20000+i//4)
    else:
        X, y, k = s10.sim([8, 9, 10, 11][(i//4) % 4]+12*(3000+i))      # indices 8-11 mod 12 = shape, dense
        m = int(r.integers(1, 11)); E = r.random((len(X), m)) if r.random() < .5 else np.clip(r.normal(.5, .18, (len(X), m)), 0, 1)
        X = np.c_[X, E*r.uniform(.5, 1.)]
        X = X[:, r.permutation(X.shape[1])]
    if len(X) > 400:
        j = r.permutation(len(X))[:400]; X, y = X[j], y[j]
    X = X[:, np.ptp(X, axis=0) > 1e-9]
    u = np.unique(y[y > 0]); return minmax(X), np.where(y > 0, np.searchsorted(u, y)+1, 0), len(u)
