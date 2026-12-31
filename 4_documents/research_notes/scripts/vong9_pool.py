"""Round 9: round-8 pool + candidates and features meant for real tables.
Added candidates: KMZ (k-means, z-scores), GMMD / GMMDZ (diagonal GMM on
min-max / z), GMMFZ (full GMM on z), GMMP (full GMM on the PCs holding 90% of
the variance), SP30Z (30-NN embedding of z), CONS (average linkage on the
co-association of the 8 k-means / GMM partitions).
Added features: silhouette and Gaussian likelihood on z-scores; per set: share
of distinct values, kurtosis, effective dimension.
Usage: vong9_pool.py SUITE OUT.jsonl [WORKERS]   SUITE = dev | fresh9 | paper
"""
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
import vong8_pool as v8  # noqa: E402
import vong9_dev_real as dr  # noqa: E402

NEW = ["KMZ", "GMMD", "GMMDZ", "GMMFZ", "GMMP", "SP30Z", "CONS"]
CANDS = v8.CANDS+NEW


def candidates(X, k, seed):
    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.decomposition import PCA
    from sklearn.mixture import GaussianMixture
    from sklearn.preprocessing import StandardScaler
    from purple_main_model.sp_dp_ga_pfcm import embed
    c = v8.candidates(X, k, seed)
    Z = StandardScaler().fit_transform(X)
    gm = lambda S, t, r: GaussianMixture(k, covariance_type=t, n_init=5, reg_covar=r, random_state=0).fit_predict(S)

    def pcs():
        w = PCA(min(X.shape[1], len(X)-1)).fit(X)
        m = int(np.searchsorted(np.cumsum(w.explained_variance_ratio_), .9))+1
        return w.transform(X)[:, :m]
    f = {"KMZ": lambda: KMeans(k, n_init=10, random_state=0).fit_predict(Z), "GMMD": lambda: gm(X, "diag", 1e-4),
         "GMMDZ": lambda: gm(Z, "diag", 1e-3), "GMMFZ": lambda: gm(Z, "full", 1e-3), "GMMP": lambda: gm(pcs(), "full", 1e-4),
         "SP30Z": lambda: KMeans(k, n_init=10, random_state=0).fit_predict(embed(Z, k, min(30, len(Z)-1)))}

    def cons():
        base = [c[b] for b in ("KMX", "KMZ", "GMMF", "GMMT", "GMMD", "GMMDZ", "GMMFZ", "GMMP") if c.get(b) is not None]
        C = np.mean([z[:, None] == z[None, :] for z in base], axis=0)
        return AgglomerativeClustering(k, metric="precomputed", linkage="average").fit_predict(1-C)
    f["CONS"] = cons
    for name in NEW:
        try:
            c[name] = np.unique(np.asarray(f[name]()), return_inverse=True)[1]
        except Exception as e:
            c[name] = None
            c.setdefault("_failed", {})[name] = f"{type(e).__name__}: {e}"[:200]
    return c


def features(X, k, cand):
    from scipy.stats import kurtosis
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler
    old, v8.CANDS = v8.CANDS, CANDS
    try:
        feats, ds = v8.features(X, k, cand)
    finally:
        v8.CANDS = old
    Z = StandardScaler().fit_transform(X)
    for c, f in feats.items():
        z = cand[c]
        f["sil_z"] = float(silhouette_score(Z, z)) if 1 < z.max()+1 < len(z) else 0.0
        f["gauss_z"] = v8.hard_gauss(Z, z, k, False)
    ev = np.linalg.eigvalsh(np.cov(Z.T).reshape(X.shape[1], -1))
    ds.update(uniq=float(np.median([len(np.unique(x)) for x in X.T])/len(X)),
              kurt=float(np.log(np.median(kurtosis(X))+3)), effd=float(ev.sum()**2/(ev**2).sum()/X.shape[1]))
    return feats, ds


def items(suite):
    if suite == "dev":
        return [t for t in dr.items() if t[0] != "seen"]+[("seen", p, o) for p, o in v8.items("seen")]
    if suite == "paper":
        return [("paper",)+t for t in v8.items("paper")]
    if suite == "fresh8":
        return [("fresh8",)+t for t in v8.items("fresh8")]
    from vong9_fresh import items as fi
    return fi()


def load(t):
    if t[0] in ("seen", "paper", "fresh8"):
        return v8.load_any(*t[:3])
    if t[0] == "fresh9":
        from vong9_fresh import load as fl
        X, y, k = fl(t[1], t[2])
    else:
        X, y, k = dr.load(*t[:3])
    return X, y, k, y > 0


def run(t):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    X, y, k, keep = load(t)
    rep = t[3] if len(t) > 3 else 0
    seed = int(np.random.SeedSequence([v8.BASE["seed"], t[2], rep] if t[0] == "paper" else [2026, 8000, t[2]]).generate_state(1)[0])
    cand = candidates(X, k, seed)
    feats, ds = features(X, k, cand)
    rec = {"suite": t[0], "dataset": t[1], "run": rep+1, "n": len(X), "dim": int(X.shape[1]), "k_": int(k), "seed": seed,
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
    done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    todo = [t for t in items(suite) if (t[1], (t[3] if len(t) > 3 else 0)+1) not in done]
    print(len(todo), "tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run, todo, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
