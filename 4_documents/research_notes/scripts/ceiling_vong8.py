"""How high can the 10 paper sets go? Upper references that USE THE LABELS:
  sup    best mean accuracy / ARI of 5 supervised classifiers (10x5-fold CV
         predictions; best classifier picked with labels, so optimistic)
  oracle best partition, chosen with labels, among a wide grid of clusterings
         (k-means, GMM, Ward/average/complete/single, Genie, spectral k-NN
         graphs with several sizes; three scalings), all with the true k
Neither is a method. They say which targets are realistic.
Usage: ceiling_vong8.py OUT.json
"""
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/"2_models_code"))
warnings.filterwarnings("ignore")


def grid(X, k):
    from genieclust import Genie
    from sklearn.cluster import AgglomerativeClustering, KMeans, SpectralClustering
    from sklearn.mixture import GaussianMixture
    from sklearn.preprocessing import RobustScaler, StandardScaler
    for sn, S in (("as is", X), ("z", StandardScaler().fit_transform(X)), ("robust", RobustScaler().fit_transform(X))):
        yield f"kmeans/{sn}", lambda: KMeans(k, n_init=20, random_state=0).fit_predict(S)
        for c in ("full", "tied", "diag", "spherical"):
            yield f"gmm-{c}/{sn}", lambda: GaussianMixture(k, covariance_type=c, n_init=10, reg_covar=1e-4, random_state=0).fit_predict(S)
        for l in ("ward", "average", "complete", "single"):
            yield f"{l}/{sn}", lambda: AgglomerativeClustering(k, linkage=l).fit_predict(S)
        for g in (0.1, 0.3, 0.5, 0.7):
            yield f"genie{g}/{sn}", lambda: Genie(n_clusters=k, gini_threshold=g).fit_predict(S)
        for nn in (5, 7, 10, 15, 20, 30):
            yield f"spectral{nn}/{sn}", lambda: SpectralClustering(k, affinity="nearest_neighbors", n_neighbors=nn, n_init=20, random_state=0).fit_predict(S)


def one(slug):
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
    from sklearn.metrics import adjusted_rand_score
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    from common.data import load_dataset
    from common.metrics import quality
    X, y, meta = load_dataset(slug)
    k = meta["paper_k"]
    rec = {"dataset": slug, "n": len(X), "k": k, "classes": int(len(np.unique(y)))}
    clf = {"knn": KNeighborsClassifier(5), "svm": SVC(C=10), "lda": LinearDiscriminantAnalysis(),
           "rf": RandomForestClassifier(200, random_state=0), "et": ExtraTreesClassifier(200, random_state=0)}
    sup = {}
    for name, c in clf.items():
        a, r = [], []
        for s in range(10 if name in ("knn", "svm", "lda") else 3):
            z = cross_val_predict(make_pipeline(StandardScaler(), c), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=s))
            a.append(np.mean(z == y)); r.append(adjusted_rand_score(y, z))
        sup[name] = (float(np.mean(a)), float(np.mean(r)))
    rec["sup"] = sup
    res = {}
    for name, f in grid(X, k):
        try:
            q = quality(y, f())
            res[name] = (q["accuracy_purity"], q["ari"])
        except Exception as e:
            res[name] = None
            rec.setdefault("failed", []).append(f"{name}: {type(e).__name__}")
    rec["grid"] = res
    return rec


if __name__ == "__main__":
    from common.data import dataset_names
    with Pool(4) as p:
        R = p.map(one, list(dataset_names("su_dung")), chunksize=1)
    Path(sys.argv[1]).write_text(json.dumps(R, indent=1))
    sp = {}
    for l in (HERE.parent/"data/ablation/main_vs_phuongtt_paper.jsonl").read_text().splitlines():
        r = json.loads(l); sp.setdefault(r["dataset"], []).append((r["SP_purity"], r["SP_ari"]))
    T = []
    print("| Bộ | SP purity | trần có giám sát | trần oracle | SP ARI | ARI giám sát | ARI oracle (cấu hình) |\n|---|---:|---:|---:|---:|---:|---|")
    for r in R:
        s = np.mean(sp[r["dataset"]], 0); g = {k: v for k, v in r["grid"].items() if v}
        b = max(g, key=lambda k: g[k][1])
        row = [s[0], max(v[0] for v in r["sup"].values()), max(v[0] for v in g.values()), s[1], max(v[1] for v in r["sup"].values()), g[b][1]]
        T.append(row)
        print(f"| {r['dataset']} | "+" | ".join(f"{v:.3f}" for v in row)+f" ({b}) |", r.get("failed", ""))
    print("| trung bình | "+" | ".join(f"{v:.3f}" for v in np.mean(T, 0))+" |")
