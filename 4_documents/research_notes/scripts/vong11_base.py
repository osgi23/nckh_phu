"""Fixed baselines of round 11 (all get K, none sees labels)."""
import copy

import numpy as np


def sparse_kmeans(X, k, seed=0, grid=(1.2, 1.6, 2.2, 3., 4.2, 6.), B=4, full=False):
    """Witten & Tibshirani (JASA 2010): L1-bounded column weights, bound chosen by the
    permutation gap statistic. Columns standardised."""
    from vong11_ga import kmeans
    Z = (X-X.mean(0))/np.maximum(X.std(0), 1e-9); n, d = Z.shape

    def fit(Z, s, r):
        w = np.full(d, 1/np.sqrt(d)); z = None
        for _ in range(8):
            S = Z[:, w > 0]*np.sqrt(w[w > 0]); q = kmeans(S, k, r, 5)
            H = np.eye(k)[q]; c = np.maximum(H.sum(0), 1); a = np.maximum(n-((Z*Z).sum(0)-((H.T@Z)**2/c[:, None]).sum(0)), 0)
            lo, hi = 0., a.max(); u = a/np.linalg.norm(a)
            if u.sum() > s:
                for _ in range(40):
                    t = (lo+hi)/2; v = np.maximum(a-t, 0); v = v/max(np.linalg.norm(v), 1e-12)
                    lo, hi = (t, hi) if v.sum() > s else (lo, t)
                u = v
            stop = np.abs(u-w).sum() < 1e-3*np.abs(w).sum(); w, z = u, q
            if stop:
                break
        return z, np.log(max(w@a, 1e-12)), w
    r = np.random.default_rng(seed); G = [s for s in grid if s <= np.sqrt(d)] or [np.sqrt(d)]
    P = [np.column_stack([r.permutation(c) for c in Z.T]) for _ in range(B)]
    best = (-np.inf, None)
    for s in G+([np.sqrt(d)] if G[-1] < np.sqrt(d) else []):
        z, o, w = fit(Z, s, r); gap = o-np.mean([fit(p, s, r)[1] for p in P])
        if gap > best[0]:
            best = (gap, z, w)
    z = np.unique(best[1], return_inverse=True)[1]
    return (z, best[2]) if full else z


def baselines(X, k, seed=0):
    from sklearn.cluster import KMeans
    from sklearn.mixture import GaussianMixture
    from sklearn.preprocessing import StandardScaler
    from common.registry import fit_method
    import vong8_pool as v8
    Z = StandardScaler().fit_transform(X); r = lambda: np.random.default_rng(seed)
    out = {"SP": fit_method("SP-DP-GA-PFCM", X, k, r(), copy.deepcopy(v8.BASE)).labels("membership"),
           "M4": fit_method("DP-GA-PFCM", X, k, r(), copy.deepcopy(v8.M4)).labels("membership"),
           "KMX": KMeans(k, n_init=10, random_state=seed).fit_predict(X), "KMZ": KMeans(k, n_init=10, random_state=seed).fit_predict(Z),
           "GMMF": GaussianMixture(k, n_init=5, reg_covar=1e-4, random_state=seed).fit_predict(X),
           "GMMT": GaussianMixture(k, covariance_type="tied", n_init=5, reg_covar=1e-4, random_state=seed).fit_predict(X),
           "SPKM": sparse_kmeans(X, k, seed)}
    return {c: np.unique(np.asarray(z), return_inverse=True)[1] for c, z in out.items()}
