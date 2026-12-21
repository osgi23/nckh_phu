"""Kernel variants of PFCM for non-convex clusters.

Three ways to put a kernel into PFCM, following the two families compared by
Graves & Pedrycz (Fuzzy Sets Syst. 161:522-543, 2010) plus the spectral view
of Dhillon, Guan & Kulis (KDD 2004):

* kpfcm_input  -- prototypes stay in input space, Euclidean distance replaced
  by the Gaussian kernel-induced distance 2(1-K(x, v)) (KFCM-K style). That
  distance is a monotone function of ||x-v||, so membership-based hard labels
  are still the Voronoi cells of the prototypes: included as a sanity check.
* kpfcm_feature -- prototypes live in the kernel feature space as weighted
  sums of mapped points (KFCM-F style); only the n x n kernel matrix is used.
* spectral_embedding -- Ng-Jordan-Weiss embedding with the self-tuning
  affinity of Zelnik-Manor & Perona (NIPS 2004). Running PFCM on it is the
  fuzzy counterpart of weighted kernel k-means on a graph kernel.
"""
import numpy as np
from scipy.linalg import eigh
from scipy.spatial.distance import cdist

from .numerics import EPS, ClusterResult, gamma_values, memberships, typicalities


def knn_distances(X, knn=7):
    """Distance from every point to its knn-th nearest neighbour among the
    points at a *different location* (self and exact duplicates excluded).

    Fix (2026-12-21): counting duplicates as neighbours gave s_i = 0 for any
    point with >= knn copies; the self-tuning affinity then cut such a group
    off from the rest of the graph as a spurious island (h2mg_2_30, rounds 4-5).
    Without duplicates the value is unchanged.
    """
    d = cdist(X, X)
    positive = np.where(d > EPS, d, np.inf)
    distinct = np.isfinite(positive).sum(axis=1)
    kk = int(min(knn, max(distinct.max(), 1)))
    s = np.partition(positive, kk-1, axis=1)[:, kk-1]
    if not np.isfinite(s).all():
        # a point with fewer than kk distinct neighbours: its farthest one
        far = np.where(np.isfinite(positive), positive, -np.inf).max(axis=1)
        s = np.where(np.isfinite(s), s, np.maximum(far, EPS))
    return s, d


def self_tuning_affinity(X, knn=7, graph="full"):
    """A_ij = exp(-d_ij^2 / (s_i s_j)), s_i = distance to the knn-th neighbour.
    graph="knn" keeps only pairs where one point is among the other's knn
    nearest neighbours (symmetrised kNN graph)."""
    if graph not in ("full", "knn"):
        raise ValueError("graph must be 'full' or 'knn'.")
    s, d = knn_distances(X, knn)
    s = np.maximum(s, EPS)
    A = np.exp(-d**2/np.outer(s, s))
    np.fill_diagonal(A, 0.0)
    if graph == "knn":
        near = d <= s[:, None]
        np.fill_diagonal(near, False)
        A = np.where(near | near.T, A, 0.0)
    return A


def normalized_cut(A, z):
    """sum_c cut(c, rest)/vol(c) of partition z on affinity A."""
    deg = A.sum(axis=1)
    total = 0.0
    for c in np.unique(z):
        inside = z == c
        vol = deg[inside].sum()
        total += A[inside][:, ~inside].sum()/max(vol, EPS)
    return float(total)


def spectral_embedding(X, k, knn=7, graph="full", A=None):
    """Top-k eigenvectors of D^-1/2 A D^-1/2, rows scaled to unit length."""
    if A is None:
        A = self_tuning_affinity(X, knn, graph)
    deg = np.maximum(A.sum(axis=1), EPS)
    L = A/np.sqrt(np.outer(deg, deg))
    n = len(X)
    _, vec = eigh(L, subset_by_index=[n-k, n-1])
    return vec/np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), EPS)


def knn_bandwidth(X, knn=7):
    """Global Gaussian width: median distance to the knn-th neighbour."""
    s, _ = knn_distances(X, knn)
    return float(max(np.median(s), EPS))


def gaussian_kernel(X, sigma):
    return np.exp(-cdist(X, X, "sqeuclidean")/(sigma**2))


def _params(params):
    out = {q: float(params[q]) for q in ("a", "b", "w", "eta", "gamma_scale")}
    if out["a"] <= 0 or out["b"] <= 0 or out["w"] <= 1 or out["eta"] <= 1:
        raise ValueError("Invalid PFCM parameters.")
    return out


def _feature_d2(K, weights):
    """||phi(x_i) - v_j||^2 for v_j = sum_l alpha_lj phi(x_l)."""
    total = np.maximum(weights.sum(axis=0), EPS)
    alpha = weights/total
    KA = K @ alpha
    self_term = np.einsum("lj,lj->j", alpha, KA)
    return np.maximum(np.diag(K)[:, None]-2.0*KA+self_term[None, :], 0.0)


def kpfcm_feature(K, u0, t0, params, max_iter=100, tol=1e-6, gamma_refresh="each_step"):
    """PFCM with prototypes in kernel feature space.

    Starts from memberships u0 and typicalities t0 (n x c), e.g. those of a
    PFCM solution in input space. Stops when the largest change of U is <= tol.
    """
    p = _params(params)
    u, t = u0.copy(), t0.copy()
    gamma = None
    for iteration in range(1, max_iter+1):
        d2 = _feature_d2(K, p["a"]*u**p["w"]+p["b"]*t**p["eta"])
        new_u = memberships(d2, p["w"])
        if gamma is None or gamma_refresh == "each_step":
            gamma = gamma_values(new_u, d2, p["w"], p["gamma_scale"])
        t = typicalities(d2, gamma, p["b"], p["eta"])
        shift = float(np.max(np.abs(new_u-u)))
        u = new_u
        if shift <= tol:
            break
    objective = float(((p["a"]*u**p["w"]+p["b"]*t**p["eta"])*d2).sum()
                      + (gamma*((1-t)**p["eta"]).sum(axis=0)).sum())
    return ClusterResult(np.empty((u.shape[1], 0)), u, t, objective, iteration, p,
                         diagnostics={"converged": shift <= tol, "last_shift": shift})


def kpfcm_input(X, centers, params, sigma, max_iter=100, tol=1e-6, gamma_refresh="each_step"):
    """PFCM with input-space prototypes and the Gaussian kernel distance
    2(1-K(x, v)). Prototype update: v_j = sum w_ij K_ij x_i / sum w_ij K_ij."""
    p = _params(params)
    v = centers.copy()
    gamma = None
    for iteration in range(1, max_iter+1):
        Kxv = np.exp(-cdist(X, v, "sqeuclidean")/(sigma**2))
        d2 = 2.0*(1.0-Kxv)
        u = memberships(d2, p["w"])
        if gamma is None or gamma_refresh == "each_step":
            gamma = gamma_values(u, d2, p["w"], p["gamma_scale"])
        t = typicalities(d2, gamma, p["b"], p["eta"])
        wk = (p["a"]*u**p["w"]+p["b"]*t**p["eta"])*Kxv
        total = wk.sum(axis=0)
        new = wk.T @ X/np.maximum(total[:, None], EPS)
        new[total <= EPS] = v[total <= EPS]
        shift = float(np.max(np.abs(new-v)))
        v = new
        if shift <= tol:
            break
    Kxv = np.exp(-cdist(X, v, "sqeuclidean")/(sigma**2))
    d2 = 2.0*(1.0-Kxv)
    u = memberships(d2, p["w"])
    t = typicalities(d2, gamma_values(u, d2, p["w"], p["gamma_scale"]), p["b"], p["eta"])
    return ClusterResult(v, u, t, 0.0, iteration, p,
                         diagnostics={"converged": shift <= tol, "sigma": sigma})
