"""PURPLE | Proposed method (rounds 4-7): DP-GA-PFCM on a spectral embedding.

1. Self-tuning symmetrised kNN graph on X (Zelnik-Manor & Perona; s_i = distance
   to the knn-th neighbour among points at a different location).
2. NJW embedding: top-k eigenvectors of D^-1/2 A D^-1/2, rows scaled to unit
   length, then min-max per column.
3. The GA-PFCM search of DP-GA-PFCM on that embedding, anchors from k-means
   (n_init=10, random_state=0) instead of density peaks.
4. Label-free safety net: if the final partition has fewer than k clusters,
   PFCM evaluated at the k-means anchors is returned instead.
Memberships and typicalities come from the embedding. Centres are reported in
the space of X (weighted means); those of the embedding are in
diagnostics["search_space_centers"]. Config keys: "knn" (default 7); anchor_init and
collapse_fallback are forced by this method.
"""
import numpy as np

from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
from common.numerics import report_data_centers
from purple_main_model.dp_ga_pfcm import fit as fit_dp_ga_pfcm


def embed(X, k, knn=7):
    A = self_tuning_affinity(X, knn, "knn")
    Y = spectral_embedding(X, k, A=A)
    lo, hi = Y.min(axis=0), Y.max(axis=0)
    return (Y-lo)/np.where(hi > lo, hi-lo, 1.0)


def fit(X, k, rng, cfg):
    X = np.asarray(X, float)
    Y = embed(X, k, int(cfg.get("knn", 7)))
    result = fit_dp_ga_pfcm(Y, k, rng, dict(cfg, anchor_init="kmeans", collapse_fallback=True))
    result.diagnostics["spectral_knn"] = int(cfg.get("knn", 7))
    return report_data_centers(result, X)
