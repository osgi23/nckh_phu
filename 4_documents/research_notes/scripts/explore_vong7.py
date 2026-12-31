"""Exploration before round 7, on SEEN data only (rounds 4-6 sets, seed 1).

Per dataset (A_KMGA as in rounds 4-6):
  noise sets (any label 0): AUROC / AP of noise scores for label-0 points
    TYP    1 - max_j t_ij of A_KMGA's final PFCM (embedding)       (PFCM's own)
    LEV    1 / norm of the unnormalised top-k eigenvector row       (spectral)
    TYP0   1 - max_j t_ij of P0 (PFCM on X)                         (reference)
    TYP_U  PFCM typicality at A_KMGA's partition, unnormalised eigenvectors
    TYP_D  same on [embedding, minmax(log kNN distance)]
    KNN    distance to the 7th distinct neighbour in X               (baseline)
    LOF    sklearn LOF, 20 neighbours                                (baseline)
    GLOSH  hdbscan outlier score, min_cluster_size 10                (baseline)
    GMMLL  - log-likelihood under GMM(k, full)                       (baseline)
  every set: AUROC of uncertainty scores for each method's own misassigned
    points (after Hungarian matching on labelled points)
    U_AK   1 - max_j u_ij (A_KMGA)      R_AK  d1/d2 to A_KMGA's centres
    R_KM   d1/d2 for KM_K               P_GMM 1 - max posterior of GMM on X
  mode collapse, k >= 8: collapse variants K_GUARD, K_PEN, K_REP (label-free options of fit_meta)
Usage: explore_vong7.py OUT.jsonl [WORKERS] [main|collapse]
(run with OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1)
"""
import copy
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

MODE = "main"

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import vong5_compare as v5  # noqa: E402
import vong6_compare as v6  # noqa: E402
from compare_methods import BASE, minmax  # noqa: E402


def seen_items():
    out = [(p, o) for _, p, o in v5.items("seen")]+[(p, o) for _, p, o in v5.items("fresh5")]
    seen, uniq = set(), []
    for p, o in out+v6.items("fresh6"):
        if p not in seen:
            seen.add(p)
            uniq.append((p, o))
    return uniq


def load(path, order):
    if path.split("/")[0] in ("gen6", "real"):
        return v6.load(path, order)
    return v5.load(path, order)


def auc(score, pos):
    from sklearn.metrics import average_precision_score, roc_auc_score
    if pos.all() or not pos.any():
        return None, None
    return float(roc_auc_score(pos, score)), float(average_precision_score(pos, score))


def errors(y, z):
    from scipy.optimize import linear_sum_assignment
    cy, cz = np.unique(y), np.unique(z)
    C = np.array([[np.sum((y == a) & (z == b)) for b in cz] for a in cy])
    r, c = linear_sum_assignment(-C)
    mapping = {cz[j]: cy[i] for i, j in zip(r, c)}
    return np.array([mapping.get(b, -1) != a for a, b in zip(y, z)])


def ratio(D2):
    s = np.sort(np.sqrt(np.maximum(D2, 0)), axis=1)
    return s[:, 0]/np.maximum(s[:, 1], 1e-12)


def typ_score(F, z, params):
    """1 - max typicality of PFCM's equations evaluated at the partition z:
    centres = cluster means of F, gamma and t from the fitted (a, b, w, eta)."""
    from common.numerics import gamma_values, memberships, squared_distance, typicalities
    labs = np.unique(z)
    C = np.array([F[z == c].mean(axis=0) for c in labs])
    d2 = squared_distance(F, C)
    u = memberships(d2, params["w"])
    g = gamma_values(u, d2, params["w"], 1.0)
    return 1-typicalities(d2, g, params["b"], params["eta"]).max(axis=1)


def task(item):
    path, order = item
    import hdbscan
    from scipy.linalg import eigh
    from scipy.spatial.distance import cdist
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    from sklearn.mixture import GaussianMixture
    from sklearn.neighbors import LocalOutlierFactor
    from common.kernel_pfcm import EPS, knn_distances, self_tuning_affinity
    from common.registry import fit_method
    X, y, k = load(path, order)
    keep = y > 0
    seed = int(np.random.SeedSequence([BASE["seed"], order, 0]).generate_state(1)[0])
    rec = {"dataset": path, "k": k, "n": int(len(X)), "noise": int((~keep).sum())}
    A = self_tuning_affinity(X, 7, "knn")
    deg = np.maximum(A.sum(axis=1), EPS)
    L = A/np.sqrt(np.outer(deg, deg))
    _, vec = eigh(L, subset_by_index=[len(X)-k, len(X)-1])
    norm = np.linalg.norm(vec, axis=1)
    Y = minmax(vec/np.maximum(norm[:, None], EPS))
    cfg = dict(copy.deepcopy(BASE), anchor_init="kmeans")
    res = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), cfg)
    zA = res.labels(BASE["hard_labels"])
    rec["A_ari"] = float(adjusted_rand_score(y[keep], zA[keep]))
    rec["A_clusters"] = int(len(np.unique(zA)))
    km = KMeans(k, n_init=10, random_state=0).fit(Y)
    gmm = GaussianMixture(k, covariance_type="full", n_init=5, random_state=0).fit(X)
    zG = gmm.predict(X)

    if (~keep).any():
        p0 = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(BASE))
        s_knn, _ = knn_distances(X, 7)
        scores = {
            "TYP": 1-res.typicality.max(axis=1),
            "LEV": 1/np.maximum(norm, EPS),
            "TYP0": 1-p0.typicality.max(axis=1),
            "TYP_U": typ_score(vec, zA, res.params),
            "TYP_D": typ_score(np.c_[Y, minmax(np.log(s_knn)[:, None])], zA, res.params),
            "KNN": s_knn,
            "LOF": -LocalOutlierFactor(n_neighbors=20).fit(X).negative_outlier_factor_,
            "GLOSH": np.nan_to_num(hdbscan.HDBSCAN(min_cluster_size=10).fit(X).outlier_scores_),
            "GMMLL": -gmm.score_samples(X)}
        for name, s in scores.items():
            rec[f"N_{name}_auc"], rec[f"N_{name}_ap"] = auc(s, ~keep)
        rec["TYP_max_noise"] = float(np.median(res.typicality.max(axis=1)[~keep]))
        rec["TYP_max_clean"] = float(np.median(res.typicality.max(axis=1)[keep]))

    eA = errors(y[keep], zA[keep])
    eK = errors(y[keep], km.labels_[keep])
    eG = errors(y[keep], zG[keep])
    rec["err_A"], rec["err_KM"], rec["err_G"] = float(eA.mean()), float(eK.mean()), float(eG.mean())
    unc = {"U_AK": (1-res.membership.max(axis=1), eA),
           "R_AK": (ratio(cdist(Y, res.centers, "sqeuclidean")), eA),
           "T_AK": (1-res.typicality.max(axis=1), eA),
           "R_KM": (ratio(cdist(Y, km.cluster_centers_, "sqeuclidean")), eK),
           "P_GMM": (1-gmm.predict_proba(X).max(axis=1), eG)}
    for name, (s, e) in unc.items():
        rec[f"E_{name}_auc"], _ = auc(s[keep], e)

    if MODE == "collapse":
        for name, extra in (("K_GUARD", {"final_collapse_guard": True}),
                            ("K_PEN", {"final_collapse_guard": True, "collapse_penalty": 1.0}),
                            ("K_REP", {"final_collapse_guard": True, "collapse_repair": True})):
            r = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), dict(cfg, **extra))
            z = r.labels(BASE["hard_labels"])
            rec[f"{name}_ari"] = float(adjusted_rand_score(y[keep], z[keep]))
            rec[f"{name}_clusters"] = int(len(np.unique(z)))
        rec["KM_ari"] = float(adjusted_rand_score(y[keep], km.labels_[keep]))
    return rec


def collapse_items():
    """k >= 8 sets of the seen pool (the collapse variants are only run here)."""
    keep = []
    for p, o in seen_items():
        _, y, k = load(p, o)
        if k >= 8:
            keep.append((p, o))
    return keep


def init(mode):
    global MODE
    MODE = mode


def main():
    out = Path(sys.argv[1])
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
    mode = sys.argv[3] if len(sys.argv) > 3 else "main"
    done = set()
    if out.exists():
        done = {json.loads(line)["dataset"] for line in out.read_text().splitlines()}
    items = [it for it in (collapse_items() if mode == "collapse" else seen_items()) if it[0] not in done]
    print(f"{len(items)} tasks", file=sys.stderr, flush=True)
    with Pool(workers, initializer=init, initargs=(mode,)) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(task, items, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
