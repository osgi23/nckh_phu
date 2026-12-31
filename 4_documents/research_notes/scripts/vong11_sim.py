"""Round-11 TRAINING simulator: round-10 clusters hidden among irrelevant columns.
Index i -> X (min-max), y (0 = background noise), k. Never used for testing."""
import numpy as np

import vong10_sim as s10
from compare_methods import minmax


def sim(i):
    r = np.random.default_rng(np.random.SeedSequence([2026, 11000, i]))
    k, q = int(min(2+r.geometric(.3)-1, 10)), int(r.choice([2, 3, 4, 5, 7, 10]))
    n = int(np.clip(r.integers(35, 110)*k, 120, 500))
    kind = r.choice(["gauss", "gauss", "gauss", "warp", "dense"])
    X, y = s10._dense(r, k, min(q, 5), n) if kind == "dense" else s10._gauss(r, k, q, n)
    X = (X-X.mean(0))/X.std(0)
    if kind == "warp":
        for j in range(X.shape[1]):
            X[:, j] = [np.exp, np.sinh, lambda t: t**3+t][int(r.integers(3))](X[:, j]*r.uniform(.5, 1.1))
    n, q = X.shape
    m = 0 if r.random() < .2 else int(r.integers(1, 31))
    if m:
        E = r.normal(size=(n, m))
        if r.random() < .4:                                   # correlated irrelevant block
            h = int(r.integers(1, 4)); E = E*r.uniform(.3, 1)+r.normal(size=(n, h))@r.normal(size=(h, m))
        for j in range(m):
            c = r.integers(6)
            if c == 0: E[:, j] = r.random(n)
            elif c == 1: E[:, j] = np.exp(E[:, j]*.8)
            elif c == 2: E[:, j] = np.round(E[:, j]*r.choice([1, 2]))
        X = np.c_[X/X.std(0), E/np.maximum(E.std(0), 1e-9)]
    if r.random() < .3:                                       # noisy copies of informative columns
        c = int(r.integers(1, q+1)); X = np.c_[X, X[:, r.integers(0, q, c)]*r.uniform(.5, 1.5, c)+r.normal(size=(n, c))*r.uniform(.1, .8)]
    X = X[:, r.permutation(X.shape[1])]
    X = X[:, np.ptp(X, axis=0) > 0]
    return minmax(X), y, k
