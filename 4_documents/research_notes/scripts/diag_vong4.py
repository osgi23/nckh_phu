"""Vòng 4, chẩn đoán khám phá (sau xác nhận): vì sao phương pháp phổ hỏng trên
h2mg_2_30 và synth/waves. Chạy trong scripts/."""
import numpy as np
from scipy.sparse.csgraph import connected_components
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ari

import vong4_compare as v
from common.kernel_pfcm import normalized_cut, self_tuning_affinity, spectral_embedding

for path in ("h2mg/h2mg_2_30", "synth/waves"):
    order = dict(v.items("fresh4"))[path]
    X, y, k = v.load(path, order, "/home/user/gagolews/clustering-data-v1")
    A = self_tuning_affinity(X, v.KNN, "knn")
    ncomp, comp = connected_components(A > 0)
    Y = v.minmax(spectral_embedding(X, k, A=A))
    z = KMeans(k, n_init=10, random_state=0).fit_predict(Y)
    truth_nc = normalized_cut(A, y-1 if y.min() > 0 else y)
    print(path, "n", len(X), "components", ncomp, "sizes", np.bincount(comp)[:6],
          "| KM sizes", np.bincount(z), "ARI", round(ari(y, z), 3),
          "| Ncut KM", round(normalized_cut(A, z), 4), "Ncut truth", round(truth_nc, 4))
    cross = sum(A[i, j] > 0 for i, j in zip(*np.nonzero(A)) if y[i] != y[j])
    print("   kNN edges across true classes:", int(cross))
