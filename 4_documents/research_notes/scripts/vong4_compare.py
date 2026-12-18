"""Round 4: three follow-ups of round 3 (vong4_khai_bao.md).

Per (dataset, seed); graph = symmetrised self-tuning 7-NN graph, embedding Y
= NJW spectral embedding of that graph (as SPK in round 3):
  P0          baseline DP-GA-PFCM on X                       (reference)
  SPK_GA      round-3 winner: P0 pipeline on Y, DPC anchors  (reference)
  KM_K        k-means (n_init=10) on Y                       (reference)
  Direction A (initialisation on Y):
    A_KM1     one PFCM (a=b=1, w=eta=2) started at the k-means centers on Y
    A_KMGA    P0 pipeline on Y with anchor_init = kmeans (GA seeded at them)
  Direction B (normalized-cut arbiter, P0 vs a spectral solution):
    B_GA      P0 or SPK_GA   (round-3 NC_K_GA)
    B_KM1     P0 or A_KM1
    B_KMGA    P0 or A_KMGA
  Direction C (label-free kernel width for feature-space kernel PFCM):
    KF        round-3 KF, sigma = median 7-NN distance       (reference)
    C_MED     KF with sigma = median pairwise distance (median heuristic)
    C_NC      KF over sigma in {1,2,3,5,10} x sigma_7nn plus sigma_median,
              keep the partition with the lowest Ncut on the 7-NN graph
All KF variants start from P0's memberships, typicalities and parameters.
No parameter is tuned on labels. Labels only enter the metrics.
Usage: vong4_compare.py SUITE OUT.jsonl [SEEDS] [WORKERS] [DATA_DIR]
  SUITE = seen   (round-3 heldout2 + fresh3, same orders/seeds as round 3)
        | fresh4 (round-4 confirmation: cdc, g2mg/h2mg, new synthetic sets)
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

import kernel_compare as kc  # noqa: E402
from compare_methods import BASE, minmax  # noqa: E402

KNN = kc.KNN
SIGMA_GRID = (1.0, 2.0, 3.0, 5.0, 10.0)
CDC = ["DS1", "DS4", "DS6", "DS7", "DS8", "DS10", "DS11", "DS12", "DS13", "DS15", "DS16", "DS17"]
GAUSS = [f"{fam}/{fam}_{d}_{s}" for fam in ("g2mg", "h2mg") for d in (2, 8, 32) for s in (30, 50)]
SYNTH = ["moons", "moons_noisy", "circles", "rings3", "spirals2", "spirals3",
         "ring_blob", "crescents_blob", "moons_unbalanced", "waves"]


def synth(name, i):
    """Fresh non-convex 2-D sets; generator seed SeedSequence([2026, 4000, i]).
    Label 0 = uniform background noise (not scored)."""
    rng = np.random.default_rng(np.random.SeedSequence([2026, 4000, i]))

    def arc(n, cx, cy, r, t0, t1, noise):
        t = rng.uniform(t0, t1, n)
        return np.c_[cx+r*np.cos(t), cy+r*np.sin(t)]+rng.normal(0, noise, (n, 2))

    def spiral(n, phase, turns, noise):
        t = np.sqrt(rng.uniform(0.04, 1, n))*turns*2*np.pi
        return np.c_[t*np.cos(t+phase), t*np.sin(t+phase)]/(turns*2*np.pi)+rng.normal(0, noise, (n, 2))

    parts = []
    if name in ("moons", "moons_noisy", "moons_unbalanced"):
        noise = {"moons": 0.06, "moons_noisy": 0.12, "moons_unbalanced": 0.08}[name]
        n1, n2 = (700, 300) if name == "moons_unbalanced" else (500, 500)
        parts = [arc(n1, 0, 0, 1, 0, np.pi, noise), arc(n2, 1, 0.5, 1, np.pi, 2*np.pi, noise)]
    elif name == "circles":
        parts = [arc(500, 0, 0, 1, 0, 2*np.pi, 0.04), arc(500, 0, 0, 0.5, 0, 2*np.pi, 0.04)]
    elif name == "rings3":
        parts = [arc(300, 0, 0, 1, 0, 2*np.pi, 0.08), arc(500, 0, 0, 2, 0, 2*np.pi, 0.08),
                 arc(700, 0, 0, 3, 0, 2*np.pi, 0.08)]
    elif name == "spirals2":
        parts = [spiral(500, 0, 1.5, 0.02), spiral(500, np.pi, 1.5, 0.02)]
    elif name == "spirals3":
        parts = [spiral(500, p, 1.2, 0.015) for p in (0, 2*np.pi/3, 4*np.pi/3)]
    elif name == "ring_blob":
        parts = [arc(600, 0, 0, 1, 0, 2*np.pi, 0.06), rng.normal(0, 0.15, (300, 2))]
    elif name == "crescents_blob":
        parts = [arc(400, 0, 0, 1, 0, np.pi, 0.07), arc(400, 1, 0.5, 1, np.pi, 2*np.pi, 0.07),
                 rng.normal([3.2, 0.2], 0.25, (400, 2))]
    elif name == "waves":
        for off in (0.0, 0.8):
            x = rng.uniform(0, 4*np.pi, 500)
            parts.append(np.c_[x, np.sin(x)+off]+rng.normal(0, 0.08, (500, 2)))
    else:
        raise ValueError(name)
    X = np.vstack(parts)
    y = np.concatenate([np.full(len(p), j+1) for j, p in enumerate(parts)])
    if name in ("rings3", "crescents_blob"):
        lo, hi = X.min(0), X.max(0)
        noise = rng.uniform(lo, hi, (int(0.05*len(X)), 2))
        X, y = np.vstack([X, noise]), np.concatenate([y, np.zeros(len(noise), int)])
    return minmax(X), y, len(parts)


def items(suite):
    if suite == "seen":
        return kc.items("heldout2")+kc.items("fresh3")
    if suite == "fresh4":
        paths = [f"cdc/{n}" for n in CDC]+GAUSS+[f"synth/{n}" for n in SYNTH]
        return [(p, 1000+i) for i, p in enumerate(paths)]
    raise ValueError(suite)


def load(path, order, data_dir):
    if path.startswith("synth/"):
        return synth(path.split("/", 1)[1], SYNTH.index(path.split("/", 1)[1]))
    return kc.load(path, order, data_dir)


def run_task(task):
    suite, path, order, run, data_dir = task
    from scipy.spatial.distance import pdist
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_mutual_info_score
    from common.kernel_pfcm import (gaussian_kernel, knn_bandwidth, kpfcm_feature,
                                    normalized_cut, self_tuning_affinity, spectral_embedding)
    from common.metrics import quality
    from common.numerics import solve_pfcm
    from common.registry import fit_method
    X, y, k = load(path, order, data_dir)
    keep = y > 0
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rule = BASE["hard_labels"]
    rec = {"suite": suite, "dataset": path, "run": run+1, "seed": seed, "k": k, "n": int(len(X)),
           "oracle_ari": kc.voronoi_oracle(X, y)}
    sols, secs = {}, {}

    def timed(name, fn):
        t = time.perf_counter()
        out = fn()
        secs[name] = time.perf_counter()-t
        return out

    p0 = timed("P0", lambda: fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                                        copy.deepcopy(BASE)))
    sols["P0"] = p0.labels(rule)

    t = time.perf_counter()
    A = self_tuning_affinity(X, KNN, "knn")
    Y = minmax(spectral_embedding(X, k, A=A))
    t_embed = time.perf_counter()-t

    sp = timed("SPK_GA", lambda: fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed),
                                            copy.deepcopy(BASE)))
    sols["SPK_GA"] = sp.labels(rule)
    km = timed("KM_K", lambda: KMeans(k, n_init=10, random_state=0).fit(Y))
    sols["KM_K"] = km.labels_
    one = timed("A_KM1", lambda: solve_pfcm(Y, km.cluster_centers_.copy(),
                                            dict(BASE, a=1.0, b=1.0, w=2.0, eta=2.0)))
    sols["A_KM1"] = one.labels(rule)
    secs["A_KM1"] += secs["KM_K"]
    kmga = timed("A_KMGA", lambda: fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed),
                                              dict(copy.deepcopy(BASE), anchor_init="kmeans")))
    sols["A_KMGA"] = kmga.labels(rule)
    for m in ("SPK_GA", "KM_K", "A_KM1", "A_KMGA"):
        secs[m] += t_embed

    nc = {m: normalized_cut(A, sols[m]) for m in ("P0", "SPK_GA", "A_KM1", "A_KMGA")}
    for b, m in (("B_GA", "SPK_GA"), ("B_KM1", "A_KM1"), ("B_KMGA", "A_KMGA")):
        pick = m if nc[m] < nc["P0"] else "P0"
        sols[b], rec[f"{b}_pick"], secs[b] = sols[pick], pick, secs["P0"]+secs[m]

    params = dict(p0.params)
    s7 = knn_bandwidth(X, KNN)
    smed = float(np.median(pdist(X)))
    rec["sigma_7nn"], rec["sigma_median"] = s7, smed

    def kf(sigma):
        return kpfcm_feature(gaussian_kernel(X, sigma), p0.membership, p0.typicality, params,
                             BASE["max_iter"], BASE["tol"], BASE["gamma_refresh"]).labels(rule)

    sols["KF"] = timed("KF", lambda: kf(s7))
    sols["C_MED"] = timed("C_MED", lambda: kf(smed))
    t = time.perf_counter()
    grid = [("x1", None)]+[(f"x{g:g}", g*s7) for g in SIGMA_GRID[1:]]+[("med", smed)]
    best = None
    for tag, sigma in grid:
        z = sols["KF"] if sigma is None else (sols["C_MED"] if tag == "med" else kf(sigma))
        score = normalized_cut(A, z)
        if best is None or score < best[0]:
            best = (score, tag, z)
    secs["C_NC"] = secs["KF"]+secs["C_MED"]+time.perf_counter()-t
    sols["C_NC"], rec["C_NC_pick"] = best[2], best[1]
    for m in ("KF", "C_MED", "C_NC"):
        secs[m] += secs["P0"]

    for name, z in sols.items():
        q = quality(y[keep], z[keep])
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
        rec[f"{name}_seconds"] = secs[name]
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 5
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
