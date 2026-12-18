"""Round 3: kernel PFCM for non-convex clusters (vong3_kernel_khai_bao.md).

Per (dataset, seed):
  P0   baseline DP-GA-PFCM (corrected_reference, 80 x 100) on X
  KI   PFCM with Gaussian kernel distance, prototypes in input space,
       started at P0's centers/parameters (sanity check: still Voronoi)
  KF   PFCM in kernel feature space, started at P0's U/T and parameters
  SP{F,K}_GA  the P0 pipeline run on the self-tuning spectral embedding of X,
              graph F = full affinity, K = symmetrised 7-NN graph
  SP{F,K}_1   one PFCM run (a=b=1, w=eta=2) from DPC anchors on that embedding
  NC_{F,K}_{GA,1}  normalized-cut arbiter: P0 or the SP solution, whichever
              has the lower Ncut on the same graph
  KM_K        k-means (n_init=10) on the K embedding, reference only
Kernel width and graph scale use knn = 7 (Zelnik-Manor & Perona 2004); no
parameter is tuned on any data. Labels only enter the metrics.
Usage: kernel_compare.py SUITE OUT.jsonl [SEEDS] [WORKERS] [DATA_DIR]
  SUITE = heldout2 (round-2 held-out, seen) | fresh3 (round-3 confirmation)
"""
import copy
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from compare_methods import BASE, FRESH, load_cdv1, minmax  # noqa: E402

KNN = 7
SUBSAMPLE = 2000
FRESH3 = ["fcps/engytime", "sipu/a2", "sipu/d31", "sipu/s1", "sipu/s2", "sipu/s3", "sipu/s4",
          "sipu/unbalance", "sipu/worms_2", "sipu/worms_64",
          "wut/circles", "wut/isolation", "wut/labirynth", "wut/olympic", "wut/stripes",
          "wut/trajectories", "wut/trapped_lovers",
          "graves/ring_noisy", "graves/zigzag_noisy", "graves/zigzag_outliers",
          "other/chameleon_t4_8k", "other/chameleon_t5_8k", "other/chameleon_t7_10k",
          "other/chameleon_t8_8k", "other/hdbscan", "other/iris5", "other/square"]


def items(suite):
    if suite == "heldout2":
        paths = [f"{b}/{n}" for b, ns in FRESH.items() for n in ns]
        return [(p, 700+i) for i, p in enumerate(paths)]
    if suite == "fresh3":
        return [(p, 900+i) for i, p in enumerate(FRESH3)]
    raise ValueError(suite)


def load(path, order, data_dir):
    X, y, _ = load_cdv1(data_dir, path)
    if len(X) > SUBSAMPLE:
        rng = np.random.default_rng(np.random.SeedSequence([2026, order, 12345]))
        idx = np.sort(rng.choice(len(X), SUBSAMPLE, replace=False))
        X, y = minmax(X[idx]), y[idx]
    return X, y, int(len(np.unique(y[y > 0])))


def voronoi_oracle(X, y):
    """ARI of assigning each labelled point to the nearest true-class mean:
    how well the truth can be expressed by centroids at all (labels only)."""
    from sklearn.metrics import adjusted_rand_score
    keep = y > 0
    Xl, yl = X[keep], y[keep]
    classes = np.unique(yl)
    means = np.array([Xl[yl == c].mean(axis=0) for c in classes])
    z = np.argmin(((Xl[:, None, :]-means[None])**2).sum(-1), axis=1)
    return float(adjusted_rand_score(yl, classes[z]))


def run_task(task):
    suite, path, order, run, data_dir = task
    from sklearn.metrics import adjusted_mutual_info_score
    from sklearn.cluster import KMeans
    from common.density_peak import density_peak_centers
    from common.kernel_pfcm import (gaussian_kernel, knn_bandwidth, kpfcm_feature, kpfcm_input,
                                    normalized_cut, self_tuning_affinity, spectral_embedding)
    from common.numerics import solve_pfcm
    from common.metrics import quality
    from common.registry import fit_method
    X, y, k = load(path, order, data_dir)
    keep = y > 0
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rule = BASE["hard_labels"]
    rec = {"suite": suite, "dataset": path, "run": run+1, "seed": seed, "k": k, "n": int(len(X)),
           "oracle_ari": voronoi_oracle(X, y)}
    sols, secs = {}, {}

    t = time.perf_counter()
    p0 = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(BASE))
    sols["P0"], secs["P0"] = p0.labels(rule), time.perf_counter()-t
    params = dict(p0.params)
    sigma = knn_bandwidth(X, KNN)
    rec["sigma"] = sigma

    t = time.perf_counter()
    ki = kpfcm_input(X, p0.centers, params, sigma, BASE["max_iter"], BASE["tol"], BASE["gamma_refresh"])
    sols["KI"], secs["KI"] = ki.labels(rule), time.perf_counter()-t

    t = time.perf_counter()
    kf = kpfcm_feature(gaussian_kernel(X, sigma), p0.membership, p0.typicality, params,
                       BASE["max_iter"], BASE["tol"], BASE["gamma_refresh"])
    sols["KF"], secs["KF"] = kf.labels(rule), time.perf_counter()-t
    rec["KF_iterations"] = kf.iterations

    for g, graph in (("F", "full"), ("K", "knn")):
        t = time.perf_counter()
        A = self_tuning_affinity(X, KNN, graph)
        Y = minmax(spectral_embedding(X, k, A=A))
        t_embed = time.perf_counter()-t
        t = time.perf_counter()
        sp = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), copy.deepcopy(BASE))
        sols[f"SP{g}_GA"], secs[f"SP{g}_GA"] = sp.labels(rule), t_embed+time.perf_counter()-t
        t = time.perf_counter()
        anchors, _ = density_peak_centers(Y, k, BASE)
        one = solve_pfcm(Y, anchors.copy(), dict(BASE, a=1.0, b=1.0, w=2.0, eta=2.0))
        sols[f"SP{g}_1"], secs[f"SP{g}_1"] = one.labels(rule), t_embed+time.perf_counter()-t
        nc0 = normalized_cut(A, sols["P0"])
        for v in ("GA", "1"):
            ncv = normalized_cut(A, sols[f"SP{g}_{v}"])
            pick = f"SP{g}_{v}" if ncv < nc0 else "P0"
            sols[f"NC_{g}_{v}"] = sols[pick]
            rec[f"NC_{g}_{v}_pick"] = pick
            secs[f"NC_{g}_{v}"] = secs["P0"]+secs[f"SP{g}_{v}"]
        if g == "K":
            t = time.perf_counter()
            sols["KM_K"] = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
            secs["KM_K"] = t_embed+time.perf_counter()-t

    for name, z in sols.items():
        q = quality(y[keep], z[keep])
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
        rec[f"{name}_seconds"] = secs[name]
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    data_dir = sys.argv[5] if len(sys.argv) > 5 else "/home/user/gagolews/clustering-data-v1"
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    tasks = [(suite, p, order, run, data_dir) for p, order in items(suite)
             for run in range(seeds) if (p, run+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
