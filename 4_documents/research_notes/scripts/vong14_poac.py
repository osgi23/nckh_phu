"""Round 14: PoAC and TPOT-Clustering, run from unmodified clones of their public code
(github.com/Mcamilo/poac fdb85a0, github.com/Mcamilo/tpot-clustering 6f27206; neither
is copied into this repository). Everything is set through their public parameters.
A variant is FITNESS-K-CV, e.g. full-K-all:
  FITNESS  asis   shipped model sv6_light, called exactly as poac.Optimizer calls it
           light  the same model with its inputs in the order it was trained on
           full   37 meta-features, rebuilt with PoAC's own pipeline (label column left in
                  the table while extracting meta-features, as in PoAC's code)
           noy    as full, meta-features extracted without the label column
           sil    silhouette (TPOT-Clustering's default)
  K        K = n_clusters fixed to the true K, as for our method; KX = the same without
           DBSCAN, which cannot take K; free = their 2..22
  CV       cv5 = their default (each pipeline is re-clustered on every fifth of the rows);
           all = each pipeline is scored once on all rows
Needs their environment (scikit-learn 1.4.2). A failed run scores as one cluster.
Usage: CLONES MODELS NPZ_DIR OUT WORKERS SEEDS GENERATIONS VARIANT,VARIANT.. [A:B]"""
import contextlib
import io
import json
import pickle
import sys
import time
import types
import warnings
import zlib
from multiprocessing import Pool
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402

CL, MD = Path(sys.argv[1]), Path(sys.argv[2])
sys.path[:0] = [str(CL/"tpot-clustering"), str(CL/"poac")]
import tpotclustering  # noqa: E402

sys.modules["tpot"] = tpotclustering                      # its former name, used by poac
sys.modules.setdefault("repliclust", types.SimpleNamespace(set_seed=None, Archetype=None, DataGenerator=None))
from poac.config.meta_features import features, meta_features  # noqa: E402
from poac.surrogate import SurrogateScorer  # noqa: E402
from pymfe.mfe import MFE  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402
from sklearn.preprocessing import MinMaxScaler  # noqa: E402
from tpotclustering.config.clustering import clustering_config_dict  # noqa: E402

LIGHT = ["attr_ent.sd", "sparsity.sd", "cov.mean", "var.mean", "eigenvalues.mean", "sparsity.mean", "wg_dist.sd", "iq_range.mean"]
M = {}


class Safe(pickle.Unpickler):
    """The shipped model is a downloaded pickle: only its three known classes may load."""
    def find_class(self, m, n):
        if (m, n) not in {("builtins", "bytearray"), ("xgboost.core", "Booster"), ("xgboost.sklearn", "XGBRegressor")}:
            raise pickle.UnpicklingError(f"{m}.{n}")
        return super().find_class(m, n)


def model(f):
    if f not in M:
        if f in ("asis", "light"):
            M[f] = Safe(io.BytesIO(zlib.decompress((CL/"poac/poac/models/sv6_light.joblib").read_bytes()))).load(); M[f].set_params(n_jobs=1)
        else:
            M[f] = pickle.load(open(MD/f"{f}.pkl", "rb")); M[f].n_jobs = 1      # own file
    return M[f]


def scorer(f, X):
    if f == "sil":
        return "silhouette_score"
    e = MFE(groups="all", features=features); e.fit(MinMaxScaler().fit_transform(X)); a = dict(zip(*e.extract()))
    keys = {"asis": [q for q in a if q in LIGHT], "light": LIGHT}.get(f) or [q for q in a if q in meta_features]
    return SurrogateScorer(model(f), [a[q] for q in keys])


def job(a):
    path, seeds, gens, variants = a; z = np.load(path); X, y, k = z["X"], z["y"], int(z["k"]); keep = y > 0
    out = {"dataset": path.stem.replace("_", "/", 1), "n": len(X), "dim": X.shape[1], "k_": k, "ari": {}, "score": {}, "clusters": {}, "sec": {}, "fail": {}, "pipeline": {}}
    for v in variants:
        f, kk, cv = v.split("-"); R = []; t = time.time()
        C = {n: {**p, "n_clusters": [k]} if kk != "free" and "n_clusters" in p else p for n, p in clustering_config_dict.items() if kk != "KX" or "DBSCAN" not in n}
        for s in range(seeds):
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    T = tpotclustering.TPOTClustering(generations=gens, population_size=50, verbosity=0, random_state=42+s, scoring=scorer(f, X), config_dict=C,
                                                      cv=5 if cv == "cv5" else [(np.arange(len(X)),)*2])
                    T.fit(X); L = np.asarray(T.fitted_pipeline_[-1].labels_)
                R.append((adjusted_rand_score(y[keep], L[keep]), T._optimized_pipeline_score, len(set(L)), 0, str(T.fitted_pipeline_[-1])))
            except Exception as e:
                R.append((0., np.nan, 1, 1, f"{type(e).__name__}: {e}"[:200]))
        for q, c in zip(("ari", "score", "clusters", "fail"), zip(*[r[:4] for r in R])):
            out[q][v] = float(np.mean(c))
        out["pipeline"][v] = [r[4] for r in R]; out["sec"][v] = round((time.time()-t)/seeds, 1)
    return out


if __name__ == "__main__":
    F = sorted(Path(sys.argv[3]).glob("*.npz")); out = Path(sys.argv[4]); V = sys.argv[8].split(",")
    a, b = map(int, sys.argv[9].split(":")) if len(sys.argv) > 9 else (0, len(F))
    done = {json.loads(q)["dataset"] for q in out.read_text().splitlines()} if out.exists() else set()
    T = [(p, int(sys.argv[6]), int(sys.argv[7]), V) for p in F[a:b] if p.stem.replace("_", "/", 1) not in done]
    with Pool(int(sys.argv[5])) as P, out.open("a") as h:
        for r in P.imap_unordered(job, T, chunksize=1):
            h.write(json.dumps(r)+"\n"); h.flush()
