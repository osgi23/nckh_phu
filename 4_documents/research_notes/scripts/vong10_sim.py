"""Round 10: simulated TRAINING tables for the selector. My own generator, used
only for training; evaluation sets never come from it.
sim(i) -> X (min-max), y (0 = noise), k. Families:
  gauss   mixtures with free, shared or spherical covariances, normal or
          Student-t (3 df) noise, controlled separation, unequal sizes
  warp    gauss passed through monotone marginals (exp, cube, sinh) or a small
          random network: skewed, curved clusters, as in real tables
  table   gauss in a low-dimensional latent space, linear mix to d columns,
          plus pure-noise columns and rounding of some columns
  shape   arcs, rings, spirals, bands and mixed 2-D shapes or 3-D shapes of
          round 6 with new seeds, optionally padded with noise dimensions
  dense   random-walk chains of blobs with unequal density
Any family may get 0-8% uniform background noise."""
import numpy as np

import vong6_compare as v6
from compare_methods import minmax

FAMS = ["gauss"]*4+["warp"]*2+["table"]*2+["shape"]*2+["dense"]*2


def _sizes(r, k, n):
    w = r.dirichlet(np.full(k, r.choice([1.5, 4., 30.])))
    return np.maximum((w*n).astype(int), 12)


def _cov(r, d, aspect):
    Q = np.linalg.qr(r.normal(size=(d, d)))[0]
    return Q*np.exp(r.uniform(-1, 1, d)*np.log(aspect)/2)


def _gauss(r, k, d, n):
    aspect, kind = r.uniform(1, 8), r.choice(["free", "free", "tied", "sph"])
    tied, heavy = _cov(r, d, aspect*r.uniform(1, 3)), r.random() < .25
    C = r.normal(size=(k, d))
    D = np.linalg.norm(C[:, None]-C[None], axis=2)+np.eye(k)*1e9
    C *= r.uniform(1.8, 7)*(1+.12*np.sqrt(d))/np.median(D.min(1))   # nearest-centre gap in sd units
    P, y = [], []
    for j, m in enumerate(_sizes(r, k, n)):
        E = r.standard_t(3, (m, d))/1.7 if heavy else r.normal(size=(m, d))
        L = tied if kind == "tied" else (np.eye(d)*r.uniform(.6, 1.6) if kind == "sph" else _cov(r, d, aspect)*r.uniform(.6, 1.6))
        P.append(C[j]+E@L.T); y += [j+1]*m
    return np.vstack(P), np.array(y)


def _dense(r, k, d, n):
    P, y, starts = [], [], []
    w = 2.0+2.6*k**(1/d)   # tight box, so that chains wind around each other
    for j, m in enumerate(_sizes(r, k, n)):
        for _ in range(200):
            p = r.uniform(-w, w, d)
            if all(np.linalg.norm(q-p, axis=1).min() > 2.4 for q in starts):
                break
        path, v = [p], r.normal(size=d); v /= np.linalg.norm(v)
        for _ in range(int(r.integers(1, 14))):
            v = v+r.normal(size=d)*r.uniform(.2, .8); v /= np.linalg.norm(v)
            q = path[-1]+v
            if starts and min(np.linalg.norm(s-q, axis=1).min() for s in starts) < 2.0:
                continue
            path.append(q)
        path = np.array(path); starts.append(path)
        sd = r.uniform(.2, .5)
        P.append(path[r.integers(0, len(path), m)]+r.normal(size=(m, d))*sd/np.sqrt(d/2)); y += [j+1]*m
    return np.vstack(P), np.array(y)


def sim(i):
    r = np.random.default_rng(np.random.SeedSequence([2026, 10000, i]))
    fam = FAMS[i % len(FAMS)]
    k = int(min(2+r.geometric(.25)-1, 14)); n = int(np.clip(r.integers(35, 160)*k, 120, 900))
    d = int(r.choice([2, 2, 3, 4, 5, 7, 10, 15, 25, 40]))
    if fam == "gauss":
        X, y = _gauss(r, k, d, n)
    elif fam == "warp":
        X, y = _gauss(r, k, min(d, 15), n)
        X = (X-X.mean(0))/X.std(0)
        if r.random() < .6:
            for j in range(X.shape[1]):
                X[:, j] = [np.exp, np.sinh, lambda t: t**3+t, lambda t: t][int(r.integers(4))](X[:, j]*r.uniform(.5, 1.2))
        else:
            h = X.shape[1]
            X = X+1.2*np.tanh(X@r.normal(size=(h, h))/np.sqrt(h))@r.normal(size=(h, h))/np.sqrt(h)*1.5
    elif fam == "table":
        q = int(r.integers(2, 5)); d = max(d, q+1)
        Z, y = _gauss(r, k, q, n)
        X = Z@r.normal(size=(q, d))
        X = X/X.std(0)+r.normal(size=X.shape)*r.uniform(.05, .6)
        X = np.c_[X, r.normal(size=(len(X), int(r.integers(0, 1+d//2))))]
        for j in np.where(r.random(X.shape[1]) < .3)[0]:
            X[:, j] = np.round(X[:, j]*r.choice([1, 2, 4]))
    elif fam == "shape":
        if r.random() < .25:
            parts, _ = v6._shapes3d(r)
        else:
            parts, _ = v6._family_2d(r, ["arcs", "rings", "spirals", "bands", "mixed"][int(r.integers(5))])
        m = max(1, int(np.ceil(sum(map(len, parts))/900)))
        parts = [p[::m] for p in parts]
        X, y = np.vstack(parts), np.concatenate([np.full(len(p), j+1) for j, p in enumerate(parts)])
        if r.random() < .3:
            e = int(r.integers(1, 8)); s = X.std()
            X = np.c_[X, r.normal(0, r.uniform(.02, .12)*s, (len(X), e))]@np.linalg.qr(r.normal(size=(X.shape[1]+e,)*2))[0]
    else:
        X, y = _dense(r, k, min(d, 10), n)
    if r.random() < .35:
        b = r.uniform(X.min(0), X.max(0), (int(r.uniform(.01, .08)*len(X)), X.shape[1]))
        X, y = np.vstack([X, b]), np.r_[y, np.zeros(len(b), int)]
    X, y = X[:, np.ptp(X, axis=0) > 0], np.asarray(y)
    u = np.unique(y[y > 0]); y = np.where(y > 0, np.searchsorted(u, y)+1, 0)
    return minmax(X), y, len(u)
