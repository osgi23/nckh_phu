"""Round 11: FW-GA-PFCM, genetic search over a PFCM pipeline AND one weight per
column, with a learned label-free fitness and no external candidate pool.

Chromosome in [0,1]^(11+d): 0 space (raw / spectral), 1 scale exponent, 2 knn,
3 shape, 4 volume, 5 a, 6 b, 7 w, 8 eta, 9 start, 10 use weights (< .2: all
columns weigh 1), 11.. weights: 0 below .3, else linear up to 1.
The fitness describes a partition relative to the REF random chromosomes that
every search starts from."""
import numpy as np
from scipy.spatial.distance import cdist

from vong10_ga import pfcm_gk

NP, REF = 11, 60


def ari(a, b):
    ka, kb = a.max()+1, b.max()+1
    C = np.bincount(a*kb+b, minlength=ka*kb).reshape(ka, kb).astype(float); n = len(a)
    s = (C*(C-1)).sum()/2; u, v = C.sum(1), C.sum(0)
    p, q = (u*(u-1)).sum()/2, (v*(v-1)).sum()/2; e = p*q/(n*(n-1)/2); m = (p+q)/2
    return 1. if m == e else (s-e)/(m-e)


def sil(D, H, sz, z):
    if len(sz) < 2:
        return np.zeros(len(z))
    M = D@H; n = np.arange(len(z)); own = M[n, z]/np.maximum(sz[z]-1, 1)
    M = M/sz; M[n, z] = np.inf; b = M.min(1)
    return np.where(sz[z] > 1, (b-own)/np.maximum(np.maximum(own, b), 1e-12), 0.)


def kmeans(S, k, r, tries=3, iters=20):
    best = (np.inf, None); ss = (S*S).sum(1)
    for _ in range(tries):
        C = S[[r.integers(len(S))]]; d = np.maximum(ss-2*S@C[0]+C[0]@C[0], 0)
        for _ in range(k-1):
            j = r.choice(len(S), p=d/d.sum()) if d.sum() > 0 else r.integers(len(S))
            C = np.vstack([C, S[j]]); d = np.minimum(d, np.maximum(ss-2*S@S[j]+S[j]@S[j], 0))
        z = None
        for _ in range(iters):
            D = ss[:, None]-2*S@C.T+(C*C).sum(1); q = D.argmin(1)
            if z is not None and (q == z).all():
                break
            z = q; H = np.eye(k)[z]; c = H.sum(0)
            C = np.where(c[:, None] > 0, (H.T@S)/np.maximum(c, 1)[:, None], C)
        o = D.min(1).sum()
        if o < best[0]:
            best = (o, z)
    return best[1]


class Problem:
    def __init__(self, X, k, weighted=True):
        self.weighted = weighted                           # False: ablation, every column weighs 1
        self.X, self.k, (self.n, self.d) = X, k, X.shape
        self.sd = np.maximum(X.std(0), 1e-6); self.Z = (X-X.mean(0))/self.sd
        self.DX, self.DZ = cdist(X, X), cdist(self.Z, self.Z)
        self.nnZ = np.argpartition(self.DZ+np.diag(np.full(self.n, np.inf)), 10, axis=1)[:, :10]
        self.L = NP+self.d

    def weights(self, g):
        w = np.maximum(g[NP:]-.3, 0)/.7
        return np.ones(self.d) if not self.weighted or g[10] < .2 or w.max() <= 0 else w

    def decode(self, g):
        """Partition and the weighted standardised space used to judge it."""
        r = np.random.default_rng(0); w = self.weights(g); k = self.k
        S = self.X/self.sd**(round(g[1]*4)/4)*w
        S = S[:, w > 0]
        if g[0] >= .5:
            q = int([5, 7, 10, 15, 20, 30, 40][min(int(g[2]*7), 6)]); q = min(q, self.n-1)
            D = cdist(S, S); I = np.argpartition(D, q, axis=1)[:, :q+1]; R = np.take_along_axis(D, I, 1)
            s = np.maximum(R.max(1), 1e-9); A = np.zeros_like(D)
            np.put_along_axis(A, I, np.exp(-R**2/(s[:, None]*s[I])), 1); A = np.maximum(A, A.T); np.fill_diagonal(A, 0)
            c = 1/np.sqrt(np.maximum(A.sum(1), 1e-12)); B = A*c[:, None]*c
            Q = np.linalg.qr(r.normal(size=(self.n, k+4)))[0]; B = .5*(B+np.eye(self.n))
            B = B@B; B = B@B
            for _ in range(6):                       # subspace iteration, ~24 powers of the operator
                Q = np.linalg.qr(B@Q)[0]
            e, V = np.linalg.eigh(Q.T@(B@Q)); S = Q@V[:, ::-1][:, :k]
            S = S/np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
        z0 = kmeans(S, k, r)
        if g[9] >= .5:                               # density peaks start
            D = cdist(S, S); h = np.partition(D, max(2, self.n//50), axis=1)[:, max(2, self.n//50)]
            rho = np.exp(-(D/np.maximum(np.median(h), 1e-9))**2).sum(1); o = np.argsort(-rho); dl = np.full(self.n, D.max())
            DO = D[o][:, o]; DO = np.where(np.tri(self.n, k=-1, dtype=bool), DO, np.inf); dl[o[1:]] = DO.min(1)[1:]
            z0 = cdist(S, S[np.argsort(-rho*dl)[:k]]).argmin(1)
        z = pfcm_gk(S, k, z0, g[3] if S.shape[1] <= 15 else 0., .8*g[4], 1., g[6]*(1.5-g[5]), 1.1+1.9*g[7]**2, 1.1+2.9*g[8], 12)
        return np.unique(z, return_inverse=True)[1], w

    def describe(self, z, w):
        n, d, k, Z = self.n, self.d, self.k, self.Z
        m = z.max()+1; H = np.eye(m)[z]; sz = H.sum(0); p = sz/n
        M = (H.T@Z)/sz[:, None]; V = (H.T@(Z*Z))/sz[:, None]-M*M
        W = p@V                                            # within share per column (total = 1)
        tied = -.5*np.log(np.maximum(W, 1e-3)); free = -.5*(p@np.log(np.maximum(V, 1e-3)))
        gt, gf = tied-.5*(m-1)*np.log(n)/n, free-(m-1)*np.log(n)/n
        pos = np.maximum(gt, 0); a = pos/max(pos.sum(), 1e-9)
        ww = w/w.sum()
        f = [m/k, p.min()*k, p.max(), -(p*np.log(p)).sum()/np.log(k)]
        f += [pos.sum(), np.maximum(gf, 0).sum(), gt.mean(), gt.max(), (gt > 0).mean(), ww@gt, ww@gf, ww@(1-W), 1/max((a*a).sum(), 1e-9) if pos.sum() > 0 else 0.,
              1/(ww*ww).sum()/d, (w > 0).mean(), np.minimum(ww, a).sum()]
        for D in (self.DX, self.DZ):
            s = sil(D, H, sz, z); f += [s.mean(), (s < 0).mean()]
        for u in (w, np.sqrt(np.minimum(pos, 1))):          # searched space, and the space the partition itself supports
            if u.max() <= 0 or m < 2:
                f += [0., 0., 0., 0.]; continue
            S = Z[:, u > 0]*u[u > 0]; D = cdist(S, S); s = sil(D, H, sz, z)
            nn = np.argpartition(D+np.diag(np.full(n, np.inf)), 7, axis=1)[:, :7]
            f += [s.mean(), np.mean([s[z == j].mean() for j in range(m)]), (s < 0).mean(), (z[nn] == z[:, None]).mean()]
        f += [(z[self.nnZ] == z[:, None]).mean()]
        if d <= 20:                                        # full tied covariance
            E = Z-M[z]; C = E.T@E/n+1e-3*np.eye(d); f += [-.5*np.linalg.slogdet(C)[1]+.5*np.linalg.slogdet(np.cov(Z.T, bias=True).reshape(d, d)+1e-3*np.eye(d))[1]-.5*(m-1)*d*np.log(n)/n]
        else:
            f += [0.]
        return np.array(f, float)

    def reference(self, Zs, F):
        self.refz, self.refF = Zs[:20], F
        z = np.array([ari(a, b) for i, a in enumerate(self.refz) for b in self.refz[:i]])
        self.ds = np.array([np.log(self.n), np.log(self.d), np.log(self.k), z.mean(), *F.std(0)[[4, 16, 18, 20, 24]]])

    def rows(self, Zs, F):
        """Model input; agreement with 20 reference partitions included."""
        A = np.array([[f(v) for f in (np.mean, np.max, np.median)] for v in ([ari(z, b) for b in self.refz] for z in Zs)])
        rk = (F[:, None] > self.refF[None]).mean(1)+.5*(F[:, None] == self.refF[None]).mean(1)
        return np.hstack([F, F-self.refF.mean(0), rk, A, np.tile(self.ds, (len(F), 1))]).astype(np.float32)


class Search:
    low = high = None

    def __init__(self, P, loss, r):
        """loss(P, partitions, features) -> values to minimise."""
        self.P, self.fn, self.evaluations = P, loss, 0
        self.low, self.high = np.zeros(P.L), np.ones(P.L); self.log = []
        self.G0 = r.random((REF, P.L)); T = [P.decode(g) for g in self.G0]
        self.Z0, self.F0 = [t[0] for t in T], np.array([P.describe(*t) for t in T]); P.reference(self.Z0, self.F0)
        self.L0 = loss(P, self.Z0, self.F0); self.evaluations = REF
        self.log = list(zip(self.L0, self.G0, self.Z0, self.F0)); i = int(np.argmin(self.L0)); self.best = (self.L0[i], self.Z0[i], self.G0[i])

    def evaluate(self, G):
        G = np.clip(G, 0, 1); T = [self.P.decode(g) for g in G]; F = np.array([self.P.describe(*t) for t in T])
        L = self.fn(self.P, [t[0] for t in T], F); self.evaluations += len(G)
        self.log += list(zip(L, G, [t[0] for t in T], F)); i = int(np.argmin(L))
        if L[i] < self.best[0]:
            self.best = (L[i], T[i][0], G[i])
        return G, L


def search(P, loss, kind, r, budget, cls=None):
    """All kinds share the REF starting chromosomes and the total budget."""
    S = (cls or Search)(P, loss, r)
    if kind == "RS":
        S.evaluate(r.random((budget-REF, P.L)))
    elif kind == "GA0":                                    # the project's own operator, unchanged
        from purple_main_model.dp_ga_pfcm import genetic_algorithm
        o = np.argsort(S.L0, kind="stable")[:20]; g = (budget-REF)//20-1
        genetic_algorithm(S, S.G0[o], r, {"generations": g, "selection": "linear", "crossover_rate": .8, "mutation_rate": .9,
                                          "mutation_range": 1., "mutation_precision": 5, "elite_count": 3})
    elif kind == "HC":                                     # (1+20) hill climbing, no population, no crossover
        while S.evaluations < budget:
            C = np.tile(S.best[2], (20, 1)); M = r.random(C.shape) < 2/P.L; M[np.arange(20), r.integers(0, P.L, 20)] = True
            S.evaluate(np.where(M, np.where(r.random(C.shape) < .5, r.random(C.shape), C+r.normal(size=C.shape)*.2), C))
    else:                                                  # GA: tournament, uniform crossover, 2/L mutation, (20+20)
        o = np.argsort(S.L0, kind="stable")[:20]; pop, fit = S.G0[o], S.L0[o]
        while S.evaluations < budget:
            t = r.integers(0, 20, (2, 20, 2)); a, b = (np.where(fit[u[:, 0]] <= fit[u[:, 1]], u[:, 0], u[:, 1]) for u in t)
            C = pop[a].copy()
            if kind != "GA-X":                             # ablation: no crossover
                C = np.where((r.random(C.shape) < .5) & (r.random(20) < .8)[:, None], pop[b], C)
            M = r.random(C.shape) < 2/P.L; M[np.arange(20), r.integers(0, P.L, 20)] = True
            C = np.where(M, np.where(r.random(C.shape) < .5, r.random(C.shape), C+r.normal(size=C.shape)*.2), C)
            C, L = S.evaluate(C); q = np.r_[fit, L]; o = np.argsort(q, kind="stable")[:20]; pop, fit = np.vstack([pop, C])[o], q[o]
    return S
