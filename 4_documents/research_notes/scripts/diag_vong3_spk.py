"""Vòng 3, chẩn đoán khám phá (sau xác nhận): vì sao SPK sụp trên s1/d31. Chạy trong scripts/."""
import sys, copy, numpy as np
sys.path.insert(0, "."); import kernel_compare as kc
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ari
from common.density_peak import density_peak_centers
from common.numerics import solve_pfcm
from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
from scipy.sparse.csgraph import connected_components
for path, order in [("sipu/s1", 903), ("sipu/d31", 902)]:
    X, y, k = kc.load(path, order, "/home/user/gagolews/clustering-data-v1")
    A = self_tuning_affinity(X, kc.KNN, "knn")
    print(path, "components", connected_components(A > 0)[0])
    Y = kc.minmax(spectral_embedding(X, k, A=A)); keep = y > 0
    km = KMeans(k, n_init=10, random_state=0).fit(Y)
    anc, _ = density_peak_centers(Y, k, kc.BASE)
    d = ((anc[:, None]-anc[None])**2).sum(-1); np.fill_diagonal(d, np.inf)
    print(" KM", round(ari(y[keep], km.labels_[keep]), 3),
          " DPC-anchor labels(nearest)", round(ari(y[keep], np.argmin(((Y[:,None]-anc[None])**2).sum(-1),1)[keep]), 3),
          " distinct anchor classes", len(np.unique(km.predict(anc))), " min anchor gap", round(float(np.sqrt(d.min())),3))
    for name, c0 in (("PFCM<-DPC", anc), ("PFCM<-KM", km.cluster_centers_)):
        r = solve_pfcm(Y, c0.copy(), dict(kc.BASE, a=1.0, b=1.0, w=2.0, eta=2.0))
        z = r.labels(kc.BASE["hard_labels"]); print(" ", name, round(ari(y[keep], z[keep]), 3), "clusters", len(np.unique(z)))
