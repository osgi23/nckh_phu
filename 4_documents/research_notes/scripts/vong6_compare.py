"""Round 6 (vong6_khai_bao.md): a dedicated non-convex confirmation for the
proposed method and a portfolio with a DBCV selector.

Per (dataset, seed):
  P0       baseline DP-GA-PFCM on X                                   (reference)
  A_KMGA   proposed: P0 pipeline on the NJW embedding of the symmetrised
           self-tuning 7-NN graph, GA seeded at k-means centers
  KM_K     k-means (n_init=10) on that embedding                        (reference)
  GEN      Genie, gini_threshold = 0.3 (Gagolewski, Bartoszuk & Cena 2016)
  GMM      Gaussian mixture, full covariance, n_init=5, random_state=0
  PF_DBCV  (formed in the analysis) the member of {A_KMGA, GEN, GMM} with the
           highest DBCV on X; ties keep the earlier member in that order
The portfolio members were fixed by the exploration in kham_pha_vong6.md.
Labels only enter the metrics.
Usage: vong6_compare.py SUITE OUT.jsonl [SEEDS] [WORKERS]
  SUITE = fresh6 (40 new non-convex sets + 12 g2mg/h2mg + 10 real-world sets)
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
from arff_load import read_arff  # noqa: E402
from compare_methods import BASE, minmax  # noqa: E402
from vong5_compare import CDV1  # noqa: E402

KNN = kc.KNN
REAL = "/home/user/deric/clustering-benchmark/src/main/resources/datasets/real-world"
REAL6 = ["balance-scale", "dermatology", "haberman", "heart-statlog", "letter", "tae", "thy",
         "vehicle", "wisc", "zoo"]
GAUSS6 = [f"{fam}/{fam}_{d}_{s}" for fam in ("g2mg", "h2mg") for d in (2, 8, 32) for s in (10, 40)]
FAMILIES = ["arcs"]*6+["rings"]*6+["spirals"]*6+["bands"]*6+["mixed"]*6+["shapes3d"]*5+["embedded"]*5


# ---------------------------------------------------------------- generator
def _arc(rng, n, c, r, t0, t1, sd):
    t = rng.uniform(t0, t1, n)
    return np.c_[c[0]+r*np.cos(t), c[1]+r*np.sin(t)]+rng.normal(0, sd, (n, 2))


def _family_2d(rng, fam):
    """Return (list of class point clouds, largest noise sd) for a 2-D family."""
    if fam == "arcs":   # chain of interleaved half-moons (two-moons generalised to k)
        k = int(rng.integers(2, 5))
        lift, sd = rng.uniform(0.3, 0.6), rng.uniform(0.04, 0.1)
        parts = []
        for j in range(k):
            r = rng.uniform(0.9, 1.1)
            t0 = (0.0 if j % 2 == 0 else np.pi)+rng.uniform(-0.15, 0.15)
            c = (1.2*j, 0.0 if j % 2 == 0 else lift)
            parts.append(_arc(rng, int(rng.integers(150, 500)), c, r, t0, t0+np.pi, sd))
        return parts, sd
    if fam == "rings":
        k = int(rng.integers(2, 5))
        radii = np.cumsum(rng.uniform(0.8, 1.4, k))
        sd = rng.uniform(0.04, 0.1)
        return [_arc(rng, int(rng.integers(150, 500)), (0, 0), r, 0, 2*np.pi, sd) for r in radii], sd
    if fam == "spirals":
        k = int(rng.integers(2, 4))
        turns, sd = rng.uniform(1.0, 2.0), rng.uniform(0.01, 0.025)
        parts = []
        for j in range(k):
            n = int(rng.integers(300, 600))
            t = np.sqrt(rng.uniform(0.05, 1, n))*turns*2*np.pi
            ph = 2*np.pi*j/k
            parts.append(np.c_[t*np.cos(t+ph), t*np.sin(t+ph)]/(turns*2*np.pi)+rng.normal(0, sd, (n, 2)))
        return parts, sd
    if fam == "bands":
        k = int(rng.integers(2, 4))
        amp, freq, gap = rng.uniform(0.5, 1.2), rng.uniform(0.6, 1.5), rng.uniform(1.0, 1.6)
        sd = rng.uniform(0.05, 0.12)
        parts = []
        for j in range(k):
            n = int(rng.integers(300, 600))
            x = rng.uniform(0, 2*np.pi, n)
            parts.append(np.c_[x, amp*np.sin(freq*x)+j*gap]+rng.normal(0, sd, (n, 2)))
        return parts, sd
    if fam == "mixed":
        parts, sd = _family_2d(rng, ["arcs", "rings", "spirals"][int(rng.integers(0, 3))])
        lo, hi = np.vstack(parts).min(0), np.vstack(parts).max(0)
        span = float((hi-lo).max())
        for _ in range(int(rng.integers(1, 3))):
            s = rng.uniform(0.04, 0.1)*span
            parts.append(rng.normal(rng.uniform(lo-0.3*span, hi+0.3*span), s, (int(rng.integers(100, 400)), 2)))
        return parts, sd
    raise ValueError(fam)


def _shapes3d(rng):
    """Return (class point clouds, largest noise sd) for a 3-D family."""
    kind, k = int(rng.integers(0, 3)), int(rng.integers(2, 4))
    parts = []
    if kind == 0:   # chain of interlocked rings, radius 1, centres 1.3 apart
        sd = 0.06
        for j in range(k):
            n = int(rng.integers(300, 600))
            t = rng.uniform(0, 2*np.pi, n)
            ring = np.c_[np.cos(t), np.sin(t), np.zeros(n)] if j % 2 == 0 else np.c_[np.cos(t), np.zeros(n), np.sin(t)]
            parts.append(ring+np.r_[1.3*j, 0, 0]+rng.normal(0, sd, (n, 3)))
    elif kind == 1:   # nested spherical shells
        sd = 0.07
        for j in range(k):
            n = int(rng.integers(300, 700))
            v = rng.normal(size=(n, 3))
            parts.append(v/np.linalg.norm(v, axis=1, keepdims=True)*(1.0+1.2*j)+rng.normal(0, sd, (n, 3)))
    else:   # nested half-cylinder sheets
        sd = 0.05
        for j in range(k):
            n = int(rng.integers(300, 600))
            u, w = rng.uniform(0, np.pi, n), rng.uniform(0, 2, n)
            parts.append(np.c_[np.cos(u)*(1+0.9*j), w, np.sin(u)*(1+0.9*j)]+rng.normal(0, sd, (n, 3)))
    return parts, sd


def gen6(i):
    """Fresh non-convex set i (0..39); seed SeedSequence([2026, 6000, i]).
    Rejection (geometry only, never a method): resample until the smallest
    distance between points of two different classes is at least 2 x the
    largest noise sd used. For odd i, 5% uniform background noise in the
    bounding box (label 0, unscored). Family "embedded": a 2-D family padded
    with noise dimensions (sd 0.05) to d in {5, 10} and randomly rotated."""
    from scipy.spatial import cKDTree
    fam = FAMILIES[i]
    rng = np.random.default_rng(np.random.SeedSequence([2026, 6000, i]))
    for attempt in range(500):
        if fam == "shapes3d":
            parts, sd = _shapes3d(rng)
        elif fam == "embedded":
            parts, sd = _family_2d(rng, ["arcs", "rings", "spirals", "bands"][int(rng.integers(0, 4))])
        else:
            parts, sd = _family_2d(rng, fam)
        gaps = [cKDTree(parts[a]).query(parts[b])[0].min()
                for a in range(len(parts)) for b in range(a+1, len(parts))]
        if min(gaps) >= 2*sd:
            break
    else:
        raise RuntimeError(f"gen6({i}): rejection failed")
    X = np.vstack(parts)
    y = np.concatenate([np.full(len(p), j+1) for j, p in enumerate(parts)])
    if fam == "embedded":
        d = int(rng.choice([5, 10]))
        Q, _ = np.linalg.qr(rng.normal(size=(d, d)))
        X = np.c_[X, rng.normal(0, 0.05, (len(X), d-2))] @ Q.T
    if i % 2 == 1:
        lo, hi = X.min(0), X.max(0)
        noise = rng.uniform(lo, hi, (int(0.05*len(X)), X.shape[1]))
        X, y = np.vstack([X, noise]), np.concatenate([y, np.zeros(len(noise), int)])
    return minmax(X), y, len(parts)


# ---------------------------------------------------------------- suite
def items(suite):
    if suite != "fresh6":
        raise ValueError(suite)
    paths = [f"gen6/{FAMILIES[i]}_{i:02d}" for i in range(len(FAMILIES))]
    paths += GAUSS6+[f"real/{n}" for n in REAL6]
    return [(p, 1300+i) for i, p in enumerate(paths)]


def load(path, order):
    kind, name = path.split("/", 1)
    if kind == "gen6":
        return gen6(int(name.rsplit("_", 1)[1]))
    if kind == "real":
        X, y = read_arff(Path(REAL)/f"{name}.arff")
        X = minmax(X)
        if len(X) > kc.SUBSAMPLE:
            rng = np.random.default_rng(np.random.SeedSequence([2026, order, 12345]))
            idx = np.sort(rng.choice(len(X), kc.SUBSAMPLE, replace=False))
            X, y = minmax(X[idx]), y[idx]
        return X, y, int(len(np.unique(y[y > 0])))
    return kc.load(path, order, CDV1)


def run_task(task):
    path, order, run = task
    import genieclust
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_mutual_info_score
    from sklearn.mixture import GaussianMixture
    from common.dbcv import dbcv
    from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
    from common.metrics import quality
    from common.registry import fit_method
    X, y, k = load(path, order)
    keep = y > 0
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rule = BASE["hard_labels"]
    rec = {"dataset": path, "run": run+1, "seed": seed, "k": k, "n": int(len(X)), "d": int(X.shape[1]),
           "oracle_ari": kc.voronoi_oracle(X, y)}
    sols, secs = {}, {}

    t = time.perf_counter()
    sols["P0"] = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(BASE)).labels(rule)
    secs["P0"] = time.perf_counter()-t

    t = time.perf_counter()
    A = self_tuning_affinity(X, KNN, "knn")
    Y = minmax(spectral_embedding(X, k, A=A))
    t_embed = time.perf_counter()-t
    t = time.perf_counter()
    sols["KM_K"] = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
    secs["KM_K"] = t_embed+time.perf_counter()-t
    t = time.perf_counter()
    sols["A_KMGA"] = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed),
                                dict(copy.deepcopy(BASE), anchor_init="kmeans")).labels(rule)
    secs["A_KMGA"] = t_embed+time.perf_counter()-t
    t = time.perf_counter()
    sols["GEN"] = np.asarray(genieclust.Genie(n_clusters=k, gini_threshold=0.3).fit_predict(X))
    secs["GEN"] = time.perf_counter()-t
    t = time.perf_counter()
    sols["GMM"] = GaussianMixture(k, covariance_type="full", n_init=5, random_state=0).fit_predict(X)
    secs["GMM"] = time.perf_counter()-t

    for name, z in sols.items():
        q = quality(y[keep], z[keep])
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
        rec[f"{name}_seconds"] = secs[name]
        t = time.perf_counter()
        rec[f"{name}_dbcv"] = dbcv(X, z)
        rec[f"{name}_dbcv_seconds"] = time.perf_counter()-t
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    tasks = [(p, order, run) for p, order in items(suite) for run in range(seeds) if (p, run+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
