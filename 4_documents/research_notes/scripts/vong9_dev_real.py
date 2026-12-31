"""Round 9, dev only: which candidate partitions help on the 19 real sets that
earlier rounds already used? Labels only score. Usage: vong9_dev_real.py OUT.jsonl"""
import gzip
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vong8_pool as v8  # noqa: E402
from compare_methods import minmax  # noqa: E402

GAG = Path("/home/user/gagolews/clustering-data-v1")
UCI = ["ionosphere", "sonar", "statlog", "wdbc", "yeast"]
EXT = ["pima", "rice", "wifi", "room_occupancy"]


def items():
    seen = [("seen", p, o) for p, o in v8.items("seen") if p.startswith("real/")]
    return seen+[("uci", f"uci/{u}", 9000+i) for i, u in enumerate(UCI)]+[("ext", f"ext/{e}", 9010+i) for i, e in enumerate(EXT)]


def load(suite, path, order):
    if suite == "seen":
        X, y, k, _ = v8.load_any(suite, path, order)
        return X, y, k
    name = path.split("/")[1]
    if suite == "uci":
        X = np.loadtxt(gzip.open(GAG/"uci"/f"{name}.data.gz", "rt"))
        y = np.loadtxt(gzip.open(GAG/"uci"/f"{name}.labels0.gz", "rt")).astype(int)
    else:
        from common.data import load_dataset
        X, y, _ = load_dataset(name)
        y = np.unique(y, return_inverse=True)[1]+1
    if len(X) > 2000:
        i = np.sort(np.random.default_rng(np.random.SeedSequence([2026, order, 12345])).choice(len(X), 2000, replace=False))
        X, y = X[i], y[i]
    X = X[:, np.ptp(X, axis=0) > 0]
    return minmax(X), y, int(len(np.unique(y[y > 0])))


def spaces(X):
    from sklearn.preprocessing import QuantileTransformer, StandardScaler
    Z = StandardScaler().fit_transform(X)
    Q = QuantileTransformer(n_quantiles=min(len(X), 200), output_distribution="normal", random_state=0).fit_transform(X)
    return {"m": X, "z": Z, "q": np.clip(Q, -3, 3)}


def extra(X, k):
    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.decomposition import PCA
    from sklearn.mixture import GaussianMixture
    from purple_main_model.sp_dp_ga_pfcm import embed
    out = {}
    for s, S in spaces(X).items():
        km = lambda A: KMeans(k, n_init=10, random_state=0).fit_predict(A)
        out[f"KM.{s}"] = km(S)
        for nn in (7, 15, 30):
            out[f"SP{nn}.{s}"] = km(embed(S, k, min(nn, len(S)-1)))
        out[f"WARD.{s}"] = AgglomerativeClustering(k).fit_predict(S)
        for c in ("full", "tied", "diag"):
            out[f"GMM{c[0].upper()}.{s}"] = GaussianMixture(k, covariance_type=c, n_init=5, reg_covar=1e-3 if s != "m" else 1e-4, random_state=0).fit_predict(S)
        w = PCA(min(S.shape[1], len(S)-1)).fit(S); m = int(np.searchsorted(np.cumsum(w.explained_variance_ratio_), .9))+1
        P = w.transform(S)[:, :m]
        out[f"KMP.{s}"] = km(P); out[f"KMW.{s}"] = km(P/P.std(0)); out[f"GMMFP.{s}"] = GaussianMixture(k, n_init=5, reg_covar=1e-3 if s != "m" else 1e-4, random_state=0).fit_predict(P)
    return out


def run(t):
    from sklearn.metrics import adjusted_rand_score
    X, y, k = load(*t); keep = y > 0
    return {"dataset": t[1], "n": len(X), "dim": X.shape[1], "k_": k,
            "ari": {c: float(adjusted_rand_score(y[keep], z[keep])) for c, z in extra(X, k).items()}}


if __name__ == "__main__":
    with Pool(4) as p:
        R = p.map(run, items(), chunksize=1)
    Path(sys.argv[1]).write_text("\n".join(map(json.dumps, R))+"\n")
    print([(r["dataset"], r["n"], r["dim"], r["k_"], round(max(r["ari"].values()), 2)) for r in R])
    cs = list(R[0]["ari"]); M = np.array([[r["ari"][c] for c in cs] for r in R])
    for i in np.argsort(-M.mean(0)):
        print(f"{cs[i]:9s} {M[:, i].mean():.4f}  best on {(M[:, i] >= M.max(1)-1e-9).sum()}")
    print("oracle all", M.max(1).mean().round(4), "oracle space m", M[:, [c.endswith('.m') for c in cs]].max(1).mean().round(4))
