"""Round 10, GA direction: LF-GA-PFCM = genetic search over whole PFCM
pipelines with a LEARNED, label-free fitness (trained on simulated tables).

Chromosome, 11 genes in [0,1]:
  0 space      < .4 raw scaled space, else spectral embedding
  1 scale      exponent alpha: columns divided by sd**alpha (0 min-max, 1 z)
  2 knn        5..40, neighbours of the self-tuning graph
  3 shape      gamma: cluster covariance = (1-gamma) spherical + gamma full
  4 volume     how freely cluster volumes may differ (0 equal .. .8)
  5 a, 6 b, 7 w, 8 eta   PFCM parameters: 1, 0..1, 1.1..3, 1.1..4 (a relative)
  9 init       k-means | Ward | density peaks (DP) | GMM partition
  10 dims      extra embedding dimensions, k .. k+3
Decoding runs possibilistic fuzzy c-means with an adaptive (Gustafson-Kessel
type) norm and returns the hard partition of the memberships.
"""
import json
import os
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")
import vong8_pool as v8  # noqa: E402
from vong10_pool import CANDS  # noqa: E402

NG = 11


def pfcm_gk(S, k, z0, gam, vol, a, b, w, eta, iters=25):
    n, d = S.shape
    U = np.eye(k)[z0]*.8+.2/k
    W = U**w
    base = S.var(0).mean()+1e-9
    for it in range(iters):
        mass = W.sum(0)+1e-12
        V = (W.T@S)/mass[:, None]
        D2 = np.empty((n, k))
        for j in range(k):
            E = S-V[j]
            sph = (W[:, j]@(E*E).sum(1))/mass[j]/d+1e-3*base
            if gam > .02:
                C = (E*W[:, j:j+1]).T@E/mass[j]
                C = gam*C+((1-gam)*sph+1e-3*base)*np.eye(d)
                sg, ld = np.linalg.slogdet(C)
                D2[:, j] = np.einsum("ij,ij->i", np.linalg.solve(C, E.T).T, E)*np.exp(np.clip(ld*(1-vol)/d, -30, 30))
            else:
                D2[:, j] = (E*E).sum(1)/sph**vol
        D2 = np.maximum(D2, 1e-12)
        L = -np.log(D2)/(w-1); L -= L.max(1, keepdims=True)
        Un = np.exp(L); Un /= Un.sum(1, keepdims=True)
        g = (Un**w*D2).sum(0)/((Un**w).sum(0)+1e-12)+1e-12
        T = 1/(1+(b*D2/g+1e-12)**(1/(eta-1)))
        W = a*Un**w+b*T**eta
        if it > 3 and np.abs(Un-U).max() < 1e-3:
            U = Un
            break
        U = Un
    return U.argmax(1)


class Problem:
    """Cached geometry of one table + pool of reference partitions."""

    def __init__(self, X, k, pool, feats, ds):
        from scipy.spatial.distance import cdist
        from sklearn.preprocessing import StandardScaler
        from common.kernel_pfcm import self_tuning_affinity
        from purple_main_model.sp_dp_ga_pfcm import embed
        self.X, self.k, self.pool, self.feats, self.ds = X, k, pool, feats, ds
        self.Z = StandardScaler().fit_transform(X)
        self.D, self.DZ = cdist(X, X), cdist(self.Z, self.Z)
        self.DY = cdist(*(embed(X, k),)*2)
        self.A = self_tuning_affinity(X, 7, "knn")
        self.deg, self.tot = self.A.sum(1), self.A.sum()
        self.nn = np.argsort(self.D+np.diag(np.full(len(X), np.inf)), axis=1)[:, :10]
        self.sd = np.maximum(X.std(0), 1e-6)
        self.emb, self.init, self.memo = {}, {}, {}

    def space(self, g):
        al = round(g[1]*4)/4
        S = self.X/self.sd**al
        if g[0] < .4:
            return ("x", al), S
        q = int([5, 7, 10, 15, 20, 30, 40][min(int(g[2]*7), 6)]); q = min(q, len(S)-1)
        key = ("e", al, q)
        if key not in self.emb:
            from scipy.sparse.linalg import eigsh
            from common.kernel_pfcm import self_tuning_affinity
            A = self_tuning_affinity(S, q, "knn"); r = 1/np.sqrt(np.maximum(A.sum(1), 1e-12))
            m = min(self.k+3, len(S)-2)
            if len(S) <= 400:
                e, U = np.linalg.eigh(A*r[:, None]*r[None]); U = U[:, ::-1][:, :m]
            else:
                from scipy.sparse import csr_matrix
                B = A*r[:, None]*r[None]
                try:
                    e, U = eigsh(csr_matrix(B), k=m, which="LA", v0=np.ones(len(S))); U = U[:, np.argsort(-e)]
                except Exception:      # ArpackNoConvergence: exact, slower
                    e, U = np.linalg.eigh(B); U = U[:, ::-1][:, :m]
            self.emb[key] = U
        U = self.emb[key][:, :self.k+int(g[10]*3.999)]
        U = U/np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
        return key+(U.shape[1],), U

    def start(self, key, S, kind):
        if (key, kind) not in self.init:
            from sklearn.cluster import KMeans, AgglomerativeClustering
            from sklearn.mixture import GaussianMixture
            k = self.k
            if kind == 0:
                z = KMeans(k, n_init=5, random_state=0).fit_predict(S)
            elif kind == 1:
                z = AgglomerativeClustering(k).fit_predict(S)
            elif kind == 2:
                try:
                    from common.density_peak import density_peak_centers
                    c, _ = density_peak_centers(S, k, dict(v8.BASE))
                    z = ((S[:, None]-np.asarray(c)[None])**2).sum(2).argmin(1)
                except Exception:
                    z = KMeans(k, n_init=1, random_state=1).fit_predict(S)
            else:
                z = GaussianMixture(k, n_init=2, reg_covar=1e-4*max(S.var(0).mean(), 1e-6)*10, random_state=0).fit_predict(S)
            self.init[(key, kind)] = z
        return self.init[(key, kind)]

    def decode(self, g):
        key, S = self.space(g)
        z0 = self.start(key, S, min(int(g[9]*4), 3))
        z = pfcm_gk(S, self.k, z0, g[3], .8*g[4], 1.0, g[6]*(1.5-g[5]), 1.1+1.9*g[7]**2, 1.1+2.9*g[8])
        return np.unique(z, return_inverse=True)[1]

    def describe(self, z):
        """Same features as the pool members, pool as the reference."""
        from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_samples
        from common.dbcv import dbcv
        X, k, n = self.X, self.k, len(self.X)
        m, sz = int(z.max())+1, np.bincount(z)/n
        f = {"clusters": m/k, "min_frac": float(sz.min()*k), "max_frac": float(sz.max()), "entropy": float(-(sz*np.log(sz)).sum()/np.log(max(k, 2)))}
        ok = 1 < m < n
        s = silhouette_samples(self.D, z, metric="precomputed") if ok else np.zeros(n)
        f.update(sil=float(s.mean()), sil_macro=float(np.mean([s[z == j].mean() for j in range(m)])), sil_neg=float((s < 0).mean()))
        f["sil_emb"] = float(silhouette_samples(self.DY, z, metric="precomputed").mean()) if ok else 0.
        f["sil_z"] = float(silhouette_samples(self.DZ, z, metric="precomputed").mean()) if ok else 0.
        f["ch"] = float(np.log(calinski_harabasz_score(X, z)+1e-9)) if ok else -20.
        f["db"] = float(np.log(davies_bouldin_score(X, z)+1e-3)) if ok else 5.
        try:
            v = float(dbcv(X, z)) if ok else -1.
            f["dbcv"] = v if np.isfinite(v) else -1.
        except Exception:
            f["dbcv"] = -1.
        H = np.eye(m)[z]; vv, cut = H.T@self.deg, np.einsum("ij,ij->j", H, self.A@H)
        q = 1-cut/np.maximum(vv, 1e-12)
        f.update(ncut=float(q.mean()), ncut_max=float(q.max()), modularity=float((cut/self.tot-(vv/self.tot)**2).sum()),
                 knn_same=float((z[self.nn] == z[:, None]).mean()))
        f.update(gauss_full=v8.hard_gauss(X, z, k, False), gauss_tied=v8.hard_gauss(X, z, k, True), gauss_z=v8.hard_gauss(self.Z, z, k, False))
        a = [adjusted_rand_score(z, self.pool[c]) for c in self.pool]
        f.update(agree_mean=float(np.mean(a)), agree_max=float(np.max(a)), agree_med=float(np.median(a)))
        return f


def rows(ref, own, ds):
    """Feature rows of partitions `own` with pool `ref` as reference."""
    keys = sorted(ref[0])
    R = np.array([[f[q] for q in keys] for f in ref]); O = np.array([[f[q] for q in keys] for f in own])
    rk = (O[:, None] > R[None]).mean(1)+.5*(O[:, None] == R[None]).mean(1)
    return np.hstack([O, O-R.mean(0), rk, np.tile([ds[q] for q in sorted(ds)], (len(O), 1))])


def open_set(rec):
    from vong10_select import labels
    L, y = labels(rec)
    z = np.load(Path(os.environ.get("VONG10_LABELS", "/tmp/claude-0/s/338693907690/scratchpad/lab10"))/(rec["suite"]+"_"+rec["dataset"].replace("/", "_")+".npz"))
    X = z["X"].astype(float)
    return Problem(X, rec["k_"], {c: L[c].astype(int) for c in rec["feats"]}, rec["feats"], rec["ds"]), y


def sample_job(a):
    """Random chromosomes of one table: features, ARI (scoring only)."""
    from sklearn.metrics import adjusted_rand_score
    rec, m, seed = a
    P, y = open_set(rec); keep = y > 0
    r = np.random.default_rng(np.random.SeedSequence([2026, 10500, seed]))
    out = []
    for g in r.random((m, NG)):
        try:
            z = P.decode(g); out.append({"g": g.round(4).tolist(), "f": P.describe(z), "ari": float(adjusted_rand_score(y[keep], z[keep]))})
        except Exception as e:
            out.append({"g": g.round(4).tolist(), "error": f"{type(e).__name__}: {e}"[:150]})
    return {"suite": rec["suite"], "dataset": rec["dataset"], "s": out}


if __name__ == "__main__":
    from vong10_select import read
    src, out, m, workers = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    lo, hi = (int(v) for v in sys.argv[5].split(":")) if len(sys.argv) > 5 else (0, None)
    R = read(src)[lo:hi]
    with Pool(workers) as p, out.open("w") as fh:
        for r in p.imap_unordered(sample_job, [(r, m, i+lo) for i, r in enumerate(R)], chunksize=1):
            fh.write(json.dumps(r)+"\n")
