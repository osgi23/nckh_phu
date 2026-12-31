"""Ceiling diagnostic (uses labels as the fitness; training simulator only):
if the fitness were perfect, would evolution beat random search?"""
import sys
import time
from multiprocessing import Pool

import numpy as np

import vong11_ga as g
from vong11_sim import sim


def job(i):
    X, y, k = sim(i); keep = y > 0; t = time.time()
    fn = lambda P, Z, F: np.array([1-g.ari(y[keep]-1, z[keep]) for z in Z])
    return [1-g.search(g.Problem(X, k), fn, m, np.random.default_rng([11100, i]), 300).best[0] for m in ("RS", "HC", "GA0", "GA-X", "GA")]+[X.shape[1], len(X), (time.time()-t)/1500]


if __name__ == "__main__":
    with Pool(4) as p:
        R = np.array(p.map(job, range(5000, 5000+int(sys.argv[1])), chunksize=1))
    d = R[:, 5]
    print("mỗi lượt", R[:, 7].mean().round(4), "s")
    for n, i in (("tất cả", d > 0), ("d ≤ 10", d <= 10), ("d 11–25", (d > 10) & (d <= 25)), ("d > 25", d > 25)):
        print(n, i.sum(), dict(zip(("RS", "HC", "GA0", "GA-X", "GA"), R[i, :5].mean(0).round(4))))
