"""Round 12: UF-GA-PFCM. One chromosome covers the ideas of both branches:
LFW's per-cluster diagonal metric (main), the spectral space of SP-DP-GA-PFCM
(phuongtt) and round 11's column weights. The fitness also sees the geometry.

Genes: 0 space, 1 scale exponent, 2 knn, 3 shape strength, 4 volume, 5 a, 6 b,
7 w, 8 eta, 9 start (k-means / density peaks / Ward / average linkage),
10 use weights (< .3: all 1), 11 metric (spherical / diagonal = LFW / full /
pooled full), 12.. column weights. REF = 60 starting chromosomes: 44 random and
16 informed ones, given to every search method alike."""
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import cdist, squareform

import vong11_ga as g11
from vong11_ga import REF, kmeans, sil

NP = 12


def pfcm(S, k, z0, kind, gam, vol, b, w, eta, iters=12):
    n, d = S.shape; U = np.eye(k)[z0]*.8+.2/k; W = U**w; base = S.var(0).mean()+1e-9
    if kind == 2 and d > 15:
        kind = 1
    for it in range(iters):
        m = W.sum(0)+1e-12; V = (W.T@S)/m[:, None]
        if kind <= 1:
            D2 = np.empty((n, k))
            for j in range(k):
                E2 = (S-V[j])**2; v = W[:, j]@E2/m[j]; iso = v.mean()+1e-3*base
                v = iso*np.ones(d) if kind == 0 else gam*v+(1-gam)*iso+1e-3*base
                D2[:, j] = E2@(1/v)*np.exp((1-vol)*np.log(v).mean())
        elif kind == 2:
            D2 = np.empty((n, k))
            for j in range(k):
                E = S-V[j]; C = (E*W[:, j:j+1]).T@E/m[j]; C = gam*C+((1-gam)*np.trace(C)/d+1e-3*base)*np.eye(d)
                L = np.linalg.cholesky(C); D2[:, j] = (np.linalg.solve(L, E.T)**2).sum(0)*np.exp((1-vol)*2*np.log(np.diag(L)).mean())
        else:
            C = sum((S*W[:, j:j+1]).T@S-m[j]*np.outer(V[j], V[j]) for j in range(k))/m.sum()
            C = gam*C+((1-gam)*np.trace(C)/d+1e-3*base)*np.eye(d); L = np.linalg.cholesky(C)
            A, B = np.linalg.solve(L, S.T).T, np.linalg.solve(L, V.T).T; D2 = cdist(A, B, "sqeuclidean")
        D2 = np.maximum(D2, 1e-12); L = -np.log(D2)/(w-1); L -= L.max(1, keepdims=True)
        Un = np.exp(L); Un /= Un.sum(1, keepdims=True); Uw = Un**w
        g = (Uw*D2).sum(0)/(Uw.sum(0)+1e-12)+1e-12
        W = Uw+b*(1/(1+(b*D2/g+1e-12)**(1/(eta-1))))**eta
        stop = it > 3 and np.abs(Un-U).max() < 1e-3; U = Un
        if stop:
            break
    return U.argmax(1)


def graph(D, q=7):
    n = len(D); I = np.argpartition(D, q, axis=1)[:, :q+1]; R = np.take_along_axis(D, I, 1)
    s = np.maximum(R.max(1), 1e-9); A = np.zeros_like(D); np.put_along_axis(A, I, np.exp(-R**2/(s[:, None]*s[I])), 1)
    A = np.maximum(A, A.T); np.fill_diagonal(A, 0); return A


def embedding(A, k, r):
    n = len(A); c = 1/np.sqrt(np.maximum(A.sum(1), 1e-12)); B = .5*(A*c[:, None]*c+np.eye(n))
    Q = np.linalg.qr(r.normal(size=(n, k+4)))[0]; B2 = B@B; B4 = B2@B2
    for _ in range(6):
        Q = np.linalg.qr(B4@Q)[0]
    V = np.linalg.eigh(Q.T@(B4@Q))[1]; S = Q@V[:, ::-1][:, :k]
    return S/np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)


class Problem(g11.Problem):
    def __init__(self, X, k, informed=True):
        super().__init__(X, k); self.L = NP+self.d; self.informed = informed
        self.geo = []
        for D in (self.DX, self.DZ):
            A = graph(D); T = minimum_spanning_tree(D+1e-9).tocoo()
            E = embedding(A, k, np.random.default_rng(1)); self.geo.append((A, A.sum(1), T.row, T.col, T.data, cdist(E, E)))

    def weights(self, g):
        w = np.maximum(g[NP:]-.3, 0)/.7
        return np.ones(self.d) if g[10] < .3 or w.max() <= 0 else w

    def decode(self, g):
        r = np.random.default_rng(0); w, k = self.weights(g), self.k
        S = (self.X/self.sd**(round(g[1]*4)/4)*w)[:, w > 0]
        if g[0] >= .5:
            q = int([5, 7, 10, 15, 20, 30, 40][min(int(g[2]*7), 6)]); S = embedding(graph(cdist(S, S), min(q, self.n-1)), k, r)
        c = min(int(g[9]*4), 3)
        if c == 0:
            z0 = kmeans(S, k, r)
        elif c == 1:
            D = cdist(S, S); m = max(2, self.n//50); h = np.partition(D, m, axis=1)[:, m]
            rho = np.exp(-(D/np.maximum(np.median(h), 1e-9))**2).sum(1); o = np.argsort(-rho); dl = np.full(self.n, D.max())
            DO = D[o][:, o]; DO = np.where(np.tri(self.n, k=-1, dtype=bool), DO, np.inf); dl[o[1:]] = DO.min(1)[1:]
            z0 = cdist(S, S[np.argsort(-rho*dl)[:k]]).argmin(1)
        else:
            z0 = fcluster(linkage(S, "ward" if c == 2 else "average"), k, "maxclust")-1
        z = pfcm(S, k, z0, min(int(g[11]*4), 3), g[3], .8*g[4], g[6]*(1.5-g[5]), 1.1+1.9*g[7]**2, 1.1+2.9*g[8])
        return np.unique(z, return_inverse=True)[1], w

    def seeds(self, r):
        """16 informed chromosomes: known recipes x (all columns, sparse k-means weights)."""
        from vong11_base import sparse_kmeans
        w = sparse_kmeans(self.X, self.k, 0, B=2, full=True)[1]; w = w/w.max(); on = np.where(w > .02, .3+.7*np.sqrt(w), 0.)
        #        space scale knn shape vol a  b  w   eta start use metric
        rec = [(.2, 0., .2, .5, .2, .5, .1, .7, .3, .1, .1, .1),   # PFCM, min-max space
               (.2, 1., .2, .5, .2, .5, .1, .7, .3, .1, .1, .1),   # PFCM, standardised
               (.2, 0., .2, .85, .0, .5, .1, .7, .3, .3, .1, .3),  # LFW metric, density peaks
               (.2, 1., .2, .95, .5, .5, .1, .4, .3, .1, .1, .6),  # full covariance
               (.2, 1., .2, .98, .5, .5, .1, .4, .3, .1, .1, .9),  # pooled covariance
               (.8, 0., .2, .5, .2, .5, .1, .5, .3, .1, .1, .1),   # spectral, 7-NN
               (.8, 1., .5, .5, .2, .5, .1, .5, .3, .1, .1, .1),   # spectral, 15-NN, standardised
               (.2, 0., .2, .5, .2, .5, .1, .5, .3, .6, .1, .1)]   # Ward start
        G = np.array([[*q, *np.ones(self.d)] for q in rec]+[[*q[:10], .9, q[11], *on] for q in rec])
        return np.clip(G+np.r_[np.zeros(NP), np.full(self.d, 0.)], 0, 1)

    def describe(self, z, w):
        f = list(super().describe(z, w)); m = z.max()+1; H = np.eye(m)[z]; sz = H.sum(0)
        for A, dg, a, b, t, DE in self.geo:
            v, c = H.T@dg, np.einsum("ij,ij->j", H, A@H); q = 1-c/np.maximum(v, 1e-12); x = z[a] != z[b]
            f += [q.mean(), q.max(), (c/dg.sum()-(v/dg.sum())**2).sum(), sil(DE, H, sz, z).mean(),
                  (x.sum()-m+1)/self.n, np.log((t[x].mean() if x.any() else 1e-9)/max(t[~x].mean(), 1e-9)+1e-9) if (~x).any() else 0.,
                  np.log((np.median(t[x]) if x.any() else 1e-9)/max(t[~x].max(), 1e-9)+1e-9) if (~x).any() else 0.]
        return np.array(f, float)


class Search(g11.Search):
    def __init__(self, P, loss, r):
        G = r.random((REF, P.L))
        if P.informed:
            G[:16] = P.seeds(r)
        self.P, self.fn, self.G0 = P, loss, G; self.low, self.high = np.zeros(P.L), np.ones(P.L)
        T = [P.decode(g) for g in G]; self.Z0, self.F0 = [t[0] for t in T], np.array([P.describe(*t) for t in T])
        o = r.permutation(REF); P.reference([self.Z0[i] for i in o], self.F0[o])       # 20 agreement references: mixed
        self.L0 = loss(P, self.Z0, self.F0); self.evaluations = REF
        self.log = list(zip(self.L0, G, self.Z0, self.F0)); i = int(np.argmin(self.L0)); self.best = (self.L0[i], self.Z0[i], G[i])


def search(P, loss, kind, r, budget):
    return g11.search(P, loss, kind, r, budget, Search)
