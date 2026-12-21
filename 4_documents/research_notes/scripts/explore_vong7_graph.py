"""Exploration before round 7 (directions 3-4: graph construction), SEEN data,
one deterministic run per set. Proxy: k-means (n_init=10, random_state=0) on
the NJW embedding, since A_KMGA - KM_K stayed within +-0.01 in rounds 3-6.

Graphs (all symmetrised, self-tuning scale s_i = distance to the knn-th
distinct neighbour unless stated):
  G5, G7, G10, G15  self-tuning kNN graph, knn = 5, 7, 10, 15 (G7 = rounds 4-6)
  MR7   G7 edges, distance replaced by mutual reachability max(s_i, s_j, d_ij)
  MUT7  mutual 7-NN graph (edge only if each is among the other's 7 NN),
        plus each point's single nearest neighbour so no point is isolated
Usage: explore_vong7_graph.py OUT.jsonl [WORKERS]
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from explore_vong7 import load, seen_items  # noqa: E402
from compare_methods import minmax  # noqa: E402

GRAPHS = ["G5", "G7", "G10", "G15", "MR7", "MUT7"]


def affinity(X, name):
    from common.kernel_pfcm import knn_distances
    knn = {"G5": 5, "G10": 10, "G15": 15}.get(name, 7)
    s, d = knn_distances(X, knn)
    s = np.maximum(s, 1e-12)
    near = d <= s[:, None]
    np.fill_diagonal(near, False)
    if name == "MUT7":
        nn1 = np.argmin(np.where(np.eye(len(X), dtype=bool), np.inf, d), axis=1)
        edges = near & near.T
        edges[np.arange(len(X)), nn1] = True
        edges |= edges.T
    else:
        edges = near | near.T
    dist = np.maximum(np.maximum(s[:, None], s[None, :]), d) if name == "MR7" else d
    A = np.where(edges, np.exp(-dist**2/np.outer(s, s)), 0.0)
    np.fill_diagonal(A, 0.0)
    return A


def task(item):
    path, order = item
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    from common.kernel_pfcm import spectral_embedding
    X, y, k = load(path, order)
    keep = y > 0
    rec = {"dataset": path, "k": k, "n": int(len(X))}
    for g in GRAPHS:
        Y = minmax(spectral_embedding(X, k, A=affinity(X, g)))
        z = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
        rec[f"{g}_ari"] = float(adjusted_rand_score(y[keep], z[keep]))
    return rec


def main():
    out = Path(sys.argv[1])
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
    done = set()
    if out.exists():
        done = {json.loads(line)["dataset"] for line in out.read_text().splitlines()}
    items = [it for it in seen_items() if it[0] not in done]
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(task, items, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
