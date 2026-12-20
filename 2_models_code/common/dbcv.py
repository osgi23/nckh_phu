"""Density-Based Clustering Validation (Moulavi et al., SDM 2014).

Label-free validity index for clusters of arbitrary shape, in [-1, 1],
higher is better. Notation follows the paper:
  all-points core distance  a_core(x) = (sum_{y in C, y != x} (1/d(x,y))^D / (|C|-1))^(-1/D)
  mutual reachability       mreach(x,y) = max(a_core(x), a_core(y), d(x,y))
  DSC(C)    = largest MST edge (mreach) between two internal MST nodes of C
  DSPC(C,C')= smallest mreach between internal nodes of C and of C'
  V(C)      = (min_C' DSPC - DSC) / max(min_C' DSPC, DSC)
  DBCV      = sum_C |C|/N V(C)
Clusters with fewer than 3 points get V = -1 (no internal structure), and a
partition with a single cluster has DBCV = -1. The core distance is computed
in log space so that high dimensions D do not overflow.
"""
import numpy as np
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import cdist
from scipy.special import logsumexp

EPS = 1e-12


def _core_distances(Xc):
    m, dim = Xc.shape
    d = np.maximum(cdist(Xc, Xc), EPS)
    logs = -dim*np.log(d)
    np.fill_diagonal(logs, -np.inf)
    # log mean of (1/d)^D over the m-1 other points, then power -1/D
    log_mean = logsumexp(logs, axis=1)-np.log(m-1)
    return np.exp(-log_mean/dim)


def _mreach(Xa, Xb, ca, cb):
    return np.maximum(np.maximum(cdist(Xa, Xb), ca[:, None]), cb[None, :])


def dbcv(X, labels):
    X = np.asarray(X, float)
    labels = np.asarray(labels)
    clusters = [np.flatnonzero(labels == c) for c in np.unique(labels)]
    if len(clusters) < 2:
        return -1.0
    n = len(X)
    info = []
    for idx in clusters:
        if len(idx) < 3:
            info.append(None)
            continue
        Xc = X[idx]
        core = _core_distances(Xc)
        mst = minimum_spanning_tree(_mreach(Xc, Xc, core, core)+EPS).tocoo()
        degree = np.bincount(np.r_[mst.row, mst.col], minlength=len(idx))
        internal = degree > 1
        both = internal[mst.row] & internal[mst.col]
        weights = mst.data-EPS
        dsc = float(weights[both].max()) if both.any() else float(weights.max())
        if not internal.any():
            internal[:] = True
        info.append((idx[internal], core[internal], dsc))
    score = 0.0
    for i, idx in enumerate(clusters):
        if info[i] is None:
            score += len(idx)/n*(-1.0)
            continue
        pts_i, core_i, dsc = info[i]
        dspc = np.inf
        for j, other in enumerate(info):
            if j == i or other is None:
                continue
            pts_j, core_j, _ = other
            dspc = min(dspc, float(_mreach(X[pts_i], X[pts_j], core_i, core_j).min()))
        if not np.isfinite(dspc):
            v = -1.0
        else:
            denom = max(dspc, dsc)
            v = (dspc-dsc)/denom if denom > 0 else 0.0
        score += len(idx)/n*v
    return float(score)
