"""KHÁM PHÁ (không phải kiểm định): đo dư địa của một "danh mục lời giải + chọn
bằng DBCV" trên dữ liệu ĐÃ DÙNG (tập xác nhận vòng 5, seed 1), để quyết định có
nên làm vòng 6 hay không. Kết quả ở đây không được dùng làm bằng chứng.

Ứng viên mới (rẻ, tất định), thêm vào P0 và A_KMGA đã có trong vong5_fresh_v2:
  GMM      GaussianMixture hiệp phương sai đầy đủ, n_init=5
  GEN_g    Genie (Gagolewski et al. 2016), gini_threshold g in {0.1, 0.3, 0.5}
  GENM_g   Genie trên khoảng cách mutual reachability M=5 (kiểu HDBSCAN*)
  KMK5/15  k-means trên embedding NJW của đồ thị 5-NN / 15-NN
  DENS     k-means trên [X, log mật độ kNN chuẩn hóa]
Usage: explore_vong6_pool.py OUT.jsonl [WORKERS]
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import vong5_compare as v5  # noqa: E402
from compare_methods import minmax  # noqa: E402


def candidates(X, k):
    import genieclust
    from sklearn.cluster import KMeans
    from sklearn.mixture import GaussianMixture
    from common.kernel_pfcm import knn_distances, self_tuning_affinity, spectral_embedding
    out = {}
    out["GMM"] = GaussianMixture(k, covariance_type="full", n_init=5, random_state=0).fit_predict(X)
    for g in (0.1, 0.3, 0.5):
        out[f"GEN_{g}"] = genieclust.Genie(n_clusters=k, gini_threshold=g).fit_predict(X)
        out[f"GENM_{g}"] = genieclust.Genie(n_clusters=k, gini_threshold=g, M=5).fit_predict(X)
    for knn in (5, 15):
        A = self_tuning_affinity(X, knn, "knn")
        Y = minmax(spectral_embedding(X, k, A=A))
        out[f"KMK{knn}"] = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
    s, _ = knn_distances(X, 7)
    dens = -np.log(s)
    dens = (dens-dens.mean())/max(dens.std(), 1e-12)
    Z = np.c_[X/np.maximum(X.std(axis=0), 1e-12), dens]
    out["DENS"] = KMeans(k, n_init=10, random_state=0).fit_predict(Z)
    return out


def task(item):
    src, path, order = item
    from sklearn.metrics import adjusted_rand_score
    from common.dbcv import dbcv
    X, y, k = v5.load(path, order)
    keep = y > 0
    rec = {"dataset": path}
    for name, z in candidates(X, k).items():
        z = np.asarray(z)
        rec[f"{name}_ari"] = float(adjusted_rand_score(y[keep], z[keep]))
        rec[f"{name}_dbcv"] = dbcv(X, z)
    return rec


if __name__ == "__main__":
    out = Path(sys.argv[1])
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    with Pool(workers) as pool, out.open("w") as fh:
        for rec in pool.imap_unordered(task, v5.items("fresh5"), chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


def consensus_task(item):
    """KHÁM PHÁ: gộp đồng thuận (evidence accumulation, Fred & Jain 2005) trên
    danh mục ứng viên rẻ; không cần P0/A_KMGA (KMK7 thay A_KMGA, cùng ARI)."""
    src, path, order = item
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
    X, y, k = v5.load(path, order)
    keep = y > 0
    pool = candidates(X, k)
    A = self_tuning_affinity(X, 7, "knn")
    pool["KMK7"] = KMeans(k, n_init=10, random_state=0).fit_predict(minmax(spectral_embedding(X, k, A=A)))
    pool["KMX"] = KMeans(k, n_init=10, random_state=0).fit_predict(X)
    rec = {"dataset": path}
    sets = {"all": [m for m in pool if m != "DENS"],
            "graph": ["KMK5", "KMK7", "KMK15", "GEN_0.1", "GEN_0.3", "GEN_0.5",
                      "GENM_0.1", "GENM_0.3", "GENM_0.5"],
            "mixed3": ["KMK7", "GEN_0.3", "GMM"]}
    for name, members in sets.items():
        C = np.mean([np.equal.outer(pool[m], pool[m]) for m in members], axis=0)
        D = 1.0-C
        np.fill_diagonal(D, 0.0)
        z_avg = fcluster(linkage(squareform(D, checks=False), "average"), k, "maxclust")
        Y = minmax(spectral_embedding(X, k, A=C-np.diag(np.diag(C))))
        z_sp = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
        rec[f"CA_{name}_avg_ari"] = float(adjusted_rand_score(y[keep], z_avg[keep]))
        rec[f"CA_{name}_spec_ari"] = float(adjusted_rand_score(y[keep], z_sp[keep]))
    for m in ("KMK7", "KMX"):
        rec[f"{m}_ari"] = float(adjusted_rand_score(y[keep], pool[m][keep]))
    return rec
