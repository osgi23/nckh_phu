"""Round 8: candidate partitions and LABEL-FREE features of each candidate.
Labels are read only to score candidates (field "ari"), never for a feature.

Candidates, all with the given k:
  SP     SP-DP-GA-PFCM (this branch)     M4     SD-MGA-PFCM (branch main)
  KMX    k-means on X                    SP15   k-means, 15-NN embedding
  GMMF   full-covariance GMM             GMMT   tied-covariance GMM
  WARD, AVG  agglomerative               GEN1, GEN3, GEN7  Genie, gini 0.1/0.3/0.7
Usage: vong8_pool.py SUITE OUT.jsonl [WORKERS]     SUITE = seen | paper | ...
"""
import copy
import json
import os
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")

from compare_methods import BASE, M4, minmax  # noqa: E402

CANDS = ["SP", "M4", "KMX", "SP15", "GMMF", "GMMT", "WARD", "AVG", "GEN1", "GEN3", "GEN7"]


def candidates(X, k, seed):
    from genieclust import Genie
    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.mixture import GaussianMixture
    from common.registry import fit_method
    from purple_main_model.sp_dp_ga_pfcm import embed
    knn15 = min(15, len(X)-1)
    f = {"SP": lambda: fit_method("SP-DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(BASE)).labels("membership"),
         "M4": lambda: fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(M4)).labels("membership"),
         "KMX": lambda: KMeans(k, n_init=10, random_state=0).fit_predict(X),
         "SP15": lambda: KMeans(k, n_init=10, random_state=0).fit_predict(embed(X, k, knn15)),
         "GMMF": lambda: GaussianMixture(k, covariance_type="full", n_init=5, reg_covar=1e-4, random_state=0).fit_predict(X),
         "GMMT": lambda: GaussianMixture(k, covariance_type="tied", n_init=5, reg_covar=1e-4, random_state=0).fit_predict(X),
         "WARD": lambda: AgglomerativeClustering(k, linkage="ward").fit_predict(X),
         "AVG": lambda: AgglomerativeClustering(k, linkage="average").fit_predict(X)}
    for g in (1, 3, 7):
        f[f"GEN{g}"] = lambda g=g: Genie(n_clusters=k, gini_threshold=g/10).fit_predict(X)
    out = {}
    for name in CANDS:
        try:
            out[name] = np.unique(np.asarray(f[name]()), return_inverse=True)[1]
        except Exception as e:   # recorded, never hidden
            out[name] = None
            out.setdefault("_failed", {})[name] = f"{type(e).__name__}: {e}"[:200]
    return out


def hard_gauss(X, z, k, tied):
    """Per-point log-likelihood of the Gaussian mixture implied by z, minus BIC cost."""
    n, d = X.shape
    reg, ll = 1e-4*np.eye(d), np.empty(n)
    ks = np.unique(z)
    W = sum(np.cov(X[z == c].T, bias=True).reshape(d, d)*(z == c).sum() for c in ks)/n
    for c in ks:
        i = z == c
        S = (W if tied else np.cov(X[i].T, bias=True).reshape(d, d))+reg
        D = X[i]-X[i].mean(0)
        ll[i] = np.log(i.mean())-0.5*(np.linalg.slogdet(2*np.pi*S)[1]+np.einsum("ij,ij->i", D@np.linalg.inv(S), D))
    p = len(ks)-1+len(ks)*d+(1 if tied else len(ks))*d*(d+1)/2
    return float((ll.sum()-0.5*p*np.log(n))/n/d)


def features(X, k, cand):
    from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score,
                                 davies_bouldin_score, silhouette_samples)
    from common.dbcv import dbcv
    from common.kernel_pfcm import knn_distances, self_tuning_affinity
    from purple_main_model.sp_dp_ga_pfcm import embed
    from scipy.spatial.distance import cdist
    n, d = X.shape
    D = cdist(X, X)
    A = self_tuning_affinity(X, 7, "knn")
    deg, tot = A.sum(1), A.sum()
    Y = embed(X, k)
    nn = np.argsort(D+np.diag(np.full(n, np.inf)), axis=1)[:, :10]
    DY = cdist(Y, Y)
    names = [c for c in CANDS if cand.get(c) is not None]
    agree = {a: [adjusted_rand_score(cand[a], cand[b]) for b in names if b != a] for a in names}
    out = {}
    for c in names:
        z = cand[c]
        m, sz = int(z.max())+1, np.bincount(z)/n
        f = {"clusters": m/k, "min_frac": float(sz.min()*k), "max_frac": float(sz.max()),
             "entropy": float(-(sz*np.log(sz)).sum()/np.log(max(k, 2)))}
        ok = 1 < m < n
        s = silhouette_samples(D, z, metric="precomputed") if ok else np.zeros(n)
        f["sil"] = float(s.mean())
        f["sil_macro"] = float(np.mean([s[z == j].mean() for j in range(m)]))
        f["sil_neg"] = float((s < 0).mean())
        f["sil_emb"] = float(silhouette_samples(DY, z, metric="precomputed").mean()) if ok else 0.0
        f["ch"] = float(np.log(calinski_harabasz_score(X, z)+1e-9)) if ok else -20.0
        f["db"] = float(np.log(davies_bouldin_score(X, z)+1e-3)) if ok else 5.0
        try:
            v = float(dbcv(X, z)) if ok else -1.0
            f["dbcv"] = v if np.isfinite(v) else -1.0
        except Exception:
            f["dbcv"] = -1.0
        Z = np.eye(m)[z]
        vol, cut = Z.T@deg, np.einsum("ij,ij->j", Z, A@Z)
        f["ncut"] = float(np.mean(1-cut/np.maximum(vol, 1e-12)))
        f["ncut_max"] = float(np.max(1-cut/np.maximum(vol, 1e-12)))
        f["modularity"] = float((cut/tot-(vol/tot)**2).sum())
        f["knn_same"] = float((z[nn] == z[:, None]).mean())
        f["gauss_full"] = hard_gauss(X, z, k, False)
        f["gauss_tied"] = hard_gauss(X, z, k, True)
        f["agree_mean"], f["agree_max"] = float(np.mean(agree[c])), float(np.max(agree[c]))
        f["agree_med"] = float(np.median(agree[c]))
        out[c] = f
    from scipy.sparse.linalg import eigsh
    L = A/np.sqrt(np.outer(np.maximum(deg, 1e-12), np.maximum(deg, 1e-12)))
    ev = np.linalg.eigvalsh(L)[::-1] if n <= 1500 else np.sort(eigsh(L, k=min(k+3, n-1), which="LA", v0=np.ones(n))[0])[::-1]
    ds = {"logn": float(np.log(n)), "d": float(np.log(d)), "k": float(np.log(k)),
          "gap": float(ev[k-1]-ev[k]), "evk": float(1-ev[k-1]),
          "agree_all": float(np.mean([np.mean(v) for v in agree.values()]))}
    return out, ds


def load_any(suite, path, order):
    if suite == "paper":
        from common.data import load_dataset
        X, y, meta = load_dataset(path)
        return X, np.asarray(y), meta["paper_k"], np.ones(len(X), bool)
    if suite == "seen":
        from explore_vong7 import load
        X, y, k = load(path, order)
    else:
        from vong8_fresh import load
        X, y, k = load(path, order)
    return X, y, k, y > 0


def items(suite):
    if suite == "paper":
        from common.data import dataset_names, load_dataset
        return [(s, load_dataset(s)[2]["table1_order"], r) for r in range(30) for s in dataset_names("su_dung")]
    if suite == "seen":
        from explore_vong7 import seen_items
        return list(seen_items())
    from vong8_fresh import items as fi
    return fi()


def run(t):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    suite, path, order = t[:3]
    rep = t[3] if len(t) > 3 else 0
    X, y, k, keep = load_any(suite, path, order)
    seed = int(np.random.SeedSequence([BASE["seed"], order, rep] if suite == "paper" else [2026, 8000, order]).generate_state(1)[0])
    cand = candidates(X, k, seed)
    feats, ds = features(X, k, cand)
    rec = {"suite": suite, "dataset": path, "run": rep+1, "n": len(X), "dim": int(X.shape[1]), "k_": int(k), "seed": seed,
           "failed": cand.get("_failed", {}), "ds": ds, "feats": feats, "ari": {}, "ami": {}, "purity": {}}
    for c in feats:
        z = cand[c]
        rec["ari"][c] = float(adjusted_rand_score(y[keep], z[keep]))
        rec["ami"][c] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec["purity"][c] = quality(y[keep], z[keep])["accuracy_purity"]
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
    done = {(r["dataset"], r.get("run", 1)) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    todo = [(suite,)+tuple(t) for t in items(suite) if (t[0], (t[2] if len(t) > 2 else 0)+1) not in done]
    print(len(todo), "tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run, todo, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
