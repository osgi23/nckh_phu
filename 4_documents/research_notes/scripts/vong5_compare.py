"""Round 5: small graph components as outliers (D) and a DBCV arbiter (E)
(vong5_khai_bao.md).

Per (dataset, seed); A = symmetrised self-tuning 7-NN graph on X:
  P0       baseline DP-GA-PFCM on X                                  (reference)
  A_KMGA   round-4 WA: P0 pipeline on the NJW embedding of A, GA
           seeded at k-means centers (anchor_init = kmeans)            (reference)
  KM_K     k-means (n_init=10) on that embedding                       (reference)
  D_{1,2,5}  connected components of A smaller than tau*n (tau = 1%, 2%, 5%)
           are set aside; A_KMGA runs on the embedding of the remaining
           core; each set-aside point takes the label of its nearest core
           point in X. If the core holds < 50% of the points or < k points,
           nothing is set aside (D = A_KMGA).
The record also stores, for every method above, the DBCV of its partition on
X (Moulavi et al. 2014) and its normalized cut on A, so that the arbiters
  E_DBCV  = P0 or WD, whichever has the higher DBCV
  E_NC    = P0 or WD, whichever has the lower Ncut                     (reference)
are formed in the analysis once WD is fixed. No parameter is tuned on labels.
Usage: vong5_compare.py SUITE OUT.jsonl [SEEDS] [WORKERS]
  SUITE = seen   (95 sets of rounds 3-4, original orders and seeds)
        | fresh5 (clustering-benchmark artificial sets + 8 g2mg/h2mg)
"""
import copy
import json
import os
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import kernel_compare as kc  # noqa: E402
import vong4_compare as v4  # noqa: E402
from arff_load import read_arff  # noqa: E402
from compare_methods import BASE, minmax  # noqa: E402

KNN = kc.KNN
TAUS = {"D_1": 0.01, "D_2": 0.02, "D_5": 0.05}
CDV1 = "/home/user/gagolews/clustering-data-v1"
BENCH = "/home/user/deric/clustering-benchmark/src/main/resources/datasets/artificial"
# Exact duplicates of data used in rounds 1-4, found by comparing sorted
# min-max columns (vong5_khai_bao.md, section 4).
DUPLICATES = {"3-spiral", "D31", "R15", "aggregation", "atom", "chainlink", "cluto-t4-8k",
              "cluto-t5-8k", "cluto-t7-10k", "cluto-t8-8k", "compound", "engytime", "flame",
              "hepta", "jain", "lsun", "pathbased", "s-set1", "s-set2", "target", "tetra",
              "twodiamonds", "wingnut"}
GAUSS5 = [f"{fam}/{fam}_{d}_{s}" for fam in ("g2mg", "h2mg") for d in (4, 16) for s in (30, 50)]


def bench_names():
    """Mechanical criteria: not a duplicate, parses, 2 <= k <= 40, n >= 200,
    2 <= d <= 10."""
    keep = []
    for f in sorted(Path(BENCH).glob("*.arff")):
        if f.stem in DUPLICATES:
            continue
        try:
            X, y = read_arff(f)
        except ValueError:
            continue
        k = len(np.unique(y[y > 0]))
        if 2 <= k <= 40 and len(X) >= 200 and 2 <= X.shape[1] <= 10:
            keep.append(f.stem)
    return keep


def family(name):
    """Robustness grouping: strip a trailing number (and 'n')."""
    base = name.split("/", 1)[1]
    return re.sub(r"[-_]?\d+n?$", "", base)


def items(suite):
    if suite == "seen":
        return [("v4seen", p, o) for p, o in v4.items("seen")] + \
               [("v4fresh", p, o) for p, o in v4.items("fresh4")]
    if suite == "fresh5":
        paths = [f"bench/{n}" for n in bench_names()]+GAUSS5
        return [("fresh5", p, 1100+i) for i, p in enumerate(paths)]
    raise ValueError(suite)


def load(path, order):
    if path.startswith("bench/"):
        X, y = read_arff(Path(BENCH)/f"{path.split('/', 1)[1]}.arff")
        X = minmax(X)
        if len(X) > kc.SUBSAMPLE:
            rng = np.random.default_rng(np.random.SeedSequence([2026, order, 12345]))
            idx = np.sort(rng.choice(len(X), kc.SUBSAMPLE, replace=False))
            X, y = minmax(X[idx]), y[idx]
        return X, y, int(len(np.unique(y[y > 0])))
    return v4.load(path, order, CDV1)


def core_mask(A, tau, k):
    from scipy.sparse.csgraph import connected_components
    n = A.shape[0]
    _, comp = connected_components(A > 0, directed=False)
    sizes = np.bincount(comp)
    core = sizes[comp] >= tau*n
    if core.sum() < 0.5*n or core.sum() < k or core.all():
        return np.ones(n, bool)
    return core


def run_task(task):
    src, path, order, run = task
    from scipy.spatial.distance import cdist
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_mutual_info_score
    from common.dbcv import dbcv
    from common.kernel_pfcm import normalized_cut, self_tuning_affinity, spectral_embedding
    from common.metrics import quality
    from common.registry import fit_method
    X, y, k = load(path, order)
    keep = y > 0
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rule = BASE["hard_labels"]
    rec = {"suite": src, "dataset": path, "run": run+1, "seed": seed, "k": k, "n": int(len(X)),
           "oracle_ari": kc.voronoi_oracle(X, y)}
    sols, secs = {}, {}
    kmcfg = dict(copy.deepcopy(BASE), anchor_init="kmeans")

    t = time.perf_counter()
    sols["P0"] = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                            copy.deepcopy(BASE)).labels(rule)
    secs["P0"] = time.perf_counter()-t

    t = time.perf_counter()
    A = self_tuning_affinity(X, KNN, "knn")
    t_graph = time.perf_counter()-t

    def spectral_gakm(mask):
        t = time.perf_counter()
        Ac = A[np.ix_(mask, mask)]
        Y = minmax(spectral_embedding(X[mask], k, A=Ac))
        km = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
        t_km = time.perf_counter()-t
        z = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), kmcfg).labels(rule)
        full, fullkm = np.empty(len(X), int), np.empty(len(X), int)
        full[mask], fullkm[mask] = z, km
        if not mask.all():
            near = np.argmin(cdist(X[~mask], X[mask]), axis=1)
            full[~mask], fullkm[~mask] = z[near], km[near]
        return full, fullkm, time.perf_counter()-t, t_km

    whole = np.ones(len(X), bool)
    sols["A_KMGA"], sols["KM_K"], secs["A_KMGA"], secs["KM_K"] = spectral_gakm(whole)
    cache = {}
    for name, tau in TAUS.items():
        mask = core_mask(A, tau, k)
        rec[f"{name}_core"] = float(mask.mean())
        if mask.all():
            sols[name], secs[name] = sols["A_KMGA"], secs["A_KMGA"]
            continue
        key = mask.tobytes()
        if key not in cache:
            z, _, s, _ = spectral_gakm(mask)
            cache[key] = (z, s)
        sols[name], secs[name] = cache[key]
    for m in sols:
        if m != "P0":
            secs[m] += t_graph

    for name, z in sols.items():
        q = quality(y[keep], z[keep])
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
        rec[f"{name}_seconds"] = secs[name]
        t = time.perf_counter()
        rec[f"{name}_dbcv"] = dbcv(X, z)
        rec[f"{name}_dbcv_seconds"] = time.perf_counter()-t
        rec[f"{name}_ncut"] = normalized_cut(A, z)
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    tasks = [(src, p, order, run) for src, p, order in items(suite)
             for run in range(seeds) if (p, run+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
