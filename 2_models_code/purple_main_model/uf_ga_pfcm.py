"""PURPLE | Proposed method (round 12): UF-GA-PFCM, one genetic search over the
whole PFCM pipeline with a learned label-free fitness.

One chromosome in [0,1]^(12+d) covers the ideas of both branches: the
per-cluster diagonal metric of LFW-DP-GA-PFCM, the spectral space of
SP-DP-GA-PFCM and one weight per column.
  0 space (< .5 raw, else spectral)   1 column scale exponent (0 .. 1)
  2 neighbours of the graph           3 metric strength
  4 volume                            5-8 a, b, w, eta of PFCM
  9 start: k-means / density peaks / Ward / average linkage
 10 use column weights (< .3: all 1)
 11 metric: spherical / diagonal (LFW) / full / pooled full
 12.. column weights (0 below .3, then linear up to 1)

Fitness: a tree ensemble that predicts, from 144 numbers describing a partition
and its rank among the 60 starting partitions, how much its ARI exceeds the mean
of those partitions. It was trained on simulated tables only (see
tools/build_uf_fitness.py). Labels of the data being clustered are never used.

GA: 60 starting chromosomes (16 known recipes, 44 random), then 20 parents +
20 children per generation, tournament selection, uniform crossover.

Same arithmetic as 4_documents/research_notes/scripts/vong12_ga.py (tested).
Centres are reported in the space of X (weighted means); those of the space chosen
by the search are in diagnostics["search_space_centers"]. Input: columns scaled to [0,1], as given by load_dataset. Distance matrices
are n x n: results were measured up to n = 1000, more than 5000 rows is refused.
It runs only when named: --methods UF-GA-PFCM.
Config: "uf_evaluations" (300), "uf_search" ("ga", or "random" as control),
"uf_fitness_model" (path; default models/uf_fitness.npz). The keys population,
generations, crossover_rate, mutation_rate, fitness and parameter_bounds of the
other methods have no effect here.
"""
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import cdist

from common.numerics import ClusterResult, report_data_centers
from common.packed_forest import load_forest

MODEL = Path(__file__).resolve().parents[1]/"models"/"uf_fitness.npz"
GENES, START, PARENTS, MAX_ROWS = 12, 60, 20, 5000
KNN = (5, 7, 10, 15, 20, 30, 40)
STARTS = ("kmeans", "density_peaks", "ward", "average")
METRICS = ("spherical", "diagonal", "full", "pooled")


def ari(a, b):
    ka, kb = a.max()+1, b.max()+1
    C = np.bincount(a*kb+b, minlength=ka*kb).reshape(ka, kb).astype(float); n = len(a)
    s = (C*(C-1)).sum()/2; u, v = C.sum(1), C.sum(0)
    p, q = (u*(u-1)).sum()/2, (v*(v-1)).sum()/2; e = p*q/(n*(n-1)/2); m = (p+q)/2
    return 1. if m == e else (s-e)/(m-e)


def silhouettes(D, H, size, z):
    if len(size) < 2:
        return np.zeros(len(z))
    M = D@H; i = np.arange(len(z)); own = M[i, z]/np.maximum(size[z]-1, 1)
    M = M/size; M[i, z] = np.inf; b = M.min(1)
    return np.where(size[z] > 1, (b-own)/np.maximum(np.maximum(own, b), 1e-12), 0.)


def kmeans(S, k, rng, tries=3, iters=20):
    best = (np.inf, None); ss = (S*S).sum(1)
    for _ in range(tries):
        C = S[[rng.integers(len(S))]]; d = np.maximum(ss-2*S@C[0]+C[0]@C[0], 0)
        for _ in range(k-1):
            j = rng.choice(len(S), p=d/d.sum()) if d.sum() > 0 else rng.integers(len(S))
            C = np.vstack([C, S[j]]); d = np.minimum(d, np.maximum(ss-2*S@S[j]+S[j]@S[j], 0))
        z = None
        for _ in range(iters):
            D = ss[:, None]-2*S@C.T+(C*C).sum(1); q = D.argmin(1)
            if z is not None and (q == z).all():
                break
            z = q; H = np.eye(k)[z]; c = H.sum(0)
            C = np.where(c[:, None] > 0, (H.T@S)/np.maximum(c, 1)[:, None], C)
        cost = D.min(1).sum()
        if cost < best[0]:
            best = (cost, z)
    return best[1]


def sparse_kmeans_weights(X, k, grid=(1.2, 1.6, 2.2, 3., 4.2, 6.), permutations=2):
    """Column weights of sparse k-means (Witten & Tibshirani, JASA 2010), bound
    chosen by the permutation gap statistic. Used only to seed the search."""
    Z = (X-X.mean(0))/np.maximum(X.std(0), 1e-9); n, d = Z.shape

    def run(Z, bound, rng):
        w = np.full(d, 1/np.sqrt(d))
        for _ in range(8):
            q = kmeans(Z[:, w > 0]*np.sqrt(w[w > 0]), k, rng, 5)
            H = np.eye(k)[q]; c = np.maximum(H.sum(0), 1)
            a = np.maximum(n-((Z*Z).sum(0)-((H.T@Z)**2/c[:, None]).sum(0)), 0)
            lo, hi = 0., a.max(); u = a/np.linalg.norm(a)
            if u.sum() > bound:
                for _ in range(40):
                    t = (lo+hi)/2; v = np.maximum(a-t, 0); v = v/max(np.linalg.norm(v), 1e-12)
                    lo, hi = (t, hi) if v.sum() > bound else (lo, t)
                u = v
            stop = np.abs(u-w).sum() < 1e-3*np.abs(w).sum(); w = u
            if stop:
                break
        return np.log(max(w@a, 1e-12)), w

    rng = np.random.default_rng(0); top = np.sqrt(d)
    bounds = [s for s in grid if s <= top] or [top]
    null = [np.column_stack([rng.permutation(c) for c in Z.T]) for _ in range(permutations)]
    best = (-np.inf, None)
    for s in bounds+([top] if bounds[-1] < top else []):
        o, w = run(Z, s, rng); gap = o-np.mean([run(p, s, rng)[0] for p in null])
        if gap > best[0]:
            best = (gap, w)
    return best[1]


def pfcm(S, k, z0, metric, strength, volume, b, w, eta, iters=12):
    """PFCM (a = 1) from a hard start, with an adaptive metric per cluster."""
    n, d = S.shape; U = np.eye(k)[z0]*.8+.2/k; W = U**w; base = S.var(0).mean()+1e-9
    if metric == 2 and d > 15:
        metric = 1
    for it in range(iters):
        m = W.sum(0)+1e-12; V = (W.T@S)/m[:, None]
        if metric <= 1:
            D2 = np.empty((n, k))
            for j in range(k):
                E2 = (S-V[j])**2; v = W[:, j]@E2/m[j]; iso = v.mean()+1e-3*base
                v = iso*np.ones(d) if metric == 0 else strength*v+(1-strength)*iso+1e-3*base
                D2[:, j] = E2@(1/v)*np.exp((1-volume)*np.log(v).mean())
        elif metric == 2:
            D2 = np.empty((n, k))
            for j in range(k):
                E = S-V[j]; C = (E*W[:, j:j+1]).T@E/m[j]
                C = strength*C+((1-strength)*np.trace(C)/d+1e-3*base)*np.eye(d)
                L = np.linalg.cholesky(C)
                D2[:, j] = (np.linalg.solve(L, E.T)**2).sum(0)*np.exp((1-volume)*2*np.log(np.diag(L)).mean())
        else:
            C = sum((S*W[:, j:j+1]).T@S-m[j]*np.outer(V[j], V[j]) for j in range(k))/m.sum()
            C = strength*C+((1-strength)*np.trace(C)/d+1e-3*base)*np.eye(d); L = np.linalg.cholesky(C)
            D2 = cdist(np.linalg.solve(L, S.T).T, np.linalg.solve(L, V.T).T, "sqeuclidean")
        D2 = np.maximum(D2, 1e-12); L = -np.log(D2)/(w-1); L -= L.max(1, keepdims=True)
        Un = np.exp(L); Un /= Un.sum(1, keepdims=True); Uw = Un**w
        gamma = (Uw*D2).sum(0)/(Uw.sum(0)+1e-12)+1e-12
        T = 1/(1+(b*D2/gamma+1e-12)**(1/(eta-1))); W = Uw+b*T**eta
        stop = it > 3 and np.abs(Un-U).max() < 1e-3; U = Un
        if stop:
            break
    objective = float((W*D2).sum()+(gamma*((1-T)**eta).sum(0)).sum())
    return {"U": U, "T": T, "V": V, "objective": objective, "iterations": it+1}


def knn_graph(D, q=7):
    I = np.argpartition(D, q, axis=1)[:, :q+1]; R = np.take_along_axis(D, I, 1)
    s = np.maximum(R.max(1), 1e-9); A = np.zeros_like(D)
    np.put_along_axis(A, I, np.exp(-R**2/(s[:, None]*s[I])), 1)
    A = np.maximum(A, A.T); np.fill_diagonal(A, 0)
    return A


def embedding(A, k, rng):
    """Top-k eigenspace of the normalised graph by subspace iteration, unit rows."""
    n = len(A); c = 1/np.sqrt(np.maximum(A.sum(1), 1e-12)); B = .5*(A*c[:, None]*c+np.eye(n))
    Q = np.linalg.qr(rng.normal(size=(n, k+4)))[0]; B2 = B@B; B4 = B2@B2
    for _ in range(6):
        Q = np.linalg.qr(B4@Q)[0]
    V = np.linalg.eigh(Q.T@(B4@Q))[1]; S = Q@V[:, ::-1][:, :k]
    return S/np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)


class Problem:
    """Decoding and label-free description of partitions of one table."""

    def __init__(self, X, k):
        self.X, self.k, (self.n, self.d) = X, k, X.shape
        self.length = GENES+self.d
        self.sd = np.maximum(X.std(0), 1e-6); self.Z = (X-X.mean(0))/self.sd
        self.DX, self.DZ = cdist(X, X), cdist(self.Z, self.Z)
        self.nnZ = np.argpartition(self.DZ+np.diag(np.full(self.n, np.inf)), 10, axis=1)[:, :10]
        self.geometry = []
        for D in (self.DX, self.DZ):
            A = knn_graph(D); tree = minimum_spanning_tree(D+1e-9).tocoo()
            E = embedding(A, k, np.random.default_rng(1))
            self.geometry.append((A, A.sum(1), tree.row, tree.col, tree.data, cdist(E, E)))

    def weights(self, g):
        w = np.maximum(g[GENES:]-.3, 0)/.7
        return np.ones(self.d) if g[10] < .3 or w.max() <= 0 else w

    def settings(self, g):
        return {"space": "spectral" if g[0] >= .5 else "raw", "scale": round(g[1]*4)/4,
                "knn": min(KNN[min(int(g[2]*7), 6)], self.n-1), "strength": g[3], "volume": .8*g[4],
                "b": g[6]*(1.5-g[5]), "w": 1.1+1.9*g[7]**2, "eta": 1.1+2.9*g[8],
                "start": min(int(g[9]*4), 3), "metric": min(int(g[11]*4), 3)}

    def solve(self, g):
        """PFCM state of a chromosome and its column weights."""
        rng = np.random.default_rng(0); w, k, o = self.weights(g), self.k, self.settings(g)
        S = (self.X/self.sd**o["scale"]*w)[:, w > 0]
        if o["space"] == "spectral":
            S = embedding(knn_graph(cdist(S, S), o["knn"]), k, rng)
        if o["start"] == 0:
            z0 = kmeans(S, k, rng)
        elif o["start"] == 1:
            D = cdist(S, S); m = max(2, self.n//50); h = np.partition(D, m, axis=1)[:, m]
            rho = np.exp(-(D/np.maximum(np.median(h), 1e-9))**2).sum(1); order = np.argsort(-rho)
            delta = np.full(self.n, D.max()); DO = D[order][:, order]
            DO = np.where(np.tri(self.n, k=-1, dtype=bool), DO, np.inf); delta[order[1:]] = DO.min(1)[1:]
            z0 = cdist(S, S[np.argsort(-rho*delta)[:k]]).argmin(1)
        else:
            z0 = fcluster(linkage(S, STARTS[o["start"]]), k, "maxclust")-1
        return pfcm(S, k, z0, o["metric"], o["strength"], o["volume"], o["b"], o["w"], o["eta"]), w

    def decode(self, g):
        state, w = self.solve(g)
        return np.unique(state["U"].argmax(1), return_inverse=True)[1], w

    def recipes(self):
        """16 informed chromosomes: 8 known recipes x (all columns, sparse k-means weights)."""
        w = sparse_kmeans_weights(self.X, self.k); w = w/w.max(); on = np.where(w > .02, .3+.7*np.sqrt(w), 0.)
        #    space scale knn strength vol a  b   w   eta start use metric
        R = [(.2, 0., .2, .5, .2, .5, .1, .7, .3, .1, .1, .1),   # PFCM, min-max space
             (.2, 1., .2, .5, .2, .5, .1, .7, .3, .1, .1, .1),   # PFCM, standardised
             (.2, 0., .2, .85, .0, .5, .1, .7, .3, .3, .1, .3),  # LFW metric, density peaks
             (.2, 1., .2, .95, .5, .5, .1, .4, .3, .1, .1, .6),  # full covariance
             (.2, 1., .2, .98, .5, .5, .1, .4, .3, .1, .1, .9),  # pooled covariance
             (.8, 0., .2, .5, .2, .5, .1, .5, .3, .1, .1, .1),   # spectral, 7-NN
             (.8, 1., .5, .5, .2, .5, .1, .5, .3, .1, .1, .1),   # spectral, 15-NN, standardised
             (.2, 0., .2, .5, .2, .5, .1, .5, .3, .6, .1, .1)]   # Ward start
        return np.array([[*q, *np.ones(self.d)] for q in R]+[[*q[:10], .9, q[11], *on] for q in R])

    def describe(self, z, w):
        """Label-free numbers of a partition, in the order the fitness was trained on."""
        n, d, Z = self.n, self.d, self.Z
        m = z.max()+1; H = np.eye(m)[z]; size = H.sum(0); p = size/n
        M = (H.T@Z)/size[:, None]; V = (H.T@(Z*Z))/size[:, None]-M*M
        W = p@V                                            # within share per column (total = 1)
        tied = -.5*np.log(np.maximum(W, 1e-3)); free = -.5*(p@np.log(np.maximum(V, 1e-3)))
        gt, gf = tied-.5*(m-1)*np.log(n)/n, free-(m-1)*np.log(n)/n
        pos = np.maximum(gt, 0); a = pos/max(pos.sum(), 1e-9); ww = w/w.sum()
        f = [m/self.k, p.min()*self.k, p.max(), -(p*np.log(p)).sum()/np.log(self.k),
             pos.sum(), np.maximum(gf, 0).sum(), gt.mean(), gt.max(), (gt > 0).mean(), ww@gt, ww@gf, ww@(1-W),
             1/max((a*a).sum(), 1e-9) if pos.sum() > 0 else 0.,
             1/(ww*ww).sum()/d, (w > 0).mean(), np.minimum(ww, a).sum()]
        for D in (self.DX, self.DZ):
            s = silhouettes(D, H, size, z); f += [s.mean(), (s < 0).mean()]
        for u in (w, np.sqrt(np.minimum(pos, 1))):          # searched space; space the partition supports
            if u.max() <= 0 or m < 2:
                f += [0., 0., 0., 0.]; continue
            S = Z[:, u > 0]*u[u > 0]; D = cdist(S, S); s = silhouettes(D, H, size, z)
            nn = np.argpartition(D+np.diag(np.full(n, np.inf)), 7, axis=1)[:, :7]
            f += [s.mean(), np.mean([s[z == j].mean() for j in range(m)]), (s < 0).mean(), (z[nn] == z[:, None]).mean()]
        f += [(z[self.nnZ] == z[:, None]).mean()]
        if d <= 20:                                        # full tied covariance
            E = Z-M[z]; C = E.T@E/n+1e-3*np.eye(d); T = np.cov(Z.T, bias=True).reshape(d, d)+1e-3*np.eye(d)
            f += [-.5*np.linalg.slogdet(C)[1]+.5*np.linalg.slogdet(T)[1]-.5*(m-1)*d*np.log(n)/n]
        else:
            f += [0.]
        for A, degree, i, j, t, DE in self.geometry:       # graph cut, spectral silhouette, spanning tree
            v, c = H.T@degree, np.einsum("ij,ij->j", H, A@H); q = 1-c/np.maximum(v, 1e-12); x = z[i] != z[j]
            cut = (t[x].mean(), np.median(t[x])) if x.any() else (1e-9, 1e-9)
            f += [q.mean(), q.max(), (c/degree.sum()-(v/degree.sum())**2).sum(), silhouettes(DE, H, size, z).mean(),
                  (x.sum()-m+1)/n]
            f += [np.log(cut[0]/max(t[~x].mean(), 1e-9)+1e-9), np.log(cut[1]/max(t[~x].max(), 1e-9)+1e-9)] if (~x).any() else [0., 0.]
        return np.array(f, float)

    def set_reference(self, partitions, F):
        """Starting partitions every later one is compared with (first 20 for agreement)."""
        self.ref, self.refF = partitions[:20], F
        z = np.array([ari(a, b) for i, a in enumerate(self.ref) for b in self.ref[:i]])
        self.table = np.array([np.log(self.n), np.log(self.d), np.log(self.k), z.mean(), *F.std(0)[[4, 16, 18, 20, 24]]])

    def rows(self, partitions, F):
        A = np.array([[f(v) for f in (np.mean, np.max, np.median)]
                      for v in ([ari(z, b) for b in self.ref] for z in partitions)])
        rank = (F[:, None] > self.refF[None]).mean(1)+.5*(F[:, None] == self.refF[None]).mean(1)
        return np.hstack([F, F-self.refF.mean(0), rank, A, np.tile(self.table, (len(F), 1))]).astype(np.float32)


class Search:
    """Minimises 2 - predicted gain; keeps the best chromosome ever seen."""

    def __init__(self, problem, model, rng):
        self.problem, self.model = problem, model
        G = rng.random((START, problem.length)); G[:16] = problem.recipes()
        Z, F = self._partitions(G)
        order = rng.permutation(START); problem.set_reference([Z[i] for i in order], F[order])
        self.genes, self.loss = G, self._loss(Z, F); self.evaluations = START
        i = int(np.argmin(self.loss)); self.best, self.best_loss = G[i], float(self.loss[i])

    def _partitions(self, G):
        T = [self.problem.decode(g) for g in G]
        return [t[0] for t in T], np.array([self.problem.describe(*t) for t in T])

    def _loss(self, Z, F):
        return 2-self.model.predict(self.problem.rows(Z, F))

    def evaluate(self, G):
        G = np.clip(G, 0, 1); loss = self._loss(*self._partitions(G)); self.evaluations += len(G)
        i = int(np.argmin(loss))
        if loss[i] < self.best_loss:
            self.best, self.best_loss = G[i], float(loss[i])
        return G, loss


def genetic_search(problem, model, rng, budget, kind="ga"):
    s = Search(problem, model, rng); L = problem.length
    trace = [{"generation": 0, "best_fitness": s.best_loss, "evaluations": s.evaluations}]
    if kind == "random":                                   # control: same start, fitness and budget
        s.evaluate(rng.random((budget-START, L)))
        return s, trace+[{"generation": 1, "best_fitness": s.best_loss, "evaluations": s.evaluations}]
    o = np.argsort(s.loss, kind="stable")[:PARENTS]; pop, fit = s.genes[o], s.loss[o]
    while s.evaluations < budget:
        pairs = rng.integers(0, PARENTS, (2, PARENTS, 2))
        a, b = (np.where(fit[u[:, 0]] <= fit[u[:, 1]], u[:, 0], u[:, 1]) for u in pairs)       # tournament
        C = pop[a].copy()
        C = np.where((rng.random(C.shape) < .5) & (rng.random(PARENTS) < .8)[:, None], pop[b], C)   # crossover
        M = rng.random(C.shape) < 2/L; M[np.arange(PARENTS), rng.integers(0, L, PARENTS)] = True    # mutation
        C = np.where(M, np.where(rng.random(C.shape) < .5, rng.random(C.shape), C+rng.normal(size=C.shape)*.2), C)
        C, loss = s.evaluate(C); q = np.r_[fit, loss]; o = np.argsort(q, kind="stable")[:PARENTS]
        pop, fit = np.vstack([pop, C])[o], q[o]
        trace.append({"generation": len(trace), "best_fitness": s.best_loss, "evaluations": s.evaluations})
    return s, trace


def fit(X, k, rng, cfg):
    X = np.asarray(X, float); budget = int(cfg.get("uf_evaluations", 300)); kind = cfg.get("uf_search", "ga")
    if k < 2 or len(X) < max(12, k+4):
        raise ValueError("UF-GA-PFCM needs k >= 2 and at least max(12, k+4) rows.")
    if len(X) > MAX_ROWS:
        raise ValueError(f"UF-GA-PFCM keeps several n x n matrices: at most {MAX_ROWS} rows, got {len(X)}.")
    if budget < START+PARENTS or (budget-START) % PARENTS:
        raise ValueError("uf_evaluations must be 80, 100, 120, ...")
    if kind not in ("ga", "random"):
        raise ValueError("uf_search: ga or random.")
    path = Path(cfg.get("uf_fitness_model") or MODEL)
    if not path.is_absolute():
        path = MODEL.parents[1]/path
    model = load_forest(str(path))
    # A constant column carries no information. Row-major order is forced because the
    # memory layout changes rounding, and the search can then end elsewhere.
    problem = Problem(np.ascontiguousarray(X[:, np.ptp(X, axis=0) > 0]), k)
    s, trace = genetic_search(problem, model, rng, budget, kind)
    state, w = problem.solve(s.best); o = problem.settings(s.best)
    chosen = dict(o, start=STARTS[o["start"]], metric=METRICS[o["metric"]])
    if chosen["metric"] == "full" and state["V"].shape[1] > 15:
        chosen["metric"] = "diagonal"                      # pfcm() falls back above 15 columns
    if chosen["space"] == "raw":
        chosen["knn"] = None
    result = ClusterResult(state["V"], state["U"], state["T"], objective=state["objective"], iterations=state["iterations"],
                         params={"a": 1.0, **{q: float(o[q]) for q in ("b", "w", "eta")}},
                         diagnostics={"fitness_evaluations": s.evaluations, "best_fitness": s.best_loss,
                                      "predicted_gain": 2-s.best_loss, "search": kind, "search_trace": trace,
                                      "pipeline": {q: v if v is None or isinstance(v, str) else float(v) for q, v in chosen.items() if q not in ("b", "w", "eta")},
                                      "column_weights": w.tolist(), "best_chromosome": s.best.tolist(),
                                      "fitness_model": path.name, "fitness_model_meta": model.meta})
    return report_data_centers(result, X)
