"""Dev check: which partition of the GA's log to return. Usage: MODEL [WORKERS]
best = highest fitness; medoid m = among the m best distinct partitions, the one
that agrees most with the others; cons m = average-linkage consensus of the m best."""
import pickle
import sys
from multiprocessing import Pool

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

import vong12_ga as g
import vong12_run as run
import vong12_train as tr
from vong11_ga import ari


def top(S, m):
    out, seen = [], set()
    for j in np.argsort([l[0] for l in S.log], kind="stable"):
        z = S.log[j][2]; b = z.astype(np.int16).tobytes()
        if b not in seen:
            seen.add(b); out.append(z)
        if len(out) == m:
            break
    return out


def medoid(S, m):
    Z = top(S, m); A = np.array([[ari(a, b) for b in Z] for a in Z]); return Z[int(A.sum(1).argmax())]


def cons(S, m):
    Z = top(S, m); C = 1-np.mean([z[:, None] == z[None] for z in Z], 0); np.fill_diagonal(C, 0)
    return fcluster(linkage(squareform(C, checks=False), "average"), S.P.k, "maxclust")-1


def job(a):
    t, i = a; X, y, k, name = run.load(t); m = y > 0
    S = g.search(g.Problem(X, k), tr.predict, "GA", np.random.default_rng([12700, i]), 300); sc = lambda z: ari(y[m]-1, z[m])
    return name.split("/")[0], [sc(S.best[1])]+[sc(medoid(S, q)) for q in (5, 10, 20, 40)]+[sc(cons(S, q)) for q in (5, 10, 20, 40)]


if __name__ == "__main__":
    tr.M = pickle.load(open(sys.argv[1], "rb"))
    T = run.tasks("sim", "9100:9220")+run.tasks("paper", "1")
    with Pool(int(sys.argv[2])) as p:
        R = p.map(job, [(t, i) for i, t in enumerate(T)], chunksize=1)
    print("nhóm", ["best", "med5", "med10", "med20", "med40", "cons5", "cons10", "cons20", "cons40"])
    for n in sorted({r[0] for r in R}):
        print(n, np.mean([r[1] for r in R if r[0] == n], 0).round(4))
    A = np.array([r[1] for r in R if r[0].startswith("sim")]); print("sim", A.mean(0).round(4))
